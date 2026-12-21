# ForgeCore 2.0 — Production Part Model and Manufacturing Entity Catalog

**Status:** Draft / proposed baseline  
**Version:** 0.1  
**Last updated:** 2026-12-21  
**Document class:** FDM domain catalog

## 1. Purpose and authority

This document defines the first coherent production-oriented domain model for a ForgeCore Part Definition. It expands the manufacturing concepts in [FDM_SPECIFICATION.md](FDM_SPECIFICATION.md) into a governed vocabulary suitable for BAZIS/Rhino intake, validation, Nesting, CAM planning and traceability.

It is a logical domain contract, not a serialization schema, implementation class hierarchy, CAD feature tree, geometry-kernel model or CAM strategy library. It is subordinate to FDM and [CANONICAL_GEOMETRY_MODEL.md](CANONICAL_GEOMETRY_MODEL.md). CGM owns geometric representations and topology; this catalog owns their manufacturing meaning and references.

The first release is manufacturing-first. It must represent ordinary sheet parts and complex machined parts without requiring every capability before the first Nesting release.

Normative terms MUST, MUST NOT, SHOULD, SHOULD NOT and MAY have their usual requirements meaning. Exact stable type/property identifiers and wire schemas are assigned through the FDM registry after review.

## 2. Fundamental separation of concerns

A production part is represented through distinct but linked layers:

1. **Part identity and production context** — what physical/design part this is, its instances, revisions and job use.
2. **Geometry and topology (CGM)** — what shape exists: solids, surfaces, curves, planar regions, boundary loops, holes, pockets and profile surfaces.
3. **Physical/manufacturing semantics (FDM)** — which side is Face A/B, which boundary segment is an edge/end, which material or finish belongs there, and which geometry has a manufacturing role.
4. **Manufacturing features** — recognized or authored characteristics such as holes, pockets, slots, cutouts, profiles and machining allowances.
5. **Manufacturing operations** — actions intended to create or modify the workpiece, such as drilling, routing, milling, sawing or engraving.
6. **CAM execution data** — operation plans, tool assignments, setups, toolpaths, verification and NC artifacts.

These layers MUST NOT be collapsed into one generic feature object.

Examples:
- A cylindrical void in the solid is geometric topology; a recognized hinge-cup hole is a Manufacturing Feature; a drilling/milling action is a Manufacturing Operation; its trajectory is a CAM Toolpath.
- A curved boundary is geometry; its assignment as a finished perimeter edge is manufacturing semantics; edge banding or profile milling is a process/operation.
- A carved facade profile is surface/solid geometry; its designation as a front-face design profile is a semantic feature; roughing/finishing toolpaths are CAM results.

No downstream consumer may silently promote a geometric observation or inferred feature into a validated operation.

## 3. Core entity catalog

| Entity concept | Responsibility | Owns/references |
|---|---|---|
| Part Definition | Reusable manufactured/design part identity | Geometry sets, physical-face semantics, material assignments, manufacturing features, operation references |
| Part Occurrence | A specific use/quantity instance in an assembly or Production Job | Part Definition, occurrence transform, quantity/instance context |
| Production Job | Manufacturing order/batch and revision boundary | Part occurrences, job-level overrides, stock/nesting/CAM release references |
| Material Definition | Material identity and typed physical/production properties | Material grade, core/substrate class, nominal properties |
| Stock Definition | Available sheet/blank/stock specification | Material, thickness, dimensions, usable boundary, grain and stock-face semantics |
| Finish/Layer Definition | Material or treatment applied to a physical face or edge | Material/treatment identity, thickness, ordering and application semantics |
| Part Geometry Set | Named semantic grouping of CGM resources for a part | Primary shape, manufacturing boundary, face/profile/feature geometry refs |
| Physical Face Assignment | Stable manufacturing-side identity and mapping to geometry/frame | Face A/B, local frame, finish stack, texture direction, face-specific feature refs |
| Boundary Loop / Edge Assignment | Manufacturing interpretation of a CGM boundary segment or range | Perimeter/internal loop, segment mapping, edge material/treatment |
| Manufacturing Feature | Recognized/authored workpiece characteristic | Geometry refs, physical side, depth/extent, source and confidence |
| Manufacturing Operation | Intended process action | Target feature/geometry, operation parameters, tool/setup requirements |
| Manufacturing Setup Reference | Context for accessible side/orientation and workholding | Setup identity, reference frame, face accessibility, machine-neutral constraints |

A Part Definition MUST remain distinct from each Part Occurrence. Repeated quantity instances share the definition but have distinct occurrence/production identities. Nesting placements are not part geometry and do not mutate the Part Definition.

