# ForgeCore Hardware Library Contract

**Status:** Domain contract draft; format-neutral and not a claim of BAZIS .f3d semantic compatibility  
**Version:** 0.1

## 1. Purpose

ForgeCore needs a vendor-neutral model for furniture hardware: hinges, lift systems, drawer runners, connectors, fasteners, supports and related components. External libraries such as BAZIS .f3d and Fasteners.config are intake sources, not the canonical domain model.

The contract separates:
1. reusable catalog definition;
2. geometry and presentation resources;
3. installation and mounting requirements;
4. an occurrence placed in a particular assembly;
5. manufacturing features and operations generated or approved from those requirements.

A library definition is not an installed component. A mounting-hole requirement is not a CNC drilling operation. A rendered mesh is not authoritative manufacturing geometry.

## 2. Core domain objects

### 2.1 HardwareLibrary

A versioned collection of definitions and groups. It records a stable ForgeCore library ID/revision, source provider and source revision, groups/categories, definitions, resource references, licensing metadata where known, and unknown source fields in opaque namespaced extensions.

The source library may be external or user-authored. Updating a library creates a new revision; it must not silently mutate definitions already referenced by released jobs.

### 2.2 HardwareDefinition

A reusable product/catalog definition independent of any particular furniture assembly.

Suggested fields:
- stable ForgeCore definition ID;
- manufacturer/catalog identity and article/SKU, each with namespace and provenance;
- display name, description, category and tags;
- product family and compatible size/configuration variants;
- dimensional parameters with explicit units and value status;
- geometry resource references;
- mounting requirement sets;
- optional kinematic and clearance-envelope descriptions;
- optional finish/material/appearance metadata;
- source evidence, confidence and unsupported-field diagnostics.

Names, SKU strings and display labels are not globally unique keys. A source key is scoped to its source library and revision unless the provider guarantees stronger identity.

### 2.3 HardwareVariant

A parameterized or catalog-specific configuration of a definition. A variant declares its parent definition, explicit parameter values/ranges and units, compatibility constraints, variant-specific geometry and mounting requirements, source identity and provenance.

Do not encode variants as unrelated definitions solely because their display names differ. Conversely, do not merge catalog entries because their names look similar.

### 2.4 HardwareGeometry

Geometry is a referenced resource with an explicit representation and purpose. Future representations may include analytic curves/surfaces or B-rep, canonical manufacturing geometry, polygonal display mesh, simplified clearance envelope, and 2D installation template.

Each resource records:
- resource ID and immutable content hash;
- representation kind and schema/version;
- units and coordinate frame;
- local transform or placement convention;
- fidelity/purpose: manufacturing, visualization, clearance, installation template, or unknown;
- source locator and decoder provenance;
- validation state and known limitations.

A visualization mesh must never silently substitute for manufacturing geometry. Opaque resources remain attached to their source identity and cannot enter geometric operations.

### 2.5 MountingRequirementSet

A definition or variant may expose one or more alternative mounting configurations. A requirement set is a declarative description of what must be true for installation, not an instruction to machine it.

It may contain:
- mounting datum/frame;
- host-component role or allowed substrate/material/thickness ranges;
- required mounting faces or edges, using physical face identities only when verified;
- hole, slot, pocket, counterbore, recess or cutout requirements;
- pattern grouping and explicit relationships between features;
- fastener/connector requirements;
- positional and angular tolerances;
- installation sequence constraints;
- compatibility and exclusion rules;
- optional manual-operation requirements.

Each requirement has a stable ID within the definition revision, source locator, units, coordinate frame, validation status and provenance. Missing or unknown values remain explicit.

### 2.6 MountingFeatureRequirement

A feature requirement describes required host-part geometry:
- kind: hole, slot, pocket, counterbore, countersink, cutout, reference point, other, or unknown;
- geometric parameters with units;
- position and orientation in a named frame;
- depth/through/blind semantics where known;
- access side/entry direction where known;
- tolerance and fit class where available;
- relationship to a mounting datum and sibling features;
- source and rule provenance.

A raw source field such as DrillMode, a direction vector or a diameter is preserved until its enumeration, units and frame are verified. No default mapping from a source field name to a ForgeCore machining meaning is permitted.

