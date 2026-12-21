#!/usr/bin/env python3
"""Build a loss-aware structural snapshot from adapter-decoded BAZIS observations.

This component does not decode B3D/FR3D and does not assign FDM semantics.
It validates source-bound record observations, references and opaque byte spans.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import stat
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


RUNNER_VERSION = "0.1.0"


class IntakeError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise IntakeError("invalid_json_input", f"{path}: {exc}") from exc


def fingerprint(path: Path) -> tuple[str, int]:
    if path.is_symlink():
        raise IntakeError("symlink_not_allowed", "Source path must not be a symbolic link")
    try:
        before = path.stat()
        if not stat.S_ISREG(before.st_mode):
            raise IntakeError("not_regular_file", "Source path must be a regular file")
        digest = hashlib.sha256()
        size = 0
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
                size += len(chunk)
        after = path.stat()
    except OSError as exc:
        raise IntakeError("source_read_failed", f"{path}: {exc}") from exc
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino) or size != after.st_size:
        raise IntakeError("source_changed_during_read", "Source changed while being fingerprinted")
    return digest.hexdigest(), size


def validate_schema(instance: Any, schema: dict[str, Any], code: str) -> None:
    try:
        Draft202012Validator.check_schema(schema)
    except Exception as exc:
        raise IntakeError("invalid_schema", str(exc)) from exc
    errors = sorted(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(instance),
                    key=lambda error: list(map(str, error.absolute_path)))
    if errors:
        first = errors[0]
        path = "/" + "/".join(str(part) for part in first.absolute_path)
        raise IntakeError(code, f"{path}: {first.message}")


def validate_observations(observations: Any, digest: str, size: int) -> None:
    if not isinstance(observations, dict):
        raise IntakeError("invalid_observation_envelope", "Observation root must be an object")
    required = {"observation_schema_version", "adapter_id", "adapter_version", "source_sha256", "data"}
    if not required <= set(observations):
        raise IntakeError("invalid_observation_envelope", f"Missing keys: {sorted(required - set(observations))}")
    if observations["observation_schema_version"] != "1.0":
        raise IntakeError("unsupported_observation_version", "Only observation schema 1.0 is supported")
    if observations["source_sha256"] != digest:
        raise IntakeError("source_fingerprint_mismatch", "Observations refer to a different source file")
    data = observations["data"]
    if not isinstance(data, dict):
        raise IntakeError("invalid_observation_data", "Observation data must be an object")
    records = data.get("records")
    payloads = data.get("opaque_payloads", [])
    if not isinstance(records, list) or not isinstance(payloads, list):
        raise IntakeError("invalid_observation_data", "records and opaque_payloads must be arrays")

    locators: set[str] = set()
    for index, record in enumerate(records):
        if not isinstance(record, dict) or not isinstance(record.get("locator"), str) or not record["locator"]:
            raise IntakeError("invalid_record", f"Record {index} requires a non-empty locator")
        locator = record["locator"]
        if locator in locators:
            raise IntakeError("duplicate_record_locator", f"Duplicate record locator: {locator}")
        locators.add(locator)
        if not isinstance(record.get("raw_fields", {}), dict):
            raise IntakeError("invalid_record", f"Record {locator} raw_fields must be an object")
        if not isinstance(record.get("relationships", []), list):
            raise IntakeError("invalid_record", f"Record {locator} relationships must be an array")

    for record in records:
        parent = record.get("parent_locator")
        if parent is not None and parent not in locators:
            raise IntakeError("dangling_parent_reference", f"{record['locator']} references missing parent {parent}")
        for relation in record.get("relationships", []):
            if not isinstance(relation, dict) or not isinstance(relation.get("target_locator"), str):
                raise IntakeError("invalid_relationship", f"Invalid relationship in {record['locator']}")
            if relation["target_locator"] not in locators:
                raise IntakeError("dangling_relationship", f"{record['locator']} references missing target {relation['target_locator']}")

    # Parent hierarchy must be acyclic; general relationships may be cyclic.
    parents = {record["locator"]: record.get("parent_locator") for record in records}
    for locator in parents:
        visited: set[str] = set()
        current: str | None = locator
        while current is not None:
            if current in visited:
                raise IntakeError("parent_cycle", f"Parent cycle detected at {current}")
            visited.add(current)
            current = parents.get(current)

    for index, payload in enumerate(payloads):
        if not isinstance(payload, dict):
            raise IntakeError("invalid_opaque_payload", f"Opaque payload {index} must be an object")
        try:
            offset, length, expected = payload["offset_bytes"], payload["length_bytes"], payload["sha256"]
        except KeyError as exc:
            raise IntakeError("invalid_opaque_payload", f"Opaque payload {index} missing {exc.args[0]}") from exc
        if not isinstance(offset, int) or isinstance(offset, bool) or not isinstance(length, int) or isinstance(length, bool) or offset < 0 or length < 0:
            raise IntakeError("invalid_opaque_payload", f"Opaque payload {index} has invalid byte range")
        if offset + length > size:
            raise IntakeError("opaque_payload_out_of_bounds", f"Opaque payload {index} extends beyond source file")
        actual = hash_span(payload.get("_source_path"), offset, length) if payload.get("_source_path") else None
        if actual is not None and actual != expected:
            raise IntakeError("opaque_payload_hash_mismatch", f"Opaque payload {index} hash does not match source bytes")


def hash_span(path: str, offset: int, length: int) -> str:
    digest = hashlib.sha256()
    remaining = length
    try:
        with Path(path).open("rb") as stream:
            stream.seek(offset)
            while remaining:
                chunk = stream.read(min(1024 * 1024, remaining))
                if not chunk:
                    raise IntakeError("opaque_payload_read_failed", "Unexpected end of source while hashing payload")
                digest.update(chunk)
                remaining -= len(chunk)
    except OSError as exc:
        raise IntakeError("opaque_payload_read_failed", str(exc)) from exc
    return digest.hexdigest()


def build_structural_index(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize repeated source-node shapes in parent-name context.

    Grouping uses only decoded node names and typed-value kinds. Parent names
    provide navigation context, not a semantic object classification.
    """
    by_locator = {record["locator"]: record for record in records}
    groups: dict[tuple[str | None, str | None, str | None], list[str]] = {}
    for record in records:
        raw_fields = record.get("raw_fields", {})
        node_name = raw_fields.get("node_name")
        typed_value = raw_fields.get("typed_value")
        value_kind = typed_value.get("kind") if isinstance(typed_value, dict) else None
        parent = by_locator.get(record.get("parent_locator"))
        parent_fields = parent.get("raw_fields", {}) if parent else {}
        parent_node_name = parent_fields.get("node_name")
        for value in (node_name, value_kind, parent_node_name):
            if value is not None and not isinstance(value, str):
                raise IntakeError("invalid_structural_index_value",
                                  f"Expected string structural label at {record['locator']}")
        groups.setdefault((parent_node_name, node_name, value_kind), []).append(record["locator"])

    entries = []
    for (parent_node_name, node_name, value_kind), locators in sorted(
        groups.items(), key=lambda item: tuple(value or "" for value in item[0])
    ):
        entries.append({
            "parent_node_name": parent_node_name,
            "node_name": node_name,
            "typed_value_kind": value_kind,
            "occurrence_count": len(locators),
            "source_locators": locators,
            "classification_status": "unclassified_source_structure",
            "semantic_mapping_status": "not_attempted",
        })
    return {
        "index_version": "1.1",
        "grouping_basis": [
            "parent.raw_fields.node_name",
            "raw_fields.node_name",
            "raw_fields.typed_value.kind",
        ],
        "groups": entries,
        "limitations": [
            "Groups describe repeated decoded source-node shapes in immediate parent-name context only.",
            "Parent names are navigation context and do not prove object ownership or BAZIS class identity.",
            "A node name or typed-value pattern is not proof of manufacturing meaning.",
            "No FDM entities, physical faces, materials, edges, holes or machining operations are inferred.",
        ],
    }