## 4. Part geometry composition

### 4.1 Geometry resources and named roles

A Part Definition references immutable CGM geometry resources by ID and revision. It SHOULD group them in a Part Geometry Set with explicit roles, rather than relying on file order, display names or kernel object indices.

Initial geometry roles include:
- primary finished shape / solid;
- manufacturing blank or stock envelope;
- nominal dimensional envelope;
- actual geometric bounds;
- outer manufacturing boundary;
- internal loops, holes and void boundaries;
- Face A and Face B surface/region references;
- edge/perimeter boundary curves and wall surfaces;
- face-profile curves, surfaces or solids;
- pocket floors, pocket walls and slot/relief geometry;
- auxiliary or opaque source geometry retained for traceability.

A role is semantic metadata over a CGM reference; it does not replace CGM geometry kind, topology, coordinate frame, quality or revision.

### 4.2 Dimensions and bounding containers

The model distinguishes:
- **Nominal dimensions** — authored/imported design dimensions such as length, width and thickness.
- **Actual bounds** — derived extents of a specific geometry revision in a declared frame.
- **Manufacturing envelope** — an authored or derived envelope used for stock, clamping, machining or inspection.
- **Bounding container** — an axis-aligned or oriented bounding box used for broad-phase filtering, display, reporting or acceleration.

A bounding box MUST NOT be the source of truth for the part contour, collision, machining geometry or finished shape. It is derived data tied to a geometry revision, frame and calculation method. If source dimensions disagree with measured geometry, both values and the discrepancy must be preserved and diagnosed.

Thickness is a typed quantity with a declared direction/frame and tolerance. For non-uniform or sculpted parts, a single nominal thickness may be insufficient; local thickness or a thickness field must be represented explicitly rather than forced into a scalar.

### 4.3 Contours, loops and non-rectangular geometry

A manufacturing boundary references CGM planar regions, wires or curves with explicit loop topology and frame. It may be rectangular, polygonal, concave, curved, multi-loop or contain islands/voids.

The model MUST NOT assume four straight edges. A perimeter is a boundary loop composed of ordered boundary segments; each segment may be line, arc, spline or another supported curve. Internal loops and cutouts remain distinct from the outer loop.

A source CAD face/edge ordinal or provider-native topology index MUST NOT become a persistent FDM identity. Persistent references use CGM-owned identities and explicit correspondence. If correspondence is ambiguous after topology edits, affected semantic assignments become unresolved/stale rather than being rebound by index.

### 4.4 2D, 2.5D and 3D scope

The production model MUST be capable of referencing:
- planar 2D contours and regions for panel nesting;
- 2.5D geometry with variable-depth pockets, slots, steps, counterbores, grooves and reliefs;
- 3D solids, B-rep surfaces, freeform/NURBS surfaces and mesh representations where needed for carved or sculpted parts;
- curved cutouts and non-planar boundaries when supported by the source and CGM provider.

The first Nesting implementation may consume only a validated planar manufacturing region. This is a consumer limitation, not a limitation of Part Definition or CGM. A part with a non-planar or ambiguous nesting projection must be reported as unsupported/needs-review for that workflow; it must not be flattened or approximated silently.

## 5. Physical sides, local frames and orientation

### 5.1 Physical Face A and Face B

For a board/panel-like part, Face A and Face B identify the two physical sides of the manufactured blank. They are semantic identities, not arbitrary B-rep face IDs, screen directions, top/bottom labels or source-format booleans.

Each face assignment SHOULD carry:
- stable face identity within the Part Definition;
- a face-local coordinate frame and explicit normal/orientation;
- reference CGM surface/region geometry where resolved;
- face state: known, unknown, equivalent or asymmetric for a declared set of properties;
- finish/layer stack;
- texture/grain direction and its frame;
- face-specific manufacturing feature/operation references;
- source mapping, provenance, confidence and diagnostics.

The local frame convention and mapping from imported source-side vocabulary to Face A/B must be explicit per adapter/profile. An importer MUST NOT infer polarity from field names, child order, UI color, a Boolean argument or current display orientation without controlled evidence. Unresolved mapping remains unknown.

For a genuinely 3D part without two meaningful board sides, the model may define manufacturing access faces/setups and semantic surface regions; it MUST NOT force arbitrary B-rep faces into Face A/B.

### 5.2 Physical flip versus in-plane transform

Three transformations are distinct:
- in-plane rotation of the part in its manufacturing plane;
- in-plane reflection/mirror;
- physical flip that exchanges which physical side faces the reference direction and changes the 3D orientation/setup.

