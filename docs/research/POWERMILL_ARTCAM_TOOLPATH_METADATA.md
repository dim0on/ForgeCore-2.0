# PowerMill and ArtCAM Toolpath Metadata — Research Note

**Status:** Research / Draft  
**Version:** 0.2  
**Scope:** Public PowerMill references and structural observations from user-provided ArtCAM and PowerMill CLDATA samples.  
**Related:** [CAM Toolpath IR Specification](CAM_TOOLPATH_IR_SPECIFICATION.md)

## 1. Executive finding

PowerMill is a strong reference for ForgeCore's CAM data model. Its public documentation and API expose toolpaths as structured collections of segments, points, leads, and links, with tool context, strategy/tolerance, feeds and speeds, statistics, and safety results. A separate public technical note describes PowerMill's CLDATA record families, including geometry, motion, process state, workplanes, and postprocessor-oriented extensions.

The newly inspected PowerMill binary `.cut` sample confirms that the file contains repeated toolpath-level metadata and thousands of typed/descriptive records for feed classes, leads, links and segment boundaries. It is not a flat list of XYZ points and is not G-code.

The key lesson is not to copy PowerMill's file format. It is to preserve semantic toolpath structure before controller-specific NC output.

## 2. PowerMill references

### 2.1 Toolpath semantic structure

Autodesk Help documents Toolpath Connections as distinct controls for safe areas, rapid clearances, lead-ins, lead-outs, links, approach and retract moves, and point distribution.

Autodesk's published PowerShape/PowerMill API (`PMToolpath.cs`) exposes:
- strategy and tolerance;
- total cutting length and statistics;
- connections;
- tool name, number, type, diameter, length;
- calculated state and bounding box;
- tool and holder safety across cutting moves, links and leads;
- number of segments, points per segment and segment length;
- point positions and orientation vectors;
- counts of leads and links;
- separate timing statistics for rapid, plunge, ramp, other links/leads, linear cutting and arc cutting.

This indicates a richer object model than a simple ordered point cloud.

### 2.2 Feed and spindle data

Autodesk's Feeds and Speeds help describes:
- tool and stock material context;
- cutting type and operation mode;
- tool/material cutting data;
- coolant modes;
- spindle speed;
- cutting feed and plunging feed;
- feed/tooth and surface speed;
- output of a toolpath type record to the cut file for postprocessor-specific behavior.

The model should distinguish operation defaults from local/segment-level effective values and explicit overrides.

### 2.3 CLDATA

ICAM's public note "CLDATA as used by Autodesk PowerMill" says PowerMill CLDATA broadly conforms to ISO 3592-1978 and ISO 4343-1978. It describes record families for process commands, arcs/splines, motion points, tool vectors, tolerances, tool geometry, workplanes, lead/link/approach/retract descriptions and custom postprocessor metadata.

Of particular relevance, its described custom records can carry rapid, cutting and plunge feed values, toolpath name/type, strategy data, variable-feed indication and other postprocessor directives.

CLDATA is therefore a useful interoperability/reference format, but it should not become ForgeCore's canonical internal representation.

## 3. User-provided ArtCAM .cut samples

Three samples were inspected locally. All headers identify **ArtCAM CL Data Post Processor (metric), V10.4**.

| File | Size | Observation |
|---|---:|---|
| `CON-1234.cut` | 62,217 bytes | Byte-identical to `123.cut` |
| `123.cut` | 62,217 bytes | Byte-identical to `CON-1234.cut` |
| `1234.cut` | 59,778 bytes | Shorter variant |

Visible semantic labels include:
- `Move_Rapid`
- `Move_Plunge`
- `Move_Linear`
- `Move_Arc`
- `Move_Retract`
- `JoinUp`

Separate records visibly identify:
- `Rapid_feed`
- `Plunge_feed`
- `Cutting_feed`

The header and metadata identify a toolpath and a 6 mm end mill. The files are structured CL-style records, not G-code.

