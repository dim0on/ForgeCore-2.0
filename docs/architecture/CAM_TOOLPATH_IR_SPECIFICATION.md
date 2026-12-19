# CAM Toolpath IR — Semantic Motion and Process Metadata

**Status:** Draft architectural contract  
**Version:** 0.1  
**Scope:** Machine-independent CAM toolpath representation and metadata contract. This document does not define a concrete postprocessor architecture or controller dialect.

## 1. Purpose

ForgeCore MUST represent a calculated toolpath as structured manufacturing data, not as G-code text or an untyped list of XYZ points.

Every motion and process-state change MUST retain enough semantic information for a later postprocessor to distinguish the purpose of the move and decide how to encode it for a target controller. This is a foundational CAM contract; it must be established before selecting or implementing postprocessors.

The Toolpath IR is independent of:
- G-code dialect and controller syntax;
- a particular CAM calculation engine;
- a particular machine's postprocessor;
- optional exchange formats such as CLDATA.

## 2. Separation of layers

The model distinguishes four layers:

1. **Machining operation** — user intent and operation parameters (profile, drilling/boring, etc.).
2. **Calculated toolpath** — ordered geometric path and process events generated from a specific operation/setup/tool snapshot.
3. **Semantic motion metadata** — explicit classification and process context attached to each move/event.
4. **NC serialization** — later translation into controller-specific blocks and syntax.

G-code MUST be an output artifact, never the canonical storage format for CAM intent or toolpath semantics. Parsing generated G-code back into the authoritative CAM model is not an acceptable substitute for preserving the IR.

## 3. Semantic motion classification

Each motion segment MUST have a typed motion role. The initial vocabulary includes:

- Rapid positioning / non-cutting traverse;
- Approach;
- Lead-in;
- Plunge / axial entry;
- Ramp entry;
- Cutting pass;
- Lead-out;
- Retract;
- Linking move between cutting regions;
- Repositioning between features or operations;
- Exit / safe return.

The vocabulary MUST be extensible without losing unknown values. A segment may additionally carry a geometric interpolation kind (linear, circular arc, helix, or supported future curve type). Motion role and geometric interpolation are separate properties: for example, a lead-in may be linear or circular.

Do not infer semantic role solely from feed rate, Z direction, or G-code command. The CAM planner/engine must assign the role at generation time, and imported/externally generated toolpaths must declare it or mark it unknown.

## 4. Typed motion and event records

The IR SHOULD use an ordered sequence of typed records, rather than one flat structure with many ambiguous nullable fields.

### 4.1 Motion record

A motion record should contain, as applicable:

- stable segment ID and sequence index;
- start and end machine-independent poses in a declared coordinate frame;
- interpolation geometry: line, circular arc, helix, or an explicitly unsupported/opaque curve;
- semantic motion role;
- operation ID, tool/assembly ID, setup ID and source geometry/feature references;
- cutting/non-cutting classification;
- feed value and feed mode effective for this segment;
- spindle state/speed effective for this segment;
- coolant, extraction, or auxiliary state references where applicable;
- tolerance and provenance/engine metadata.

A pose must be capable of representing XYZ and future rotary axes/tool orientation without changing the meaning of existing fields. Units and coordinate frame must be explicit.

### 4.2 Process-state events

Spindle start/stop/speed changes, feed-mode changes, tool changes, dwell, coolant/auxiliary toggles, and other non-geometric commands MUST be represented as typed events in sequence. They must not be hidden in comments or unstructured strings.

The sequence semantics must define whether a state applies before or after a motion record. The effective process state for every motion must be determinable without parsing controller code.

### 4.3 Safe-area and connection constraints

The IR MUST be able to represent approach/retract and link constraints with an explicit safe-area geometry type. At minimum, the schema must not assume that every safe area is a single horizontal plane: plane-based and cylindrical definitions must be representable, with their parameters, coordinate frame, and validity/diagnostic state. Lead/link boundaries and their movement semantics must remain explicit and must not be collapsed into generic travel moves.

### 4.4 Provenance and diagnostics

Each segment/event SHOULD retain its generating operation, strategy, source feature/geometry references, engine/provider and version, and relevant calculation parameters. Unsupported or ambiguous source data must remain visible as diagnostics; it must not be silently converted into a plausible cutting move.

## 5. Feed and spindle control granularity

Feed rate and spindle speed are not only operation-level settings. The IR MUST permit their values or overrides to vary at any supported segment/event boundary, including:
- rapid/positioning (including separately classified link-rapid, approach-rapid and retract-rapid where the source distinguishes them);
- skim/non-cutting feed moves;
- approach and retract;
- plunge and ramp entry;
- lead-in and lead-out;
- main cutting passes;
- linking and transition moves;
- individual drilling/boring motions.

