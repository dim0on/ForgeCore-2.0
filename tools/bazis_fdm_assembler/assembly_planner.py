#!/usr/bin/env python3
"""Build a non-persistent, evidence-preserving FDM assembly plan from synthetic/runtime results."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


class AssemblyError(ValueError):
    pass


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise AssemblyError(f"cannot read JSON input {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise AssemblyError(f"JSON input {path} must be an object")
    return value


def validate_plan(plan: dict[str, Any], schema: dict[str, Any]) -> None:
    errors = sorted(Draft202012Validator(schema).iter_errors(plan),
                    key=lambda error: list(error.absolute_path))
    if errors:
        first = errors[0]
        where = "/".join(str(part) for part in first.absolute_path) or "$"
        raise AssemblyError(f"assembly plan schema error at {where}: {first.message}")


def build_candidates(plan: dict[str, Any], snapshot: dict[str, Any],
                     runtime: dict[str, Any]) -> dict[str, Any]:
    source = snapshot.get("source", {})
    identity = snapshot.get("source_identity", {})
    adapter = snapshot.get("adapter", {})
    compatibility = plan["compatibility"]

    if source.get("sha256") != runtime.get("source_sha256"):
        raise AssemblyError("source fingerprint mismatch between snapshot and runtime result")
    if runtime.get("adapter") != {
        "adapter_id": compatibility["adapter_id"],
        "adapter_version": compatibility["adapter_version"],
    }:
        raise AssemblyError("runtime adapter does not match assembly plan")
    if runtime.get("profile") != {
        "profile_id": compatibility["profile_id"],
        "profile_revision": compatibility["profile_revision"],
    }:
        raise AssemblyError("runtime mapping profile does not match assembly plan")
    if adapter.get("adapter_id") != compatibility["adapter_id"] or adapter.get("adapter_version") != compatibility["adapter_version"]:
        raise AssemblyError("snapshot adapter does not match assembly plan")
    runtime_identity = runtime.get("source_identity")
    if not isinstance(runtime_identity, dict):
        raise AssemblyError("runtime result does not carry exact source identity")
    expected_identity = {
        "vendor": compatibility["vendor"],
        "product": compatibility["product"],
        "build": compatibility["build"],
        "path": compatibility["source_format"],
        "format_revision": compatibility["format_revision"],
    }
    for key, expected in expected_identity.items():
        if runtime_identity.get(key) != expected:
            raise AssemblyError(f"runtime source identity mismatch for {key}")
    if identity.get("identity_status") != "verified":
        raise AssemblyError("snapshot source identity is not verified")
    for key in ("vendor", "product", "build", "format_revision"):
        if identity.get(key) != expected_identity[key]:
            raise AssemblyError(f"snapshot source identity mismatch for {key}")

    snapshot_records = snapshot.get("records")
    if not isinstance(snapshot_records, list):
        raise AssemblyError("snapshot records must be an array")
    snapshot_locators: set[str] = set()
    source_relationship_count = 0
    for record in snapshot_records:
        if not isinstance(record, dict) or not isinstance(record.get("locator"), str) or not record["locator"]:
            raise AssemblyError("snapshot contains a record with invalid locator")
        locator = record["locator"]
        if locator in snapshot_locators:
            raise AssemblyError("snapshot contains duplicate record locators")
        snapshot_locators.add(locator)
        relationships = record.get("relationships")
        if not isinstance(relationships, list):
            raise AssemblyError(f"snapshot record {locator!r} has invalid relationships")
        source_relationship_count += len(relationships)

    runtime_records = runtime.get("records")
    if not isinstance(runtime_records, list):
        raise AssemblyError("runtime records must be an array")
    records_by_locator: dict[str, dict[str, Any]] = {}
    for record in runtime_records:
        if not isinstance(record, dict) or not isinstance(record.get("source_locator"), str):
            raise AssemblyError("runtime record has no valid source_locator")
        locator = record["source_locator"]
        if not locator or locator in records_by_locator:
            raise AssemblyError("runtime records contain an empty or duplicate source_locator")
        if not isinstance(record.get("fields"), dict) or not isinstance(record.get("relationships"), dict):
            raise AssemblyError(f"runtime record {locator!r} has invalid fields/relationships")
        if locator not in snapshot_locators:
            raise AssemblyError(f"runtime record {locator!r} is absent from source snapshot")
        records_by_locator[locator] = record

    bindings = plan["entity_bindings"]
    binding_by_locator: dict[str, dict[str, Any]] = {}
    for binding in bindings:
        locator = binding["source_locator"]
        if locator in binding_by_locator:
            raise AssemblyError(f"multiple entity bindings target source locator {locator!r}")
        if locator not in records_by_locator:
            raise AssemblyError(f"bound source locator {locator!r} is absent from runtime results")
        binding_by_locator[locator] = binding

    candidates: list[dict[str, Any]] = []
    for locator in sorted(binding_by_locator):
        binding = binding_by_locator[locator]
        record = records_by_locator[locator]
        fields = record["fields"]
        missing = [key for key in binding["required_runtime_fields"] if key not in fields]
        if missing:
            raise AssemblyError(f"{locator}: required runtime fields missing: {', '.join(missing)}")
        properties: dict[str, Any] = {}
        for runtime_key, fdm_property in sorted(binding["property_map"].items()):
            item = fields.get(runtime_key)
            if not isinstance(item, dict) or not all(k in item for k in ("value", "rule_id", "profile_id", "profile_revision", "evidence_refs")):
                raise AssemblyError(f"{locator}: runtime field {runtime_key!r} lacks required provenance")
            if item["profile_id"] != compatibility["profile_id"] or item["profile_revision"] != compatibility["profile_revision"]:
                raise AssemblyError(f"{locator}: field {runtime_key!r} has foreign profile provenance")
            if (not isinstance(item["rule_id"], str) or not item["rule_id"]
                    or not isinstance(item["evidence_refs"], list) or not item["evidence_refs"]
                    or any(not isinstance(ref, str) or not ref for ref in item["evidence_refs"])):
                raise AssemblyError(f"{locator}: field {runtime_key!r} has invalid provenance")
            if fdm_property in properties:
                raise AssemblyError(f"{locator}: multiple runtime fields target FDM property {fdm_property!r}")
            properties[fdm_property] = {
                "value": item["value"],
                "provenance": {
                    "source_locator": locator,
                    "rule_id": item["rule_id"],
                    "profile_id": item["profile_id"],
                    "profile_revision": item["profile_revision"],
                    "evidence_refs": item["evidence_refs"],
                    "source_sha256": source["sha256"],
                },
            }
        candidate_key = "\0".join((source["sha256"], plan["plan_id"], plan["plan_revision"], locator, binding["entity_type_id"]))
        candidate_id = hashlib.sha256(candidate_key.encode("utf-8")).hexdigest()
        candidates.append({
            "candidate_id": candidate_id,
            "source_locator": locator,
            "entity_type_id": binding["entity_type_id"],
            "assembly_rule_id": binding["rule_id"],
            "properties": properties,
            "relations": [],
            "candidate_status": "unpersisted_candidate",
        })

    candidate_by_locator = {item["source_locator"]: item for item in candidates}
    for candidate in candidates:
        locator = candidate["source_locator"]
        binding = binding_by_locator[locator]
        raw_relations = records_by_locator[locator]["relationships"]
        for runtime_relation_key, declaration in sorted(binding["relation_map"].items()):
            edges = raw_relations.get(runtime_relation_key, [])
            if not isinstance(edges, list):
                raise AssemblyError(f"{locator}: relationship bucket {runtime_relation_key!r} is not an array")
            if declaration["cardinality"] == "one" and len(edges) > 1:
                raise AssemblyError(f"{locator}: relationship {runtime_relation_key!r} exceeds cardinality one")
            for edge in edges:
                if not isinstance(edge, dict) or not isinstance(edge.get("target_locator"), str):
                    raise AssemblyError(f"{locator}: malformed relationship edge")
                if edge.get("relation_type") != declaration["relation_type"]:
                    raise AssemblyError(f"{locator}: runtime relation type does not match assembly declaration")
                source_index = edge.get("source_observation_index")
                if not isinstance(source_index, int) or isinstance(source_index, bool) or source_index < 0:
                    raise AssemblyError(f"{locator}: relationship edge has invalid source observation index")
                target = candidate_by_locator.get(edge["target_locator"])
                if target is None:
                    raise AssemblyError(f"{locator}: relationship target {edge['target_locator']!r} has no explicit entity binding")
                if target["entity_type_id"] not in declaration["allowed_target_entity_types"]:
                    raise AssemblyError(f"{locator}: relationship target entity type is not allowed")
                if (not isinstance(edge.get("rule_id"), str) or not edge["rule_id"]
                        or edge.get("profile_id") != compatibility["profile_id"]
                        or edge.get("profile_revision") != compatibility["profile_revision"]
                        or not isinstance(edge.get("evidence_refs"), list) or not edge["evidence_refs"]
                        or any(not isinstance(ref, str) or not ref for ref in edge["evidence_refs"])):
                    raise AssemblyError(f"{locator}: relationship edge lacks matching mapping provenance")
                candidate["relations"].append({
                    "relation_type": declaration["relation_type"],
                    "target_candidate_id": target["candidate_id"],
                    "source_locator": locator,
                    "target_locator": edge["target_locator"],
                    "rule_id": edge["rule_id"],
                    "profile_id": edge["profile_id"],
                    "profile_revision": edge["profile_revision"],
                    "evidence_refs": edge["evidence_refs"],
                    "raw_value": edge.get("raw_value"),
                    "source_observation_index": edge.get("source_observation_index"),
                })

    unmapped_relationship_fields = []
    runtime_relationship_edge_count = 0
    for locator, record in sorted(records_by_locator.items()):
        mapped_keys = set(binding_by_locator.get(locator, {}).get("relation_map", {}))
        for field_name, edges in sorted(record["relationships"].items()):
            if not isinstance(edges, list):
                raise AssemblyError(f"{locator}: runtime relationship field {field_name!r} is not an array")
            runtime_relationship_edge_count += len(edges)
            if field_name not in mapped_keys:
                unmapped_relationship_fields.append({
                    "source_locator": locator,
                    "runtime_field": field_name,
                    "edge_count": len(edges),
                })

    return {
        "result_schema_version": "1.0",
        "result_status": "validated_candidate_plan",
        "persistent_fdm_document_created": False,
        "source_sha256": source["sha256"],
        "plan": {"plan_id": plan["plan_id"], "plan_revision": plan["plan_revision"]},
        "profile": runtime["profile"],
        "source_identity": runtime_identity,
        "adapter": runtime["adapter"],
        "entity_candidates": candidates,
        "coverage": {
            "snapshot_source_record_count": len(snapshot_locators),
            "runtime_mapped_record_count": len(records_by_locator),
            "candidate_entity_count": len(candidates),
            "snapshot_records_without_runtime_mapping": sorted(snapshot_locators - set(records_by_locator)),
            "runtime_records_without_entity_binding": sorted(set(records_by_locator) - set(binding_by_locator)),
            "source_relationship_observation_count": source_relationship_count,
            "runtime_relationship_edge_count": runtime_relationship_edge_count,
            "unmapped_runtime_relationship_fields": unmapped_relationship_fields,
            "raw_source_relationships_remain_in_snapshot": True,
        },
        "diagnostics": [],
        "limitations": [
            "Candidate IDs are planning identifiers, not persistent FDM entity IDs.",
            "No BAZIS semantics are inferred by this planner.",
            "No geometry is decoded or created.",
            "No nesting, CAM or NC eligibility is granted.",
            "Only explicit entity and relation bindings in the assembly plan are considered."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--plan-schema", type=Path, required=True)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--runtime-result", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        plan = load_json(args.plan)
        schema = load_json(args.plan_schema)
        snapshot = load_json(args.snapshot)
        runtime = load_json(args.runtime_result)
        validate_plan(plan, schema)
        result = build_candidates(plan, snapshot, runtime)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (AssemblyError, OSError) as exc:
        print(json.dumps({"status": "rejected", "message": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
