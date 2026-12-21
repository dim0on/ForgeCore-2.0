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


## 7. Additional technical and licensing evidence — 2026-12-21

### 7.1 Published BAZIS integration architecture (2024 article)

The 2024 integration article gives unusually useful implementation detail:
- BAZIS was written in Delphi while C3D Modeler is a set of C++ classes and global algorithms describing B-rep models.
- BAZIS-Center developed an intermediate C++ interface DLL. The article describes abstract classes used from Delphi through a VMT-compatible interface and exports a single function to obtain the main interface.
- The described geometry workflow builds base solids in C3D from input data, triangulates them for visualization, and uses the C3D operations `ExtrusionSolid`, `EvolutionSolid`, and `BooleanResult` in the documented integration path.
- The article also notes historical integration issues: API organization and dispersed 2D functions, among other engineering concerns.

Source: https://www.sapr.ru/article/26701 and the reproduced 2024 article PDF: https://cdn.bazissoft.ru/web/static/images/Statji/sapr/2024/2024_06_sapr.pdf#page=8

This confirms that a dedicated application bridge existed; it does **not** make that bridge a public ForgeCore API. Do not bind ForgeCore to undocumented DLL exports, compiler-specific VMT layout, or BAZIS-private interfaces.

### 7.2 C3D licensing is a material product constraint

C3D Labs' current developer licensing page describes annual commercial and corporate licenses. The commercial-product model includes a base annual fee and royalties; the published typical range is 2–7% of end-product sales, with 25–30% stated for products/modules whose functionality is effectively based almost entirely on C3D Toolkit. Corporate licensing is separately negotiated and can be structured without sales royalties. The agreement and activation key govern use.

The 2025 C3D Labs FAQ says Toolkit is delivered as dynamic libraries plus C++ headers/link files; it also describes C++ as the native API and C# wrappers. It distinguishes the kernel from application-level business logic. Thus C3D is technically plausible but not a free drop-in dependency, and commercial viability must be reviewed before any provider selection.

Sources:
- https://c3dlabs.ru/company/licensing/
- https://c3dlabs.ru/blog/products/otvety-na-samye-populyarnye-voprosy-potentsialnykh-polzovateley-c3d-toolkit/ (2025-10-02)

### 7.3 C3D serialization formats are not proof of BAZIS file compatibility

The C3D developer documentation describes its own serialized model format with compact and extended variants. Compact storage is read as a whole; extended storage includes a model tree/index and allows selective object access. The C3D Converter documentation describes importing external formats into C3D model objects.

These are C3D Toolkit capabilities. There is no evidence in the reviewed public sources that BAZIS `.b3d`, `.f3d`, or other native project files are byte-for-byte C3D compact/extended files. The BAZIS native readers must continue to be treated as BAZIS-specific formats unless controlled binary evidence proves otherwise.

Sources:
- https://c3dlabs.ru/c3ddoc/MODELER/C3D_FORMAT/subsections/RU/Format_for_storing_geometric_model.html
- https://c3dlabs.ru/c3ddoc/CONVERTER/subsections/RU/C3D_Converter_plugins.html
- https://c3dlabs.ru/blog/tech-tips/kak-opределить-состав-importированnoy-modeli-instrumentami-c3d-converter/ (2020-07-03)

### 7.4 Updated disposition

C3D should be tracked as a credible optional 3D geometry provider and as a likely component of some BAZIS geometry workflows. It is not currently a selected dependency. The immediate ForgeCore priority remains independent canonical geometry contracts and the isolated N1 planar spike. A future C3D feasibility spike should start only with a valid evaluation license and a representative, legally shareable BAZIS geometry case.
