# ForgeCore 2.0 — Nesting Engine Verification Matrix

**Status:** Planned fixtures; no implementation pass is implied  
**Version:** 0.1  
**Last updated:** 2026-12-21

## 1. Purpose and result vocabulary

This matrix defines executable acceptance scenarios for the first machine-independent Nesting vertical slice. Every fixture must record geometry/input fingerprint, CGM schema/profile, geometry provider and version, operation/tolerance configuration, nesting algorithm/version, seed and test-run identity.

Results use PASS, LIMITED, FAIL, UNSUPPORTED, UNVERIFIED or INDETERMINATE. A fixture marked planned is not evidence of implementation or compatibility.

## 2. Input eligibility

| ID | Scenario | Required assertion |
|---|---|---|
| NS-IN-01 | Valid planar part | Immutable geometry revision, units, frame, material and thickness resolve; part is eligible. |
| NS-IN-02 | Unknown units | Part is rejected/quarantined; no guessed unit conversion. |
| NS-IN-03 | Opaque manufacturing boundary | Not admitted to automatic nesting. |
| NS-IN-04 | Open outer loop | Rejected with source/geometry locator diagnostic. |
| NS-IN-05 | Self-intersecting loop | Rejected or indeterminate; no silent repair. |
| NS-IN-06 | Ambiguous loop containment | Rejected until outer/inner topology is explicit. |
| NS-IN-07 | Unbounded approximation | Rejected for automatic clearance decisions. |
| NS-IN-08 | Approximation near clearance threshold | Indeterminate/conservative rejection when error bound overlaps decision margin. |
| NS-IN-09 | Missing material identity | Rejected unless an explicit job-scoped override is recorded. |
| NS-IN-10 | Thickness tolerance | Compatibility follows declared units/tolerance; no string/name matching. |
| NS-IN-11 | Stale geometry revision | Input snapshot rejected or refreshed; old nesting result cannot be reused. |
| NS-IN-12 | Duplicate instance IDs | Input validation fails deterministically. |

## 3. Geometry and clearance

| ID | Scenario | Required assertion |
|---|---|---|
| NS-GE-01 | Bounds and area | Analytic/reference values match within declared numeric tolerance. |
| NS-GE-02 | Rigid transform | Translation/rotation preserve area and topology; transformed bounds are correct. |
| NS-GE-03 | Concave profile | Narrow phase uses actual region; bounding-box overlap alone does not determine collision. |
| NS-GE-04 | Hole and island topology | Region containment and void hierarchy are preserved. |
| NS-GE-05 | Part-part clearance | Exact separation at, below and above threshold is classified conservatively. |
| NS-GE-06 | Sheet edge margin | Full transformed geometry satisfies usable sheet boundary and margin. |
| NS-GE-07 | Keep-out polygon | Part cannot overlap or violate clearance to keep-out region. |
| NS-GE-08 | Tangency/near-degeneracy | Numeric uncertainty returns indeterminate or conservative rejection. |
| NS-GE-09 | Degenerate geometry | Zero-area/sliver/zero-length invalid inputs are diagnosed. |
| NS-GE-10 | Provider unsupported | Structured unsupported outcome; no fallback to unbounded display mesh. |
| NS-GE-11 | Provider failure/resource limit | Structured failure, no partial feasible result publication. |
| NS-GE-12 | Independent validator | Corrupted placement transform or injected overlap is detected independently. |

## 4. Orientation, face and grain

| ID | Scenario | Required assertion |
|---|---|---|
| NS-OR-01 | Fixed orientation | No in-plane rotation is generated. |
| NS-OR-02 | Orthogonal orientation | Only explicitly permitted 90-degree states are generated. |
| NS-OR-03 | Free rotation deferred | Initial profile reports unsupported rather than silently discretizing. |
| NS-OR-04 | Mirror prohibited | Rotation never implies mirror permission. |
| NS-OR-05 | Grain direction | Direction and frame are transformed correctly under allowed rotation. |
| NS-OR-06 | Asymmetric Face A/B | Face-up policy prevents an incompatible physical face orientation. |
| NS-OR-07 | Unknown face semantics | Conservative policy blocks face-sensitive placement. |
| NS-OR-08 | Physical flip | Flip state is distinct from planar mirror and recorded as a placement transform/revision. |
| NS-OR-09 | Face-bound operations | Placement does not silently change machining accessibility assumptions. |

## 5. Grouping and placement

