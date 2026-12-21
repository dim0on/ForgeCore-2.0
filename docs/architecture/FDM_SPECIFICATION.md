# ForgeCore 2.0 — FDM Specification

**Status:** Draft  
**Version:** 0.5  
**Last updated:** 2026-12-21  
**Document class:** Architecture specification  
**Scope:** Logical domain model and data-contract semantics

## 1. Purpose and authority

This document specifies the logical contract of the ForgeCore Data Model (FDM): the concepts, identity rules, ownership rules, typed values, relations, provenance, extension behavior, and evolution requirements shared by ForgeCore applications.

FDM is the canonical domain vocabulary of ForgeCore 2.0. It is not a wrapper around a CAD application's object model, a geometry-kernel object graph, or an exchange-file schema.

This specification is subordinate to the product direction and architectural principles in [MASTER_PLAN.md](MASTER_PLAN.md). It elaborates the FDM requirements in that plan. It does not approve the Master Plan, select implementation technologies, or replace Architecture Decision Records (ADRs).

The specification intentionally separates:

- **Normative invariants:** behavior every conforming FDM implementation must preserve.
- **Proposed baseline semantics:** domain concepts recommended for the first FDM release; these remain reviewable while this document is Draft.
- **Open decisions:** choices that require evidence, a dedicated ADR, or a later specification.

The words **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, and **MAY** are used in their ordinary normative sense. A MUST-level requirement is mandatory for conformance. A SHOULD-level requirement may be departed from only for a documented reason.

## 2. Goals

FDM must provide:

1. Stable identity and lifecycle semantics for persistent domain entities.
2. Explicit project and document boundaries.
3. Strongly typed core entities and properties.
4. A containment structure that is distinct from the semantic relation graph.
5. Explicit references to canonical geometry without exposing kernel-specific types.
6. A clear distinction between design intent, geometric facts, and manufacturing operations.
7. Traceable provenance for imported, user-authored, generated, inferred, and transformed data.
8. Metadata, diagnostics, history, and controlled extension points.
9. Schema evolution and migration rules that preserve unknown information wherever possible.
10. Consistent behavior across applications, adapters, persistence implementations, and future geometry-kernel replacements.

## 3. Non-goals

FDM does not, by itself:

- define the native package/container format or a serialization technology;
- define the canonical geometric representations, B-rep topology, curve or surface algorithms, or geometry-kernel API;
- define viewport, selection, presentation, UI state, or interaction behavior;
- prescribe a programming language, UI framework, database, IPC protocol, or process topology;
- prescribe a particular CAD/CAM exchange format;
- equate a geometric feature with a manufacturing operation;
- require event sourcing, distributed collaboration, microservices, or a separate executable per application;
- guarantee that every external format can be represented without loss.

Those concerns must use FDM contracts and be specified in their relevant documents or ADRs.

## 4. Design principles

### 4.1 Native ownership

ForgeCore owns the meaning and lifecycle of its entities, properties, relations, and document structure. External systems may contribute data but do not define the native schema.

### 4.2 Typed core, controlled extensibility

Core domain data MUST use declared types and constraints. An unconstrained property bag MUST NOT be used as a substitute for the core schema. Extensions provide namespaced flexibility without weakening core semantics.

### 4.3 Explicit relationships

Containment describes structural ownership. Semantic relations describe domain meaning. A consumer MUST NOT infer one from the other.

### 4.4 Loss-aware behavior

Unsupported, unknown, ambiguous, or invalid information MUST be reported. It MUST NOT be silently dropped, coerced into a different meaning, or treated as validated.

### 4.5 Traceability

The model MUST be able to distinguish source data from user-authored, generated, inferred, and transformed data. Provenance is data lineage; edit history is a separate concern.

### 4.6 Replaceable implementation

FDM contracts MUST NOT expose concrete geometry-kernel classes, UI framework classes, database-specific objects, or exchange-format implementation objects.

### 4.7 Production safety

A geometric fact is not, by itself, authorization to execute a manufacturing process. Machine-ready output requires explicit, validated manufacturing semantics and domain-specific checks.

## 5. Terminology

| Term | Meaning |
|---|---|
| Project | A logical workspace or grouping of one or more documents and project-level resources. |
| Document | An independently identifiable and validated model boundary that can be opened, saved, migrated, and handed between applications. |
| Entity | A persistent, typed domain object owned by exactly one document. |
| Entity type | A stable schema identity defining the entity's meaning, properties, constraints, and permitted relationships. |
| Entity ID | An opaque, immutable identifier for one entity within its owning document. |
| Document ID | An opaque, immutable identifier for a document. |
| Entity reference | A typed reference to an entity, qualified by its owning document when crossing document boundaries. |
| Containment | The structural ownership hierarchy within a document. |
| Semantic relation | A typed domain relationship between entities, independent of containment. |
| Geometry resource | Canonical geometry data addressed through an FDM geometry reference. Its internal representation belongs to the Canonical Geometry Model. |
| Property | A schema-declared, typed value of an entity. |
| Provenance | Information describing where data came from and how it was produced or transformed. |
| History | A record of edits or transactions applied to a document. |
| Extension | Namespaced data outside the core schema, carried under an explicit extension contract. |
| Diagnostic | A structured report about validity, compatibility, conversion, or other model conditions. |

These definitions are logical. Their wire representation and implementation types remain separate decisions.

## 6. Model boundaries

### 6.1 Project

A Project groups documents and project-level resources for a user workflow. It is an organizational boundary, not automatically a single transaction or serialization boundary.

A project MAY contain multiple independently persisted documents. An application MUST NOT assume that every project has to be opened or operated through the optional Hub.

Project membership MUST NOT be used as an entity identity. Moving a document between projects MUST NOT change the document's identity or the identities of its entities.

