# ForgeCore 2.0 — Manufacturing-First Product Scope and Workflows

**Status:** Draft  
**Version:** 0.1  
**Last updated:** 2026-12-19  
**Authority:** Product direction proposal; subordinate to the Master Plan until reviewed.

## 1. Executive direction

ForgeCore 2.0 should initially be developed as a **manufacturing-first CAD/CAM production platform** for working with projects created in external CAD systems.

The first product objective is not to replace the user's design environment or to compete immediately as a general-purpose modeling system. It is to reduce the time, manual effort, and error risk between receiving an external project and releasing verified CNC programs for the user's own production equipment.

The initial priority is to ingest, inspect, normalize, prepare, nest, machine, validate, and release manufacturing data originating from systems such as BAZIS and Rhinoceros (Rhino), with other sources added according to demonstrated demand.

ForgeCore must own its normalized manufacturing data and workflow state. External CAD applications and file formats are sources/adapters, not the authority for ForgeCore's internal production model.

## 2. Product objective and success criteria

### 2.1 Primary objective

Reduce engineering/programming lead time and manual intervention required to turn customer or partner CAD projects into reliable, production-ready CNC output.

### 2.2 Initial success measures

The product should be evaluated against measurable shop-floor outcomes:

- elapsed time from project receipt to approved NC release;
- hands-on operator/programmer time per job;
- percentage of imported parts requiring manual repair or reinterpretation;
- percentage of jobs completed without returning to the source CAD system;
- nesting material utilization and remnant handling;
- CAM operation programming time per part and per sheet;
- number and severity of import, geometry, tooling, and postprocessing errors found before machining;
- repeatability of rerunning the same job with the same inputs and configuration.

Targets and baseline measurements must be collected from real workflows before numerical acceptance thresholds are set.

## 3. Initial users and operating context

Primary users are production engineers, CNC programmers, nesting operators, and manufacturing technologists who receive projects designed by other people or organizations.

Their source projects may be incomplete, inconsistent, or authored under conventions that differ from the receiving shop's processes. ForgeCore must therefore prioritize inspection, explicit assumptions, diagnostics, and controlled normalization over assuming that every imported model is clean or production-ready.

The first domain focus appears to be sheet/panel and furniture-related manufacturing, but the model and adapters must not hard-code that domain into the platform foundation.

## 4. Primary end-to-end workflow

The first integrated workflow should be:

1. **Receive** — register an external project, its files, source application/version when known, and job/customer metadata.
2. **Inspect** — inventory files and model content; identify parts, assemblies, materials, thicknesses, units, coordinate systems, layers/names, geometry types, and missing/ambiguous information.
3. **Import** — parse supported source formats through isolated adapters. Preserve the original source unchanged.
4. **Normalize** — map source objects into a ForgeCore manufacturing-oriented project model. Preserve source identifiers and lineage; record every inferred, transformed, unsupported, or lossy mapping.
5. **Validate** — check geometry closure/planarity as applicable, duplicates, self-intersections, open contours, invalid solids, units, thickness, grain/direction constraints, material assignments, and other domain rules.
6. **Prepare** — classify parts and manufacturing features; apply explicit production rules, allowances, labels, machining sides, and process templates where supported.
7. **Nest** — group compatible parts, select stock/material, calculate sheet layouts, respect rotation/grain/clamping/tooling constraints, and report utilization and remnants.
8. **Plan CAM** — assign operations, tools, setups, machining strategies, parameters, and machine constraints using controlled templates and rules.
9. **Simulate and verify** — check toolpath geometry, collisions/limits where supported, operation completeness, postprocessor compatibility, and NC output invariants.
10. **Release** — generate NC programs and associated job artifacts with traceable input revisions, configuration, postprocessor, validation results, and approval state.
11. **Repeat and revise** — when source data or production requirements change, identify affected parts, nests, operations, and NC outputs rather than silently reusing stale results.

This workflow is the product's first vertical slice. It may be delivered incrementally, but the contracts between stages must be explicit.

## 5. Initial application priorities

The initial priorities are based on the stated product goal, not on implementation convenience.

### P0 — Required for the first useful production workflow