The model must distinguish commanded values, inherited/effective values, and unset values. It must not silently copy one operation-level feed to every segment when the engine provides more specific values.

This provides later control over cutting conditions in any emitted NC section while keeping operation defaults and local overrides traceable.

## 6. Arc geometry and output encoding

An arc MUST be stored canonically as geometric data, not as a preformatted G-code fragment. The canonical representation must identify:
- start and end points;
- center or equivalent geometric definition;
- plane/orientation and clockwise/counterclockwise direction;
- sweep/major-vs-minor arc semantics where needed;
- helical axis displacement when applicable;
- numeric tolerance and validity status.

The later NC serializer must be able to encode the same canonical arc using either:
- **IJK center offsets**, with the target controller's incremental/absolute center convention explicitly selected; or
- **R radius notation**, with unambiguous sweep handling and controller constraints.

The choice of IJK versus R is an output-encoding decision, not a change to the stored geometry. If a target controller cannot represent an arc within its supported constraints/tolerance, the postprocessing stage must reject it or apply an explicitly configured and diagnosed linearization. It must not silently alter geometry.

## 7. Ordering, continuity and modal state

The ordered IR sequence must preserve:
- path continuity and segment order;
- operation dependencies and safe sequencing;
- tool and setup context;
- process-state transitions;
- coordinate frame and units;
- modal state needed to interpret each move.

Any optimization/reordering must operate on semantic records and preserve dependency and safety constraints. It must not reorder raw G-code lines.

## 8. Persistence, revisioning and invalidation

A calculated toolpath is an immutable result tied to a snapshot of:
- source geometry and its revision;
- manufacturing features/operation definitions;
- machining setup and coordinate systems;
- tool assembly and material/stock;
- machine capability assumptions used during calculation;
- CAM engine/provider and version;
- calculation parameters and relevant defaults.

Changing any dependency that affects the toolpath marks the result stale and requires recalculation or explicit revalidation. A generated NC program must additionally record the exact Toolpath IR revision and the postprocessor identity/version/configuration used to create it.

## 9. Relationship to BAZIS source data

The legacy ForgeCore repository contains a BAZIS importer that currently preserves source paths/offsets and raw/diagnostic data for Cuts, including contour and trajectory blob lengths/counts. The current research explicitly states that the semantics of all Cuts/Trajectory data and reference DXF layers are not yet proven.

Therefore:
- BAZIS trajectory blobs are source evidence, not automatically trusted Toolpath IR;
- decoded geometry and process semantics must be validated against representative BAZIS outputs and reference NC/DXF artifacts;
- unknown trajectory fields/blobs must be preserved losslessly and surfaced in diagnostics;
- no undocumented BAZIS field should be assigned a CAM meaning by guesswork.

## 10. Scope boundary: postprocessors

This specification defines the data contract required by future postprocessors. It does NOT select:
- a postprocessor plugin architecture;
- a scripting language or template system;
- a G-code parser/emitter implementation;
- a particular NCStudio or PathMaster dialect;
- a universal safe-start/end sequence.

Those decisions belong to a separate postprocessor design phase. The initial output target is the G-code accepted by the existing NCStudio 5.5.60 machine setup, verified against known-good programs and controlled machine tests. PathMaster must have its own verified target profile. “Standard G-code” is not treated as proof of interchangeability.

## 11. Initial acceptance criteria

The Toolpath IR design is acceptable only when tests demonstrate that:

1. Every motion can be classified as cutting/non-cutting and by semantic role, or explicitly marked unknown.
2. Linear, circular and helical geometry can be represented without embedding G-code text.
3. Per-segment feed and spindle changes survive serialization/deserialization.
4. Process-state events retain deterministic ordering relative to motion.
5. The same canonical arc can be encoded as IJK and R without changing its geometry.
6. Unsupported controller arc capabilities produce explicit diagnostics/rejection or configured linearization.
7. Toolpath provenance identifies operation, source geometry, tool/setup snapshot and engine version.
8. Changing a relevant input invalidates the dependent toolpath and any NC artifact derived from it.
9. Unknown BAZIS trajectory payloads remain preserved and are not misrepresented as validated operations.

## 13. Reference research: PowerMill and ArtCAM CLDATA

### 13.1 PowerMill is a design reference, not a schema to copy blindly

Public PowerMill documentation and Autodesk's published PowerShape/PowerMill API provide useful evidence for a mature toolpath model:

- Toolpath connections distinguish safe areas, rapid clearances, leads, links, approach, retract, and point distribution.
- Toolpath editing supports segment-level operations, including changing start/end points and editing selected regions.
- The API exposes toolpath segment counts, point counts per segment, segment lengths, point positions and orientation vectors, as well as counts of leads and links.
- Toolpath metadata includes strategy, tolerance, associated tool, tool number/type/diameter/length, calculated state, bounding box, and safety results for tool and holder across cutting moves, links, and leads.
- Statistics distinguish rapid, plunge, ramp, other lead/link moves, linear cutting moves, and arc cutting moves.
- Feeds and Speeds documentation describes tool/material cutting data, spindle speed, cutting feed, plunge feed, coolant modes, and a toolpath "Type" that can be emitted into the cut file for postprocessor-specific behavior such as smoothing tolerance.

This supports a model in which a toolpath is composed of semantically meaningful segments and connections, with geometry, process state, tool context, and verification metadata. ForgeCore should adopt the underlying concepts while keeping its own stable, typed, machine-independent schema.

### 13.2 CLDATA reference

A publicly available technical description, "CLDATA as used by Autodesk PowerMill" (ICAM), states that PowerMill CLDATA broadly conforms to ISO 3592-1978 and ISO 4343-1978, and documents record families for:
- process/control records (for example feedrate, spindle, coolant, tool load and comments);
- geometry records for circles/arcs and B-splines;
- motion records containing tool position points and, in MULTAX mode, orientation/tool-vector data;
- tolerance and tool-information records;
- workplane records;
- descriptive records for lead-in/out, links, approach, retract, and rapid groups;
- vendor-specific records carrying additional postprocessor data, including rapid/cutting/plunge feed values, toolpath identity/type, strategy information, and variable-feed indication.

This is strong evidence that the desired separation of geometry, semantic motion context, process state, and postprocessor metadata is an established CAM practice. It does not mean ForgeCore should persist PowerMill's CLDATA as its native model. CLDATA should be treated as an interoperability/reference format and, if implemented, an adapter boundary.

### 13.3 Analysis of the supplied ArtCAM samples

Three user-provided `.cut` samples were inspected locally. Their headers identify them as **ArtCAM CL Data Post Processor (metric), V10.4**.

Observed facts:
- `CON-1234.cut` and `123.cut` are byte-for-byte identical.
- `1234.cut` is a shorter variant with fewer records.
- The samples contain explicit descriptive records for `Move_Rapid`, `Move_Plunge`, `Move_Linear`, `Move_Arc`, `Move_Retract`, and `JoinUp`.
- Separate custom/postprocessor records visibly name `Rapid_feed`, `Plunge_feed`, and `Cutting_feed`, with numeric payloads.
- Toolpath metadata includes a toolpath name/description and a 6 mm end-mill label.
- The files contain typed integer/real/string record structures and coordinate payloads; they are not controller G-code.

Interpretation limits:
- The record labels and payloads are useful evidence of semantic segmentation and feed categories.
- Exact field offsets, numeric scaling, coordinate units/frames, record code meanings, arc parameterization, and the relationship between descriptive records and subsequent coordinate records still require a formal parser and controlled test fixtures.
- The presence of a `Move_Arc` label is not, by itself, proof that every arc is represented as an analytic circle rather than sampled points; inspect the associated geometry records before deciding.
- The supplied files are user production samples and are not copied into the public repository. Only structural findings are recorded here.

### 13.4 Architectural conclusions

ForgeCore MUST preserve the following distinctions, which are visible in the PowerMill and ArtCAM approaches:

1. **Path geometry** — canonical line/arc/helix or other supported curve representation.
2. **Semantic move class** — rapid, approach, plunge, ramp, cutting, lead-in, lead-out, link, retract, reposition, join, and other explicit roles.
3. **Process state** — effective feed, spindle, coolant/auxiliary states and their transitions.
4. **Operation/tool context** — operation family, strategy, tool/holder, material and setup.
5. **Verification context** — tool/holder collision and gouge status, tolerance, diagnostics, and calculation provenance.
6. **Postprocessor directives/extensions** — typed, scoped, versioned data for output-specific behavior; these must not be mixed into geometric meaning.

A segment should support multiple semantic dimensions rather than one overloaded enum. For example, "lead-in" describes the purpose of a move, while "arc" describes its geometry and "cutting feed" describes its process state.

### 13.5 Public reference links

