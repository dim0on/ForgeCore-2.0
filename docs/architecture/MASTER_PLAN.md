# ForgeCore 2.0 — Master Plan

**Status:** Draft  
**Version:** 1.1  
**Last updated:** 2026-12-21

## 1. Product direction

ForgeCore 2.0 is a manufacturing-first CAD/CAM platform intended to become an independent production engineering environment. Its first priority is processing projects authored in external CAD systems and turning them into verified nesting layouts, CAM operations, and CNC programs. General-purpose CAD authoring remains a supported long-term capability, but it is not the first product priority.

The chosen strategy is **Hybrid → Independent**:

- ForgeCore owns its domain model, document architecture, canonical geometry model, manufacturing semantics, application contracts, and workflows.
- External geometry kernels, format libraries, and specialized components may be used where they provide proven capabilities.
- Such dependencies are isolated behind replaceable interfaces and must not define ForgeCore's native data or public domain contracts.
- The long-term objective is a complete product whose core workflows do not require another commercial CAD application to own or operate project data.

Independence is an architectural direction, not a requirement to recreate every geometric algorithm immediately. The priority is ownership of the data, contracts, and product roadmap, with the ability to replace implementation dependencies incrementally.

## 2. Product vision and scope

The initial product workflow is:

1. receive and inspect projects authored in external CAD systems;
2. import and normalize parts, assemblies, materials, geometry, and available manufacturing metadata;
3. validate and prepare geometry for production;
4. nest compatible parts on sheet/stock material under shop constraints;
5. plan CAM operations using machine, tool, setup, and process data;
6. simulate/verify supported operations and postprocessor output;
7. release traceable CNC programs and job artifacts.

The first source ecosystems to investigate are BAZIS and Rhinoceros (Rhino), subject to confirmation of exact product versions, file paths, and representative projects. Initial workflows are expected to emphasize sheet/panel and furniture-related CNC production, but the core model must remain vendor-neutral.

The first product success measures are production lead time, hands-on programming time, import/geometry error rates, nesting utilization, repeatability, and verified NC release. Native parametric/direct modeling remains in scope for the long term but is explicitly deferred behind the manufacturing workflow.

### 2.1 Relationship to earlier prototypes

ForgeCore 2.0 is a new product architecture, not a line-by-line continuation of an earlier implementation.

Prior experience may inform requirements, test scenarios, and technical investigations. Any implementation considered for reuse must be independently reviewed, tested, and justified. The architecture and implementation of 2.0 are defined in this repository.

### 2.2 Initial platform

- Initial desktop target: Windows x64.
- Avoid unnecessary operating-system coupling in domain and application services.
- Programming language, UI framework, geometry kernel, persistence technology, and packaging remain open until evaluated and recorded in ADRs.

## 3. Architectural principles

1. **Native ownership:** ForgeCore defines and owns its document and domain models.
2. **Explicit semantics:** geometric facts, design intent, and manufacturing operations are distinct.
3. **Loss-aware exchange:** unknown or unsupported information is preserved where possible and reported; it is never silently reinterpreted.
4. **Traceable data:** imported, inferred, generated, transformed, and user-authored data have distinguishable provenance.
5. **Replaceable dependencies:** external libraries and applications are isolated behind documented adapters.
6. **Validated production:** ambiguous or unverified manufacturing meaning must not produce machine-ready output.
7. **Modular monolith first:** begin with enforceable library and application boundaries; introduce processes and IPC only for concrete isolation or deployment needs.
8. **Formats are interfaces:** STEP, 3DM, DXF, BAZIS, and similar formats are exchange mechanisms, not the native source of truth.
9. **Engineering evidence:** production-critical behavior is supported by regression fixtures, invariants, differential tests, and domain review.
10. **Incremental independence:** replace dependencies when measurable technical or product benefits justify the cost.

## 4. Target architecture

The architecture is divided into layers with explicit dependency direction.

### 4.1 Foundation

Foundation contains concepts shared across the product:

- stable identifiers and entity lifecycle;
- ForgeCore Data Model (FDM);
- document and project boundaries;
- typed properties and semantic relations;
- provenance, metadata, history, and diagnostics;
- schema versioning, serialization contracts, and migrations;
- units, coordinate systems, tolerances, and validation primitives.

Foundation must not depend on a particular UI framework, CAD application, or geometry kernel.

### 4.2 Canonical Geometry Model

ForgeCore defines its own geometry vocabulary and canonical representation. The initial scope to investigate includes:

- points, vectors, transforms, coordinate frames, and units;
- analytic curves and surfaces;
- NURBS curves and surfaces;
- boundary representation (B-rep) geometry and topology;
- polygonal meshes;
- planar contours and manufacturing-relevant geometric features;
- geometric validity, tolerances, and conversion diagnostics.

The canonical model must not be a thin wrapper around a third-party kernel's object model.

The manufacturing domain vocabulary for a production part is specified in [PRODUCTION_PART_MODEL.md](PRODUCTION_PART_MODEL.md). This model covers the complete part definition—geometry references and bounds, contours and boundary segments, physical faces, materials and finish stacks, manufacturing features, reverse-side processing and operation references—while keeping CGM geometry and CAM execution contracts separate. The first Nesting implementation consumes only a validated planar subset; that does not constrain the long-term 2.5D/3D part model.

