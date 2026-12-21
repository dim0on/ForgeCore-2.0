# BAZIS Real B3D Sample Validation

**Validation date:** 2026-12-21  
**Input:** user-supplied BZ85 `.b3d` sample (source file intentionally not stored in this repository)  
**Observed application metadata:** `AppVersion=2022.12.21.36090`, `VersionMajor=11`, `VersionMinor=14`  
**Source SHA-256:** `02ae398e8ccb512715376d586afaf231c4d6b2339315964c480e6804846a04d0`  
**Scope:** binary-container and tree inspection; comparison with the inspected `denlipenkov/b3d-viewer` parser. This is not a full visual or manufacturing-accuracy certification.

## 1. Container validation

| Measurement | Observed value |
|---|---:|
| Source size | 1,835,989 bytes |
| Signature | `BZ85` |
| Header/document marker offset | 50,196 |
| Compressed document payload | 1,785,788 bytes |
| Decompressed document | 11,049,030 bytes |
| ZLIB stream | Complete; decompressor reached EOF |
| Trailing bytes after ZLIB stream | 0 |
| Document root | `Document` |
| Header root | `Header` |

The file matches the current native reader's observed BZ85 envelope: the section marker is `01 00 00 FF 01`, immediately followed by a valid ZLIB stream. Strict full-stream consumption is compatible with this real sample; the viewer's 64-byte trailer retry is not needed here.

## 2. Document structure

The document tree contains **207,581 nodes**. Its root has 11 children, including:

- `FurnList`: 389 fastener-definition entries;
- `Model`: 9 top-level `Obj` assembly objects;
- `ModelParams`, `Camera`, `HardwareKey`, `AppVersion`, `DateTimeLastSaved`, and `Undo`;
- `Estimate`: an opaque 144-byte blob at this stage.

The Model subtree contains **1,197 typed objects**. Viewer-interpreted type-code counts:

| Type | Viewer interpretation | Count |
|---:|---|---:|
| 1001 | Bounding frame | 168 |
| 1005 | Assembly | 202 |
| 2002 | Revolved body | 8 |
| 2004 | Profile | 4 |
| 3001 | Fastener / hole instance | 653 |
| 4001 | Hardware | 8 |
| 4002 | Panel | 142 |
| 4004 | Hardware | 12 |

These labels are the viewer's interpretation of observed type codes, not an official universal registry.

## 3. Panel contour differential

All 142 panel objects contain a `Contour` blob. Parsing those blobs using the viewer's record layout gives:

- 140 panels: four tag-16 line segments each;
- 2 panels: six tag-16 line segments plus one tag-18 circular arc each;
- aggregate: **572 line records and 2 circular-arc records**;
- every contour record consumed exactly the declared blob length.

The tag-18 records are important real-world coverage: this sample is not only a collection of rectangular panels. ForgeCore must retain their analytic arc parameters and direction flag. Any sampled polyline or triangulated surface remains a derived display representation.

The viewer's contour record sizes observed in its parser are:
- tag 16: four little-endian float64 values (two 2D endpoints);
- tag 18: three 2D points plus one direction byte;
- tags 17 and 20: center point plus radius.

The two tag-18 examples are present in this sample; tags 17 and 20 are not observed in its panel contours.

## 4. Manufacturing metadata present on panels

Observed panel field coverage:

| Field / child collection | Panels |
|---|---:|
| `Butts` | 116 |
| `TexAngle` | 94 |
| `TexDir` | 142 |
| `Mat` | 142 |
| `Thick` | 142 |
| `Trans` | 142 |
| `FrontFace` | 11 |
| `Plastics` | 4 |

The sample contains **284 `Butt` entries across 116 panels**. These real edge-band records include `Mat`, `Thick`, `Elem`, `Sign`, `Overhung`, `Allowance`, and `Clip`. Four panels have one `Plastics` entry each, containing `Mat`, `Thick`, `TexDir`, and `TexAngle`.

Eleven panels contain `FrontFace`, observed with integer value 0. This is evidence that the field occurs in real projects; it does **not** establish its mapping to ForgeCore FaceA/FaceB. Do not infer physical side orientation from this value without controlled BAZIS-side comparison.

## 5. Fastener-definition linkage

- 653 model objects have type 3001 and a `FastID` value.
- All **653 of 653** references resolve to a matching `F{FastID}` entry in `FurnList`.
- Those instances reference 336 distinct FastID values.
- Of the 389 `FurnList` entries, 384 contain a `Holes` collection; together they contain **899 `Hole` records**. The definitions also expose raw bounds, `ParamType`, `TriData`, `Edges`, and rotation-index fields on applicable entries.

This provides a useful real-file fixture for checking the viewer's `FastID` lookup strategy and the separation between placed fastener instances and reusable fastener definitions. It does not establish that every nested hole record is a manufacturing drilling operation on a board.

