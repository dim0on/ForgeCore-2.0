# BAZIS Additional Format Families — Intake Roadmap

**Status:** Research-derived architecture roadmap; no additional adapter is approved for production use  
**Date:** 2026-12-20  
**Priority:** P0 remains native B3D/FR3D intake and verified normalization

## 1. Purpose and boundary

The 2026-12-20 ForgeCore 1.0 research archive records several BAZIS artifact families beyond B3D/FR3D. This note translates those observations into ForgeCore 2.0 architecture boundaries and promotion gates. It does not claim complete format specifications, verified semantic compatibility, or production-ready parsers.

The current P0 remains unchanged: read-only B3D/FR3D structural intake, exact source identity, evidence-gated Mapping Profiles, conservative FDM assembly, and geometry/DXF preparation. Additional formats are staged extensions and must not destabilize this path.

## 2. Candidate format matrix

| Format | Observed structure / potential value | Proposed boundary | Priority |
|---|---|---|---|
| `.f3d` | At least two observed candidates: BZ85 Header/Document tree samples from the archive, and one BZ80 + ZLIB + XML 8.7 sample with Article/FurnList/Model, hole data, transforms, contours and opaque TriData. | Variant-aware dispatcher; distinct bounded readers and adapter identities. BZ85 reuse is limited to the BZ85 subfamily; BZ80/XML requires a separate decoder. Semantic mapping and geometry validation remain gated. | P1 research, after P0 intake gates |
| Cutting-result XML | Cutting/CutResult tree with order/statistic/detail/board/pattern structures, part quantities/dimensions, orientation, edge data, sheet placements and remnant observations. | Independent versioned XML exchange adapter and result-domain model; differential validation input only. | P1 research when nesting comparison workflow is ready |
| `Fasteners.config` | Separate outer container; research observed groups/records with dimensions, mounting planes, holes, orientation and resource references. | Independent fastener-library reader and domain model. Not a BZ85 document unless proven otherwise. | P2, scenario-driven |
| BRX label templates | Wrapper and Base64 FastReport XML; text/line/image/QR objects and embedded OnBeforePrint scripts. | Restricted declarative template importer into ForgeCore-owned label model. Never execute embedded scripts. | P1/P2 after label data contract |
| `.cutparams` | Cutting-parameter artifact. | Separate settings adapter if required by a concrete workflow. | Deferred |
| `.cutres` | Opaque ZCrypt payload in current research. | No parser commitment until format access and use case are established. | Deferred |
| `.fr3`, `.bzfr`, `.frw`, `.ldw`, `.xbir` | Reporting/template/document families with incomplete workflow evidence. | Independent adapters only when needed; no shared semantic assumptions. | Deferred |

### 2.1 Observed .f3d container variants

The current evidence identifies at least two distinct candidate paths, not one universal .f3d layout:

- **BZ85/tree candidate:** two samples in the ForgeCore 1.0 archive reportedly pass the BZ85 Header/Document parser and expose a typed node tree with geometry-related payloads.
- **BZ80/XML candidate:** one privately supplied sample begins with BZ80, followed by a single ZLIB stream that decompresses to a UTF-8 XML Document (declared version 8.7). Its XML contains Article, FurnList and Model sections, explicit hole vectors/parameters, transformed model objects, L/A/C contour records and an opaque TriData payload.

The BZ80 sample's 12 FurnList hole records match 12 Model/Hole objects by XYZ, Radius, Depth and DrillMode values. This is a differential observation, not an explicit source ID relationship. The raw sample and all production-identifying values remain private. Details are recorded in [F3D BZ80/XML Variant Research](F3D_BZ80_XML_VARIANT_RESEARCH.md).

A future intake dispatcher must select a reader by validated container signature and structure, never by extension alone. It must not silently fall back from one variant to another after a parse error.

## 3. BZ85 transport reuse is variant-scoped, not shared semantics

The existing BAZIS native reader is a structural BZ85 container and typed-node decoder for the observed B3D/FR3D path. The archive's .f3d samples are one observed BZ85/tree candidate. The separately inspected BZ80/XML sample has a different envelope and cannot use this parser.