### 4.3 Geometry services and kernel adapters

Applications call geometry services expressed in ForgeCore concepts. Kernel adapters translate supported operations to and from concrete geometry engines.

Candidates may include Open CASCADE, CGAL for suitable algorithmic areas, commercial kernels, and Rust-native implementations. No kernel is selected by this plan. Evaluation must consider operation coverage, robustness, topology behavior, performance, licensing, platform support, deployment, and maintenance.

Kernel-specific types must not leak into FDM or stable application contracts. Capability gaps and conversion limitations must be explicit.

### 4.4 Applications and workflows

Initial conceptual application areas, in priority order, are:

- **Import / Job Intake:** source inspection, parsing, mapping, conversion, and diagnostics;
- **Data / Job Management:** production jobs, revisions, materials, catalogs, and manufacturing data;
- **Nesting:** sheet and material layout, constraints, utilization, and remnants;
- **CAM:** operation planning, templates, simulation, and post-processing;
- **Machine / Postprocessor Configuration:** machine capabilities, tooling, setups, and NC release configuration;
- **Geometry Services:** inspection, validation, repair, and conversion primitives required by production workflows;
- **Geometry Authoring and Drawing:** broader modeling and documentation capabilities, deferred behind the first manufacturing workflow;
- **Hub:** optional launch, discovery, compatibility, and update coordination.

These are product boundaries, not a mandate to ship a separate executable for every area in the first release.

### 4.5 Integration

Adapters connect ForgeCore to external file formats, CAD systems, machine ecosystems, and production systems. Each adapter must document:

- supported source and target versions;
- readable and writable data classes;
- information preserved, transformed, inferred, or unsupported;
- known limitations and diagnostic behavior;
- external runtime and licensing requirements.

Import and conversion must not silently overwrite the original source. Derived artifacts and conversion reports should be distinguishable from source documents.

## 5. Data and document architecture

### 5.1 ForgeCore Data Model

FDM is the canonical domain vocabulary shared by ForgeCore applications. Its specification must define:

- identity and lifecycle rules;
- project and document boundaries;
- entity types and typed properties;
- containment and parent/child ownership;
- semantic relation graph and relation constraints;
- geometry references;
- design and manufacturing concepts;
- provenance, metadata, history, and extension namespaces;
- schema evolution and migration behavior.

Containment and semantic relations are separate structures. A tree must not be overloaded to represent every relationship in the domain.

The core schema should be strongly typed. Namespaced extensions (for example `Geometry.*`, `Material.*`, `CAM.*`, `Drawing.*`, `Vendor.*`, and `User.*`) provide controlled extensibility. Unknown extension payloads should survive load/save cycles as opaque data whenever possible.

### 5.2 Geometry is not a manufacturing operation

A hole in a part is a geometric or design feature. Drilling that hole is a manufacturing operation with its own tool, parameters, setup, machine constraints, and process context.

These concepts must remain distinct. Importing a geometric feature must not automatically create a validated toolpath instruction.

### 5.3 Native document format

ForgeCore requires a versioned native document/package format containing, as appropriate:

- manifest and schema versions;
- document and entity identities;
- canonical model data;
- permitted source attachments;
- provenance, diagnostics, and conversion metadata;
- migration and compatibility information;
- integrity checks and recoverable save behavior.

The container and serialization technologies remain open decisions. Forward-compatible preservation of unknown data and explicit migrations are mandatory design goals.

### 5.4 History and editing state

The design must distinguish current document state from source provenance and historical changes. It must address undo/redo, change tracking, derived data, parametric history, direct edits, and recovery semantics before large-scale feature implementation.

## 6. Modeling strategy

ForgeCore must accommodate two complementary modeling modes.

**Parametric modeling** includes parameters, expressions, sketches, constraints, dependency graphs, feature operations, recomputation, and feature history.

**Direct modeling** permits explicit editing of curves, surfaces, solids, and topology without requiring a complete feature-history tree.

The architecture must define how these modes coexist, how edits affect dependencies, and how invalidated or conflicting references are surfaced.

Persistent topological references are a foundational risk. Temporary indices supplied by a geometry kernel must never be treated as durable ForgeCore identity. The design must address rebuilds, split/merge operations, ambiguous correspondence, and broken references.

## 7. Application and process model

Start with a modular monorepository. Enforce module boundaries through APIs, dependency rules, and tests. Do not introduce microservices or distributed infrastructure without a demonstrated requirement.

Cross-application collaboration is staged:

1. **Document handoff:** one application opens or receives a document or derived artifact from another. This is the first required integration level.
2. **Shared project collaboration:** multiple applications observe and modify a synchronized project. This is a later capability requiring transactions, conflict handling, concurrency control, and recovery rules.

The Hub is optional. Documents and projects must remain accessible without it. Applications should be independently launchable where practical.

## 8. Technology evaluation and ADR policy

No major technology is approved merely because it is familiar or appeared in an earlier prototype.

Each significant choice requires an Architecture Decision Record (ADR) containing the problem, constraints, candidates, evaluation evidence, decision, rejected alternatives, licensing and deployment implications, replacement strategy, and known consequences.

Evaluation must cover at least:

