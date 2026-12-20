# ForgeCore 2.0 — CAD Import Verification Matrix

**Status:** Draft  
**Version:** 0.3  
**Last updated:** 2026-12-20  
**Document class:** Verification plan  
**Scope:** Shared import invariants and source-specific fixture coverage for BAZIS, Rhino 3DM, DXF and DWG

## 1. Purpose

This matrix turns the CAD Import Contract into executable acceptance scenarios. It is a fixture plan, not evidence that any adapter/version currently passes. Each result must identify the exact source file fingerprint, source application/version, adapter build, mapping profile and test-run environment.

Private production projects may be used for controlled local validation, but must not be copied into a public repository. Public fixtures should be synthetic, minimized or explicitly cleared for redistribution.

## 2. Result vocabulary

Each fixture/capability result is one of:
- **PASS** — expected behavior and fidelity assertions are satisfied;
- **LIMITED** — supported subset works, with declared and tested omissions;
- **FAIL** — behavior violates a required invariant;
- **UNSUPPORTED** — capability intentionally not implemented;
- **UNVERIFIED** — no adequate fixture/evidence;
- **INDETERMINATE** — source or numeric ambiguity prevents a defensible result.

A format/version is production-supported only for the capability subset whose mandatory fixtures pass. A parser opening a file is not a PASS for semantic preservation.

## 3. Shared import invariants

| ID | Scenario | Required assertions |
|---|---|---|
| CI-001 | Source immutability | Source bytes and fingerprint are unchanged by import; all derived conversions are separate artifacts. |
| CI-002 | Deterministic import | Same source fingerprint, adapter build and mapping profile produce equivalent canonical output and mapping report. |
| CI-003 | Unknown version | Version is reported as unknown/unverified; no unsupported parser path is silently selected. |
| CI-004 | Partial failure | Every discovered source object is accounted for as imported, opaque, skipped, invalid or failed; document status is partial/rejected as appropriate. |
| CI-005 | Source locator mapping | Every mapped FDM/CGM object links to a source locator; unstable locators declare revision-scoped/unknown stability. |
| CI-006 | Duplicate geometry | Geometrically identical but distinct source entities retain distinct source identities unless an explicit deduplication policy is selected. |
| CI-007 | Unit conversion | Length, area and derived values preserve physical meaning; conversion and source/target units are recorded. |
| CI-008 | Unknown units | Import may preserve source evidence, but dimensional manufacturing eligibility is blocked until units are resolved. |
| CI-009 | Transform composition | Nested transforms preserve order, origin, handedness, reflection and scale; singular transforms fail safely. |
| CI-010 | Analytic geometry | Lines, arcs, circles, ellipses and NURBS remain analytic where declared supported; no silent tessellation substitution. |
| CI-011 | Polyline bulge | Positive/negative bulges produce correct arc direction, sweep and endpoints within declared tolerance. |
| CI-012 | Composite contour | Member order/orientation is preserved; gaps and discontinuities are diagnosed, not silently closed. |
| CI-013 | Region topology | Outer loops, holes and islands are classified correctly; self-intersections and ambiguous containment block automatic nesting. |
| CI-014 | Annotation separation | Text, dimensions, centerlines, hatches and construction entities do not become machining geometry without an explicit rule. |
| CI-015 | Metadata mapping | Material/thickness/features map only through verified source fields or versioned inference rules; conflicts remain unresolved. |
| CI-016 | Opaque preservation | Unsupported/custom records remain traceable and recoverable where preservation is supported; they are not assigned invented semantics. |
| CI-017 | Re-import change | Changed source creates a new import revision; user-authored corrections are not silently overwritten. |
| CI-018 | Missing dependency | Missing linked file/xref is reported with affected objects and does not silently substitute stale content. |
| CI-019 | Malformed input | Truncated, malformed, cyclic or oversized input fails safely without corrupting existing documents. |
| CI-020 | Resource limits | File/entity/recursion/time/memory limits are enforced and recorded. |
| CI-021 | Fidelity report | Entity-level and document-level mapping outcomes, diagnostics and capability coverage are complete. |
| CI-022 | Transactional publish | Failed validation does not partially replace an existing project/document revision. |

## 4. BAZIS fixture families

BAZIS fixture status must be recorded independently for each exact project version and adapter path.

| ID | Fixture family | Required assertions |
|---|---|---|
| BZ-01 | Minimal project/container | Container/version detection, file inventory and source fingerprint. |
| BZ-02 | Single panel | Part identity, dimensions, thickness, material reference and manufacturing profile mapping where explicitly stored. |
| BZ-03 | Assembly with repeated components | Parent/child structure, repeated occurrences and transforms preserved. |
| BZ-04 | Non-rectangular panel | Analytic/profile geometry, holes and source-to-CGM traceability. |
| BZ-05 | Drilling/boring metadata | Feature fields and coordinate/frame semantics verified against a controlled known project. |
| BZ-06 | Edge/material metadata | Typed material/thickness/edge data distinguished from display labels. |
| BZ-07 | Unknown record types | Unknown records retained/diagnosed; no semantic assignment from numeric ID alone. |
| BZ-08 | Corrupt/truncated project | Safe failure and complete diagnostics. |
| BZ-09 | Version migration | Same logical project saved by two exact BAZIS versions; structural/semantic differences documented. |
| BZ-10 | Native versus neutral export | Compare geometry, part identity, hierarchy, materials and manufacturing metadata; report losses by domain. |

The historical BAZIS research corpus may inform fixture design, but undocumented record semantics remain unverified until controlled experiments establish them.

