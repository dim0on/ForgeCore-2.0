# ForgeCore 2.0 — Nesting Engine Specification

**Status:** Draft  
**Version:** 0.3  
**Last updated:** 2026-12-20  
**Document class:** Architecture specification  
**Scope:** Machine-independent sheet nesting, geometric feasibility, orientation, constraints and result semantics

## 1. Purpose

This document defines the contract and behavior of the ForgeCore nesting engine for panel and sheet production. Nesting places manufacturing parts on stock sheets while respecting geometry, material, thickness, orientation and process constraints.

The nesting engine is machine-independent. It MUST NOT encode the vacuum-table layout, spindle configuration, tool changer, controller dialect or machine-specific clamping scheme into its core placement algorithm. Machine-specific feasibility is handled by a separate planning/verification layer.

## 2. Goals

The first nesting release MUST support:
- grouping parts by compatible material identity and nominal thickness;
- quantity-aware placement on rectangular stock sheets;
- actual non-rectangular and concave part geometry;
- internal voids/holes under an explicit placement policy;
- configurable rotation domains;
- explicit clearance between parts and sheet edges;
- deterministic validity checks and traceable optimization results;
- user-defined placement constraints and manual locks;
- structured output suitable for CAM handoff and labeling.

It SHOULD support multiple stock-sheet sizes and priorities, partial sheets, and future remnant inventory without making remnant management a prerequisite for the initial release.

## 3. Non-goals

Nesting does not:
- generate toolpaths;
- select cutting tools or feeds/speeds;
- decide machine vacuum zones or spoilboard strategy;
- guarantee hold-down stability on a particular machine;
- alter part source geometry;
- silently repair invalid profiles;
- treat bounding-box packing as final geometric collision validation.

## 4. Inputs

A Nesting Job contains:
- job identity and revision;
- candidate part instances and quantities;
- material identity and compatibility rules;
- nominal thickness;
- stock-sheet definitions and quantities;
- orientation policy per part/group;
- part-to-part and part-to-sheet clearance policies;
- keep-out regions and placement constraints;
- optimization objective and deterministic seed/configuration;
- optional user-locked placements and excluded parts.

Each part instance MUST reference a Part Definition and a specific validated manufacturing-geometry revision. Repeated quantity instances have distinct placement identities but may reference the same part definition and geometry revision.

## 5. Material and thickness grouping

The default grouping key is:
1. normalized material identity (or an explicitly approved compatibility class);
2. nominal thickness with unit and configured tolerance.

Material display names alone MUST NOT be treated as identity. Unknown or unmapped materials remain unresolved and MUST NOT be silently grouped with a known material.

Thickness grouping MUST use an explicit tolerance policy. A sheet and part are compatible only when their material and thickness constraints pass the job's declared rules.

Additional grouping attributes MAY include finish, grain/texture, face requirements, stock grade, color, or process-specific restrictions. These are explicit policy dimensions, not hidden string comparisons.

## 6. Orientation policy

Every part or part group MUST declare one of the following rotation domains:

### 6.1 Fixed orientation

No in-plane rotation is allowed. This is the default for direction-sensitive materials unless a user or validated material rule states otherwise.

### 6.2 Orthogonal rotation

Only rotations in 90-degree increments are allowed. The permitted subset may be further restricted by grain/texture, face, edge or process constraints.

### 6.3 Free rotation

Any in-plane rotation within the configured angular resolution/tolerance is allowed. The implementation MUST state whether this is truly continuous or discretized during search. A discretized search MUST report its angular step and approximation limitations.

Mirroring is a separate transformation and MUST be prohibited unless explicitly permitted by the part/material/process contract. Rotation permission MUST NOT imply mirror permission.

## 7. Geometry and collision model

The engine MUST use validated manufacturing profiles from the Part Geometry contract.

### 7.1 Broad phase and narrow phase