| Area | Evaluation criteria |
|---|---|
| Core language | Domain modeling, safety, ecosystem, FFI, build and maintenance |
| Geometry engine | B-rep/NURBS coverage, robustness, topology, performance, licensing |
| UI framework | Viewport integration, docking, high-DPI, input, accessibility, packaging |
| Persistence | Versioning, migrations, integrity, unknown-data preservation, performance |
| IPC and handoff | Document transfer, version negotiation, failure recovery |
| Import/export | Fidelity, format coverage, diagnostics, licensing, testability |
| Quality engineering | Regression, differential testing, fuzzing, reproducibility |

Rust is a candidate for core domain logic and services. C++ may be justified for geometry integration or specialized algorithms. The project should optimize for robust boundaries rather than language uniformity.

## 9. Development roadmap

The roadmap is ordered around the first manufacturing workflow and the technical risks needed to support it. Calendar dates are deferred until the representative workflow, source coverage, and machine scope are confirmed.

### Phase 0 — Product workflow and architecture

Deliverables:

- approved manufacturing-first product direction;
- FDM specification focused on import and production data contracts;
- Canonical Geometry Model scope driven by nesting and CAM requirements;
- technology evaluation and ADR register;
- representative source/job workflow and acceptance criteria;
- high-risk import, geometry, nesting, and postprocessing experiments.

**Exit criteria:** one representative job is documented end-to-end; key source, geometry, machine, and NC risks have evidence or explicit investigation plans.

### Phase 1 — Foundation and source intake

Deliverables:

- identity, typed entities, document/job model;
- provenance, source preservation, schema versioning, and diagnostics;
- native normalized project/package prototype;
- first narrow BAZIS and Rhino intake paths based on confirmed source mechanisms;
- source-to-normalized mapping and fidelity reports;
- versioned BAZIS Mapping Profile registry with exact build/path matching, evidence-bearing rules and fail-closed behavior;\n- reference profile loader with JSON Schema validation, semantic checks, deterministic exact-match resolution and regression tests;\n- machine-readable BAZIS fixture catalog with explicit unverified/pass states and profile activation gates;\n- conservative read-only BAZIS source probe with content fingerprinting and unresolved identity by default;\n- parser-agnostic fixture runner with schema-validated catalogs/manifests/adapter observation envelopes/run records, JSON Pointer assertions and source-fingerprint-bound provenance;
- controlled native/API/XML differential fixtures for face, edge, machining and coordinate semantics;
- synthetic/anonymized regression fixtures.

**Exit criteria:** supported source projects can be inspected and normalized without overwriting originals; unsupported and ambiguous data is reported; imported entities are traceable.

### Phase 2 — Geometry normalization and validation

Deliverables:

- canonical geometry types required by initial jobs;
- geometry service contract and kernel/algorithm evaluation;
- contour and region processing for sheet workflows;
- validation and repair/preparation primitives;
- representative curve, surface, solid, transform, and topology tests as required by target workflows.

**Exit criteria:** representative imported parts can be validated and prepared with measurable fidelity, tolerance, and failure diagnostics.

### Phase 3 — Nesting vertical slice

Deliverables:

- material, stock, and compatibility model;
- part grouping and nesting constraints;
- placement, orientation, grain, spacing, edge, clamping, and tool restrictions as applicable;
- utilization and remnant calculation;
- repeatability and geometry-integrity verification.

**Exit criteria:** one representative production job can be nested and independently checked against shop expectations.

### Phase 4 — CAM and NC release vertical slice

Deliverables:

- machine, tool, setup, operation, and postprocessor contracts;
- a limited set of high-value CAM operations;
- process templates and controlled automation;
- simulation/verification for supported workflows;
- NC generation and machine/postprocessor-specific validation;
- traceable release records and regression fixtures.

**Exit criteria:** a representative job can progress from imported source through nesting and CAM to a reviewed NC release on a target machine.

### Phase 5 — Automation and production scale

Deliverables:

- batch intake and processing;
- rule-based classification and operation assignment;
- reusable shop/customer templates;
- selective recomputation after source changes;
- remnant management, reports, and job packaging;
- additional source formats and machine profiles based on demand.

**Exit criteria:** measured reduction in manual programming time and repeatable processing across a representative job set.

### Phase 6 — Broader CAD independence

Deliverables:

- broader direct and parametric modeling;
- advanced geometry editing and authoring;
- drawing and advanced assembly workflows;
- selective replacement of external dependencies where justified.

**Exit criteria:** expanded authoring capabilities build on proven production contracts and do not compromise existing manufacturing workflows.

### Phase 7 — Product hardening and independence

Deliverables:

- standalone installation and update strategy;
- optional Hub;
- compatibility/support policy;
- security, crash recovery, performance, and release validation.

**Exit criteria:** the core manufacturing workflow operates without requiring a third-party CAD product to own or operate production data. Optional libraries may remain behind documented replaceable boundaries.

## 10. Legacy transition policy

Earlier ForgeCore work is not the default codebase for 2.0. Any future reuse is evaluated item by item:

- isolated algorithms may be reused only after review and testing;
- useful domain concepts should be re-specified against the new model;
- representative input/output files may become regression fixtures only when licensing and privacy permit;
- monolithic state, UI-owned domain logic, kernel-specific domain types, and unverified production mappings are not carried forward by default.

