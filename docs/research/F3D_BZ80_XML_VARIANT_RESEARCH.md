# BAZIS .f3d — BZ80/ZLIB/XML Variant Research

**Status:** Single-sample structural research; no production adapter or semantic compatibility claim  
**Evidence:** One privately supplied .f3d sample, inspected locally on 2026-12-20  
**Privacy:** The source file, source hash, product label, dimensions, material names, coordinates and binary payloads are intentionally not included in this repository.

## 1. Decision summary

The inspected .f3d sample does **not** use the BZ85 Header/Document envelope handled by the current B3D/FR3D reader. Its first four bytes are the ASCII signature BZ80; the remaining bytes form one ZLIB stream. Decompression consumes the complete stream and produces a UTF-8 XML document with a BOM and root element Document. The document declares VersionMajor=8 and VersionMinor=7.

This is a distinct observed .f3d container variant. Earlier ForgeCore 1.0 archive research reported two other .f3d samples that parsed as BZ85 Header/Document containers. The combined evidence means .f3d must be treated as a **multi-variant file family**, not as one proven container layout. A future dispatcher must identify and validate the exact variant before selecting a reader. The BZ85 reader must not be used for this BZ80 sample.

The XML content strongly supports a hardware-definition / fitting-package interpretation for this sample: it contains Article, FurnList and Model sections, a keyed furniture-list entry, installation-hole data, transforms, contours and an opaque triangulation payload. This is sample-specific evidence, not a complete definition of every .f3d file or a verified BAZIS domain specification.

## 2. Container observations

| Item | Observation | Boundary |
|---|---|---|
| Signature | BZ80 | Observed in one sample only |
| Compression | One ZLIB stream begins immediately after the four-byte signature | No BZ85 Header/Document marker observed |
| Stream boundary | ZLIB decoder reached end-of-stream with no unused trailing bytes | Does not establish malformed-input behavior across versions |
| Decompressed content | UTF-8 XML with BOM; root Document | XML schema is not available |
| Declared XML version | Major 8, minor 7 | Exact BAZIS product/build meaning is unknown |
| Thumbnail | Base64-encoded PNG, observed dimensions 128×128 | Presentation asset; not a geometry source |

The source file remained private and read-only. No source bytes or embedded payloads were copied into the repository.

## 3. XML document structure

The root document contains these direct sections:

- VersionMajor, VersionMinor;
- Thumbnail;
- Article;
- Estimate;
- FurnList;
- Model;
- Lights;
- Camera;
- HardwareKey;
- Undo.

Estimate is empty in this sample. Lights, Camera and Undo appear to carry presentation/session or editing state, but their semantics are not established here.

### 3.1 Article

Article contains:

- Name, ID, Color;
- DatumMode;
- LDistance, LDistance.Min, LDistance.Max;
- RotationList, containing 26 nested Obj entries with ID values.

The exact meaning of datum mode, distance parameters and the rotation list is not yet verified. The rotation list must be preserved as an ordered source collection; its IDs must not be reinterpreted as ownership or placement relationships without controlled evidence.

### 3.2 FurnList

FurnList contains one keyed entry in this sample. Its fields include:

- Name, FastID, DatumMode, Color;
- LAngle, LAngle.Min, LAngle.Max;
- MinX, MinY, MinZ, MaxX, MaxY, MaxZ;
- Holes;
- TriData;
- RotTriIndex, RotHoleIndex.

The key and FastID are source identifiers, not yet proven globally stable identifiers. The bounding values are preserved as source values; their units and coordinate frame are not confirmed.

Holes contains 12 records. Each record carries X, Y, Z, DirX, DirY, DirZ, Radius, Depth and DrillMode. Direction is explicit as a three-component vector in this collection. The vector convention, units, drill-mode enumeration and relation to model-local/world coordinates remain unverified.

TriData is a Base64-encoded binary payload (806,136 decoded bytes in this sample). Its internal encoding, topology, coordinate frame, units and relationship to Model objects are unknown. It remains opaque. RotTriIndex and RotHoleIndex are raw source values only.

### 3.3 Model

Model contains 36 direct Obj entries in this sample:

| Observed Type text | Direct object count |
|---|---:|
| Extrusion | 19 |
| Hole | 12 |
| Panel | 2 |
| Bool | 2 |
| Limits | 1 |

These are literal source type labels, not yet approved FDM entity classes.

Observed object fields include:

- identifiers and display labels: ID, Name, and in some cases ArtPos;
- transforms: Trans with some combination of X, Y, Z, Rx, Ry, Rz, Ang;
- material and size fields: Mat, Thickness, Thick, TexDir;
- drilling fields on Hole: DirZ, Radius, Depth, DrillMode;
- contour data: Contour;
- nested boolean operands: Objs under Bool.

A Bool object contains nested Obj entries, including another Bool and an Extrusion in the observed sample. Preserve this nested structure and source order; do not infer a complete Boolean evaluation model from the XML tree alone.

### 3.4 Contour primitives

The observed Contour collections contain three literal child element names:

| Element | Observed fields | Conservative interpretation |
|---|---|---|
| L | x1, y1, x2, y2 | Line-like 2D segment candidate |
| A | Cx, Cy, x1, y1, x2, y2, and in some cases Dir | Arc-like 2D segment candidate |
| C | x, y, Rad | Circle-like primitive candidate |