The samples are private user-provided production data and are not included in this repository. Only structural findings are recorded.

## 4. User-provided PowerMill binary .cut sample

### 4.1 File-level observations

The supplied `1.cut` was inspected locally as binary data:
- file size: **4,373,216 bytes**;
- the file begins with a structured record stream and contains readable labels encoded as spaced character sequences among binary payloads;
- the header contains the labels `required_ductpost`, `CLDATA_VERSION` and `CLDATA_BRANCH_VERSION`;
- the file contains three separate toolpath blocks, named:
  - `TOOLPATH 1. Draft_1`;
  - `TOOLPATH 2. Draft_180_1`;
  - `TOOLPATH 4. Draft_270`.

This is a binary structured representation, not a plain-text CLDATA listing. The complete binary schema has not been reverse-engineered.

### 4.2 Toolpath-level metadata

The three blocks expose repeated metadata categories:
- toolpath name and program number;
- tool orientation / safe-area definition;
- strategy labels including `Adaptive_area_clear` and `Roughing`;
- toolpath codebase and modification status;
- feedrate type and constant-surface-feed metadata;
- tool geometry and dimensions;
- stock material;
- tolerance;
- stepover and thickness-related values;
- bounding-box text and coordinate-system description;
- cutting length, estimated cutting time and lift count.

The readable tool metadata includes a **10 mm** tool labelled `EM10-R2.5`, tip radius **2.5 mm**, cutting length **25 mm**, and stock material **Aluminium**. The displayed tolerance is **0.25**. These are sample-specific values, not ForgeCore defaults.

### 4.3 Semantic movement and feed labels

The file contains repeated descriptive labels that distinguish movement contexts and feed classes. Across the three blocks, the extracted label counts are:

| Label | Draft_1 | Draft_180_1 | Draft_270 |
|---|---:|---:|---:|
| `Skim_feed` | 300 | 284 | 248 |
| `Plunge_feed` | 299 | 283 | 249 |
| `Cutting_feed` | 299 | 283 | 249 |
| `Rapid_feed` | 1 | 1 | 497 |
| `Link Rapid feed` | 298 | 282 | 0 |
| `Link Rapid` | 0 | 0 | 248 |
| `Approach Rapid feed` | 1 | 1 | 0 |
| `Retract Rapid feed` | 1 | 1 | 0 |
| `Lead In` | 244 | 219 | 198 |
| `Lead End` | 244 | 219 | 198 |
| `Link End` | 298 | 282 | 248 |
| `End` | 267 | 262 | 246 |

The first two toolpaths also contain `Join` / `Join End` records. All three contain a `Toolpath End` marker.

Important interpretation boundary: these are counts of extracted readable labels in the binary record stream. They are **not** yet verified counts of unique geometric segments or points. The association between each label and its binary payload, exact scope/persistence of feed values, and the precise geometry record schema still require controlled decoding.

### 4.4 Safe-area variation

The first two toolpath blocks expose cylindrical safe-area fields (including `SAFEAREACYLRAD`, `SAFEAREACYLPLUNGERAD`, point and axis components). The third exposes plane-based safe-area fields (including `SAFEAREAPLANEDIST`, `SAFEAREAPLANEPLUNGE` and plane-normal components).

This is useful evidence that safe-area geometry/type is explicit toolpath context and can vary between toolpaths. ForgeCore should model safe/retract/approach constraints as typed data, rather than assuming a single universal safe-plane representation.

### 4.5 Toolpath summary values

The file contains these toolpath summary values:

| Toolpath | CUTLEN | CUTTIM | LENGTH | TIME | LIFTS |
|---|---:|---:|---:|---|---:|
| Draft_1 | 34,339.56 | 2,448.85 | 47,541.427 | 0/40/48 | 299 |
| Draft_180_1 | 35,627.58 | 2,453.43 | 47,912.558 | 0/40/53 | 283 |
| Draft_270 | 8,915.51 | 1,082.26 | 16,040.313 | 0/18/02 | 249 |