Customer or proprietary data must remain in approved private storage and must not be committed without explicit authorization.

## 11. Quality and manufacturing safety

Compilation alone is not acceptance evidence for production-critical features.

Required practices include:

- unit, integration, and regression testing;
- differential comparison with trusted CAD/CAM references where available;
- tolerance-aware geometric invariants;
- round-trip and migration tests;
- fuzzing and malformed-input tests for parsers;
- explicit diagnostics for unsupported or ambiguous content;
- reproducible fixtures with documented provenance;
- domain review of manufacturing-critical mappings and output.

ForgeCore must not generate NC or machine-ready output from ambiguous, inferred, opaque, or otherwise unvalidated manufacturing semantics.

## 12. Governance and change control

- Keep architectural decisions in ADRs and update this plan when a decision changes the target architecture.
- Distinguish implemented capabilities from proposals in all documentation.
- Prefer small, reviewable changes with tests and descriptive commit messages.
- Do not rewrite Git history, force-push, or delete branches without explicit approval.
- Keep proprietary and customer data out of public project artifacts.
- Change product priorities only through an explicit project decision.

## 13. Open architectural decisions

The following topics require dedicated specifications, prototypes, or ADRs:

1. FDM entity catalog, identity, lifecycle, and relation semantics.
2. Canonical Geometry data structures and persistence representation.
3. Geometry kernel selection and adapter capability contract.
4. Core language and UI framework combination.
5. Native document container and serialization formats.
6. Parametric history, direct editing, and undo/redo interaction.
7. Persistent topological naming and reference resolution.
8. Application packaging, IPC, and compatibility negotiation.
9. Initial scope of the standalone Geometry application.
10. Licensing, updates, and optional Hub architecture.

## 14. Immediate execution sequence

1. Confirm the first real production workflow, source versions, machine, and postprocessor.
2. Review and approve the manufacturing-first product scope.
3. Stabilize the minimum FDM contracts for source intake, jobs, parts, materials, manufacturing data, provenance, and diagnostics.
4. Specify the Canonical Geometry Model against representative import, validation, nesting, and CAM requirements.
5. Evaluate technology candidates using real source files, machine constraints, and measurable operations.
6. Build one narrow end-to-end demonstrator: import → normalize → validate → nest → CAM → verify → NC release.

---

## Decision summary

ForgeCore 2.0 follows **Hybrid → Independent**. ForgeCore owns its data, semantics, canonical models, and product workflows. Third-party technologies are replaceable implementation components, not authorities over the product architecture.

## 14. Manufacturing workflow contracts

The first manufacturing workflow is governed by the following focused specifications. These documents elaborate the roadmap phases; they do not imply that the corresponding software is already implemented.

| Contract | Responsibility | Current status |
|---|---|---|
| [FDM Specification](FDM_SPECIFICATION.md) | Canonical domain entities, identity, relations, provenance and lifecycle | Draft |
| [CAD Import Contract](CAD_IMPORT_CONTRACT.md) | Source adapters, version/capability declarations, source preservation, normalization and import diagnostics | Draft |
| [Part Geometry Specification](PART_GEOMETRY_SPECIFICATION.md) | Part-local geometry, contours, voids, features, coordinate frames and manufacturing validity | Draft |
| [Nesting Engine Specification](NESTING_ENGINE_SPECIFICATION.md) | Machine-independent geometric placement, orientation, clearance and constraints | Draft |
| [Nesting to CAM Handoff Contract](NESTING_CAM_HANDOFF_CONTRACT.md) | Placement, stock, material, thickness, transforms and traceability passed to CAM | Draft |
| [CAM Toolpath IR Specification](CAM_TOOLPATH_IR_SPECIFICATION.md) | Typed semantic motions, geometry, process state, provenance and validation | Draft |

The intended data flow is:

`External CAD → CAD Import → FDM / Canonical Geometry → Manufacturing Part Geometry → Nesting Job → Nesting Result → CAM Handoff → CAM Operations → Toolpath IR → Postprocessor / NC Release`

The flow is a contract sequence, not a mandatory process topology. Each boundary must be independently testable. Source adapters must not leak into Nesting/CAM; machine-specific vacuum and fixture constraints must not leak into the generic Nesting algorithm; controller syntax must not leak into Toolpath IR.

### 14.1 Current architecture boundaries

- Original CAD source artifacts remain immutable and traceable.
- Import fidelity is evaluated per object/domain; successful parsing is not manufacturing approval.
- Geometry validity is operation-specific. Open, ambiguous, self-intersecting or approximate profiles are not silently accepted.
- Nesting uses actual profile geometry for final clearance checks; bounding boxes are broad-phase aids only.
- Rotation policy distinguishes fixed, 90-degree and free rotation; mirroring is independent.
- Vacuum zones, clamps and machine setup feasibility are evaluated outside the machine-independent Nesting core.
- Nesting output carries stable part-instance identity and explicit transforms into CAM.
- CAM operations and Toolpath IR retain source part, geometry revision, placement and setup provenance.

### 14.2 Implementation gate

Implementation may begin only for a bounded capability whose contract, fixtures, error behavior and acceptance criteria are defined. A specification marked Draft is not evidence that an importer, geometry kernel, nesting algorithm or CAM engine has been implemented or production-validated.


## 15. Geometry verification and kernel evaluation

