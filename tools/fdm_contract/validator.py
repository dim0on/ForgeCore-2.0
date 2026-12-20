"""Semantic validation for the draft FDM Production Part Profile contract.

This module validates profile-level cross references and safety gates. It does not
resolve CGM resources, verify geometric topology, or certify production readiness.
"""

from collections import Counter

TRUSTED_FEATURE_STATUSES = {"authored", "imported-explicit", "recognized"}


def validate_semantics(profile):
    errors = []
    faces = profile.get("physical_faces", [])
    sides = [face.get("side") for face in faces]
    if Counter(sides) != Counter({"face-a": 1, "face-b": 1}):
        errors.append("physical_faces must contain exactly one Face A and one Face B")

    ids = []
    part = profile.get("part_definition", {})
    if part.get("entity_id"):
        ids.append(part["entity_id"])
    ids.extend(x.get("geometry_set_id") for x in profile.get("geometry_sets", []))
    ids.extend(x.get("feature_id") for x in profile.get("manufacturing_features", []))
    ids.extend(x.get("operation_id") for x in profile.get("manufacturing_operations", []))
    ids.extend(x.get("loop_id") for x in profile.get("boundary_assignments", []))
    ids.extend(
        segment.get("segment_id")
        for loop in profile.get("boundary_assignments", [])
        for segment in loop.get("edge_segments", [])
    )
    ids = [value for value in ids if value]
    duplicates = sorted(value for value, count in Counter(ids).items() if count > 1)
    if duplicates:
        errors.append(f"duplicate persistent IDs: {', '.join(duplicates)}")

    feature_ids = {x.get("feature_id") for x in profile.get("manufacturing_features", [])}
    for face in faces:
        missing = sorted(set(face.get("features", [])) - feature_ids)
        if missing:
            errors.append(f"face {face.get('side')} references missing features: {', '.join(missing)}")

    features = {x.get("feature_id"): x for x in profile.get("manufacturing_features", [])}
    for operation in profile.get("manufacturing_operations", []):
        operation_id = operation.get("operation_id", "<unknown>")
        targets = operation.get("target_feature_ids", [])
        missing = sorted(set(targets) - set(features))
        if missing:
            errors.append(f"operation {operation_id} references missing features: {', '.join(missing)}")
            continue
        if operation.get("status") == "validated":
            for feature_id in targets:
                feature = features[feature_id]
                if feature.get("status") not in TRUSTED_FEATURE_STATUSES:
                    errors.append(
                        f"validated operation {operation_id} targets untrusted feature {feature_id}"
                    )
                if feature.get("source_confidence") != "verified":
                    errors.append(
                        f"validated operation {operation_id} targets feature {feature_id} "
                        "without verified source confidence"
                    )
    return errors
