# ForgeCore 2.0 — Geometry and Nesting Verification Matrix

**Status:** Draft  
**Version:** 0.1  
**Last updated:** 2026-12-20  
**Document class:** Verification plan  
**Scope:** Controlled fixtures and acceptance tests for canonical part geometry, profile validation and nesting

## 1. Purpose

This plan defines a reproducible fixture suite for the geometry and nesting contracts. It is intended to expose geometric correctness risks before selecting or integrating a geometry kernel and before implementing a production nesting optimizer.

The suite is not a set of screenshots or visual plausibility checks. Each fixture has explicit geometry, units, tolerance, expected topology, expected validity, and machine-readable assertions.

The fixture corpus MUST be synthetic or explicitly approved for redistribution. Customer CAD files and proprietary production samples MUST NOT be committed to the public repository.

## 2. Test layers

Run fixtures at separate boundaries so a failure can be localized:

1. **Primitive layer:** points, vectors, transforms, line/arc/NURBS validity and numerical behavior.
2. **Topology layer:** curve connectivity, wire closure, loop orientation, containment, intersections.
3. **Manufacturing profile layer:** outer boundary, internal voids, planarity, validity and profile classification.
4. **Placement layer:** transforms, allowed rotations, mirror policy and sheet-coordinate reproduction.
5. **Clearance layer:** part-to-part, part-to-edge, keep-out and void-utilization checks.
6. **Optimizer layer:** feasibility, constraints, deterministic output and objective reporting.
7. **Handoff layer:** Nesting result to CAM package, identity/revision preservation and transform composition.

A test result at one layer MUST NOT be treated as evidence that higher layers are correct.

## 3. Fixture conventions

Each fixture MUST define:
- fixture ID and version;
- source geometry construction method or canonical input;
- explicit length and angle units;
- coordinate frame and handedness;
- declared geometric tolerance;
- expected topology and loop classification;
- expected validity by intended use;
- expected diagnostic codes/severity;
- expected output invariants;
- reference result or independently computed oracle where feasible.

The initial synthetic fixture unit is millimetres, but tests MUST include unit conversion cases and must never rely on an implicit default. Use a documented project coordinate convention in fixtures; do not make that convention a global product decision.

For exact simple primitives, expected values SHOULD be analytically calculated. For complex offsets and placements, use an independent reference implementation or high-precision oracle where possible. Do not compare a kernel against itself as the sole oracle.

## 4. Primitive and transform fixtures

| ID | Case | Expected assertions |
|---|---|---|
| GEO-P01 | Finite point/vector and zero vector | Finite-value checks; zero-vector normalization rejected or explicitly undefined. |
| GEO-P02 | Line segment, positive and negative directions | Endpoints, length and direction are correct within tolerance. |
| GEO-P03 | Circular arcs: CW and CCW, minor and major sweep | Start/end, center, radius, plane, direction and sweep are preserved. |
| GEO-P04 | Full circle and near-full-circle arc | Full-circle semantics are not collapsed into a zero-length segment. |
| GEO-P05 | Ellipse and elliptic arc | Major/minor axes and parameter interval remain valid after transform. |
| GEO-P06 | NURBS curve: line-equivalent, rational arc, non-uniform knot vector | Degree, knots, weights, domain and geometric deviation are preserved. |
| GEO-P07 | Composite curve with mixed line/arc segments | Segment order, orientation and continuity are preserved. |
| GEO-P08 | Rigid transform: translation and rotation | Distances and topology are invariant. |
| GEO-P09 | Uniform scale and unit conversion | Physical dimensions are preserved after explicit conversion. |
| GEO-P10 | Reflection | Handedness/orientation change is detected and represented explicitly. |
| GEO-P11 | Non-uniform scale and shear | Supported transformations remain correct; unsupported exact-curve mappings are rejected or marked approximate. |
| GEO-P12 | Singular transform | Rejected as invalid; no corrupted geometry is emitted. |
| GEO-P13 | Large coordinates with small features | Numerical precision and tolerance behavior remain within declared limits. |
| GEO-P14 | Very small geometry near model tolerance | Degenerate/uncertain cases are diagnosed, not silently snapped. |

## 5. Topology and contour fixtures