The next technical-risk work package is governed by two additional documents:

- [Geometry and Nesting Verification Matrix](../verification/GEOMETRY_NESTING_VERIFICATION_MATRIX.md) defines controlled synthetic fixtures for primitives, transforms, topology, concave profiles, internal voids, geometric clearances, rotation policies, hard/soft constraints, determinism and Nesting-to-CAM invalidation.
- [Geometry Kernel Evaluation Protocol](GEOMETRY_KERNEL_EVALUATION_PROTOCOL.md) defines hard gates, weighted criteria, benchmark workloads, prototype boundaries, licensing review and the required ADR output. It does not select a library.

The fixture suite is the common acceptance baseline for candidate geometry providers. A candidate must not be scored before the same fixture set and controlled benchmark conditions have been applied. Correctness, numeric robustness, failure behavior, licensing and deployment are hard gates where applicable; performance cannot compensate for incorrect geometry.

The initial evaluation must distinguish planar manufacturing suitability from broader B-rep/NURBS CAD suitability. A split geometry stack remains an admissible outcome if its boundaries are stable and the combined deployment is supportable.

### 15.1 Preliminary candidate research

[Geometry Kernel Candidate Research](../research/GEOMETRY_KERNEL_CANDIDATE_RESEARCH.md) records public-evidence findings for OCCT and CGAL. It is explicitly not a selection or benchmark result. OCCT is investigated as a general CAD/B-rep provider; CGAL is investigated as a possible specialized computational-geometry provider. Package-specific licensing, exact versions, fixture correctness and deployment must be verified before an ADR can approve either dependency.


## 16. Canonical Geometry Model and service boundary

The geometry architecture is now decomposed into three contracts:

- [Canonical Geometry Model](CANONICAL_GEOMETRY_MODEL.md) defines provider-neutral geometric resources, representations, topology, units/frames, tolerance dimensions, quality/confidence, revisions and invalidation.
- [Geometry Service Contract](GEOMETRY_SERVICE_CONTRACT.md) defines operation requests/results, capability negotiation, provider isolation, numerical uncertainty, diagnostics and conformance.
- [Part Geometry Specification](PART_GEOMETRY_SPECIFICATION.md) defines manufacturing-specific interpretation of CGM resources into part profiles, openings and feature candidates.

The ownership boundary is deliberate: FDM owns domain identity and manufacturing semantics; CGM owns geometric resource representation and topology; Part Geometry owns manufacturing-profile interpretation; Geometry Services execute operations through replaceable provider adapters.

The first conformance target is CGM-Panel-2D. This does not imply that every listed geometry kind or operation is already implemented. Provider-native types, handles and topology indices remain prohibited in persisted CGM and application contracts.

The geometry service is initially an in-process modular-monolith boundary. IPC and process isolation remain deferred until evidence from provider stability, licensing or deployment justifies them. No serialization format, programming language or geometry provider is selected by these specifications.

## 17. CAD Import contract and verification

[CAD Import Contract](CAD_IMPORT_CONTRACT.md) now defines the source-to-FDM/CGM boundary, immutable source preservation, source locators, fidelity/mapping outcomes, partial-import states, geometry normalization, manufacturing-intent separation, re-import behavior and adapter responsibilities. It includes additional preservation requirements for BAZIS, Rhino 3DM, DXF and DWG.

[CAD Import Verification Matrix](../verification/CAD_IMPORT_VERIFICATION_MATRIX.md) defines shared invariants and format-specific fixture families. It is a test plan, not evidence that any adapter/version currently passes. Compatibility claims must be scoped to exact source version, adapter path/build and verified entity/metadata capability.

The initial adapter priorities remain BAZIS 2021/2022, Rhino 8/9, and DXF/DWG. Native project semantics and neutral geometry exchange are separate capability paths. DWG is not considered supported by virtue of DXF support. Unknown source units, ambiguous manufacturing semantics and incomplete geometry block automatic manufacturing use. The [Nesting Engine Specification](NESTING_ENGINE_SPECIFICATION.md) now defines an explicit import/geometry eligibility gate and carries source/import/geometry revisions into nesting results.

## 18. Face-aware part semantics and nesting orientation

The FDM now explicitly models stable physical face identities, face-specific finish/material/texture attributes, grain direction and face-bound manufacturing features. The [CAD Import Contract](CAD_IMPORT_CONTRACT.md) requires source-side mapping evidence and reports geometry-only exports that lose face semantics.

The [Nesting Engine Specification](NESTING_ENGINE_SPECIFICATION.md) separates in-plane rotation from physical face orientation. It supports explicit face-up policies and a controlled manual flip after nesting. A flip creates a new placement revision, preserves history, and triggers revalidation of stock-face compatibility, face finish, grain/texture, face-bound operations and machine/setup constraints. Dependent CAM, simulation and NC artifacts become stale when their face/setup assumptions change.

Physical flipping is not a synonym for 2D mirroring. The part's stable physical face identity and face-bound operations must survive every transform. Unknown face assignments block automatic face-sensitive manufacturing until resolved.

## 19. Versioned BAZIS mapping profiles

