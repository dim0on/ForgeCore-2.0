# ForgeCore 2.0 — BAZIS Mapping Profile Specification

**Status:** Draft  
**Version:** 0.2  
**Last updated:** 2026-12-20  
**Document class:** Architecture specification  
**Scope:** Versioned source-to-FDM mapping rules for BAZIS native data, Script API and production XML

## 1. Purpose

A BAZIS Mapping Profile is a versioned, evidence-backed description of how one exact BAZIS source environment and one import path map into ForgeCore's canonical domain model.

The profile is separate from the parser and from the CAD Import Contract:

- the **parser/adapter** discovers and decodes source structures;
- the **mapping profile** assigns only evidenced semantics to decoded source values;
- the **CAD Import Contract** defines the normalized import outcomes, provenance, diagnostics and publication gates;
- the **FDM** defines the target concepts and their invariants.

A parser recognizing a field does not prove its meaning. A profile must never convert a plausible field name, enum, boolean, child order or display convention into manufacturing semantics without sufficient evidence.

This document defines the profile contract. It does not claim that a complete BAZIS profile or production-ready BAZIS adapter currently exists.

## 2. Design principles

1. **Exact source identity:** rules are scoped to a specific application build, file/API/export path and relevant format revision.
2. **Independent vocabularies:** native B3D/FR3D records, Script API values and production XML remain distinct source vocabularies until cross-validation proves a relationship.
3. **Evidence before promotion:** observed structure is not automatically verified semantics.
4. **Fail closed:** unresolved or conflicting manufacturing meaning remains unknown and blocks dependent automation.
5. **No silent defaults:** missing values, unsupported values and absent fields are distinct from explicit source defaults.
6. **Loss awareness:** preserve raw values and source locators whenever possible, and report mapping loss.
7. **Reproducibility:** every rule points to fixtures, evidence and a profile revision.
8. **Source immutability:** mapping and operator corrections create ForgeCore-side revisions; they do not rewrite source data.
9. **Scoped claims:** support is declared per exact version, import path and capability subset, not for BAZIS as a whole.

## 3. Profile identity and compatibility key

Every profile MUST have an immutable identity and a compatibility key.

Required identity fields:

| Field | Meaning |
|---|---|
| `profile_id` | Stable namespaced identifier, e.g. `bazis.native.b3d.panel.v1` |
| `profile_revision` | Immutable revision of the mapping rules |
| `profile_schema_version` | Version of this profile document/schema |
| `source_vendor` | BAZIS |
| `source_product` | Exact BAZIS product/module where known |
| `source_build` | Exact application build/version; no family-only match |
| `source_format` | B3D, FR3D, Script API, production XML, or another explicit path |
| `format_revision` | Exact format/export revision when detectable |
| `api_revision` | Script API version/build where applicable |
| `exporter_revision` | XML/exporter version and settings where applicable |
| `adapter_id` / `adapter_version` | Decoder implementation identity |
| `tested_fixture_set` | Fixture corpus revision and exact fixture IDs |
| `evidence_manifest` | References to test logs, controlled observations and approved source fingerprints |
| `created_at` / `supersedes` | Profile lifecycle metadata |

The compatibility key is the tuple of source product/build, source path, format/API/export revision and any required module/version discriminator. Adapter version and profile revision are recorded for reproducibility but do not make an otherwise incompatible source version compatible.

A profile may declare a tested range only when every included build has passed the required fixtures or when a documented compatibility argument is supported by differential tests. A broad version label such as “2021+” is not sufficient evidence.

### 3.1 Profile resolution

Resolution order:

1. identify source product/build and import path;
2. identify native format/API/export revision;
3. query an exact compatible profile;
4. validate profile prerequisites and required evidence;
5. run profile-specific structural probes;
6. select the profile only if all mandatory compatibility predicates pass.

If no exact profile exists, import may continue in an inspection-only mode using raw/opaque preservation, where supported. It MUST NOT silently select the nearest version, a generic profile, or a profile for another export path.

