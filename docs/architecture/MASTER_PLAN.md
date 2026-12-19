# ForgeCore 2.0 — Master Plan

**Status:** Draft  
**Version:** 0.1  
**Last updated:** 2026-12-19

## 1. Product direction

ForgeCore 2.0 is a modular CAD/CAM platform intended to become an independent engineering and manufacturing environment.

The chosen strategy is **Hybrid → Independent**:

- ForgeCore owns its domain model, document architecture, canonical geometry model, manufacturing semantics, application contracts, and workflows.
- External geometry kernels, format libraries, and specialized components may be used where they provide proven capabilities.
- Such dependencies are isolated behind replaceable interfaces and must not define ForgeCore's native data or public domain contracts.
- The long-term objective is a complete product whose core workflows do not require another commercial CAD application to own or operate project data.

Independence is an architectural direction, not a requirement to recreate every geometric algorithm immediately. The priority is ownership of the data, contracts, and product roadmap, with the ability to replace implementation dependencies incrementally.

## 2. Product vision and scope

The platform is intended to support:

1. creation, import, inspection, and editing of engineering documents;
2. parts, assemblies, geometry, design intent, and manufacturing information;
3. both parametric and direct modeling;
4. preparation of production data, including nesting and CAM;
5. exchange with external CAD/CAM and manufacturing systems;
6. preservation of source information, provenance, diagnostics, and document history.

Early workflows may be informed by panel and furniture manufacturing, including BAZIS interoperability. The core model must remain vendor-neutral and extensible to other engineering domains.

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

### 4.3 Geometry services and kernel adapters

Applications call geometry services expressed in ForgeCore concepts. Kernel adapters translate supported operations to and from concrete geometry engines.

Candidates may include Open CASCADE, CGAL for suitable algorithmic areas, commercial kernels, and Rust-native implementations. No kernel is selected by this plan. Evaluation must consider operation coverage, robustness, topology behavior, performance, licensing, platform support, deployment, and maintenance.

Kernel-specific types must not leak into FDM or stable application contracts. Capability gaps and conversion limitations must be explicit.

### 4.4 Applications and workflows

Initial conceptual application areas are:

- **Hub:** optional launch, discovery, compatibility, and update coordination;
- **Import:** source inspection, parsing, mapping, conversion, and diagnostics;
- **Geometry:** 2D/3D creation, inspection, and editing;
- **Nesting:** sheet and material layout;
- **CAM:** operation planning, simulation, and post-processing;
- **Drawing:** technical documentation and annotation;
- **Data:** project, catalog, and manufacturing-data workflows.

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

The sequence below follows architectural dependencies and technical risk. Calendar dates are intentionally deferred until scope and capacity are estimated.

### Phase 0 — Architecture and feasibility

Deliverables:

- approved Master Plan;
- FDM specification;
- Canonical Geometry Model specification;
- technology evaluation and ADR register;
- module and API boundary map;
- experiments for high-risk technical questions.

**Exit criteria:** core concepts and boundaries are reviewable; major risks have evidence or explicit investigation plans; no critical technology is selected by assumption.

### Phase 1 — Foundation

Deliverables:

- identity and typed entity model;
- document model and native-package prototype;
- schema versioning and migration framework;
- provenance and unknown-data preservation;
- validation and diagnostic conventions;
- serialization and round-trip tests.

**Exit criteria:** documents can be created, saved, reopened, validated, and migrated without silent data loss.

### Phase 2 — Canonical geometry and kernel evaluation

Deliverables:

- geometry type catalog and invariants;
- Geometry Kernel Interface;
- evaluation of at least two viable implementation candidates, or a documented justification for narrowing the field;
- representative curve, surface, B-rep, transform, and topology tests;
- kernel-independent geometry fixtures.

**Exit criteria:** the canonical model is not coupled to one kernel; operation coverage and limitations are measurable.

### Phase 3 — Modeling foundations

Deliverables:

- initial sketch and curve workflows;
- direct geometry editing foundation;
- parametric dependency and recompute prototype;
- persistent topology identity strategy;
- undo/redo and change-tracking design.

**Exit criteria:** representative edits are deterministic, validated, and recoverable; parametric/direct interaction is specified.

### Phase 4 — First integrated application workflow

Deliverables:

- one usable desktop workflow;
- native document open/save;
- geometry inspection and editing;
- diagnostics and recovery UX;
- minimal document handoff between modules.

**Exit criteria:** an end-to-end workflow operates without an external CAD application acting as project owner.

### Phase 5 — Interoperability

Deliverables:

- BAZIS importer built against the new contracts;
- STEP, 3DM, and DXF adapters where justified by validated use cases;
- source preservation and conversion reports;
- paired input/output regression corpus.

**Exit criteria:** supported data mappings have verified fidelity; unsupported and ambiguous information is reported and preserved where possible.

### Phase 6 — Manufacturing applications

Stage the following capabilities independently:

- manufacturing feature model;
- nesting and optimization;
- CAM planning, simulation, and post-processing;
- machine and postprocessor capability model;
- production-system integrations.

**Exit criteria:** production output is enabled only after geometry, operation semantics, machine constraints, and generated output pass domain-specific validation.

### Phase 7 — Independence and product hardening

Deliverables:

- standalone installation and update strategy;
- optional Hub;
- selective dependency replacement where justified;
- compatibility and support policy;
- security, crash recovery, performance, and release validation.

**Exit criteria:** core workflows operate without requiring a third-party CAD product. Optional libraries may remain, provided ForgeCore owns its data and can replace them through documented boundaries.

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

1. Review and approve this Master Plan.
2. Specify FDM entities, relations, identity, and preservation rules.
3. Specify the Canonical Geometry Model and its boundary with geometry kernels.
4. Establish the technology evaluation matrix and ADR register.
5. Prototype the highest-risk architectural boundaries before selecting the production stack.

---

## Decision summary

ForgeCore 2.0 follows **Hybrid → Independent**. ForgeCore owns its data, semantics, canonical models, and product workflows. Third-party technologies are replaceable implementation components, not authorities over the product architecture.