- Autodesk PowerMill Help — [Toolpath Connections](https://help.autodesk.com/view/PWRM/2026/ENU/?guid=GUID-28887F6E-C072-41AB-BA7E-82153EF86E51)
- Autodesk PowerMill Help — [Feeds and Speeds](https://help.autodesk.com/cloudhelp/2022/ENU/PWRM-ReferenceHelp/files/GUID-8499C426-8BD1-474C-BD33-11C964B8865F.htm)
- Autodesk PowerMill Help — [Editing toolpaths](https://help.autodesk.com/view/PWRM/2025/ENU/?guid=GUID-39AF6A9D-FB76-440F-82B9-22BFA9834A3C)
- Autodesk open-source API — [PMToolpath.cs](https://github.com/Autodesk/PowerShapeAndPowerMillAPI/blob/master/Delcam.ProductInterface.PowerMILL/Classes/PMToolpath.cs)
- Autodesk PDF — [Toolpath Point Parameters](https://damassets.autodesk.net/content/dam/autodesk/external-assets/support-articles/powermill-2024-offline-help-and-macros-and-plugin-documentation/pm-toolpath-point-parameter-functions.pdf)
- ICAM technical note — [CLDATA as used by PowerMill](https://help.icam.com/270/english/cam/kit/powermill/cldata)

## 14. Open design questions for the implementation phase

- Exact axis/pose model for the first 3-axis routers and later rotary machines.
- Whether feed and spindle are represented as explicit state events, per-motion effective values, or both (the contract should support both views).
- Arc plane conventions and support for full circles, helical arcs and controller-specific radius limitations.
- Which source CAM engines expose semantic move types and which require conservative inference/diagnostics.
- Exact NCStudio 5.5.60 and PathMaster capabilities, established from working programs and machine documentation.


## 15. Minimum logical object model (draft contract)

This section defines the minimum logical entities that the implementation must be able to persist. It is intentionally technology-neutral and does not prescribe JSON, database tables, class names, or a binary encoding.

### 15.1 CAM artifact and toolpath collection

A calculated CAM artifact MUST be able to contain an ordered collection of independently identified toolpaths. Each toolpath has its own:
- stable ID and human-readable name;
- source operation and setup references;
- tool/holder assembly reference;
- strategy and calculation parameters;
- stock/material and coordinate-frame context;
- tolerance and safe-area/connection definitions;
- ordered motion/event sequence;
- calculation status, diagnostics and summary statistics.

A single artifact must not assume a single toolpath, one tool, or one safe-area definition. This follows directly from the supplied PowerMill sample, which contains three named toolpath blocks with their own metadata.

### 15.2 Motion segment

A motion segment MUST expose these independent properties:
- identity/order: `segment_id`, `sequence_index`;
- geometry: `primitive_kind`, start/end pose, and primitive-specific parameters;
- intent: `motion_role` and `cutting_classification`;
- process: commanded/effective feed, feed mode, spindle state/speed and applicable auxiliary states;
- context: operation, tool assembly, setup and source-feature references;
- quality: tolerance, validity, collision/gouge status and diagnostics;
- provenance: generating engine/provider/version and parameter snapshot reference.

The model must preserve both the raw source classification and ForgeCore's normalized classification. If a source label cannot be mapped confidently, retain it as an opaque source value and set the normalized role to `unknown`; do not silently map it to `cutting` or `rapid`.

### 15.3 Process values and scope

Feed and spindle values MUST support explicit scope:
- operation default;
- toolpath default;
- segment-local override;
- event/state transition;
- unknown/inherited-from-source.

For every segment, the implementation must be able to resolve the effective value while preserving where it came from. A value inherited from an operation default must remain distinguishable from a value explicitly assigned to that segment. Feed categories such as skim, plunge, cutting, rapid and link-rapid are semantic source categories; they must not automatically be collapsed into one generic feed field or equated with controller G-code modes.

### 15.4 Safe areas and connections

Safe-area definitions MUST be typed geometric objects, not a single scalar height. The initial logical types must include:
- plane: frame/normal/distance or equivalent plane definition;
- cylinder: frame/axis/radius and any source-defined plunge radius;
- opaque/unsupported: original source payload plus diagnostics, when the importer cannot safely interpret a source definition.

Approach, retract, lead-in, lead-out and link definitions must reference the relevant safe-area/connection context. A machine-independent toolpath may retain source safe-area intent, while machine-specific verification determines whether that intent is feasible on a selected machine/setup.

### 15.5 Import fidelity and confidence

Every imported semantic item MUST carry an interpretation status:
- `verified`: mapping established by documentation and/or controlled fixtures;
- `observed`: label/field observed in a sample, exact semantics not fully verified;
- `inferred`: mapping inferred from context and explicitly marked as such;
- `opaque`: preserved but not interpreted;
- `invalid`: malformed or contradictory source data.

The importer must preserve original source records or a lossless reference to them wherever practical. It must not upgrade `observed` or `inferred` data to `verified` merely because the file parses successfully.

### 15.6 Summary statistics

Toolpath summary metrics (cut length, total path length, estimated cutting time, total time, lift count, and any source-specific statistics) MUST be stored with:
- source/provider;
- source field name;
- unit or `unknown`;
- interpretation status;
- whether the value is source-reported or ForgeCore-recomputed.

Do not assume undocumented fields such as `CUTLEN`, `CUTTIM`, `LENGTH`, or `TIME` have universal units or identical semantics across CAM systems.