### 2.7 HardwareOccurrence

A specific instance of a definition/variant placed in an assembly.

Required concepts:
- stable occurrence ID;
- reference to exact definition and variant revisions;
- owning assembly/document and component relationship;
- placement transform in a named assembly coordinate frame;
- selected mounting requirement set;
- resolved host components and mounting datums;
- installation state: unresolved, proposed, placed, verified, or rejected;
- user decisions and provenance;
- dependency fingerprints and invalidation state.

Occurrence placement must not alter the reusable library definition. Repositioning an occurrence creates a new occurrence revision and invalidates dependent fit, collision, mounting and derived machining checks.

### 2.8 HardwareInstallation

An optional assembly-level relation describing how an occurrence is attached to one or more host components. It records occurrence ID, host component IDs, exact mounting requirement set/revision, resolved feature correspondences, fit/compatibility results, unresolved constraints, operator overrides and revision dependencies.

A component may host several hardware occurrences. A single hardware occurrence may relate to several components. Cardinality must be explicit per relation type; do not assume one-to-one.

## 3. Coordinate frames and orientation

Hardware definitions commonly contain multiple coordinate systems: catalog/model frame, mounting frame, component frame and assembly frame. ForgeCore must name each frame and store explicit transforms between them.

Requirements:
- declare units for every dimensional field and resource;
- declare handedness and axis convention;
- preserve transform composition order;
- distinguish point, direction vector and normal transformations;
- normalize direction vectors only when source semantics permit;
- preserve rotation representation and source values;
- never infer a mounting plane from the visible mesh alone.

A source frame named Top, Front, Local or similar is not automatically equivalent to a ForgeCore physical face. Mapping to FaceA/FaceB requires a versioned evidence-backed rule. If side/access orientation is unknown, face-sensitive automatic placement and machining are blocked.

## 4. Geometry, kinematics and clearance

Hardware can have moving components. The model may eventually include degrees of freedom and joint types, parameterized motion ranges, configuration/stop positions, swept or configuration-dependent clearance envelopes, and interference constraints with host components.

These are separate from static display geometry. Motion parameters observed in an imported source are raw candidates until their units, axes, datum and mechanical meaning are verified. Do not infer a hinge/lift kinematic model from a list of rotation IDs or angle-like fields alone.

A clearance envelope is not necessarily a solid part and must be typed as a derived validation resource. Collision results bind to exact geometry, occurrence transforms, configuration and tolerance revisions.

## 5. From installation requirements to manufacturing

The pipeline is intentionally staged:

1. import raw source and preserve evidence;
2. map a hardware definition and mounting requirement set;
3. select a definition/variant and create an occurrence;
4. resolve host components, datums, coordinate frames and physical sides;
5. derive or match host-part design features;
6. verify dimensions, fit, access, collision and compatibility;
7. create explicit manufacturing-feature candidates;
8. require a validated operation-generation rule or operator approval;
9. plan CAM operations using tool, machine, setup and process constraints.

No stage may silently skip a preceding verification gate. A required hole does not by itself specify tool diameter, feed, spindle speed, drilling cycle, machine axis, setup or postprocessor behavior. CAM operations are created by the CAM domain, not by the hardware importer.

If a requirement is incomplete or ambiguous, the system may show it for inspection but must not claim installation or machining readiness.

## 6. Identity, revision and provenance

All imported values should carry, at minimum:
- source product/provider and exact source format variant;
- source file fingerprint and source revision/build where known;
- source library key, object key and exact source locator;
- adapter ID/version and mapping profile ID/revision;
- evidence references and rule ID for semantic promotion;
- value status: verified, observed, inferred, opaque, unsupported, conflicting, or invalid;
- transformation/unit-conversion provenance.

A source hash proves byte identity, not semantic correctness. A successful parse proves only structural acceptance. A rule becomes verified only through reviewed controlled fixtures and relevant independent evidence.

Library revisions, definition revisions, mounting requirement revisions, geometry resource hashes, occurrence transforms and host component revisions are dependencies. Changes invalidate dependent derived artifacts explicitly and transitively.

## 7. Source adapter boundary