## 5. Rhino 3DM fixture families

| ID | Fixture family | Required assertions |
|---|---|---|
| RH-01 | Rhino 8/9 document header | Exact file/application version, units and document tolerances detected. |
| RH-02 | Mixed analytic curves | Line, arc, circle, ellipse, polyline and NURBS parameters preserved. |
| RH-03 | Brep and surfaces | Supported topology/geometry mapped; unsupported data retained opaquely with fidelity report. |
| RH-04 | Nested block instances | Definition/reference graph and composed transforms preserved without flattening identity. |
| RH-05 | Layers/groups/attributes | Hierarchy, visibility-independent object attributes, names and user text preserved. |
| RH-06 | Display/render meshes | Display mesh is not mistaken for exact manufacturing geometry. |
| RH-07 | Plugin user data | Unknown user data remains opaque/diagnosed; no destructive drop without reporting. |
| RH-08 | Invalid/open geometry | Open wires, invalid Breps and self-intersections correctly diagnosed for intended use. |

Rhino 8 and Rhino 9 are separate rows in the compatibility report, even when the same adapter implementation is used.

## 6. DXF fixture families

| ID | Fixture family | Required assertions |
|---|---|---|
| DX-01 | Version and units | Header version, INSUNITS and unitless/unknown cases handled explicitly. |
| DX-02 | Basic entities | LINE, ARC, CIRCLE, ELLIPSE geometry preserved analytically. |
| DX-03 | LWPOLYLINE bulges | Positive/negative bulge, closed flag, widths and vertex ordering handled. |
| DX-04 | Legacy/3D POLYLINE | Vertex sequence, flags and dimensionality preserved or explicitly unsupported. |
| DX-05 | SPLINE | Degree, knots, control points, weights and domain preserved where supported. |
| DX-06 | OCS and extrusion | Non-default extrusion direction and object coordinate system transformed correctly. |
| DX-07 | Nested BLOCK/INSERT | Base point, insertion point, scale, rotation, nested references and attributes preserved. |
| DX-08 | Model/paper space | Paper-space annotations are not mistaken for manufacturing geometry. |
| DX-09 | Annotation and hatch | TEXT, MTEXT, DIMENSION and HATCH classification follows explicit policy. |
| DX-10 | XREF/proxy | External dependency and unsupported proxy handling reported accurately. |

## 7. DWG fixture families

| ID | Fixture family | Required assertions |
|---|---|---|
| DW-01 | Version matrix | Exact DWG version detected and matched to the decoder's declared support. |
| DW-02 | Native decoder | Entity/metadata coverage compared with source application and reference export. |
| DW-03 | Conversion to DXF | Original DWG retained; converter/version/settings and conversion losses recorded. |
| DW-04 | Proxy/custom objects | Unsupported custom objects retained or explicitly reported; no silent disappearance. |
| DW-05 | Xrefs/blocks/units | Dependency graph, block transforms and unit semantics preserved through native read or conversion. |

DWG support cannot be declared based on DXF fixture results.

## 8. Compatibility record template

For each format/version/import path, record:

| Field | Example content |
|---|---|
| Format family | BAZIS / 3DM / DXF / DWG |
| Exact source version | Exact application/file version, not a family label |
| Import path | Native parser / vendor API / neutral conversion |
| Adapter build | Immutable build or commit identifier |
| Mapping profile | ID and version |
| Fixture corpus | Version and fixture IDs |
| Capability subset | Entity, geometry, metadata and hierarchy coverage |
| Result | PASS / LIMITED / FAIL / UNSUPPORTED / UNVERIFIED / INDETERMINATE |
| Known losses | Explicit domain-by-domain list |
| Runtime/license | SDK/runtime versions and distribution conditions |
| Evidence | Test logs, reference exports and approved sample fingerprints |

## 9. Release gates

1. **Parser gate:** format/version detection, source immutability, bounded resource use and safe failure pass.
2. **Geometry gate:** required analytic geometry, units, frames, topology and error bounds pass.
3. **Semantic gate:** part hierarchy, materials, thickness and manufacturing features are verified for the declared subset.
4. **Workflow gate:** only eligible parts proceed to Nesting/CAM; unresolved/partial imports remain blocked or quarantined.
5. **Compatibility gate:** exact version/path/capability claims are backed by fixture results and published in the compatibility matrix.

A release may pass a limited subset, but the subset and exclusions must be explicit. No universal format-support claim is permitted.

## 10. Data handling

Private customer/production projects and proprietary source files are not committed to the public repository. The public fixture corpus should use generated or cleared samples. Test reports may contain fingerprints and minimized structural summaries, but must not disclose confidential geometry, customer names, job identifiers or embedded personal data.

## 11. Face and side semantics fixtures

| ID | Scenario | Required assertions |
|---|---|---|
| CI-F01 | Asymmetric panel faces | Face A/B identities and different finish/material assignments are preserved. |
| CI-F02 | Source front/back vocabulary | Mapping is version/profile-specific; no global assumption that front equals Face A. |
| CI-F03 | Face-specific drilling | Drill/pocket/recess features retain physical access face and coordinate frame. |
| CI-F04 | Through-hole semantics | Entry/exit side is preserved where source provides it; unknown values remain unknown. |
| CI-F05 | Grain direction | Direction vector and its face/part frame survive transforms and unit normalization. |
| CI-F06 | Edge banding versus face finish | Edge attributes are not conflated with either face's laminate/finish. |
| CI-F07 | Neutral geometry export | Geometry may pass while lost face/manufacturing metadata is explicitly reported as lossy. |
| CI-F08 | Missing side assignment | Import remains inspectable but automatic face-sensitive manufacturing eligibility is blocked. |
| CI-F09 | Conflicting side metadata | Conflict is diagnosed; adapter does not pick a side based on display order or color. |