| ID | Case | Expected assertions |
|---|---|---|
| GEO-T01 | Simple closed rectangle | One valid outer loop; area and perimeter match analytic values. |
| GEO-T02 | Concave L-shaped outline | Concavity preserved; no bounding-box substitution. |
| GEO-T03 | Deep narrow concavity | Offset/clearance failure modes are reported correctly. |
| GEO-T04 | Outer loop with one circular hole | One outer boundary and one internal void. |
| GEO-T05 | Outer loop with multiple holes | All voids retained and classified. |
| GEO-T06 | Nested loops / island | Containment hierarchy is correct; ambiguous material regions are not guessed. |
| GEO-T07 | Two disconnected closed loops in one source object | Remain distinct regions; no implicit union into one part. |
| GEO-T08 | Open wire with a gap below tolerance | Closure result follows the declared tolerance and reports any snap/repair. |
| GEO-T09 | Open wire with a gap above tolerance | Invalid as a closed manufacturing boundary. |
| GEO-T10 | Self-intersecting bow-tie contour | Invalid for automatic nesting; intersection diagnostics identify affected loop. |
| GEO-T11 | Duplicate/coincident edges | Duplicate topology is detected; area is not double-counted. |
| GEO-T12 | Zero-length and near-zero segments | Degenerate elements are diagnosed. |
| GEO-T13 | Tangential contact between loops | Contact is distinguished from overlap; conservative policy applied near tolerance. |
| GEO-T14 | Non-planar contour | Rejected for planar nesting unless explicit projection/approximation is requested and recorded. |
| GEO-T15 | Reversed loop orientation | Classification uses topology/containment, not source order alone; orientation is retained. |
| GEO-T16 | Tiny hole and narrow slot near tolerance | Minimum-feature limitations and CAM/nesting eligibility are reported. |

## 6. Nesting placement and clearance fixtures

| ID | Case | Expected assertions |
|---|---|---|
| NEST-P01 | Two rectangles with exact required clearance | Valid placement at threshold according to documented numeric policy. |
| NEST-P02 | Clearance just below threshold | Invalid placement. |
| NEST-P03 | Clearance just above threshold | Valid placement. |
| NEST-P04 | Concave profiles interlock | Actual geometry permits valid placement where bounding boxes overlap. |
| NEST-P05 | Concave profiles collide in a narrow notch | Collision is detected despite non-overlapping coarse samples. |
| NEST-P06 | Part near sheet edge | Edge margin checked against actual transformed boundary. |
| NEST-P07 | Part intersects polygonal keep-out | Placement invalid. |
| NEST-P08 | Part entirely contained in another part's hole | Invalid by default; valid only with explicit void-utilization policy and all required checks. |
| NEST-P09 | Part partially overlaps a void boundary | Invalid. |
| NEST-P10 | Fixed orientation | No in-plane rotation accepted. |
| NEST-P11 | Orthogonal rotation | Only allowed 90-degree states accepted. |
| NEST-P12 | Free rotation | Angular search resolution and reported approximation are respected. |
| NEST-P13 | Mirroring | Rejected unless explicit mirror permission is set. |
| NEST-P14 | Grain/texture direction | Placement transform preserves permitted grain alignment. |
| NEST-P15 | Locked/manual placement | Optimizer cannot move or violate a hard lock. |
| NEST-P16 | Hard and soft constraints conflict | Hard constraints prevail; soft penalty is reported. |
| NEST-P17 | Impossible job | No-feasible result includes per-instance reasons; no invalid layout is returned as feasible. |
| NEST-P18 | Repeated part quantity | Each physical instance has unique placement identity and shared definition reference. |
| NEST-P19 | Multiple sheet sizes/material groups | Grouping and stock compatibility are deterministic and explicit. |
| NEST-P20 | Small-part centre/edge preference | Configurable preference is scored; no hidden fixed size threshold or 50 mm rule. |

## 7. Numerical robustness and metamorphic tests

Where a closed-form oracle is unavailable, use metamorphic properties. Examples:

- Translating every part and sheet by the same vector preserves placement validity and utilization.
- Rotating the entire job and sheet coordinate frame consistently preserves relative clearances.
- Converting all lengths to another unit and converting results back preserves physical placement within tolerance.
- Reversing a closed loop's traversal direction does not change its occupied region.
- Reordering source entities does not change topology classification when semantics are unchanged.
- Adding a distant keep-out region does not change an existing feasible placement.
- Increasing a hard clearance cannot turn a previously invalid placement into a valid one.
- Tightening a tolerance must not silently repair a previously invalid profile.
- Re-running the same deterministic optimizer configuration yields identical placement transforms and objective values.
- Re-nesting after a geometry revision change invalidates placement-dependent CAM data but preserves Part Definition identity.

Metamorphic tests MUST state assumptions and expected numerical tolerances. They supplement, not replace, independent oracles.

## 8. Differential testing