- source project intake and file/job organization;
- import adapters for the first validated BAZIS and Rhino workflows;
- model/part inspection and conversion diagnostics;
- normalized part and manufacturing data model;
- geometry validation and repair/preparation primitives;
- sheet nesting with material, thickness, rotation, grain, and machine constraints as applicable;
- CAM operation assignment and reusable process templates;
- machine/tool/postprocessor configuration;
- NC generation, simulation/verification gates, and release traceability.

### P1 — High-value automation after the first vertical slice

- batch processing of multiple projects and parts;
- rule-based material, tool, and operation assignment;
- automatic feature recognition with confidence and review states;
- reusable customer/shop templates;
- remnant inventory and reuse;
- automatic change detection and selective regeneration;
- production reports, estimates, and job packaging;
- additional CAD/CAM source adapters based on customer demand.

### P2 — Later capabilities

- general-purpose parametric and direct modeling;
- broad drafting/documentation authoring;
- advanced assembly design and kinematics;
- shared live editing across multiple applications;
- general CAD authoring features unrelated to the first manufacturing workflows.

P2 is not excluded from the architecture. It is deliberately deferred so it does not delay the manufacturing-first product.

## 6. Source interoperability strategy

### 6.1 Source systems

The first source systems to investigate are:

- BAZIS — exact products, versions, export mechanisms, and available APIs must be confirmed from real shop examples;
- Rhinoceros — exact Rhino versions, source object types, block/instance use, layers, attributes, and export paths must be confirmed;
- other CAD systems — added only when representative projects and business value justify them.

Do not assume that a file extension alone defines the complete source contract. A source may involve multiple linked files, libraries, materials, metadata, scripts, or application-specific conventions.

### 6.2 Import contract

Each adapter must report:

- detected source application/version, if known;
- files and resources consumed;
- source objects recognized and mapped;
- object/property identity retained or newly assigned;
- units and coordinate assumptions;
- exact, transformed, approximated, inferred, and unsupported data;
- warnings/errors and affected source entities;
- whether a round-trip back to the source format is supported (not assumed).

The original source files must remain unchanged. Normalized ForgeCore data and derived artifacts must be stored separately and linked to the source through provenance.

### 6.3 Neutral formats

STEP, 3DM, DXF, and other neutral formats may be useful adapters, but they must be evaluated against actual workflows. A neutral format is not automatically lossless and may omit manufacturing intent, material metadata, assembly semantics, or source-specific attributes.

Use the richest reliable source path available for each workflow. Where only geometry is available, make the loss of higher-level semantics explicit and provide controlled ways to enrich the manufacturing model.

## 7. Manufacturing-oriented domain model

The normalized model must distinguish at least:

- source project and source file;
- production job/order and job revision;
- imported source document;
- part definition and part instance/occurrence;
- geometric representation and geometry validation state;
- material, stock type, thickness, dimensions, grain/direction, and constraints;
- manufacturing feature or recognized feature, including recognition status;
- nesting group, sheet, placement, orientation, and remnant;
- machine, axis/capability profile, workholding/setup, and coordinate frame;
- tool and tool assembly where required;
- CAM operation, strategy, parameters, dependencies, and operation status;
- toolpath or derived machining result;
- postprocessor and its version/configuration;
- NC program/output artifact;
- validation report, approval, and release record.

This is a conceptual inventory, not a final FDM entity catalog. Entity boundaries, identities, cardinalities, and version semantics must be defined in FDM and the relevant manufacturing specifications.

A geometric feature is not a CAM operation. A recognized feature may be a candidate for an operation, but automated assignment must carry its rule, evidence, confidence/review state, and validation status.

## 8. Automation strategy

Automation should be introduced as deterministic, inspectable rules rather than opaque one-click behavior.

A production rule should declare:

- inputs and preconditions;
- target scope and selection criteria;
- parameters and defaults;
- machine/material/tool constraints;
- output entities and derived artifacts;
- validation checks;
- confidence or review requirements where inference is involved;
- provenance and rule/version identity;
- failure behavior and rollback/recovery.

The system must distinguish:
- automatically assigned and fully validated;
- automatically suggested but awaiting approval;
- inferred with uncertainty;
- manually overridden;
- unsupported or blocked.

