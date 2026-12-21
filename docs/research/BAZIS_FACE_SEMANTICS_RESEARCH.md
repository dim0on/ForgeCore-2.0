# BAZIS Face Semantics Research

**Status:** Research note — partial evidence, not a binary-format specification  
**Date:** 2026-12-20  
**Scope:** Physical face identity, face coverings, edge banding, and face-bound machining metadata in BAZIS B3D/FR3D  
**Evidence basis:** Existing BAZIS research/code in the private `dim0on/ForgeCore` repository, inspected at commit `f5731f98a63f37455ad14a61e2411662aeb69fc5`. No private production project bytes or customer geometry are reproduced here.

## 1. Executive conclusion

The available research supports a distinct face-covering domain in addition to edge banding and machining operations. It does **not** yet establish a reliable mapping from BAZIS front/back terminology or boolean side flags to ForgeCore's stable physical `FaceA` / `FaceB` identities.

Consequently:
- Preserve face-covering records separately from edge-band records.
- Preserve the original source-side value and source locator for every side-sensitive record.
- Do not globally map BAZIS `true`, `false`, `Front`, or display order to `FaceA` / `FaceB`.
- Keep `Cuts` opaque for manufacturing until side, coordinate frame, geometry, depth and operation semantics are verified.
- A part can be geometrically importable while its face-sensitive manufacturing eligibility remains blocked.

## 2. Evidence ledger

| Topic | Evidence observed in the inspected repository | Confidence / limitation |
|---|---|---|
| Panel type | B3D/FR3D research identifies `Type=4002` as the observed furniture-panel record family. | Observed; not a complete vendor binary specification. |
| Face coverings | `TFurnPanel.Plastics` is described by the Script API crosswalk as the list of face coverings. B3D samples contain a `Plastics` container with child `Plastic` records; observed child fields include `Mat` and `Thick`. | Strong semantic mapping for the collection; raw record layout and per-record side assignment are not fully established. |
| Side selector API | Standard-script research records `Panel.AddPlastic(material, sideBoolean)`. | Confirms an API operation accepts a boolean side argument. It does not establish which boolean value means which physical face, nor the API coordinate convention. |
| XML face vocabulary | The official XML crosswalk records separate `ОблицовкаПласти1/2` and `ПорядокОблицовкиПласти` fields. | Strong evidence that the production interchange schema distinguishes two face-covering slots and layer order; exact mapping to B3D raw fields remains unproven. |
| Edge banding | `Butts/Butt` records expose `Mat`, `Thick`, `Width`, `Elem`, `Sign`, `Overhung`, `Allowance`, `Clip`. A controlled set of four panels in an existing research report showed `Butt/Elem` values referencing straight contour-segment indices. | Strong for the tested cases; preserve the source index and diagnose out-of-range or ambiguous mapping. This is edge metadata, not face-covering metadata. |
| Machining operations | `Cuts/Cut` records expose `Name`, `Sign`, `Elem`, `Thickness`, `Front`, `Params`, and `Contour` / `Trajectory` blobs. | Fields are observed. The meaning and polarity of `Front`, the coordinate frame of blobs, and complete operation semantics are not verified. |
| Hole access | Existing BAZIS research maps selected hardware-derived holes through world coordinates and a conservative Hole→Panel resolver; only unique matches become panel operations. | Useful for geometry association, but does not by itself prove a physical face assignment or entry/exit semantics. |

## 3. Source-to-domain mapping implications

### 3.1 Face coverings

The normalized panel model should contain a collection such as `face_coverings[]`, separate from `edge_bandings[]`. Each source covering should retain:
- source record locator and original raw fields;
- material/catalog reference and thickness, when present;
- source side selector, if present;
- mapped physical face (`FaceA`, `FaceB`, or `unknown`);
- mapping rule/profile version and evidence state;
- source layer/order metadata, if present.

A covering record without a proven side assignment must remain `unknown`; it must not be assigned according to array order, UI appearance, or a guessed boolean polarity.

### 3.2 Edge banding

Keep `Butts/Butt` as edge-level data linked to a contour element, not as a face finish. Preserve `Elem` exactly and separately store any resolved contour-segment relation. Do not lose the original index when contour topology is reordered or normalized.

### 3.3 Cuts and side-bound machining

Keep `Cuts/Cut` as opaque or partially interpreted manufacturing features until controlled evidence establishes:
- what `Front` means and its true/false polarity;
- whether the field denotes tool access side, visible/front side, operation orientation, or another concept;
- coordinate frame and handedness of `Contour` and `Trajectory`;
- relationship of `Elem` to panel contour and whether it is optional;
- operation depth, width, entry/exit and tool requirements.

The raw `Front` value must be preserved even when the semantic interpretation is unknown. A field name alone is not a sufficient mapping rule.

## 4. Controlled validation plan

Use synthetic or explicitly cleared projects. For each fixture, record exact BAZIS application/build, project version, source hash, Script API export, raw B3D/FR3D parse, XML specification export where available, and a screenshot/reference drawing of the intended physical faces.

