# ForgeCore 2.0 — CAD Import Contract

**Status:** Draft  
**Version:** 0.2  
**Last updated:** 2026-12-20  
**Document class:** Architecture specification  
**Scope:** Import boundary, source fidelity, normalization, diagnostics, adapter responsibilities

## 1. Purpose

This document defines the contract between external CAD/exchange sources and the ForgeCore Data Model (FDM). It establishes how source projects become normalized ForgeCore documents without making BAZIS, Rhino, DXF, or DWG object models the native domain schema.

The contract is deliberately independent of a particular parser, SDK, programming language, process topology, or persistence format. It defines observable behavior and data obligations, not implementation technology.

This specification is subordinate to `MASTER_PLAN.md` and `FDM_SPECIFICATION.md`. The Canonical Geometry Model (CGM) and manufacturing-part contracts define the meaning of normalized geometry and production entities.

Normative terms **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, and **MAY** have their ordinary requirements meaning.

## 2. Goals

A conforming import pipeline MUST:

1. Accept a source through a format-specific adapter.
2. Preserve the original source artifact unchanged.
3. Produce a normalized, typed import result independent of the source application's object model.
4. Preserve source identity, hierarchy, attributes, units, coordinate systems, and provenance where available.
5. Distinguish verified facts from observed, inferred, unsupported, ambiguous, and invalid data.
6. Report every material loss, conversion, approximation, or unresolved reference.
7. Support partial import without pretending the result is complete.
8. Permit re-import and comparison without relying on filenames or display names as identity.
9. Keep source-specific parsing and version handling outside downstream Nesting and CAM modules.

## 3. Non-goals

This contract does not:
- guarantee that every source format/version is fully supported;
- define a universal CAD feature-history translator;
- reconstruct missing design intent from tessellation or flattened exchange geometry;
- prescribe a geometry kernel or a specific file parser;
- define interactive CAD editing or round-trip export;
- infer manufacturing operations solely from layer names, object names, colors, or visual appearance;
- authorize NC generation from an import result.

Import is a controlled interpretation boundary, not a promise of lossless semantic translation.

## 4. Pipeline and responsibility boundaries

The logical pipeline is:

`Source Artifact → Detection → Adapter Parse → Source Graph → Normalization → Geometry Validation → FDM Import Package → Consumer Validation`

### 4.1 Source artifact

The source artifact is the exact byte sequence supplied for import, including a multi-file project and its dependencies where the format requires them.

The import session MUST record:
- source artifact identifier and content hash;
- original filename(s) as supplied, without using them as identity;
- detected format and declared/observed version;
- import timestamp and adapter identity/version;
- dependency inventory and resolution status;
- source file size and any integrity/read errors.

The original artifact MUST NOT be modified in place. If a format requires temporary conversion or extraction, that output is a derived artifact with its own provenance.

### 4.2 Format adapter

An adapter owns:
- file/container parsing;
- source-version detection;
- source object enumeration;
- extraction of source attributes and relationships;
- extraction or conversion of source geometry;
- preservation of uninterpreted source payloads;
- source-specific diagnostics.

An adapter MUST NOT:
- make Nesting placement decisions;
- generate CAM operations;
- choose machine-specific feeds, speeds, or postprocessor behavior;
- silently repair invalid geometry;
- silently map unknown source object types to a semantically different FDM entity.

### 4.3 Normalization layer

Normalization maps source objects to FDM and CGM concepts. It owns:
- stable import-session identity and source-to-native mapping;
- unit and coordinate-frame normalization;
- type mapping with explicit confidence;
- hierarchy and relation mapping;
- canonical geometry references;
- diagnostic aggregation;
- unsupported/opaque payload retention.

Normalization MUST be deterministic for the same source, adapter version, and declared import options, except where a documented nondeterministic dependency exists.

### 4.4 Downstream consumers

Nesting, CAM, labeling, and production planning consume normalized contracts only. They MUST NOT parse BAZIS/Rhino/DXF/DWG source records directly.