An operator must be able to understand why a part received a material, nest placement, machining operation, tool, or postprocessor setting. Manual overrides must be explicit and traceable.

## 9. Production safety and NC release

NC output is a controlled release artifact, not just an export file.

Before release, ForgeCore must verify, to the extent supported by the selected machine and postprocessor contracts:

- source and normalized geometry revision;
- units, coordinate frames, stock dimensions, and setup;
- operation completeness and dependency status;
- tool availability and compatibility;
- machine capability and axis constraints;
- toolpath validity and collision/limit checks where supported;
- postprocessor identity, version, and configuration;
- generated NC syntax and required machine-specific invariants;
- unresolved diagnostics and required approvals.

A successful file write is not evidence that an NC program is safe to run. The release gate must be machine/postprocessor-specific and backed by regression fixtures and shop-floor validation.

The initial product must not claim universal machine safety or universal postprocessor compatibility.

## 10. Architecture consequences

This product direction changes implementation priority but does not invalidate the foundational architecture.

### FDM

FDM remains first because all stages need stable identities, documents, references, provenance, typed properties, diagnostics, and versioning.

However, FDM's initial core catalog should prioritize production jobs, imported documents, parts/occurrences, materials, manufacturing features, nesting, CAM operations, machine/tool configuration references, and release artifacts. General CAD authoring entities may be deferred.

### Canonical Geometry Model

The geometry specification must prioritize the representations and operations needed by import, validation, nesting, and CAM:

- 2D contours and planar regions;
- curves, arcs, splines, and NURBS;
- coordinate frames, transforms, units, and tolerances;
- surface/solid representations required by the first CAM workflows;
- topology and persistent references only to the level justified by those workflows;
- geometry repair, approximation, validity, and conversion diagnostics.

Do not design the entire geometry system around an assumed future interactive modeler. Confirm required representations against actual source files and machining operations.

### Geometry services and kernel evaluation

Evaluate kernels and libraries against the first manufacturing vertical slice: import fidelity, planar contour processing, offsets, booleans, surface/solid operations needed for CAM, robustness, performance, licensing, deployment, and replaceability.

A kernel's feature list alone is not sufficient. Use representative fixtures and measured operations.

### Applications

The initial product should prioritize Import/Job Intake, Data/Job Management, Nesting, CAM, Machine/Postprocessor configuration, and validation/release workflows. A general Geometry modeling application is secondary; geometry inspection and repair tools are still needed inside the manufacturing workflow.

### Parametric and direct modeling

Both remain valid long-term capabilities, but neither should dominate the first release. Imported geometry must be usable for production without requiring a parametric history tree or conversion into a fully editable native design model.

## 11. Revised delivery roadmap proposal

### Stage A — Confirm the real production workflow

- collect representative, legally shareable or anonymized BAZIS and Rhino projects;
- document source versions and export paths;
- document current operator steps from project receipt to NC release;
- inventory machines, controllers, tools, postprocessors, materials, and constraints;
- establish baseline time/error/material-utilization measurements.

**Exit:** one representative job can be described end-to-end, including exceptions and acceptance checks.

### Stage B — FDM and manufacturing data foundation

- stabilize the minimal FDM contract;
- define source project, import result, part, material, manufacturing feature, job, and artifact semantics;
- define provenance, revision/dependency state, and diagnostics;
- create synthetic fixtures and round-trip tests.

**Exit:** imported and normalized manufacturing data can be identified, validated, versioned, and traced without selecting a geometry kernel.

### Stage C — Import and geometry normalization proof

- implement one narrow BAZIS intake path and one Rhino intake path, based on confirmed source mechanisms;
- preserve original inputs;
- normalize a representative part set;
- report unsupported and ambiguous content;
- validate geometry and units.

**Exit:** the same job can be inspected and represented consistently in ForgeCore, with known fidelity limits.

### Stage D — Nesting vertical slice

- implement material/stock definitions and compatibility rules;
- group compatible parts;
- calculate and visualize placements;
- support required rotation, grain, spacing, edge, clamping, and tool constraints;
- calculate utilization and remnant outputs;
- validate repeatability and geometry integrity.

**Exit:** a representative production job can be nested and independently checked against shop expectations.

### Stage E — CAM and NC release vertical slice

