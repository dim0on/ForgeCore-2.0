# BAZIS B3D Semantic Observation Adapter

**Status:** implementation prototype; source observations only  
**Format scope:** observed BZ85 container variant  
**Adapter:** `forgecore.bazis.bz85-semantic-observer`

## 1. Layering

The BZ85 intake path is split into three independent layers:

1. **Native container/tree reader** — validates the BZ85 envelope, ZLIB stream, string tables and typed node tree. It does not interpret BAZIS object names or manufacturing concepts.
2. **Contour decoder** — decodes viewer-observed contour record layouts (16, 17, 18, 20), preserving exact source bytes and analytic parameters.
3. **Semantic observation adapter** — navigates `Document.Model` and `Document.FurnList`, records object candidates, exposes source fields and contour observations, and reports viewer-derived type labels.

The semantic adapter depends on the first two layers but does not change their responsibilities. BZ80/XML and other BAZIS container families require separate readers and adapters.

## 2. Current implementation

Crate: `crates/bazis-b3d-semantic-adapter/`

CLI:

```sh
cargo run --manifest-path crates/bazis-b3d-semantic-adapter/Cargo.toml --bin bazis-semantic-observe -- project.b3d > observations.json
```

The command reads the source file without modifying it and emits a source-SHA-bound observation envelope.

The adapter currently:
- emits a flat `data.records` view with stable locators, structural parent links, typed-value summaries and explicit relationship observations. Its shape is compatible with the existing Mapping Profile Runtime input contract; the adapter identity/version remains distinct from the structural reader.

- emits raw, locator-bearing collection observations for panel `Butts` and `Plastics` entries, including their direct source fields, without assigning edge-treatment or face-finish semantics;
- exposes FurnList definition fields and nested `Holes` records as raw locator-bearing observations, while leaving drilling meaning and manufacturing-operation classification unresolved;
- locates the immediate `Document.Model` and `Document.FurnList` branches;
- recursively locates `Obj` nodes under `Model`;
- extracts direct `Type`, `ID`, `Name`, `Mat`, `Trans`, `FastID`, and `Contour` fields without assigning production semantics;
- emits one flat, parent-linked record for every Header/Document node, with raw typed values and decoded-section offsets; blob and raw-text bytes are carried once in their record value;
- exposes repeated field names without overwriting earlier occurrences;
- adds viewer-derived type-code labels with explicit non-authoritative provenance;
- resolves Type 3001 `FastID` values against FurnList child keys using the viewer-observed `F{FastID}` convention;
- decodes direct `Contour` blob values while retaining original blob and record bytes.

Schema: `schemas/bazis-b3d-semantic-observations.schema.json`. A non-loadable, zero-rule mapping template pins the adapter identity at `profiles/bazis/template.bz85-semantic-observer.profile.json`; it is intentionally ineligible for runtime selection until exact source compatibility and verified rules exist. Source-bound cross-field validation is provided by `tools/bazis_semantic_contract/validator.py`; it verifies the source SHA-256, aggregate object/type counts, FastID target locators, raw collection counts and contour record counts.

## 3. Evidence and interpretation levels

Type-code labels are copied from the inspected b3d-viewer dispatch logic. They are not represented as an official or exhaustive BAZIS registry. Unknown codes remain numeric and have no label.

The current adapter's output is an observation envelope, not an FDM part model. In particular:
- `FrontFace` is preserved as a raw field; it is not mapped to FaceA/FaceB.
- `TexDir` and `TexAngle` are preserved; grain axis and material texture policy are not inferred.
- `Trans` is preserved; transform order, handedness, units and axis conversion are not inferred.
- `Thick` and `Thickness` remain source values; no unit assignment is made here.
- `Butts`, `Plastics`, `Bent`, `BentContour`, `BentDirection`, drilling fields and TriData remain in the flat source records and raw collection projections. No edge treatment, bent-panel solid, machining feature or CAM operation is generated yet.
- Fastener linkage is an observed lookup convention, not a universal relational guarantee.

## 4. Real-file evidence

The user-supplied BZ85 sample was inspected independently and is documented in `docs/research/BAZIS_REAL_B3D_SAMPLE_VALIDATION.md`. The observed sample contained:
- 1,197 Model objects;
- 142 Type 4002 panels;
- 653 Type 3001 instances;
- 389 FurnList entries;
- 653/653 Type 3001 FastID references resolved under the viewer-observed key convention;
- 142 panel contour blobs, containing 572 line records and 2 tag-18 circular-arc records.

The source file and its extracted geometry are intentionally not committed. These aggregate counts are regression targets for a future user-supplied local integration test, not a committed fixture.

## 5. Current verification boundary

Synthetic unit tests cover:
- Model object traversal and flat-record locator coverage;
- viewer-derived type label emission;
- preservation of unknown fields and blobs;
- panel `Butts`/`Plastics` and FurnList `Holes` raw collection projections;
- FastID/FurnList lookup convention and explicit flat relationship output;
- analytic contour integration without tessellation;
- explicit absence of inferred physical-side and transform semantics.

The BAZIS intake CI compiles and tests the native reader, contour decoder and semantic adapter. A successful CI run does not mean the user's private B3D has been ingested by the Rust CLI. That real-file differential check remains an outstanding task.

## 6. Next steps

1. Run `bazis-semantic-observe` against the real user file in a local controlled environment, then run `tools/bazis_semantic_contract/validator.py` against the output.
2. Compare Model/FurnList counts, FastID links, 284 Butt records, 899 Hole records and all contour segment counts with the inspected sample manifest.
3. Differentially compare hierarchy transforms and rendered positions with the viewer before promoting any coordinate or side mapping.
4. Establish source-side controlled fixtures before mapping FaceA/FaceB, texture direction, drilling semantics or operation intent.
5. Define exact Mapping Profile rules only for source fields backed by reviewed evidence; the adapter's runtime-compatible records do not authorize semantic promotion by themselves.

## 7. Non-goals

This adapter is not a native BAZIS writer, lossless round-trip editor, B-rep kernel, manufacturing validator, nesting engine, CAM engine or NC postprocessor. It does not replace the viewer's rendering logic; it provides a structured, traceable source-observation foundation for ForgeCore.