The sample contains 265 L, 247 A and 18 C elements across top-level model contours. These names and fields are strong structural evidence for explicit planar contour geometry, but closure rules, direction convention, angle interpretation, coordinate frame, units and transform application order remain unverified. Preserve raw values and sequence; do not yet promote these records to canonical geometry.

## 4. Cross-section differential observation

The 12 Model objects whose Type is Hole have exact coordinate matches with the 12 entries in FurnList/Holes. For all 12 pairs, the observed X, Y, Z, Radius, Depth and DrillMode text values match exactly.

This is a useful internal consistency signal and a candidate differential fixture. However, the FurnList/Holes records do not expose the corresponding Model/Obj/ID in the inspected structure. Coordinate/value equality is not an explicit source relationship and must not be promoted to an ID link or ownership edge. Direction-vector conventions also require independent validation against each model transform.

## 5. Geometry and domain implications

The sample contains at least three distinct geometry representations or levels:

1. Model contour primitives (L, A, C) associated with object records;
2. object transforms, material/size fields and nested Bool structures;
3. the opaque FurnList/TriData binary payload.

These must remain separate until their relationship is verified. In particular:

- do not assume TriData is a direct serialization of all Model contours;
- do not assume Panel, Extrusion, Hole or Bool map one-to-one to FDM classes;
- do not infer units or world/local coordinate conventions from plausible numeric values;
- do not turn hole definitions into CNC drilling operations without verified datum, direction, depth, access side and feature-to-component association;
- distinguish reusable hardware definitions, model geometry, installation-hole requirements and placed hardware occurrences in the future domain model.

A likely future domain boundary is a hardware-definition package with a geometry resource and explicit installation requirements. The exact domain object model should be designed only after more than one controlled sample and independent reference checks.

## 6. Required BZ80/XML verification cases

| ID | Scenario | Required result |
|---|---|---|
| F3D-BZ80-01 | BZ80 signature dispatch | Select only the BZ80/XML candidate reader; never route to the BZ85 Header/Document parser. |
| F3D-BZ80-02 | ZLIB stream boundary | Require a complete stream and reject trailing bytes. |
| F3D-BZ80-03 | Truncated/corrupt ZLIB | Reject with a bounded diagnostic; publish no partial observation. |
| F3D-BZ80-04 | XML BOM, encoding and root | Decode only supported encoding and validate the Document root. |
| F3D-BZ80-05 | XML malformed/oversized input | Reject malformed XML and enforce decompressed-size and parser resource limits. |
| F3D-BZ80-06 | Version fields | Preserve major/minor values; do not infer a BAZIS build or compatibility range from them alone. |
| F3D-BZ80-07 | Article rotation list | Preserve source order and IDs; do not infer ownership or rotation semantics. |
| F3D-BZ80-08 | FurnList hole records | Preserve position, direction vector, radius, depth and raw drill mode with source locators. |
| F3D-BZ80-09 | Model hole differential | Compare Model/Hole and FurnList/Holes values; do not create an explicit relationship from coordinate equality alone. |
| F3D-BZ80-10 | Model transforms | Preserve all transform components and establish order, units, frame and handedness using controlled variants. |
| F3D-BZ80-11 | Contour primitives | Preserve L/A/C fields and sequence; validate closure, direction and geometry against an independent reference. |
| F3D-BZ80-12 | Nested Boolean objects | Preserve nesting and order; do not evaluate or flatten Boolean geometry without a validated rule. |
| F3D-BZ80-13 | TriData payload | Preserve exact bounded bytes, length and hash; keep opaque until a payload-specific decoder is independently verified. |
| F3D-BZ80-14 | Missing/unknown fields | Preserve unknown fields and distinguish absent, empty and explicit values. |
| F3D-BZ80-15 | Cross-variant isolation | BZ80/XML fixtures and BZ85/tree fixtures use distinct adapter identities, schemas where necessary and compatibility profiles. |

These are planned tests, not completed tests. One sample is enough to identify a distinct candidate container path, not to certify parser or semantic compatibility.

## 7. Adapter boundary and implementation sequence

Treat .f3d as a format family with explicit variant detection:

- **BZ85/tree candidate:** the two archive samples previously reported to pass BZ85 Header/Document parsing. Keep their compatibility protocol scoped to that observed subfamily.
- **BZ80/XML candidate:** this sample's four-byte BZ80 signature followed by a ZLIB-compressed XML document. Implement as a separate read-only transport/XML adapter only after a cleared fixture set is approved.

A future dispatcher should:

1. fingerprint the immutable source;
2. identify an exact supported container signature without extension-only routing;
3. invoke the matching bounded decoder;
4. emit a source-bound raw observation envelope with a variant-specific adapter ID/version;
5. preserve unknown sections and binary payloads as opaque;
6. leave semantic mapping, geometry decoding and FDM assembly to separate evidence-gated stages.

Do not combine BZ80 and BZ85 parsing into one permissive parser. Do not silently fall back from one variant to another after a parse error. No private source bytes, embedded binary payloads, product labels, production dimensions, material names or source hash from this sample may be committed.

## 8. Decision

The supplied sample materially changes the .f3d research direction: it establishes a second observed container candidate and provides concrete evidence that the file can carry hardware-oriented metadata, installation-hole data and structured model geometry. The next safe step is a variant-aware intake design and controlled fixture plan—not a geometry decoder or a production-ready hardware importer.
