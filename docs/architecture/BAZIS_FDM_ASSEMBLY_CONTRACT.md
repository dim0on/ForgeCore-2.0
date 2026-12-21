# ForgeCore 2.0 — BAZIS-to-FDM Assembly Contract

**Status:** Draft  
**Version:** 0.1  
**Last updated:** 2026-12-20  
**Document class:** Architecture specification  
**Scope:** Evidence-gated assembly of normalized FDM entities from BAZIS structural observations and Mapping Profile Runtime output

## 1. Purpose

This contract defines the boundary between the BAZIS Mapping Profile Runtime and the ForgeCore Data Model (FDM). It specifies how verified source observations may be assembled into a normalized manufacturing document without treating a decoded node tree as an FDM object tree.

The contract is deliberately conservative. It does not claim that the current native reader understands BAZIS panel, material, edge, hole, or machining semantics. It defines the assembly mechanism that can be enabled only after exact source mappings have been independently verified.

## 2. Authority and boundaries

The assembly layer MUST consume:
- an immutable, source-hash-bound structural snapshot;
- the output of an exact, active Mapping Profile Runtime execution;
- an explicit, versioned assembly plan whose rules cite verified mapping outputs;
- the FDM and Canonical Geometry Model (CGM) contracts.

It MUST NOT parse BAZIS bytes, reinterpret native node fields, discover relation types, or bypass Mapping Profile Runtime evidence gates.

Responsibilities are separate:

1. **Native reader:** decode container and typed structure; preserve raw values and source locators.
2. **Mapping Profile Runtime:** apply exact verified rules to exact source observations; emit normalized values, relations and provenance.
3. **FDM assembler:** instantiate only explicitly declared FDM entity types, properties and relation types from runtime output.
4. **FDM/CGM validators:** validate entity schemas, geometry resources, units, coordinate frames, topology and domain invariants.
5. **Manufacturing eligibility gates:** decide whether a normalized result is usable for inspection, nesting, CAM or NC release.

A successful assembly is not a claim of manufacturing readiness.

## 3. Assembly input envelope

The assembler MUST verify that all inputs refer to the same source artifact and compatible revisions:

- structural snapshot source SHA-256;
- Mapping Profile Runtime source SHA-256;
- exact source identity and import path;
- adapter ID and version;
- profile ID and immutable profile revision;
- assembly plan ID and revision;
- FDM/CGM schema versions;
- runtime execution status and diagnostics.

A mismatch MUST reject assembly. A filename, display name, file size, or timestamp is not a substitute for the source hash.

The assembly plan MUST declare its compatibility key and required runtime capabilities. An assembly plan for native B3D MUST NOT be applied to Script API or production XML observations unless a separate plan explicitly declares and verifies that path.

## 4. Explicit entity binding

The assembler MUST NOT infer entity type from:
- raw record type numbers or names;
- node names, parent names, child order or repeated structural shapes;
- display names, layer names, colors or file paths;
- geometric appearance;
- containment or adjacency in the decoded tree;
- a relation target's mere existence.

Each FDM entity binding MUST explicitly declare:
- stable assembly rule ID;
- exact source locator selector or exact runtime record identity;
- target FDM entity type ID and schema version;
- whether the binding creates a definition, occurrence, resource, or another declared role;
- required source fields and relation prerequisites;
- duplicate/identity policy;
- containment policy, if any;
- evidence references and exact profile revision;
- missing, conflict and unsupported-data behavior.

Selectors MUST be exact and deterministic. Wildcards, nearest-match selection, descendant search and display-name matching are prohibited for manufacturing-critical bindings.

An observed BAZIS record family such as raw type 4002 may be retained as a candidate classification in research tooling, but MUST NOT instantiate a Part Definition or Panel entity until a version-scoped, fixture-backed binding has been verified.

## 5. Property assembly and provenance

Every promoted FDM property MUST be sourced from a Mapping Profile Runtime output that carries:
- source locator;
- rule ID;
- profile ID and revision;
- evidence references;
- source artifact hash;
- adapter identity/version.

