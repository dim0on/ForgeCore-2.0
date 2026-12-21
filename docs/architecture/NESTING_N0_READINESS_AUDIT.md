# ForgeCore 2.0 — Nesting N0 Readiness Audit

**Status:** Reviewed against repository head on 2026-12-21  
**Scope:** Determine whether Stage N0 (input and geometry eligibility) can be implemented against existing FDM/CGM contracts without introducing duplicate or speculative domain models.

## 1. Executive conclusion

**N0 is architecturally specified but not yet implementation-ready as an integrated FDM/CGM module.**

The repository contains useful and mutually consistent architectural contracts for FDM, CGM and Nesting. However, the current tree does not contain a shared FDM runtime/entity catalog, a persisted or in-memory CGM resource implementation, a geometry-service implementation/adapter, or a Nesting job input contract. The only Rust crate currently present is the BAZIS BZ85 structural reader. Existing Python tooling is focused on BAZIS intake, profile resolution, fixtures and assembly planning.

Implementing N0 now as a standalone validator would require inventing its own part, geometry, material, revision and diagnostic DTOs. Those types would duplicate or prematurely freeze contracts that belong to FDM/CGM and would create migration work. That is not an acceptable foundation for the manufacturing workflow.

**Decision:** do not implement an integrated N0 validator yet. First close the minimum contract/runtime gaps listed below. This is a sequencing decision, not a change to the Nesting roadmap.

## 2. Repository evidence reviewed

The audit was performed against branch `product/manufacturing-first-workflow`.

| Artifact | Observed state | Relevance to N0 |
|---|---|---|
| `docs/architecture/FDM_SPECIFICATION.md` v0.3 | Logical domain contract; explicitly leaves serialization and geometry structures to other specifications | Defines concepts and invariants, but does not provide executable Part/Occurrence/Material runtime types |
| `docs/architecture/CANONICAL_GEOMETRY_MODEL.md` v0.1 | Detailed kernel-independent geometry vocabulary and service boundary | Defines regions, loops, frames, units, quality, confidence and outcomes, but no concrete resource/service implementation was found |
| `docs/architecture/NESTING_ENGINE_SPECIFICATION.md` v0.3 | Defines N0–N6, eligibility checks and downstream requirements | Good behavioral target; does not yet provide a versioned executable job/input/result contract |
| `docs/architecture/NESTING_IMPLEMENTATION_PLAN.md` | Defines implementation stages and provider-neutral geometry service | Explicitly calls for contracts and service interfaces before algorithm implementation |
| `schemas/bazis-assembly-plan.schema.json` | BAZIS FDM assembly-plan exchange/runtime artifact | BAZIS-intake-specific; not a canonical Nesting input schema |
| `tools/bazis_fdm_assembler/` | Python BAZIS assembly planner/runtime integration | Does not constitute a general FDM document runtime or CGM geometry service |
| `crates/bazis-native-reader/` | Rust BZ85 structural reader | Reads source structure; deliberately does not assign manufacturing semantics or provide canonical geometry |
| `schemas/` | Current schemas cover BAZIS observations, snapshots, mapping profiles, fixtures and assembly plan | No general CGM planar-region schema or Nesting job schema was found |
| `tools/` | Current executable Python tools are BAZIS-focused | No shared geometry provider or Nesting engine implementation was found |

The FDM specification explicitly states that it does not define canonical geometric representations or geometry-kernel APIs. The CGM specification defines those logical representations and service boundaries, but its existence must not be mistaken for an implementation.

## 3. What can be reused without redesign

The following decisions are sufficiently specified to carry directly into implementation:

### 3.1 FDM semantics

- Stable document/entity identity; part definition and part occurrence are distinct.
- Geometry is referenced, not embedded as provider-native objects in FDM.
- Manufacturing features and manufacturing operations are different concepts.
- Source, imported, generated, inferred and transformed data must remain distinguishable through provenance/confidence.
- Unknown, unsupported, unresolved and stale data must remain explicit rather than being silently defaulted.

### 3.2 CGM semantics

- Geometry resources are immutable and revisioned.
- Units, coordinate frames, tolerances, quality and provenance are explicit.
- Planar regions have explicit outer/inner loop topology and containment hierarchy.
- Exact geometry, bounded approximation, tessellation and opaque geometry are distinct.
- Geometry service outcomes are structured: `success_exact`, `success_approximate`, `invalid_input`, `unsupported`, `indeterminate`, `resource_limit`, `provider_failure`.
- Healing is explicit and creates a derived revision; N0 must not repair geometry implicitly.

### 3.3 Nesting eligibility behavior