The [BAZIS Mapping Profile Specification](BAZIS_MAPPING_PROFILE_SPECIFICATION.md) defines a versioned semantic mapping layer between decoded BAZIS source vocabularies and FDM. It keeps native B3D/FR3D, Script API and production XML mappings independent until controlled fixtures prove their relationship, and requires exact source-build/path matching before semantic promotion.

The profile records atomic rules, transforms, units/frames, evidence status, fixture provenance, conflict behavior and revision invalidation. Unknown or mismatched source versions may be preserved for inspection, but cannot silently inherit a nearby profile or unlock manufacturing-sensitive workflows. BAZIS semantic support remains capability- and fixture-scoped; this specification is a contract, not evidence that an adapter or mapping profile has been implemented.


The profile contract has a Draft 2020-12 [JSON Schema](../../schemas/bazis-mapping-profile.schema.json) and a deliberately non-loadable [BAZIS profile template](../../profiles/bazis/template.native-b3d.profile.json). The deterministic reference resolver and schema/semantic validation pipeline are implemented; the template is not a compatibility claim.


## 10. BAZIS profile registry implementation status

The repository now contains the first reference loader under `tools/bazis_profile_registry/`. It validates the profile schema, checks key cross-field invariants and resolves only an exact active source identity. The checked-in BAZIS profile remains a non-loadable template; no BAZIS build is yet declared production-supported.

This is an implementation milestone within Phase 1, not completion of BAZIS intake. Registry validation now enforces exact product/build/path-revision identity, source-path-specific fixture membership, fixture-run evidence membership and matching evidence IDs between active profile rules and the reviewed fixture catalog. The catalog schema rejects a passed fixture with no evidence references. These checks enforce provenance consistency but do not independently authenticate reviewers or certify parser correctness. Remaining gates include authoritative reviewed fixture-run records, capability-to-fixture coverage, reliable source build/format identification, semantic rule execution, raw payload-to-source offset provenance, and controlled native/API/XML differential validation.

The BAZIS fixture catalog is defined by `schemas/bazis-fixture-catalog.schema.json` and `verification/fixtures/bazis-fixtures.catalog.json`. Its current entries are unverified planning records; they do not represent executed or passed tests.

The BAZIS source probe is an intake preflight only. It must not be used to claim version compatibility until a controlled, version-specific detector is implemented and its evidence is recorded in the fixture catalog.

The fixture runner is an evidence comparison tool, not a BAZIS parser. A PASS only records agreement between adapter observations and manifest assertions; catalog promotion requires independent review and is not automated.

Fixture-runner implementation includes dedicated Draft 2020-12 schemas for fixture manifests and run records. Runner PASS is a comparison outcome only; it is not evidence that the underlying adapter is correct or that BAZIS semantics are validated.

Adapter observation envelopes must identify the exact adapter ID/version and source SHA-256. The runner independently fingerprints the source and rejects any provenance mismatch before evaluating semantic assertions.


## 11. BAZIS structural intake snapshot milestone

The initial structural snapshot builder is implemented as a parser-agnostic intake stage. It accepts decoded observations from a future native adapter, binds them to the source fingerprint and preserves raw records, locators, relations and opaque payload references without FDM interpretation. This is a safe structural boundary, not a B3D/FR3D decoder or a claim of BAZIS version support.

The next implementation gate is a real native decoder backed by controlled BAZIS-generated fixtures. Decoder work must be isolated behind the observation envelope and must pass source-bound structural fixtures before any mapping profile is allowed to promote semantics.


The initial native BAZIS intake implementation now includes a standalone Rust BZ85 structural reader. It decodes the observed container envelope and typed node tree under explicit resource limits. It is not yet a full BAZIS adapter: build detection, semantic mapping, source-offset translation for compressed payloads, and controlled real-file fixture validation remain separate gates.

### BAZIS BZ85 semantic observation adapter milestone

A second Rust layer now navigates the observed `Document.Model` and `Document.FurnList` branches, emits a flat, parent-linked record for every Header/Document node plus focused Model/FurnList projections, preserves exact raw blob bytes once, exposes contour records through the loss-preserving contour decoder, and resolves Type 3001 FastID links using the viewer-observed `F{FastID}` key convention. Viewer-derived type labels are explicitly non-authoritative; unknown types remain numeric. The adapter does not infer units, transform conventions, FaceA/FaceB, grain, edge treatments, machining intent or FDM entities.

A real user-supplied BZ85 sample has been inspected independently: 1,197 Model objects, 142 panels, 653 Type 3001 instances, 389 FurnList entries, 653/653 observed FastID links resolved, and 142 panel contours containing 572 lines plus 2 analytic arcs; 284 Butt records, 4 Plastics entries, and 899 Hole records in 384 FurnList definitions. The source file is not committed. These observations provide a real-file differential target, but the Rust CLI has not yet been run against the private sample as an integration fixture. See [BAZIS B3D Semantic Adapter Specification](BAZIS_B3D_SEMANTIC_ADAPTER_SPECIFICATION.md) and [real sample validation](../research/BAZIS_REAL_B3D_SAMPLE_VALIDATION.md).

A zero-rule, non-loadable Mapping Profile template now pins the semantic adapter ID/version; it is not eligible for runtime selection. The adapter and schema tests compile and run in BAZIS intake CI. This milestone establishes a structured observation path; it does not establish a verified BAZIS Mapping Profile or production FDM import.


### BAZIS Mapping Profile Runtime milestone

