# BAZIS and C3D Modeler — public evidence and ForgeCore implications

**Status:** Research note; public-source evidence only  
**Date:** 2026-12-21  
**Scope:** Publicly documented relationship between BAZIS and C3D, and implications for import/geometry architecture  
**Confidence:** High for the documented product relationship and published capabilities; limited for the exact internal behavior of any particular BAZIS build or native project file

## 1. Executive findings

1. C3D Labs identifies **C3D Modeler** and **C3D Converter** as products deployed at BAZIS-Center. The published customer story is dated 2024-05-13.
2. The same source describes C3D use for complex-shaped furniture elements, curved elements, shaped panel-face/edge machining, hardware geometry, and early model analysis.
3. BAZIS-Mebelshchik's 2025 quick-start manual documents a user-facing **Use C3D kernel** option. It says this setting controls C3D use in the module and names groove construction, 3D boolean operations, intersection-check accuracy, and performance for models with many grooves as affected areas.
4. C3D's 2026 developer manual describes Modeler as a B-rep geometry kernel with geometric/topological objects, object/element attributes, construction history, polygonal representation, and APIs. It separately documents C3D Converter and a C3D model format.
5. These sources do **not** prove that every BAZIS module, every operation, or every native file revision uses C3D. Nor do they prove that BAZIS native files are directly readable by the public C3D SDK, that the BAZIS integration DLL is redistributable, or that ForgeCore has a license/API route to invoke the same kernel.

## 2. Primary sources

### 2.1 C3D Labs customer story — BAZIS-Center

- URL: https://c3dlabs.ru/blog/customer-stories/vedushchiy-rossiyskiy-razrabotchik-programmnogo-obespecheniya-dlya-predpriyatiy-mebelnoy-otrasli-baz/
- Published: 2024-05-13.
- C3D Labs lists the deployed products as **C3D Modeler** and **C3D Converter**.
- The story describes use cases including curved/complex furniture geometry, shaped machining of panel faces and edges, original hardware geometry, and early model analysis.
- It reports that the transition to C3D in design modules enabled features such as local sections and improved geometric construction/display quality.
- The source says the relationship began approximately 12 years earlier (consistent with the 2012–2013 public history).

### 2.2 BAZIS-Mebelshchik quick-start manual (2025)

- URL: https://s3-cold.bazissoft.ru/documentation/ru/BazisQuick_start.pdf#page=48
- Section 3.6.10, printed page 46.
- The **Use C3D kernel** option controls use of the C3D mathematical kernel in the module.
- Documented effects: reducing artifacts in groove construction and 3D boolean operations; improving accuracy of 3D intersection checks; improving performance for models with many grooves.
- The manual also warns that higher geometric accuracy requirements can cause display errors in models built earlier.
- This is particularly important evidence: C3D use is configurable at least in the documented module/build, so a blanket assumption that every object/operation is always C3D-derived would be incorrect.

### 2.3 C3D Labs developer manual (2026)

- URL: https://c3dlabs.ru/source/documents/2026/09-C3D_Manual_Russian.pdf
- Relevant chapters: C3D Modeler (B-rep construction, operations, curves, surfaces, topology, model objects, format, attributes); C3D Converter; C3D B-Shaper; C3D Solver.
- The manual describes C3D Modeler geometry as B-rep, with polygonal representation also supported.
- It documents construction history, geometric and topological objects, attributes on model objects and individual elements, triangulation, projections, inertia properties, and collision detection.
- The C3D Toolkit is modular: Modeler, Solver, Converter, Vision, and B-Shaper are distinct modules. The 2026 manual additionally documents other toolkit modules.
- The manual documents a C3D model format. The existence of that format does not establish that a BAZIS native document is itself a raw C3D model file or that the format is a public interchange contract for BAZIS.

### 2.4 Historical corroboration

- C3D Labs customer page: https://c3dlabs.ru/customers/bazis-center/
- ASCON announcement, 2013-01-25: https://ascon.ru/news/2013/01/25/geometricheskoe-yadro-c3d-kompanii-askon-licenziroval-razrabotchik-mebelnyh-sapr-firma-bazis-centr/
- C3D Labs/BAZIS-Center integration story: https://www.sapr.ru/article/26701
- These sources corroborate the long-running relationship and early integration. The 2024 customer story and 2025 BAZIS manual are more useful for current architecture implications.

## 3. What this means for ForgeCore

### 3.1 Keep the geometry boundary kernel-neutral

ForgeCore must not make C3D classes, handles, topology ordinals, or file-format objects part of FDM or CGM's public contract. C3D may be evaluated as an optional provider/adapter, but canonical identities, coordinate frames, units, tolerances, geometry resources, and diagnostics remain ForgeCore-owned.