A physical flip MUST be represented as an explicit placement/setup transform and face mapping. It is not a Boolean display flag and is not equivalent to a 2D mirror. The transformation must update face-up identity, texture/grain vector, feature accessibility and setup assumptions.

A manual flip after Nesting creates a new placement revision. It triggers revalidation of stock-face/finish compatibility, grain restrictions, face-bound machining and setup accessibility. Dependent CAM, simulation and NC artifacts become stale where their assumptions changed.

### 5.3 Face profile and reverse-side processing

A part may have zero, one or multiple profile geometries associated with either physical side. A front profile is a semantic designation, not a restriction to one curve or one operation. Profiles may comprise multiple curves, surfaces, regions or solid modifications.

Reverse-side processing is represented by explicit Face B feature/operation associations and setup/access requirements. Examples include hinge-cup bores, mounting holes, counterbores, pockets, grooves and additional milling. The model preserves whether a feature is through, blind, side-specific or direction-sensitive when known.

## 6. Perimeter edges, ends and edge treatments

The universal model uses boundary loops and boundary segments, not a fixed four-edge enum. A rectangular panel adapter may map its four sides to convenient named directions, but that is an adapter/profile projection and not the canonical model.

An Edge Assignment references:
- the owning part and relevant boundary loop;
- one or more stable CGM boundary-segment references or a parameterized range on a curve;
- the physical boundary/wall role;
- assigned edge material or treatment stack;
- overhang/allowance and trimming semantics where known;
- provenance and mapping confidence.

Edge material may differ by segment, and one segment may have multiple layers/treatments. A curved edge or internal cutout wall may also receive an assignment. A material assignment to an edge MUST NOT be inferred merely from proximity or source list order.

For imported formats that expose only four edge slots, retain those source slots and their mapping evidence. Do not fabricate segment-level precision that the source does not provide.

## 7. Materials, substrates and finish stacks

### 7.1 Core material and stock

The Part Definition references a Material Definition for its substrate/core where known. Material identity is not a display string; use a stable catalog identity or explicit unresolved source identity. The model should support material grade, density, physical properties, nominal thickness, dimensional tolerances, grain/texture direction, machinability and compatibility constraints as these become required.

Stock Definition describes the physical stock resource from which one or more parts may be produced. It includes stock material, thickness, dimensions/shape, usable boundary, stock-face state and mapping confidence, grain direction, quantity/availability and provenance. Material Definition identity is separate from the identity/revision of each physical stock resource. Part nominal dimensions and stock dimensions are different concepts.

### 7.2 Face covering and layered finishes

Each physical face may have an ordered finish stack of zero or more layers, for example laminate, veneer, foil, paint, coating or other covering. Each layer has material/treatment identity, nominal thickness where applicable, order, side assignment and source/provenance.

The stack order MUST be explicit and MUST NOT be inferred from display order or collection order unless the source contract guarantees it. Face A and Face B stacks are independent and may be asymmetric. Missing data means unknown, not uncoated.

### 7.3 Stock face mapping

A sheet stock resource may itself be asymmetric (for example, one-sided decor, veneer, coating or a directional surface). Stock face state and mapping are therefore separate from the part's Face A/Face B mapping. If stock face semantics are unknown or ambiguous, the N0 gate must not silently assume that a requested part face-up policy is compatible. Equivalent stock faces may explicitly declare that physical-side mapping is not applicable; asymmetric stock requires a verified mapping.

### 7.4 Edge material and treatment

Edge banding, veneer, paint or other edge treatment is assigned to explicit boundary segments/ranges. It may have material, thickness, width, overhang, trimming allowance and layer order. Unknown units or unresolved segment mapping remain diagnostic states.

## 8. Manufacturing feature catalog

Manufacturing Features describe recognized or authored characteristics of the workpiece. They reference CGM geometry and carry semantic/provenance state. The initial vocabulary SHOULD include:

| Feature family | Examples / required semantic distinctions |
|---|---|
| Hole / bore | Through or blind; diameter/profile; depth; axis/direction; entry face; counterbore/countersink/step; face or setup association |
| Slot / groove | Open/closed; width/profile; depth; path geometry; entry/access side |
| Pocket / recess | Boundary; floor and wall geometry; depth or variable-depth definition; open/closed; face association |
| Cutout | Through or blind; open/closed boundary; curved or straight profile; internal void versus edge-open notch |
| Profile / contour | One or multiple face profiles; curve/surface/solid references; side association; profile purpose |
| Relief / carving | 2.5D or 3D surface/solid geometry; depth field; source quality and approximation |
| Chamfer / bevel | Edge/face association; angle/width; side and extent |
| Fillet / radius | Edge/face association; radius or variable-radius definition |
| Edge treatment feature | Edge segment/range, banding, rounding, profiling or finishing intent |
| Machining allowance | Geometry/region association, amount, direction and datum |
| Thread / insert preparation | Thread/insert semantics only when source evidence is explicit; hardware identity remains a separate concern |

