# ForgeCore 2.0 — Part Geometry and Manufacturing Geometry Contract

**Status:** Draft  
**Version:** 0.3  
**Last updated:** 2026-12-21  
**Document class:** Architecture specification  
**Scope:** Canonical part geometry, contours, openings, features, coordinate frames and manufacturing validity

## 1. Purpose

This document defines the geometry contract shared by CAD Import, Nesting and CAM. Its focus is the geometry required to manufacture sheet and panel parts reliably, while retaining a path toward richer 3D modeling.

The contract distinguishes:
- source/design geometry;
- canonical geometric resources;
- manufacturing geometry derived from design geometry;
- operation-specific geometry prepared for CAM.

A part is not merely a closed 2D polyline or a bounding box. It may contain outer boundaries, internal openings, pockets, drilling features, multiple faces, edge treatments, orientation constraints and source geometry that cannot yet be interpreted.

This document is technology-neutral. It does not select a geometry kernel, prescribe a serialization format, or define toolpath generation.

**Authority boundary:** this document specifies the manufacturing-geometry profile consumed by Nesting/CAM. It is not a second FDM Part Definition schema. The canonical production entities, physical Face A/B semantics, material/finish stacks, edge assignments, Manufacturing Features and Manufacturing Operations are governed by [PRODUCTION_PART_MODEL.md](PRODUCTION_PART_MODEL.md) and [FDM_SPECIFICATION.md](FDM_SPECIFICATION.md). Geometric representations, topology, frames, revisions and provider contracts are governed by [CANONICAL_GEOMETRY_MODEL.md](CANONICAL_GEOMETRY_MODEL.md). Any envelope in this document is a consumer-facing projection of those canonical contracts, not an independent source of truth.

## 2. Goals and non-goals

The initial model MUST support:
1. planar panel parts with non-rectangular and concave outlines;
2. internal openings/holes represented separately from the outer boundary;
3. multiple contours and nested contour relationships;
4. source geometry references and provenance;
5. explicit units, coordinate frames, tolerances and orientation;
6. geometry validation suitable for nesting and 2.5D machining;
7. typed manufacturing features such as drilling/boring candidates when semantics are established;
8. geometry that remains independent of any particular CNC machine.

It does not attempt to define a full universal B-rep, sketch constraint solver, solid modeling kernel, or every possible 3D manufacturing process. Those remain future extensions under CGM.

## 3. Geometric layers

### 3.1 Source geometry

The original imported geometry or a lossless reference to it. It remains immutable from the perspective of the import record and is used for provenance, comparison and recovery.

### 3.2 Canonical geometry

A kernel-independent representation referenced by FDM. It may be backed by exact curves/surfaces, B-rep, mesh, or opaque source data, but its public contract MUST expose typed geometry descriptors and explicit quality/fidelity.

Kernel-specific handles and classes MUST NOT leak into FDM.

### 3.3 Manufacturing geometry

A validated interpretation of canonical geometry for a manufacturing purpose. For sheet/panel nesting, this usually includes a planar outer profile and internal voids/openings. For CAM, it may additionally include drilling axes, pocket boundaries, machining faces, edge references and operation-specific curves.

Manufacturing geometry MUST reference its source geometry and record the derivation activity, tolerances and confidence.

### 3.4 Operation geometry

A CAM operation may use an offset contour, hole center/axis, pocket region or other derived geometry. It MUST NOT replace or mutate the part's design geometry. Its derivation parameters and source references must remain traceable.

## 4. Part manufacturing geometry envelope

A normalized part geometry record SHOULD contain:

| Field | Meaning |
|---|---|
| `part_id` | Stable FDM Part Definition identity |
| `geometry_revision` | Revision/fingerprint of the geometry dependencies |
| `source_geometry_refs[]` | Original imported geometry references |
| `canonical_geometry_refs[]` | Kernel-independent geometry resources |
| `manufacturing_geometry[]` | Purpose-specific validated representations |
| `primary_frame` | Explicit local part coordinate frame |
| `units` | Explicit length/angle units |
| `nominal_thickness` | Typed physical quantity, if known |
| `material_ref` | Material identity, if known |
| `orientation_constraints` | Grain, texture, face-up and allowed rotation rules |
| `features[]` | Typed features and their geometry references |
| `validation[]` | Geometry checks and results |
| `provenance` | Import/derivation lineage |

The envelope is logical, not a prescribed wire schema.

## 5. Part coordinate frame

Every manufacturing part MUST have a local coordinate frame with explicit:
- origin;
- axis directions;
- handedness;
- plane/normal for planar parts;
- relationship to source/document/world frames;
- unit and tolerance context.

For the initial 2.5D panel workflow, a planar part frame is expected. The part's primary manufacturing plane defines the 2D nesting plane; thickness is a separate physical dimension along its normal.

The contract does not yet mandate which face is +Z or which edge defines +X. That convention must be fixed in a dedicated ADR before implementation. Until then, importers MUST preserve source frame orientation and mark any normalized convention as unresolved rather than silently flipping geometry.