A bounded reference runtime now applies only exact, verified rules to source-bound adapter observations. It checks exact source identity, adapter ID/version, observation schema and SHA-256 binding, then matches exact record locator, typed-value kind and source value. The initial executable subset is identity, explicit enum mapping, loss-checked scalar casts, explicit numeric unit conversion, and raw/opaque preservation. Every promoted value carries rule/profile/evidence provenance. Unverified rules are skipped; unsupported transforms and conflicting target writes fail closed.

The runtime is not a BAZIS parser, source-version detector, relationship resolver, geometry transformer, FDM document builder or production approval. Coordinate transforms, relationship mapping, ordered collections and geometry decoding remain disabled pending dedicated implementations and controlled fixtures. Synthetic runtime tests do not establish real BAZIS compatibility.


### Explicit BAZIS relationship resolution milestone

Mapping Profile Runtime now has a narrow relation transform: a verified rule names an exact raw relation type and cardinality; runtime matches the source record exactly, resolves targets only within the same source-bound observation, checks dangling references and cardinality, and preserves raw edge values with full provenance. Unknown relation types are not promoted. This creates a safe mechanism for later controlled mapping of panel/feature associations without equating structural parentage with semantic ownership.

The implementation and tests use synthetic observations. No BAZIS relationship type is yet declared production-verified. Classification of targets as panels, holes, fittings, edges or machining features remains blocked on controlled native fixtures and independent cross-checks.


## 12. BAZIS-to-FDM assembly boundary

The [BAZIS-to-FDM Assembly Contract](BAZIS_FDM_ASSEMBLY_CONTRACT.md) defines the next boundary after Mapping Profile Runtime. The assembler may instantiate only explicitly declared FDM entity types and properties from exact, verified runtime outputs. Structural parentage, raw record IDs, node names, display names and geometric appearance are not entity-classification evidence.

The contract separates source decoding, semantic mapping, FDM assembly, CGM geometry validation and manufacturing eligibility. It preserves property-level provenance, source identity, ordered face-covering stacks, edge associations and opaque payloads. Unknown or conflicting manufacturing semantics remain blocked; a recognized feature is not automatically a manufacturing operation.

The initial implementation target is a deterministic planner/validator over synthetic source-bound runtime results. It must not claim real BAZIS panel classification, production material/face/edge mappings, geometry decoding or nesting/CAM/NC readiness. The associated BZ-FDM-01..18 scenarios are acceptance requirements, not completed tests.


## 27. Additional BAZIS format families — staged intake roadmap

Research recorded in `docs/research/BAZIS_ADDITIONAL_FORMATS_INTAKE_ROADMAP.md` identifies additional BAZIS artifacts that may support future manufacturing workflows. These are separate adapter and domain boundaries; they MUST NOT be folded into the current B3D/FR3D semantic path merely because some share container mechanics.

The current P0 remains the read-only B3D/FR3D structural intake, evidence-gated Mapping Profile, FDM assembly, and geometry/DXF vertical slice. No additional format is promoted to P0 by this research.

### 27.1 Candidate extensions

- **BAZIS `.f3d`:** treat as a multi-variant file family. Current evidence includes a BZ85 Header/Document tree candidate and a separate BZ80 + ZLIB + XML 8.7 candidate containing Article/FurnList/Model, hole requirements, transforms, L/A/C contour records and opaque TriData. Use a variant-aware dispatcher with distinct bounded readers and adapter identities; BZ85 reuse is limited to the BZ85 subfamily. Do not route BZ80/XML through the BZ85 parser or reuse B3D/FR3D semantics. Geometry decoding and topology validation remain explicit prerequisites.
- **BAZIS cutting-result XML:** treat as a separate exchange/result artifact with its own schema/versioned importer and result-domain model for orders, parts, boards, patterns, placements, edge data, statistics and remnants where present. It may serve as a differential oracle for controlled comparisons, but it is not the source of truth for ForgeCore's nesting algorithm and must not be conflated with native nesting input or output.
- **`Fasteners.config`:** treat as a separate source adapter into the format-neutral [Hardware Library Contract](HARDWARE_LIBRARY_CONTRACT.md). Definitions, variants, geometry resources, mounting requirements, occurrences and CAM operations remain distinct. It is not a BZ85 document by default and must not be routed through the native B3D reader. Promotion requires a concrete hardware-intake workflow and controlled fixtures.
- **BRX label templates:** treat as a separate template-import path into ForgeCore's own declarative label model. Decode known wrapper/Base64/XML structures without executing embedded PascalScript or other source scripts. Unknown expressions and script-dependent behavior remain diagnostic/unsupported. The product direction remains ForgeCore-owned label editing and PDF output; direct printer-driver integration and raster export are not implied.

### 27.2 Deferred formats

`.cutparams` may later receive a dedicated cutting-settings adapter if a real workflow requires it. Opaque `.cutres` payloads and reporting/template families such as `.fr3`, `.bzfr`, `.frw`, `.ldw` and `.xbir` remain deferred until a specific production use case, access path and validation corpus exist.

### 27.3 Promotion gates

