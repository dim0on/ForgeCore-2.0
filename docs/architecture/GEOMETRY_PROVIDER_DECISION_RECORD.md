# ForgeCore 2.0 — Geometry Provider Decision Record

**Status:** Open / evaluation in progress; initial smoke spike passed  
**Decision scope:** Initial N1 planar geometry provider  
**Last updated:** 2026-12-21

## Context

Nesting N0 validates immutable FDM job snapshots and exact-revision resource references through scripted, non-production providers. N1 requires real deterministic planar geometry operations. The existing CGM contract intentionally avoids selecting a kernel or exposing provider-native objects.

The production profile must support real non-rectangular manufacturing contours, holes, concavity, curve boundaries, clearance and explicit uncertainty. It must fit cross-platform deployment and preserve a path to broader 3D geometry without forcing a large CAD kernel into the first 2D release.

## Decision

**No production geometry dependency is selected at this time.**

The next experiment will evaluate a Rust-native combination:
- iOverlay for polygon overlay, predicates and offsets;
- iCurve for curve-preserving boolean operations on supported analytic path segments.

The experiment is isolated from production crates and must not alter CGM's provider-neutral contracts. The combination is a candidate architecture, not an accepted production dependency. A fallback comparison will include Clipper2 and GEOS; OCCT remains a future 3D candidate.

## Rationale

- A Rust-native provider reduces the initial FFI/build/deployment surface because the existing BAZIS structural reader is already Rust.
- iOverlay documents polygon boolean operations, holes/multiple contours, predicates, offsets and explicit integer/floating precision APIs under MIT OR Apache-2.0.
- iCurve documents closed paths made from lines, Bézier curves and rational elliptic arcs, with curve-preserving boolean results and configurable approximation for topology.
- These libraries have complementary scopes: iCurve is not assumed to replace polygon offset/distance services; iOverlay is not assumed to preserve analytic curves.
- The isolated smoke spike now compiles pinned iOverlay 9.3.0 and iCurve 0.2.2 and passes eleven tests on Ubuntu and Windows, including offset behavior around correctly wound holes. This is only an API/compile smoke result; neither crate has been proven against ForgeCore's complete N1 acceptance corpus. Keep the decision open.
- A full 3D CAD kernel is not required to establish the first planar Nesting result.

## Consequences

- CGM remains independent of iOverlay, iCurve, GEOS, Clipper2 and OCCT types.
- Geometry Service results must include provider identity/version, operation options, precision/grid, error bounds and structured outcome.
- The provider spike is non-production and can be discarded or replaced without migrating FDM or Nesting contracts.
- If the curve solver cannot guarantee safe topology/error bounds for a case, N1 must reject or return indeterminate; it may not silently approximate.
- No general 3D geometry kernel decision is made by this record.

## Reconsideration triggers

Reconsider the candidate if curve overlay or near-threshold behavior fails the N1 fixture suite; platform builds or dependency maintenance are unsuitable; required minimum-distance/offset guarantees cannot be achieved; a competing provider materially outperforms on correctness, determinism, maintenance or deployment; or actual BAZIS/Rhino geometry evidence exposes unsupported curve/surface cases.

## References

See [Planar Geometry Provider Evaluation](../research/GEOMETRY_PROVIDER_EVALUATION.md) for the candidate comparison, external source links, precision requirements and fixture matrix.


The provider spike has progressed beyond overlay smoke tests: it now exercises bounds, area, rigid quarter-turn transforms, hole-aware containment, winding-aware offsets, and conservative polygonal separation intervals with explicit Meets/Violates/Indeterminate outcomes. The current 30-test revision passes on Ubuntu and Windows, including fixed-scale hole-aware containment. This remains a non-production candidate evaluation, not approval of iOverlay/iCurve for production.


## BAZIS / C3D evidence boundary — 2026-12-21

Public C3D Labs material identifies C3D Modeler and C3D Converter as deployed products at BAZIS-Center. The BAZIS-Mebelshchik 2025 manual documents a configurable **Use C3D kernel** option for the module, affecting groove construction, 3D boolean operations, intersection accuracy and performance. C3D's 2026 developer manual documents B-rep geometry, topology, element attributes and construction history. These facts justify a separate C3D/BAZIS geometry-intake research track, but do not establish that all BAZIS modules/files use C3D, that BAZIS native files are raw C3D files, or that ForgeCore can reuse the BAZIS-licensed SDK.

The C3D research disposition is therefore separate from the N1 planar provider choice: keep iOverlay/iCurve isolated for N1 adversarial testing; evaluate C3D only as a future optional 3D provider after licensing, SDK access, BAZIS representation compatibility, deployment, precision, and independent verification gates. See [BAZIS and C3D Modeler research](../research/BAZIS_C3D_KERNEL_RESEARCH.md).