## 6. Confirmed parser discrepancy and correction

The viewer's B3D tree parser maps value tags as follows:

- tag 1 -> boolean false;
- tag 2 -> boolean true;
- tag 8 -> boolean false.

ForgeCore's native reader previously mapped tag 1 to true, tag 2 to false, and tag 8 to an unknown value. This was inconsistent with the inspected viewer implementation.

The native reader was corrected to map `1 | 2 | 8` to `Bool(tag == 2)`, and a regression test was added for all three tags.

**Correction commit:** `cd86ca83e2da0833469915f3903db08887d59175`.

## 6.1 Loss-preserving contour decoder implementation

A separate Rust crate, `crates/bazis-contour-decoder/`, now implements the viewer-observed contour record layouts:

- tag 16 line segments;
- tag 18 circular arcs, retaining the original direction byte without assigning CW/CCW meaning;
- tags 17 and 20 full-circle records, retaining the signed source radius parameter.

Every decoded segment retains its exact raw record bytes, and the contour retains the complete source blob. The decoder does not tessellate arcs, join loops, infer units, or assign manufacturing semantics.

The crate has 10 unit tests covering all four tags, raw-byte preservation, malformed/truncated records, invalid counts, non-finite coordinates, unknown tags, and trailing data. BAZIS intake CI run `50887873205` completed successfully, including both the native-reader and contour-decoder test steps.

Important boundary: the real sample's 572 line and 2 arc records were independently inspected against the viewer's record layout; the new Rust crate's tests currently use synthetic record bytes. A real-sample integration test is still required before claiming that the Rust contour decoder has ingested the complete customer file.


The correction passed GitHub Actions run `50887207720` (workflow `BAZIS intake validation`): native-reader unit tests **13/13**, CLI observation integration test **1/1**, and the complete workflow concluded successfully. The isolated geometry provider suite also passed **32/32** in the same run. This CI run validates the code change and regression tests; it did not ingest the user's private sample as a CI fixture.

## 7. What this sample validates — and what it does not

Validated by direct inspection of this sample:
- BZ85 signature/header and section boundary;
- strict ZLIB stream completion with no trailing bytes;
- Header and Document tree structure;
- typed node parsing across the observed value-tag distribution;
- Model/FurnList split;
- viewer type-code distribution for this project;
- 142 panel contour blobs, including two analytic circular-arc records;
- real `Butts`, `Plastics`, `FrontFace`, and `TexAngle` field presence;
- complete FastID-to-FurnList linkage for the 653 placed type-3001 objects.

Not validated by this sample alone:
- exact FaceA/FaceB meaning of `FrontFace`, `TexDir`, or boolean-like fields;
- global units and all transform conventions;
- correctness of every hierarchy transform against BAZIS's own viewport;
- complete semantics of `Params`, `TriData`, `Estimate`, or every object type;
- production-grade topology, machining intent, or NC readiness;
- other BAZIS versions and BZ80/XML variants.

## 7.1 Semantic observation adapter

A Rust semantic observation adapter is now implemented in `crates/bazis-b3d-semantic-adapter/`, with CLI `bazis-semantic-observe`. It navigates Model and FurnList, enumerates `Obj` nodes, records viewer-derived type labels, extracts source field summaries, resolves FastID references using the observed `F{FastID}` key convention, and decodes direct Contour blobs. It also exposes `Butts` and `Plastics` as raw locator-bearing collection observations with direct field summaries; these are not yet mapped to edge-treatment or face-finish entities.

The adapter emits one flat, parent-linked record for every Header/Document node. Exact blob and raw-text bytes are preserved once in those records; focused Model object and FurnList views use stable locators and compact field summaries. The flat `data.records` shape is compatible with the existing Mapping Profile Runtime contract, while no mapping rule is implicitly activated. A zero-rule, non-loadable Mapping Profile template pins the adapter ID/version without making the profile selectable.

The adapter, contour decoder, native reader, semantic observation schema and source-bound consistency validator have passed BAZIS intake CI in the latest completed validation run. The real sample has not yet been run through the Rust CLI as a local integration test; CI uses synthetic unit tests and does not ingest the private source file.

## 8. Next implementation steps

1. Run `bazis-semantic-observe` against the real user file in a local controlled environment, then validate the output with `tools/bazis_semantic_contract/validator.py`; compare Model/FurnList counts, FastID links, edge/hole collection counts and every contour record count with the inspected sample manifest.
2. Add explicit source-observation projections for `Butts`, `Plastics`, thickness and material tokens while preserving the original tree and exact locators.
3. Differentially compare hierarchy transforms and rendered output with the viewer before promoting any coordinate or side mapping into FDM semantics.
4. Establish controlled BAZIS-side fixtures before mapping FaceA/FaceB, texture direction, drilling semantics or operation intent.
5. Keep aggregate counts as a private-data-free regression manifest; do not commit the source B3D or extracted geometry.
