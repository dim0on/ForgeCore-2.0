# BAZIS Inspector Presentation Model

UI-independent Rust presentation layer for the BAZIS semantic observation envelope.

The model builds a stable locator index and parent/child adjacency once, then exposes bounded pages for the source tree. A UI requests visible child ranges instead of creating one widget per source node.

## Guarantees

- Accepts only the versioned BAZIS semantic observation adapter envelope.
- Validates unique locators, parent/relationship targets, parent acyclicity and declared child counts.
- Preserves source ordering; no alphabetical or semantic reordering is introduced.
- Limits pages to 500 records.
- Summarizes blobs by byte length and SHA-256; base64 payloads are exposed only through an explicit raw-value request.
- Keeps source branch labels and typed values as observations, not manufacturing semantics.
- Contains no UI framework, renderer, BAZIS parser or geometry-kernel dependency.

## Example

```rust
use forgecore_bazis_inspector_model::InspectorDocument;

let document = InspectorDocument::from_json_str(&observations_json)?;
let summary = document.summary();
let roots = document.roots_page(0, 100)?;
let children = document.children_page(&roots[0].locator, 0, 100)?;
```

## Verification

```sh
cargo test --manifest-path crates/bazis-inspector-model/Cargo.toml --all-targets
```

This crate is a presentation-model foundation. It does not certify source interpretation or manufacturing readiness.