## 12. BAZIS face-semantics controlled fixtures

These fixtures are specifically intended to establish side mappings from evidence. They are test scenarios, not claims that current BAZIS import already passes them.

| ID | Scenario | Required assertions |
|---|---|---|
| BZ-F01 | Single-face covering | A covering created on one known physical face is retained with source locator, material and thickness; side mapping is not guessed. |
| BZ-F02 | Opposite-face covering | Same panel with covering on the opposite face proves whether source representation distinguishes the two sides. |
| BZ-F03 | Dual-face coverings | Different materials on both faces map independently; source layer/order metadata is retained. |
| BZ-F04 | Script API side boolean | Controlled `AddPlastic(material, false/true)` exports establish boolean polarity against UI-created reference panels; repeat for each supported BAZIS version. |
| BZ-F05 | XML face cross-check | B3D/API assignments compare with XML `ОблицовкаПласти1/2` and `ПорядокОблицовкиПласти`; unresolved correspondence remains unknown. |
| BZ-F06 | Cuts Front polarity | Matched machining features created from opposite physical faces establish the meaning and polarity of `Cuts/Cut/Front`; field name alone is not accepted as proof. |
| BZ-F07 | Cut geometry frame | `Contour` and `Trajectory` blobs are compared with API/reference exports to establish coordinate frame, handedness, units and operation geometry. |
| BZ-F08 | Panel assembly transform | Parent rotation/transform does not change physical face identity; local and world face normals transform consistently. |
| BZ-F09 | Through-feature direction | Entry face, exit face and through/depth semantics are recorded independently where the source exposes them. |
| BZ-F10 | Edge-versus-face separation | `Butts/Butt` remains edge metadata linked to contour elements; `Plastics/Plastic` remains face-covering metadata. No cross-domain inference is allowed. |
| BZ-F11 | Missing/ambiguous side | Missing or conflicting source-side evidence produces `unknown` plus diagnostics and blocks face-sensitive manufacturing eligibility. |
| BZ-F12 | Version/profile regression | Boolean polarity, `Front` semantics and XML mapping are revalidated per exact BAZIS version and mapping-profile revision. |

## 13. BAZIS XML differential fixtures

The official BAZIS XML specification exposes production vocabulary for numbered panel sides, face coverings, layer order, texture orientation, edge lists and drilling direction. These fixtures use XML as a semantic cross-check against the same controlled native project; they do not treat XML as a lossless replacement for B3D/FR3D.

| ID | Scenario | Required assertions |
|---|---|---|
| BZ-XML-01 | Designated face flag | `ЛицеваяСторона` values `Задана/Не задана` are preserved independently from the numbered side value. |
| BZ-XML-02 | Numbered face side | `Сторона 1/Сторона 2/Не задана` are retained as source vocabulary; no assumed mapping to FaceA/FaceB or API boolean. |
| BZ-XML-03 | Two face coverings | `ОблицовкаПласти1/2` material, thickness and quantity compare against native/API evidence. |
| BZ-XML-04 | Layer order | `ПорядокОблицовкиПласти.Сверху/Снизу` preserves ordered material layers and does not collapse them to one finish. |
| BZ-XML-05 | Texture orientation | `ОриентацияТекстуры` horizontal/vertical/undefined is retained with the correct material/face scope. |
| BZ-XML-06 | Edge lists | `СписокКромок1..4` are compared with native contour-indexed edge-band assignments; unresolved index convention remains diagnostic. |
| BZ-XML-07 | Hole direction | XML position, direction vector, diameter and depth are compared with native/API hole records in the same part coordinate frame. |
| BZ-XML-08 | XML projection loss | Fields absent from XML remain sourced from native data or explicitly unavailable; XML omission is not interpreted as source absence. |
| BZ-XML-09 | Cross-export consistency | Native project, Script API export and XML agree for all verified face/material assignments; conflicts block semantic promotion. |

## 14. BAZIS mapping-profile fixtures

These tests verify profile selection, rule governance and provenance independently from the semantic correctness of individual mappings. They are required in addition to BZ-F01..BZ-F12 and BZ-XML-01..09.

| ID | Scenario | Required assertions |
|---|---|---|
| BZ-MP-01 | Exact profile selection | Exact BAZIS build, source path and format/API/export revision select only a compatible profile. |
| BZ-MP-02 | Unknown build | Unknown build is reported; no nearest-version or generic profile is silently selected. |
| BZ-MP-03 | Source-path separation | Native, Script API and XML vocabularies remain isolated unless an evidenced relation exists. |
| BZ-MP-04 | Rule provenance | Every promoted target value identifies the raw locator, rule, profile revision and fixture evidence. |
| BZ-MP-05 | Conflicting mappings | Conflicting rules/source paths produce diagnostics; no last-rule-wins behavior occurs. |
| BZ-MP-06 | Missing versus undefined | An absent field and an explicit undefined enum remain distinguishable. |
| BZ-MP-07 | Unknown enum preservation | Unknown values survive as opaque evidence and are not coerced to a default. |
| BZ-MP-08 | Exact versus fallback | Fallback requires explicit acceptance, remains unverified and cannot unlock manufacturing eligibility. |
| BZ-MP-09 | Profile revision invalidation | Profile/rule changes invalidate dependent mapped values and downstream derived artifacts. |
| BZ-MP-10 | Operator mapping revision | Operator correction is separate from source/profile data and is revision-scoped with provenance. |
| BZ-MP-11 | Opaque round-trip | Unmapped payloads survive import/save/reload where container support allows. |
| BZ-MP-12 | Frame and handedness | Verified transforms preserve face identity, vectors and directional machining semantics. |
| BZ-MP-13 | Version regression | Every declared supported build reruns mandatory mapping fixtures before compatibility is retained. |

