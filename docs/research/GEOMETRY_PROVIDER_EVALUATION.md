# ForgeCore 2.0 — Planar Geometry Provider Evaluation

**Status:** Research / candidate evaluation; no production provider selected  
**Version:** 0.1  
**Last updated:** 2026-12-21  
**Scope:** N1 planar manufacturing geometry for panel Nesting

## 1. Decision boundary

This evaluation is limited to the provider needed by the first 2D Nesting vertical slice. It does not select ForgeCore's future universal 3D CAD kernel. CGM remains provider-neutral; provider-native types must never cross the Geometry Service boundary.

The first provider must support or safely enable finite-coordinate and frame/unit validation; deterministic rigid 2D transforms; bounds and area; regions with outer loops, holes, nested islands and concavity; point-in-region and containment; intersection/touching predicates; minimum separation or conservative clearance; boolean operations and offsets where needed; explicit precision, conversion error and resource limits; reproducible output for a pinned provider/version/configuration.

Analytic line, circular-arc and elliptic-arc source geometry must remain preserved in CGM. Any polygonal conversion must carry a bounded deviation and must not overwrite the authoritative curve representation.

## 2. Candidate summary

| Candidate | Strengths | Limitations / risks | Disposition |
|---|---|---|---|
| Rust iOverlay 9.3.0 | Native Rust; boolean overlays; holes/multiple contours; self-intersections and fill rules; predicates; polygon/path offsets; integer and f64 APIs; MIT OR Apache-2.0. | Polygon engine, not analytic curve kernel. Float APIs convert through a precision adapter; fixed grid and coordinate budget must be explicit. Offset construction has its own rounding/arc behavior and miter constraints. | Leading N1 polygon-provider spike candidate; not approved for production. |
| Rust iCurve 0.2.x | Native Rust; closed paths with lines, quadratic/cubic Béziers and rational elliptic arcs; curve-preserving boolean result; configurable chord approximation for topology. | Newer, smaller-scope API; not a complete CAD kernel or general offset/distance/area service. Approximation settings require controlled error characterization. | Leading analytic-curve companion spike; not approved. |
| Rust geo 0.34.x | Broad planar API; transforms, predicates, boolean ops, buffer and spatial indexing; MIT/Apache ecosystem. | Polygon/linear geometry model; some operations assume valid geometry; may add abstraction without replacing overlay engine. | Reference/API comparison. |
| GEOS | Mature C/C++ planar topology; predicates, distance, buffer, boolean operations, validity, STRtree; reentrant C API; LGPL. | C ABI/deployment boundary; linear OGC geometry, not native analytic CAD curves; floating precision and invalid-input handling need manufacturing gates. | Secondary comparison / possible independent cross-check. |
| Clipper2 / maintained PolyClipping line | Mature polygon clipping and offsetting; integer-coordinate model; Boost Software License; C++/C#/Delphi. | C++ integration/FFI; integer grid/scaling must be governed; curves require approximation; pin and verify maintained source/release. | Strong fallback polygon engine. |
| Open CASCADE Technology 8.x | General 2D/3D CAD/CAM geometry, curves, surfaces, B-rep, shape validation and data exchange. | Large C++ platform/deployment footprint; LGPL 2.1 with OCCT exception and application obligations; disproportionate for first 2D-only dependency. | Future 3D kernel candidate; do not block N1 on it. |
| CGAL | Rich exact-predicate/construction and polygon/Minkowski algorithms. | Many higher-level packages GPL or require commercial licensing; package-by-package audit; C++ integration. | Not preferred unless exactness tests show material advantage. |
| libnest2d | Existing irregular nesting/No-Fit-Polygon and placement heuristics. | README documents incomplete implementation and lack of holes/concavities at its described stage; LGPL-3.0; couples placement with backend assumptions. | Do not use as ForgeCore geometry core or initial placer. Heuristic reference only. |

## 3. Evidence and source links

- iOverlay documentation and feature/precision/offset contracts: https://docs.rs/i_overlay/9.3.0/i_overlay/ and https://docs.rs/crate/i_overlay/9.3.0
- iCurve documentation: https://docs.rs/i_curve/latest/i_curve/ and https://ishape-rust.github.io/iShape-js/curve/curve.html
- geo Rust geometry API and license: https://docs.rs/geo/latest/geo/ and https://docs.rs/crate/geo/latest
- GEOS capability model and LGPL: https://libgeos.org/
- Clipper2 handoff, polygon operations and Boost license: https://github.com/AngusJohnson/Clipper2 and maintained project https://github.com/PolyClipping/Clipper2
- OCCT scope and license obligations: https://occt3d.com/dev/doc/overview/html/
- CGAL dual licensing: https://www.cgal.org/FAQ.html
- libnest2d documented limits and LGPL: https://github.com/tamasmeszaros/libnest2d

