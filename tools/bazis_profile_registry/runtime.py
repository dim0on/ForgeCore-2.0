#!/usr/bin/env python3
"""Evidence-gated execution of BAZIS Mapping Profile rules."""
from __future__ import annotations
import json
import math
from typing import Any
from loader import ProfileError, SourceIdentity, resolve_profile, validate_semantics

def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def _typed_value(record: dict[str, Any]) -> dict[str, Any] | None:
    raw = record.get("raw_fields", {})
    value = raw.get("typed_value") if isinstance(raw, dict) else None
    return value if isinstance(value, dict) and isinstance(value.get("kind"), str) else None

def _matches(rule: dict[str, Any], record: dict[str, Any]) -> bool:
    if record.get("locator") != rule["source_locator"]["path"]:
        return False
    typed = _typed_value(record)
    if typed is None or typed["kind"] != rule["source_type"]:
        return False
    expected = rule.get("source_value_match")
    if expected is None:
        return "value" not in typed
    return _canonical(typed) == _canonical(expected)

def _relation_transform(rule: dict[str, Any], record: dict[str, Any],
                        record_locators: set[str]) -> list[dict[str, Any]]:
    """Resolve only an explicitly declared relation type on an exact source record."""
    params = rule["transform"].get("parameters", {})
    relation_type = params.get("relation_type")
    cardinality = params.get("cardinality", "many")
    if not isinstance(relation_type, str) or not relation_type:
        raise ProfileError("runtime_relation_type_missing",
                           f"{rule['rule_id']}: relation_type is required")
    if cardinality not in {"one", "many"}:
        raise ProfileError("runtime_relation_cardinality_unsupported",
                           f"{rule['rule_id']}: cardinality must be one or many")
    raw_relations = record.get("relationships")
    if not isinstance(raw_relations, list):
        raise ProfileError("runtime_relationships_invalid",
                           f"{rule['rule_id']}: relationships must be an array")
    for index, item in enumerate(raw_relations):
        if (not isinstance(item, dict) or not isinstance(item.get("relation_type"), str)
                or not isinstance(item.get("target_locator"), str) or not item.get("target_locator")
                or "raw_value" not in item):
            raise ProfileError("runtime_relationship_record_invalid",
                               f"{rule['rule_id']}: malformed relationship observation at index {index}")
    selected = [(index, item) for index, item in enumerate(raw_relations)
                if item["relation_type"] == relation_type]
    targets = []
    for source_index, item in selected:
        target = item["target_locator"]
        if target not in record_locators:
            raise ProfileError("runtime_relation_target_missing",
                               f"{rule['rule_id']}: target {target!r} is absent from observations")
        targets.append({"relation_type": relation_type, "target_locator": target,
                        "raw_value": item.get("raw_value"), "source_observation_index": source_index})
    if cardinality == "one" and len(targets) > 1:
        raise ProfileError("runtime_relation_cardinality_conflict",
                           f"{rule['rule_id']}: expected at most one {relation_type!r} target")
    # Preserve the source observation order; it is provenance, not inferred domain ordering.
    return targets


def _transform(rule: dict[str, Any], typed: dict[str, Any]) -> tuple[bool, Any]:
    kind = rule["transform"]["kind"]
    params = rule["transform"].get("parameters", {})
    if kind in {"preserve_raw", "opaque_preserve"}:
        return False, typed
    if kind == "relation":
        raise ProfileError("runtime_relation_requires_record",
                           f"{rule['rule_id']}: relation transform requires record context")
    if "value" not in typed:
        raise ProfileError("runtime_value_missing", f"{rule['rule_id']}: typed value has no scalar value")
    value = typed["value"]
    if kind == "identity":
        return True, value
    if kind == "enum_map":
        table = params.get("values", params)
        key = str(value)
        if key not in table:
            raise ProfileError("runtime_enum_unmapped", f"{rule['rule_id']}: no enum mapping for {key!r}")
        return True, table[key]
    if kind == "scalar_cast":
        target = params.get("to")
        if target == "string":
            return True, str(value)
        if target == "integer" and isinstance(value, (int, float)) and not isinstance(value, bool):
            if isinstance(value, float) and not value.is_integer():
                raise ProfileError("runtime_cast_loss", f"{rule['rule_id']}: non-integral value")
            return True, int(value)
        if target == "number" and isinstance(value, (int, float)) and not isinstance(value, bool):
            result = float(value)
            if not math.isfinite(result):
                raise ProfileError("runtime_non_finite", f"{rule['rule_id']}: non-finite result")
            return True, result
        if target == "boolean" and isinstance(value, bool):
            return True, value
        raise ProfileError("runtime_cast_unsupported", f"{rule['rule_id']}: unsupported cast to {target!r}")
    if kind == "unit_conversion":
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ProfileError("runtime_unit_value_invalid", f"{rule['rule_id']}: numeric value required")
        factor, offset = params.get("factor"), params.get("offset", 0)
        if not isinstance(factor, (int, float)) or not isinstance(offset, (int, float)):
            raise ProfileError("runtime_unit_parameters_invalid", f"{rule['rule_id']}: numeric factor/offset required")
        result = value * factor + offset
        if not math.isfinite(result):
            raise ProfileError("runtime_non_finite", f"{rule['rule_id']}: non-finite result")
        return True, result
    raise ProfileError("runtime_transform_unsupported", f"{rule['rule_id']}: transform {kind!r} is not implemented")