Bounding boxes MAY be used for candidate filtering and acceleration. Final placement validity MUST be evaluated against actual transformed geometry, including concavities and all relevant internal void boundaries.

The geometry engine must account for:
- outer profile boundaries;
- internal holes/voids according to policy;
- part-to-part clearance;
- sheet-edge margin;
- keep-out regions;
- geometric tolerance and approximation error.

### 7.2 Clearance

Clearance is a declared physical quantity, not an implicit offset in pixels or a display setting. It may be specified globally and overridden by material, part class, edge treatment, or operation policy.

The engine MUST document whether clearance is implemented as geometric offsetting, distance predicates, or another mathematically equivalent method. It MUST account for offset failures on tight concave regions and report them.

A placement is valid only when the minimum required separation is satisfied within the declared tolerance. Numerical uncertainty near a threshold MUST result in a conservative invalid/needs-review state, not an optimistic pass.

### 7.3 Internal voids

Internal voids remain part of the part geometry. The default policy is conservative: another part MUST NOT be placed inside a void unless the job explicitly enables void utilization and the engine validates containment, clearance, accessibility and any relevant manufacturing constraints.

Void utilization is a nesting policy; it does not imply the CAM sequence can safely cut the nested part inside the host part's opening.

## 8. Sheet and stock model

A stock sheet has:
- stable stock-definition identity;
- dimensions and unit;
- material identity/compatibility;
- nominal thickness;
- usable boundary and edge margins;
- optional keep-out regions;
- quantity/availability;
- provenance and stock status.

The first release may use rectangular sheets with rectangular usable bounds and optional polygonal keep-out zones. Future stock outlines may be non-rectangular.

The engine MUST distinguish nominal sheet dimensions from usable placement area. Sheet defects, clamps and other excluded regions are represented as keep-out geometry or constraints, not hard-coded machine behavior.

## 9. Placement constraints

The core engine MUST support:
- fixed/locked placement;
- forbidden zones;
- allowed zones;
- edge margins;
- part-to-part clearance;
- orientation constraints;
- separation/grouping constraints where required;
- exclusion of a part instance;
- explicit placement priority/weight.

The user-described small-part placement preference (near sheet centre, or at least 50 mm from the sheet edge) is a configurable policy candidate, not a universal geometric rule. The definition of “small part” and whether the centre preference is soft or hard remain open decisions. It MUST NOT be hard-coded as a fixed threshold.

All constraints MUST declare whether they are hard constraints or soft optimization preferences. Hard constraints cannot be violated by an optimizer. Soft preferences may be traded off and their satisfaction/penalty must be visible in the result.

## 10. Optimization

The optimizer may use heuristic, metaheuristic or exact methods. The algorithm is an implementation choice; the result contract is not.

The job MUST specify the objective or weighted objectives, such as:
- stock-sheet count / material utilization;
- total waste area;
- remnant quality (future extension);
- number of sheets opened;
- total cut length (only when supported by reliable geometry);
- placement stability or production convenience (only through explicit constraints/preferences).

The engine MUST distinguish:
- feasible result;
- optimized/locally improved result;
- proven optimal result (only when the algorithm can establish proof);
- partial result;
- no feasible placement.

It MUST NOT describe a heuristic result as globally optimal without proof.

Determinism: the same inputs, algorithm version, options and seed SHOULD produce the same result. If not, the nondeterministic factors and their impact must be recorded.

## 11. Machine independence and machine-specific planning

Nesting output is a geometric stock layout. It does not own:
- vacuum zones;
- spoilboard geometry;
- clamps, pods or hold-down hardware;
- machine travel limits;
- tool reach;
- controller behavior.

A downstream machine/setup planning stage MAY evaluate the layout against vacuum zones, clamps and machine constraints. It may request a re-nest or mark placements infeasible, but MUST NOT mutate the generic nesting result invisibly.

This separation permits the same geometric layout to be evaluated against different machines and fixtures.

## 12. Result model