An operator may explicitly accept a proposed fallback for non-manufacturing inspection. That acceptance MUST be recorded as a scoped compatibility override, must not mark the profile as verified, and must not unlock face-sensitive Nesting/CAM or NC release.

## 4. Independent source vocabularies

The profile registry MUST keep separate namespaces for at least:

- `bazis.b3d` / `bazis.fr3d`: native decoded record paths and raw values;
- `bazis.script_api`: API types, properties, method arguments and returned values;
- `bazis.production_xml`: XML element/attribute names and enumerations.

A mapping between two vocabularies is a separate, evidence-bearing relation. Similar names or matching values do not establish equivalence.

For example, the following are distinct source observations until validated:

- native `Plastics/Plastic` child records;
- Script API `TFurnPanel.Plastics` and `AddPlastic(material, sideBoolean)`;
- XML `ОблицовкаПласти1/2` and `ПорядокОблицовкиПласти.Сверху/Снизу`.

The profile may state that two observations correspond only when a controlled fixture demonstrates that correspondence for the profile's exact compatibility key.

## 5. Mapping rule model

A mapping profile is an ordered collection of atomic rules. Rules MUST be independently identifiable, reviewable, testable and disableable.

Each rule contains:

| Property | Required content |
|---|---|
| `rule_id` | Stable identifier within the profile |
| `source_namespace` | One source vocabulary from section 4 |
| `source_locator` | Exact record path, XML path, API member/argument or binary field locator |
| `source_type` | Raw type and decoding interpretation |
| `source_value_match` | Exact value, enum member, predicate or presence condition |
| `target_field` | FDM property/relation/feature to populate |
| `transform` | Explicit conversion or normalization operation |
| `source_frame` | Coordinate frame for geometric/vector values, if applicable |
| `target_frame` | FDM frame after transformation |
| `source_unit` / `target_unit` | Units and conversion policy, if applicable |
| `conditions` | Version, object type, module, context and prerequisite predicates |
| `evidence_status` | Status from section 6 |
| `evidence_refs` | Fixture IDs, test runs and supporting observations |
| `confidence_note` | Explanation of what is and is not established |
| `supported_builds` | Exact builds or explicitly tested compatibility range |
| `conflict_policy` | Required behavior when another rule or source disagrees |
| `missing_policy` | Behavior when the source value is absent |
| `loss_policy` | Raw preservation and fidelity-report behavior |
| `introduced_in` / `deprecated_in` | Profile revision lifecycle |

Rules MUST NOT depend on undocumented ordering or implicit global state. If a transform depends on panel orientation, parent assembly transform, export settings or another property, that dependency must be explicit in `conditions` and tested.

### 5.1 Transform vocabulary

Permitted transform classes include:

- identity/preserve raw;
- typed scalar conversion;
- unit conversion with explicit source unit;
- enum mapping with exhaustive value table;
- coordinate point/vector/frame transform;
- ordered collection mapping;
- relation mapping with validated source identity;
- geometry decoding with declared tolerance and parameterization;
- opaque preservation without semantic promotion.

A transform that cannot be described deterministically is not eligible for automatic execution. No transform may silently clamp, normalize, reorder, infer a missing unit or discard unknown enum values.

### 5.2 Rule evaluation and precedence

Rules are evaluated only after source compatibility and preconditions pass. Specificity does not resolve semantic conflicts automatically.

If multiple rules target the same semantic field:
- they may contribute separate values only when the target model defines a collection or relation;
- they may corroborate one another only when their evidence explicitly establishes the relationship;
- contradictory values produce a conflict diagnostic and prevent semantic promotion;
- rule ordering MUST NOT be used as a “last value wins” conflict strategy.

## 6. Evidence status and import outcome

Evidence quality and import outcome are separate dimensions.

### 6.1 Evidence status