A PASS for profile selection does not imply a PASS for face, edge, hole or machining semantics. Each semantic capability remains gated by its own fixtures and evidence status.

## 15. BAZIS profile schema and registry validation

These fixtures validate the machine-readable profile contract and registry gates. They do not prove the semantic correctness of source mappings.

| ID | Scenario | Required assertions |
|---|---|---|
| BZ-MP-14 | Schema-valid template | The non-loadable template validates structurally but is rejected by runtime profile selection. |
| BZ-MP-15 | Active profile missing exact build | Schema validation fails; no active profile can use a null/placeholder source build. |
| BZ-MP-16 | Active profile without fixtures/rules | Activation is rejected when required fixture coverage or rule set is empty. |
| BZ-MP-17 | Verified rule without evidence | Schema/registry validation rejects a verified rule with no evidence references. |
| BZ-MP-18 | Coordinate transform without frames | A coordinate-transform rule without source and target frames is rejected. |
| BZ-MP-19 | Duplicate active compatibility key | Registry publication fails rather than selecting one profile by order. |
| BZ-MP-20 | Dangling fixture reference | Registry validation rejects fixture IDs absent from the declared fixture catalog. |
| BZ-MP-21 | Unsupported format/API revision | Profile selection returns a typed mismatch; no approximate revision fallback occurs. |
| BZ-MP-22 | Schema-valid but evidence-invalid | Registry semantic validation rejects a profile whose referenced fixtures fail or do not establish the claimed capability. |

CI must validate all committed profile JSON files against the normative Draft 2020-12 schema. A template is explicitly exempt from runtime activation, not from structural schema validation.


## 16. BAZIS profile loader implementation tests

These scenarios exercise the reference loader under `tools/bazis_profile_registry/`. They supplement the schema and registry design tests above.

| ID | Scenario | Required assertions |
|---|---|---|
| BZ-MP-23 | Exact source tuple | Product, build, path and relevant format/API/export revision must all match; a partial match is rejected. |
| BZ-MP-24 | Rule build scope | Every rule used by a profile declares the exact profile build in its supported-build list. |
| BZ-MP-25 | Non-promoting opaque rule | Observed, inferred, opaque, unsupported, conflicting or invalid evidence cannot use a semantic promotion transform. |
| BZ-MP-26 | Duplicate source selector | Two rules with the same source namespace, locator and source-value selector but different target/transform are rejected. |
| BZ-MP-27 | No active profile in template registry | The checked-in template validates structurally but resolution returns `no_exact_active_profile`. |

The reference loader tests currently cover exact match, no-nearby-version fallback, template exclusion, namespace/path isolation, dangling evidence, opaque-rule promotion, rule build scope and conflicting selectors. Fixture-catalog result verification and a full adapter execution test remain future work.

| BZ-MP-28 | Duplicate active compatibility key | Registry loading rejects two active profiles declaring the same exact source identity. |
| BZ-MP-29 | Inferred rule promotion | An inferred mapping is retained as raw/opaque evidence and cannot populate a manufacturing semantic field. |

| BZ-MP-30 | Fixture catalog integrity | Every profile fixture reference resolves to exactly one catalog entry; unknown and duplicate IDs are rejected. |
| BZ-MP-31 | Fixture result gate | Active/deprecated profiles require passed fixture results; verified rules require fixture-run evidence referencing passed catalog entries. |

## 17. BAZIS source probe tests

| ID | Scenario | Required assertions |
|---|---|---|
| BZ-SP-01 | Native extension hint | A `.b3d` extension produces only a native-B3D candidate; vendor/build/revision remain unresolved. |
| BZ-SP-02 | XML lexical root | XML root name is reported as a candidate without claiming well-formedness or BAZIS version. |
| BZ-SP-03 | Unknown extension | Unknown extensions remain unknown even if header bytes look suggestive. |
| BZ-SP-04 | Symlink source | Symlink paths are rejected. |
| BZ-SP-05 | Missing/unreadable source | A structured diagnostic is returned; no profile is selected. |
| BZ-SP-06 | File changes during probe | Changed size, mtime or inode during fingerprinting rejects the probe. |
| BZ-SP-07 | Deterministic fingerprint | Repeated probes of an unchanged file return identical SHA-256 and size. |
| BZ-SP-08 | Source immutability | Probe leaves source bytes and metadata unchanged. |

## 18. BAZIS fixture runner tests

| ID | Scenario | Required assertions |
|---|---|---|
| BZ-FR-01 | Matching adapter observations | All declared JSON Pointer assertions pass and source SHA-256/size are recorded. |
| BZ-FR-02 | Observation mismatch | Run is marked failed and preserves expected/actual values. |
| BZ-FR-03 | Unknown fixture ID | Runner rejects a manifest not present in the fixture catalog. |
| BZ-FR-04 | Missing observation path | Runner rejects unresolved JSON Pointer paths. |
| BZ-FR-05 | Source fingerprint mismatch | Optional expected SHA-256 mismatch rejects the run. |
| BZ-FR-06 | JSON Pointer escaping | Escaped slash and tilde tokens resolve according to RFC 6901. |
| BZ-FR-07 | Invalid manifest | Missing fields or invalid assertion structure reject the run. |
| BZ-FR-08 | Catalog status isolation | A successful assertion run does not mutate the fixture catalog or mark the fixture passed. |
| BZ-FR-09 | Evidence provenance | Run record includes fixture revision, adapter identity/version, source fingerprint and runner version. |