Consumers MUST check validity and confidence requirements for the operation they intend to perform. A partially imported document may be useful for visualization but not eligible for production.

## 5. Import result envelope

Every import attempt MUST produce an Import Result, including failed and partial attempts.

The logical envelope contains:

| Field | Requirement |
|---|---|
| `import_id` | Unique identity for this import attempt |
| `source_artifacts[]` | Original artifact references, hashes, names, detected format/version |
| `adapter` | Adapter ID, version, capabilities and configuration snapshot |
| `target_document_id` | FDM document identity when a document was created |
| `source_to_native_map[]` | Source object locator to native entity/geometry mapping |
| `status` | `success`, `partial`, `failed`, or `cancelled` |
| `diagnostics[]` | Structured warnings, errors, losses and unresolved dependencies |
| `coverage` | Counts of discovered, imported, skipped, opaque and invalid objects |
| `fidelity` | Per-domain fidelity status, not a single unsupported global score |
| `options` | Explicit import options and defaults used |
| `provenance` | Timestamp, source hashes, adapter build and transformation lineage |

A failed import MUST still report the failure stage and any diagnostics collected before failure. A partial import MUST identify exactly which source objects were omitted, retained opaque, or converted with reduced fidelity.

## 6. Source object identity and mapping

A source locator is an adapter-defined address for an object in its original artifact. It is not assumed to be globally stable or reusable across revisions.

The source-to-native map SHOULD include:
- source artifact ID/hash;
- source object locator;
- source type identifier/name;
- source parent locator;
- native Entity ID and/or Geometry Resource ID;
- mapping status and confidence;
- transformation activity and diagnostics.

Rules:

1. Native FDM IDs MUST follow FDM identity rules; source IDs MUST NOT be copied into native IDs unless a separately approved identity policy explicitly allows it.
2. Source locators MUST be preserved as provenance.
3. Display names, layer names, object order, and file paths MUST NOT be used as sole identity keys.
4. If a source object has no stable identifier, the adapter MUST use a documented locator strategy and mark its stability limitations.
5. If mapping across source revisions is ambiguous, the importer MUST report ambiguity rather than bind to a merely similar object.
6. Duplicate or conflicting source identifiers MUST be diagnosed.

## 7. Format and version capability model

Support MUST be declared per format family, version range, and capability. A single label such as “supports BAZIS” or “supports DXF” is insufficient.

Each adapter release MUST publish a capability manifest with at least:
- format family and recognized version signatures;
- tested version/build identifiers;
- supported object/entity families;
- supported geometry classes;
- supported units and coordinate systems;
- supported attributes, hierarchy, materials and manufacturing metadata;
- known unsupported or lossy constructs;
- fixture/test corpus version;
- adapter version and regression status.

### 7.1 Initial source priorities

The initial priority order is:
1. BAZIS projects, especially versions 2021/2022; newer releases through 2026 are candidates for detection and compatibility testing, not assumed supported.
2. Rhino 8/9.
3. DXF and DWG as exchange sources, with capability declared by version and entity class.

No version is considered production-supported solely because a file opens or basic geometry is visible.

### 7.2 Capability states

For each source capability, use one of:
- `tested_supported`: controlled fixtures pass the declared acceptance tests;
- `tested_limited`: supported only for a documented subset;
- `detected_unverified`: version/signature recognized but fixtures are insufficient;
- `unsupported`: explicitly not implemented;
- `unknown`: no reliable detection or evidence.

A capability manifest MUST distinguish “can parse” from “preserves semantics” and “eligible for manufacturing”.

## 8. Normalized domain mapping

Adapters map source content into FDM entities and CGM resources. The following mapping principles are mandatory:

- Part definitions and component occurrences remain distinct.
- Assembly hierarchy is preserved where the source exposes it.
- A source block/instance/reference is not flattened without recording the loss of occurrence semantics.
- Materials, thickness, grain/direction, edge banding, drilling/boring attributes, and part identifiers are typed values or typed relations when their semantics are established.
- Layer, color, name, and arbitrary user properties remain source attributes unless a verified mapping exists.
- A manufacturing feature is not inferred solely from geometry; geometry-derived candidates are explicitly marked as inferred.
- Source coordinate frames and transforms are preserved, even when geometry is additionally normalized into a canonical frame.
- Units are explicit at every boundary; unitless physical dimensions are invalid.