The exact project manifest, resource catalog, and cross-document transaction model remain open decisions.

### 6.2 Document

A Document is the primary FDM consistency boundary.

A conforming document MUST have:

- one stable Document ID;
- an explicit FDM schema version;
- a collection of typed entities;
- a containment structure;
- a semantic relation graph;
- explicit references to geometry resources and other documents where applicable;
- document-level metadata and diagnostics;
- provenance and history information where applicable.

Each persistent entity MUST be owned by exactly one document. A document MUST NOT contain two active entities with the same Entity ID.

A document's identity MUST NOT depend on its filename, filesystem path, display name, application window, or current storage location.

A document MUST be independently understandable by a conforming reader without requiring an active Hub process. External references may require referenced resources or documents to be available; unresolved references must remain explicit.

### 6.3 Entity

An Entity is the smallest persistent domain object with its own identity and lifecycle.

An entity MUST have:

- an immutable Entity ID;
- a stable entity type identifier;
- a type/schema version or an unambiguous schema-version resolution path;
- schema-conforming typed properties;
- zero or one containment parent;
- zero or more semantic relations;
- zero or more references to geometry resources;
- provenance and metadata according to its type and data origin;
- zero or more namespaced extension payloads.

The common entity envelope MUST remain small and semantic. Domain-specific behavior belongs in the relevant entity type contract, not in an ever-growing universal base class.

A type definition MUST declare which properties are required, optional, nullable, repeatable, constrained, or derived. It MUST also declare permitted relation endpoints and containment behavior where those constraints apply.

## 7. Identity and lifecycle

### 7.1 Identity invariants

1. Document IDs and Entity IDs MUST be opaque identifiers. Their value MUST NOT encode a mutable name, display order, geometry location, feature-tree position, or other mutable business meaning.
2. An ID MUST remain stable when its entity is renamed, moved within the same document, edited, saved, reopened, or displayed by another application.
3. An ID MUST NOT be reused after deletion.
4. An ID MUST NOT be derived from a temporary index, memory address, kernel handle, face/edge ordinal, or collection position.
5. A reference MUST resolve to the exact identified entity or be reported as unresolved. A consumer MUST NOT silently bind it to a different entity that happens to look similar.
6. The chosen ID encoding and generation algorithm MUST provide a documented collision strategy. The concrete algorithm is an open decision.

### 7.2 Reference scope

Entity IDs are unique within their owning document. A reference within the same document may use the local Entity ID. A reference crossing a document boundary MUST identify both the target Document ID and target Entity ID.

A cross-document reference MUST also declare the expected target type or a compatible type constraint. A resolved identifier whose target has an incompatible type is invalid; it is not a successful resolution.

The reference contract does not prescribe whether referenced documents are embedded, linked, cached, or fetched through a service.

### 7.3 Creation, copy, split, merge, and deletion

- **Creation:** a newly created persistent entity receives a new ID before it is exposed as a persistent document object.
- **Edit:** an edit to the same conceptual entity preserves its ID.
- **Rename or reparent:** changing a display name or containment parent does not, by itself, create a new identity.
- **Copy:** a copied entity is a new entity and MUST receive a new ID. Copies of a hierarchy require an explicit mapping for all copied identities and internal references.
- **Document duplication:** duplicating a document creates a new Document ID. Entity IDs in the duplicated document SHOULD be regenerated so the two documents can evolve independently; lineage to the source document SHOULD be retained.
- **Split:** when one entity becomes multiple independently addressable entities, the resulting entities receive new IDs. Their provenance SHOULD identify the source entity and the split activity.
- **Merge:** when multiple entities become one, the result receives a new ID unless the operation is explicitly classified as a non-identity-changing edit under the entity type's contract. The source entities remain identifiable in history/provenance where retained.
- **Delete:** deletion removes the entity from the active model. References to it become unresolved or explicitly invalid; they MUST NOT be redirected automatically. A type-specific delete policy MUST state whether dependent entities are blocked, detached, or deleted. Silent cascading deletion is forbidden.

A persistence implementation MAY retain tombstones or deleted-entity records for history and recovery. Tombstone representation is not required in the current active entity set and remains a persistence/history design decision.

### 7.4 Temporary identity

Temporary IDs MAY be used by algorithms, previews, or UI state. They MUST be distinguishable from persistent IDs and MUST NOT be serialized as durable entity identity or used as stable references.

## 8. Type system and typed properties

### 8.1 Entity type definitions

Every core entity type MUST have a stable type identifier independent of class names, source-code namespaces, UI labels, and file-format names.

A type definition MUST specify:

- semantic description and intended use;
- type identifier and schema version;
- property identifiers, types, and constraints;
- required and optional properties;
- permitted containment parent/child types;
- permitted semantic relations;
- permitted geometry-reference roles;
- lifecycle and deletion constraints;
- validation rules;
- migration behavior or compatibility policy.

Core type identifiers MUST be centrally governed to prevent accidental reuse or semantic collision. Naming syntax and registry implementation remain open.

### 8.2 Property definitions

Core properties MUST be declared by the entity type schema. Each property MUST have a stable property identifier, a declared data type, and explicit cardinality/optionality rules.

A property's display label MAY be localized or changed without changing its property identity.

A property definition SHOULD state units, valid ranges, enumeration domains, precision expectations, and whether the value is authored, derived, or read-only.

Unknown core properties encountered by a reader MUST be preserved where the storage representation permits. They MUST NOT be silently discarded during a load/save cycle.

### 8.3 Logical value categories

FDM requires a technology-neutral value vocabulary. The initial logical categories are:

