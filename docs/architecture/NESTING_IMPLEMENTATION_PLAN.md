# ForgeCore 2.0 — Nesting Implementation Plan

**Status:** Proposed implementation sequence  
**Version:** 0.1  
**Last updated:** 2026-12-21  
**Scope:** First machine-independent 2D sheet-nesting vertical slice

## 1. Purpose

This plan converts the Nesting Engine Specification into a bounded implementation sequence. Each stage has explicit inputs, outputs, failure behavior and exit gates.

The first objective is a deterministic, independently verifiable placement engine that cannot accept invalid geometry or silently violate manufacturing constraints. Optimization quality is improved only after geometric correctness is established.

## 2. First vertical-slice boundary

The first nesting slice is limited to:
- planar panel parts with validated manufacturing regions;
- rectangular stock sheets with rectangular usable bounds;
- material identity and nominal thickness compatibility;
- fixed and 90-degree orientation policies;
- explicit part-to-part and part-to-sheet clearance;
- stable part-instance and placement identities;
- deterministic placement results and validation reports;
- unplaced-part diagnostics and label data.

Free-angle optimization, remnant inventory/reuse, void utilization, automatic machine vacuum/clamp planning, CAM sequencing and machine-specific restrictions remain outside the first slice. Their contracts remain extensible but must not delay the first reliable result.

## 3. Required architectural boundaries

### 3.1 Input adapter

Nesting consumes normalized, immutable job inputs. It does not read BAZIS, Rhino, DXF or native project files directly.

The input adapter resolves FDM entities and CGM geometry references into a validated nesting input snapshot. The snapshot records source artifact fingerprint, document/job revision, part definition and instance IDs, geometry resource/revision IDs, material/thickness assignments, face/grain policies and provenance.

### 3.2 Geometry service

Nesting depends on a provider-neutral planar geometry service. The engine requests operations through ForgeCore descriptors and receives structured outcomes: success_exact, success_approximate, invalid_input, unsupported, indeterminate, resource_limit or provider_failure.

Provider-native geometry objects, topology indices and exceptions must not cross this boundary. The first implementation may use one provider internally, but its identity, version, capabilities and effective tolerances must be recorded.

### 3.3 Nesting core

The core owns grouping, orientation domains, constraints, candidate placement, objective evaluation, deterministic search and result construction. It must not depend on UI, CAD import adapters, CAM, a particular machine or controller dialect.

### 3.4 Independent validator

A result validator rechecks every placement against the immutable input snapshot and geometry service. It must not merely trust the optimizer's internal collision state. A result cannot be marked feasible until this independent pass succeeds.

## 4. Implementation stages

### Stage N0 — Input and geometry eligibility

Implement a strict input snapshot validator.

Checks:
- source and document revisions are immutable and traceable;
- each instance resolves to exactly one part definition and manufacturing-profile revision;
- geometry references and revisions resolve;
- units and planar manufacturing frame are explicit;
- material identity and nominal thickness are known or explicitly overridden for this job;
- region topology is valid: closed loops, explicit outer/inner hierarchy, no unresolved self-intersection or ambiguous containment;
- representation quality and confidence satisfy the configured nesting policy;
- approximation error is bounded and sufficiently smaller than the applicable decision margin;
- face, grain and orientation restrictions are resolved enough for the selected policy.

Output: eligible instances plus structured rejected/quarantined instances and diagnostics. No geometry is repaired implicitly.

**Exit gate:** invalid, opaque, unknown-unit and ambiguous profiles cannot enter automatic placement.

### Stage N1 — Deterministic geometry primitives

**Provider selection gate:** follow [Geometry Provider Decision Record](GEOMETRY_PROVIDER_DECISION_RECORD.md) and [Planar Geometry Provider Evaluation](../research/GEOMETRY_PROVIDER_EVALUATION.md). The first experiment is an isolated Rust spike for iOverlay/iCurve; it is not a production dependency decision. N1 implementation starts only after the provider passes the documented fixture, precision, determinism, deployment and license gates.


Implement and verify the minimum CGM-Panel-2D operations needed by Nesting:
- bounds and area;
- rigid planar transform;
- region validity and loop containment;
- point/region containment;
- region intersection and minimum separation/distance;
- clearance feasibility against sheet bounds and keep-out regions;
- explicit tolerance and approximation/error propagation.

Bounding boxes are broad-phase filters only. Final acceptance uses actual transformed region geometry. Near-threshold uncertainty returns indeterminate or conservative rejection.

**Exit gate:** geometry fixtures pass independently of any packing heuristic.

### Stage N2 — Material grouping and orientation expansion

Create deterministic compatible groups using canonical material identity or an approved compatibility class and a thickness tolerance policy. Display names are never identity keys.

Expand each part instance into allowed planar orientations:
- fixed orientation;
- orthogonal rotations allowed by policy;
- no mirror unless explicitly permitted.

