# ForgeCore 2.0 — Geometry Kernel Evaluation Protocol

**Status:** Draft  
**Version:** 0.1  
**Last updated:** 2026-12-20  
**Document class:** Technical evaluation plan  
**Scope:** Evidence-based evaluation of geometry kernels and computational geometry libraries

## 1. Purpose

This protocol defines how ForgeCore evaluates geometry kernels and specialized geometry libraries without allowing a vendor's object model to become the FDM or Canonical Geometry Model.

No library is selected by this document. The protocol is intended to produce a reviewable Architecture Decision Record (ADR) after the same fixtures, workloads, and integration constraints have been applied to each serious candidate.

## 2. Evaluation principles

1. **Contract-first:** candidates are evaluated against ForgeCore operations, not the completeness of their native API.
2. **Replaceability:** kernel-specific types remain inside adapters/services.
3. **Evidence over claims:** documentation and benchmarks are useful, but controlled fixtures determine acceptance.
4. **Correctness before speed:** a fast incorrect offset/intersection result is disqualifying for production use.
5. **Operation-specific suitability:** a single library need not own B-rep, planar nesting, tessellation and every geometry task.
6. **Licensing is architectural:** license obligations, redistribution, runtime dependencies and commercial terms are hard constraints.
7. **Failure behavior matters:** invalid geometry, tolerances, memory exhaustion and exceptions are part of the evaluation.

## 3. Candidate classes

Evaluate candidates as classes, not as presumed winners:

- general-purpose B-rep/NURBS kernels;
- computational geometry libraries for planar arrangements, predicates and offsets;
- mesh/visualization libraries;
- format-specific translation libraries;
- commercial geometry kernels where licensing and procurement are viable;
- a hybrid arrangement of one primary kernel plus narrowly scoped specialized libraries.

Open CASCADE and CGAL are candidates to investigate, not pre-approved dependencies. Other candidates may be added when they meet the product, licensing and deployment constraints.

## 4. Required ForgeCore service surface

Each candidate must be mapped to the same abstract service requirements.

### 4.1 Geometry representation
- points, vectors, frames and transforms;
- lines, circular/elliptic arcs and composite curves;
- NURBS curves/surfaces where required by source coverage;
- planar wires/regions with holes and islands;
- B-rep solids/surfaces for future broader CAD scope;
- mesh and opaque-source boundaries;
- exact versus approximate representation status.

### 4.2 Required operations for initial manufacturing path
- validate finite and degenerate primitives;
- transform curves and regions;
- test closure, continuity, planarity and self-intersection;
- classify loop containment and occupied regions;
- compute area, perimeter and bounding boxes;
- compute distance and intersection;
- calculate robust offsets/clearance envelopes;
- test containment and placement feasibility;
- tessellate for display with a bounded deviation;
- report failures and unsupported geometry.

### 4.3 Future-facing operations
- B-rep validity and topology traversal;
- curve/surface projection and intersection;
- NURBS editing and approximation;
- solid boolean operations;
- persistent naming/correspondence support (never kernel-index identity);
- healing and conversion of imported CAD topology.

Future-facing coverage is scored separately and must not hide a failure in the initial panel workflow.

## 5. Hard gates

A candidate failing any hard gate cannot be selected as the sole geometry provider for the affected production capability.

| Gate | Requirement |
|---|---|
| License | Terms permit intended use, distribution, updates and commercial deployment. |
| Platform | Supported on initial Windows x64 target and compatible with chosen toolchain/runtime. |
| Correctness | Mandatory fixtures pass or unsupported cases are explicitly excluded from the declared capability. |
| Robustness | Invalid/near-degenerate inputs fail safely and do not silently corrupt results. |
| Tolerance | Numeric behavior can be bounded, configured and tested for target job scales. |
| Isolation | Kernel-specific types can be hidden behind stable ForgeCore interfaces. |
| Deployment | Runtime dependencies, native binaries and packaging are supportable. |
| Maintenance | Project health, release cadence, security response and upgrade path are acceptable. |

A library may pass for planar nesting while failing the broader B-rep/NURBS requirements. The ADR must state the exact capability scope.

