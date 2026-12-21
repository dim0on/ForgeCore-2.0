# ForgeCore 2.0 — First Executable Prototypes Plan

**Status:** Proposed implementation plan  
**Version:** 0.1  
**Last updated:** 2026-12-21  
**Purpose:** Turn the manufacturing-first architecture into incrementally testable desktop software without waiting for the entire platform.

## 1. Delivery policy

ForgeCore development must proceed on two synchronized tracks:

1. **Core track:** source adapters, FDM, CGM, geometry services, Nesting and CAM contracts.
2. **Application track:** executable tools that exercise those contracts against real files and expose results for human inspection.

A specification or schema is not counted as an application capability. A prototype is considered executable only when it can be built, launched, supplied with an input, and inspected by a user or automated test.

The first prototypes are vertical slices, not disposable mockups. Their domain and service boundaries should be retained when the UI evolves.

## 2. Prototype sequence

### P0 — BAZIS inspection CLI (integration gate)

**Purpose:** Prove that the strict native reader, semantic adapter and source-bound validator work together on a real user-supplied B3D file.

Deliverables:
- Run `bazis-semantic-observe` on a real B3D sample.
- Validate the emitted observation envelope and source SHA-256.
- Compare structural aggregates against the independently recorded sample observations.
- Preserve the source file unchanged and keep private source geometry out of the repository.
- Record exact toolchain, command, adapter version, output hash and validation report.

Acceptance:
- The Rust CLI—not a Python reimplementation—successfully reads the sample.
- The semantic validator accepts the emitted output.
- Expected aggregate counts reconcile, or every discrepancy is explained and tested.
- No unsupported manufacturing semantics are promoted.

Current blocker: the working environment used for the previous inspection did not contain Cargo/Rust. CI synthetic tests do not replace this real-file integration gate.

### P1 — BAZIS Viewer alpha

**Purpose:** First user-visible ForgeCore application. Inspect a real B3D model without editing or manufacturing execution.

Minimum user workflow:
1. Launch the desktop application.
2. Open a local B3D file.
3. Display source identity, file hash, adapter identity and diagnostics.
4. Browse the Model and FurnList hierarchy.
5. Select an object and inspect raw typed fields and source locator.
6. Show panel/profile contours where decoded and supported.
7. Display a 3D preview only for geometry whose coordinate and transform interpretation is sufficiently established.
8. Mark unknown, unsupported and viewer-derived interpretations visibly; never label them as verified manufacturing facts.

Required panels:
- Model tree / FurnList tree (backed by the UI-independent paginated presentation model in [BAZIS_INSPECTOR_PRESENTATION_MODEL.md](../architecture/BAZIS_INSPECTOR_PRESENTATION_MODEL.md)).
- Object properties and raw source fields.
- 2D contour inspection.
- 3D viewport (initially capability-gated).
- Diagnostics and provenance.

Explicit exclusions:
- No editing or saving back to BAZIS.
- No automatic FaceA/FaceB assignment.
- No inferred units, texture direction, physical flip or machining intent.
- No production FDM conversion from unverified source semantics.
- No hardware editing workflow.

Acceptance:
- Opens the supplied real sample through the Rust adapter.
- Tree counts and object selection reconcile with adapter output.
- Selecting an object exposes its exact stable source locator and raw fields.
- Contour display preserves analytic source records and reports any tessellation tolerance used for preview.
- Unsupported geometry is diagnosed rather than silently omitted.
- Reopening the same file yields deterministic hierarchy and diagnostics.
- The original file is never modified.

### P2 — Nesting MVP alpha

**Purpose:** First production-oriented workflow using validated planar parts.

Minimum user workflow:
1. Open a normalized ForgeCore job.
2. Review parts, material, thickness, dimensions, face/finish/grain status and eligibility.
3. Choose compatible rectangular stock.
4. Generate a deterministic baseline layout.
5. Inspect placements and unplaced-part diagnostics.
6. Manually rotate or physically flip a selected part where policy permits.
7. Re-run independent verification.
8. Export a versioned nesting result and label data.

Initial scope:
- Rectangular stock.
- Validated planar outer/inner contours.
- Material and thickness compatibility.
- 0°/90° orientation baseline.
- Explicit part-to-part and part-to-sheet clearances.
- Stable part/placement IDs.
- Face/grain policies only when verified.
- Independent verification separate from the placement algorithm.

Deferred:
- Free-angle optimization.
- Remnant inventory.
- Automatic vacuum/clamp planning.
- CAM sequencing and NC output.
- Automatic semantic repair of invalid geometry.

Acceptance:
- Deterministic output for the same immutable input snapshot and options.
- Every placement passes independent geometry, clearance, bounds, orientation and accounting checks.
- Invalid or unresolved parts remain unplaced with explicit reasons.
- Manual placement edits create a new revision and invalidate dependent artifacts.

### P3 — CAM Toolpath Inspector alpha

**Purpose:** Inspect machine-independent toolpath data before postprocessor implementation.