For each candidate geometry engine:
1. run the same fixture inputs through its adapter;
2. normalize outputs to ForgeCore's canonical result vocabulary;
3. compare topology, curve type, orientation, area, perimeter, bounding box, transform and validity;
4. compare distance/intersection/offset answers on adversarial fixtures;
5. record unsupported operations, approximation and diagnostic quality;
6. repeat with alternate modeling tolerances and coordinate scales.

A trusted reference engine may be used for differential evidence, but disagreement does not automatically identify which result is correct. Resolve disagreement with analytic or independently constructed oracles.

## 9. Performance and stability tests

Measure by fixture class and geometry complexity:
- import/conversion time;
- validation time;
- intersection and distance query time;
- offset/clearance construction time;
- peak memory;
- failure/crash rate;
- result determinism;
- scaling with edge/curve count and part count.

Performance tests MUST record hardware, build configuration, engine version, options and warm/cold cache state. Do not compare results from materially different environments as if they were controlled.

Stress cases should include thousands of edges, dense nesting, many holes, near-coincident boundaries, very large coordinates, and repeated failed offset/intersection operations.

## 10. Acceptance gates

A geometry adapter cannot be declared suitable for production nesting until:
- all mandatory validity and transform fixtures pass;
- concave profiles and internal voids are preserved;
- intersection and clearance decisions are conservative at tolerance boundaries;
- unsupported and approximated geometry is explicit;
- topology/curve conversions are independently verified;
- deterministic regression results are stable;
- resource limits and failure behavior are acceptable;
- known limitations are mapped to capability states.

A nesting engine cannot be declared production-ready until:
- every hard-constraint fixture passes;
- no invalid placement is returned as feasible;
- all placed transforms reproduce the result;
- unplaced instances and reasons are complete;
- repeatability and objective reporting are verified;
- handoff preserves geometry revisions and identity.

## 11. Test corpus governance

- Fixture IDs are stable; changing fixture meaning requires a version change.
- Expected results are reviewed and version-controlled.
- Golden files are not regenerated automatically after a failing test.
- Each regression records engine/provider version and relevant settings.
- Proprietary user files are not committed; derive synthetic fixtures only where redistribution rights are clear.
- Every production defect should produce a minimized regression fixture when legally and technically possible.

## 12. Open decisions

- Exact numeric tolerance policy and robust-predicate requirements.
- Canonical coordinate and unit conventions for test serialization.
- Which curve classes are mandatory for the first supported nesting path.
- Whether the first release requires exact NURBS offset/intersection or may use bounded approximation.
- Reference oracle and fixture-generation tooling.
- Performance budgets for target job sizes.
- Diagnostic code registry and severity mapping.

## 13. CGM resource and provider conformance fixtures

| ID | Case | Expected assertions |
|---|---|---|
| CGM-R01 | Exact analytic curve plus display tessellation | Both representations share semantic resource identity; quality/error metadata remain distinct. |
| CGM-R02 | Bounded approximation near nesting clearance | Nesting eligibility accounts for approximation bound; uncertain threshold returns indeterminate. |
| CGM-R03 | Opaque unsupported source curve | Source reference/payload and provenance survive; automatic nesting is blocked. |
| CGM-R04 | Explicit unit conversion | Physical dimensions and area/perimeter scale correctly; conversion activity is recorded. |
| CGM-R05 | Frame transform composition | Source/target frame identity, handedness and composition order are preserved. |
| CGM-R06 | Singular transform | Operation returns invalid input; no output resource is published. |
| CGM-R07 | Immutable resource revision | Edit/repair creates a new revision; prior revision remains byte/semantically unchanged. |
| CGM-R08 | Topology split/merge correspondence | One-to-many/many-to-one or ambiguous mappings are explicit; no native index is persisted as identity. |
| CGM-R09 | Provider lacks requested operation | Capability negotiation returns unsupported without silent provider substitution. |
| CGM-R10 | Provider returns uncertain clearance | Service reports indeterminate/needs-review; it never converts uncertainty to valid. |
| CGM-R11 | Provider exception/resource exhaustion | Structured provider_failure/resource_limit diagnostic; document state remains unchanged. |
| CGM-R12 | Repair policy: endpoint snap/close | New derived geometry revision, applied change list, tolerance and source lineage are recorded. |
| CGM-R13 | Provider upgrade | Full canonical fixture suite reruns; regression comparison ignores native handle/allocation order. |
| CGM-R14 | Geometry revision changes after nesting | Nesting placement becomes stale; dependent CAM/NC release cannot remain current. |
| CGM-R15 | Deterministic canonical fingerprint | Equivalent canonical resource content produces equivalent fingerprint under the specified canonicalization rules. |

These cases supplement the primitive/topology/nesting fixtures. They are required before the provider adapter contract can be considered production-conformant.