These links are research references, not a substitute for checking exact source archives, transitive licenses, notices, build matrix and selected commit before production adoption.

## 4. Preliminary architecture hypothesis

Test a Rust-native two-layer provider strategy:

1. Preserve canonical analytic curves and topology in CGM.
2. Use iCurve for curve-aware closed-region overlay operations where supported segment types and approximation/error model pass fixture gates.
3. Use iOverlay for polygon predicates, offsets and boolean operations on explicitly polygonal/bounded-approximation resources.
4. When a curve operation is delegated to polygon operations, tessellate outward/inward according to the safety direction required by the predicate and carry the full conversion/solver error into the decision margin.
5. Reject or return indeterminate when the required guarantee cannot be established. Never silently snap, heal, simplify or flatten geometry.
6. Keep the provider behind the ForgeCore Geometry Service contract. Every result records provider ID/version, precision adapter/grid, operation options, source resource fingerprints and diagnostics.

This is a testable hypothesis, not a final kernel decision. iCurve's analytic segment support does not by itself prove exact intersection topology or production-grade minimum-distance/offset behavior.

## 5. Precision policy requirements

A provider adapter must not choose a hidden global epsilon.

For integer-grid operations, record physical grid size in canonical length units; scale and integer engine width; maximum coordinate magnitude after frame normalization; maximum coordinate quantization error per axis and Euclidean; operation-specific solver/arc approximation error; and overflow/range checks before calling the provider.

For floating APIs, record the fixed scale/precision adapter and verify its conversion behavior. Automatic scale selection is not accepted for deterministic production runs unless selected scale and resulting error are persisted in the job snapshot.

A clearance decision is conservative. If source approximation, coordinate quantization, curve solver and operation error can consume the remaining clearance margin, the answer is indeterminate or rejected. It is never rounded toward a pass.

## 6. Required provider spike fixture suite

Use public synthetic geometry only:
1. Axis-aligned rectangle; bounds and area.
2. Rotated rectangle; transform round-trip and deterministic canonical output.
3. L-shaped concave region; containment and intersection.
4. U-shaped region; collision test where bounding boxes overlap but actual regions do not.
5. Polygon with one hole; hole preserved in boolean and containment results.
6. Nested island (outer/hole/island); explicit fill-rule and hierarchy behavior.
7. Circular-arc boundary; curve preservation and controlled polygon conversion.
8. Elliptic-arc boundary; supported rational representation and approximation diagnostics.
9. Quadratic/cubic Bézier boundary; supported curve overlay and conversion error.
10. Self-intersecting loop; invalid/repair-required outcome, never silent acceptance.
11. Open loop and near-closed loop; invalid vs tolerance-boundary outcome.
12. Duplicate/zero-length/collinear segments; stable diagnostics and no nondeterministic cleanup.
13. Tangential contact; touching must not be confused with positive clearance.
14. Clearance just below, exactly at, and just above threshold.
15. Very small feature relative to sheet dimensions; precision grid must preserve or explicitly reject it.
16. Large translated coordinates; frame normalization and overflow/range checks.
17. Near-parallel edges and acute concave corners; offset robustness.
18. Offset collapse / narrow neck / self-intersection after offset; explicit failure or multi-region result.
19. Part wholly inside another part's hole; policy-aware containment, not default collision-free nesting.
20. Repeat-run determinism across supported CI operating systems and pinned build inputs.

Every fixture has expected topological facts and a numeric tolerance envelope, not merely a screenshot or expected serialized vertex order.

## 7. Selection gates

No production dependency is approved until exact version/source/license are recorded; dependency and deployment requirements are known for Windows and Linux; supported operations have explicit capability declarations; required fixtures pass with numeric error evidence; deterministic behavior is tested with pinned versions/options and across target platforms; invalid, unsupported, resource-limit and indeterminate outcomes are tested; performance is measured on representative part counts and contour complexity; the independent validator can re-evaluate placements without trusting the optimizer; and remaining limitations are reflected in N1 eligibility policy and diagnostics.

## 8. Next action

Create an isolated, non-production Rust spike for iOverlay and iCurve. Keep dependencies confined to that spike until fixtures establish API coverage, precision behavior, build footprint and curve coverage. Do not add either crate to the BAZIS reader or shared production runtime merely because it compiles.