The N0 checks in the Nesting specification are appropriate as the target gate:

- traceable immutable source/document/part/geometry revisions;
- unambiguous resolution from instance to part definition and manufacturing profile;
- explicit units and planar manufacturing frame;
- known or explicitly job-overridden material identity and nominal thickness;
- valid closed region topology with no unresolved self-intersection or ambiguous containment;
- representation quality/confidence adequate for the selected policy;
- bounded approximation error adequate for the decision margin;
- face, grain and orientation restrictions sufficiently resolved.

N0 should produce eligible instances and rejected/quarantined instances with structured diagnostics. It should not create placements or perform implicit repair.

## 4. Missing implementation prerequisites

The following are real blockers to an integrated N0 implementation:

| Missing prerequisite | Why N0 needs it | Required outcome |
|---|---|---|
| Governed FDM core type catalog | N0 needs authoritative types and required fields for Part Definition, Part Occurrence, Material/Stock and Manufacturing Profile | Stable type IDs, versions, required/optional fields and relation constraints |
| FDM runtime/document access API | N0 must resolve entities and relations against a specific immutable document snapshot | Read-only typed access with explicit unresolved/incompatible/stale states |
| Canonical geometry resource descriptor/runtime | N0 must resolve geometry ID + revision and inspect units, frame, topology, quality and confidence | Provider-neutral resource handles/descriptors and immutable revision resolution |
| Planar region validation service | Closure, planarity, containment and self-intersection cannot be safely reimplemented inside N0 | Provider-neutral operations returning the CGM outcome envelope and diagnostics |
| Geometry provider capability profile | Eligibility depends on whether required operations are exact, approximate or unsupported | Declared capabilities, provider/version/build, tolerance and error bounds |
| Nesting input snapshot contract | N0 needs an authoritative boundary for job overrides, quantities, policies and input fingerprint | Versioned immutable job snapshot schema/type |
| Shared diagnostic contract | Rejected/quarantined output must be actionable and machine-readable | Stable diagnostic code, severity, subject locator, evidence and remediation hint |
| Face/grain semantic mapping contract | N0 cannot infer Face A/B, texture direction or physical flip semantics from geometry alone | Explicit resolved/unknown state and policy evaluation rules |

A BAZIS-specific assembly plan or native-reader observation must not be promoted to any of these canonical contracts by implication.

## 5. Minimal implementation sequence before N0

The recommended next increments are deliberately narrow:

### N0-P1 — Governed Production Part Model and FDM catalog

The canonical production entity vocabulary is now proposed in [PRODUCTION_PART_MODEL.md](PRODUCTION_PART_MODEL.md), linked from FDM. It is deliberately broader than the first Nesting slice and covers:
- Part Definition and Part Occurrence / Production Job context;
- geometry sets and named CGM resource roles, including nominal dimensions, derived bounds and manufacturing envelopes;
- planar contours, boundary loops, curved perimeter segments, internal loops and 2.5D/3D geometry references;
- physical Face A/B semantics, face-local frames, physical flip and separate in-plane rotation/mirror;
- core material, stock, ordered face finish stacks and per-boundary edge treatments;
- multiple face profiles and reverse-side manufacturing features;
- holes, slots, pockets, curved cutouts, reliefs and other manufacturing features;
- Manufacturing Operations as a separate layer from features and CAM Toolpath IR;
- provenance, confidence, unknown/opaque preservation and dependency invalidation.

The initial P1 machine-readable baseline now includes the Part Definition profile, revision-pinned Production Job input snapshot, Part Occurrence quantities, Material Definitions and physical Stock Definitions. A reference validator checks occurrence-to-part revision links, material references, duplicate identities and material/stock/part thickness compatibility. This remains a contract-level model; no persistent FDM document store/runtime is implemented. The first Nesting consumer remains planar; it must not become a second, reduced Part model.

**N0-P1 progress (draft baseline created):** the governed entity/relation vocabulary now exists in `schemas/fdm-production-part-catalog.json`; the initial panel-oriented profile is described by `schemas/fdm-production-part.schema.json`. A representative asymmetric carved-front fixture and contract tests are present under `verification/fixtures/fdm-production-part/` and `tools/fdm_contract/`. This is a draft schema/fixture baseline, not yet a production FDM runtime or validated importer output. Remaining P1 work includes full runtime document/entity access, shared revision-resolution semantics, material override policy, and migration/version policy.

### N0-P2 — CGM-Panel-2D executable descriptor contract