Physical face-up/flip state is carried separately from in-plane rotation. A physical flip is not a 2D mirror. The first slice may block face-sensitive or unknown cases that cannot be validated; it must not silently treat Face A and Face B as equivalent.

**Exit gate:** each generated orientation is reproducible and has a complete policy/transform record.

### Stage N3 — Feasible placement baseline

Implement a deterministic, deliberately simple baseline placer before advanced optimization.

Recommended first baseline:
1. sort instances by a documented stable priority, such as descending area, then longest side, then stable instance ID;
2. enumerate sheets in declared priority order;
3. enumerate allowed orientations in canonical order;
4. generate candidate positions from already placed geometry bounds/edges and sheet origin/bounds;
5. use broad-phase bounds to prune candidates;
6. run narrow-phase clearance validation against actual geometry;
7. accept the first valid candidate under deterministic candidate ordering;
8. report any unplaced instance and all relevant blocking reasons.

This baseline is a feasibility/reference implementation, not a claim of optimality. Candidate generation must be isolated behind an interface so later bottom-left, skyline, maximal-rectangles, no-fit-polygon or other strategies can be compared without changing the result contract.

**Exit gate:** baseline never emits an invalid placement and repeated runs with identical inputs/configuration produce equivalent results.

### Stage N4 — Independent result verification

Reconstruct each placed region from original part-local geometry plus the recorded transform. Independently verify:
- sheet containment and edge margins;
- part-to-part clearance;
- keep-out avoidance;
- orientation and mirror policy;
- material/thickness compatibility;
- face/grain constraints included in the job;
- uniqueness/completeness of instance accounting;
- stable IDs, revisions and provenance.

The validator emits per-placement and job-level outcomes. A failed or indeterminate verification prevents CAM handoff.

**Exit gate:** deliberately corrupted transforms, overlaps, stale geometry references and policy violations are detected.

### Stage N5 — Optimization and user constraints

Only after N0–N4 pass, add:
- hard/soft constraints and manual locks;
- multi-sheet selection and sheet priorities;
- optimization objective/weights;
- bounded search/time budgets and deterministic seeds;
- strategy comparisons and reproducible benchmark corpus;
- improvement metrics against the baseline.

Every heuristic result must be labelled as feasible, locally improved or partial, never globally optimal unless optimality is proven.

**Exit gate:** optimization cannot weaken hard constraints or bypass independent verification.

### Stage N6 — Editing, revisions and downstream handoff

Add manual move/rotate/flip operations as explicit placement revisions. Each edit triggers the minimum required revalidation and invalidates dependent artifacts when assumptions change.

Publish a Nesting Result snapshot containing the exact input revision/fingerprint, algorithm/version/configuration, placement transforms, face-up state, validation report, objective metrics, unplaced reasons and label payloads. CAM consumes only a verified, current result.

**Exit gate:** stale results cannot be released to CAM and manual edits preserve history.

## 5. Determinism and numeric policy

Determinism is defined over the complete input snapshot, algorithm/provider versions, tolerances, options and seed. Stable sorting and canonical orientation ordering are mandatory. Unordered map iteration must not influence candidate order or serialized results.

All dimensional values carry units at boundaries. The geometry service records effective tolerances and error bounds. A clearance decision is conservative when uncertainty overlaps the required threshold. No global epsilon may be reused indiscriminately for connectivity, planarity, intersection and manufacturing clearance.

## 6. Baseline algorithm policy

Do not select a sophisticated nesting algorithm before the geometry contract and feasibility validator exist.

The first-fit baseline provides a correctness reference, deterministic behavior, a simple diagnostic surface and a baseline for measuring later utilization gains.

Later strategies are evaluated against the same immutable fixtures and independent validator. Selection criteria include feasible-result rate, material utilization, runtime, determinism, sensitivity to part ordering, support for concave geometry and complexity of proving clearance correctness.

## 7. Required implementation artifacts

The first code increment should introduce:
- a versioned nesting input/result contract;
- typed part-instance, stock-sheet, orientation-policy and constraint models;
- a geometry-service interface with structured outcomes;
- an input eligibility validator;
- a deterministic baseline placer;
- an independent result validator;
- synthetic geometry fixtures and a machine-readable fixture catalog;
- property/regression tests for transforms, clearance, determinism and accounting.

The implementation must not introduce a production geometry dependency until an ADR records provider evaluation, licensing, deployment, capability gaps and test evidence.

## 8. Definition of done for the first vertical slice

The first vertical slice is complete only when a synthetic and then representative production job can:
1. enter through normalized FDM/CGM inputs;
2. reject/quarantine invalid or ambiguous parts with actionable diagnostics;
3. group compatible parts and expand permitted orientations;
4. produce a deterministic feasible layout or explicit unplaced list;
5. pass independent geometric and policy verification;
6. expose stable placement/label data;
7. become stale when any relevant input revision changes;
8. hand off only verified current placements to CAM.

A visually plausible layout or a successful optimizer run is not sufficient evidence.