A Nesting Result MUST contain:
- nesting job ID and input revision/fingerprint;
- algorithm/provider name and version;
- complete option/constraint snapshot;
- sheet instances and stock references;
- placed part instances with stable placement IDs;
- each placement transform in sheet coordinates;
- selected rotation and mirror state;
- validation results and diagnostics;
- unplaced part instances and reasons;
- objective values and utilization/waste metrics with calculation method;
- geometry revision references;
- creation timestamp and provenance.

A result MUST preserve manual locks and identify which placements are user-authored versus optimizer-generated.

A placement MUST be reproducible from its part-local geometry and explicit transform. The part-local geometry MUST NOT be rewritten to match sheet coordinates.

## 13. Labels and traceability

Nesting MUST produce label data for each physical part instance even though labels are applied manually in the current workflow.

Label data SHOULD include:
- stable part-instance/placement ID;
- human-readable part number/name;
- project/order reference;
- material and thickness;
- quantity/instance index;
- sheet and nesting-job reference;
- orientation/grain indicator where relevant;
- geometry or production revision;
- optional QR/barcode payload derived from a stable identifier.

A label identifier MUST NOT depend only on a display name or sheet coordinate. Moving a part during re-nesting creates a new placement revision but should preserve the underlying part-instance identity where the production job semantics allow it.

## 14. Remnant inventory extension

Remnant inventory is not required for the first release. The stock model SHOULD nevertheless distinguish:
- virgin stock;
- remnant stock;
- reserved stock;
- consumed stock;
- unavailable/quarantined stock.

Future remnant records will require an exact remaining usable polygon, material/thickness identity, source sheet/job lineage, and damage/keep-out regions. Do not represent a remnant as merely width × height when its usable boundary is irregular.

## 15. Acceptance criteria

The nesting contract is ready for implementation only when fixtures demonstrate:
1. material/thickness grouping follows explicit identity and tolerance rules;
2. fixed, 90-degree and free-rotation policies are respected;
3. mirror is prohibited unless explicitly enabled;
4. concave profiles and internal voids are checked using actual geometry;
5. clearance and sheet margins are verified geometrically;
6. invalid/open/ambiguous profiles are rejected or isolated with diagnostics;
7. hard constraints are never traded away by optimization;
8. soft preferences are reported and scored;
9. result transforms reproduce the exact placements;
10. machine-specific vacuum/clamp constraints remain outside the core engine;
11. unplaced items and causes are explicit;
12. label data retains stable traceability;
13. remnant support can be added without changing the meaning of virgin stock layouts.

## 16. Open decisions

- Nesting algorithm and optimization strategy.
- Default clearance and tolerance policy by material/process.
- Definition and policy strength of “small part”.
- Whether and when void utilization is allowed.
- Angular resolution for free rotation.
- Whether grain direction is a continuous vector or discrete axis in initial release.
- Stock-sheet inventory and purchasing integration.
- Remnant geometry and reuse policy.
- Multi-sheet objective weighting.
- Whether machine/setup planning may propose automatic re-nesting.

## 17. Import and geometry eligibility gate

Nesting accepts only a Part Definition and a specific manufacturing-profile revision whose source/import lineage is available. The [CAD Import Contract](CAD_IMPORT_CONTRACT.md) defines source mapping and import fidelity; the [Canonical Geometry Model](CANONICAL_GEOMETRY_MODEL.md) defines representation quality and geometry validity.

Before a part instance is admitted to an automatic nesting run, the input validation stage MUST verify:
- source units and all transforms affecting the manufacturing profile are resolved;
- material identity and nominal thickness are known or explicitly assigned through an approved job override;
- the outer boundary and internal void hierarchy are validated for the declared planar manufacturing frame;
- the profile geometry revision is immutable and all source/derivation references resolve;
- geometry representation quality and semantic confidence satisfy the configured nesting policy;
- approximation error is bounded and sufficiently smaller than the applicable clearance/decision margin;
- no unresolved blocking import or geometry diagnostic affects the profile.