Every additional adapter requires: exact source identity and revision strategy; a documented container/encoding boundary; loss-aware raw observation; versioned schema and adapter identity; synthetic or cleared controlled fixtures; negative/malformed-input tests; source-to-domain mapping evidence; differential checks where an independent export exists; and explicit unsupported/opaque diagnostics. Shared low-level code does not imply shared semantic compatibility. No private production project bytes, customer geometry, resource paths or identifying metadata may enter public fixtures.

### 27.4 Priority rule

The next format is selected by demonstrated production value and availability of controlled evidence, not by ease of parsing or the number of observed records. Work on these extensions must not delay or weaken current B3D/FR3D P0 acceptance gates.


## 28. BAZIS .f3d multi-variant intake research gate

The current evidence identifies at least two .f3d container candidates: BZ85 Header/Document tree samples from the ForgeCore 1.0 archive, and one private BZ80 + ZLIB + XML 8.7 sample. The BZ80 sample contains hardware-oriented Article/FurnList/Model sections, explicit hole data, transformed objects, L/A/C contour records and an opaque TriData payload. The 12 FurnList hole entries match 12 Model/Hole objects by selected values, but coordinate/value equality is not an explicit source relationship.

The BZ85 protocol is scoped to its observed subfamily in `docs/research/F3D_BZ85_COMPATIBILITY_PROTOCOL.md`. The separate BZ80/XML evidence and intake boundary are documented in `docs/research/F3D_BZ80_XML_VARIANT_RESEARCH.md`. CAD Import Verification Matrix F3D-C01..C15 and F3D-BZ80-01..15 are planned gates, not completed tests. A variant-aware dispatcher, separate adapter identities and controlled privacy-cleared fixtures are required. No .f3d parser, geometry decoder or hardware semantic mapping is implemented or production-validated; B3D/FR3D P0 remains unchanged.


## 29. Hardware Library domain boundary

The format-neutral [Hardware Library Contract](HARDWARE_LIBRARY_CONTRACT.md) defines the domain boundary for reusable furniture hardware and installation. It separates catalog definitions/variants, geometry resources, mounting requirements, assembly occurrences and installation relationships. A mounting-hole requirement is not a CAM operation, and a visualization mesh is not manufacturing geometry.

The BAZIS BZ80/XML .f3d sample is a useful structural research input for this domain, but its source field semantics, units, coordinate frames, geometry payload and relationships remain unverified. The separate BZ85/tree .f3d candidate and Fasteners.config source family retain their own adapter identities and compatibility gates. No shared semantic mapping is implied.

Verification requirements HWL-01..24 are recorded in the CAD Import Verification Matrix. They are contract-level acceptance criteria, not completed tests or implemented product features. Hardware Library implementation remains behind the current B3D/FR3D P0 intake and geometry/DXF vertical slice. No automatic drilling/CAM generation is authorized by hardware import alone.


## 30. Nesting implementation sequence

The first Nesting vertical slice is governed by [NESTING_IMPLEMENTATION_PLAN.md](NESTING_IMPLEMENTATION_PLAN.md) and [NESTING_ENGINE_VERIFICATION_MATRIX.md](../verification/NESTING_ENGINE_VERIFICATION_MATRIX.md). Implementation is staged: (N0) immutable input/geometry eligibility, (N1) deterministic planar geometry primitives, (N2) material grouping and orientation expansion, (N3) deterministic feasible-placement baseline, (N4) independent result verification, (N5) optimization and user constraints, and (N6) editing/revisions/CAM handoff.

The first slice is deliberately limited to validated planar panel regions, rectangular stock, material/thickness compatibility, fixed/orthogonal orientations, explicit clearance, stable identities, deterministic results and unplaced diagnostics. Free-angle optimization, remnant reuse, void utilization and machine-specific hold-down planning are deferred. The baseline placer is a feasibility reference, not an optimality claim. No result is CAM-eligible until an independent validator confirms it against the exact immutable input snapshot.

The verification matrix contains planned acceptance fixtures only; it does not claim that a nesting engine or geometry provider has been implemented or production-validated.


## 31. Geometry provider evaluation gate

Nesting N1 geometry implementation is gated by the [Geometry Provider Decision Record](GEOMETRY_PROVIDER_DECISION_RECORD.md) and [Planar Geometry Provider Evaluation](../research/GEOMETRY_PROVIDER_EVALUATION.md). No production geometry dependency has been selected. An isolated Rust iOverlay/iCurve spike is the leading experiment; its fixture, precision, determinism, deployment and license evidence must pass before dependency promotion. This planar decision does not select ForgeCore's future general-purpose 3D kernel.


## 32. First executable application prototypes

The application track is governed by [FIRST_EXECUTABLE_PROTOTYPES_PLAN.md](../product/FIRST_EXECUTABLE_PROTOTYPES_PLAN.md). It establishes an explicit sequence: (P0) real-file Rust BAZIS CLI integration, (P1) BAZIS Viewer alpha, (P2) Nesting MVP alpha, and (P3) CAM Toolpath Inspector alpha. These are executable vertical slices, not claims that the complete product areas are implemented.

The first visible application is the read-only BAZIS Viewer. Its UI framework remains subject to a Windows x64 viewport/docking/large-tree spike and ADR. UI code must consume validated adapter/service outputs and must not parse B3D directly. The Viewer is not a manufacturing validation tool; unresolved units, transforms, FaceA/FaceB and machining semantics remain explicit diagnostics.