Unknown source properties SHOULD be retained in a namespaced source payload or opaque extension. They MUST NOT be silently discarded if the adapter can preserve them safely.

## 9. Geometry import and fidelity

Geometry conversion is governed by the Canonical Geometry Model specification.

An adapter MUST identify, where available:
- geometry representation type (analytic, NURBS, mesh, polyline, proxy, opaque);
- source units and frame;
- transformation chain;
- geometric tolerance and approximation settings;
- closure, planarity, self-intersection and validity status for manufacturing contours;
- whether the geometry is exact, converted, tessellated, approximated, or incomplete.

A tessellated preview MUST NOT be substituted for exact manufacturing geometry without an explicit approximation status and declared tolerance.

Geometry repair is a separate transformation activity. If repair is offered, the importer MUST preserve the pre-repair representation or source reference, record the repair operation, and report changed geometry and tolerance. No automatic repair may be presented as source-exact geometry.

## 10. Coordinate systems and units

Every imported geometric object MUST be traceable to:
- source coordinate frame;
- source-to-document transform;
- normalized document frame;
- source unit and normalized unit;
- handedness and axis convention when known;
- transform composition and precision/tolerance.

The normalized internal length unit is a project-level decision to be finalized by an ADR. Until then, every quantity MUST carry an explicit unit and conversion metadata; implementations MUST NOT assume millimetres merely because a particular machine commonly uses them.

Transforms MUST be explicit and composable. Non-uniform scale, reflection, shear, and singular transforms MUST be detected. If a transform cannot be represented safely by a downstream geometry type, the importer MUST reject that conversion or preserve the source object as opaque with diagnostics.

## 11. Diagnostics and fidelity states

Diagnostics MUST be structured and machine-readable, with:
- stable diagnostic code;
- severity (`info`, `warning`, `error`, `fatal`);
- affected source locator and native entity/resource where applicable;
- stage and adapter identity;
- human-readable explanation;
- remediation or limitation description where known.

Each imported item MUST carry a fidelity/interpretation state:
- `verified`: semantics established by documentation and/or controlled fixtures;
- `observed`: present in a sample but semantics not fully established;
- `inferred`: inferred from context or geometry;
- `opaque`: retained without semantic interpretation;
- `invalid`: malformed, contradictory, or unusable for the declared purpose.

These states are not interchangeable with import status. A successful parse can contain opaque or invalid objects.

## 12. Re-import and change detection

Re-import MUST be a new import activity with new source hashes and adapter metadata. It MUST NOT overwrite the original source artifact.

A future comparison service SHOULD classify source-to-native changes as:
- unchanged;
- source geometry changed;
- source attributes changed;
- source hierarchy/relations changed;
- object added or removed;
- mapping ambiguous;
- unsupported change.

Automatic merge of changed source data into an edited native document is out of scope until conflict semantics are specified. The system MUST NOT silently overwrite user-authored native changes during re-import.

## 13. Manufacturing eligibility gate

Import success is not manufacturing approval.

Before a part can enter Nesting or CAM, the consuming workflow MUST verify at minimum:
- required part identity and production attributes are present;
- material and thickness are known and compatible with the job;
- geometry is valid for the intended operation;
- coordinate frame and units are resolved;
- no unresolved critical diagnostic affects the operation;
- approximation and inference levels satisfy the operation's declared policy.

Eligibility is operation-specific. A part may be eligible for visual review or nesting but not for drilling if hole semantics or face orientation are uncertain.

## 14. Security and robustness