Each source format gets a dedicated adapter and compatibility profile. The adapter detects and validates the exact container variant, enforces decompression/XML/recursion/size/time limits, emits source-bound observations with exact locators, preserves unknown values and binary resources, never executes embedded scripts, and does not infer manufacturing semantics from names, visual appearance or numeric plausibility.

For BAZIS .f3d, current evidence includes at least two observed container candidates: BZ85 Header/Document tree and BZ80 + ZLIB + XML. They require separate bounded readers and adapter identities. The BZ80 sample's Article/FurnList/Model content is a useful candidate source for a hardware definition, mounting-hole requirements and geometry resources, but its field semantics, units, frames and geometry payload remain unverified. This contract does not certify either .f3d variant.

Fasteners.config remains a separate source family. Its reader must not be coupled to .f3d or BZ85 unless independent evidence establishes a shared transport.

## 8. Persistence and round-trip policy

The canonical Hardware Library is ForgeCore-owned. Imported source packages remain immutable attachments or reproducible references, subject to licensing and storage policy.

- Preserve source locator and original raw value for every mapped property.
- Preserve unsupported/unknown fields through load/save where safe.
- Do not rewrite the original library file during import or editing.
- Export to a vendor format only through a separately specified writer with round-trip fixtures.
- A ForgeCore edit must not be represented as a source-vendor edit unless an exporter actually performed and verified that transformation.

## 9. Minimum verification gates

| ID | Scenario | Required result |
|---|---|---|
| HWL-01 | Definition versus occurrence | Library definition remains unchanged when an occurrence is placed or edited. |
| HWL-02 | Source identity collision | Same display name/SKU from different source namespaces is not merged without an explicit identity rule. |
| HWL-03 | Revision pinning | Occurrence references exact definition/variant revisions. |
| HWL-04 | Variant compatibility | Incompatible parameter ranges or mounting sets are rejected/diagnosed. |
| HWL-05 | Unit ambiguity | Unknown units block dimensional fit and manufacturing use. |
| HWL-06 | Frame ambiguity | Unknown coordinate frame blocks transform-dependent mounting checks. |
| HWL-07 | Transform order | Non-commuting transform fixtures verify declared composition order. |
| HWL-08 | Physical face mapping | Unknown source side cannot map to FaceA/FaceB or authorize face-sensitive machining. |
| HWL-09 | Hole requirement versus operation | Importing a hole requirement never creates a CAM operation by itself. |
| HWL-10 | Hole semantics | Diameter/radius, depth, through/blind and direction conventions require explicit validated mappings. |
| HWL-11 | Pattern relationships | Feature grouping uses explicit source relationships or verified rules, not proximity alone. |
| HWL-12 | Geometry purpose | Display mesh cannot substitute for manufacturing geometry. |
| HWL-13 | Opaque payload | Unknown geometry payload remains source-linked and cannot enter geometry/CAM services. |
| HWL-14 | Kinematic uncertainty | Angle/rotation-like values do not create joints or motion ranges without verified mapping. |
| HWL-15 | Clearance dependency | Collision result invalidates when geometry, transform, configuration or tolerance changes. |
| HWL-16 | Host association | Geometric coincidence alone does not establish a hardware-to-component relation. |
| HWL-17 | Multi-component installation | Relation cardinality is explicit and supports verified multi-host installations. |
| HWL-18 | Provenance completeness | Every promoted field has exact source, adapter, profile/rule and evidence provenance. |
| HWL-19 | Unknown source fields | Unknown fields survive in opaque extensions and do not break known-field import. |
| HWL-20 | Resource security | External paths and embedded scripts are not executed or resolved implicitly. |
| HWL-21 | Atomic import | Failed import does not publish a partial library revision. |
| HWL-22 | Revision invalidation | Definition, requirement, geometry or occurrence changes invalidate dependent checks. |
| HWL-23 | Manufacturing eligibility | Ambiguous mounting requirements cannot produce machine-ready output. |
| HWL-24 | Source adapter isolation | BZ80/XML, BZ85/tree and Fasteners.config retain distinct adapter identity and compatibility gates. |

These are contract-level acceptance requirements, not completed tests or claims of source compatibility.
