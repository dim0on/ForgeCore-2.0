# ForgeCore 2.0 — Canonical Geometry Model (CGM)

**Status:** Draft  
**Version:** 0.1  
**Last updated:** 2026-12-20  
**Document class:** Architecture specification  
**Scope:** Kernel-independent geometry vocabulary, resource identity, topology, precision, representation quality and geometry service boundaries

## 1. Purpose

The Canonical Geometry Model (CGM) is the ForgeCore-owned geometric contract between CAD Import, FDM, geometry services, Part Geometry, Nesting and CAM. CGM defines what geometry means inside ForgeCore without prescribing which third-party kernel stores or computes it. It is not a wrapper around OCCT, CGAL, RhinoCommon, OpenNURBS or another vendor API.

The initial priority is manufacturing geometry for 2D/2.5D sheet and panel workflows. The model preserves an extension path to curves, surfaces, B-rep solids and meshes without making full general-purpose CAD authoring a prerequisite.

## 2. Design principles

1. Kernel independence: public CGM types contain no provider-native object, pointer, handle, topology index or exception.
2. Exactness is explicit: exact analytic geometry, bounded approximation, tessellation and opaque source data are distinct representations.
3. Topology is first-class: loops, regions, shells and adjacency are not inferred repeatedly from an unordered bag of curves.
4. Identity is ForgeCore-owned: persistent IDs identify canonical resources and semantic sub-entities, never temporary kernel indices.
5. Units and frames are explicit: coordinates are meaningless without a declared unit and coordinate frame.
6. Tolerance is contextual: model precision, conversion error, operation tolerance and manufacturing clearance are different concepts.
7. Loss is visible: conversion, healing, projection, snapping and approximation produce provenance and diagnostics.
8. Immutable revisions: a geometry edit or repair creates a new resource revision; it does not mutate imported source evidence.
9. Purpose-specific validity: a representation may be displayable but not suitable for nesting or CAM.
10. Capability-aware providers: unavailable operations return structured unsupported/indeterminate outcomes, not fabricated geometry.

## 3. CGM resource boundary

FDM owns persistent domain entities such as Part Definition, Feature and Manufacturing Operation. CGM owns geometric resources referenced by those entities.

A logical Geometry Resource envelope contains:

| Field | Meaning |
|---|---|
| geometry_id | Stable ForgeCore identity for the resource |
| revision_id | Immutable revision identity |
| schema_version | CGM contract version |
| geometry_kind | Point, curve, region, surface, solid, mesh, compound or opaque |
| representation_set[] | One or more representations of the same intended geometry |
| unit_context | Explicit dimensional units |
| coordinate_frame_ref | Explicit frame identity and handedness |
| tolerance_context | Declared precision/error context |
| quality | Exact/approximate/opaque state and known bounds |
| provenance | Source, conversion, derivation and repair lineage |
| diagnostics[] | Stable codes, severity and affected sub-entity |
| content_fingerprint | Optional deterministic fingerprint of canonical content |

This is a logical contract, not a JSON, binary, database or file-format decision. The serialization design is separate. A geometry resource is immutable once published; edits create a new revision linked to its predecessor.

A resource may have multiple representations, for example an exact NURBS curve plus a display tessellation. They are linked to the same semantic resource and carry separate quality/error declarations. A tessellation MUST NOT silently replace the exact representation.

## 4. Coordinate, unit and tolerance model

### 4.1 Units

Every geometry resource MUST declare a unit context. Length, angle and other dimensions are typed quantities. Unitless raw numbers are prohibited at stable service boundaries unless the field is explicitly dimensionless.

Conversions MUST be explicit and recorded. A conversion must not alter physical meaning beyond its declared numeric error.

### 4.2 Coordinate frames

A coordinate frame defines origin, basis, handedness, dimensional unit context, parent frame and transform where applicable, and frame revision/provenance.

Transforms are typed mappings between identified frames. Composition order and source/target frame identities must be unambiguous. A transform with singular or unsupported components is invalid for operations requiring an invertible frame.

The initial panel workflow uses a planar manufacturing frame, but CGM does not globally mandate which axis is panel normal. That convention is an ADR and import-mapping concern. Importers must preserve source orientation and explicitly represent any normalization transform.