| Status | Meaning | Automatic semantic promotion |
|---|---|---|
| `verified` | Controlled fixtures and independent checks establish the mapping for the exact compatibility key | Allowed within tested scope |
| `observed` | Structure/value was seen in a sample, but semantic interpretation is not fully proven | No, except non-semantic preservation |
| `inferred` | Interpretation is based on indirect evidence or a constrained hypothesis | No for manufacturing-critical fields |
| `opaque` | Raw payload can be retained but not interpreted | No |
| `unsupported` | The profile intentionally does not implement this mapping | No |
| `conflicting` | Evidence sources or rules disagree | No |
| `invalid` | Value violates declared source or target constraints | No |

A status change to `verified` requires a profile revision and a recorded evidence review. It MUST NOT be changed merely because a field parses consistently.

### 6.2 Import outcome

The adapter reports the CAD Import Contract outcome independently, e.g. `preserved_exact`, `mapped_semantics`, `opaque_preserved`, `unsupported`, `invalid` or `failed`. A rule can be `observed` while its raw source value is successfully `opaque_preserved`.

The profile MUST NOT overload one status field to represent both evidence quality and import success.

## 7. Face and side mapping

Physical side assignment is manufacturing-critical. The profile MUST preserve source vocabulary and raw evidence separately from the normalized `FaceA` / `FaceB` identity.

### 7.1 Independent source fields

The following source items MUST have independent rule definitions. None is a synonym for another by default:

| Source item | Current evidence boundary | Required profile behavior |
|---|---|---|
| XML `ЛицеваяСторона` (`Задана/Не задана`) | Assignment flag is documented; relation to numbered side and local normal requires fixtures | Preserve flag independently; do not derive side from it alone |
| XML `Сторона 1/Сторона 2/Не задана` | Numbered-side vocabulary is documented; mapping to FaceA/B/local normal is unverified | Preserve enum; promote only after controlled face-orientation fixtures |
| XML `ОблицовкаПласти1/2` | Two face-covering slots are documented | Preserve each slot independently; cross-map to native/API only after differential fixtures |
| XML `ПорядокОблицовкиПласти.Сверху/Снизу` | Ordered layer sequences are documented | Preserve each ordered sequence and its source label; do not assume top/bottom equals FaceA/B |
| Script API `AddPlastic(material, sideBoolean)` | Boolean argument exists; polarity and frame are unverified | Preserve argument and call provenance; no polarity mapping without BZ-F04 |
| Native `Plastics/Plastic` | Face-covering collection and material/thickness fields observed | Preserve collection order, raw fields and locators; side association remains unresolved until validated |
| Native `Cuts/Cut/Front` | Field observed; meaning and polarity unverified | Preserve raw value; do not assign operation access face without BZ-F06 and related frame tests |

The profile MAY contain a verified relation graph connecting these fields, but each edge in that graph must identify its fixture evidence, version scope and transform. An unverified relation must remain absent, not represented as a guessed default.

### 7.2 Face mapping result

A resolved face assignment must include:

- stable physical face identity (`FaceA` or `FaceB`);
- source field(s) and source locators;
- source-to-face relation rule and profile revision;
- panel-local face normal or equivalent validated orientation;
- parent/assembly transform chain needed to express world orientation;
- evidence status and fixture references.

If the source does not establish a stable physical side, target assignment is `unknown`. Do not choose a side from viewport orientation, object display color, child order, boolean polarity, field name, or “top” without a verified coordinate convention.

### 7.3 Face-sensitive eligibility

A panel may remain inspectable and geometrically usable when its face semantics are unresolved. However, operations whose validity depends on physical face, asymmetric finish, grain, texture or face access MUST remain blocked until the relevant semantics are verified or an explicit operator decision resolves them.

Operator decisions are stored as ForgeCore-side, revision-scoped mappings with actor/time/reason and source fingerprint. They do not upgrade the underlying source rule's evidence status.

## 8. Face covering stacks and texture

Each physical face may contain an ordered stack of covering layers. The profile must preserve the source collection and order without flattening it into one material.

For each layer, preserve where available:

- material identity and source catalog reference;
- raw material code/name;
- thickness and source unit;
- quantity/coverage and its source meaning;
- source collection index/locator;
- texture orientation enum and the frame in which it is defined;
- source order and any separate order metadata;
- mapping status and evidence.

