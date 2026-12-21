# Desktop UI Framework Spike — ForgeCore 2.0

**Status:** Research; no framework selected  
**Version:** 0.1  
**Date:** 2026-12-21  
**Decision scope:** First Windows x64 desktop shell for BAZIS Viewer alpha

## 1. Decision to make

Choose a desktop shell and viewport integration strategy that can support the first read-only BAZIS Viewer and grow into Nesting/CAM workspaces. This is not a decision about FDM, CGM, geometry kernels or parser implementation.

The shell must handle a large source hierarchy (the inspected B3D sample contains 207,622 Header/Document nodes and 1,197 Model objects), property inspection, 2D contours, a 3D viewport, docking, high-DPI input and Windows packaging.

No framework is approved by this note. A short implementation spike must produce measurable evidence before an ADR selects one.

## 2. Candidates

### A. Rust-native egui + eframe + docking

Evidence:
- egui is a pure-Rust immediate-mode GUI library. Its current documentation describes active development and breaking changes between releases: https://docs.rs/egui/latest/egui/
- eframe is the official framework for native and web egui applications; its native renderer defaults to wgpu: https://docs.rs/eframe/latest/eframe/
- egui_dock provides movable, resizable, dockable tabs and detachable windows: https://docs.rs/egui_dock/latest/egui_dock/
- Current egui 0.37 documentation requires Rust 1.95; current egui_dock 0.23 also depends on egui 0.38 and declares Rust 1.95. The current geometry spike declares Rust 1.88, so the UI must either pin a compatible older stack or explicitly isolate/raise its toolchain baseline. Do not silently change the entire repository MSRV.

Advantages:
- Rust-first integration with existing reader and geometry crates.
- Native desktop rendering through wgpu.
- MIT licensing for egui/egui_dock releases inspected.
- Avoids a mandatory web frontend and browser bridge.

Risks:
- Immediate-mode UI and docking APIs evolve quickly.
- Large tree virtualization, accessibility, mature CAD-style interaction and complex property editors require direct testing.
- Latest release toolchain requirements exceed the current Rust 1.88 baseline.
- A 3D viewport integration strategy still needs to be proven; a GPU renderer existing underneath does not automatically provide CAD viewport behavior.

### B. Tauri 2 + WebView2 frontend + Rust services

Evidence:
- On Windows, Tauri uses Microsoft Edge WebView2; Windows 11 includes it and Tauri's documentation describes installation handling for older supported Windows versions: https://v2.tauri.app/reference/webview-versions/
- Windows development requires Microsoft C++ Build Tools and WebView2 prerequisites: https://tauri.app/start/prerequisites/

Advantages:
- Mature web UI ecosystem for tree virtualization, tables, property panels and docking layouts.
- Rust services can host the existing adapters and domain logic.
- UI can be developed and iterated independently of core Rust crates.
- Web-based 2D/3D preview technologies are available.

Risks:
- WebView2 runtime and frontend/backend bridge become deployment and debugging concerns.
- A CAD viewport must be tested against real GPU drivers, WebGL/WebGPU availability, large meshes and selection/picking needs.
- UI data transfer and large tree updates must be profiled; do not send the full raw 200k-node source tree to the renderer as one unbounded payload.
- Adds a frontend toolchain and a second language ecosystem.

### C. Qt 6 Widgets + Qt 3D

Evidence:
- Qt 6.12 documents Windows 10/11 x86_64 support with MSVC 2022: https://doc.qt.io/qt-6.12/windows.html
- Qt 3D supports near-real-time 2D/3D rendering and lists Windows desktop support: https://doc.qt.io/qt-6/qt3d-index.html
- Qt 3D is available under LGPLv3/GPLv2 or commercial licensing, subject to the selected components and obligations: https://doc.qt.io/qt-6/licensing.html
- Qt Quick 3D is GPLv3 for open-source users or commercial, not LGPLv3; do not assume every Qt 3D-related module has the same license.