| Category | Semantics |
|---|---|
| Boolean | True or false. |
| Integer | Exact whole-number value with a declared range. |
| Real | Finite approximate numeric value with declared precision expectations. Non-finite values are invalid. |
| Decimal | Exact decimal value where decimal arithmetic is required. |
| Text | Unicode text with declared normalization expectations where equality or identifiers depend on it. |
| Enumeration | A value from a declared, versioned set of stable enum identifiers. |
| Quantity | Numeric magnitude plus an explicit unit and physical dimension. |
| Record | A schema-declared structured value with typed members. |
| Sequence | An ordered collection of values of a declared type. |
| Entity reference | A typed reference to an entity. |
| Geometry reference | A typed reference to canonical geometry. |
| Binary/resource reference | A reference to an explicitly typed resource payload. |

The storage encoding of these categories is not selected by this specification.

### 8.4 Absence, null, and empty values

The model MUST distinguish, where the property's contract permits them:

- a property that is absent;
- a property explicitly set to null/not applicable;
- an empty text value;
- an empty collection;
- a value equal to a defined default.

These states MUST NOT be collapsed unless the property schema explicitly declares them equivalent.

A required property MUST NOT be made valid by silently substituting an arbitrary default. Default values, where permitted, MUST be declared by the schema and applied deterministically.

### 8.5 Numeric and physical semantics

Non-finite real values (NaN and positive/negative infinity) MUST be rejected from persistent core values unless a future domain-specific type explicitly defines different semantics.

Physical quantities MUST carry units and dimensions. Unitless numbers MUST NOT be used for physical lengths, angles, masses, feeds, speeds, or other dimensional quantities.

Conversions MUST be explicit and dimensionally valid. A conversion that changes precision beyond declared tolerances MUST be reported.

Tolerances MUST be explicit values with units or a clearly defined dimensionless meaning. A consumer MUST NOT infer tolerance from display precision.

### 8.6 Derived values

A derived property MUST be distinguishable from an authored property. Its derivation rule or producing activity SHOULD be identifiable.

A stale derived value MUST be invalidated or marked stale when its declared dependencies change. It MUST NOT continue to appear authoritative without a validity state.

## 9. Containment and semantic relations

### 9.1 Containment

Containment expresses structural ownership and lifecycle organization within one document.

The containment structure MUST be acyclic. Each contained entity MUST have no more than one containment parent. An entity with no parent is a document-level root entity.

Containment MUST NOT be used to represent every domain relationship. It MUST NOT be used as a substitute for references, assembly semantics, dependency graphs, or manufacturing relationships.

A type schema MUST define allowed parent/child combinations and deletion behavior. Reparenting MUST preserve entity identity unless the domain operation explicitly creates a new entity.

### 9.2 Semantic relation graph

A semantic relation expresses a typed domain fact between identified entities.

A semantic relation MUST:

- have a stable relation type identifier;
- identify source and target entities;
- declare endpoint type constraints;
- declare directionality and cardinality rules;
- be validated independently from containment;
- preserve its own identity if relation-level metadata, provenance, or history is required.

Semantic relations MAY be one-to-one, one-to-many, many-to-one, or many-to-many according to the relation schema. Cycles are allowed only where the relation type explicitly permits them.

Examples of semantic relation families include definition-to-occurrence, dependency, reference, material assignment, feature association, and manufacturing-process association. This list is illustrative, not an approved complete catalog.

A consumer MUST NOT infer a semantic relation solely because two entities share a containment parent or appear adjacent in a tree.

### 9.3 Reference integrity

A relation or reference may be:

- resolved and type-compatible;
- unresolved because the target document/entity is unavailable or deleted;
- incompatible because the target exists but violates the declared type constraint;
- stale because the target revision or dependency state no longer satisfies the reference contract.

These states MUST be distinguishable and available to diagnostics. An unresolved reference MUST NOT be silently removed.

## 10. Initial domain concepts

This section establishes semantic distinctions needed by the product direction. It is a proposed baseline catalog, not a complete entity registry. The examples below describe logical roles; they do not prescribe a class hierarchy or serialization layout.

### 10.1 Part definition

A Part Definition represents the reusable design definition of a part. It may reference geometry, design features, material information, parameters, and manufacturing-relevant geometric facts.

A Part Definition is not a specific placement of that part in an assembly. Its identity is independent of each occurrence.

### 10.2 Assembly definition and component occurrence

An Assembly Definition represents a reusable assembly structure.

A Component Occurrence represents one use of a part or subassembly definition within an assembly. It has its own identity and occurrence-specific context, such as placement and instance properties, and a semantic reference to the referenced definition.

The occurrence MUST NOT be conflated with the definition it references. Two occurrences of the same Part Definition are distinct entities and may have different transforms or instance-specific properties.

The representation of transforms and coordinate frames belongs to the Canonical Geometry Model and related unit/coordinate contracts. FDM defines only the reference and semantic ownership requirements.

### 10.3 Design features and geometry

A Design Feature represents design intent or a meaningful design-level construct. It may be associated with one or more geometry resources, but it is not necessarily identical to a face, edge, solid, or kernel feature object.

A geometry resource may exist without a parametric feature history. Conversely, a design feature may have parameters and dependencies whose current geometric result is stored or recomputed separately.

### 10.4 Manufacturing features and operations

A Manufacturing Feature is a geometric or semantic characteristic relevant to production, such as a hole, slot, pocket, contour, or machining allowance. It describes the workpiece or its manufacturing-relevant interpretation.

A Manufacturing Operation describes an action to be performed, such as drilling, milling, cutting, or routing. It has process semantics and may reference a tool, setup, machine capability, parameters, and target features/geometry.

A Manufacturing Feature MUST NOT be automatically treated as a Manufacturing Operation. Importing or detecting a hole MUST NOT by itself create a validated drilling operation or toolpath.

Manufacturing operations that are incomplete, inferred, ambiguous, unsupported, or unvalidated MUST NOT be accepted as machine-ready instructions. The CAM and manufacturing specifications must define the required validation gates.