- define machine, tool, setup, operation, and postprocessor contracts;
- implement a limited set of high-value operations;
- provide templates and controlled automation;
- simulate/verify supported toolpaths;
- generate NC through a selected postprocessor;
- validate output against known-good programs and machine-specific tests.

**Exit:** one representative job can progress from imported source through nesting and CAM to a reviewed NC release on a target machine.

### Stage F — Automation and scale

- batch intake and processing;
- rule-based classification and operation assignment;
- template libraries and reusable job presets;
- selective recomputation after source changes;
- remnant management and production reporting;
- additional source formats and machine profiles.

**Exit:** measured reduction in manual programming time and repeatable processing across a representative job set.

### Stage G — Broader CAD independence

- expand direct and parametric modeling;
- broaden geometry editing and authoring;
- add drawing and advanced assembly workflows;
- selectively replace external dependencies where justified.

This stage follows evidence from production use; it must not block the earlier manufacturing workflow.

## 12. Information needed from production

The following information has the highest value for architecture and technical evaluation. It can be provided gradually and does not need to be prepared as a formal report.

1. **Representative source projects:** one ordinary BAZIS job and one ordinary Rhino job, with customer-identifying information removed where necessary. Do not upload proprietary material unless sharing is authorized. If files cannot be shared, screenshots, exported neutral samples, object inventories, and verbal descriptions are useful.
2. **Source versions and intake path:** exact BAZIS product/version, Rhino version, file extensions, linked resources, and how projects are currently handed over.
3. **Target machines:** machine make/model, controller, axes, working envelope, tooling and workholding constraints. Do not publish credentials or confidential machine-network details.
4. **Current CAM process:** software used today, operations performed, postprocessors, manual steps, repeated settings, and common failure points.
5. **Nesting rules:** materials, stock sizes, thicknesses, grain direction, rotation restrictions, spacing, edge margins, clamping zones, labels, and remnant policy.
6. **Priority operations:** the most frequent operations and the first machine/workflow that would deliver measurable value.
7. **Acceptance evidence:** examples of known-good nests, toolpaths, NC programs, and the checks an experienced operator performs before release. Sensitive programs should remain private unless approved for sharing.

## 13. First product decisions to confirm

The following are proposed assumptions to validate, not decisions silently imposed by this document:

- The first production domain is sheet/panel and furniture-related CNC work.
- BAZIS and Rhino are the first two source ecosystems to investigate.
- The first release is judged by production throughput and reliability, not by completeness of native CAD modeling.
- Imported geometry can be manufactured without first becoming a fully parametric native design.
- The first target machine and postprocessor should be selected from actual production demand.
- Human approval remains required wherever geometry interpretation, feature recognition, or machine safety is uncertain.

## 14. Immediate next actions

1. Review this product direction with the user and confirm or correct the assumptions in Section 13.
2. Update the Master Plan roadmap to make import, normalization, nesting, CAM, and NC release the first integrated workflow.
3. Revise FDM's initial domain priorities around production jobs and manufacturing data while retaining CAD concepts as supported, deferred capabilities.
4. Rewrite the Geometry Model specification scope around import, validation, nesting, and CAM requirements.
5. Create a technology evaluation matrix driven by real source files, target machines, and measurable operations.
6. Define a narrow end-to-end demonstrator before broad implementation.\n7. Define the machine-independent CAM Toolpath IR and semantic motion metadata before designing concrete postprocessors.

---

## Decision summary

ForgeCore 2.0 should first replace the receiving shop's fragmented workflow for processing externally authored CAD projects. Its first valuable outcome is a reliable path from BAZIS/Rhino intake to normalized manufacturing data, nesting, CAM, verification, and NC release. General-purpose CAD authoring remains a supported long-term direction but is not the first delivery priority.
\n\n## 15. Related architecture specifications\n\n- [FDM Specification](../architecture/FDM_SPECIFICATION.md) — shared domain identity, provenance, revisions, and manufacturing entities.\n- [CAM Toolpath IR Specification](../architecture/CAM_TOOLPATH_IR_SPECIFICATION.md) — semantic motion roles, process-state metadata, per-segment feed/spindle control, and canonical arc geometry.\n