| BZ-FR-10 | Catalog schema validation | Runner rejects a fixture catalog that does not conform to the declared catalog schema. |
| BZ-FR-11 | Run-record schema validation | Every emitted run record conforms to the run-record schema, including UUID and timestamp formats. |

| BZ-FR-12 | Observation envelope schema | Adapter observations must conform to the declared envelope schema. |
| BZ-FR-13 | Adapter identity binding | Observation adapter ID/version must exactly match the fixture manifest. |
| BZ-FR-14 | Source fingerprint binding | Observation source SHA-256 must match the source independently fingerprinted by the runner. |

## 19. BAZIS structural snapshot builder

| ID | Scenario | Required result |
|---|---|---|
| BZ-IN-01 | Valid source-bound observation envelope | Produce schema-valid structural snapshot with source fingerprint and adapter provenance. |
| BZ-IN-02 | Observation/source hash mismatch | Reject before record snapshot publication. |
| BZ-IN-03 | Duplicate source record locator | Reject; do not merge or overwrite records. |
| BZ-IN-04 | Missing parent locator target | Reject dangling hierarchy reference. |
| BZ-IN-05 | Missing relationship target | Reject dangling source relationship. |
| BZ-IN-06 | Parent hierarchy cycle | Reject cyclic parent graph; ordinary non-parent relationships may remain cyclic. |
| BZ-IN-07 | Valid opaque byte-span reference | Verify bounds and SHA-256 against original source bytes; preserve locator/offset/length/hash. |
| BZ-IN-08 | Opaque payload hash mismatch | Reject the snapshot. |
| BZ-IN-09 | Opaque payload outside source bounds | Reject the snapshot. |
| BZ-IN-10 | Source mutation during snapshot | Detect changed fingerprint and reject publication. |
| BZ-IN-11 | Unresolved source identity | Keep identity unresolved and profile resolution not_attempted. |
| BZ-IN-12 | Face/finish/machining raw values | Preserve raw values without assigning FaceA/FaceB or FDM semantics. |
| BZ-IN-13 | Symlink/non-regular source | Reject unsafe source path. |

| BZ-IN-14 | Decoded structure schema | Record and opaque-payload observations conform to the dedicated structural observation schema before snapshot publication. |

## 20. BAZIS native BZ85 reader

| ID | Scenario | Required result |
|---|---|---|
| BZ-NR-01 | Valid observed BZ85 container | Decode Header and compressed Document into typed source-node trees. |
| BZ-NR-02 | Invalid signature | Reject as non-BZ85 input. |
| BZ-NR-03 | Unsupported fixed header bytes | Reject unsupported container variant. |
| BZ-NR-04 | Missing Header/Document marker | Reject malformed section layout. |
| BZ-NR-05 | Truncated node | Reject without out-of-bounds read. |
| BZ-NR-06 | Unknown value tag | Reject unknown structural encoding rather than guess. |
| BZ-NR-07 | Binary blob | Preserve exact blob bytes. |
| BZ-NR-08 | Invalid UTF-16 | Preserve raw UTF-16 bytes and diagnostic text separately. |
| BZ-NR-09 | Invalid string-table index | Reject invalid reference. |
| BZ-NR-10 | Non-zero trailing section bytes | Reject unexplained trailing data. |
| BZ-NR-11 | Embedded BZ85 section | Decode only when marker and ZLIB payload validate. |
| BZ-NR-12 | Resource limits | Enforce file, section, string, blob, node-count and recursion-depth limits. |
| BZ-NR-13 | Node offsets | Label offsets as decoded-section-relative; never expose them as original-file offsets. |

| BZ-NR-14 | Observation envelope bridge | `bazis-observe` emits schema-conforming raw records bound to the exact source SHA-256 and adapter version. |
| BZ-NR-15 | Container diagnostics preservation | Structural snapshot retains section sizes, marker offset and decoded node counts without treating section offsets as source-file offsets. |
| BZ-NR-16 | Raw binary value encoding | Blob and raw UTF-16 values are emitted as base64 with length/content hashes; no byte content is silently discarded. |

| BZ-IN-16 | One-command intake | Pipeline invokes native reader, validates observations and emits a structural snapshot in one controlled run. |
| BZ-IN-17 | Native reader non-zero exit | Pipeline rejects and retains bounded reader diagnostics; no snapshot is published. |
| BZ-IN-18 | Native reader timeout/invalid JSON | Pipeline rejects timeout or malformed reader output. |
| BZ-IN-19 | Source symlink path | Orchestrator must not resolve away the symlink before the snapshot builder's source-path safety check. |
| BZ-IN-20 | Output/source collision | Pipeline rejects an output path that would overwrite the source artifact. |

| BZ-IN-21 | Atomic snapshot publication | Output is fully serialized and flushed to a same-directory temporary file before atomic replacement; no partial JSON is published. |
| BZ-IN-22 | Temporary-file cleanup | Failed publication removes the temporary artifact and leaves the previous snapshot intact. |