The default policy MUST reject or quarantine profiles with unknown units, opaque manufacturing boundaries, invalid/self-intersecting loops, ambiguous outer/inner loop classification, unbounded approximation error, or unresolved source-to-profile mapping.

An explicitly approved manual override may admit a profile for a restricted workflow, but the override must record actor, reason, scope, timestamp and the exact geometry revision. It cannot convert an opaque/inferred/approximate representation into verified source geometry.

Nesting results MUST carry the import revision, source artifact fingerprint, profile revision and CGM geometry revision for every placed/unplaced part instance. If any dependency changes, the result becomes stale and cannot be reused for CAM release without revalidation.

The import eligibility gate is independent of the geometry provider. It evaluates ForgeCore quality/confidence/diagnostic contracts, not provider-specific success flags.

## 18. Physical face orientation and reversible placement

In-plane rotation and physical face orientation are independent placement dimensions. A placement MUST record both.

### 18.1 Face model

Each Part Definition exposes stable physical face identities (initially Face A and Face B) and face-dependent attributes such as laminate/veneer/foil/finish, texture/grain direction, appearance and restrictions. The stock definition may also declare its usable face(s), finish and directional constraints.

The nesting engine MUST NOT infer that both faces are equivalent when one face's data is absent. Face state is one of:
- `equivalent` — verified equivalent for the properties and operations relevant to the job;
- `asymmetric` — known differences exist;
- `unknown` — insufficient evidence; conservative policy applies.

### 18.2 Allowed face orientation policy

Each part instance or compatible group declares a face-orientation policy, separately from its in-plane rotation domain:
- `face_a_up_only`;
- `face_b_up_only`;
- `either_face_allowed`;
- `operator_choice_required`;
- `unknown_blocked`.

The selected placement records which physical face points toward the sheet's designated top/reference side. The sheet's reference side and stock-face semantics must be explicit. A non-two-sided material or a face-specific finish may force one orientation. A reversible material does not automatically make face-bound machining reversible.

### 18.3 Physical flip transformation

A physical flip is a placement/setup transformation that exchanges which physical face is presented upward. It MUST NOT be represented merely by toggling a display flag or by silently mirroring the part's manufacturing geometry.

The transformation record includes:
- stable part-instance and placement revision;
- prior and resulting face-up identities;
- flip axis/operation and resulting 3D orientation transform;
- sheet reference side;
- source face mapping and grain/texture direction after transformation;
- operator or optimizer origin, timestamp and reason;
- revalidation results and affected downstream artifacts.

A flip is not equivalent to an arbitrary 2D mirror. In-plane mirror remains separately prohibited unless the part/material/process explicitly permits it.

### 18.4 Manual flip after nesting

The operator MAY flip an already placed part to its opposite physical face without rebuilding the entire nesting job, provided the resulting placement is revalidated. The action creates a new placement revision; it does not overwrite the previous layout state.

The system MUST re-evaluate:
- face-specific finish/laminate/veneer and stock-face compatibility;
- grain/texture direction and directional restrictions;
- face-bound machining features and operation accessibility;
- whether the required operations are supported from the selected machine setup;
- fixture, hold-down and handling constraints in the downstream machine/setup planner;
- labels, orientation indicators and CAM handoff metadata.

If any required check fails or is unresolved, the flip is rejected or left in an explicit `needs_review` state. It MUST NOT silently preserve an invalid CAM release. A valid flip invalidates/requires regeneration of dependent CAM plans, simulations and NC artifacts whose face/setup assumptions changed. Geometry-only nesting collision checks may be reused only when the planar footprint and transform equivalence are proven unchanged.

### 18.5 Nesting result and labels

Every placement MUST record:
- in-plane rotation;
- physical face-up identity;
- whether a physical flip was applied relative to the part reference orientation;
- face policy and validation status;
- orientation transform and revision.

Part labels and layout annotations SHOULD visibly distinguish face A/B and flip state using configurable text/symbol conventions. Label data must not rely on color alone.