| ID | Scenario | Required assertion |
|---|---|---|
| NS-PL-01 | Same material/thickness | Compatible instances enter the same group under explicit rules. |
| NS-PL-02 | Same display name, different identity | Instances are not grouped solely by display name. |
| NS-PL-03 | Material compatibility class | Grouping occurs only through an approved compatibility rule. |
| NS-PL-04 | Multiple stock sizes | Declared sheet priority/order is respected and recorded. |
| NS-PL-05 | Candidate ordering | Same input/configuration yields identical candidate sequence. |
| NS-PL-06 | No feasible placement | Instance remains explicitly unplaced with reasons. |
| NS-PL-07 | Quantity expansion | Every physical instance has a distinct stable instance/placement identity. |
| NS-PL-08 | Locked placement | Lock is preserved and independently validated. |
| NS-PL-09 | Hard versus soft constraint | Hard constraint is never violated; soft preference only affects score/report. |
| NS-PL-10 | Complete accounting | Every input instance is exactly placed, excluded or unplaced; none disappear or duplicate. |

## 6. Determinism, result integrity and invalidation

| ID | Scenario | Required assertion |
|---|---|---|
| NS-RS-01 | Repeat run | Identical snapshot, versions, options and seed produce equivalent placement/result. |
| NS-RS-02 | Stable serialization | Result ordering/fingerprint is independent of hash-map iteration. |
| NS-RS-03 | Provenance | Result records source, FDM/CGM revisions, algorithm/provider and options. |
| NS-RS-04 | Independent recheck | All placements pass a separate result validator before feasible status. |
| NS-RS-05 | Geometry changed | Relevant geometry revision marks prior result stale. |
| NS-RS-06 | Material/thickness changed | Group and compatibility result becomes stale. |
| NS-RS-07 | Constraint changed | Placement result becomes stale and requires recomputation/revalidation. |
| NS-RS-08 | Manual move/rotate | New placement revision; prior revision remains traceable. |
| NS-RS-09 | Manual physical flip | Face/stock/operation checks rerun; dependent CAM assumptions invalidated. |
| NS-RS-10 | CAM handoff | Stale, failed or indeterminate result cannot be handed off as verified. |
| NS-RS-11 | Label identity | Label payload remains tied to stable part-instance identity, not display name or coordinates. |
| NS-RS-12 | Partial run/resource limit | Partial result is explicitly partial and cannot masquerade as fully feasible/optimized. |

## 7. Baseline strategy benchmarks

The first-fit baseline and every later strategy must run the same fixture corpus. Record:
- feasible/unplaced instance counts;
- number and type of sheets consumed;
- utilization and waste calculation method;
- runtime and resource budget;
- deterministic repeatability;
- independent-validator outcome;
- algorithm/provider versions and configuration.

Benchmark fixtures must include rectangles, rotated rectangles, concave profiles, profiles with holes, mixed sizes, narrow clearances, grain restrictions and asymmetric face policies. Benchmark scores never override a failed geometric validator.

## 8. Production Part Model input semantics

These scenarios verify that Nesting consumes the canonical Production Part Model rather than a Nesting-private reduced part DTO. They are contract fixtures for upstream FDM/CGM readiness; they do not imply that Nesting executes 2.5D/3D features.

| ID | Scenario | Required assertion |
|---|---|---|
| NS-PM-01 | Nominal dimensions differ from actual bounds | Both values remain distinct; discrepancy is diagnosed; no silent overwrite. |
| NS-PM-02 | Bounding container only | Bounding box without a validated manufacturing region is not admitted as an exact nesting profile. |
| NS-PM-03 | Curved perimeter segments | Boundary-loop segment identity and curve geometry survive import and profile resolution. |
| NS-PM-04 | More than four boundary segments | Model has no four-edge assumption; each assigned segment resolves independently. |
| NS-PM-05 | Internal loop / edge-open notch | Hole, void and notch topology remain distinct and are validated using actual geometry. |
| NS-PM-06 | Edge treatment mapped to a segment | Edge material/finish assignment follows explicit boundary correspondence, not list order or nearest-edge guessing. |
| NS-PM-07 | Asymmetric face finish stacks | Face A/B stack order and identity constrain allowed face-up placement. |
| NS-PM-08 | Unknown physical-side mapping | Unknown remains unknown and blocks face-sensitive placement; no source-boolean polarity guess. |
| NS-PM-09 | Multiple face profiles | All profiles remain distinct and associated with the correct physical face; Nesting uses only its declared planar boundary. |
| NS-PM-10 | Reverse-side blind hole/pocket | Feature retains Face B, depth and direction semantics; it is not misclassified as a through feature. |
| NS-PM-11 | Curved cutout | Supported curve representation and error bounds are preserved; unsupported conversion is diagnosed. |
| NS-PM-12 | 2.5D/3D carved relief | Full feature/geometry references remain in FDM/CGM even when initial Nesting profile cannot consume them. |
| NS-PM-13 | Physical flip after nesting | Flip creates a new placement revision and rechecks face finish, grain, feature accessibility and dependent CAM state. |
| NS-PM-14 | Topology split/merge | Face/edge/feature associations become explicitly mapped, ambiguous or stale; no rebinding by ordinal. |
| NS-PM-15 | Opaque imported manufacturing data | Original payload, source locator and provenance remain available; opaque data cannot authorize an operation. |
