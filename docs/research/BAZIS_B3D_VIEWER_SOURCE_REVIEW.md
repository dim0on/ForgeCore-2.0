# B3D Viewer Reverse-Engineering Review

**Reviewed:** 2026-12-21  
**Upstream:** https://github.com/denlipenkov/b3d-viewer  
**Branch inspected:** `main`  
**Inspected artifact:** root `index.html`, blob SHA `89f2987da08bcf956bf6ef38b9d8de50347d8502`  
**Review type:** static source inspection; no BAZIS sample was executed through this viewer.

## Executive assessment

This repository is materially useful to ForgeCore. It contains an embedded BAZIS B3D reader and a substantial semantic-to-visual conversion pipeline, not merely a generic mesh viewer.

The implementation provides concrete evidence for:
- a BZ85-wrapped, deflate-compressed B3D document variant;
- a dictionary-indexed typed binary tree with a `Document` root;
- a `Model.Obj` object hierarchy and a separate `FurnList` table;
- observed object type codes for panels, profiles, hardware, cutouts, revolved bodies, trajectory bodies, and polygon meshes;
- binary contour and trajectory decoders;
- panel thickness, placement transforms, material labels, texture direction, bent-panel mapping, and drilling metadata;
- a practical way to construct a visual mesh from panel contours and thickness.

It does **not** establish complete B3D format coverage, lossless round-trip, or production-grade geometric fidelity. The reader explicitly supports the BZ85 header path; no BZ80 decoder was found in the inspected BAZIS-specific path. Its contour decoder converts analytic arc records into sampled polylines for triangulation/rendering. The displayed mesh is therefore not a substitute for preserving original analytic geometry.

## 1. Repository structure and implementation form

The repository's root `index.html` is a large self-contained application (about 2.2 MB at the inspected revision). It embeds:
- the BAZIS-specific decoder;
- a CPU fallback decoder;
- a path/BVH worker;
- a WebAssembly payload/loader;
- Three.js and other rendering/conversion code;
- UI and export logic.

No root `README.md`, `Cargo.toml`, `package.json`, or root `LICENSE` was found at the inspected paths. This is not a license determination: the upstream license and provenance of bundled components must be checked before copying or adapting code.

The UI exposes a hierarchy with object labels, type labels, source IDs, material names, article positions, visibility/selectability, and parent-child relationships. It supports filtering and isolating objects, material inspection, texture controls, and rendering/export features. These UI capabilities are useful as a reference for a future ForgeCore inspection/debugging tool, but are not themselves proof that every displayed property is semantically complete.

## 2. BZ85 container and binary tree

The BAZIS-specific entry point checks the first four bytes for ASCII `BZ85`.

The inspected implementation then:
1. scans from byte offset 7, up to a 16 MiB search limit, for a candidate zlib/deflate header using the byte pattern `FF 01 78` plus a zlib header checksum test;
2. attempts decompression with the candidate stream and retries with either no trailing bytes removed or 64 bytes removed;
3. parses the decompressed stream incrementally.

Important qualification: this is an observed heuristic in this viewer, not a normative BAZIS container specification. The 64-byte retry is not enough evidence to declare that all BZ85 files have a fixed 64-byte trailer. ForgeCore's native reader should retain its own strict stream-consumption and trailing-data checks, and should not copy this heuristic without differential fixtures.

The decompressed tree parser reads:
- a string dictionary (UTF-8 entries);
- recursive nodes with dictionary-name indexes and child counts;
- a one-byte value-type discriminator;
- typed payloads.

Observed type handling in the parser:
- type 0: nested object;
- types 1, 2, 8: boolean-like values (the implementation maps only type 2 to true);
- type 3: byte;
- type 4: signed 32-bit integer;
- types 5 and 9: 64-bit floating-point number;
- type 6: UTF-16LE string;
- type 7: opaque byte array.

The parser enforces bounds on dictionary size, node child counts, recursion depth, and byte lengths. It requires the root name to be `Document`, requires `Document.Model`, and expects the decompressed stream to be exhausted after the root is parsed.

At the first level below the root, the implementation retains `Model` and `FurnList`; other top-level subtrees are structurally skipped. It returns `Model.Obj` as the object list and attaches `FurnList` as a separate `fasteners` property. This is a useful semantic extraction strategy, but it is intentionally not a complete lossless tree representation.

## 3. Observed object type map

The viewer's type-label map contains these values:

| Type | Viewer label | Observed handling |
|---:|---|---|
| 1001 | Bounding frame | Reads Width, Height, Depth and draws a rectangular frame/box representation |
| 1002 | Layer | Hierarchy/category entry; no dedicated geometry branch in the inspected dispatcher |
| 1005 | Assembly | Hierarchy/container |
| 2001 | Body by trajectory | Uses Contour plus Trajectory |
| 2002 | Revolved body | Uses Contour |
| 2004 | Profile | Uses Contour and Thickness |
| 3001 | Fastener / hole | Resolves FastID against FurnList; may use TriData, parametric bounds, and hole records |
| 4001 | Hardware | Hierarchy/category entry; no dedicated geometry branch in the inspected dispatcher |
| 4002 | Panel | Uses Contour, Thick, placement transform, material/color, texture direction; may be bent |
| 4004 | Hardware | Hierarchy/category entry in this dispatcher |
| 4006 | Cutout | Label exists; no dedicated geometry branch in the inspected dispatcher |
| 9000 | Dimension | Label exists; no dedicated geometry branch in the inspected dispatcher |
| 10000 | Polygonal model | Uses TriData |

These are **viewer-observed type values**, not a universal or officially confirmed BAZIS type registry. ForgeCore should record them as evidence-backed candidates and keep unknown values opaque.

Notably, the type map itself includes 4006 (cutout), but the inspected geometry dispatcher does not contain a dedicated `v === 4006` implementation. A label in the hierarchy must not be interpreted as proof that the geometry or manufacturing meaning is decoded.

## 4. Panel geometry and contour decoding

For type 4002 (panel) and 2004 (profile), the viewer expects a binary `Contour` field. Panel thickness comes from `Thick`; profile thickness comes from `Thickness`.

The contour decoder supports segment tags:
- 16: line segment, represented by two 2D endpoints;
- 18: circular arc with center, start/end points, and a direction flag;
- 17 and 20: circular arc variants using center plus radius/start-angle data.

The parser converts arc records to sampled line segments. Sampling is angularly bounded (nominally around 0.14 radians per step, with a bounded segment count). It then joins contour fragments by endpoint proximity, with a tolerance of approximately 0.001 in the viewer's working coordinate units, and rejects contours that cannot be closed.

The resulting loops are classified by containment and triangulated. The viewer extrudes the planar region through the supplied thickness, generating front/back triangulation and side walls. This confirms a practical B3D-to-panel-mesh path.

**ForgeCore implication:** preserve the original line/arc records and their parameters in the canonical geometry resource. Treat the viewer's sampled polygon as a rendering derivative only. Do not use its tessellated mesh or its contour-joining tolerance as a manufacturing-accuracy contract.

## 5. Placement, coordinate frames, materials, and texture

Each object has a `Trans` structure. The viewer reads translation `X/Y/Z` and quaternion components `Rx/Ry/Rz/Rw`, then applies a quaternion-based transform. The hierarchy is traversed recursively, composing transforms from parent to child.

For panel/profile objects, the viewer derives a local mapping from transformed origin and transformed unit axes. It also maps source coordinates into its rendering coordinate convention (the rendering code uses an axis reorder/sign change).

Material display is based on `Mat` text and/or `Color`. The material-name-to-color fallback is heuristic (string matching for common color/material names); it is not a material database or reliable finish decoder.

Texture orientation is read from `TexAngle` when nonzero, otherwise from `TexDir`; panel hierarchy metadata also retains `TexDir`. This is useful evidence that texture direction exists in the native object data. The exact mapping of `TexDir` values to BAZIS UI directions still requires controlled samples.

The viewer exposes `Name`, `ID`, `ArtPos`, `Mat`, `Vis`, `Selectable`, and child objects in its hierarchy model. These should be retained as source metadata with provenance, not automatically promoted to stable ForgeCore identity or manufacturing semantics.

## 6. Bent panels

For bent panels, the viewer reads `Bent`, `BentContour`, and `BentDirection`. The bend contour uses a separate trajectory-like binary decoder. It constructs a mapping from the flat panel coordinates to a bent surface and subdivides arcs for the rendering geometry.

This is especially relevant to ForgeCore's production-part model: bent panels cannot be reduced to a planar extrusion. The source appears to carry both the original panel contour and a bend mapping definition.

The exact units, bend axis convention, neutral-surface assumptions, and physical side mapping are not proven by this source inspection. Treat these fields as opaque/observed until validated against known BAZIS examples.

## 7. Fasteners and drilling metadata

For type 3001, the viewer resolves `FastID` against the separate `FurnList` table using a key prefixed with `F`.

The referenced fastener definition may contain:
- `TriData` for mesh geometry;
- `ParamType` and bounding values for a limited set of parametric representations;
- `Holes.Hole` records.

The hole renderer reads `X/Y/Z`, `DirX/DirY/DirZ`, `Radius`, `Depth`, and `DrillMode`. It presents diameter as twice the radius and labels `DrillMode === 1` as through-drilling; other values are displayed as blind holes.

This is strong evidence for an explicit hole-like structure in the viewer's supported path. It is not yet proof that every BAZIS drilling feature is represented this way, that all DrillMode values are understood, or that the field coordinate frame and depth direction are correct for every object type.

