# BAZIS BZ85 Semantic Observation Adapter

This crate is the second layer after the strict BZ85 container/tree reader. It emits both a flat `data.records` view compatible with the Mapping Profile Runtime's record contract and focused `model_objects`/`furnlist_entries` projections for inspection. It navigates the observed `Document.Model` and `Document.FurnList` branches, emits object observations, preserves raw field values and source locators, and decodes panel/profile `Contour` blobs through the loss-preserving contour decoder.

The adapter also exposes raw, locator-bearing `Butts` and `Plastics` collection entries with their direct field summaries. FurnList definitions expose their raw direct fields and nested `Holes` entries in the same form. This is a navigation/provenance aid only: no edge-treatment, finish-stack or physical-side semantics are assigned. The adapter deliberately does not produce FDM parts. Viewer type labels are tagged as viewer-derived interpretations. `FastID` links are resolved using the viewer-observed `F{FastID}` key convention and are labelled as such. `FrontFace`, `TexDir`, transforms, units, and manufacturing intent remain unclassified.

## CLI

```sh
cargo run --manifest-path crates/bazis-b3d-semantic-adapter/Cargo.toml --bin bazis-semantic-observe -- path/to/file.b3d > observations.json
```

The source file is read-only. The output is a versioned observation envelope and must remain bound to the source SHA-256. Full blob bytes are preserved once in the flat source records; per-object field summaries and contour observations reference them without duplicating entire nested subtrees. Do not treat it as a production-ready manufacturing model.