### 4.3 Tolerance dimensions

Do not collapse these into one global epsilon:

- Representation tolerance: fidelity of an approximate representation relative to its source.
- Modeling/operation tolerance: numeric tolerance used by a geometry operation.
- Connectivity tolerance: threshold used to determine whether endpoints form a connected wire.
- Planarity tolerance: maximum deviation from a declared plane.
- Manufacturing clearance: physical separation required between parts/toolpaths.
- Kernel confusion/resolution: provider-specific numerical capability, not a ForgeCore manufacturing rule.

Every operation records its effective tolerance inputs and provider capability. If uncertainty overlaps a manufacturing threshold, the result is indeterminate or conservatively invalid, never silently accepted.

## 5. Geometry vocabulary

### 5.1 Primitives

Initial primitives: Point2, Point3, Vector2, Vector3, Direction2, Direction3, Plane, CoordinateFrame, Transform2, Transform3 and typed Length, Angle, Area, Volume and dimensionless scalar.

Coordinates must be finite. Zero vectors cannot be normalized. Angles carry explicit units or use a declared canonical angular unit at the serialization boundary.

### 5.2 Curves

Initial logical curve kinds:
- line segment;
- circular arc;
- ellipse and elliptic arc;
- polyline;
- NURBS curve;
- composite curve;
- tessellated curve approximation;
- opaque/unsupported curve.

A curve representation declares its parameter domain and orientation. Circular arcs carry center, plane/normal, radius, start/end parameter or equivalent endpoint data, direction and sweep semantics. Full circles must be distinguishable from zero-length arcs. Major/minor sweep must be explicit.

NURBS representations carry degree, knot vector, control points, weights, parameter domain and rationality. Validation includes knot ordering/multiplicity, weight validity and finite coordinates. Provider-specific curve objects are not canonical NURBS data.

Composite curves preserve ordered member references and orientation. Gaps, overlaps and continuity class are evaluated explicitly; a composite curve is not presumed to be a closed wire.

### 5.3 Surfaces

Future-capable surface vocabulary includes plane, cylinder, cone, sphere, torus, extrusion/revolution, NURBS surface, tessellated surface and opaque surface. A surface representation declares parameter domains, orientation, periodicity and approximation quality as applicable.

Surface support is not a prerequisite for the first 2D nesting vertical slice unless a source format requires surface projection to derive a manufacturing profile.

### 5.4 Topology

Canonical topological entities are distinct from geometric support:
- vertex references a geometric point;
- edge references a curve plus oriented parameter interval and endpoint vertices;
- wire is an ordered, oriented edge loop or open chain;
- face references a surface and one outer wire plus zero or more inner wires;
- shell is a connected oriented collection of faces;
- solid is a validated volume-bounding shell set;
- compound groups independent geometry/topology without implying a boolean union.

Topology records have ForgeCore-owned stable IDs within a resource revision. A kernel may use temporary indices internally, but adapters must map them to canonical sub-entity identities with explicit correspondence confidence. If identity cannot be maintained across recomputation, the adapter reports changed/ambiguous correspondence; it must not pretend indices are persistent.

### 5.5 Planar regions

A planar region represents occupied 2D area and contains one or more outer loops, zero or more inner void loops per outer loop, optional nested islands/regions, explicit plane/frame, loop orientation and containment hierarchy, and validity/tolerance results.

Region membership is determined by the declared fill rule/topological structure, not source loop order alone. Self-intersections, coincident boundaries and ambiguous containment prevent a region from being marked valid for automatic nesting.

### 5.6 Mesh and opaque geometry

Meshes declare vertices, indexed faces, normals where relevant, coordinate frame, unit and tessellation error/quality. Mesh identity does not imply exact analytic geometry.

Opaque geometry preserves source bytes or a source reference plus format/version metadata when legal and available. It may be retained and displayed through an external adapter, but opaque data is not eligible for geometric manufacturing operations without a validated conversion.

## 6. Representation quality and confidence

Representation quality and semantic confidence are independent axes.