### 10.5 Catalog governance

The exact initial entity and relation identifiers, required properties, and release scope MUST be maintained in a governed core catalog. They MUST NOT be inferred from UI class names or exchange-format entity names.

The catalog should begin with the minimum types required to validate the Foundation and first integrated workflow. Additional domain types must be introduced through reviewed schema changes.

### 10.6 Parametric and direct modeling

FDM MUST support both parametric and direct modeling without making either mode mandatory for every entity.

- **Parametric design data** represents authored intent: parameters, expressions, sketches, constraints, feature definitions, dependency relationships, and recomputation state.
- **Directly authored or edited geometry** represents explicit model state that does not require a complete parametric feature history.
- **Derived geometry** is a geometry result produced from parametric evaluation, direct operations, import, conversion, or another declared activity.

These are semantic roles, not three mutually exclusive document types. A single Part Definition MAY contain parametric design data, directly edited geometry, and derived geometry at the same time.

The model MUST distinguish authored inputs from computed results. A computed result MUST NOT be mistaken for an independently authored source. When a direct edit changes or replaces geometry previously produced by a parametric operation, the affected dependency state MUST be made explicit. The system MUST NOT silently keep presenting an invalidated parametric result as current.

FDM does not prescribe one universal policy for every mixed edit. The owning feature/modeling contract MUST declare whether an operation:
- updates an existing parametric definition;
- creates a new direct-edit result;
- freezes or detaches a portion of the parametric dependency chain;
- invalidates downstream results and requires recomputation; or
- is rejected because the dependency cannot be preserved safely.

The user-facing application may offer different workflows, but the persisted model MUST preserve enough semantic information to explain which data is authored, evaluated, directly edited, frozen, stale, or invalid.

### 10.7 Assembly reuse and occurrence semantics

A reusable definition and each of its uses are separate domain identities. A Component Occurrence MUST reference a Part Definition or Assembly Definition; it MUST NOT duplicate the definition's identity.

Occurrence-specific placement, suppression/state, and instance overrides belong to the occurrence context. Shared design properties belong to the referenced definition unless the property contract explicitly permits an occurrence-level override.

An occurrence-level override MUST be explicit and MUST NOT silently mutate the shared definition. If an occurrence is made unique or detached from its source definition, that action MUST be represented as a deliberate domain operation with traceable lineage.

FDM defines the semantic distinction only. Transform representation, assembly constraints, kinematics, and persistent subshape mapping belong to their dedicated contracts.

### 10.8 Manufacturing-first initial domain priority

The first ForgeCore product workflow is processing externally authored projects for production: intake, inspection, normalization, validation, nesting, CAM planning, verification, and NC release. Accordingly, the initial FDM catalog SHOULD prioritize the following concepts before general-purpose CAD authoring types:

- **Source Project / Source Document:** identifies the received external project and its source files, application/version when known, and provenance.
- **Production Job:** groups the work to be prepared and released for a manufacturing order or batch, with explicit revision/state semantics.
- **Imported Part / Part Definition:** represents a normalized manufacturing part while retaining links to its source entities and source documents.
- **Part Occurrence:** represents a specific use of a part in an assembly, job, or manufacturing context without duplicating the part definition identity.
- **Material and Stock Definition:** represents material identity and relevant production properties such as thickness, dimensions, grain/direction, and compatibility constraints.
- **Manufacturing Feature:** represents a geometric or semantic characteristic relevant to production, including recognition status and provenance where inferred.
- **Nesting Layout / Placement:** represents a layout result, stock assignment, part placement, orientation, and relevant constraints.
- **Machine / Tool / Setup references:** identify the production resources and configuration used by a manufacturing plan.
- **CAM Operation / Toolpath Result:** represents planned manufacturing actions and derived machining results, distinct from source geometry and recognized features.
- **NC Program / Release Artifact:** identifies generated output together with source revisions, postprocessor/configuration identity, validation results, and release state.

This list defines initial semantic priorities, not a final entity schema. Detailed properties, relationships, and lifecycle rules belong in reviewed FDM catalogs and the relevant Nesting/CAM specifications.

A received project MUST remain distinguishable from its normalized ForgeCore representation. Normalization MUST NOT imply that the source document has been edited or converted losslessly.

A part MUST be eligible for manufacturing workflows even when it has no parametric feature history. Imported geometry is a valid manufacturing input when it passes the relevant geometry and process validation gates.

An NC Program or Release Artifact MUST be traceable to the exact job/part revisions, nesting result, CAM operations, machine and postprocessor configuration, and validation state from which it was produced. A later change to any declared dependency MUST make the release stale or require explicit revalidation.

### 10.9 Production Part Model

The manufacturing-oriented Part Definition and its production entity vocabulary are governed by [PRODUCTION_PART_MODEL.md](PRODUCTION_PART_MODEL.md). That catalog defines the separation among CGM geometry/topology, physical-face and edge semantics, materials/finish stacks, Manufacturing Features, Manufacturing Operations and CAM execution artifacts.

The machine-readable draft catalog is [fdm-production-part-catalog.json](../../schemas/fdm-production-part-catalog.json). The initial panel-oriented profile is validated by [fdm-production-part.schema.json](../../schemas/fdm-production-part.schema.json). It is deliberately a panel/board manufacturing profile with Face A and Face B; it is not yet a universal schema for arbitrary 3D parts.

The catalog is broader than the first Nesting input profile. It covers planar panel geometry and provides a representation path for 2.5D/3D features such as variable-depth pockets, curved cutouts, multiple face profiles and reverse-side machining. Nesting may consume only a validated planar subset; that consumer limitation MUST NOT narrow the canonical Part Definition or CGM.

