"""Nesting N0 eligibility gate.

This module consumes a revision-pinned FDM job snapshot, CGM-Panel-2D descriptors,
and the provider-neutral geometry service. It does not repair geometry, pack parts,
or create placements.
"""
from collections import defaultdict
from validator import validate_job_snapshot, validate_planar_region_descriptor, validate_semantics
from geometry_service import ResourceReference
from snapshot_runtime import FDMPartProfileResolver


SUPPORTED_ORIENTATION_POLICIES = {"fixed", "orthogonal-90"}
SUPPORTED_GRAIN_POLICIES = {"preserve", "quarter-turn-allowed", "unrestricted"}


def _length_mm(value):
    if not isinstance(value, dict) or value.get("dimension") != "length":
        return None
    factor = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4}.get(value.get("unit"))
    return None if factor is None else value.get("value") * factor


def _vector_is_direction(value):
    return (
        isinstance(value, list) and len(value) == 2
        and all(isinstance(component, (int, float)) for component in value)
        and sum(component * component for component in value) > 1e-18
    )


def evaluate_nesting_eligibility(snapshot, geometry_service, part_profile_resolver=None, validator_version="0.1.0"):
    """Return a deterministic per-occurrence N0 report for the supplied snapshot."""
    diagnostics = []
    evaluations = []
    diagnostic_ids = set()

    def add_diagnostic(code, occurrence, message, severity="blocking", evidence=None):
        occurrence_id = occurrence.get("occurrence_id", "job")
        diagnostic_id = f"diag:{code}:{occurrence_id}"
        if diagnostic_id in diagnostic_ids:
            return diagnostic_id
        diagnostic_ids.add(diagnostic_id)
        item = {
            "diagnostic_id": diagnostic_id,
            "code": code,
            "domain": "nesting",
            "severity": severity,
            "message": message,
            "subject": {
                "subject_type": "part-occurrence" if occurrence_id != "job" else "production-job",
                "subject_id": occurrence_id,
                "revision": occurrence.get("part_revision") or snapshot.get("job", {}).get("revision", "")
            },
            "blocking_actions": ["nesting", "cam-planning", "nc-release"]
        }
        if evidence:
            item["evidence_refs"] = evidence
        diagnostics.append(item)
        return diagnostic_id

    global_errors = validate_job_snapshot(snapshot)
    materials = {item.get("material_id"): item for item in snapshot.get("materials", [])}
    parts = {
        (item.get("part_definition_id"), item.get("part_revision")): item
        for item in snapshot.get("part_definitions", [])
    }
    stocks = snapshot.get("stocks", [])
    job = snapshot.get("job", {})
    job_orientation = job.get("orientation_policy")
    job_grain = job.get("grain_policy")
    job_error_budget = job.get("geometry_error_budget")
    snapshot_ref = {
        "snapshot_id": snapshot.get("snapshot_id", "unknown"),
        "snapshot_revision": snapshot.get("snapshot_revision", "unknown"),
        "source_fingerprint": snapshot.get("source_fingerprint", "unknown")
    }

    for occurrence in snapshot.get("occurrences", []):
        local_diagnostics = []
        def block(code, message, evidence=None):
            local_diagnostics.append(add_diagnostic(code, occurrence, message, evidence=evidence))
        def uncertain(code, message, evidence=None):
            local_diagnostics.append(add_diagnostic(code, occurrence, message, severity="warning", evidence=evidence))

        for error in global_errors:
            block("NESTING_JOB_SNAPSHOT_INVALID", error)
        for source_diagnostic in snapshot.get("diagnostics", []):
            if "nesting" in source_diagnostic.get("blocking_actions", []):
                block("NESTING_SOURCE_DIAGNOSTIC_BLOCKS", source_diagnostic.get("message", source_diagnostic.get("code", "Blocking source diagnostic")))

        part_key = (occurrence.get("part_definition_id"), occurrence.get("part_revision"))
        part = parts.get(part_key)
        material = materials.get(occurrence.get("material_id"))
        if part is None:
            block("NESTING_PART_REVISION_UNRESOLVED", "The exact Part Definition revision is not present in the input snapshot.")
        elif part_profile_resolver is None:
            uncertain("NESTING_FDM_PROFILE_RESOLVER_UNAVAILABLE", "The exact FDM Part Profile resource has not been resolved.")
        else:
            profile_ref = part.get("profile_resource", {})
            profile_result = part_profile_resolver.resolve_part_profile(ResourceReference(
                profile_ref.get("resource_id", ""), profile_ref.get("revision", ""),
                profile_ref.get("content_fingerprint", "")
            ))
            if profile_result.outcome != "success_exact":
                uncertain("NESTING_FDM_PROFILE_RESOURCE_UNRESOLVED", "The exact FDM Part Profile revision or fingerprint could not be verified.")
            else:
                resolved_profile = profile_result.value
                for error in validate_semantics(resolved_profile):
                    block("NESTING_FDM_PROFILE_INVALID", error)
                definition = resolved_profile.get("part_definition", {})
                if definition.get("entity_id") != part.get("part_definition_id") or definition.get("revision") != part.get("part_revision"):
                    block("NESTING_FDM_PROFILE_IDENTITY_MISMATCH", "Resolved FDM Part Profile identity/revision does not match the job snapshot.")
                if definition.get("material_id") != part.get("material_id"):
                    block("NESTING_FDM_PROFILE_MATERIAL_MISMATCH", "Resolved FDM Part Profile material does not match the job snapshot.")
                profile_thickness = _length_mm(definition.get("nominal_dimensions", {}).get("thickness"))
                snapshot_thickness = _length_mm(part.get("nominal_thickness"))
                if profile_thickness is None or snapshot_thickness is None or abs(profile_thickness - snapshot_thickness) > 1e-6:
                    block("NESTING_FDM_PROFILE_THICKNESS_MISMATCH", "Resolved FDM Part Profile thickness does not match the job snapshot.")
                faces = resolved_profile.get("physical_faces", [])
                if any(face.get("mapping_confidence") != "verified" for face in faces):
                    block("NESTING_FDM_PROFILE_FACE_MAPPING_UNVERIFIED", "Resolved FDM Part Profile does not contain verified Face A/Face B mappings.")
                face_states = [face.get("state") for face in faces]
                derived_face_state = "asymmetric" if "asymmetric" in face_states else (
                    "unknown" if "unknown" in face_states else (
                        "equivalent" if face_states and all(value == "equivalent" for value in face_states) else "known"
                    )
                )
                if derived_face_state != part.get("face_state"):
                    block("NESTING_FDM_PROFILE_FACE_STATE_MISMATCH", "Resolved FDM face state does not match the job snapshot projection.")
                profile_grain = definition.get("grain_direction")
                if part.get("grain_state") == "known" and not _vector_is_direction(profile_grain):
                    block("NESTING_FDM_PROFILE_GRAIN_MISSING", "Job snapshot declares a grain direction that is absent from the resolved FDM Part Profile.")
                if part.get("grain_state") == "not-applicable" and _vector_is_direction(profile_grain):
                    block("NESTING_FDM_PROFILE_GRAIN_STATE_MISMATCH", "Job snapshot declares no grain direction but the resolved FDM Part Profile contains one.")
                geometry_resources = [
                    resource for geometry_set in resolved_profile.get("geometry_sets", [])
                    for resource in geometry_set.get("resources", [])
                ]
                nesting_ref = part.get("nesting_profile_resource", {})
                if not any(resource.get("resource_id") == nesting_ref.get("resource_id")
                           and resource.get("revision") == nesting_ref.get("revision")
                           for resource in geometry_resources):
                    block("NESTING_FDM_PROFILE_REGION_REFERENCE_MISMATCH", "Resolved FDM Part Profile does not reference the exact nesting-region resource revision declared by the job snapshot.")
        if material is None:
            block("NESTING_MATERIAL_UNRESOLVED", "The occurrence material does not resolve to a Material Definition.")
        elif material.get("identity_state") != "resolved":
            block("NESTING_MATERIAL_IDENTITY_UNRESOLVED", "Material identity is provisional or unknown; an explicit reviewed mapping is required.")
        if part is not None and material is not None:
            part_thickness = _length_mm(part.get("nominal_thickness"))
            material_thickness = _length_mm(material.get("nominal_thickness"))
            if part_thickness is None or material_thickness is None:
                block("NESTING_THICKNESS_UNRESOLVED", "Part or material nominal thickness is missing or uses an unsupported unit.")
            elif abs(part_thickness - material_thickness) > 1e-6:
                block("NESTING_MATERIAL_THICKNESS_MISMATCH", "Part nominal thickness does not match the referenced material.")

        matching_stocks = []
        face_compatible_stocks = []
        if part is not None and material is not None:
            target_thickness = _length_mm(part.get("nominal_thickness"))
            for stock in stocks:
                stock_thickness = _length_mm(stock.get("thickness"))
                if (stock.get("material_id") == material.get("material_id")
                    and stock.get("identity_state") == "resolved"
                    and target_thickness is not None and stock_thickness is not None
                    and abs(target_thickness - stock_thickness) <= 1e-6):
                    face_compatible_stocks.append(stock)
                    face_state = stock.get("face_state", "unknown")
                    face_mapping = stock.get("face_mapping_state", "unknown")
                    if face_state == "unknown" or face_mapping not in {"verified", "not-applicable"}:
                        continue
                    if face_state == "asymmetric" and face_mapping != "verified":
                        continue
                    matching_stocks.append(stock)
        if face_compatible_stocks and not matching_stocks:
            block("NESTING_STOCK_FACE_MAPPING_UNRESOLVED", "Compatible stock exists, but its physical face state/mapping is unresolved.")
        elif not matching_stocks:
            block("NESTING_NO_COMPATIBLE_STOCK", "No resolved stock definition matches the occurrence material and nominal thickness.")

        orientation = occurrence.get("orientation_policy", "inherit")
        if orientation == "inherit":
            orientation = job_orientation
        if orientation not in SUPPORTED_ORIENTATION_POLICIES:
            block("NESTING_ORIENTATION_POLICY_UNSUPPORTED", "The requested orientation policy is not supported by the initial N0 profile.")
        grain_policy = occurrence.get("grain_policy", "inherit")
        if grain_policy == "inherit":
            grain_policy = job_grain
        if grain_policy not in SUPPORTED_GRAIN_POLICIES:
            block("NESTING_GRAIN_POLICY_UNRESOLVED", "The effective grain policy is unknown or unsupported.")

        if part is not None:
            if part.get("face_mapping_state") != "verified":
                block("NESTING_FACE_MAPPING_UNRESOLVED", "Physical Face A/Face B mapping is not verified.")
            if part.get("face_state") == "unknown":
                block("NESTING_FACE_STATE_UNKNOWN", "The physical-face relationship is unknown.")
            face_up = occurrence.get("face_up_policy", "unknown")
            if face_up == "unknown":
                block("NESTING_FACE_UP_POLICY_UNRESOLVED", "The occurrence does not declare which physical face may face upward.")
            elif face_up == "either" and part.get("face_state") != "equivalent":
                block("NESTING_FACE_UP_POLICY_INCOMPATIBLE", "Either-face-up is permitted only when the part's physical faces are explicitly equivalent.")
            if part.get("grain_state") == "unknown":
                block("NESTING_GRAIN_DIRECTION_UNRESOLVED", "The part grain state is unknown.")
            elif part.get("grain_state") == "known" and grain_policy in {"preserve", "quarter-turn-allowed"} and not _vector_is_direction(part.get("grain_direction")):
                block("NESTING_PART_GRAIN_VECTOR_INVALID", "The selected grain policy requires a non-zero part grain direction.")

        part_has_grain = part is not None and part.get("grain_state") == "known"
        if part_has_grain and grain_policy in {"preserve", "quarter-turn-allowed"}:
            if not any(_vector_is_direction(stock.get("grain_direction")) for stock in matching_stocks):
                block("NESTING_STOCK_GRAIN_VECTOR_UNRESOLVED", "The selected grain policy requires a non-zero grain direction on compatible stock.")

        geometry_ref = part.get("nesting_profile_resource") if part else None
        descriptor = None
        if geometry_ref is None:
            block("NESTING_REGION_REFERENCE_MISSING", "The Part Definition has no revision-pinned nesting-profile resource.")
        else:
            reference = ResourceReference(
                geometry_ref["resource_id"], geometry_ref["revision"], geometry_ref["content_fingerprint"]
            )
            resolved = geometry_service.resolve_planar_region(reference)
            if resolved.outcome not in {"success_exact", "success_approximate"}:
                if resolved.outcome == "indeterminate":
                    uncertain("NESTING_REGION_RESOURCE_UNRESOLVED", "The exact CGM region revision or fingerprint could not be verified.")
                else:
                    block("NESTING_REGION_RESOURCE_UNSUPPORTED", "The referenced CGM resource is not supported as a planar region.")
            else:
                descriptor = resolved.value
                descriptor_errors = validate_planar_region_descriptor(descriptor)
                for error in descriptor_errors:
                    block("NESTING_REGION_DESCRIPTOR_INVALID", error)
                if descriptor.get("topology", {}).get("validation_state") != "valid":
                    block("NESTING_REGION_TOPOLOGY_NOT_VALIDATED", "The planar-region descriptor does not declare validated topology.")
                if descriptor.get("quality", {}).get("semantic_confidence") != "verified":
                    block("NESTING_REGION_SEMANTICS_UNVERIFIED", "The nesting-region semantic interpretation is not verified.")
                if descriptor.get("quality", {}).get("state") not in {"exact", "bounded-approximation"}:
                    block("NESTING_REGION_QUALITY_UNSUPPORTED", "Opaque, tessellated, unbounded-approximation or invalid geometry is not eligible for automatic Nesting.")
                else:
                    checked = geometry_service.validate_planar_region(
                        descriptor, descriptor.get("plane", {}).get("planarity_tolerance")
                    )
                    if checked.outcome not in {"success_exact", "success_approximate"}:
                        if checked.outcome == "indeterminate":
                            uncertain("NESTING_GEOMETRY_VALIDATION_INDETERMINATE", "The geometry provider could not establish planar-region validity.")
                        else:
                            block("NESTING_PLANAR_REGION_VALIDATION_FAILED", "The geometry provider rejected the planar-region topology or planarity.")
                    if descriptor.get("quality", {}).get("state") == "bounded-approximation":
                        if job_error_budget is None:
                            uncertain("NESTING_APPROXIMATION_BUDGET_MISSING", "A bounded approximation requires an explicit job geometry error budget.")
                        else:
                            assessment = geometry_service.assess_error_bound(descriptor, job_error_budget)
                            if assessment.outcome == "invalid_input":
                                block("NESTING_APPROXIMATION_ERROR_EXCEEDS_BUDGET", "The declared geometry approximation error exceeds the job decision budget.")
                            elif assessment.outcome not in {"success_exact", "success_approximate"}:
                                uncertain("NESTING_APPROXIMATION_ERROR_UNVERIFIED", "The approximation error could not be verified against the job decision budget.")

        if local_diagnostics:
            states = [item for item in diagnostics if item["diagnostic_id"] in local_diagnostics]
            state = "indeterminate" if states and all(x["severity"] == "warning" for x in states) else "blocked"
        else:
            state = "eligible"
        evaluation = {
            "occurrence_id": occurrence["occurrence_id"],
            "part_definition_id": occurrence["part_definition_id"],
            "part_revision": occurrence["part_revision"],
            "requested_quantity": occurrence["quantity"],
            "state": state,
            "diagnostic_ids": local_diagnostics
        }
        if geometry_ref:
            evaluation["geometry_resource"] = {
                "resource_id": geometry_ref["resource_id"],
                "revision": geometry_ref["revision"],
                "content_fingerprint": geometry_ref["content_fingerprint"]
            }
        evaluations.append(evaluation)

    states = [item["state"] for item in evaluations]
    if states and all(state == "eligible" for state in states):
        overall = "eligible"
    elif states and all(state == "blocked" for state in states):
        overall = "blocked"
    elif states and all(state == "indeterminate" for state in states):
        overall = "indeterminate"
    else:
        overall = "partial" if states else "blocked"

    report_id = f"nesting-report:{snapshot_ref['snapshot_id']}:{snapshot_ref['snapshot_revision']}:{validator_version}"
    return {
        "schema_version": "1.0",
        "report_id": report_id,
        "input_snapshot": snapshot_ref,
        "validator": {"validator_id": "forgecore.nesting.n0", "version": validator_version},
        "overall_state": overall,
        "evaluations": evaluations,
        "diagnostics": diagnostics
    }
