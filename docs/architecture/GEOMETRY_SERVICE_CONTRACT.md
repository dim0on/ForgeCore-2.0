# ForgeCore 2.0 — Geometry Service and Provider Adapter Contract

**Status:** Draft  
**Version:** 0.1  
**Last updated:** 2026-12-20  
**Document class:** Architecture contract  
**Scope:** Kernel-independent geometry service requests, results, capability negotiation and provider isolation

## 1. Purpose

This contract defines how application and domain services request geometric operations without depending on a specific geometry kernel. It complements the Canonical Geometry Model (CGM): CGM defines geometry resources and semantics; this document defines the callable service boundary.

The first implementation target is the CGM-Panel-2D conformance profile. The contract does not select OCCT, CGAL, a language, IPC mechanism or serialization technology.

## 2. Boundary and dependency direction

Application services depend on ForgeCore geometry service interfaces. Provider adapters implement those interfaces and may depend on OCCT, CGAL, a commercial kernel or a specialized algorithm library.

The dependency direction is:

ForgeCore application/domain → Geometry Service Contract → Provider Adapter → Native provider

The reverse dependency is prohibited. Provider types, error classes, handles, topology indices and enums must not cross into CGM, FDM or application contracts.

Geometry services are initially in-process interfaces within a modular monolith. IPC/process isolation is deferred until licensing, crash containment, deployment or workload evidence requires it.

## 3. Operation request envelope

Every operation request contains:
- request ID;
- operation name and contract version;
- input geometry resource IDs and immutable revision IDs;
- explicit source/target coordinate frames where relevant;
- explicit unit context;
- operation-specific parameters as typed values;
- tolerance policy reference or explicit tolerance set;
- repair/approximation policy (default: none);
- required quality level;
- resource/time budget where supported;
- cancellation token or equivalent cancellation contract;
- caller context and provenance activity reference.

A request MUST be self-contained enough to reproduce the operation. Ambient global units, active document frame, provider defaults and UI selection state must not change its meaning.

## 4. Result envelope

Every result contains:
- request ID and operation/contract version;
- outcome state from CGM;
- output resource IDs/revisions, if any;
- provider identity, exact version/build and capability profile;
- effective tolerances and normalized options;
- exact/approximate quality and error bounds;
- stable diagnostics and affected resource/sub-entity references;
- elapsed time and resource usage where measurable;
- provenance activity linking inputs, outputs and provider;
- reproducibility metadata, including deterministic settings/seed when relevant.

A result with status other than success_exact or success_approximate must not return an output that appears valid without marking it partial/diagnostic-only. A caller must explicitly opt in to diagnostic geometry.

## 5. Capability negotiation

Providers publish a versioned capability profile. Capability is declared for each operation and input geometry class, including:
- supported curve/topology/region kinds;
- exact versus approximate result behavior;
- maximum supported degree/complexity or documented limits;
- tolerance and coordinate-scale envelope;
- supported transforms and projection modes;
- supported offset/intersection/distance variants;
- known unsupported/unstable cases;
- threading and cancellation behavior;
- deterministic/reproducible guarantees.

The service selects a provider only if it satisfies the request's declared requirements. If multiple providers qualify, selection policy is explicit and recorded. A provider must not be silently substituted mid-operation. Fallback is permitted only through a declared policy that records the provider transition and revalidates the resulting geometry.

## 6. Initial operation catalog

The first service profile should expose:
- primitive and curve validation;
- wire closure/connectivity validation;
- planarity and projection validation;
- loop containment and planar region classification;
- area, perimeter and bounding-box calculation;
- transform application and composition;
- point/curve/region distance;
- curve/region intersection;
- planar offset and clearance envelope;
- placement collision/clearance validation;
- controlled tessellation.

Each operation must define supported input kinds, mathematical result semantics, tolerance behavior, failure states, approximation bounds and fixture IDs. A generic Execute(string, object) API is prohibited for stable application contracts.

## 7. Numerical policy

The service accepts explicit tolerance contexts and returns effective values. It must distinguish:
- requested tolerance;
- provider-supported numerical resolution;
- actual approximation/deviation bound;
- decision margin relative to manufacturing clearance.