Only if confirmed by controlled byte-level fixtures may the BZ85 subfamily reuse transport concerns: signature/header validation, bounded decompression, string-table decoding, typed primitive decoding and structural node traversal. The .f3d family must retain its own:

- adapter ID and version;
- source format identity and revision detection;
- observation/snapshot contract or an explicitly versioned compatible extension;
- semantic decoder and mapping profile namespace;
- fixture catalog and exact compatibility matrix;
- geometry payload interpretation and validation rules.

The BZ80/XML candidate requires a separate bounded ZLIB/XML decoder, XML version handling, raw-field preservation and malformed/oversized XML tests. It must not be sent through the BZ85 parser. A common container within one subfamily does not establish common record types, object identity, coordinate conventions, topology, or manufacturing meaning. Node names, XML labels and observed numeric values remain raw evidence until independently mapped.

## 4. Cutting-result XML as a separate exchange model

The cutting-result XML is a production result/exchange artifact, not a native part-design source and not ForgeCore's nesting algorithm. Its importer should preserve source order and identity, declared schema/exporter version, quantities, board/pattern structure, part orientation, edge-side data, placements, statistics and remnant records when present.

The result model should be distinct from both:

1. normalized source parts and stock definitions used as nesting input; and
2. ForgeCore-generated nesting plans and placements.

A controlled same-job comparison may use the XML as an external reference for part counts, material/thickness grouping, board usage, placement transforms/orientation, edge data and summary statistics. Differences must be classified (input mismatch, convention mismatch, unsupported feature, algorithm difference or exporter omission), not treated automatically as ForgeCore defects or XML truth. Preserve exporter omissions and unknown fields explicitly.

## 5. Hardware Library domain and source adapters

The BAZIS .f3d BZ80/XML sample demonstrates a plausible hardware-definition package containing Article/FurnList/Model sections, mounting-hole data, object transforms, contour primitives and an opaque triangulation resource. This remains sample-specific structural evidence; it does not yet establish units, coordinate frames, source relationships, geometry semantics or a supported .f3d importer.

ForgeCore should define its own format-neutral [Hardware Library Contract](../architecture/HARDWARE_LIBRARY_CONTRACT.md) before implementing any vendor adapter. The domain contract separates:

- reusable HardwareLibrary / HardwareDefinition / HardwareVariant catalog data;
- HardwareGeometry resources, with an explicit purpose (manufacturing, visualization, clearance or installation template);
- MountingRequirementSet and MountingFeatureRequirement;
- HardwareOccurrence placed in an assembly;
- HardwareInstallation relationships to one or more host components;
- derived design features and CAM operations, which remain separate downstream concepts.

A hole requirement is not a CNC operation. A definition is not a placed occurrence. A display mesh is not manufacturing geometry. Units, coordinate frames, physical side, access direction and source relationship must be verified before fit or manufacturing use. Moving hardware may eventually require kinematic constraints and swept clearance envelopes, but angle-like source values are not sufficient to infer them.

Fasteners.config remains a distinct source family with its own outer container and adapter. The observed library structure may later map to HardwareLibrary, HardwareGroup and HardwareDefinition, but must not be coupled to .f3d or the BZ85 reader without independent evidence. External resource paths are untrusted; do not resolve them implicitly. Keep the importer read-only and preserve unknown records.

The initial domain contract and HWL-01..24 verification gates are documented requirements, not implemented application features or completed tests. Source-specific mapping must remain disabled until controlled fixtures and reviewed evidence establish exact meanings.
 
## 6. BRX template import and script safety

BRX evidence supports a restricted import path for label templates. The importer should recognize known wrapper versions, decode Base64 payloads, parse supported FastReport XML elements and map only known declarative constructs (page geometry, text, lines, images, QR/barcode elements and supported bindings) into ForgeCore's own label model.

Embedded PascalScript, event handlers such as `OnBeforePrint`, expressions and unknown functions MUST NOT be executed. Unknown script-dependent behavior must be retained as opaque text where safe and reported as unsupported. The importer must defend against oversized payloads, XML entity expansion, malformed XML, unsafe resource references and script injection. No imported template may trigger file, network, process or printer actions.