| BZ-NR-17 | Compressed stream boundary | Native reader rejects bytes remaining after the completed ZLIB Document stream instead of silently ignoring trailing data. |


## 21. BAZIS Mapping Profile registry hardening

| ID | Scenario | Required result |
|---|---|---|
| BZ-MP-32 | Exact source product/module | Active/deprecated profile without an exact non-empty product/module is rejected. |
| BZ-MP-33 | Path-specific revision identity | Native B3D/FR3D requires exact format revision; Script API requires API revision; production XML requires exporter revision. Missing required revision blocks activation. |
| BZ-MP-34 | Fixture source-path isolation | Every fixture in an active/deprecated profile must belong to the same import path as the profile. Registry fixtures cannot be used as source-semantic evidence. |
| BZ-MP-35 | Rule evidence membership | Fixture-run evidence cited by a verified rule must reference a fixture included in that profile's fixture set. |


## 22. BAZIS fixture evidence linkage

| ID | Scenario | Required result |
|---|---|---|
| BZ-MP-36 | Passed fixture without evidence references | Catalog schema rejects a fixture marked `passed` when `evidence_refs` is empty. |
| BZ-MP-37 | Profile evidence not cited by fixture catalog | Active profile is rejected unless the corresponding passed fixture explicitly cites the same evidence ID in its catalog entry. |
| BZ-MP-38 | Evidence reference belongs to profile fixture set | Verified rule fixture-run evidence must reference a fixture included in the exact profile fixture set. |


## 23. BAZIS structural index

| ID | Scenario | Required result |
|---|---|---|
| BZ-IN-23 | Repeated decoded node shapes | Structural index groups by immediate parent node name, raw node name and typed-value kind, retaining every source locator and occurrence count; parent name is navigation context only. |
| BZ-IN-24 | Unknown node shape | Missing node name/value kind remains an explicit null bucket; no inferred object class is assigned. |
| BZ-IN-25 | Structural classification boundary | Every group remains `unclassified_source_structure` with semantic mapping `not_attempted`; no FDM entity or manufacturing meaning is emitted. |
| BZ-IN-26 | Deterministic structural index | Identical ordered observations produce an identical structural index. |

These checks validate a navigation aid over decoded observations. They do not establish BAZIS object classes, field semantics, record relationships, or manufacturing compatibility.


## 24. BAZIS Mapping Profile Runtime

| ID | Scenario | Required result |
|---|---|---|
| BZ-MP-39 | Exact source identity at runtime | Runtime rejects a source product/build/path/revision that does not exactly resolve to the selected active profile. |
| BZ-MP-40 | Adapter identity/version mismatch | Runtime rejects observations produced by an adapter ID or version different from the profile declaration. |
| BZ-MP-41 | Source fingerprint mismatch | Runtime rejects an observation whose source SHA-256 differs from the independently supplied source fingerprint. |
| BZ-MP-42 | Exact locator/type/value match | A verified rule applies only to the exact locator, typed-value kind and declared source value; no descendant or heuristic matching occurs. |
| BZ-MP-43 | Non-verified rule | Observed, inferred, opaque, unsupported, conflicting or invalid rules never promote FDM semantics. |
| BZ-MP-44 | Unsupported transform | Coordinate, ordered-collection and geometry transforms fail closed; only the separately specified explicit relation transform is supported. |
| BZ-MP-45 | Target-field conflict | Conflicting rules targeting the same field on one source record reject the mapping result; no last-value-wins behavior. |
| BZ-MP-46 | Provenance output | Every promoted field carries source locator, rule ID, profile ID/revision and evidence references. |
| BZ-MP-47 | Missing source observation | Runtime emits a diagnostic and does not synthesize a default value. |

Runtime tests exercise synthetic observations only. They do not establish BAZIS source semantics or production compatibility.


| BZ-MP-48 | Explicit relation type | Only edges whose raw relation_type exactly matches the verified rule parameter are emitted; no relationship type discovery or inference occurs. |
| BZ-MP-49 | Relationship target resolution | Every emitted target locator resolves to a unique record in the same source-bound observation; dangling targets reject mapping. |
| BZ-MP-50 | Relationship cardinality | A one-cardinality rule rejects multiple matching edges; many-cardinality preserves all matching edges and multiplicity. |
| BZ-MP-51 | Unknown relationship type | Unmapped raw relation types remain in source observations and do not become semantic relationships. |
| BZ-MP-52 | Relationship provenance | Every emitted edge carries source locator, target locator, raw edge value, rule/profile revision and evidence references. |
| BZ-MP-53 | Relationship is not ownership | A resolved edge does not classify the target or establish panel/feature ownership without independent verified rules. |
| BZ-MP-54 | Duplicate record locator | Runtime rejects duplicate or invalid locators before resolving any relationship. |

Relationship runtime tests use synthetic observations only. They validate deterministic mechanics, not BAZIS relationship semantics.


## 25. BAZIS-to-FDM assembly contract