### 10.10 Part faces, face-dependent finish and machining

A panel/part definition MUST distinguish its physical faces from its in-plane orientation. The initial vocabulary is neutral: `FaceA` and `FaceB` (or equivalent stable face IDs), not assumptions such as top/bottom, front/back or visible/hidden. Their physical meaning is supplied by source mapping, material definition or an explicit user decision.

The model MUST support:
- a stable face identity and a declared reference face for the part-local coordinate frame;
- face-specific material/finish/laminate/veneer/foil/texture/appearance attributes, including unresolved or unknown values;
- grain/texture direction expressed relative to the face and part-local frame;
- edge attributes independently of either face;
- manufacturing features and operations bound to a face, to both faces, to an edge, or to a through-feature;
- source provenance and confidence for every face assignment and face-dependent property.

A part with asymmetric faces MUST NOT be treated as reversible merely because its planar outline is symmetric. Missing face information is `unknown`, not `same_on_both_sides`.

Each physical face MUST be able to carry an ordered stack of face-covering layers rather than a single material slot. A layer records its material/catalog reference, thickness, quantity or coverage scope where applicable, texture/grain orientation, source identity and mapping confidence. The model MUST preserve the order of layers independently for FaceA and FaceB. A source may provide a designated/visible face, numbered sides, or top/bottom layer lists; these are source-specific descriptors and MUST remain distinct until a versioned mapping rule resolves them to physical faces.

Texture orientation values such as horizontal/vertical are not sufficient as a complete grain vector. Preserve the source enum and its reference frame, and normalize to a direction vector only when the source convention and transform are verified.


#### 10.10.1 Face-bound manufacturing semantics

A drilling, pocket, engraving, counterbore, recess or other operation MUST declare its access/target face where applicable. Through-holes may declare entry face, exit face and whether the operation is genuinely through. A face-specific operation is not automatically transferred to the opposite face when the part is flipped.

CAM setup planning MUST resolve the relationship between part faces, sheet top/bottom, machine setup and tool access. Unsupported opposite-face operations must be reported as requiring a second setup, manual handling or an unavailable capability; they must not be silently emitted as if accessible from the current setup.

#### 10.10.2 Orientation and flip are separate

In-plane rotation changes the part's orientation within the sheet plane. A face flip changes which physical face is presented toward the sheet top/machine side and transforms the face/feature mapping. Mirror is a separate geometric transformation and is not a synonym for physical flipping.

The FDM model MUST preserve the physical face identity through all these transformations. A display label such as "front" may be derived for a particular setup, but must not replace stable face identity.


### 10.11 Hardware library and installation semantics

The format-neutral [Hardware Library Contract](HARDWARE_LIBRARY_CONTRACT.md) defines the detailed domain boundary for reusable hardware and its installation in assemblies. FDM MUST preserve the distinction between:

- reusable HardwareLibrary / HardwareDefinition / HardwareVariant catalog entities;
- HardwareGeometry resources and their declared purpose;
- MountingRequirementSet / MountingFeatureRequirement declarations;
- HardwareOccurrence instances placed in an assembly;
- HardwareInstallation relations to one or more host components;
- host-part design/manufacturing features;
- CAM operations and machine-specific execution plans.

A hardware occurrence references exact definition and variant revisions. Placement and host association belong to the assembly/document context and MUST NOT mutate the reusable catalog definition.

Mounting requirements describe design intent and compatibility constraints. They are not automatically host-part features and are not CAM instructions. A required hole, slot or recess may be represented as a requirement candidate, but it MUST NOT become a validated manufacturing feature or CAM operation until its geometry, units, coordinate frame, physical side, access direction, host association and applicable generation rule are verified.

Hardware geometry resources MUST declare whether they are intended for visualization, clearance, installation templates or manufacturing. A display mesh or opaque vendor payload MUST NOT be treated as canonical manufacturing geometry. Resource identity, content hash, units, coordinate frame, transform and source provenance are required wherever available.

FDM semantic relations MUST express explicit relation types and cardinality. Geometric coincidence, matching display names, equal coordinates or tree containment MUST NOT independently establish that a hardware occurrence is installed on a particular component or that a hole requirement belongs to a particular part.

Unknown units, frames, physical-side mappings, hole semantics, source relationships or geometry representations remain unresolved. They may be retained for inspection with provenance, but MUST block dependent fit, installation and manufacturing eligibility. Definition, variant, requirement, geometry, occurrence and host-part revisions participate in dependency tracking and invalidate affected derived checks.

## 11. Geometry references

FDM refers to geometry; it does not define the geometry data structures.

A geometry reference MUST identify a canonical geometry resource and declare its semantic role or expected geometry category where relevant. Examples include a part shape, sketch profile, curve set, surface, mesh, or manufacturing contour.

The Canonical Geometry Model specification is responsible for:

- geometry type definitions and invariants;
- coordinate frames, transforms, units, and tolerances;
- curves, surfaces, B-rep, topology, meshes, and planar contours;
- persistent geometry/topology identity strategy;
- geometric validity and conversion diagnostics;
- kernel-independent data structures and persistence representation.

FDM MUST NOT persist a concrete third-party kernel object as its canonical geometry contract. Kernel-specific handles and indices MAY exist inside an adapter but MUST NOT escape into stable FDM references.

A geometry resource MUST have an explicit owner/lifetime policy. The resource may be document-local or externally referenced, but the choice and dependency MUST be visible. A dangling geometry reference is a validation condition, not an empty shape.

Geometry derivation, repair, approximation, or conversion MUST be traceable through provenance and diagnostics. Loss of geometric information MUST be reported.

## 12. Units and coordinate context

FDM properties that represent physical quantities MUST carry explicit units and dimensions.