def build_snapshot(source: Path, observations: dict[str, Any], snapshot_schema: dict[str, Any],
                   observation_schema: dict[str, Any] | None = None,
                   structure_schema: dict[str, Any] | None = None) -> dict[str, Any]:
    digest, size = fingerprint(source)
    if observation_schema is not None:
        validate_schema(observations, observation_schema, "observation_schema_validation_failed")
    validate_observations(observations, digest, size)
    if structure_schema is not None:
        validate_schema(observations["data"], structure_schema, "structure_schema_validation_failed")
    data = observations["data"]
    payloads = []
    for item in data.get("opaque_payloads", []):
        payloads.append({
            "locator": item["locator"],
            "offset_bytes": item["offset_bytes"],
            "length_bytes": item["length_bytes"],
            "sha256": item["sha256"],
        })
        actual = hash_span(str(source), item["offset_bytes"], item["length_bytes"])
        if actual != item["sha256"]:
            raise IntakeError("opaque_payload_hash_mismatch", f"Opaque payload {item['locator']} hash does not match source bytes")

    snapshot = {
        "snapshot_schema_version": "1.0",
        "snapshot_id": str(uuid.uuid4()),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": {"file_name": source.name, "size_bytes": size, "sha256": digest},
        "adapter": {"adapter_id": observations["adapter_id"], "adapter_version": observations["adapter_version"]},
        "source_identity": data.get("source_identity", {
            "vendor": None, "product": None, "build": None, "format_revision": None, "identity_status": "unresolved"
        }),
        "profile_resolution": {"status": "not_attempted", "profile_id": None, "profile_revision": None},
        "records": data["records"],
        "structural_index": build_structural_index(data["records"]),
        "opaque_payloads": payloads,
        "diagnostics": data.get("diagnostics", []),
        **({"container_report": data["container_report"]} if "container_report" in data else {}),
        "limitations": [
            "This snapshot preserves adapter-decoded source observations; it is not a native BAZIS decoder.",
            "Record types, field values and relationships remain source-level facts without FDM semantic mapping.",
            "No physical face, finish side, grain direction or machining side is inferred.",
            "Opaque payloads are references into the immutable source artifact and must remain paired with its SHA-256.",
            "A source identity marked unresolved does not qualify for exact Mapping Profile selection.",
        ],
    }
    # Re-fingerprint after reading payload spans to detect any source mutation
    # between the initial fingerprint and completion of snapshot construction.
    final_digest, final_size = fingerprint(source)
    if final_digest != digest or final_size != size:
        raise IntakeError("source_changed_during_snapshot", "Source changed while opaque payloads were being verified")
    validate_schema(snapshot, snapshot_schema, "snapshot_schema_validation_failed")
    return snapshot


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--observations", type=Path, required=True)
    parser.add_argument("--schema", type=Path, required=True)
    parser.add_argument("--observation-schema", type=Path, required=True)
    parser.add_argument("--structure-schema", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        snapshot = build_snapshot(args.source, read_json(args.observations), read_json(args.schema), read_json(args.observation_schema), read_json(args.structure_schema))
        args.output.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (IntakeError, OSError) as exc:
        code = exc.code if isinstance(exc, IntakeError) else "output_write_failed"
        print(json.dumps({"status": "rejected", "code": code, "message": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({"status": "completed", "snapshot_id": snapshot["snapshot_id"],
                      "records": len(snapshot["records"]), "opaque_payloads": len(snapshot["opaque_payloads"]),
                      "output": str(args.output)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