| ID | Scenario | Required result |
|---|---|---|
| BZ-FDM-01 | Source binding mismatch | Assembler rejects snapshot/runtime results with different source SHA-256 values. |
| BZ-FDM-02 | Profile or adapter mismatch | Assembly plan cannot run against a different profile revision, adapter identity/version or source path. |
| BZ-FDM-03 | Implicit entity classification | Raw type IDs, node names, parent names, child order and display names cannot instantiate FDM entity types. |
| BZ-FDM-04 | Explicit entity binding | Only an exact, declared, evidence-backed entity binding creates an FDM entity. |
| BZ-FDM-05 | Property provenance | Every promoted property retains source locator, mapping rule, profile revision, evidence references and source hash. |
| BZ-FDM-06 | Structural parent is not containment | Decoded parent_locator does not create FDM containment unless a separate verified assembly rule explicitly declares it. |
| BZ-FDM-07 | Missing/null/empty distinction | Absent, null, empty string, empty collection and explicit default remain distinct. |
| BZ-FDM-08 | Property conflict | Conflicting values block the affected assembly unit; rule order cannot select a winner. |
| BZ-FDM-09 | Opaque geometry payload | Opaque contour/trajectory blobs remain source-linked and cannot become CGM geometry or CAM operations. |
| BZ-FDM-10 | Face and layer stack preservation | Ordered face-covering stacks and source-side vocabulary are preserved; unknown side is not mapped to FaceA/FaceB. |
| BZ-FDM-11 | Edge association | Edge-band references cannot attach to CGM topology without verified indexing, orientation and unique target resolution. |
| BZ-FDM-12 | Feature is not operation | A hole/slot/pocket observation does not create a validated Manufacturing Operation or toolpath. |
| BZ-FDM-13 | Partial assembly coverage | Partial results enumerate omitted, opaque, conflicted and invalid source records and cannot be marked complete. |
| BZ-FDM-14 | Atomicity | Failure leaves no partially published document that appears complete; prior valid revision remains intact. |
| BZ-FDM-15 | Eligibility separation | Inspection, geometry, nesting, CAM and NC-release eligibility are independent and capability-scoped. |
| BZ-FDM-16 | Revision invalidation | Changes to source/profile/plan/face/edge/geometry dependencies invalidate affected assembly and downstream revisions. |
| BZ-FDM-17 | Operator override provenance | Overrides record actor, time, reason, source fingerprint and prior/replacement values without upgrading mapping evidence. |
| BZ-FDM-18 | Definition versus occurrence | Reusable definitions and component occurrences remain distinct; no merge by matching display names. |

These are contract-level verification scenarios. They do not assert that a BAZIS-to-FDM assembler or production mapping is implemented.


### Additional assembly runtime gates

| ID | Scenario | Required result |
|---|---|---|
| BZ-FDM-19 | Snapshot source identity is declared or unresolved | Assembly rejects it; runtime identity alone cannot upgrade the snapshot's identity status. |
| BZ-FDM-20 | Snapshot vendor/product/build/format revision differs | Assembly rejects the source identity mismatch. |
| BZ-FDM-21 | Runtime relation type differs from assembly declaration | Assembly rejects the edge; it cannot relabel a relation by plan-side naming. |
| BZ-FDM-22 | Relationship provenance contains empty or malformed evidence references | Assembly rejects the edge. |
| BZ-FDM-23 | Relationship endpoint entity type is not allowed | Assembly rejects the relation even when the target locator exists. |

These cases validate planner integrity only. They do not establish any real BAZIS relation type or source identity.

| BZ-FDM-24 | Relationship source order | Runtime and planner preserve the original zero-based relationship observation index; no layer-order semantics are inferred from it. |

| BZ-FDM-25 | Source coverage accounting | Planner reports source records without mapped runtime output and runtime records without explicit entity bindings. |
| BZ-FDM-26 | Runtime record not present in snapshot | Planner rejects the runtime result because its source locator is not present in the source-bound snapshot. |
| BZ-FDM-27 | Unmapped runtime relationship field | Planner reports the field and edge count as unbound; it does not silently discard the coverage gap. |


## 26. BAZIS .f3d BZ85/tree subfamily compatibility and payload gates

| ID | Scenario | Required result |
|---|---|---|
| F3D-C01 | Minimal valid .f3d | Dedicated adapter emits a deterministic source-bound structural snapshot; no B3D/FR3D semantic profile is selected. |
| F3D-C02 | Independent .f3d revision | Source revision differences are explicit; no broad compatibility range is inferred from two samples. |
| F3D-C03 | Header/Document boundary | Section boundaries are validated and do not overlap or truncate source bytes. |
| F3D-C04 | Compressed stream boundary | Truncated or trailing ZLIB data is rejected; no partial snapshot is published. |
| F3D-C05 | Typed-value coverage | Every observed value tag is preserved losslessly or rejected with an explicit diagnostic. |
| F3D-C06 | Invalid string reference/UTF-16 | Invalid references reject; raw invalid UTF-16 bytes remain preserved when structurally bounded. |
| F3D-C07 | Unknown node/value | Unknown structure remains raw and unclassified; no FDM entity or semantic field is inferred. |
| F3D-C08 | Geometry payload inventory | TriData/Edges/Contour payloads retain exact source locator, byte length and content hash; no geometry interpretation is claimed. |
| F3D-C09 | Malformed geometry payload | Payload-specific decoder rejects invalid lengths, indices, counts and resource exhaustion. |
| F3D-C10 | Transform variants | Transform order, units, coordinate frame and handedness are validated against controlled reference cases. |
| F3D-C11 | Material/thickness association | Units and object association are verified; missing/conflicting values block semantic promotion. |
| F3D-C12 | FurnList references | Only explicit validated references resolve; unresolved resource IDs and blobs remain opaque. |
| F3D-C13 | Duplicate/reordered objects | Stable identity does not depend on child order or display name alone. |
| F3D-C14 | Reference geometry comparison | Decoded geometry matches an independently exported/measured reference within declared tolerance and representation limits. |
| F3D-C15 | Resource limits | File, section, blob, node and recursion limits are enforced without partial publication. |