Coordinate-bearing values MUST declare or inherit an unambiguous coordinate-frame context through a documented contract. A point, vector, direction, transform, or orientation MUST NOT be interpreted without a defined frame convention.

The Canonical Geometry Model specification must define the authoritative coordinate and transform semantics. FDM MUST reference those definitions rather than inventing a parallel convention.

Unit and coordinate conversions MUST be explicit, dimensionally valid, and testable. Applications MUST NOT use display units as the implicit storage unit.

## 13. Provenance and data lineage

### 13.1 Purpose

Provenance explains where a datum came from and which activities produced it. It is not the same as the current value, an edit log, or a validation status.

ForgeCore MUST distinguish at least these origin classes:

- user-authored;
- imported from an external source;
- generated by a ForgeCore process;
- derived from other model data;
- inferred by a heuristic, recognizer, or algorithm;
- transformed or converted from another representation.

An entity or value may have more than one relevant source or processing activity.

### 13.2 Provenance granularity

Each entity MUST be able to carry provenance. Where an entity contains data with materially different origins, provenance MUST be representable at property or resource level rather than forcing one origin label onto the entire entity.

An entity-level provenance record MAY serve as the default for its properties. Explicit property/resource provenance overrides or refines that default.

### 13.3 Source and activity records

A provenance model SHOULD distinguish:

- **Source:** the external document, resource, system, or user action from which data originated;
- **Activity:** an import, transformation, inference, generation, repair, or other operation;
- **Agent:** the application, adapter, algorithm, or actor responsible for an activity;
- **Input/output lineage:** references from an activity to the data it consumed and produced.

Where available and permitted, records SHOULD include source format/version, adapter/tool version, relevant configuration, time, source identity or content fingerprint, and diagnostic references.

Provenance records MUST NOT require embedding proprietary source files or confidential customer data in a public project repository. Sensitive source payloads remain subject to the project's data-handling rules.

### 13.4 Inferred and transformed data

Inferred values MUST be explicitly marked as inferred and SHOULD carry the method and evidence used. A consumer MUST NOT silently promote inferred data to user-authored or verified data.

A transformation MUST identify its source lineage and transformation activity where practical. The original source data MUST remain distinguishable from the transformed result.

A numeric confidence score is not a universal provenance requirement. Any confidence measure MUST define its meaning, scale, and interpretation in the relevant algorithm/domain contract.

### 13.5 Provenance integrity

Provenance MUST not be silently rewritten to make imported or inferred data appear native or user-authored. Corrections and subsequent transformations SHOULD append new lineage rather than erase the previous source chain.

The exact provenance graph storage and retention model remain open decisions.

## 14. Metadata and annotations

Metadata provides descriptive or operational context that is not itself a core domain property.

Metadata MAY include display names, descriptions, tags, external identifiers, source labels, authoring context, and application-specific annotations.

Metadata MUST NOT be used to bypass a missing typed core property or to encode a relationship that belongs in the semantic relation graph.

Metadata keys MUST be namespaced or otherwise governed to avoid collisions. Metadata that has domain-critical meaning MUST have a typed schema and validation contract.

Display names and descriptions MUST NOT be treated as persistent identity.

Application-specific view state, selection state, window layout, and transient interaction data are not core FDM metadata. Their persistence, if required, belongs to a separately defined application-state contract.

## 15. History and change tracking

### 15.1 Separation from current state

The current document state is the authoritative current model. History records how the document changed. Provenance records where data came from. These three concepts MUST remain distinguishable.

FDM MUST NOT require event sourcing as the only way to represent the current model.

A document MUST be loadable and validatable from its current-state representation without replaying an unbounded UI interaction log.

### 15.2 Change records

The FDM/history contract SHOULD be able to represent a change transaction with:

- a stable transaction/change identifier;
- affected entity and relation identifiers;
- operation type or semantic change category;
- actor/agent and timestamp where available;
- relevant before/after state references or summaries;
- diagnostics and provenance references where applicable.

Change records SHOULD be grouped atomically so a partially applied logical edit is not exposed as a valid committed document state.

### 15.3 Undo, redo, and recovery

Undo/redo is an application editing capability, not a synonym for provenance or source history. The implementation MAY use commands, patches, snapshots, journals, or another mechanism, provided entity identity, reference integrity, and document consistency are preserved.

Recovery behavior MUST prevent a partially written or partially applied transaction from being presented as a valid committed state.

The retention policy, storage layout, and collaboration semantics for history are open decisions.

### 15.4 Modeling dependency state

Parametric dependencies MUST be explicit enough to determine which results depend on which authored inputs. A dependency graph MUST be validated for cycles according to the semantics of the relevant feature/modeling system.

A recomputation result SHOULD identify the input revision or dependency state from which it was produced. When an input changes, dependent results MUST be marked stale, recomputed, or reported as failed; they MUST NOT remain silently marked current.

Direct edits that affect parametric dependencies MUST produce an explicit outcome: dependency update, freeze/detach, invalidation, or rejected operation. The exact policy and user interaction are defined by the modeling specification and ADRs, not by a universal FDM rule.

A document MUST remain inspectable and recoverable when recomputation fails. Failure MUST NOT silently replace the last known valid result with partial or corrupt geometry.

## 16. Extensions and unknown data

### 16.1 Extension namespaces

Extensions provide controlled evolution for domains not yet part of the core schema. Expected namespace families include Geometry.*, Material.*, CAM.*, Drawing.*, Vendor.*, and User.*.

An extension MUST have an explicit namespace/owner and a schema or payload version. Extension identifiers MUST be stable and collision-resistant within the governed registry.

An extension MUST NOT redefine or contradict a core property, entity type, or relation. Where an extension becomes common and domain-critical, it should be considered for promotion into the reviewed core schema.

### 16.2 Opaque preservation