The file's display formatting uses decimal commas in some text fields and decimal points in others. Units and exact semantics of every summary field must be confirmed before treating them as normalized quantities.

### 4.6 What this sample proves — and does not prove

It provides direct evidence that a production PowerMill cut file carries:
- multiple named toolpaths in one file;
- toolpath-level strategy, tool, stock, tolerance and safe-area context;
- distinct labels for lead/link/end boundaries;
- separate feed-class metadata for skim, plunge, cutting and rapid/link movements;
- per-toolpath summary statistics.

It does **not** yet prove:
- the complete binary record layout or stable numeric record IDs;
- exact association of feed labels with individual motion records;
- whether feed labels encode a value, a state transition, a scope marker, or some combination;
- the exact geometric encoding of lines, circular arcs, helices or splines;
- arc plane, direction, center/radius, sweep and IJK/R output semantics;
- exact units and coordinate transforms for every field;
- the full semantics of the safe-area records.

The supplied file is private production data. It is not included in this repository; only structural findings are recorded.

## 5. What remains to decode

A parser and controlled fixtures are still required to establish:
- exact record field layouts and code meanings;
- numeric encoding and scaling;
- coordinate units and coordinate frame;
- relationship between descriptive move records and following point records;
- exact analytic arc representation and arc direction/plane semantics;
- whether the observed arc labels always correspond to analytic arc geometry;
- feed scope and state persistence;
- whether spindle/coolant/tool-change events are present in other sample types.

Do not infer undocumented meanings from field values or labels alone.

## 6. ForgeCore design consequences

The CAM Toolpath IR should separate:
1. geometric primitive;
2. semantic role/purpose of movement;
3. effective feed/spindle/coolant process state;
4. operation, tool, holder, stock and setup context;
5. safe-area / approach / retract constraints;
6. collision/gouge/tolerance verification;
7. output-specific postprocessor directives.

These are orthogonal dimensions. A lead-in can be an arc, use a specific feed, belong to a profile operation and have a collision status. One overloaded move-type enum cannot express this cleanly.

The PowerMill sample strengthens the requirement for:
- multiple named toolpaths grouped in one CAM artifact;
- typed safe-area geometry;
- explicit lead/link boundaries;
- feed classes beyond just rapid and cutting (at minimum rapid, link-rapid, skim, plunge and cutting);
- per-toolpath summaries and provenance.

Do not reproduce PowerMill's binary format in ForgeCore. Use the observations to validate the machine-independent Toolpath IR.

## 7. References

- [Autodesk PowerMill Help — Toolpath Connections](https://help.autodesk.com/view/PWRM/2026/ENU/?guid=GUID-28887F6E-C072-41AB-BA7E-82153EF86E51)
- [Autodesk PowerMill Help — Feeds and Speeds](https://help.autodesk.com/cloudhelp/2022/ENU/PWRM-ReferenceHelp/files/GUID-8499C426-8BD1-474C-BD33-11C964B8865F.htm)
- [Autodesk PowerMill Help — Editing toolpaths](https://help.autodesk.com/view/PWRM/2025/ENU/?guid=GUID-39AF6A9D-FB76-440F-82B9-22BFA9834A3C)
- [Autodesk open-source API — PMToolpath.cs](https://github.com/Autodesk/PowerShapeAndPowerMillAPI/blob/master/Delcam.ProductInterface.PowerMILL/Classes/PMToolpath.cs)
- [Autodesk — Toolpath Point Parameters PDF](https://damassets.autodesk.net/content/dam/autodesk/external-assets/support-articles/powermill-2024-offline-help-and-macros-and-plugin-documentation/pm-toolpath-point-parameter-functions.pdf)
- [ICAM — CLDATA as used by PowerMill](https://help.icam.com/270/english/cam/kit/powermill/cldata)