Adapters MUST treat source files as untrusted input:
- enforce configurable resource and size limits;
- avoid executing embedded scripts/macros;
- validate archive paths and external references;
- guard against malformed records, recursion, oversized allocations and decompression bombs;
- isolate native parser crashes where practical;
- return diagnostics instead of corrupting the host document;
- avoid leaking absolute local paths or embedded sensitive metadata into public logs.

## 15. Acceptance criteria

The contract is ready for implementation only when fixtures demonstrate:
1. Source artifact remains byte-identical after import.
2. Format/version detection is deterministic and reports unknown versions.
3. Source object locators map to native IDs with provenance.
4. Partial imports enumerate all skipped/opaque/invalid objects.
5. Units and transforms are preserved and validated.
6. Unknown properties survive where representable.
7. Geometry approximation and repair are explicit and traceable.
8. Manufacturing eligibility rejects unresolved critical conditions.
9. Re-import does not overwrite native edits or source artifacts.
10. Adapter capability manifests match tested fixtures.

## 16. Open decisions

The following require evidence and/or dedicated ADRs:
- canonical internal length unit and angular unit;
- exact source identity strategy for BAZIS versions and Rhino object references;
- BAZIS project dependency/package handling;
- supported DXF/DWG version and entity-class matrix;
- Rhino document/plugin metadata extraction boundaries;
- whether import adapters run in-process or isolated workers;
- geometry-kernel choice and supported exact-geometry interchange;
- merge/conflict policy for re-import;
- stable diagnostic code registry;
- whether source artifact storage is embedded, linked, or content-addressed.

These decisions MUST NOT be guessed in parser code.

## 17. Adapter-specific preservation requirements

### 17.1 BAZIS project families

BAZIS support is version- and project-structure-specific. The adapter capability manifest must distinguish container/package decoding, record/object parsing, geometry interpretation, material/part metadata extraction and manufacturing-data interpretation as separate capabilities.

For BAZIS 2021/2022 and candidate newer releases through 2026:
- record exact application/project version and any exporter/API build used;
- preserve unknown records and source locators where feasible;
- do not infer undocumented record semantics from numeric IDs, adjacency or recurring byte patterns alone;
- separate a successfully decoded field from a semantically verified field;
- retain raw/opaque representations for records whose meaning is unresolved;
- treat native project parsing and neutral geometry export as different import paths with different fidelity reports.

A vendor API/exporter route must record export settings and known omissions. A neutral export may provide geometry fallback, but cannot claim to preserve native assembly, material catalog, drilling or CAM semantics unless each has fixture evidence.

### 17.2 Rhino 3DM

Rhino 8 and Rhino 9 must be separate tested compatibility targets. Preserve object identifiers where available, object attributes, layer hierarchy, groups, instance definitions and references, transforms, document units/tolerances, user text and supported geometry classes.

Do not flatten block instances without retaining instance identity and transform. Render/display meshes are not exact NURBS or B-rep geometry. Plugin-specific user data and history may be retained opaquely when it cannot be interpreted. RhinoCommon or another vendor runtime remains adapter-internal and its version/deployment/license requirements must be recorded.

### 17.3 DXF

At minimum, the fixture suite must cover LINE, ARC, CIRCLE, ELLIPSE, LWPOLYLINE including bulge arcs, POLYLINE/3D POLYLINE, SPLINE, INSERT/BLOCK, HATCH, TEXT/MTEXT, DIMENSION, XREF and proxy/unknown entities.

The adapter must preserve entity handles, layers, model/paper space distinction, header units, OCS/extrusion direction, block insertion transforms and nested block structure. It must not interpret text, dimensions, hatch patterns or construction entities as cut geometry without an explicit mapping rule.

### 17.4 DWG

DWG is a separately versioned and licensed capability; DXF support does not imply DWG support. Record the exact decoder SDK/library and version, supported DWG versions, license and deployment conditions.

If conversion to DXF is used, retain the original DWG as source, record converter/version/settings, and report conversion loss. Proxy/custom entities, xrefs, blocks, units and metadata must be included in the conversion verification fixtures.

## 18. Import mapping and geometry normalization details

### 18.1 Source locators and instances