These cases are planned gates, not completed tests. The two research samples establish only that the existing low-level BZ85 algorithm parsed their container sections; they do not establish geometry or semantic compatibility. They apply only to the observed BZ85/tree candidate and do not cover the separate BZ80/XML candidate.


## 27. BAZIS .f3d BZ80/ZLIB/XML variant gates

| ID | Scenario | Required result |
|---|---|---|
| F3D-BZ80-01 | BZ80 signature dispatch | Select only the BZ80/XML candidate reader; never route to the BZ85 Header/Document parser. |
| F3D-BZ80-02 | ZLIB stream boundary | Require a complete stream and reject trailing bytes. |
| F3D-BZ80-03 | Truncated/corrupt ZLIB | Reject with a bounded diagnostic; publish no partial observation. |
| F3D-BZ80-04 | XML BOM, encoding and root | Decode only supported encoding and validate the Document root. |
| F3D-BZ80-05 | XML malformed/oversized input | Reject malformed XML and enforce decompressed-size and parser resource limits. |
| F3D-BZ80-06 | Version fields | Preserve major/minor values; do not infer a BAZIS build or compatibility range from them alone. |
| F3D-BZ80-07 | Article rotation list | Preserve source order and IDs; do not infer ownership or rotation semantics. |
| F3D-BZ80-08 | FurnList hole records | Preserve position, direction vector, radius, depth and raw drill mode with source locators. |
| F3D-BZ80-09 | Model hole differential | Compare Model/Hole and FurnList/Holes values; do not create an explicit relationship from coordinate equality alone. |
| F3D-BZ80-10 | Model transforms | Preserve all transform components and establish order, units, frame and handedness using controlled variants. |
| F3D-BZ80-11 | Contour primitives | Preserve L/A/C fields and sequence; validate closure, direction and geometry against an independent reference. |
| F3D-BZ80-12 | Nested Boolean objects | Preserve nesting and order; do not evaluate or flatten Boolean geometry without a validated rule. |
| F3D-BZ80-13 | TriData payload | Preserve exact bounded bytes, length and hash; keep opaque until a payload-specific decoder is independently verified. |
| F3D-BZ80-14 | Missing/unknown fields | Preserve unknown fields and distinguish absent, empty and explicit values. |
| F3D-BZ80-15 | Cross-variant isolation | BZ80/XML fixtures and BZ85/tree fixtures use distinct adapter identities, schemas where necessary and compatibility profiles. |

These cases are planned gates, not completed tests. The single supplied sample establishes a distinct BZ80/XML candidate and sample-specific structure only; it does not establish a general .f3d schema, geometry decoder or hardware semantic compatibility.


## 28. Hardware Library domain and installation semantics

| ID | Scenario | Required result |
|---|---|---|
| HWL-01 | Definition versus occurrence | Library definition remains unchanged when an occurrence is placed or edited. |
| HWL-02 | Source identity collision | Same display name/SKU from different source namespaces is not merged without an explicit identity rule. |
| HWL-03 | Revision pinning | Occurrence references exact definition/variant revisions. |
| HWL-04 | Variant compatibility | Incompatible parameter ranges or mounting sets are rejected/diagnosed. |
| HWL-05 | Unit ambiguity | Unknown units block dimensional fit and manufacturing use. |
| HWL-06 | Frame ambiguity | Unknown coordinate frame blocks transform-dependent mounting checks. |
| HWL-07 | Transform order | Non-commuting transform fixtures verify declared composition order. |
| HWL-08 | Physical face mapping | Unknown source side cannot map to FaceA/FaceB or authorize face-sensitive machining. |
| HWL-09 | Hole requirement versus operation | Importing a hole requirement never creates a CAM operation by itself. |
| HWL-10 | Hole semantics | Diameter/radius, depth, through/blind and direction conventions require explicit validated mappings. |
| HWL-11 | Pattern relationships | Feature grouping uses explicit source relationships or verified rules, not proximity alone. |
| HWL-12 | Geometry purpose | Display mesh cannot substitute for manufacturing geometry. |
| HWL-13 | Opaque payload | Unknown geometry payload remains source-linked and cannot enter geometry/CAM services. |
| HWL-14 | Kinematic uncertainty | Angle/rotation-like values do not create joints or motion ranges without verified mapping. |
| HWL-15 | Clearance dependency | Collision result invalidates when geometry, transform, configuration or tolerance changes. |
| HWL-16 | Host association | Geometric coincidence alone does not establish a hardware-to-component relation. |
| HWL-17 | Multi-component installation | Relation cardinality is explicit and supports verified multi-host installations. |
| HWL-18 | Provenance completeness | Every promoted field has exact source, adapter, profile/rule and evidence provenance. |
| HWL-19 | Unknown source fields | Unknown fields survive in opaque extensions and do not break known-field import. |
| HWL-20 | Resource security | External paths and embedded scripts are not executed or resolved implicitly. |
| HWL-21 | Atomic import | Failed import does not publish a partial library revision. |
| HWL-22 | Revision invalidation | Definition, requirement, geometry or occurrence changes invalidate dependent checks. |
| HWL-23 | Manufacturing eligibility | Ambiguous mounting requirements cannot produce machine-ready output. |
| HWL-24 | Source adapter isolation | BZ80/XML, BZ85/tree and Fasteners.config retain distinct adapter identity and compatibility gates. |

These are domain-contract acceptance requirements. They are not completed tests, implemented importers, or evidence that the inspected BAZIS sample is semantically compatible.