FaceA and FaceB stacks are independent. If the source vocabulary is `Сверху/Снизу`, retain those labels until the mapping to physical faces is verified.

Texture orientation values such as horizontal/vertical are not a complete grain-direction vector. Preserve the enum and source frame. Generate a normalized vector only when the exact convention and transform are verified by fixtures. Do not infer grain from rendered appearance.

## 9. Edge banding mapping

Edge banding is a separate domain from face covering.

Native `Butts/Butt` observations include material, thickness, width and an `Elem` reference that, in tested samples, points to a straight contour-segment index. The index convention is not a universal guarantee.

The profile must preserve:
- raw Butt record and all decoded fields;
- `Elem` value and the source contour/segment collection revision;
- material/catalog reference and dimensions with units;
- additional raw flags/fields such as `Sign`, `Overhung`, `Allowance`, `Clip` where present;
- evidence scope and exact fixture references.

A rule may map `Elem` to an FDM edge only after the referenced contour indexing and orientation are verified for the exact source path/build. XML `СписокКромок1..4` remains a separate vocabulary. Its relation to native `Elem`, panel edge identity and local edge direction must be established through BZ-XML-06 before semantic promotion.

Missing edge-list data in XML is not proof that native edge data is absent.

## 10. Machining and holes

### 10.1 Cuts

Native `Cuts/Cut` observations include fields such as `Name`, `Sign`, `Elem`, `Thickness`, `Front`, `Params`, and `Contour/Trajectory` payloads. Their complete semantics, coordinate frames and geometry interpretation are not established by field discovery alone.

Until validated, preserve the complete raw record, source locator, blob bytes/encoding and decoded field values. In particular:
- `Front` remains opaque unless its polarity and physical meaning pass controlled opposite-face tests;
- `Contour` and `Trajectory` remain opaque unless geometry, units, frame, handedness and tolerance are established;
- `Elem` must not be interpreted as a durable FDM edge/feature identity without a validated relation;
- names and labels are not sufficient to classify a machining operation.

Promotion to a typed machining feature requires fixture evidence for geometry, dimensions/depth, coordinate frame, physical access face and entry/exit semantics as applicable. It must not automatically generate a CAM operation or toolpath.

### 10.2 Holes and drilling

The XML vocabulary includes hole position, direction vector, diameter and depth. These values provide a differential check, not an automatic guarantee of native/API equivalence.

A verified hole mapping must define:
- position and direction vector source frame;
- unit and handedness;
- panel-local and world transform composition;
- diameter/depth interpretation and through/blind semantics;
- entry face and exit face where actually available;
- correspondence to native/API feature identity.

Direction vector, entry face and exit face are distinct data. A direction vector alone must not be used to guess the physical face if the source frame or sign convention is unresolved.

## 11. Coordinate frames and units

Every geometric mapping rule must name its source and target frames. The profile registry must distinguish at least the frames encountered by the adapter:

- native panel-local frame;
- assembly/component frame;
- world/project frame;
- Script API object frame;
- production XML export frame;
- ForgeCore canonical part/document frames.

The profile must define origin, axis directions, handedness, units, transform composition order and reflection behavior for each verified frame relation.

Frame conversion must preserve physical face identity under rotations and parent transforms. Reflection/mirroring requires explicit handling because it can change handedness and directional semantics. A coordinate conversion must not silently swap FaceA/FaceB or invert an operation direction.

Unknown or contradictory units/frames may be preserved as source evidence, but dimensional manufacturing eligibility is blocked. No unit may be inferred solely from typical BAZIS practice or numeric magnitude.

## 12. Conflict, missing data and loss policies

The profile defines explicit behavior for the following cases:

| Condition | Required behavior |
|---|---|
| Field absent | Record absent/unavailable for this source path; do not synthesize a default |
| Explicit source “undefined” enum | Preserve as explicit undefined, distinct from absence |
| Unknown enum/value | Preserve raw value; mark unsupported/opaque and diagnose |
| Duplicate source fields | Preserve all locators; resolve only under a verified rule |
| Conflicting source paths | Mark conflict; block affected semantic promotion |
| Invalid numeric/geometric value | Preserve raw evidence if safe; mark invalid and block dependent use |
| Unsupported record | Preserve opaque payload where possible; report capability limitation |
| XML omission | Treat as unavailable in XML projection, not source absence |
| Profile mismatch | Do not apply rules; use inspection-only path or reject according to adapter policy |
| Operator override | Store a separate user mapping revision; preserve original source evidence and profile result |

Every diagnostic should include severity, rule ID, source locator, affected entity, profile ID/revision, raw value summary, failed predicate and downstream eligibility impact.

## 13. Provenance and revision invalidation

Every mapped value must retain provenance sufficient to answer:

- which source file fingerprint and source revision produced it;
- which source locator and raw value were read;
- which adapter build and mapping profile revision evaluated it;
- which rule and evidence fixtures justified the mapping;
- whether an operator override or manual correction was applied.

A change to source fingerprint, source build/path, adapter version, profile revision, rule status, source locator stability or relevant transform invalidates affected mapped values. Dependency-based invalidation should be selective, but the invalidation graph must be conservative where dependencies are unknown.

Downstream Nesting, CAM, simulation and NC artifacts must record the import/profile revision they depend on. If a face, edge, unit, frame or machining mapping changes, dependent placement/CAM/NC outputs become stale and require revalidation.

## 14. Profile authoring, review and release

Profile changes follow a controlled lifecycle:

1. draft rule from a documented source observation;
2. attach raw source locator and exact fixture;
3. implement or update a controlled fixture;
4. compare independent paths (native/API/XML) where available;
5. review semantic interpretation and frame assumptions;
6. set evidence status;
7. increment profile revision;
8. run regression fixtures for all previously supported builds;
9. publish immutable profile artifact and compatibility declaration.

A rule cannot become `verified` without reproducible test evidence. A profile revision must not mutate historical import records; old imports retain the exact profile revision used.

## 15. Verification requirements

The profile implementation and each supported profile must be checked against the existing fixture families:

- BZ-F01..BZ-F12: native/API face, cut, transform, edge and version behavior;
- BZ-XML-01..BZ-XML-09: XML side, covering, layer order, texture, edge and hole differential checks;
- CI-F01..CI-F09: normalized physical-face invariants.

The following additional profile-level fixtures are required:

| ID | Scenario | Required assertions |
|---|---|---|
| BZ-MP-01 | Exact profile selection | Exact build/path/revision selects only the matching profile |
| BZ-MP-02 | Unknown build | No nearest-version or generic profile is silently selected |
| BZ-MP-03 | Source-path separation | Native, Script API and XML rules remain isolated unless an evidenced relation exists |
| BZ-MP-04 | Rule provenance | Every promoted target value identifies rule, raw locator, profile revision and fixture evidence |
| BZ-MP-05 | Conflicting mappings | Conflicts are diagnosed; no last-rule-wins behavior |
| BZ-MP-06 | Missing versus undefined | Absent field and explicit undefined enum remain distinguishable |
| BZ-MP-07 | Unknown enum preservation | Unknown values survive as opaque evidence and are not coerced |
| BZ-MP-08 | Exact versus fallback | Fallback requires explicit acceptance and cannot unlock manufacturing eligibility |
| BZ-MP-09 | Profile revision invalidation | Rule/profile change invalidates dependent mapped values and downstream artifacts |
| BZ-MP-10 | Operator mapping revision | User correction is separate from source/profile data and is revision-scoped |
| BZ-MP-11 | Round-trip opaque preservation | Unmapped source payloads survive import/save/reload where container support allows |
| BZ-MP-12 | Frame and handedness | Verified transforms preserve face identity, vectors and directional machining semantics |
| BZ-MP-13 | Version regression | Every declared supported build reruns mandatory mapping fixtures |

A profile compatibility claim is limited to the exact fixture-tested capabilities. Passing profile-selection tests does not establish semantic correctness of individual mappings.