## 6. Weighted evaluation criteria

After hard gates, score each candidate on a documented scale (for example 0–5) with evidence and confidence. Do not assign scores before running the fixtures.

| Criterion | Suggested weight | Evidence |
|---|---:|---|
| Planar topology and robust predicates | 20% | GEO-T and NEST-P fixture results |
| Offset, distance and intersection robustness | 20% | Clearance adversarial cases and tolerance sweeps |
| Curve/NURBS/B-rep coverage | 15% | Representation and conversion fixtures |
| Performance and memory | 10% | Controlled benchmark corpus |
| Import/export interoperability | 10% | BAZIS/Rhino/DXF/STEP test paths as licensed |
| API ergonomics and adapter complexity | 5% | Prototype service implementation |
| Windows deployment and toolchain fit | 5% | Packaging/build proof |
| License and commercial risk | 10% | Legal review and dependency inventory |
| Maintenance and ecosystem risk | 5% | Release history, issue response, upgrade trial |

Weights are provisional and must be approved before scoring. A hard-gate failure cannot be compensated by a high weighted score.

## 7. Benchmark workloads

At minimum, benchmark these workload families:
1. simple rectangular panels with thousands of placements;
2. concave furniture profiles with mixed line/arc boundaries;
3. parts with many circular holes and slots;
4. narrow concavities and near-tangent clearances;
5. high edge-count imported polylines;
6. NURBS-to-planar-profile conversion where required;
7. unit conversion and large-coordinate transforms;
8. malformed, self-intersecting and degenerate input;
9. repeated offset/intersection operations in nesting search;
10. save/reopen and adapter round-trip of canonical geometry resources.

Each workload records geometry counts, tolerances, result correctness, wall time, peak memory and failure behavior.

## 8. Prototype boundary

The prototype should implement only a narrow vertical slice:
- ForgeCore point/vector/frame/transform types;
- canonical planar curve/loop descriptors;
- import adapter from candidate-native primitives;
- validation, intersection, distance and offset service calls;
- fixture runner and normalized diagnostic output.

Do not build a full CAD UI, persistent document system, CAM engine or postprocessor as part of kernel evaluation.

The prototype must demonstrate that candidate-native handles and topology indices do not leak through the public ForgeCore interface.

## 9. Licensing and supply-chain review

For each dependency, record:
- exact project and version/tag/commit;
- license texts and any dual/commercial licensing;
- transitive dependency inventory;
- static/dynamic linking implications;
- redistribution and notice obligations;
- patent or export considerations if applicable;
- third-party binaries and runtime requirements;
- vulnerability reporting and update policy;
- support/commercial terms where relevant.

License analysis must be based on the exact version and distribution model being considered, not a generic summary of the project name.

## 10. Required ADR output

The final ADR must include:
- decision scope (planar nesting, general CAD, or both);
- candidates and exact versions tested;
- hard-gate results;
- fixture pass/fail matrix;
- correctness discrepancies and their resolution;
- performance/memory measurements and environment;
- licensing/deployment analysis;
- adapter prototype complexity;
- rejected alternatives and rationale;
- known unsupported cases;
- migration/replacement strategy;
- decision owner and review date.

If no candidate passes the required gates, record “no selection” and define the next experiment. Do not force a decision to meet a calendar milestone.

## 11. Exit criteria

Kernel evaluation is complete only when:
- test fixture corpus is stable and versioned;
- at least two viable candidates or a justified single-candidate investigation are evaluated;
- all hard gates have evidence;
- benchmark conditions are reproducible;
- licensing/deployment review is complete;
- a narrow adapter prototype demonstrates kernel independence;
- an ADR is reviewed and linked from the Master Plan.

## 12. Open decisions

- Whether to select one general kernel or a split planar/B-rep stack.
- Required B-rep/NURBS scope for initial CAD intake.
- Exact numeric robustness requirements and coordinate scales.
- Candidate shortlist and exact versions.
- Commercial licensing budget and procurement constraints.
- Core language/toolchain decision, which affects FFI and deployment.
- Benchmark corpus sizes and production performance targets.
