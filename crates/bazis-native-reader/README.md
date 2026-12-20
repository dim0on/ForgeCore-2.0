# BAZIS native reader

This isolated Rust crate decodes the observed BZ85 container structure used by
BAZIS B3D/FR3D files:

- validates the observed file signature and fixed header bytes;
- separates Header and compressed Document sections;
- decompresses the Document ZLIB stream under a hard output limit;
- decodes the section string table and recursive typed node tree;
- preserves raw UTF-16 bytes when text is invalid or contains the embedded
  section marker;
- preserves binary blob bytes and records section-relative node offsets;
- enforces file, section, string, blob, node-count and recursion-depth limits.

## Use

    cargo test --manifest-path crates/bazis-native-reader/Cargo.toml
    cargo build --manifest-path crates/bazis-native-reader/Cargo.toml

The library API is `parse_bytes`, `parse_file`, `parse_section` and
`decode_embedded_section`. The `bazis-observe` binary converts a decoded
Header/Document node tree into the versioned adapter observation envelope:

    cargo run --manifest-path crates/bazis-native-reader/Cargo.toml --bin bazis-observe -- path/to/source.b3d > observations.json

The CLI emits source-bound raw records. Binary and invalid UTF-16 values are
encoded as base64 with content hashes; no source build or FDM semantics are
assigned.

## Important boundaries

This is a structural decoder for an observed BZ85 layout, not a complete
vendor-certified BAZIS format specification. It does not identify an exact
BAZIS build or format revision, map node types to FDM, or interpret face,
finish, grain, edge or machining semantics.

Node offsets inside Header/Document refer to decoded section byte streams.
They are not original-file offsets because Document is compressed. Do not use
them as direct source-file byte ranges. Raw blob contents remain available in
the decoded node tree and must be retained or externalized with their own
content hashes by a downstream adapter.

The parser is intentionally separate from the Python snapshot builder. A
future adapter bridge must convert the decoded tree to the versioned adapter
observation envelope and explicitly account for embedded/decompressed payloads.
