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

### 4.3 Provenance and diagnostics

Each segment/event SHOULD retain its generating operation, strategy, source feature/geometry references, engine/provider and version, and relevant calculation parameters. Unsupported or ambiguous source data must remain visible as diagnostics; it must not be silently converted into a plausible cutting move.

## 5. Feed and spindle control granularity

Feed rate and spindle speed are not only operation-level settings. The IR MUST permit their values or overrides to vary at any supported segment/event boundary, including:
- rapid/positioning;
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

## 12. Open design questions for the implementation phase

- Exact axis/pose model for the first 3-axis routers and later rotary machines.
- Whether feed and spindle are represented as explicit state events, per-motion effective values, or both (the contract should support both views).
- Arc plane conventions and support for full circles, helical arcs and controller-specific radius limitations.
- Which source CAM engines expose semantic move types and which require conservative inference/diagnostics.
- Exact NCStudio 5.5.60 and PathMaster capabilities, established from working programs and machine documentation.
