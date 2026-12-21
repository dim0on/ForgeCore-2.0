# Production Workflow Requirements — Initial Shop Profile

**Status:** Draft / captured from production discovery  
**Version:** 0.1  
**Scope:** Initial machine, nesting, CAM, and source-system requirements for ForgeCore 2.0  
**Parent:** \`docs/product/MANUFACTURING_FIRST_SCOPE.md\`

## 1. Purpose

This document records the first known production environment and operator requirements. It is a discovery baseline, not a claim that controller dialects, machine limits, or safety behavior have already been verified.

The initial target is to reduce manual work currently split across BAZIS CNC, ArtCAM, and RhinoCAM by providing a consistent intake → nesting → CAM → verification → NC release workflow.

## 2. Initial machine profiles

### 2.1 WoodTec 2030

- Machine: WoodTec 2030 nesting router.
- Controller/software: NCStudio 5.5.60.
- Automatic tool changer: not present.
- Output expectation: G-code accepted by the current machine setup.
- Tool changes, if needed, must be represented as an operator-mediated workflow appropriate to this machine; do not emit automatic tool-change behavior unless explicitly validated.

### 2.2 Custom router

- Machine: custom-built CNC router.
- Controller: PathMaster, from a Russian developer.
- Automatic tool changer: present.
- Output expectation: G-code accepted by the current machine setup.
- Tool-change behavior must be defined by a separate verified machine/postprocessor profile.

### 2.3 Postprocessor policy

The initial output target is G-code accepted by the existing NCStudio 5.5.60 machine setup. “Standard G-code” describes the practical expectation, but does not prove that different controllers accept identical programs. PathMaster must be validated separately.\n\nThe CAM data model must be controller-independent and preserve semantic motion metadata before any postprocessor is designed. See [CAM Toolpath IR specification](../architecture/CAM_TOOLPATH_IR_SPECIFICATION.md). Postprocessor architecture is intentionally deferred to a dedicated design phase.

Each machine profile must independently define and test:
- supported G-code dialect and controller version;
- units and absolute/incremental coordinate modes;
- work coordinate systems and work zero conventions;
- safe start/end sequences;
- spindle, coolant/dust extraction, and auxiliary outputs where applicable;
- feed and spindle command semantics;
- tool-change behavior (manual or automatic);
- arc/helical interpolation support and precision;
- supported canned cycles, if any;
- program/file conventions and controller limits;
- recovery and safe-stop expectations.

A generic G-code postprocessor must not be treated as interchangeable across controllers until proven by representative programs and controlled machine tests.

## 3. Source systems and formats

Initial source ecosystems:
- BAZIS projects, commonly versions 2021 and 2022, with newer versions encountered through 2026;
- Rhinoceros 8 and 9;
- DXF and DWG as general-purpose 2D exchange formats.

The adapter strategy must account for version-specific project structures, linked resources, application APIs/exporters, and the difference between native project semantics and neutral geometry exports.

Do not claim universal support for every version based only on the application family name. Establish a compatibility matrix with representative files and explicit fidelity reports.

DXF/DWG intake must inspect units, layers, blocks, polylines, arcs, splines, duplicate/overlapping entities, open contours, text/dimensions, and other non-machining entities. The system must not silently interpret drawing annotations as cut geometry.

## 4. Nesting requirements

### 4.1 Material grouping

Nesting jobs must group parts by at least:
- material identity/name;
- material thickness.

The grouping key must be configurable and must not rely on display name alone where a stable material/catalog identity is available. Conflicting or missing material/thickness assignments must be reported for review, not silently guessed.

### 4.2 Orientation modes

Provide per-job or per-material orientation policies:

1. **No rotation** — preserve the source orientation; intended for directional/textured materials where orientation must not change.
2. **90-degree rotation only** — permit the original orientation and a quarter-turn, subject to grain and manufacturing constraints.
3. **Free rotation** — permit arbitrary rotation within configured angular precision/step and geometry constraints.

The policy must be explicit and visible in the nesting result. A free-rotation mode must not override a material's grain/direction restriction.

### 4.3 Geometry

Nesting must support non-rectangular part outlines, including concave contours and holes where the selected nesting strategy supports them. Collision and spacing checks must use actual part geometry, not only bounding rectangles.

The implementation must define contour validity, approximation tolerance, kerf/clearance allowance, common-line policy (if ever supported), and handling of holes/islands. Invalid or ambiguous contours must be diagnosed before placement.

### 4.4 Small-part vacuum retention rules

Provide configurable placement policies for small parts, including:
- prefer placement toward the sheet center; and/or
- prohibit placement within a configurable edge exclusion band, initially 50 mm from the sheet boundary.

These policies are alternatives or combinable rules selected by the operator/job template, not one hard-coded behavior. They are generic nesting constraints and MUST NOT be coupled to a specific vacuum-table layout, vacuum-zone topology, or machine model. Machine-specific hold-down strategies may later consume the nest as an independent planning/verification layer. Define what qualifies as a "small part" using configurable criteria (e.g. area, minimum dimension, bounding-box dimensions, or a named part class); do not invent a universal threshold.

The 50 mm value is an initial shop requirement and must be configurable per machine, spoilboard/vacuum-zone setup, material, and job. The exclusion geometry must account for the actual usable sheet boundary and any machine/workholding zones.

The system should make the rule's effect visible in the layout and explain placements that violate or cannot satisfy the selected policy. If constraints make a valid nest impossible, report the conflict rather than silently relaxing the rule.

Vacuum retention also depends on spoilboard condition, vacuum zones, leakage, cut sequencing, tabs/onion-skin strategy, and part geometry. Nesting placement alone cannot guarantee that a part will remain held.

### 4.5 Labels

Nesting must produce label data for manual label application. Labels should be generated as job artifacts (printable/exportable data) and associate each physical part/occurrence with a stable identifier and useful production fields. Initial label content and layout remain to be confirmed.

### 4.6 Remnants

Automated remnant inventory and reuse are not required for the first useful release. The data model should not prevent later recording of remnant dimensions, material identity, usable region, and location.

## 5. CAM requirements

### 5.1 Initial operation families

Prioritize:
- part profiling / contour cutting ( раскрой );
- drilling / boring patterns ( присадка ).

Other operations should be added based on actual machine demand and validated toolpaths.

### 5.2 Operation parameters

CAM operations must expose controlled parameters for:
- lead-in and lead-out geometry and direction;
- plunge/entry strategy and ramping where supported;
- approach/retract heights and safe planes;
- cutting depth, pass depth, and finishing allowance;
- feed rates, plunge feed, spindle speed, and tool selection;
- tabs, bridges, onion-skin, or other retention strategies where required and supported.

Parameters must be constrained by the selected machine, tool, material, and operation template. Machine-specific unsupported options must be disabled or reported, not silently approximated.

### 5.3 Toolpath ordering

Provide explicit operation-ordering policies, including:
- group compatible operation types;
- optimize travel between operations within a permitted group using a shortest/low-cost path heuristic;
- preserve dependencies and safety constraints;
- perform internal holes/pockets before external part release contours where applicable;
- allow a configured part release sequence that cuts smaller parts before larger parts, as requested for the initial vacuum-retention workflow;
- allow operator-defined priority/sequence overrides.

"Shortest path" is an optimization objective, not permission to violate operation dependencies, safe Z moves, clamping constraints, tool changes, or vacuum-retention rules. The planner must expose the ordering policy and resulting sequence for review.

The requested small-before-large sequence is an initial configurable policy. It must be validated on the actual spoilboard, vacuum zones, workholding, and cutting strategy; do not assume that size order alone guarantees retention.

### 5.4 Manual versus automatic tool changes

The CAM planner must distinguish machine profiles without an automatic tool changer from those with one.

- For WoodTec 2030 / NCStudio 5.5.60, tool changes are operator-mediated unless a verified machine configuration specifies otherwise. The workflow should support tool grouping, pause prompts, and separate programs/setups if that is how the shop operates.
- For the PathMaster machine, automatic tool changes may be planned only after the actual ATC command sequence, tool table behavior, tool length measurement, and recovery procedure are documented and tested.

## 6. Automation requirements

Automation should start with deterministic templates and explicit rules:
- material/thickness classification;
- orientation policy selection;
- nesting constraint selection;
- operation assignment for recognized drilling and profiling features;
- tool and parameter assignment from approved machine/material templates;
- operation grouping and sequencing;
- postprocessor selection by target machine;
- generation of labels and job documentation.

Every automated decision must record its rule/template identity and version, inputs, result, diagnostics, and whether it was accepted automatically or requires operator review. Uncertain feature recognition must never silently become a machine operation.

## 7. Initial production workflow

1. Receive BAZIS/Rhino/DXF/DWG source project.
2. Preserve originals and identify source/version/resources.
3. Inspect and normalize parts, material, thickness, and available manufacturing intent.
4. Validate and prepare geometry; resolve or report ambiguities.
5. Group parts by material/thickness and apply nesting orientation/retention policies.
6. Review nest and produce manual-label artifacts.
7. Generate drilling and profiling operations from approved templates/rules.
8. Order operations with travel optimization and configured retention sequence.
9. Select WoodTec/NCStudio or PathMaster machine profile and corresponding postprocessor.
10. Simulate/verify supported operations and inspect generated G-code.
11. Release traceable NC output with input revisions, configuration, and validation report.

## 8. Required validation fixtures and evidence

Before claiming production readiness, create a controlled fixture set containing:
- rectangular and irregular/concave parts;
- internal holes and cutouts;
- textured/grain-constrained parts;
- no-rotation, 90-degree, and free-rotation nesting cases;
- small-part edge-exclusion and center-preference cases;
- mixed material/thickness jobs;
- drilling patterns and profiling contours;
- toolpath ordering cases with internal features and external release cuts;
- manual-tool-change and ATC output examples;
- known-good NC programs from each target machine, reviewed and anonymized where required.

For each controller, validate posted output first by static checks and simulation where available, then by a controlled machine test under the shop's approved safety procedure. A successful parse or generic G-code preview is not sufficient evidence of machine compatibility.

## 9. Open production questions

The following must be confirmed before detailed CAM/postprocessor implementation:

- exact WoodTec 2030 spindle, axis configuration, travel limits, work envelope, and current NCStudio post requirements;
- exact PathMaster version, machine kinematics, ATC command sequence, tool table, probing/length-measurement behavior, and supported G-code dialect;
- whether the machines use the same tool numbering, coordinate conventions, and safe start/end requirements;
- spoilboard dimensions, vacuum zones, usable sheet boundary, hold-down/leakage behavior, and any clamping exclusions;
- material catalog, thickness tolerances, grain metadata, sheet sizes, edge margins, and inter-part clearance;
- definition of "small part" and whether center preference or a 50 mm edge exclusion is selected by material/job;
- required drilling cycles, hole interpretation rules, and common boring patterns;
- current lead-in/out, ramping, tabs/onion-skin, depth, feed, and spindle practices;
- label content, format, and whether labels identify part definitions, occurrences, or both;
- representative BAZIS versions/files and Rhino 8/9 projects, including native and neutral export paths.

## 10. Acceptance principle

The first production demonstrator is accepted only when a representative, approved source job can be imported, inspected, normalized, validated, nested under the selected shop rules, programmed for drilling/profiling, posted for one selected machine, and released with traceable checks. All unsupported assumptions and manual interventions must be visible in the job record.