The assembler MUST preserve property-level provenance. Entity-level provenance may summarize common lineage but MUST NOT erase differing property origins. Relationship provenance MUST retain the runtime's source observation index so source sequence is not lost; that index MUST NOT be interpreted as layer order or semantic priority unless a separate verified mapping explicitly establishes that meaning.

The assembler MUST distinguish:
- absent source observation;
- explicit null;
- empty string;
- empty collection;
- explicit source default;
- invalid or non-finite value;
- unsupported or opaque source value.

It MUST NOT synthesize defaults unless the target FDM property schema explicitly declares a default and the assembly plan explicitly opts into it. Any applied default must be recorded as generated data, not imported source data.

A property conflict MUST block the affected entity or assembly transaction. Rule order MUST NOT implement last-value-wins behavior.

## 6. Identity, definitions and occurrences

FDM entity IDs MUST be generated under the FDM identity policy; source locators remain provenance and source-to-native mapping keys, not automatically native entity IDs.

The assembly plan MUST state whether a source object maps to:
- one reusable Part Definition;
- one Component/Part Occurrence;
- a separate source/design entity;
- an opaque source record with no FDM entity.

A reusable definition and its occurrences MUST remain distinct. Multiple source occurrences may reference one definition only when a verified identity/equivalence rule proves that they share the same definition. Matching names, dimensions or geometry hashes alone are insufficient unless a dedicated identity policy explicitly validates that criterion.

Re-import MUST use source-to-native lineage and a declared reconciliation policy. It MUST NOT silently duplicate, overwrite or merge entities when source identity is ambiguous.

## 7. Geometry resources

The FDM assembler MUST NOT construct geometry from untyped numeric fields or opaque blobs.

A geometry binding requires a separate, verified geometry decoder contract that declares:
- source payload locator and byte/encoding provenance;
- source coordinate frame and handedness;
- source units and scale;
- analytic geometry types and parameter conventions;
- topology/contour closure and orientation rules;
- tolerance and approximation policy;
- transform chain;
- validity diagnostics and source-to-CGM lineage.

Geometry decoding MUST produce a CGM resource through the Geometry Service contract. A blob being parseable or a contour looking closed in a viewport does not establish valid topology.

Until a geometry binding passes its fixtures, the assembler may create an inspection-only source record with an opaque payload reference, but MUST NOT create a manufacturing-eligible Part Definition with fabricated or incomplete geometry.

## 8. Materials and face-covering stacks

Material identity, stock identity, face covering, and edge banding are distinct concepts.

The assembler MUST preserve source catalog references and raw material codes/names separately from ForgeCore catalog identity. A ForgeCore material may be linked only through a verified catalog mapping or an explicit operator decision recorded as a revisioned override.

FaceA and FaceB are stable physical identities. Source labels such as numbered sides, front/back, top/bottom, or boolean arguments MUST remain in their own source vocabulary until a verified mapping establishes the relationship.

Each face covering is an ordered layer stack. The assembler MUST preserve:
- layer order and source collection locator;
- material/catalog reference;
- thickness with source unit;
- quantity/coverage with its source meaning;
- texture/grain enum and source frame;
- mapping evidence and confidence.

The assembler MUST NOT flatten a multi-layer stack into a single material, swap layer order, infer a face from child order, or derive grain direction from rendered appearance.

Unresolved side assignment remains unknown. Face-sensitive Nesting/CAM is blocked until the relevant semantics are verified or an explicit operator override is recorded.

## 9. Edge banding

Edge banding MUST be represented independently from face coverings and geometry.

A source edge reference may be converted to an FDM edge reference only when:
- the source contour revision is identified;
- the edge/segment indexing convention is verified;
- orientation and direction semantics are known;
- the target edge exists uniquely in the associated CGM topology;
- the exact profile and fixture evidence cover the mapping.

Raw Elem indices, XML edge-list slots and native contour segment numbers MUST NOT be treated as interchangeable by name or numeric coincidence.

Unresolved edge association may be retained as an opaque manufacturing attribute, but it MUST NOT be attached to a guessed edge.

## 10. Manufacturing features and operations

A recognized geometric feature is not automatically a manufacturing operation.