ForgeCore's product direction remains an independent visual label editor and PDF-only output. Importing a BRX template does not imply direct printing, printer-driver support, or PNG/JPEG export.

## 7. Fixture and verification requirements

Before any adapter is marked supported, its fixture set must include:

- exact source product/build/exporter revision and source SHA-256;
- minimal valid and representative multi-object samples;
- missing, unknown and conflicting identity metadata;
- malformed/truncated container or XML input;
- oversized lengths, decompression limits and trailing-data cases where applicable;
- duplicate IDs, broken references and invalid relationships;
- units, coordinate frames, transforms and orientation edge cases;
- unsupported fields and round-trip preservation checks where applicable;
- expected observations with source locators and evidence references;
- negative tests proving that unresolved semantics cannot enter manufacturing-ready FDM.

For the cutting-result XML, add differential fixtures generated from the same controlled source job and retain exporter omissions. For BRX, add fixtures for each wrapper version, payload decoding, page dimensions/units, conditional expressions, script-bearing events, resource references and QR/barcode representation. For `.f3d`, separately validate geometry payload decoding, topology integrity, transforms and material/thickness associations. For Fasteners.config, validate mounting frames, hole vectors, dimensions/units and resource-reference safety.

Public fixtures must be synthetic or explicitly cleared. Never commit private production files, customer geometry, personal/contact data, private resource paths or proprietary libraries.

## 8. Implementation sequencing

1. Complete and maintain the existing B3D/FR3D P0 reader, structural snapshot, mapping registry, fixture evidence and FDM assembly gates.
2. Establish privacy-cleared fixtures for each observed .f3d variant; prove BZ85 transport reuse only for the BZ85/tree subfamily and validate a separate BZ80/ZLIB/XML path before semantic decoding.
3. Define cutting-result XML schema/version detection and a read-only result model when external nesting comparison becomes useful.
4. Define the ForgeCore label data contract and PDF output first; then implement a restricted BRX importer against that contract.
5. Defer Fasteners.config until a concrete hardware library workflow is selected; keep the format boundary documented.
6. Revisit deferred formats only when an acceptance scenario and safe validation corpus exist.

## 9. Promotion checklist

An adapter may move from research to implementation only when the project can answer all of the following:

- What exact product/build/exporter versions are supported?
- What is the authoritative source identity and revision signal?
- Which bytes/fields are decoded, preserved opaque, transformed, inferred or unsupported?
- Which semantics have controlled fixtures and independent evidence?
- What are the unit, coordinate-frame and orientation conventions?
- How are malformed, ambiguous and conflicting records blocked or diagnosed?
- How is source provenance carried into FDM and downstream artifacts?
- What is the concrete production value relative to its maintenance and verification cost?

**Decision rule:** parsing success is not semantic compatibility. Shared low-level code is not shared format support. No unverified format may authorize nesting, CAM or NC release.


## 10. .f3d follow-up decision after sample inspection

The existing Rust reader remains B3D/FR3D-oriented and accepts the observed BZ85 Header/Document envelope. The archive's two .f3d samples are a BZ85/tree candidate only. The newly inspected private sample is materially different: BZ80 followed by one ZLIB stream containing XML version 8.7. It includes Article, FurnList and Model sections, hole requirements, transformed objects, L/A/C contour records and opaque TriData. This establishes at least two observed .f3d container candidates and rules out treating the extension as one parser contract.

The BZ85 protocol is now explicitly scoped to that subfamily in [F3D BZ85 Compatibility Protocol](F3D_BZ85_COMPATIBILITY_PROTOCOL.md). The BZ80/XML findings and planned gates are recorded in [F3D BZ80/XML Variant Research](F3D_BZ80_XML_VARIANT_RESEARCH.md); CAD Import Verification Matrix cases F3D-BZ80-01..15 cover its independent intake path. All cases remain planned, not passed. The private source file and production-identifying values are not committed. No .f3d parser, geometry decoder or hardware semantic mapping is promoted until controlled, privacy-cleared fixtures are available.
