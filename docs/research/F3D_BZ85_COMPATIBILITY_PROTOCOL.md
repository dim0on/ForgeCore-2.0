# BAZIS .f3d — BZ85 Subfamily Compatibility and Semantic Intake Protocol

**Status:** Research protocol for one observed .f3d BZ85 subfamily only; no .f3d adapter or semantic compatibility claim  
**Research basis:** ForgeCore 1.0 production-artifacts archive, commit `60955ee3d679f9e63f8bd1a9b715a03ce134d2eb`  
**P0 boundary:** B3D/FR3D reader and intake remain unchanged

## 1. Decision summary

**Scope warning:** this protocol covers only the BZ85 Header/Document subfamily reported in the ForgeCore 1.0 archive. A separately inspected .f3d sample uses a different BZ80 + ZLIB + XML envelope; see [BZ80/XML Variant Research](F3D_BZ80_XML_VARIANT_RESEARCH.md). Do not apply this protocol to that sample or assume one container layout for every .f3d file.

Two inspected `.f3d` samples were reported to pass the existing low-level BZ85 Header/Document parsing algorithm. In those samples, Header contained 18 nodes and 19 names; Document contained 146 nodes with maximum depth 4. The Document included `Estimate`, `FurnList`, `Model`, `ModelParams` and service data. The `Model` subtree contained six objects (one observed type value 1001 and five observed type values 2004). Geometry-related names included `TriData`, `Edges` and `Contour` with approximately 166 KiB aggregate binary payload per sample.

These are observations from two BZ85-subfamily samples, not a format specification. The supported conclusion is narrow: **the existing BZ85 section decoder is a plausible reusable transport component for that observed subfamily only**. A third inspected .f3d sample uses a BZ80 signature followed by a single ZLIB-compressed XML document and does not use this Header/Document envelope. Therefore .f3d is currently a multi-variant file family. This does not establish that the current B3D/FR3D CLI, adapter identity, semantic mapping, geometry decoder, or FDM assembly can process any .f3d variant safely.

The next implementation step is a variant-aware, read-only .f3d intake design. The BZ85 candidate may use the existing section decoder only after its own byte-level fixtures pass; the BZ80/XML candidate requires a separate bounded ZLIB/XML path. Both require distinct adapter identities and semantic evidence. Do not map Model objects to panels, treat 1001/2004 as stable classes, or interpret geometry payloads until independently validated.

## 2. Current reader boundary

The existing Rust crate `crates/bazis-native-reader/` currently:

- checks the observed `BZ85` signature and fixed header bytes;
- locates the Header/Document marker;
- parses the Header section and bounded ZLIB Document stream;
- checks exact compressed-stream consumption;
- decodes the observed string table and recursive typed-node structure;
- preserves raw UTF-16 and binary values;
- records offsets relative to decoded section bytes;
- emits an observation envelope through `bazis-observe` with adapter ID `forgecore.bazis.bz85-reader`.

The crate documentation and CLI usage are B3D/FR3D-oriented. The parser function accepts bytes and does not itself enforce an extension, but the observation adapter identity is currently a single B3D/FR3D path identity. Reusing the executable unchanged for `.f3d` would blur source-path compatibility and provenance. The reader also does not decode geometry payloads or establish exact source product/build identity.

**Required separation:** shared container decoder; distinct format adapter ID/version; distinct source-format identity/revision rules; distinct fixture set; independent semantic profile namespace; independent geometry-payload decoder and validation. If the common observation schema is reused, the envelope must still bind the distinct `.f3d` adapter identity and retain the same source hash/locator guarantees.

## 3. Evidence ledger

| Topic | Evidence available | Status / permitted conclusion |
|---|---|---|
| Outer signature | Two samples reported with BZ85 signature | Observed in two samples; not universal support |
| Header/Document boundary | Both samples pass existing section parsing | Reuse candidate; exact byte-level cross-fixture comparison still required |
| Header tree | 18 nodes, 19 names in each sample | Sample-specific structure only |
| Document tree | 146 nodes, depth 4 in each sample | Sample-specific structure only |
| Top-level regions | Estimate, FurnList, Model, ModelParams and service data | Raw node names only; no ownership semantics |
| Model entries | Six objects; observed type values 1001 and 2004 | Candidate values only; not stable class IDs |
| Geometry payloads | TriData, Edges, Contour names; ~166 KiB combined binary data per sample | Opaque payloads; encoding/topology/coordinate frame unknown |
| Version-like values | Header value 14; Document values 11/14 | Observed values; exact version semantics and compatibility range unknown |
| Transforms/material/thickness | Fields observed around model objects | Meaning, units, frame and association not verified |
| FurnList | Element description, resolution identifier, parameters, dimensional limits and binary data | Candidate hardware/model metadata; semantics and resource linkage unverified |

## 4. Compatibility layers and acceptance gates

### Gate A — container equivalence

Compare only candidate files independently identified as the BZ85/tree subfamily with the B3D/FR3D BZ85 envelope using controlled, privacy-cleared fixtures. Confirm signature, fixed header variant, Header boundary, marker, ZLIB stream boundary, string-table encoding, typed-value tags, node encoding and trailing-data behavior. Do not include BZ80/XML files in this comparison. Compare parser diagnostics and resource-limit behavior. A successful parse must be bound to the exact source SHA-256.