1. Create a symmetric panel with no face coverings and establish the source panel coordinate frame and UI front/back convention.
2. Add a covering to only one face using the UI; export through Script API and native project serialization.
3. Repeat for the opposite face; compare raw nodes, API properties and XML `ОблицовкаПласти1/2`.
4. Repeat with both faces covered by different materials and non-zero thicknesses.
5. Exercise `AddPlastic(material, false)` and `AddPlastic(material, true)` in a controlled script, then compare with UI-created results. Do not publish a boolean-to-face mapping until the experiment is repeated across supported BAZIS versions.
6. Create identical machining features from opposite physical faces; compare `Cuts/Cut/Front`, geometry blobs, API properties and machine-facing reference exports.
7. Test through-holes from both directions and record entry/exit side independently of the face used to define the feature.
8. Rotate and mirror the panel in its parent assembly; verify that physical face identity remains stable while local/world normals transform correctly.
9. Save/reopen the project and repeat exports to test persistence and version-specific behavior.

## 5. Acceptance rules for ForgeCore

- Physical `FaceA` / `FaceB` are stable identities in the canonical part model; they are not aliases for source words such as front/back.
- A source mapping profile must define how source-side evidence maps to physical faces, including version, coordinate convention and validation fixtures.
- Mapping confidence is attached to each assignment; unsupported or conflicting values remain unresolved.
- A source neutral export that omits face metadata is geometry-only for face-sensitive workflows.
- Manual face resolution is an explicit, revision-scoped user decision with provenance; it must not rewrite the original source.
- Face flips in Nesting remain distinct from in-plane rotations and 2D mirrors. Any flip invalidates dependent CAM/setup/label assumptions as specified by the Nesting contract.

## 6. Repository evidence inspected

Private repository paths reviewed (paths only; no source customer data copied):
- `docs/bazis-research/object-model.md`
- `docs/bazis-research/official-docs-crosswalk.md`
- `docs/bazis-research/scripts-api-findings.md`
- `docs/bazis-research/observations-2026-12-13.md`
- `docs/bazis-research/dxf-export-implementation.md`
- `src/bazis.rs`
- `src/bazis_geometry.rs`

The private research itself notes that B3D/FR3D raw binary structure is not a complete vendor specification, that the Script API findings include static analysis of scripts not executed in BAZIS, and that DEV-script assumptions require live validation. Those limitations apply to this note.

## 7. Importer implementation gap observed in ForgeCore 1.0

Inspection of the private repository's `src/bazis.rs` and `src/bazis_geometry.rs` at the cited commit found that the current `PanelSolid` model contains contours, edge bandings and cuts, but no face-covering collection. The B3D sample research detects `Plastics`, yet the inspected panel extraction model does not expose it as a normalized panel field. The inspected geometry adapter also transfers `Cuts/Cut/Front` into an opaque parameter rather than resolving it to a physical face.

This is an implementation coverage gap, not evidence that the source format lacks face data. ForgeCore 2.0 must not assume that the existing importer already preserves face coverings. A future adapter must add a lossless source record representation and a separately verified face-mapping stage before it can claim face-semantic preservation.

## 8. Official BAZIS XML specification: additional verified vocabulary

The official document **"Структура файла спецификации в формате XML"**, dated 2023-12-04, provides an independent production-data vocabulary (it is not a B3D binary specification).

For a panel object, it explicitly lists:
- `ЛицеваяСторона`: whether the face side is assigned (`Задана` / `Не задана`);
- `Сторона`: `Сторона 1`, `Сторона 2`, or `Не задана`;
- `СписокКромок1..4`: edge lists by panel side/edge index;
- `ОблицовкаПласти1` and `ОблицовкаПласти2`;
- `ПорядокОблицовкиПласти`, with separate `Сверху` and `Снизу` layer sequences;
- `ОриентацияТекстуры`: `Горизонтальная`, `Вертикальная`, or `Не задана`.

Within the XML face-covering material description, the schema lists material identity, dimensions, texture orientation, thickness and quantity. This means a robust import model must preserve not only the selected face covering but also its layer sequence and the texture orientation associated with the covering/material.

The XML vocabulary confirms that BAZIS distinguishes a designated front face and two numbered sides in its production specification. It does **not** by itself prove:
- whether `Сторона 1` corresponds to a particular local +Z/-Z normal;
- whether `Сторона 1` is equivalent to the boolean `true` or `false` in `AddPlastic`;
- whether `Сверху` / `Снизу` refer to the current panel local frame, assembly world frame, or a production-oriented view;
- whether the XML `ЛицеваяСторона` enum is a boolean assignment flag only or also implies a direction elsewhere in the record.

Therefore, store these XML values as source vocabulary and map them through a versioned profile only after controlled cross-export validation. Do not equate `Сторона 1`, `Сверху`, API boolean polarity, and ForgeCore `FaceA` without an explicit verified relation.

### XML as a differential oracle

For a single controlled BAZIS project, export both the native project and its official production XML. Compare:
1. panel identity and part code;
2. face-side assignment flag and numbered side;
3. face covering 1/2, material code/name, thickness and quantity;
4. top/bottom layer order;
5. texture orientation;
6. edge lists 1..4 versus contour-indexed edge-band records;
7. hole position, direction vector, diameter and depth;
8. groove dimensions and operation list.

The XML is an independent semantic cross-check, not a substitute for the native project: it may be a production-oriented projection and may omit object history, exact geometry, source locators or operation detail. Every comparison must record omissions rather than treating XML as a lossless export.