Feature properties MUST be typed and feature-family-specific. A feature may be authored, imported-explicit, recognized, inferred, ambiguous, opaque or invalid according to a governed status vocabulary. The status describes semantic interpretation, not geometric representation quality.

A feature may refer to several geometry resources (for example a pocket boundary, floor and walls) and may relate to more than one physical face or setup. Geometry resources may exist without a recognized Manufacturing Feature.

Depth, direction, through/blind state, entry/exit side, datum and units MUST be explicit when required by the feature type. If the source does not establish a value, it remains unknown. Do not invent a default depth, normal or side.

## 9. Manufacturing operations and CAM boundary

A Manufacturing Operation describes a planned action, not merely a feature. Examples include drilling, boring, pocket milling, contour milling, face profiling, engraving, sawing, edge trimming and finishing.

An operation references its target feature(s)/geometry, process intent, side/setup, tool requirement or tool class, parameters, dependencies and validation state. It may be imported as source-intent, authored in ForgeCore or generated by a CAM planner. Origin and confidence must be explicit.

An operation is not machine-ready solely because its geometry and parameters exist. Toolpath generation, tool selection, feeds/speeds, collision/fixture validation, machine capability checks and postprocessing belong to CAM/machine contracts.

Dependency direction:
Part Geometry + Manufacturing Features → Manufacturing Operations → CAM Plan/Setup → Toolpath IR → Verification → Postprocessor → NC Artifact.

Toolpath IR is a derived execution representation. It MUST NOT replace source Part Geometry or Manufacturing Feature model.

## 10. Derived data, provenance and invalidation

Derived bounds, area, perimeter, nominal projections, recognized features and manufacturing profiles MUST identify their source geometry revisions, derivation method/version, units/frame and validity state.

Source/imported values, user overrides, inferred values and generated values remain distinguishable. A job-level override MUST NOT silently rewrite the imported Part Definition.

Changes to primary shape or manufacturing-boundary geometry invalidate affected derived bounds, profiles and Nesting results. Changes to Face A/B mapping, finish stacks, grain direction or face-bound features invalidate affected orientation decisions and downstream CAM/setup/NC assumptions. Changes to feature geometry or operation parameters invalidate dependent CAM plans/toolpaths/verification/NC artifacts.

An edit that splits/merges topology must explicitly update or invalidate edge/face/feature associations. Never rebind semantic assignments to a new edge by ordinal or nearest-neighbor guess without an explicit reviewed correspondence result.

Unknown source payloads and unsupported semantics SHOULD be retained as opaque resources with source locators, fingerprints, adapter/version and diagnostics. Opaque data is not executable manufacturing intent.

## 11. Consumer profiles and staged implementation

The domain model is broader than any one consumer. Consumers declare their own required subset and acceptance gates.

| Consumer | Initial required subset | Explicitly out of scope for first consumer slice |
|---|---|---|
| Import / FDM normalization | Part identity, occurrences, geometry references, material/finish/edge/face semantics, provenance and unknown preservation | Full parametric reconstruction of every source CAD feature |
| Nesting N0/N1 | Validated planar outer/inner region, material/thickness, grain/orientation, Face A/B policy, stable revisions | 3D carving toolpaths, operation sequencing, automatic vacuum/clamp planning |
| CAM | Relevant 2D/2.5D/3D geometry, manufacturing features, operations, physical side/setup, tool/process requirements | Unsupported/opaque feature execution |
| Labels / traceability | Part/occurrence/job identity, dimensions, material, thickness, side/orientation and revision data | Direct label printing protocol |
| Inspection / future CAD | Full geometry/topology, datums, tolerances, surface/feature semantics | Not required for first Nesting delivery |

The first Nesting implementation consumes a narrow planar profile from this model. It must not define a second, reduced Part entity of its own; its job snapshot references the canonical Part Definition/Occurrence and a resolved manufacturing-profile revision.

Implementation order:
1. approve this catalog and assign stable FDM type/property/relation IDs;
2. define the minimal FDM manufacturing input profile and runtime access API;
3. define CGM resource descriptors and the planar manufacturing-region profile;
4. define geometry service interfaces and diagnostics;
5. implement N0 eligibility validation;
6. implement deterministic feasible placement and independent verification;
7. expand consumers to 2.5D/3D CAM as supported.