The viewer can optionally perform Boolean subtraction of drilling cylinders from panel meshes. That Boolean result is a visualization derivative and must not replace the original hole records in ForgeCore.

## 8. Additional geometry paths

The inspected dispatcher also contains:
- type 2001: a body built from `Contour` and `Trajectory`;
- type 2002: a revolved body built from `Contour`;
- type 10000: polygonal geometry from `TriData`;
- type 1001: dimensions/bounding frame from Width, Height, Depth;
- type 3001: fastener geometry from TriData or a limited parametric bounds path.

The `TriData` decoder reads named mesh groups and fixed-size vertex records. It uses only selected coordinate triples for triangle emission while advancing by a 112-byte record. This is sufficient to construct a rendering mesh, but the source inspection does not establish the semantics of the other record fields, topology identity, normals, or exact units.

The parametric fastener fallback supports only a subset of ParamType values and uses stored bounds plus hole records to approximate certain forms. Unsupported values are explicitly reported by the viewer.

## 9. What this viewer does not prove

Do not infer any of the following from the code inspected:
- support for BZ80+ZLIB+XML or every historical B3D/F3D variant;
- lossless parsing or byte-identical reserialization;
- full preservation of arbitrary root metadata and unknown subtrees;
- a complete type-code registry;
- analytic-curve preservation in the generated render mesh;
- exact B-rep surfaces/topology from the panel mesh;
- complete edge-band/face-finish assignments;
- verified FaceA/FaceB semantics;
- complete cutout, pocket, slot, or machining-operation extraction;
- complete hardware kinematics or fastener semantics;
- validated coordinate units and transform order for every object family;
- production-grade Boolean accuracy for drilling visualization.

The viewer source is an implementation oracle for specific supported fields, not an authoritative format specification.

## 10. ForgeCore integration recommendations

1. **Keep the existing BZ85 structural reader as the trusted intake boundary.** Add a separate, versioned semantic adapter for the observed BZ85 `Document/Model/Obj/FurnList` path. Do not merge this with the BZ80+XML adapter.
2. **Preserve unknown fields and source locators.** The viewer's selective retention of `Model` and `FurnList` is not sufficient for ForgeCore's lossless observation envelope.
3. **Create differential fixtures from real BAZIS files.** For the same source file, compare ForgeCore's structural observations, the viewer's extracted object tree, and BAZIS UI/export evidence. The viewer is one oracle, not ground truth.
4. **Preserve native contour primitives.** Store line/arc parameters, loop membership, closure diagnostics, and source byte ranges. Tessellate only for display or explicitly bounded geometry-provider operations.
5. **Add typed source observations for panel data:** `Type`, `ID`, `Name`, `ArtPos`, `Mat`, `Color`, `Thick`, `Contour`, `Trans`, `TexDir`, `TexAngle`, `Bent`, `BentContour`, and `BentDirection`.
6. **Add separate observations for drilling and hardware:** `FastID`, `FurnList`, `TriData`, `ParamType`, and `Holes.Hole` with raw values, source locators, and confidence.
7. **Do not infer face semantics from texture direction alone.** FaceA/FaceB and physical flipping remain separate unresolved manufacturing semantics.
8. **Use this viewer as a reference for a future ForgeCore model inspector.** A tree synchronized with 3D selection, material/texture diagnostics, source IDs, warnings, and geometry provenance would be valuable for import validation.

## 11. Recommended next experiments

Priority order:
- Obtain one ordinary BAZIS `.b3d` panel assembly and one file containing profiles, bent panels, fasteners, and drilling.
- Record file SHA-256 and BAZIS version; do not upload private customer geometry to public repositories.
- Run the sample through the viewer and capture the object hierarchy, labels, warnings, and exported geometry.
- Compare the viewer's decoded panel contours with the existing ForgeCore BZ85 reader's decoded tree and raw contour bytes.
- Build a small independent decoder for the contour segment records and validate line/arc endpoints against BAZIS-generated geometry.
- Determine whether `FurnList` definitions and `FastID` references are stable across multiple files.
- Test transform composition using asymmetric objects at multiple hierarchy levels.
- Verify texture-direction mapping and bent-panel mapping using controlled BAZIS models.
- Keep BZ80+XML, native B3D, and hardware F3D variants as separate adapter families until cross-format equivalence is demonstrated.

## 12. Review conclusion

**High value for ForgeCore research:** yes. The source exposes concrete BZ85 tree semantics, panel contour records, placement transforms, bent-panel fields, and drilling/fastener data that directly inform the BAZIS adapter and FDM model.

**Ready to reuse as a production parser:** no. It is a rendering-oriented decoder embedded in a monolithic web application, with selective tree retention, heuristic container discovery, tessellated contour output, and incomplete semantic coverage.

**Recommended action:** use the implementation as a differential reference, add real-file fixtures, and implement ForgeCore's own auditable, provenance-preserving semantic adapter. Do not copy the bundled decoder wholesale.