## 16. Relationship to the adapter and other specifications

- `CAD_IMPORT_CONTRACT.md` defines the import pipeline, outcome vocabulary, provenance and publication gates.
- `FDM_SPECIFICATION.md` defines target physical faces, face-layer stacks, edge attributes and operation semantics.
- `CAD_IMPORT_VERIFICATION_MATRIX.md` defines executable fixture scenarios.
- `BAZIS_FACE_SEMANTICS_RESEARCH.md` records current source evidence and unresolved questions.
- The BAZIS adapter decodes source data and executes only rules selected from a compatible mapping profile.

The adapter must not contain hidden version-specific semantic mappings outside the profile registry. Parser-level decoding tables may exist in code, but they must be versioned, tested and traceable to the profile's source schema.

## 17. Current evidence boundary and implementation sequence

At this specification revision, the following are research observations/documented vocabulary, not a released verified mapping set:

- native `Type=4002` panel record family;
- native `Plastics/Plastic` face-covering collection and observed material/thickness fields;
- Script API `TFurnPanel.Plastics` and `AddPlastic(material, sideBoolean)`;
- XML face assignment, numbered side, two covering slots, ordered top/bottom layers, texture orientation and edge-list vocabulary;
- native `Butts/Butt` edge metadata with sample-specific `Elem` contour-index references;
- native `Cuts/Cut/Front` and associated payload fields;
- XML hole position/direction/diameter/depth fields.

No general BAZIS version support is declared here. The next implementation sequence is:

1. define machine-readable profile schema and registry;
2. build exact version/path detection without semantic assumptions;
3. implement raw/opaque capture and source-locator preservation;
4. add fixture harness for native/API/XML differential projects;
5. establish the first verified mappings one capability at a time;
6. publish compatibility only after the relevant release gates pass.

No parser or profile implementation is implied by this document.

## 18. Machine-readable profile schema and registry

The normative machine-readable contract is [`schemas/bazis-mapping-profile.schema.json`](../../schemas/bazis-mapping-profile.schema.json), JSON Schema Draft 2020-12. The initial non-loadable example is [`profiles/bazis/template.native-b3d.profile.json`](../../profiles/bazis/template.native-b3d.profile.json). The example deliberately has no exact BAZIS build, no fixture assignment and no semantic rules; it is a template, not a supported profile.

### 18.1 Registry layout and identity

The initial repository layout is:

- `schemas/bazis-mapping-profile.schema.json`: normative profile schema;
- `profiles/bazis/<profile-id>.profile.json`: immutable profile revisions, one source compatibility path per profile;
- `profiles/bazis/README.md`: registry conventions and review/release process (to be added with the registry implementation).

A profile ID remains stable across revisions; `profile_revision` changes whenever rules, evidence status, compatibility, transforms or fixture scope changes. Published profile artifacts are immutable. A corrected profile is a new revision that supersedes the prior one.

### 18.2 Activation gates

A profile with `profile_status=active` is eligible for runtime selection only when it has an exact non-empty source build, at least one fixture ID, and a non-empty rule set. Every rule marked `verified` must reference evidence. Coordinate-transform rules must declare both source and target frames. These conditions are enforced by the JSON Schema where expressible and MUST also be checked by the registry loader.

The loader must additionally validate semantic invariants that JSON Schema cannot establish: source namespace/path compatibility, fixture existence and result, supported-build match, rule conflicts, transform parameter validity, and that each claimed capability has its required passing fixtures. Schema-valid does not mean evidence-valid.

### 18.3 Deterministic resolution

The registry query key is exact source vendor/product/build, import path, and detected format/API/export revision. Resolution must return exactly one active compatible profile or a typed failure: `unknown_source_build`, `unsupported_source_path`, `revision_mismatch`, `no_active_profile`, `ambiguous_profile`, or `profile_prerequisite_failed`. Zero or multiple matches never result in arbitrary selection.