A reader that does not understand an extension MUST preserve its payload opaquely through a load/save cycle whenever technically possible.

A reader MUST NOT:

- silently discard an unknown extension;
- rewrite it into a guessed structure;
- claim that it validated the extension's semantics;
- modify its content while claiming lossless preservation.

If safe preservation is impossible, the reader MUST report the limitation and MUST NOT silently perform a lossy save.

### 16.3 Extension safety

Extension payloads are data, not executable code. A reader MUST NOT execute scripts, macros, or arbitrary payload content merely because it appears in an extension.

Payload size, nesting, reference depth, and resource consumption SHOULD be bounded by implementation policy. Invalid or potentially harmful payloads must be isolated and reported without compromising the document reader.

## 17. Schema versioning and migration

### 17.1 Version scopes

The model must distinguish:

- the overall FDM/document schema version;
- the version of an entity type schema;
- the version of an extension payload schema;
- the version of an external adapter or conversion mapping.

These versions MUST NOT be conflated. A geometry-kernel version is not an FDM schema version.

### 17.2 Migration requirements

A migration MUST be explicit, versioned, deterministic for a defined input, and testable.

A migration MUST:

1. declare its source and target schema versions;
2. define the data it reads and writes;
3. preserve entity identity unless a documented semantic transformation requires new identity;
4. preserve unknown fields and extensions wherever possible;
5. report unsupported or lossy transformations;
6. avoid partially committing a document;
7. be covered by fixtures and regression tests.

A migration MUST NOT silently coerce a value into a different domain meaning.

### 17.3 Forward compatibility

When a reader encounters a newer schema or unknown required type:

- it MAY open the document in a restricted/read-only mode if it can preserve the data safely;
- it MUST report unsupported constructs;
- it MUST NOT claim full validation when required semantics are unknown;
- it MUST NOT perform a lossy save silently.

Unknown optional data SHOULD survive round trips unchanged. The precise compatibility negotiation mechanism remains open.

### 17.4 Migration history

The document or associated migration report SHOULD record which migration steps were applied, their versions, and any warnings or losses. The native package specification must decide where these records are stored.

## 18. Validation and diagnostics

Validation is a first-class model service. A document is not valid merely because it can be parsed or displayed.

A diagnostic SHOULD contain:

- a stable diagnostic code;
- severity;
- affected document/entity/property/relation/resource references;
- a concise human-readable message;
- structured parameters for localization or tooling;
- the rule or validator that produced it;
- provenance/source context where relevant.

At minimum, implementations need to distinguish informational messages, warnings, errors, and conditions that block a production-critical action.

Validation SHOULD cover:

- identity uniqueness and reference resolution;
- entity type and property constraints;
- containment acyclicity and parent/child rules;
- semantic relation endpoint/cardinality constraints;
- geometry-reference validity and expected type;
- quantity dimensions and unit validity;
- provenance consistency;
- extension compatibility;
- schema-version and migration compatibility;
- domain-specific design/manufacturing invariants.

Diagnostics MUST be retained or reproducible across application handoff. A consumer MUST NOT suppress an unresolved or lossy-conversion diagnostic merely because the data can be rendered.

Manufacturing/CAM validation must define stricter domain-specific blocking rules. FDM validity alone is not sufficient evidence that NC output is safe.

## 19. Application and adapter contracts

All ForgeCore applications MUST consume and produce the same logical FDM semantics. Application modules may expose different workflows but MUST NOT create conflicting interpretations of core entity identity, ownership, relations, or property types.

Adapters MUST map external content into FDM explicitly. For each supported mapping they MUST document:

- supported source/target versions;
- mapped entity, property, relation, and geometry classes;
- information preserved exactly;
- information transformed or approximated;
- information inferred;
- unsupported information;
- validation and diagnostic behavior;
- external runtime and licensing requirements.

The original source MUST remain distinguishable from derived FDM data. An adapter MUST NOT present an inferred mapping as an exact source fact.

Document handoff is the first required collaboration level. Shared multi-application project mutation is a later capability and requires separately specified transaction, locking/conflict, concurrency, and recovery semantics.

## 20. Security, privacy, and integrity

FDM readers and adapters MUST treat imported documents and extension payloads as untrusted input.

Implementations SHOULD validate sizes, counts, recursion depth, reference traversal, numeric ranges, and malformed content before expensive processing. Resource exhaustion or parser failure MUST be reported cleanly.

Credentials, access tokens, private keys, and unrelated personal data MUST NOT be stored as ordinary model metadata.

Source attachments and customer data MUST follow the project's data-handling and licensing rules. Public fixtures MUST be synthetic or explicitly approved for redistribution.

Integrity mechanisms for the native package, including checksums, signatures, or authenticated storage, belong to the native document/persistence design and remain open.

## 21. Conformance invariants

An implementation conforming to this specification MUST satisfy all applicable invariants below:

1. Entity and document identity remain stable across save/reopen and non-identity-changing edits.
2. A persistent entity is owned by exactly one document.
3. No active document contains duplicate entity IDs.
4. Containment is acyclic and has no more than one parent per entity.
5. Semantic relations are stored and validated independently from containment.
6. References resolve exactly or produce an explicit unresolved/incompatible state.
7. Core properties are typed and schema-declared.
8. Physical quantities carry explicit units and dimensions.
9. Geometry references do not expose kernel-specific identity as canonical FDM identity.
10. Design/geometric features are not conflated with manufacturing operations.
11. Inferred, imported, generated, transformed, and user-authored data remain distinguishable.
12. Unknown extension payloads are preserved opaquely where possible, or a lossy-save limitation is reported.
13. Schema migrations are explicit and cannot silently discard unsupported content.
14. A document with blocking validation failures cannot be represented as manufacturing-ready.
15. A valid current-state document does not require replay of a UI event log.