A source locator may be a native GUID/handle, record path, assembly path, or block path plus entity handle. Its stability is declared as persistent, revision-scoped or unknown. A display name or geometry hash alone is never an identity key.

Repeated source instances may share one canonical definition geometry, but each occurrence retains its own source identity, parent, transform and attributes. If an adapter cannot preserve occurrence semantics, it must report the loss rather than silently flattening.

### 18.2 Unit and transform policy

Unknown units block dimensional manufacturing use; the importer must not guess millimetres. Capture document-level and per-object units where the format supports them. Preserve transform composition order, handedness, non-uniform scale, reflection and shear. If the canonical geometry profile cannot represent a transform safely, preserve the source object opaquely or reject that conversion with a diagnostic.

### 18.3 Analytic geometry preservation

Preserve line, circular arc, circle, ellipse, elliptic arc and NURBS data analytically where supported. Polyline bulges must become correctly oriented circular arcs, not straight chords. Composite curves retain member order and orientation. Tessellation is a separate representation with a declared error bound; it must not replace exact geometry for nesting or CAM.

A collection of closed curves is not automatically a manufacturing region. Validate connectivity, closure, degeneracy, self-intersection, coincident boundaries, planarity, containment and holes/islands under explicit tolerances. Region construction is a derived activity with provenance.

### 18.4 Manufacturing semantic inference

A layer/object name such as CUT, DRILL or 18mm is not sufficient by itself to establish manufacturing meaning. Map material, thickness, grain, edge banding, drilling and operation metadata only from documented source fields/catalog references or a versioned, reviewable inference rule. Inferred profiles carry confidence and require review under the import policy.

## 19. Security and resource limits

Source files are untrusted. Adapters enforce configurable limits for file size, entity count, nesting/recursion depth, decompression expansion, memory, CPU/time and external references. Do not execute embedded scripts, macros, plugins or external commands during import. Do not automatically resolve arbitrary network paths. External dependencies require explicit resolution policy and read-only access.

Malformed/truncated files, cyclic block/assembly references, pathological curves and decompression bombs must fail safely without corrupting existing document state.

## 20. Face-aware import mapping

For panel-oriented sources, adapters MUST inspect and preserve physical face semantics independently of the part's planar contour and coordinate orientation.

Where the source format exposes them, import:
- front/back or top/bottom face identifiers and the source application's definition of those terms;
- face-specific laminate, veneer, foil, finish, texture, color and material/catalog references;
- grain direction and its coordinate frame;
- edge banding/edge finish independently from face finish;
- drilling, pocketing, recess, engraving and other features with their source face/access side;
- through-feature entry/exit semantics where available;
- source-side orientation, part coordinate frame and any flip/rotation state.

The adapter MUST record the source vocabulary and mapping rule used to map source sides to ForgeCore's stable physical face identities (Face A/Face B). It MUST NOT assume that "front" always maps to Face A across projects, templates or source versions. If the mapping cannot be established, face assignment remains unknown and the import report identifies the affected part/features.

Face-specific source data may be distributed across panel records, material catalogs, edge/face assignments, drilling records or assembly context. The adapter may combine evidence only through a documented, version-specific mapping rule. A display color, layer name or arbitrary label is not sufficient proof of physical face identity.

A source export that preserves outline geometry but drops face assignments or side-bound machining metadata is a lossy import path. It may still be offered for geometry-only workflows, but the fidelity report MUST explicitly mark face semantics unavailable; it cannot claim manufacturing-semantic preservation.

A part with unknown face orientation may be imported for inspection, but automatic face-sensitive nesting/CAM eligibility is blocked until the operator or a verified mapping resolves the ambiguity. User-confirmed mappings are stored as explicit, revision-scoped decisions and must not mutate the source artifact.

### 20.1 BAZIS-specific evidence constraints

Current BAZIS research identifies the following source concepts for panel records (not a complete binary-format specification):