Quality states:
- exact: canonical analytic/topological data with no known geometric approximation beyond numeric representation;
- bounded_approximation: deviation bound is known and declared;
- unbounded_approximation: approximation exists but no reliable global deviation bound is available;
- tessellated: mesh/sample representation with declared tessellation settings/error where known;
- opaque: no canonical geometric interpretation;
- invalid: representation violates its own structural/geometric contract.

Use the FDM confidence vocabulary (verified, observed, inferred, opaque, invalid) for interpretation confidence. Do not overload geometry quality with source semantic confidence. An exact curve can still be semantically misclassified as a manufacturing feature.

Each consumer declares required quality/confidence. Viewport display may accept tessellated geometry; automatic nesting requires validated planar regions with bounded error small enough relative to clearance; CAM requires operation-specific validated geometry; NC release requires upstream blocking diagnostics resolved. No consumer may silently upgrade an approximation or inferred interpretation to verified.

## 7. Geometry operations and result contract

Geometry algorithms are exposed as ForgeCore services. The public result envelope contains operation ID/version, input resource IDs/revisions, output resource IDs/revisions, provider identity/version/build where relevant, options and effective tolerance context, outcome status, diagnostics, approximation/error bounds and provenance activity.

Standard outcome states:
- success_exact;
- success_approximate;
- invalid_input;
- unsupported;
- indeterminate;
- resource_limit;
- provider_failure.

A provider exception must be translated into a structured failure with diagnostic context, not escape as an unclassified application crash.

Initial service operations:
- validate primitive/curve/wire/region;
- transform geometry between frames;
- project supported geometry to a declared plane;
- join/connect curves under explicit tolerance and repair policy;
- classify loop containment and region topology;
- compute area, perimeter and bounds;
- compute point/curve/region distance;
- compute intersections;
- compute planar offsets/clearance envelopes;
- test region containment and separation;
- tessellate with declared chordal/angular deviation.

Boolean operations, surface intersections, solid modeling and advanced healing are future capabilities and must be declared separately.

## 8. Conversion and healing policy

A conversion states source/target representation, source/target units and frames, exact/approximate/opaque status, algorithm/provider/version, maximum known deviation or reason unknown, discarded/unsupported semantics and diagnostics.

Healing is never an invisible side effect. A repair creates a derived geometry revision, lists each applied change (snap, close, remove duplicate, split, merge, project, etc.), records tolerances and retains the original resource. The caller must explicitly request a repair policy. No generic auto-fix may silently modify geometry before nesting or CAM.

## 9. Provider adapter boundary

A provider adapter maps ForgeCore canonical descriptors to provider-native objects and back. It owns native object construction/lifetime, topology traversal/mapping, tolerance conversion, capability declaration, exception translation, conversion quality reporting and provider build/version metadata.

Provider-native types MUST NOT appear in FDM entities/properties, persisted CGM resources, application service contracts, adapter-independent test fixtures or stable public APIs.

A provider capability profile declares supported geometry kinds, operations, exact/approximate behavior, limits and known unsupported cases. Capability is per operation and geometry class, not a single supports-geometry flag.

Multiple providers may participate in one workflow, but every exchange between them must pass through CGM descriptors/resources and be checked for loss/error. A split provider arrangement is allowed only where the conversion boundary and authority for each operation are explicit.

## 10. Identity, correspondence and invalidation

Geometry resource identity is not part identity:
- FDM Part Definition identifies the manufactured/design object.
- Geometry resource identity identifies a particular canonical geometric object.
- Geometry revision identifies an immutable state.
- Sub-entity identity identifies a canonical topological entity within a revision.
- Provider-native index/handle identifies only an ephemeral implementation detail.

A geometry revision change invalidates dependent derived results according to their dependency graph. At minimum, changes to manufacturing profile geometry invalidate nesting placements; changes to relevant geometry, placement, setup or operation inputs invalidate dependent CAM/toolpath and verification artifacts.

When an edit splits or merges topology, correspondence may be one-to-many, many-to-one, ambiguous or absent. This must be explicit. Downstream references that cannot be resolved become stale/unresolved and block dependent manufacturing release.

## 11. Initial implementation profile

