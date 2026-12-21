# BAZIS Inspector Presentation Model

**Status:** Implemented reference crate; CI verification pending for the current revision  
**Crate:** `crates/bazis-inspector-model`  
**Adapter input:** `forgecore.bazis.bz85-semantic-observer` schema 1.0

## 1. Purpose

The inspector presentation model is the UI-independent boundary between BAZIS semantic observations and the first BAZIS Viewer. It provides stable source navigation, bounded child pages, lightweight property summaries and explicit access to raw typed values.

The UI must not parse B3D, decode binary fields, construct source locators or interpret manufacturing semantics. It consumes this model.

## 2. Large-document strategy

The inspected real B3D sample contains more than 200,000 Header/Document source nodes. A UI must not create one visual widget per source node or eagerly copy all blob payloads into property panels.

The model:
- indexes exact source locators once;
- builds parent/child adjacency while preserving source order;
- returns bounded pages (1–500 records);
- returns summaries for ordinary tree/property display;
- exposes raw typed values only through an explicit locator-based request;
- limits accepted records to 1,000,000.

The presentation API is independent of egui, Tauri, Qt, rendering and operating-system APIs.

## 3. Input contract and validation

The current implementation accepts only observation schema version 1.0 from adapter ID `forgecore.bazis.bz85-semantic-observer`.

It validates:
- source SHA-256 syntax;
- unique record locators;
- parent locator existence;
- relationship target existence;
- parent acyclicity using an iterative traversal (no recursive call-stack growth);
- declared child counts against reconstructed adjacency;
- record-count safety limit.

It preserves adapter version, source hash, source branch, source node name, section offset and typed-value kind.

## 4. Presentation operations

- `summary()`: adapter/source identity, record/root counts, Model and FurnList counts, diagnostic count.
- `roots_page(offset, limit)`: bounded root navigation.
- `children_page(locator, offset, limit)`: bounded child navigation for an exact source locator.
- `record_summary(locator)`: lightweight object/property row.
- `raw_typed_value(locator)`: explicit access to the original typed value. Blob values may contain large base64 data and must not be fetched for every visible row.

Value summaries display simple scalar values, truncate long strings, and represent blobs/raw text by length and SHA-256. No blob payload is copied into ordinary summaries.

## 5. Semantic boundary

This crate does not:
- assign FaceA/FaceB;
- interpret units or transform order;
- classify edge treatments, materials or texture direction;
- infer machining features or operations;
- repair or modify source records;
- claim that viewer-derived type labels are official BAZIS semantics.

The source adapter remains the only component that understands BZ85 structure. The inspector model is a presentation/indexing layer only.

## 6. Verification

The Rust crate contains tests for:
- deterministic paginated tree navigation;
- blob summary payload isolation;
- dangling parent and child-count mismatch rejection;
- parent-cycle rejection;
- page-size and unknown-locator rejection;
- duplicate locator rejection.

The BAZIS intake GitHub Actions workflow includes the crate's test command and path filters. A passing CI run is required before marking the crate fixture-verified.