The resolver must not use semantic version proximity, filename heuristics, locale, machine installation defaults or a user's most recently used profile as an implicit fallback. Any manually selected inspection-only compatibility override is stored outside the immutable profile and cannot elevate evidence or enable manufacturing release.

### 18.4 Capability-scoped activation

An active profile does not make every BAZIS field supported. Runtime capability is derived per rule/feature from evidence status and passing fixtures. A profile may decode a panel and preserve raw coverings while face identity remains unknown; in that state, geometry inspection can proceed but face-dependent Nesting/CAM operations remain gated. Registry selection and manufacturing eligibility are separate decisions.

### 18.5 Validation and publication

Every profile artifact must pass JSON Schema validation, registry semantic validation, exact-selection tests, fixture-reference integrity checks and regression tests before publication. CI must reject an active profile with placeholder build/revision values, missing fixture references, unreviewed verified rules, duplicate IDs or conflicting active compatibility keys. No production profile is published by this initial schema/template change.


## 19. Reference registry loader

The initial reference implementation is located at `tools/bazis_profile_registry/`:

- `loader.py` validates profile documents against the Draft 2020-12 schema and validates fixture references against `verification/fixtures/bazis-fixtures.catalog.json`;
- semantic checks verify namespace/path isolation, evidence-reference integrity, exact build scope, non-promoting behavior for every non-verified rule, duplicate selectors and active compatibility keys, and the presence of at least one verified capability before an active profile can be selected;
- active/deprecated profiles must reference catalogued fixtures with `passed` status; verified rules in active profiles must cite fixture-run evidence that points to passed catalog entries;
- the resolver compares the complete source identity tuple and returns a profile only when exactly one active profile matches;
- `tests/test_loader.py` exercises the fail-closed behavior;
- dependency bounds are recorded in `requirements.txt`.

The loader is deliberately a registry component, not a BAZIS decoder. It does not inspect a native project to discover its build or format revision; those values must be established by a separate source probe and passed to the resolver. It also does not execute coordinate transforms or apply mapping rules to source objects. Those are adapter/runtime responsibilities and require their own tested implementation.

The current registry contains only a template. Therefore the expected runtime result is rejection with `no_exact_active_profile`. This is a successful safety outcome, not a loader failure.

The fixture catalog is machine-readable and schema-validated. Its entries remain `unverified`; a fixture ID existing in the catalog is not proof of a PASS. The loader checks catalog membership and recorded status, but it does not independently execute fixtures or prove that a fixture run supports a claimed mapping. Only rules with `evidence_status=verified` may perform a semantic promotion transform; `observed`, `inferred`, `opaque`, `unsupported`, `conflicting` and `invalid` rules are restricted to raw/opaque preservation.

The registry loader additionally requires an exact non-empty product/module and the path-specific revision discriminator (format revision for native B3D/FR3D, API revision for Script API, exporter revision for production XML) before an active/deprecated profile can be accepted. Every fixture in an active/deprecated profile must match its source path, and fixture-run evidence cited by a verified rule must belong to that profile's declared fixture set. These are registry integrity gates, not semantic proof. The catalog still requires independently reviewed fixture-run records and capability-to-fixture coverage before any real profile can be activated. Passing the loader is necessary, never sufficient, evidence for manufacturing release.


## 20. Fixture evidence linkage and catalog promotion

A fixture's `passed` catalog status is a reviewed registry decision, not a result inferred from the existence of a fixture ID or from a successful local runner invocation.

The catalog schema requires at least one evidence reference for every fixture marked `passed`. For an active profile, each verified rule's `fixture_run` evidence must satisfy all of the following:

1. the referenced fixture exists and is marked `passed`;
2. the fixture belongs to the profile's exact fixture set and source path;
3. the profile evidence ID is explicitly listed in that fixture catalog entry's `evidence_refs`.

The fixture runner continues to emit run records without changing the catalog. A reviewer must independently inspect the fixture manifest, source fingerprint, adapter identity/version, observations, assertion results and limitations before recording evidence and promoting the catalog entry. This cross-reference is a consistency gate; it does not cryptographically attest to reviewer identity, prove parser correctness or turn a synthetic fixture into real-version compatibility evidence.