## 22. Required verification

The FDM implementation must be supported by automated tests and reviewable fixtures. At minimum, the verification suite should include:

| Area | Required test evidence |
|---|---|
| Identity | Stable IDs across rename, reparent, save/reopen; no ID reuse; copy generates new IDs. |
| Document boundaries | Independent document IDs; qualified cross-document references; missing-document behavior. |
| Containment | Cycle rejection; multiple-parent rejection; explicit delete/reparent policy. |
| Relations | Endpoint type validation; cardinality enforcement; allowed and disallowed cycle cases. |
| Typed properties | Type/range/cardinality validation; absent/null/empty/default distinctions. |
| Units | Dimensional compatibility; valid conversion; invalid conversion rejection. |
| Geometry references | Missing resource, incompatible resource, and kernel-independent identity cases. |
| Provenance | Mixed entity/property provenance; source lineage through import and transformation. |
| Extensions | Unknown payload round-trip preservation; unsupported lossy-save refusal/reporting. |
| Migration | Deterministic fixtures; identity preservation; unknown-data preservation; failure atomicity. |
| Diagnostics | Stable codes, affected-object references, reproducible validation results. |
| Manufacturing safety | Geometric feature alone does not produce a validated operation or machine-ready output. |
| Parametric/direct coexistence | One part combines a parametric feature and a direct edit; dependency invalidation and recompute failure remain explicit and recoverable. |
| Assembly reuse | Two occurrences reference one definition; changing an occurrence override does not mutate the shared definition. |

Fixtures must document their provenance and licensing. Production-critical mappings require domain review and differential evidence where a trusted reference implementation is available.

## 23. Open decisions and required follow-up

The following decisions are intentionally not fixed by this draft. Each should be resolved through a focused ADR, prototype, or dependent specification before implementation relies on it.

| ID | Topic | Required outcome |
|---|---|---|
| FDM-OD-01 | Identifier encoding and generation | Select Document ID and Entity ID representation, generation strategy, collision handling, and import/merge behavior. |
| FDM-OD-02 | Core type/property registry | Define stable identifier syntax, registry ownership, deprecation rules, and the initial core catalog. |
| FDM-OD-03 | Project/document packaging | Define project manifest, document membership, resource ownership, and cross-document dependency resolution. |
| FDM-OD-04 | Entity reference semantics | Define reference resolution across document versions, missing dependencies, and revision compatibility. |
| FDM-OD-05 | Property value encoding | Select a wire/storage representation for the logical value categories without changing their semantics. |
| FDM-OD-06 | Provenance model | Define source/activity/agent schemas, property-level granularity, retention, privacy, and content fingerprint policy. |
| FDM-OD-07 | History and transactions | Define atomic edit transactions, undo/redo integration, persistent history requirements, and recovery. |
| FDM-OD-08 | Extension envelope | Define namespace governance, payload versioning, unknown-payload preservation, and safe resource limits. |
| FDM-OD-09 | Schema migration | Define registry/discovery, migration sequencing, compatibility modes, and failure recovery. |
| FDM-OD-10 | Assembly and occurrence catalog | Review Part Definition, Assembly Definition, and Component Occurrence semantics and required properties. |
| FDM-OD-11 | Material and manufacturing domain | Define initial material, manufacturing feature, operation, setup, and machine-capability boundaries. |
| FDM-OD-12 | Diagnostics contract | Define diagnostic code registry, severity model, localization parameters, and persistence policy. |
| FDM-OD-13 | Parametric/direct interaction | Define feature dependency representation, recompute states, direct-edit policies, freeze/detach behavior, and failure recovery. |
| FDM-OD-14 | Assembly occurrence overrides | Define occurrence-level property overrides, uniqueness/detach operations, and shared-definition update semantics. |
| FDM-OD-15 | Derived geometry lifecycle | Define geometry result revisioning, stale-state detection, cache invalidation, and last-known-valid result behavior. |
| FDM-OD-16 | Production job and revision model | Define job identity, source revisions, normalized part revisions, dependencies, and release lifecycle. |
| FDM-OD-17 | Manufacturing entity catalog | Define material/stock, manufacturing feature, nesting layout/placement, machine/tool/setup references, CAM operation, toolpath result, and NC release artifact schemas. |
| FDM-OD-18 | Release traceability and invalidation | Define which input/configuration changes invalidate nesting, CAM, simulation, and released NC artifacts, including approval and re-release rules. |

No programming language, database, serialization library, geometry kernel, or UI framework is selected by this document.

## 24. Draft acceptance criteria

This specification is ready for architectural review when:

- the identity, ownership, containment, relation, and provenance invariants are agreed;
- the boundary between FDM and the Canonical Geometry Model is agreed;
- initial entity and relation semantics are reviewed by the relevant domain stakeholders;
- open decisions have owners and an evidence or ADR plan;
- proposed invariants have corresponding test scenarios;
- no implementation-specific type has leaked into the logical contract;
- parametric/direct coexistence and assembly reuse have agreed semantic examples;
- the FDM-to-Geometry boundary has no unresolved ownership or identity contradiction;
- the initial manufacturing workflow has agreed source/job/part/material/nesting/CAM/release semantics.

Implementation should begin only after the relevant contracts are sufficiently stable to produce interoperable fixtures and round-trip tests.

---

## Decision summary

FDM is the authoritative, kernel-independent domain model of ForgeCore 2.0. Documents own persistent entities; entity identity is stable and explicit; containment and semantic relations are separate; core properties are typed; geometry is referenced through the canonical geometry boundary; provenance and history are distinct; unknown data is preserved or loss is reported; and manufacturing output remains blocked until its semantics are validated.

The exact storage technology and several domain/catalog choices remain open. This draft records the required invariants without prematurely selecting those technologies.