Transforms between part, document, sheet and machine frames MUST be explicit. Nesting placement is a separate transform and MUST NOT rewrite local part coordinates.

## 6. Curves and boundaries

### 6.1 Supported logical curve kinds

The initial logical vocabulary SHOULD include:
- line segment;
- circular arc;
- ellipse/elliptic arc;
- polyline;
- NURBS curve;
- composite curve/wire;
- spline or other supported analytic curve;
- tessellated approximation;
- opaque/unsupported curve.

An implementation may support a smaller subset, but it MUST report unsupported types and approximation.

### 6.2 Boundary definition

A boundary is an ordered, connected, oriented closed curve/wire, or an explicitly invalid/incomplete candidate.

A boundary record MUST carry:
- stable identity;
- ordered curve references;
- orientation/direction;
- closure state;
- planarity status and plane;
- geometric tolerance;
- self-intersection/overlap diagnostics;
- source references and fidelity state.

A closed flag from the source is not sufficient proof of geometric closure. Endpoint gaps MUST be checked against an explicit tolerance.

### 6.3 Outer boundary and internal voids

A planar manufacturing profile MUST distinguish:
- one designated outer boundary;
- zero or more internal void boundaries;
- optional islands/material regions where supported;
- ambiguous or unclassified loops.

The importer MUST NOT classify loops solely by source ordering. Classification may use containment and orientation tests, but must record the method and confidence. If topology is ambiguous, the profile remains ineligible for automatic nesting until resolved.

Internal voids are not discarded: they affect part geometry, nesting clearance, machining order and potentially vacuum retention.

### 6.4 Multiple disconnected regions

A single source object may contain multiple disconnected closed regions. The model MUST represent them explicitly rather than silently joining them into one part. Whether they are separate parts, a multipart definition, or an island arrangement is a semantic decision requiring source attributes or user confirmation.

## 7. Geometric validity

Geometry validation MUST be purpose-specific. At minimum, the system should distinguish:

- syntactic validity: geometry payload can be read;
- topological validity: curve connectivity and loop relationships are coherent;
- geometric validity: finite coordinates, valid primitives, acceptable tolerance;
- planar validity: geometry lies within the declared manufacturing plane tolerance;
- nesting validity: profile is suitable for 2D placement and clearance computation;
- CAM validity: geometry supports the selected operation and tool strategy.

Required checks for a nesting profile:
1. all coordinates finite;
2. all curve primitives valid;
3. each boundary connected within declared tolerance;
4. closure verified within tolerance;
5. no unintended self-intersections;
6. no zero-length or degenerate edges beyond allowed tolerance;
7. outer/inner loop classification unambiguous;
8. coplanarity within declared tolerance;
9. holes and internal voids represented;
10. no unresolved transform, unit or handedness ambiguity.

A profile that fails a check MUST carry diagnostics and MUST NOT enter automatic nesting as if valid. Optional repair creates a new derived geometry revision and never overwrites source geometry.

## 8. Manufacturing features

A feature is a typed manufacturing-relevant concept with geometry, parameters, orientation, applicability and provenance. Geometry alone does not prove a feature's semantic intent.

Initial feature families:
- through-hole / drilling point;
- blind hole / boring feature;
- repeated hole pattern;
- pocket/closed region;
- slot/channel;
- outer contour;
- inner contour;
- edge banding assignment;
- face/side machining reference;
- chamfer or edge treatment (future, where supported).

Each feature MUST declare:
- stable feature identity;
- feature type;
- source/derived status and confidence;
- geometry references (point, axis, curve, region, face or boundary);
- dimensional parameters with units;
- direction/depth and reference face where applicable;
- material/part applicability;
- source and derivation provenance;
- validation state and diagnostics.

A feature may be `verified`, `observed`, `inferred`, `opaque`, or `invalid` using the FDM confidence vocabulary. CAM MUST NOT execute an inferred feature without a workflow policy that explicitly permits it and a validation step.

Repeated patterns SHOULD preserve both the pattern definition (spacing, count, direction, origin) and expanded instance geometry when available. Flattening a pattern into unrelated points loses design intent and should be avoided.

## 9. Thickness, material and face semantics

Nominal thickness is a physical quantity with unit and provenance. It MUST NOT be inferred from a bounding box without explicit classification and confidence.

Material assignment MUST reference a material definition or retain an unresolved source value. Material name strings from external systems are not automatically equivalent; normalization requires a governed material identity/mapping.

For panel parts, face semantics SHOULD distinguish:
- front/back or A/B face where known;
- top/bottom in the current manufacturing setup;
- grain/texture direction;
- edge identities and edge-banding attributes.

These labels are not interchangeable. A face designation from a source project may not correspond to machine Z or the current sheet orientation.

## 10. Nesting geometry interface

Nesting consumes a manufacturing profile, not an arbitrary CAD display shape.

The interface MUST provide:
- outer boundary geometry;
- all internal voids that affect collision/clearance;
- part-local coordinate frame;
- allowed rotation domain and grain/texture constraints;
- thickness/material grouping attributes;
- part identity and quantity;
- geometry tolerance and validation status;
- optional keep-out/forbidden regions;
- provenance and geometry revision.