Hole, slot, pocket, groove, contour and other feature entities require independently verified geometry, units, coordinate frame, depth/direction and association semantics. A manufacturing operation additionally requires verified process intent, side/access semantics, tool/process parameters and applicable setup context.

The assembler MUST NOT:
- convert a hole record directly into a drilling operation;
- infer operation side from an unverified Front field;
- infer entry/exit direction from an unvalidated vector convention;
- treat opaque Contour/Trajectory blobs as executable geometry;
- generate a toolpath or NC program.

Incomplete records may be retained as source-linked observations or inspection-only features with explicit validity/confidence states. They MUST remain ineligible for CAM/NC until all relevant gates pass.

## 11. Atomicity and partial assembly

Assembly MUST be transactional at the declared unit of consistency. A failure MUST NOT leave a partially written document that appears complete.

The plan MUST define whether a failure rejects:
- the entire import package;
- one source entity and its dependent relations;
- one independent assembly partition.

Partial assembly is permitted only when omitted, opaque, conflicted and invalid source records are explicitly enumerated in diagnostics and coverage. The planner MUST report snapshot record count, runtime-mapped record count, candidate count, snapshot records without runtime mapping, runtime records without entity bindings, source relationship count, mapped relationship count and unbound runtime relationship fields. A partial result MUST NOT be labeled complete.

The assembler MUST preserve unknown source observations even when no FDM entity is created for them. Unknown does not mean disposable.

## 12. Validation and eligibility

The output MUST include independent validation dimensions, not one aggregate success flag:

- source and profile compatibility;
- entity schema validity;
- property completeness;
- relation integrity and endpoint type compatibility;
- geometry validity and fidelity;
- material/catalog resolution;
- face/edge semantic resolution;
- manufacturing-feature validity;
- manufacturing-operation validity;
- provenance completeness;
- import coverage and loss report.

Suggested workflow eligibility states:

| State | Meaning |
|---|---|
| inspection_only | Source structure and opaque data can be inspected; no production semantics are asserted. |
| geometry_eligible | Required geometry and coordinate/units checks pass for the declared consumer. |
| nesting_eligible | Part geometry, material/thickness, orientation and relevant face/edge constraints are resolved. |
| cam_eligible | Manufacturing features/operations, side/access, setup and required process semantics are validated. |
| nc_release_eligible | CAM, machine profile, postprocessor and release checks all pass. |
| blocked | A required gate failed or a manufacturing-critical ambiguity remains. |

Eligibility is capability-scoped. A part may be geometry-eligible but not nesting-eligible, or nesting-eligible but not CAM-eligible.

## 13. Revisions and invalidation

An assembly result MUST be immutable or revisioned. Changes to source hash, adapter version, mapping profile, assembly plan, FDM/CGM schema, operator override, geometry decoder or relevant source observations MUST create a new assembly revision or invalidate the previous one.

A changed face assignment, layer stack, grain direction, edge association, geometry resource or manufacturing feature MUST invalidate dependent Nesting/CAM/NC results according to their declared dependency graph.

Operator overrides MUST record actor, time, reason, exact source fingerprint, prior value, replacement value and affected revision. Overrides do not upgrade source mapping evidence.

## 14. Initial implementation boundary

The first implementation SHOULD be a deterministic, side-effect-free assembly planner/validator over synthetic, source-bound runtime results. It should validate explicit entity bindings, required fields, relation endpoint declarations, provenance and eligibility without decoding BAZIS geometry.

The first implementation MUST NOT claim:
- real BAZIS panel classification;
- production material/face/edge mappings;
- native geometry decoding;
- manufacturing readiness;
- nesting/CAM/NC compatibility.

These capabilities require controlled BAZIS-generated fixtures and independent review.

## 15. Acceptance criteria

The contract is ready for implementation when:
1. every entity binding has an explicit target type and evidence scope;
2. property and relation provenance survives assembly;
3. structural parentage is not promoted to FDM containment by default;
4. source identity, profile and adapter mismatches reject assembly;
5. unknown/opaque values remain traceable;
6. geometry and face-sensitive semantics remain blocked until their own gates pass;
7. partial results are visibly partial and transactionally consistent;
8. all workflow eligibility states are derived from explicit validation results;
9. revisions and downstream invalidation are deterministic.