## 12. Open decisions

1. Stable type/property/relation identifiers and versioning policy for the catalog.
2. Whether Material Definition, Finish Definition and Stock Definition are document entities or shared catalog resources in the first persistence model.
3. Canonical representation of variable thickness and thickness fields.
4. Physical-face frame convention and import mapping evidence requirements.
5. Persistent boundary-segment identity and correspondence across edits.
6. Feature-family schemas for the first BAZIS/Rhino import profiles.
7. Which source formats expose authored manufacturing operations versus only geometry/features.
8. Representation of tolerances/datums for inspection and precision machining.
9. Which 3D geometry/feature families are required in the first CAM implementation.

These decisions must be resolved through fixtures, source evidence and ADRs where they affect implementation or dependencies. They must not be decided from one source format's naming conventions.

## 13. Machine-readable baseline

The first panel-oriented FDM profile is defined in [schemas/fdm-production-part.schema.json](../../schemas/fdm-production-part.schema.json), with governed draft type/relation vocabulary in [schemas/fdm-production-part-catalog.json](../../schemas/fdm-production-part-catalog.json). A representative asymmetric carved-front fixture is maintained at [verification/fixtures/fdm-production-part/asymmetric-carved-front.json](../../verification/fixtures/fdm-production-part/asymmetric-carved-front.json).

The profile schema requires explicit Face A and Face B assignments exactly once. It preserves face-specific finish stacks, multiple face profiles, curved boundary segments, inner loops, reverse-side blind machining, operation references and source provenance. It validates the contract shape; cross-reference integrity and production readiness require semantic tests and downstream validators.

This is a draft contract, not evidence that any current BAZIS/Rhino importer emits a conforming profile or that the geometry resources have been decoded/validated against production files.

## 13. Acceptance criteria

The production part model is ready for initial runtime implementation when:
1. Part Definition and Part Occurrence identities and relations are governed.
2. Geometry resources are referenced by immutable CGM ID/revision and explicit roles.
3. Nominal dimensions, derived bounds and manufacturing envelopes are distinct.
4. Boundary loops support non-rectangular, concave and curved segments and internal loops.
5. Physical Face A/B semantics are separate from arbitrary CAD faces and screen orientation.
6. Physical flip, in-plane rotation and mirror are distinct transformations.
7. Face and edge material/finish stacks preserve ordering, units, provenance and unknown states.
8. Multiple face profiles and reverse-side machining are representable.
9. Holes, slots, pockets, curved cutouts, reliefs and 3D profiles are representable without conflating them with operations.
10. Manufacturing Operations remain separate from features and CAM Toolpath IR.
11. Unsupported/ambiguous source data remains traceable and cannot silently pass production gates.
12. Geometry and semantic changes invalidate dependent Nesting/CAM/NC artifacts.
13. Contract fixtures cover planar panel, asymmetric faces, curved edges, multiple profiles, reverse-side holes/pockets and 2.5D/3D relief cases.

---

This catalog is a domain contract proposal. It does not claim that current importers, CGM runtime or production geometry providers already implement these capabilities.

## 13. Production Job Input Snapshot

The first machine-readable job boundary is [fdm-production-job-input.schema.json](../../schemas/fdm-production-job-input.schema.json). It is a revision-pinned manifest, not a second Part Definition model and not a Nesting result.

The snapshot carries a stable snapshot ID/revision and source fingerprint; a Production Job revision and default orientation/grain policy; Material Definitions separate from physical Stock Definitions; Part Definition references pinned to exact FDM profile and CGM nesting-profile resource revisions/fingerprints; Part Occurrences with positive quantities and exact definition revision references; physical stock dimensions, material/thickness and availability; and diagnostics.

The snapshot references full Part Profile and CGM resources rather than embedding or duplicating their payloads. A consumer must resolve the exact referenced resource revisions and verify fingerprints before using geometry. A missing or stale resource is a blocking input condition, not a reason to fall back to a similarly named part.

Material identity is separate from stock identity: multiple stock sheets may share one Material Definition, while each stock record has its own revision, dimensions and availability. Occurrence material must match its referenced Part Definition in this first profile; job-level material substitution is deferred until an explicit override contract exists.

Fixture: `verification/fixtures/fdm-production-job-input/synthetic-job-001.json`. This is synthetic contract data only, not evidence of compatibility with any real BAZIS project or supplier material catalog.
