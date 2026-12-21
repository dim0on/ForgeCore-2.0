# ForgeCore 2.0 — Nesting to CAM Handoff Contract

**Status:** Draft  
**Version:** 0.1  
**Last updated:** 2026-12-20  
**Document class:** Architecture specification  
**Scope:** Transfer of approved part placements and manufacturing context from Nesting to CAM planning

## 1. Purpose

This document defines the boundary between the machine-independent Nesting engine and CAM planning. It ensures CAM receives enough information to generate operations in the correct sheet coordinate frame without reaching back into source CAD formats or guessing material, thickness, orientation or placement.

Nesting determines where validated part instances are placed on stock. CAM determines how those parts are machined. Machine/setup planning evaluates whether the proposed layout is feasible on a selected machine and fixture.

## 2. Ownership

| Concern | Owner |
|---|---|
| Part definition and local geometry | FDM / Part Geometry |
| Material and nominal thickness identity | FDM / production data |
| Sheet stock geometry and identity | Nesting job |
| Part instance placement and orientation | Nesting result |
| Tool, operation strategy and machining parameters | CAM planning |
| Toolpath geometry and semantic moves | Toolpath IR |
| Machine travel, clamps, vacuum zones and hold-down feasibility | Machine/setup planning |
| Controller-specific NC syntax | Postprocessor boundary (specified separately) |

Neither Nesting nor CAM may silently overwrite data owned by the other.

## 3. Handoff package

A CAM Handoff Package MUST contain:

### 3.1 Job and revision identity
- project/order/job identifiers;
- nesting job and result IDs;
- source FDM document revision;
- part geometry revisions;
- material/stock catalog revisions;
- package schema version and creation provenance.

### 3.2 Stock sheet context
- stock sheet instance ID;
- stock definition and material identity;
- nominal thickness and unit;
- sheet dimensions and usable boundary;
- sheet-local coordinate frame;
- keep-out regions and edge margins;
- sheet placement transform into the declared job frame.

### 3.3 Part instance context
For each placed part:
- stable production part-instance ID;
- Part Definition reference;
- geometry revision/fingerprint;
- material and thickness;
- local manufacturing profile and internal void references;
- placement transform from part-local frame to sheet frame;
- allowed/selected orientation and grain/texture direction;
- face-up/face-down state where known;
- edge/face attributes relevant to machining;
- label/traceability data;
- validation and confidence state.

### 3.4 Unplaced and excluded items
The package MUST identify unplaced, excluded, invalid and intentionally deferred part instances. CAM MUST NOT infer that omitted parts were intentionally removed from the production order.

## 4. Coordinate transformation

All transforms MUST be explicit and named by source and destination frame.

The minimum transform chain is:

`Part Local → Sheet Local → Job/Workplane → Machine Setup`

The Nesting result owns the Part Local → Sheet Local placement transform. CAM/setup planning owns the mapping from sheet/job coordinates to machine setup coordinates.

Transforms MUST state units, handedness, axis convention, and whether they include reflection. The transform chain MUST be composable and auditable.

CAM MUST NOT bake machine coordinates into the stored part-local geometry. A machine setup change should not require re-importing or rewriting the CAD source.

## 5. CAM eligibility gate

Before generating operations, CAM MUST validate:
- nesting result is current and references the expected part geometry revisions;
- part profile passed the relevant geometry checks;
- material and thickness are resolved;
- selected orientation is allowed;
- coordinate transforms are complete and non-singular;
- required features and machining faces are sufficiently trusted;
- machine/setup planning has approved the sheet layout for the selected machine where such approval is required.

A nesting result that is geometrically valid is not automatically machine-feasible. Vacuum retention, clamp collisions, travel limits, tool reach and safe Z are separate checks.

## 6. Operation planning inputs

The handoff provides geometry and production context, not pre-decided toolpaths.

CAM planning may derive:
- outer contour operations;
- inner contour operations;
- drilling/boring operations;
- pocket/slot operations when supported;
- tabs/onion-skin/hold-down strategies;
- operation dependencies and sequencing constraints.

Each operation MUST retain references to the part, feature/boundary, geometry revision, material, thickness, setup and selected tool context.

The CAM planner MUST distinguish source-provided features from geometry-derived candidates and user-authored operations.

## 7. Cross-part ordering and hold-down

The initial workflow preference is to cut smaller parts before larger parts to preserve vacuum retention for as long as possible. This is a configurable sequencing preference, not a universal guarantee of stability.

The planner MUST represent explicit dependencies and machine/setup constraints before optimizing travel. Shortest-path optimization MUST NOT violate:
- inner-before-release outer contour dependencies;
- tabs/onion-skin or other retention dependencies;
- safe-height requirements;
- clamps and keep-out constraints;
- tool-change and spindle-state constraints;
- vacuum/hold-down feasibility rules approved for the selected setup.

“Smallest first” requires a documented size metric and tie-breaking policy before implementation. Until defined, it remains a configurable policy hook, not a hard-coded area threshold.

## 8. Operation and toolpath identity

Every CAM operation and resulting Toolpath IR object MUST reference:
- nesting result ID/revision;
- sheet instance ID;
- production part-instance ID;
- Part Definition and geometry revision;
- placement transform snapshot;
- operation parameters and tool/setup snapshot.

Re-nesting may change a part's sheet placement without changing its Part Definition. This invalidates dependent CAM geometry/toolpaths because their sheet transform changed, even if the local part geometry did not.

## 9. Handoff validation and diagnostics

The handoff MUST be validated as a complete package before CAM calculation. Diagnostics must identify the exact part instance, geometry revision, sheet, transform or attribute that failed.

Examples:
- stale geometry revision;
- missing material/thickness;
- unresolved grain direction;
- disallowed orientation;
- missing feature geometry;
- invalid placement transform;
- machine/setup feasibility not evaluated;
- ambiguous face orientation.

No critical diagnostic may be silently downgraded to a warning to permit NC output.

## 10. Acceptance criteria

1. Every placed instance maps to one stable part-instance identity and one part geometry revision.
2. The part-to-sheet transform reproduces the nesting placement.
3. CAM can build sheet-level geometry without reading original CAD files.
4. Material, thickness, orientation and relevant attributes are preserved.
5. Unplaced/excluded parts remain visible to CAM/job planning.
6. Re-nesting invalidates only dependent placement-sensitive artifacts, not unrelated source geometry.
7. Machine-specific vacuum and clamp feasibility is a separate, explicit validation result.
8. Operation dependencies remain available to sequencing and Toolpath IR.
9. Label/traceability identifiers survive the handoff.
10. The package is versioned and diagnosable.

## 11. Open decisions

- Exact machine setup/workplane transform model.
- Definition of “small part” for sequencing.
- Whether CAM receives geometry by immutable resource reference or materialized package payload.
- Machine-specific hold-down feasibility contract.
- Operation strategy defaults by material/thickness/tool.
- Label payload schema and production-order integration.