**Draft descriptor baseline created:** `schemas/cgm-panel-2d-resource.schema.json`, with a synthetic region-with-hole fixture and structural contract tests. It captures the following for a resolved planar manufacturing region:
- geometry resource ID and immutable revision;
- representation kind and quality;
- semantic confidence;
- unit and coordinate-frame identity;
- plane/normal and local 2D frame mapping;
- outer/inner loop references and topology status;
- declared approximation/error bounds;
- provenance and diagnostics.

The descriptor must reference actual canonical region data; it must not reduce the region to a bounding box or an unverified polyline.

The descriptor validator checks identity uniqueness, loop declarations, containment references and approximation metadata only. It does not prove geometric closure, planarity, self-intersection or clearance. Those remain geometry-provider responsibilities.

### N0-P3 — Geometry service interface and test double

**Draft interface and scripted test double created:** `tools/fdm_contract/geometry_service.py`. It exposes exact revision/fingerprint resolution, planar-region validation with explicit tolerance, and approximation error-bound assessment. The scripted provider is marked non-production and only returns fixture-authored evidence. Tests cover missing revisions, fingerprint mismatch, tolerance mismatch, missing evidence and exceeded decision margins.

The minimal service interface needed by N0 is:
- resolve resource/revision;
- validate region topology and planarity;
- report representation quality/capabilities;
- calculate or verify the error bound against a requested decision margin.

Use a deterministic test double for contract tests. A test double is not a production geometry provider and must be labelled as such.

### N0-P4 — Versioned Nesting input snapshot and diagnostic envelope

**Draft P4 contracts created:** `schemas/fdm-production-job-input.schema.json` defines the immutable, revision-pinned input snapshot; `schemas/forgecore-diagnostic.schema.json` defines the shared diagnostic vocabulary; `schemas/nesting-eligibility-report.schema.json` defines N0's per-occurrence eligibility output. Synthetic fixtures and schema tests are included. The report is explicitly not a placement/layout result.

Material overrides remain deferred; thickness, orientation, face/grain policy and source resource revisions are explicit.

### N0-P5 — Implement N0 validator

**Initial N0 implementation created:** `tools/fdm_contract/nesting_n0.py` consumes the revision-pinned job snapshot, CGM descriptor and geometry-service interface. It checks part/material/stock references and thickness, orientation/grain/physical-face policy, exact CGM resource fingerprints, descriptor declarations, provider topology/planarity result and approximation error budget. It emits the versioned per-occurrence eligibility report. The initial profile resolves the exact FDM Part Profile resource by ID/revision/fingerprint and cross-checks its identity, material, thickness, Face A/B mapping, face state, grain state and nesting-region reference against the job snapshot. It also requires exact CGM region resolution, resolved stock face/grain semantics, honors source diagnostics that block Nesting, and never performs packing, placement or geometry repair. Both FDM and CGM resolvers used in tests are scripted non-production doubles.

The module must not parse BAZIS directly, create canonical geometry, select a production geometry provider, or perform automatic healing.

## 6. Explicit non-goals for this increment

Do not:
- implement a packing/placement algorithm;
- introduce a production geometry-kernel dependency;
- treat bounding boxes as final geometry validation;
- infer physical face or texture direction from source field names, booleans or display orientation;
- silently repair open/invalid contours;
- convert opaque or unbounded-approximation geometry into nestable geometry;
- make the BAZIS assembly-plan schema the general Nesting input format;
- create a second FDM model local to the Nesting package.

## 7. Acceptance criteria for declaring N0 implementation-ready

N0's first reference implementation is now present, but it is not production-ready until all of the following are true:

1. The FDM type catalog identifies the canonical part, occurrence, material/stock and manufacturing-profile concepts.
2. A read-only runtime API resolves these types and their relations against an immutable snapshot.
3. The CGM descriptor resolves an immutable planar-region revision with explicit units, frame, topology, quality and confidence.
4. The geometry service exposes the required N0 operations with structured outcomes and diagnostics.
5. The Nesting job snapshot defines explicit overrides and policies without changing source FDM entities.
6. Face/grain/orientation uncertainty is represented as unknown/blocked, never silently defaulted.
7. Contract tests prove that invalid, opaque, stale, unresolved and indeterminate inputs cannot be marked eligible.

## 8. Recommended next action

Proceed with **N0-P5: implement the eligibility validator** as a pure consumer of the versioned FDM job snapshot, CGM planar-region descriptor and geometry-service interface. It must remain fail-closed and must not perform packing, placement or geometry repair. The scripted provider remains test-only; production geometry-provider selection still requires an ADR and evidence. Keep these as shared ForgeCore contracts, not Nesting-private types.

---

This audit records repository implementation readiness only. It does not claim that real BAZIS production projects have passed end-to-end FDM/CGM/Nesting validation.