The first production implementation need not implement every vocabulary item. It must declare a conformance profile and capability matrix.

CGM-Panel-2D initial profile:
- finite 2D/3D points and vectors;
- explicit frames and rigid transforms;
- lines, circular arcs, polylines and composite curves;
- NURBS import preservation where source coverage requires it, even if not yet nestable;
- planar wires and regions with holes/islands;
- closure, planarity, degeneracy, self-intersection and containment validation;
- area, perimeter, bounds, distance, intersection and clearance checks;
- bounded tessellation for visualization;
- immutable revisions, provenance, diagnostics and quality states.

A source curve type outside the profile must be preserved opaquely or converted with explicit approximation/error bounds. It must not be silently reduced to a display polyline and then treated as exact for nesting.

## 12. Verification requirements

The CGM implementation must pass the applicable geometry/nesting verification matrix and add tests for serialization round-trip without loss of units/frames/topology/quality; exact and approximate representations linked to one resource; immutable revisions and deterministic fingerprints; topology identity mapping and ambiguous correspondence; unit/frame conversion composition; conversion/repair provenance; provider capability negotiation and unsupported outcomes; provider exception/resource-limit translation; geometry revision invalidation of dependent Nesting/CAM results; unknown/opaque geometry preservation.

Differential tests compare canonical outputs, not native object identity. Every provider upgrade reruns the fixture suite.

## 13. Open decisions

1. Canonical serialization format and binary encoding.
2. Stable ID encoding/generation for geometry resources and sub-entities.
3. Whether 2D and 3D geometry share one coordinate primitive schema or separate specialized representations.
4. Canonical angular unit and parameterization conventions.
5. Exact curve parameter-domain and arc normalization policy.
6. Topology correspondence strategy across edits and provider recomputations.
7. Exact/filtered predicate requirements and numeric scale envelope.
8. Minimum NURBS operations required for initial BAZIS/Rhino intake.
9. Whether CGM stores native B-rep topology in v1 or only planar manufacturing topology plus opaque/full-fidelity source references.
10. Which provider(s) implement each operation in the initial conformance profile.

These decisions require fixtures, source-format evidence and ADRs; this document does not resolve them by assumption.

## 14. Acceptance criteria

CGM is ready for implementation when the FDM/CGM ownership boundary is agreed; canonical resource identity and revision semantics are agreed; geometry quality, confidence and validity are separate; units, frames and tolerance contexts are explicit; the initial conformance profile is approved; provider adapters can be implemented without exposing native types; serialization and correspondence decisions have ADRs; required fixtures and diagnostic codes are defined.

## Decision summary

CGM is the ForgeCore-owned, immutable, kernel-independent geometry contract. It separates geometric representation, topology, semantic confidence, representation quality, manufacturing validity and provider implementation. The first conformance profile is deliberately focused on planar panel geometry while preserving unsupported source data and an extension path to broader CAD geometry.

## 15. CGM-Panel-2D executable resource descriptor

The machine-readable descriptor baseline is [cgm-panel-2d-resource.schema.json](../../schemas/cgm-panel-2d-resource.schema.json). It identifies an immutable planar-region revision, an externally stored canonical geometry payload with a content fingerprint, explicit units and right-handed planar frame, plane/planarity tolerance, ordered outer/inner loop topology, representation quality, semantic confidence, provenance and diagnostics.

The descriptor is metadata about a canonical geometry resource; it is not the geometry payload and is not a substitute for geometry-service predicates. JSON Schema and the profile validator check structural declarations only. Actual closure, self-intersection, containment, planarity, curve validity, distances and clearances must be established by a geometry provider against the referenced payload and declared tolerances.

An outer or inner loop is composed of ordered segment references. The descriptor preserves analytic curve-kind declarations (line, circular/elliptic arc, NURBS, composite) and orientation; it does not flatten geometry into a bounding box or an unverified polyline. Bounded approximation requires an explicit maximum deviation. Opaque or invalid representations cannot claim validated planar topology.

Synthetic contract fixture: `verification/fixtures/cgm-panel-2d/valid-region-with-hole.json`. It validates descriptor shape and declared references only; it is not a geometric proof or a production provider result.