def execute_profile(profile: dict[str, Any], identity: SourceIdentity,
                    observation: dict[str, Any], expected_source_sha256: str | None = None) -> dict[str, Any]:
    """Apply verified rules to exact matching records; never guesses or falls back."""
    validate_semantics(profile, "runtime profile")
    resolve_profile([profile], identity)
    if observation.get("observation_schema_version") != "1.0":
        raise ProfileError("runtime_observation_version_unsupported", "observation schema version must be 1.0")
    adapter = profile["adapter"]
    if observation.get("adapter_id") != adapter["id"] or observation.get("adapter_version") != adapter["version"]:
        raise ProfileError("runtime_adapter_mismatch", "observation adapter identity/version does not match profile")
    source_hash = observation.get("source_sha256")
    if not isinstance(source_hash, str) or len(source_hash) != 64:
        raise ProfileError("runtime_source_hash_invalid", "observation source_sha256 must be a SHA-256 hex digest")
    try:
        int(source_hash, 16)
    except ValueError as exc:
        raise ProfileError("runtime_source_hash_invalid", "observation source_sha256 is not hexadecimal") from exc
    if expected_source_sha256 is not None and source_hash != expected_source_sha256:
        raise ProfileError("runtime_source_hash_mismatch", "observation does not belong to the expected source artifact")
    data = observation.get("data")
    records = data.get("records") if isinstance(data, dict) else None
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ProfileError("runtime_records_invalid", "observation data.records must be an array of objects")
    mapped: dict[str, dict[str, Any]] = {}
    diagnostics, applied = [], []
    record_locators = {record.get("locator") for record in records
                       if isinstance(record.get("locator"), str)}
    if len(record_locators) != len(records):
        raise ProfileError("runtime_duplicate_or_invalid_locator",
                           "Every observation record must have a unique non-empty locator")
    for rule in profile["rules"]:
        rid, status = rule["rule_id"], rule["evidence_status"]
        if status != "verified":
            diagnostics.append({"code": "rule_not_verified", "severity": "warning",
                                "rule_id": rid, "message": f"Rule status {status!r}; semantic promotion skipped."})
            continue
        matches = [record for record in records if _matches(rule, record)]
        if not matches:
            diagnostics.append({"code": "rule_source_not_found", "severity": "info",
                                "rule_id": rid, "message": "No observation matched exact source locator/type/value."})
            continue
        for record in matches:
            locator, typed = record["locator"], _typed_value(record)
            if rule["transform"]["kind"] == "relation":
                resolved = _relation_transform(rule, record, record_locators)
                target = rule["target_field"]
                entity = mapped.setdefault(locator, {"source_locator": locator, "fields": {}, "relationships": {}})
                bucket = entity["relationships"].setdefault(target, [])
                if bucket and any(item.get("rule_id") != rid for item in bucket):
                    raise ProfileError("runtime_target_conflict",
                                       f"{locator}: conflicting rules target relationship field {target!r}")
                for edge in resolved:
                    edge_record = {**edge, "rule_id": rid, "profile_id": profile["profile_id"],
                        "profile_revision": profile["profile_revision"],
                        "evidence_refs": list(rule["evidence_refs"])}
                    bucket.append(edge_record)
                applied.append({"rule_id": rid, "source_locator": locator,
                                "target_field": target, "relationship_count": len(resolved)})
                continue
            promote, value = _transform(rule, typed)
            if not promote:
                diagnostics.append({"code": "raw_value_preserved", "severity": "info",
                                    "rule_id": rid, "message": "Raw data retained without semantic promotion."})
                continue
            target = rule["target_field"]
            entity = mapped.setdefault(locator, {"source_locator": locator, "fields": {}, "relationships": {}})
            if target in entity["fields"] and _canonical(entity["fields"][target]["value"]) != _canonical(value):
                raise ProfileError("runtime_target_conflict", f"{locator}: conflicting rules target {target!r}")
            entity["fields"][target] = {"value": value, "rule_id": rid,
                "profile_id": profile["profile_id"], "profile_revision": profile["profile_revision"],
                "evidence_refs": list(rule["evidence_refs"])}
            applied.append({"rule_id": rid, "source_locator": locator, "target_field": target})
    return {"mapping_status": "mapped" if applied else "no_semantics_promoted",
        "source_sha256": source_hash,
        "profile": {"profile_id": profile["profile_id"], "profile_revision": profile["profile_revision"]},
        "source_identity": {"vendor": identity.vendor, "product": identity.product, "build": identity.build,
            "path": identity.path, "format_revision": identity.format_revision,
            "api_revision": identity.api_revision, "exporter_revision": identity.exporter_revision},
        "adapter": {"adapter_id": adapter["id"], "adapter_version": adapter["version"]},
        "records": [mapped[key] for key in sorted(mapped)], "applied_rules": applied,
        "diagnostics": diagnostics,
        "runtime_capabilities": ["identity", "enum_map", "scalar_cast", "unit_conversion",
                                 "raw_preservation", "exact_locator_type_value_match",
                                 "explicit_relation_type_resolution"],
        "runtime_limitations": ["no heuristic locator matching", "no implicit defaults",
            "no relationship inference", "no relation type discovery", "no coordinate/geometry transform execution",
            "no automatic semantic promotion for non-verified rules"]}