- `Type=4002` is the observed panel family.
- `Plastics/Plastic` is a face-covering collection; observed records include material and thickness fields.
- The Script API exposes `TFurnPanel.Plastics` and `AddPlastic(material, sideBoolean)`. The existence of the boolean side argument does not establish its polarity or its mapping to ForgeCore `FaceA` / `FaceB`.
- The production XML vocabulary distinguishes `ОблицовкаПласти1/2` and `ПорядокОблицовкиПласти`; mapping these fields to raw B3D records requires controlled cross-export fixtures.
- `Butts/Butt` represents edge-band metadata and must remain distinct from face coverings. Preserve its contour-element reference independently.
- `Cuts/Cut` exposes a `Front` field in observed records, but the field's semantics and polarity are not yet verified. Preserve it as source evidence; do not treat it as a resolved physical-face assignment.

Until the corresponding version-specific fixtures pass, BAZIS side mapping MUST remain unresolved where the evidence does not establish a physical face. The adapter MUST preserve raw source values and locators, and MUST NOT infer side from boolean polarity, field name, child order, UI color, or display orientation. See `docs/research/BAZIS_FACE_SEMANTICS_RESEARCH.md` and fixtures BZ-F01 through BZ-F12 in the CAD Import Verification Matrix.

### 20.2 BAZIS production XML cross-check

The official BAZIS XML specification (dated 2023-12-04) exposes the following production fields: `ЛицеваяСторона` (`Задана/Не задана`), `Сторона` (`Сторона 1/Сторона 2/Не задана`), `ОблицовкаПласти1/2`, `ПорядокОблицовкиПласти` with `Сверху/Снизу` layer sequences, `ОриентацияТекстуры`, and edge lists `СписокКромок1..4`. Hole records include position, direction vector, diameter and depth.

When both native BAZIS data and production XML are available, the adapter SHOULD use XML as a differential semantic cross-check for the same project revision. XML values MUST retain their original vocabulary and scope. The importer MUST NOT assume that numbered sides, top/bottom layer lists, native API boolean side selectors, or `FaceA/FaceB` share one orientation convention until controlled fixtures establish the mapping.

XML is a production-oriented projection, not a guaranteed lossless native-project representation. XML omissions MUST be reported as unavailable in that export path, not as proof that the native project contains no corresponding data.

### 20.3 Versioned BAZIS Mapping Profile

The adapter MUST resolve source semantics through a versioned [BAZIS Mapping Profile Specification](BAZIS_MAPPING_PROFILE_SPECIFICATION.md). The profile compatibility key includes the exact BAZIS build, source path (native B3D/FR3D, Script API or production XML), relevant format/API/export revision and adapter identity. Native, API and XML vocabularies remain independent unless controlled fixtures establish a relationship.

The profile owns atomic, evidence-bearing field rules, coordinate/unit transforms, conflict and missing-value behavior, and provenance. A parser recognizing a field does not establish its semantic meaning. Exact profile matching is required for semantic promotion; an unknown or mismatched build may be inspected with raw/opaque preservation where possible, but must not silently fall back to a nearby profile. Explicitly accepted fallback is inspection-only and cannot unlock manufacturing eligibility.

Evidence status (`verified`, `observed`, `inferred`, `opaque`, `unsupported`, `conflicting`, `invalid`) is separate from the import outcome. Face, edge, texture, hole and machining semantics remain unresolved until their exact profile rules pass the corresponding fixtures. Profile revisions and operator overrides are provenance-bearing revisions; changes invalidate dependent mapped values and downstream artifacts. See BZ-MP-01 through BZ-MP-13 in the verification matrix.


## 21. BAZIS profile registry implementation boundary

The BAZIS Mapping Profile schema, registry-selection contract and reference loader are defined in `BAZIS_MAPPING_PROFILE_SPECIFICATION.md` and implemented initially under `tools/bazis_profile_registry/`.

The loader validates profile artifacts and exact source compatibility; it does not detect a BAZIS build from source bytes, decode B3D/FR3D, execute mapping rules or certify semantic fidelity. Those responsibilities remain separate adapter and verification stages. Until source probing and fixture-backed capability gates are implemented, the checked-in template cannot be selected and BAZIS semantic import remains unsupported/unverified as appropriate to the import result.

