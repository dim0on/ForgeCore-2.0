# PowerMill .cut Import — Validation and Reverse-Engineering Plan

**Status:** Research plan  
**Version:** 0.1  
**Scope:** Controlled investigation of PowerMill binary .cut files before implementing an importer.  
**Related:** [CAM Toolpath IR Specification](../architecture/CAM_TOOLPATH_IR_SPECIFICATION.md), [PowerMill and ArtCAM Toolpath Metadata](POWERMILL_ARTCAM_TOOLPATH_METADATA.md)

## 1. Objective

Establish a repeatable, evidence-based method for understanding PowerMill binary .cut data and mapping only verified semantics into ForgeCore Toolpath IR.

The objective is not to clone PowerMill's internal format. It is to determine which source concepts can be imported losslessly, which can be normalized, and which must remain opaque with diagnostics.

No production importer should be implemented from the single supplied sample alone.

## 2. Current evidence

The inspected user-provided sample is a 4,373,216-byte binary .cut file containing three named toolpath blocks:
- Draft_1
- Draft_180_1
- Draft_270

Readable metadata includes toolpath/program identity, strategy labels, tool and stock information, tolerance, bounding-box text, summary values, safe-area definitions and movement/feed labels.

The sample visibly distinguishes multiple feed classes and lead/link boundaries. It also contains at least two safe-area definition families: cylindrical and plane-based.

The following remain unverified:
- binary record envelope and stable record identifiers;
- numeric field encoding, units and scaling;
- exact association of metadata records with motion records;
- feed-value scope and persistence;
- coordinate frames and transforms;
- geometric primitive encoding, including analytic arcs and splines;
- meaning and units of source summary statistics.

## 3. Required controlled fixture set

Create or obtain small, deliberately simple PowerMill projects and export a .cut file for each. Change one variable at a time.

| Fixture | Controlled change | Questions answered |
|---|---|---|
| F01 | Single straight-line cut | Coordinate record structure, start/end semantics |
| F02 | Single circular arc, clockwise | Arc representation, plane, direction |
| F03 | Single circular arc, counterclockwise | Direction encoding |
| F04 | Helical entry or exit | Helix geometry and axis displacement |
| F05 | Rapid + approach + plunge + cut + retract | Motion-role boundaries |
| F06 | Two cutting regions with a link | Link semantics and link feed scope |
| F07 | Different skim, plunge and cutting feeds | Feed values, scope and state persistence |
| F08 | Feed change midway through a cut | Segment-local override behavior |
| F09 | Plane safe area | Plane parameter encoding |
| F10 | Cylindrical safe area | Cylinder axis/radius and plunge radius |
| F11 | Two tools / two toolpaths | Toolpath block boundaries and tool context |
| F12 | Different stock material and tolerance | Metadata field mapping |
| F13 | Different units or workplane | Units and coordinate transform behavior |
| F14 | Lead-in/lead-out variants | Lead geometry and semantic labels |
| F15 | Smoothing/tolerance option changed | Strategy/output-specific metadata |

Where possible, each fixture should also include:
- the native PowerMill project;
- a human-readable toolpath/operation report;
- a rendered toolpath screenshot or simulation;
- a known-good postprocessed NC program;
- exact PowerMill version and export settings.

## 4. Differential analysis procedure

For each fixture pair:

1. Preserve the original files and compute cryptographic hashes.
2. Extract all readable strings and identify candidate record boundaries without assigning semantics.
3. Compare byte-level differences between the baseline and the single-variable-change fixture.
4. Locate changed records and determine whether changes are local, repeated, or global.
5. Correlate candidate records with PowerMill UI values, operation settings, and known-good NC output.
6. Repeat the same experiment at least twice to separate deterministic fields from timestamps, IDs, ordering noise, or recalculation noise.
7. Record each conclusion with evidence, confidence and unresolved alternatives.

A field is not considered verified merely because its numeric value resembles a familiar feed, coordinate, radius or length.

## 5. Parser architecture requirements

When implementation is approved by the project phase, the importer should be layered:

1. **Container reader** — validates file signature/version and reads bounded record envelopes.
2. **Raw record model** — preserves record type, payload bytes, offsets and source ordering.
3. **Typed field decoder** — decodes only field types whose representation has been established.
4. **Semantic resolver** — associates toolpath context, process state, movement labels and geometry.
5. **IR mapper** — maps verified concepts to ForgeCore Toolpath IR.
6. **Diagnostics and provenance** — reports unknown, ambiguous, malformed or unsupported records.

The raw record layer must remain available after semantic mapping. This makes future decoder improvements possible without losing original source evidence.

## 6. Safety and robustness requirements

- Never trust record lengths or counts without bounds checks.
- Reject truncated or internally inconsistent structures with explicit diagnostics.
- Avoid unbounded allocation based on source-provided sizes.
- Preserve unknown records rather than dropping them.
- Do not silently substitute default feed, spindle, tool, coordinate frame or units.
- Do not mark an imported path as safe or machine-ready solely because the file parsed.
- Keep parsing, semantic interpretation, machine verification and NC postprocessing as separate stages.
- Treat source files as untrusted input, even when generated by commercial CAM software.

## 7. Mapping policy

Every decoded field and semantic mapping must carry:
- source version and record context;
- source field/label;
- normalized ForgeCore field, if any;
- units and coordinate frame, or explicit unknown;
- interpretation status: verified, observed, inferred, opaque or invalid;
- evidence fixture(s);
- notes and unresolved alternatives.

Unknown source concepts must remain opaque and round-trip-preservable where feasible. Do not invent a normalized meaning merely to make an import appear complete.

## 8. Acceptance gates for a future importer

The importer is ready for production evaluation only when tests demonstrate:

1. Stable parsing of all controlled fixture files and supported version variants.
2. Lossless preservation of unknown records.
3. Correct separation of multiple toolpath blocks and their metadata.
4. Verified mapping of line, arc and helical geometry where supported.
5. Verified semantic classification of rapid, approach, plunge, cutting, lead, link and retract moves.
6. Verified feed values and their scope, including local changes.
7. Correct handling of plane and cylindrical safe-area definitions.
8. Explicit diagnostics for unsupported records, ambiguous fields and missing units/frames.
9. Round-trip or independent comparison proving no geometry/process information is silently lost.
10. Comparison against known-good NC output, while recognizing that NC output alone is not sufficient evidence for all source semantics.

## 9. Current decision

The supplied sample is sufficient to shape ForgeCore's Toolpath IR requirements. It is not sufficient to specify a complete binary parser.

Continue with architecture and fixture design. Defer production importer implementation until controlled samples and evidence are available.