Minimum user workflow:
1. Open a Toolpath IR artifact.
2. Browse toolpaths, operations and ordered events.
3. Inspect each motion's role, interpolation geometry and effective process parameters.
4. Distinguish rapid, approach, plunge, cutting, lead, link, retract and reposition moves.
5. Inspect line, arc and helix geometry without silently flattening arcs.
6. View tool, feed, spindle, coolant and other process events.
7. Review import confidence, diagnostics and provenance.

Acceptance:
- Motion order is stable and explicit.
- Motion role is separate from geometric interpolation.
- Feed/spindle inheritance and local overrides are inspectable.
- Unsupported geometry or event types remain visible as unsupported/opaque.
- NC generation is blocked when required semantics are unresolved.

## 3. Application architecture for the prototypes

Start as a modular monolith with independently testable libraries and one desktop shell. Do not create a separate process or executable for every conceptual application yet.

The first application should consume the same adapter/service contracts that automated tests use. UI code must not parse B3D directly or duplicate semantic interpretation.

Required boundaries:
- **Application shell:** windows, commands, docking/layout, file dialogs and user interaction.
- **Document/session service:** open/close source, maintain immutable source identity, manage derived inspection state.
- **Adapter boundary:** invoke versioned BAZIS reader/semantic adapter and validate its output.
- **Presentation models:** tree nodes, property rows, contour previews and diagnostics; no source-format parsing.
- **Viewport boundary:** receives canonical preview geometry, never vendor parser nodes.
- **Core libraries:** remain independent of UI framework and operating system wherever practical.

## 4. UI technology decision gate

The current Master Plan deliberately leaves the UI framework open. Do not silently make a permanent framework choice inside the parser or domain crates.

The current candidate research and comparative workload are recorded in [DESKTOP_UI_FRAMEWORK_SPIKE.md](../research/DESKTOP_UI_FRAMEWORK_SPIKE.md). Before P1 implementation, run a small time-boxed desktop-shell spike against the actual Windows x64 target. Evaluate at least two viable approaches against:
- native Windows packaging and deployment;
- stable 2D/3D viewport integration;
- docking and multi-panel layouts;
- large object-tree performance (the supplied sample has over 1,000 model objects and more than 200,000 source nodes);
- high-DPI behavior and input handling;
- keyboard shortcuts and accessibility;
- file dialogs, drag-and-drop and clipboard;
- automated UI testing and crash diagnostics;
- licensing, maintenance and replacement cost.

The spike must render a hierarchy, property inspector, contour preview and a basic 3D scene from a prepared canonical preview fixture. It must not embed BAZIS parsing into the UI.

Record the result in an ADR before adopting the framework for the application shell. Keep the prototype small enough that a rejected framework can be replaced without rewriting FDM, CGM or adapters.

## 5. Delivery gates and reporting

Every prototype milestone must report:
- source commit and build instructions;
- supported input formats and exact tested sample identity;
- automated test results;
- real-file test status separately from synthetic fixture status;
- known limitations and unresolved semantics;
- reproducibility information;
- screenshots or a short capture from the running application when available.

Use these labels consistently:
- **Implemented:** code exists.
- **Build-verified:** target build completed.
- **Fixture-verified:** synthetic tests passed.
- **Real-file-verified:** tested against an identified real source file.
- **Production-validated:** reviewed against controlled shop requirements and acceptance evidence.

These labels are not interchangeable.

## 6. Immediate implementation order

1. Close the P0 real-file Rust CLI integration gate.
2. Run the P1 UI framework spike on Windows x64 and record an ADR.
3. Build the BAZIS Viewer alpha around the existing semantic adapter.
4. In parallel, continue CGM/Nesting N0 prerequisites and N1 geometry adversarial tests.
5. Start P2 only when a validated planar FDM/CGM input can be produced end-to-end.
6. Start P3 when the Toolpath IR has a concrete serializable fixture and validator.

The application track must not wait for all future 3D CAD, hardware, CAM and postprocessor decisions. Conversely, a visible preview must not be presented as proof of manufacturing correctness.


## 7. P0 local execution support

The existing `.github/workflows/bazis-profile-registry.yml` validation workflow now includes a Windows x64 job. It builds the standalone `bazis-semantic-observe` CLI, runs the adapter tests, and packages the executable together with the source-bound Python validator and JSON Schema as a short-lived workflow artifact. Keeping this job in the established PR workflow ensures it runs before the new workflow file is merged into the default branch and avoids duplicate builds.

This artifact is intended to let the owner run the real B3D sample locally without installing Rust. The source B3D file is not uploaded to GitHub by the workflow. The artifact is not considered available until a successful workflow run publishes it. The generated observations may contain proprietary model properties and geometry blobs; they must be reviewed before sharing.



## 8. P1 presentation-model foundation

A UI-independent Rust crate now provides the first Viewer-facing presentation boundary: `crates/bazis-inspector-model/`. It indexes source locators, validates parent/relationship integrity and declared child counts, and serves bounded tree pages. Ordinary row summaries do not copy blob base64 payloads; raw values are available only by explicit locator request.

This is not yet a graphical Viewer. It removes the need for the UI framework to parse B3D or eagerly materialize the full 200k-node source hierarchy. The crate's CI test gate is included in the BAZIS intake workflow and must pass before it is marked fixture-verified.