The profile loader also validates the machine-readable BAZIS fixture catalog at `verification/fixtures/bazis-fixtures.catalog.json`. A catalog entry in `planned` or `unverified` state cannot satisfy an active profile's fixture gate. Catalog status is recorded evidence metadata; it is not independently verified by the loader, and the fixture execution harness remains a separate implementation task.


## 22. BAZIS source probe boundary

The read-only reference probe is implemented under `tools/bazis_source_probe/`. It records a SHA-256 fingerprint, byte size, extension, bounded header sample and (for XML candidates) a lexical root-name candidate. It rejects non-regular/symlink paths and reports if basic file identity changes during hashing.

The probe does not decode B3D/FR3D, establish a BAZIS build, identify a native format revision, or authorize Mapping Profile selection. Extension and XML-root observations are candidate hints only. Source identity fields remain explicitly unresolved until a version detector is backed by controlled fixtures or the operator supplies auditable source metadata. A completed fingerprint is not a successful semantic import.


## 23. BAZIS fixture runner boundary

A parser-agnostic reference runner is implemented under `tools/bazis_fixture_runner/`. It validates fixture manifests against Draft 2020-12 JSON Schema, checks fixture IDs against the catalog, compares adapter-produced JSON observations using JSON Pointer assertions, and records the source SHA-256/size, fixture manifest revision, adapter identity/version, runner version, timestamp and per-assertion expected/actual values. Fixture manifests, adapter observation envelopes and emitted run records have dedicated Draft 2020-12 schemas. The observation envelope must declare the exact adapter ID/version and source SHA-256; the runner independently fingerprints the source and rejects mismatches before evaluating assertions.

A runner PASS means only that supplied observations match the declared assertions for the fingerprinted source. It does not prove that the adapter decoded BAZIS correctly or that expected values are authoritative. The runner never updates catalog status. Catalog promotion remains a separately reviewed action, and only reviewed evidence may make a fixture eligible for active profile selection.


## 24. BAZIS structural snapshot boundary

The first BAZIS intake snapshot builder is implemented under `tools/bazis_intake_snapshot/`. It consumes a source-bound adapter observation envelope and produces a schema-validated structural snapshot. The snapshot preserves source record locators, raw record type identifiers, raw field values, parent/relationship references, source identity status, adapter provenance and opaque byte-span references.

The builder validates the generic adapter envelope and a dedicated decoded-structure observation schema, then validates the output snapshot against its own schema. It validates unique record locators, parent and relationship targets, acyclic parent hierarchy, source fingerprint agreement, opaque payload bounds and payload hashes. It fingerprints the source again after payload validation to detect mutation during snapshot construction. Opaque payloads remain references into the immutable original artifact and are not copied into the snapshot.

The snapshot deliberately sets profile resolution to `not_attempted`. It does not decode B3D/FR3D, normalize fields into FDM, infer face/finish/grain/machining semantics, or claim a supported BAZIS build. Its success status means only that the supplied adapter observations are internally consistent and bound to the exact source bytes.


## 25. BAZIS native BZ85 reader boundary

A standalone Rust crate, `crates/bazis-native-reader/`, implements read-only decoding of the observed BZ85 container and recursive typed node tree. It recognizes the observed signature/header variant, separates Header and compressed Document sections, applies bounded ZLIB decompression, decodes string tables and typed values, and preserves raw UTF-16/blob bytes.

The reader records node offsets relative to the decoded section stream. Because the Document section is compressed, these offsets MUST NOT be treated as offsets into the original B3D/FR3D file. The reader does not establish exact BAZIS build identity, map record types to FDM, or interpret manufacturing semantics. It is an initial structural decoder, not a vendor-certified complete format implementation.