## 19. Face-aware acceptance criteria

The verification suite must demonstrate:
1. asymmetric face finishes are preserved and prevent invalid face-up choices;
2. missing face metadata is treated as unknown, not equivalent;
3. face-specific operations remain bound to their physical face after rotation and flip;
4. physical flip is not conflated with 2D mirror;
5. grain/texture direction is transformed correctly;
6. manual post-nesting flip creates a new placement revision and retains prior history;
7. flip revalidates stock-face, finish, machining access and machine/setup constraints;
8. dependent CAM/simulation/NC artifacts become stale when face assumptions change;
9. labels expose face orientation unambiguously.



## 20. Implementation sequence and verification authority

The staged implementation sequence is defined in [NESTING_IMPLEMENTATION_PLAN.md](NESTING_IMPLEMENTATION_PLAN.md); executable acceptance scenarios are enumerated in [NESTING_ENGINE_VERIFICATION_MATRIX.md](../verification/NESTING_ENGINE_VERIFICATION_MATRIX.md).

The first implementation slice is intentionally narrower than the full contract: validated planar panel regions, rectangular stock, material/thickness compatibility, fixed and orthogonal orientations, explicit clearance, deterministic feasible placement, independent result verification and traceable unplaced items. Free-angle optimization, remnant reuse, void utilization and machine-specific hold-down planning are deferred.

The initial first-fit placer is a deterministic feasibility baseline, not an optimization guarantee. Candidate generation and geometry narrow-phase validation are separate interfaces. A result is feasible only after independent verification against the immutable input snapshot. The verification matrix is a plan; it does not imply implementation or passing fixtures.

## N0 eligibility report contract

The first N0 output is a deterministic eligibility report, not a layout or placement. The machine-readable contract is [nesting-eligibility-report.schema.json](../../schemas/nesting-eligibility-report.schema.json). It pins the exact input snapshot ID, revision and fingerprint; validator identity/version; overall state; per-occurrence state and requested quantity; exact planar-region resource revision; and diagnostic references/details.

The shared diagnostic vocabulary is [forgecore-diagnostic.schema.json](../../schemas/forgecore-diagnostic.schema.json). Diagnostics identify a stable code, domain, severity, subject/revision, evidence references, blocking actions and remediation. A warning does not automatically block Nesting; a diagnostic with `nesting` in `blocking_actions` does. N0 must never mark an occurrence eligible when a required input is unresolved, stale, unsupported or indeterminate.

Synthetic report fixture: `verification/fixtures/nesting-n0/blocked-unresolved-face-mapping.json`. It demonstrates a blocked result only; it is not output from a production N0 validator.

## N0 input safety gates — stock and source diagnostics

The N0 eligibility gate consumes both part-side and stock-side orientation semantics. A Part Definition's Face A/B mapping and face-up policy do not, by themselves, establish which physical face of a decorated stock sheet is upward. Stock Definition therefore carries a face state and a separate mapping state. Unknown/ambiguous stock-face mapping blocks the occurrence when compatible material/thickness stock exists; equivalent stock faces may explicitly declare mapping not applicable.

The FDM job snapshot may carry structured source diagnostics. Any source diagnostic whose `blocking_actions` includes `nesting` must be propagated into the N0 report and prevent eligibility. Severity alone is not a substitute for an explicit action scope; downstream consumers must honor the blocking action list.

## Exact FDM Part Profile resolution

Before an occurrence can become eligible, N0 resolves the exact FDM Part Profile resource named by the job snapshot, including revision and content fingerprint. The resolved profile is checked against the snapshot projection: Part Definition ID/revision, material, nominal thickness, physical Face A/B mapping and face state, grain semantics, and the exact nesting-region resource reference. A missing/stale profile resource is indeterminate; a mismatch or invalid profile is blocking. The snapshot projection is not accepted as a substitute for the referenced FDM profile.