The geometry engine MUST calculate placement clearance from actual boundary geometry, not only axis-aligned bounding boxes. Bounding boxes remain useful for broad-phase acceleration and reporting, not as the final collision/spacing test.

The nesting interface MUST support concave profiles. Holes may be treated as free space only if the nesting policy explicitly allows another part to occupy them and the geometry engine verifies containment and clearance; default behavior should be conservative.

A placement is valid only if transformed profiles and their clearance envelopes do not intersect, and all sheet-edge/margin constraints are satisfied.

## 11. CAM geometry interface

CAM consumes operation-specific geometry linked to the part geometry revision.

Examples:
- outer contour operation references the selected outer boundary and its compensation policy;
- inner contour operation references a specific void boundary;
- drilling operation references a verified hole axis/center and depth;
- pocket operation references a closed region and depth strategy.

A CAM operation MUST record:
- source feature/boundary references;
- geometry revision/fingerprint;
- selected side/face and orientation;
- units and coordinate transforms;
- tolerances and any generated offsets;
- validation status.

If source geometry changes, dependent operation geometry and toolpaths MUST be marked stale or invalidated according to dependency rules. A stale toolpath MUST NOT be released to postprocessing.

## 12. Precision, tolerances and approximation

Every geometric conversion MUST record its tolerance and approximation method. Tolerance is a physical quantity where dimensional; it is not display precision.

The system MUST distinguish:
- source modeling tolerance;
- import conversion tolerance;
- profile validation tolerance;
- nesting clearance;
- CAM machining tolerance;
- postprocessor output/linearization tolerance.

These values have different meanings and MUST NOT be collapsed into one global tolerance.

Where curves are approximated by polylines, the maximum deviation MUST be declared and validated. Approximation error contributes to the total geometry uncertainty used by downstream operations.

## 13. Geometry revisions and dependency invalidation

Every derived manufacturing geometry object MUST reference:
- source geometry revision(s);
- derivation algorithm/provider and version;
- parameter snapshot;
- tolerance;
- resulting geometry fingerprint;
- validation report.

When a dependency changes, derived geometry MUST be marked stale. Recalculation creates a new revision; it MUST NOT silently mutate the historical result.

Stable entity identity and geometry revision are separate: editing a part can preserve its Part ID while changing its geometry revision.

## 14. Acceptance criteria

The geometry contract is ready for implementation only when fixtures demonstrate:
1. Concave outer profiles are represented and validated.
2. Multiple internal holes/voids remain distinct from the outer boundary.
3. Open, self-intersecting, non-planar and degenerate loops are diagnosed.
4. Source-to-part transforms and units are explicit and reproducible.
5. Analytic curves remain analytic where supported; approximation is reported otherwise.
6. Multiple disconnected regions are not silently merged.
7. Grain/texture and face orientation constraints survive import.
8. Nesting collision checks use actual geometry and internal voids under explicit policy.
9. CAM operation geometry retains references to source feature/boundary and revision.
10. Geometry changes invalidate dependent nesting/CAM artifacts.

## 15. Open decisions

- Canonical part-frame axis and face convention.
- Canonical length and angle units.
- Exact curve/topology vocabulary for first CGM release.
- Geometry kernel and exact-curve interoperability.
- Treatment of multipart objects and nested islands in source CAD.
- Whether nested voids may be used for part placement by default.
- Policy for geometry repair and tolerance escalation.
- Edge identity and edge-banding mapping across source formats.
- Representation of curved/non-planar panel parts.
- Which feature classes are trusted from each BAZIS/Rhino import adapter.


## 16. Relationship to the Canonical Geometry Model

This specification defines the manufacturing interpretation of part geometry. The [Canonical Geometry Model](CANONICAL_GEOMETRY_MODEL.md) defines the underlying kernel-independent geometric resources, representations, topology, coordinate frames, tolerance contexts and quality states.

The boundary is:
- CGM owns geometric primitives, curves, topology, planar regions, surfaces, meshes, resource identity/revisions and representation fidelity.
- FDM owns Part Definition, feature identity, material assignment, thickness semantics, manufacturing intent, provenance relations and lifecycle.
- This Part Geometry contract owns the manufacturing profile envelope: designated outer boundary, internal voids, nesting eligibility, manufacturing feature interpretation and operation-specific validity.

A manufacturing profile MUST reference CGM resource IDs and immutable revisions. It MUST NOT duplicate provider-native geometry objects or treat display tessellation as exact manufacturing geometry.

A manufacturing profile's eligibility is derived from CGM representation quality plus profile-specific validation. A CGM resource may be structurally valid but still fail nesting validity (for example, ambiguous loop hierarchy or excessive approximation error relative to required clearance).

Projection, healing, loop closure and profile derivation create new CGM resource revisions and provenance activities. They never rewrite source geometry or mutate the referenced input revision.

The first implementation profile should align with CGM-Panel-2D. Broader B-rep, surface and solid semantics remain future-facing unless required by a confirmed source-import workflow.
