# ForgeCore 2.0 — Geometry Kernel Candidate Research

**Status:** Preliminary research; not an Architecture Decision  
**Version:** 0.1  
**Last updated:** 2026-12-20  
**Document class:** Technology research  
**Scope:** Initial public-evidence review of Open CASCADE Technology (OCCT) and CGAL

## 1. Purpose and limitations

This note records an initial review of two candidate technology families named in the Master Plan. It is not a kernel selection, legal opinion, or benchmark report.

Public product pages establish advertised scope and published licensing/platform facts. They do not prove that a candidate passes ForgeCore's geometry fixtures. Exact package versions, dependency licenses, deployment behavior and actual numerical correctness must be verified in a controlled prototype.

## 2. Open CASCADE Technology (OCCT)

### 2.1 Publicly documented scope

The current OCCT documentation describes a C++ platform for 2D/3D geometric modeling, B-rep topology, modeling algorithms, mesh processing, visualization and data exchange. Its documented modeling data includes geometric curves/surfaces and topological entities; its algorithm modules include intersections, projections, shape validation and transformations.

Official documentation:
- [OCCT documentation overview](https://occt3d.com/dev/doc/overview/html/index.html)
- [OCCT modeling algorithms and supported platforms](https://occt3d.com/dev/doc/overview/html/)
- [OCCT project and releases](https://occt3d.com/open-cascade-technology/index.html)
- [OCCT source repository](https://github.com/Open-Cascade-SAS/OCCT)

The public release page lists OCCT 8.0.2 as the latest release at the time of this review. The documentation identifies Windows x86-64 as a supported platform and Visual Studio 2022 as the preferred Windows compiler configuration. These claims must be rechecked against the exact release selected for a prototype.

### 2.2 License evidence

The upstream project describes OCCT as LGPL 2.1 with an additional exception, and also offers commercial licensing/contractual arrangements. The exact license and exception files shipped with the chosen release must be reviewed. LGPL obligations for a proprietary application require a deliberate distribution/linking compliance review; this note is not a legal determination.

References:
- [OCCT upstream license documentation](https://github.com/Open-Cascade-SAS/OCCT/blob/master/dox/introduction/introduction.md)
- [OCCT project license and distribution options](https://occt3d.com/open-cascade-technology/index.html)

### 2.3 ForgeCore fit hypotheses to test

Potential strengths:
- broad B-rep and NURBS-oriented scope for future CAD independence;
- mature topology vocabulary and geometry/modeling algorithms;
- STEP/IGES and related data exchange capabilities;
- Windows x64 support documented by upstream.

Risks/questions:
- whether planar offset/intersection behavior is sufficiently robust for the nesting adversarial fixtures;
- how much adapter complexity is required to isolate OCCT topology and handle semantics;
- whether OCCT's shape-healing behavior can be used without obscuring source fidelity;
- exact runtime/deployment and LGPL compliance obligations for the chosen build;
- whether OCCT is appropriate as the only provider or should be paired with a specialized planar geometry component.

No performance or correctness conclusion is made without fixture results.

## 3. Computational Geometry Algorithms Library (CGAL)

### 3.1 Publicly documented scope

CGAL 6.2.1 documentation describes packages for kernels and predicates, polygons, arrangements of curves, triangulations, meshes, polyhedra and geometry processing. This makes it a relevant candidate for robust planar computational geometry and selected algorithmic services.

Official documentation:
- [CGAL 6.2.1 manual](https://doc.cgal.org/latest/Manual/index.html)
- [CGAL package overview](https://doc.cgal.org/latest/Manual/packages.html)

### 3.2 License evidence

CGAL uses a package-dependent dual-license model. Its official licensing material states that foundational components such as kernels/support are generally LGPL v3+, while many higher-level algorithms/data structures are GPL v3+, with exceptions in both directions. Commercial licenses are available from GeometryFactory.

Therefore, the project name alone is not enough to determine license compatibility. Before adding any CGAL package, ForgeCore must identify the exact package, release, source files, transitive dependencies and license path. If the intended distribution is proprietary/closed-source, GPL package use requires either a compatible product licensing decision or an appropriate commercial license.

References:
- [CGAL official license page](https://www.cgal.org/license.html)
- [CGAL official FAQ](https://www.cgal.org/FAQ.html)
- [CGAL 6.2.1 license documentation](https://doc.cgal.org/latest/Manual/license.html)

### 3.3 ForgeCore fit hypotheses to test

Potential strengths:
- specialized computational geometry data structures and algorithms;
- kernel/predicate choices that may provide exact or filtered robustness for selected operations;
- possible fit as a narrow planar geometry service rather than a universal CAD kernel.

Risks/questions:
- package-by-package GPL/LGPL/commercial licensing complexity;
- whether the required curved-boundary operations (not only polygonal inputs) are covered by packages whose licenses and APIs are acceptable;
- integration cost and data conversion between CGAL and any B-rep kernel;
- memory/performance characteristics on realistic furniture-panel nesting workloads;
- deployment and ABI/toolchain compatibility with the chosen core language.

No package should be approved based only on the CGAL brand or the general license summary.

## 4. Preliminary comparison

| Dimension | OCCT | CGAL |
|---|---|---|
| Primary orientation | General CAD geometry, B-rep, surfaces, modeling and exchange | Specialized computational geometry algorithms/data structures |
| B-rep/NURBS role | Broad native capability | Not a direct general-purpose CAD-kernel replacement |
| Planar nesting role | Must be benchmarked for robust profile operations | Strong candidate for selected polygon/arrangement algorithms; exact curved support must be verified |
| Publicly documented Windows x64 support | Yes, for current documented platform configuration | Build/toolchain validation required for the exact packages and configuration |
| License shape | LGPL 2.1 + exception; commercial option | Package-dependent GPL/LGPL + commercial option |
| Main architectural risk | Broad kernel API leaking into FDM or dominating adapter boundaries | Package/license fragmentation and cross-kernel conversion |
| Current status | Candidate only | Candidate only |

This table is a research orientation, not a scored comparison. “Strong candidate” means relevant enough to test, not proven production suitability.

## 5. Experiments required before any decision

1. Implement the same ForgeCore geometry service adapter surface for each candidate where applicable.
2. Run the complete Geometry and Nesting Verification Matrix mandatory fixture set.
3. Include curved boundaries, concave regions, holes, near-tangent clearance, self-intersections and large-coordinate cases.
4. Compare exact/filtered predicate behavior and tolerance sensitivity.
5. Benchmark realistic panel profiles and optimizer query patterns under identical hardware/build conditions.
6. Verify failure behavior and diagnostic fidelity on invalid geometry.
7. Test a narrow Windows x64 packaging/deployment proof.
8. Inventory exact dependency/package licenses and obtain legal review for the intended distribution model.
9. Record whether a single provider passes all required operations or a split OCCT + specialized planar stack is preferable.

## 6. Preliminary architectural direction

Keep the option open for a **split geometry provider architecture**:
- a general CAD geometry adapter for curves, surfaces, B-rep and exchange;
- a planar computational geometry service for robust profile topology, distance, intersection and clearance;
- one ForgeCore-owned canonical geometry contract shared by both.

This is a hypothesis, not a decision. A split stack is justified only if it materially improves correctness or coverage without creating unacceptable conversion, licensing, deployment or maintenance costs.

## 7. Decision status

**No geometry kernel is selected.** The next valid step is controlled fixture execution and a narrow adapter prototype. Do not add a production dependency or expose candidate-native types in FDM based on this research note.