If the provider cannot guarantee a decision at the requested tolerance, it returns indeterminate or unsupported. It must not coerce tolerance to a looser value without reporting it and requiring caller policy.

Near-threshold collision decisions are conservative. For a required clearance C and computed separation interval [d_min, d_max]:
- valid only if d_min is at least C under the declared policy;
- invalid if d_max is below C;
- indeterminate if the interval straddles C.

This interval framing is conceptual; concrete providers may return certified bounds or a documented conservative error estimate. If no defensible bound exists, the result must be marked indeterminate near the threshold.

## 8. Error and diagnostic model

Errors are structured and stable. Minimum categories:
- invalid request or incompatible revisions;
- invalid geometry input;
- unsupported geometry/operation;
- indeterminate numerical result;
- resource/time limit;
- provider failure;
- cancellation;
- conversion/approximation loss.

Diagnostics identify the affected resource and sub-entity when known, include a stable code and severity, and provide parameterized context rather than provider exception text as the only message.

Provider crashes or native exceptions must not corrupt document state. Operations produce immutable outputs and are committed to the document only after successful result validation.

## 9. Provider adapter responsibilities

An adapter must:
1. declare exact provider/version/build and capabilities;
2. map canonical inputs into native objects;
3. preserve units, frames, orientation and tolerance semantics;
4. map native outputs back into CGM resources;
5. assign ForgeCore resource/sub-entity identity independently of native indices;
6. report conversion/approximation and unsupported data;
7. translate exceptions and resource failures into stable diagnostics;
8. implement cancellation and thread-safety declarations;
9. run the common conformance fixtures;
10. avoid mutation of caller-owned canonical resources.

Native object caching is permitted internally but must be keyed by immutable CGM resource revision and provider build. Cache invalidation must not alter semantic identity.

## 10. Determinism, concurrency and transactions

An operation is pure with respect to its input resources: it does not mutate them. Output resources are new immutable revisions.

Determinism is declared per operation/provider. Where deterministic output is promised, equivalent requests with the same input revisions, options, provider build and seed must yield equivalent canonical results, even if native allocation order differs.

Concurrent operations may read the same immutable resource. Writes are publication of new resources through the document transaction boundary. A failed operation or failed transaction must not partially replace a prior valid geometry revision.

## 11. Verification and conformance

A provider cannot be enabled for production nesting until it passes the mandatory geometry/nesting fixture matrix for every operation it claims to support.

The conformance report records:
- provider and build identity;
- operation/geometry capability matrix;
- fixture pass/fail/indeterminate states;
- numeric tolerance sweeps;
- approximation/error bounds;
- failure and resource-limit behavior;
- deterministic repeatability;
- performance and memory environment;
- known limitations and excluded capabilities.

The same provider may be accepted for display tessellation but rejected for offset/clearance. Capability activation is granular.

## 12. Open decisions

- Whether service calls are synchronous, asynchronous or both.
- Cancellation and resource budget API shape.
- Provider selection/fallback policy.
- Diagnostic code ownership and localization.
- Exact tolerance policy schema and certified-bound requirements.
- Native provider cache strategy and memory limits.
- Threading model and crash isolation needs.
- Service API language binding after core language decision.

## Decision summary

Geometry Service is the only supported route for applications to execute geometry algorithms. CGM remains the provider-neutral data contract. Provider selection and capability are explicit, results are immutable and traceable, and numerical uncertainty cannot be silently converted into manufacturing approval.

## 14. N0 minimal planar-region service profile

The first N0 consumer requires only three provider-neutral calls: resolve an exact planar-region resource revision by ID/revision/content fingerprint; validate closure/topology/planarity under an explicit tolerance; and assess a declared approximation bound against an explicit decision margin. Each result uses the CGM outcome vocabulary and includes provider identity/version and diagnostics.

The reference Python interface and scripted test double are under `tools/fdm_contract/geometry_service.py`. The test double is explicitly non-production: it returns fixture-scripted evidence, does not inspect geometry payload bytes and cannot establish actual closure, self-intersection, containment, planarity or distance. It exists to test N0 orchestration and fail-closed handling before a production provider is selected.
