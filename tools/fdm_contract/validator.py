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


LENGTH_TO_MM = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4}


def _length_mm(quantity):
    if not isinstance(quantity, dict) or quantity.get("dimension") != "length":
        return None
    factor = LENGTH_TO_MM.get(quantity.get("unit"))
    return None if factor is None else quantity.get("value") * factor


def validate_job_snapshot(snapshot):
    """Validate cross-entity links in a schema-valid job input snapshot.

    Does not resolve FDM/CGM resource bytes or certify geometric eligibility.
    """
    errors = []
    job = snapshot.get("job", {})
    materials = snapshot.get("materials", [])
    parts = snapshot.get("part_definitions", [])
    occurrences = snapshot.get("occurrences", [])
    stocks = snapshot.get("stocks", [])
    ids = [snapshot.get("snapshot_id"), job.get("job_id")]
    ids += [x.get("material_id") for x in materials]
    ids += [x.get("part_definition_id") for x in parts]
    ids += [x.get("occurrence_id") for x in occurrences]
    ids += [x.get("stock_id") for x in stocks]
    ids = [value for value in ids if value]
    duplicates = sorted(value for value, count in Counter(ids).items() if count > 1)
    if duplicates:
        errors.append(f"duplicate persistent IDs: {', '.join(duplicates)}")
    material_by_id = {x.get("material_id"): x for x in materials}
    part_keys = [(x.get("part_definition_id"), x.get("part_revision")) for x in parts]
    if len(part_keys) != len(set(part_keys)):
        errors.append("duplicate Part Definition revision references in snapshot")
    part_by_key = {(x.get("part_definition_id"), x.get("part_revision")): x for x in parts}
    for part in parts:
        if part.get("material_id") not in material_by_id:
            errors.append(f"part {part.get('part_definition_id')} references unknown material {part.get('material_id')}")
    for occurrence in occurrences:
        key = (occurrence.get("part_definition_id"), occurrence.get("part_revision"))
        part = part_by_key.get(key)
        if part is None:
            errors.append(f"occurrence {occurrence.get('occurrence_id')} part revision does not resolve: {key[0]}@{key[1]}")
            continue
        if occurrence.get("material_id") != part.get("material_id"):
            errors.append(f"occurrence {occurrence.get('occurrence_id')} material differs from its Part Definition; material overrides are not supported in this profile")
    for stock in stocks:
        material = material_by_id.get(stock.get("material_id"))
        if material is None:
            errors.append(f"stock {stock.get('stock_id')} references unknown material {stock.get('material_id')}")
            continue
        st, mt = _length_mm(stock.get("thickness")), _length_mm(material.get("nominal_thickness"))
        if st is None:
            errors.append(f"stock {stock.get('stock_id')} has unsupported thickness unit or dimension")
        if st is not None and mt is not None and abs(st-mt) > 1e-6:
            errors.append(f"stock {stock.get('stock_id')} thickness does not match material {material.get('material_id')}")
    for part in parts:
        material = material_by_id.get(part.get("material_id"))
        if material is None:
            continue
        pt, mt = _length_mm(part.get("nominal_thickness")), _length_mm(material.get("nominal_thickness"))
        if pt is None:
            errors.append(f"part {part.get('part_definition_id')} has unsupported nominal thickness unit or dimension")
        if pt is not None and mt is not None and abs(pt-mt) > 1e-6:
            errors.append(f"part {part.get('part_definition_id')} thickness does not match material {material.get('material_id')}")
    return errors

def validate_planar_region_descriptor(descriptor):
    """Check descriptor declarations only; geometric predicates belong to a provider."""
    errors = []
    topology = descriptor.get("topology", {})
    loops = topology.get("loops", [])
    loop_ids = [x.get("loop_id") for x in loops if x.get("loop_id")]
    segment_ids = [s.get("segment_id") for x in loops for s in x.get("segments", []) if s.get("segment_id")]
    all_ids = loop_ids + segment_ids
    duplicates = sorted(value for value, count in Counter(all_ids).items() if count > 1)
    if duplicates:
        errors.append(f"duplicate topology IDs: {', '.join(duplicates)}")
    outer_ids = {x.get("loop_id") for x in loops if x.get("role") == "outer"}
    if not outer_ids:
        errors.append("planar region requires at least one outer loop")
    if topology.get("validation_state") == "valid":
        for loop in loops:
            if loop.get("closure_state") != "closed":
                errors.append(f"valid topology requires closed loops: {loop.get('loop_id')}")
            if loop.get("orientation") not in {"clockwise", "counter-clockwise"}:
                errors.append(f"valid topology requires resolved loop orientation: {loop.get('loop_id')}")
    for loop in loops:
        if loop.get("role") == "inner" and loop.get("containment_parent_loop_id") not in outer_ids:
            errors.append(f"inner loop {loop.get('loop_id')} containment parent must resolve to an outer loop")
    if descriptor.get("quality", {}).get("state") == "bounded-approximation":
        if not descriptor.get("quality", {}).get("maximum_deviation") and not descriptor.get("representation", {}).get("maximum_deviation"):
            errors.append("bounded approximation requires a maximum deviation error bound")
    if descriptor.get("representation", {}).get("kind") == "opaque":
        if topology.get("validation_state") == "valid" or descriptor.get("quality", {}).get("state") not in {"opaque", "invalid"}:
            errors.append("opaque geometry cannot claim validated topology or non-opaque quality")
    return errors