A `bazis-observe` CLI bridge now translates the decoded tree into the versioned observation envelope, records the exact source SHA-256 and adapter version, and encodes blob/raw UTF-16 values as base64 with content hashes. Container diagnostics are preserved separately. Because section offsets are relative to decompressed data, the bridge does not publish them as original-file opaque byte spans. Any promotion of record types or fields into semantic mappings remains gated by controlled fixtures and the BAZIS Mapping Profile.


## 26. One-command BAZIS intake orchestration

The reference command `tools/bazis_intake_snapshot/intake_pipeline.py` composes the native reader, observation validation and structural snapshot builder into one read-only intake operation. It invokes either a supplied prebuilt `bazis-observe` executable or Cargo without a shell, applies a timeout, rejects non-zero exits and malformed JSON, validates all observation/snapshot schemas, and writes the resulting snapshot only after all checks pass.

The orchestrator preserves the caller's source path for the builder's symlink check and rejects an output path equal to the source path. A successful run remains a structural decode result only; it does not select a Mapping Profile or authorize manufacturing workflows.


### 26.1 Atomic snapshot publication

The one-command intake orchestrator MUST publish a completed structural snapshot atomically. It serializes and flushes the full JSON document to a temporary file in the destination directory, then replaces the destination with an atomic filesystem rename. A failed serialization or flush MUST leave the previously published snapshot untouched and clean up the temporary file. The temporary file is created on the same filesystem as the destination so the replacement operation does not cross filesystem boundaries.


### 26.2 Compressed section boundary validation

The native BZ85 reader MUST verify that the compressed Document section is consumed exactly by one valid ZLIB stream. Trailing bytes after the completed stream are rejected; they MUST NOT be silently ignored or folded into an apparently valid structural snapshot. This check is separate from decompressed-size and node-tree validation.


### 26.3 Structural index over decoded observations

The native intake pipeline may emit a derived structural index to make large decoded node trees navigable before a version-specific Mapping Profile exists.

The version 1.1 index groups observations by:
- the immediate parent's decoded raw node name, when available;
- the decoded raw node name, when present;
- the typed-value kind, when present;
- occurrence count and the exact source locators represented by the group.

Parent-name context helps distinguish repeated field-like names in different structural regions. It is not a stable parent identity, ownership relation or semantic object class. The exact source locators remain the only record-level references in each group.

Every group is labelled `unclassified_source_structure`; semantic mapping remains `not_attempted`. Missing names or typed-value kinds are retained as explicit null grouping values. The index is not allowed to infer a BAZIS object class from a node name, numeric record value, parent/child position, field vocabulary, or repetition frequency.

The index is a derived view only. Original records, raw fields, typed values, hierarchy and source locators remain authoritative. It does not replace the observation envelope or the structural snapshot and does not change profile eligibility. A future Mapping Profile may cite specific locators as evidence, but must independently establish the exact source identity, field interpretation and manufacturing semantics through controlled fixtures.

The structural index is not a semantic classifier, not an object graph, and not proof of panel, edge banding, face covering, hole, groove or machining-operation identity.


## 27. BAZIS .f3d adapter boundary

Two research .f3d samples were reported to pass the existing low-level BZ85 Header/Document parsing algorithm. This supports a candidate reuse of the container/section decoder only. The existing `bazis-native-reader` crate and `bazis-observe` identity remain the B3D/FR3D path; a future .f3d intake MUST declare a distinct adapter ID/version, source identity/revision policy, fixture set and semantic profile namespace.

The observed .f3d tree contains raw regions named `Estimate`, `FurnList`, `Model` and `ModelParams`; observed object type values 1001 and 2004; and binary payloads under names including `TriData`, `Edges` and `Contour`. These names and values are observations only. They MUST NOT be promoted to stable object classes, FDM entities, geometry, material associations or manufacturing operations without independent controlled evidence.

The .f3d path must pass the container, structural observation, payload-boundary, geometry-validation and semantic-mapping gates in `docs/research/F3D_BZ85_COMPATIBILITY_PROTOCOL.md`. A successful low-level parse is not sufficient for geometry, nesting, CAM or NC eligibility. The current B3D/FR3D P0 path is unchanged.