Advantages:
- Mature desktop widget and docking ecosystem.
- Strong native Windows support and broad desktop application history.
- Qt 3D has an LGPLv3 route, unlike Qt Quick 3D's GPLv3-only open-source route.

Risks:
- Introduces a substantial C++/Qt application layer and a Rust/C++ FFI boundary.
- Licensing obligations and module-by-module license checks must be completed before adoption.
- Qt 3D and Qt Quick 3D are distinct module choices; the spike must test the actual intended module, not infer capability from product naming.
- Build, packaging and debugging become more complex than a Rust-only shell.

## 3. Initial shortlist

Run the first comparative spike with:

1. **egui/eframe + egui_dock** — tests the Rust-native path and direct reuse of the current Rust core.
2. **Tauri 2 + WebView2** — tests the web UI path and fast delivery of rich desktop panels.

Keep **Qt 6 Widgets + Qt 3D** as a reference/fallback candidate. Add it to the executable spike only if both shortlisted approaches fail a hard requirement or if the project explicitly accepts the C++/Qt integration and licensing cost.

This shortlist is not a final selection. The egui MSRV mismatch is a material issue and must be resolved explicitly during the spike.

## 4. Same workload for both candidates

Build the same small BAZIS Viewer shell using a synthetic, non-proprietary preview fixture with:
- 1,200 model objects;
- a 200,000-node source-navigation hierarchy;
- 10,000 visible tree rows with virtualized scrolling;
- a property inspector with typed values and opaque binary summaries;
- one outer contour with line and analytic-arc source records;
- a selectable triangulated preview mesh with 100,000 triangles;
- camera orbit/pan/zoom, fit-to-view, selection and object highlighting;
- diagnostics panel and source-locator display.

The fixture is synthetic. It measures UI capability only and does not establish BAZIS semantic correctness.

## 5. Measurement and pass criteria

Record build time, packaged size, cold startup, idle memory, peak memory, frame rate, tree-scroll responsiveness, selection latency, property update latency, viewport interaction latency, and behavior on a representative integrated-GPU Windows machine.

Hard gates:
- Windows x64 build and launch from a clean environment.
- No UI freeze when opening or scrolling the large hierarchy.
- Virtualized tree; do not instantiate one widget per source node.
- 3D preview maintains interactive orbit/pan/zoom and selection at the target fixture size.
- Source adapter runs outside the UI rendering path; expensive parsing must not block the UI thread.
- Diagnostics remain accessible and source locators are copyable.
- No renderer or UI framework types leak into FDM, CGM or adapter contracts.
- Dependency licenses and redistributable runtime obligations are recorded.
- Build can be reproduced in CI.

Suggested initial performance targets are provisional: 60 FPS on the viewport fixture where hardware permits, under 250 ms selection-to-highlight latency, and no UI-thread stall above 100 ms during routine tree navigation. Report actual hardware and measurements; do not turn these targets into claims without evidence.

## 6. Implementation boundary

The prototype should consume a small presentation DTO generated from validated adapter observations:
- stable source locator;
- parent/child navigation IDs;
- display label plus label provenance;
- typed raw property summaries;
- contour preview geometry plus approximation metadata;
- optional mesh preview resource;
- diagnostics and source identity.

It must not parse B3D, decode contour blobs, infer FaceA/FaceB or resolve manufacturing semantics in UI code.

The UI must request child pages/visible ranges for large hierarchies. Full raw observation payloads and binary blobs remain in the document/session service and are fetched only when a user expands or selects an item.

## 7. Required outcome

Produce:
- one runnable prototype per shortlisted candidate;
- Windows x64 CI build evidence;
- a side-by-side measurement report;
- a dependency/license report;
- a recommendation with rejected alternatives and migration consequences;
- a follow-up ADR before framework adoption.

Until the ADR is accepted, keep the application shell isolated and do not make UI framework dependencies part of FDM, CGM, BAZIS adapters or geometry provider crates.
