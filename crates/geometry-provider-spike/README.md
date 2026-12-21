# Geometry provider spike (non-production)

This isolated crate evaluates candidate Rust planar geometry libraries for ForgeCore N1.

- iOverlay: polygon boolean operation smoke tests at an explicit fixed scale.
- iCurve: curve-preserving boolean smoke test with a cubic Bézier boundary and explicit scale.

The crate is intentionally not a dependency of the BAZIS reader or any production runtime. Passing these smoke tests does not establish manufacturing correctness, full N1 coverage, independent validation, or production suitability.

The initial eleven smoke tests pass on Ubuntu and Windows in CI. This remains a provider experiment, not a production approval.

Run:

    cargo test --manifest-path crates/geometry-provider-spike/Cargo.toml --all-targets

The dependency versions are exact-pinned so the experiment is reproducible. Before promotion, expand the suite to the full provider evaluation matrix and record platform, precision, performance, license and failure-mode evidence.

The spike also exposes a polygonal separation interval with conservative grid/source-error bounds and a tri-state clearance decision. It does not claim analytic-curve distance or production-grade exactness. The current 30-test revision passes on Ubuntu and Windows. Hole-aware containment tests use fixed-scale predicates.