Public repository fixtures must not contain private production projects, source bytes or identifying production metadata. Where source material is confidential, preserve it outside the repository and use an approved, non-reversible evidence reference under the project's data-handling policy. A source hash alone is not proof of semantic correctness.

## 21. Mapping Profile Runtime v1

The reference runtime is a separate execution boundary from registry validation. Registry validation establishes that a profile is structurally and evidentially eligible for selection; runtime execution consumes adapter observations and applies only a deliberately limited subset of verified rules.

### 21.1 Runtime input gates

Before evaluating a rule, the runtime MUST:

- resolve the exact active profile against vendor, product, build, source path and path-specific revision;
- require observation schema version 1.0;
- require exact adapter ID and adapter version equality with the profile;
- validate the observation source SHA-256 and, when supplied by the caller, compare it with the independently fingerprinted source artifact;
- require a well-formed data.records array;
- match source locator, typed-value kind and declared source value exactly.

The runtime does not identify the BAZIS build from a native BZ85 container. Source identity remains an independently established intake prerequisite.

### 21.2 Executable transform subset

Runtime v1 may execute only identity, enum_map with an explicit value table, scalar_cast with a supported loss-checked target type, unit_conversion with an explicit numeric factor and optional offset, and raw/opaque preservation without semantic promotion.

Coordinate transforms, ordered collection semantics, geometry decoding and transforms requiring external context are unsupported and fail closed until separately reviewed and tested. The narrowly scoped relation transform described below is the only relationship operation in Runtime v1.

The source_type must match the adapter typed-value kind exactly. A missing source_value_match matches only an explicit typed none; it is not a wildcard. Locator matching is exact; runtime v1 does not interpret path expressions or search descendants.

### 21.3 Output and conflict behavior

Every promoted field carries its source locator, rule ID, profile ID/revision and evidence references. Results are grouped by source record locator; no global last-value-wins behavior is permitted. Conflicting writes to the same target field on one source record reject the mapping result.

Unverified rules are skipped with diagnostics. Missing source observations produce diagnostics and do not synthesize defaults. Unsupported transforms reject execution rather than silently degrading.

The runtime result is a mapping artifact, not a complete FDM document and not a manufacturing approval. Face-sensitive Nesting/CAM and NC release still require all downstream fidelity, geometry, material, setup and verification gates.

### 21.4 Implementation boundary

tools/bazis_profile_registry/runtime.py is the reference implementation. It does not parse BAZIS files, infer source identity, discover relationship types, infer ownership, transform geometry or authorize production use. Its supported transform set and limitations are emitted with every result.

## 22. Explicit relationship resolution

Runtime v1 supports one deliberately narrow relationship operation. A verified rule with transform kind `relation` MUST declare an exact `parameters.relation_type` and cardinality `one` or `many`. The runtime:

1. first matches the source record by the rule's exact locator, typed-value kind and source-value selector;
2. selects only relationship observations whose raw `relation_type` exactly equals the declared value;
3. verifies that every selected `target_locator` resolves to exactly one record in the same source-bound observation;
4. enforces cardinality; `one` rejects more than one target, while `many` preserves every edge;
5. emits target locators and raw edge values with rule/profile/evidence provenance, plus the zero-based source observation index. The index preserves raw relationship-array order; it is not automatically a semantic layer/order number.

No relationship type is discovered, renamed, inferred from parent/child position, or guessed from node names. Unmatched relationship types remain raw observations and do not produce semantic edges. Dangling targets, malformed edge records, duplicate/invalid record locators and cardinality violations reject the mapping result. The runtime does not deduplicate repeated source edges because multiplicity may carry source meaning.

The output relationship is a reference between source records, not proof of domain ownership. A resolved edge does not establish that a target is a panel, hole, fitting, edge band or machining feature. Those classifications require independent verified rules and fixtures.

Synthetic tests validate resolver mechanics only. Production BAZIS relationship semantics remain unverified until controlled native projects and independent exports establish each relation type for the exact source build.