Passing Gate A authorizes reuse of the low-level BZ85 transport/section decoder for the BZ85/tree subfamily only. It does not authorize the same semantic adapter identity or any BZ80/XML reuse.

### Gate B — structural observation compatibility

Run a dedicated .f3d adapter identity over fixtures and verify stable, deterministic source locators, raw node names, typed-value kinds, child counts, decoded-section offsets, opaque blob lengths/hashes and source identity status. Preserve unknown tags/values as explicit unsupported/opaque outcomes; do not silently reinterpret them. Confirm that the generic structural snapshot schema can represent every observation without losing fields. If not, introduce a versioned schema extension rather than overloading existing fields.

### Gate C — payload boundary and geometry decoding

Before decoding geometry, establish each payload's exact byte boundaries, length encoding, compression/packing if any, version markers and checksum behavior. Keep the original payload bytes/hash and source locator. Build independent decoders for `TriData`, `Edges`, and `Contour` only after a controlled corpus identifies their encodings.

Geometry acceptance requires:
- explicit units and coordinate frame;
- transform order and handedness;
- vertex/index bounds and topology integrity;
- triangle winding/normal conventions where applicable;
- edge/contour association and closure rules;
- material/thickness association and ambiguity handling;
- deterministic decode and bounded resource use;
- comparison against an independently exported or measured reference geometry.

No mesh or contour payload becomes canonical CGM geometry merely because its blob parses. Tessellated data must not be silently promoted to analytic geometry.

### Gate D — semantic mapping and FDM eligibility

Only after controlled fixtures prove object identity and relationships may a versioned .f3d Mapping Profile be introduced. Keep definitions, occurrences, hardware references, model parameters and geometry resources distinct. Unknown or conflicting source identity, transform, units, material, thickness or object associations block downstream manufacturing eligibility. A parsed .f3d file is not automatically a furniture panel, nesting part, CAM operation or NC-ready object.

## 5. Required controlled fixture set

| Fixture ID | Controlled case | Required evidence |
|---|---|---|
| F3D-C01 | Minimal valid .f3d | Exact source fingerprint, container report, deterministic structural snapshot |
| F3D-C02 | Second independent .f3d build/revision | Compatibility differences and explicit revision strategy |
| F3D-C03 | Header/Document boundary | Exact section boundaries and no overlapping/truncated bytes |
| F3D-C04 | ZLIB truncation/trailing data | Rejection without partial snapshot publication |
| F3D-C05 | Typed-value coverage | Every observed value tag preserved or explicitly rejected |
| F3D-C06 | Invalid string index/UTF-16 | Raw bytes preserved where supported; invalid references rejected |
| F3D-C07 | Unknown node/value | Retained as raw unclassified observation; no semantic promotion |
| F3D-C08 | Geometry payload inventory | Exact locator, byte length, hash and bounded raw extraction for TriData/Edges/Contour |
| F3D-C09 | Geometry malformed payload | Decoder rejects invalid lengths, indices, counts and resource exhaustion |
| F3D-C10 | Transform variants | Controlled translation/rotation/scale and frame/handedness verification |
| F3D-C11 | Material/thickness variants | Source association, units and missing/conflicting-value behavior |
| F3D-C12 | FurnList references | Resolve only explicit references; preserve unresolved resource IDs and blobs |
| F3D-C13 | Duplicate/reordered objects | Stable identity and locator policy without relying on child order as semantic identity |
| F3D-C14 | Round-trip/reference geometry | Compare decoded geometry to independently exported or measured reference |
| F3D-C15 | Resource-limit boundary | File, section, blob, node and depth limits applied consistently |

All fixture sources must be synthetic or explicitly cleared. Real production samples remain private; public manifests may contain only approved hashes and non-identifying structural facts.

## 6. Non-goals and prohibited shortcuts

- Do not infer .f3d support from the extension or one recognized container signature alone.
- Do not route a BZ80 + ZLIB + XML candidate through the BZ85 Header/Document parser.
- Do not treat the observed values 1001/2004 as stable object classes without version-specific controlled evidence.
- Do not reuse B3D/FR3D Mapping Profiles or semantic rules for .f3d.
- Do not infer that a `Model` child owns a particular geometry blob from parent/child position alone.
- Do not interpret `TriData`, `Edges` or `Contour` by field names alone.
- Do not assume transforms, material or thickness use the same units/frame as B3D/FR3D.
- Do not make a geometry payload into CAM or manufacturing semantics.
- Do not commit proprietary .f3d files, binary payloads, private resource paths, product names or customer geometry.

## 7. Recommended implementation sequence

1. Keep the current B3D/FR3D reader and P0 CI gates stable.
2. Obtain or prepare privacy-cleared controlled fixtures for each observed .f3d container variant, with exact source revisions and expected fingerprints.
3. Add variant detection and separate adapter identities: a BZ85/tree probe may call the shared low-level decoder; a BZ80/XML probe must use a separate bounded ZLIB/XML decoder.
4. Add F3D-C01..C15 and F3D-BZ80-01..15 structural/container tests before any geometry decoding.
5. Inventory geometry payload boundaries and design payload-specific schemas; only then implement payload decoders.
6. Validate geometry independently, then define .f3d semantic mappings and FDM assembly eligibility.

**Decision:** current evidence supports a shared BZ85 transport candidate for one observed .f3d subfamily and a separate BZ80/XML candidate for another sample. It does not support one universal .f3d parser, shared semantics, geometry decoding or manufacturing support.