### 3.2 Separate geometric extraction from furniture semantics

C3D can describe shape and topology, and its element attributes/history can carry additional information. That does not automatically supply ForgeCore's furniture-production semantics. The importer must separately map:
- physical FaceA/FaceB and face-specific finish stacks;
- perimeter loops, boundary segments, edge treatments and edge materials;
- holes, grooves, pockets, shaped milling, and their manufacturing intent;
- grain/texture and physical flip semantics;
- material, stock, part identity, assembly occurrence and source relationships;
- operation intent versus resulting geometry.

No face identity or manufacturing operation may be inferred solely from B-rep face order, topology index, display color, or geometric normal.

### 3.3 Preserve more than tessellation

Where the source actually exposes it, import and preserve:
- analytic curves and their parameterization;
- surfaces and B-rep topology;
- face/edge/vertex attributes with exact source locators;
- construction history and operation parameters;
- source units, coordinate systems, transforms and tolerances;
- polygonal display/analysis representations as derived resources, not replacements for authoritative geometry.

If only a mesh or rendered preview is available, mark it as such. Do not silently promote it to manufacturing-grade geometry.

### 3.4 Treat C3D usage as a source capability, not a global truth

Because the BAZIS manual documents a configurable C3D option, the intake model should record observable source capabilities/configuration when evidence exists:
- BAZIS product/module/version/build;
- whether C3D use was enabled, disabled, or unknown for the relevant module/session;
- source file family/version and import/export route;
- geometry representation actually observed (native opaque payload, B-rep, analytic curves, mesh, 2D contours);
- whether geometry was exported by BAZIS or decoded from a native source.

If the setting cannot be observed from the file or an authoritative export, use **unknown**. Do not infer the setting from file extension, geometry quality, or the presence of a 3D model.

### 3.5 Do not assume direct SDK reuse is available

A C3D integration in BAZIS does not grant ForgeCore rights to use C3D. Before considering a C3D-backed production provider, verify:
- commercial license availability, redistribution/deployment rights, and target-platform coverage;
- supported API and SDK version, language/ABI requirements, and build/runtime dependencies;
- whether the SDK can open the exact BAZIS-originated geometry representation or only its own C3D model format;
- whether any BAZIS bridge/interface DLL is private, version-locked, or contractually restricted;
- concurrency, thread-safety, process isolation, crash containment and deterministic behavior;
- exact geometric tolerance/precision contracts and supported curve/surface/topology operations;
- independent verification and cross-provider portability.

Until these are proven, C3D remains a source-system fact and a research candidate, not a ForgeCore dependency.

## 4. Recommended investigation sequence

1. **Native-file correlation:** use authorized BAZIS sample files from multiple versions and controlled exports; correlate source records with geometry outputs, without assuming that opaque blobs are C3D serialization.
2. **Representation inventory:** determine which BAZIS file families contain analytic curves, surfaces, topology, meshes, operation history, or only opaque payloads.
3. **Controlled geometry cases:** create simple panel, curved edge, pocket, groove, through-hole, local section, and shaped face/edge milling cases; vary the C3D option where the module permits it; compare exported geometry and observable records.
4. **C3D SDK feasibility:** evaluate licensing and a minimal independent SDK proof-of-concept only if a legitimate SDK is available. Do not reverse engineer private ABI or bypass licensing.
5. **Adapter design:** keep BAZIS source adapter, C3D geometry provider, and ForgeCore canonical geometry conversion as separate bounded components.
6. **Independent checks:** compare imported bounds, topology, curves, volumes/areas, and manufacturing feature positions against independent BAZIS exports or a second geometry engine.

## 5. Explicit non-conclusions

This research does not establish:
- that all current BAZIS geometry is stored as C3D B-rep;
- that .b3d, .f3d, or any other BAZIS file is a native C3D format;
- that C3D Modeler construction history is preserved in BAZIS native files;
- that C3D topology indices are stable across edits or versions;
- that C3D attributes encode FaceA/FaceB, edge banding, grain, or machining semantics in a known schema;
- that ForgeCore may redistribute or invoke C3D under the BAZIS license;
- that C3D should replace the isolated iOverlay/iCurve N1 experiment.

## 6. Architecture disposition

**No change to the current geometry-provider decision:** no production geometry kernel is selected. Continue the isolated planar N1 validation work. Add C3D as a separately evaluated future 3D/provider and BAZIS geometry-intake research track. The canonical FDM/CGM contracts remain kernel-independent.
