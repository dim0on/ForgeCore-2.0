#!/usr/bin/env python3
"""Validate a BAZIS BZ85 semantic observation envelope against its source file."""
from __future__ import annotations

import argparse
import hashlib
import json
import stat
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


class ValidationError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def fingerprint(path: Path) -> tuple[str, int]:
    if path.is_symlink():
        raise ValidationError("symlink_not_allowed", "Source path must not be a symbolic link")
    try:
        before = path.stat()
        if not stat.S_ISREG(before.st_mode):
            raise ValidationError("not_regular_file", "Source path must be a regular file")
        digest = hashlib.sha256()
        size = 0
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
                size += len(chunk)
        after = path.stat()
    except OSError as exc:
        raise ValidationError("source_read_failed", f"{path}: {exc}") from exc
    identity_before = (before.st_size, before.st_mtime_ns, before.st_ino)
    identity_after = (after.st_size, after.st_mtime_ns, after.st_ino)
    if identity_before != identity_after or size != after.st_size:
        raise ValidationError("source_changed_during_read", "Source changed while fingerprinting")
    return digest.hexdigest(), size


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValidationError("invalid_json", f"{path}: {exc}") from exc


def validate_schema(payload: Any, schema: dict[str, Any]) -> None:
    try:
        Draft202012Validator.check_schema(schema)
    except Exception as exc:
        raise ValidationError("invalid_schema", str(exc)) from exc
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(payload),
        key=lambda error: list(map(str, error.absolute_path)),
    )
    if errors:
        error = errors[0]
        pointer = "/" + "/".join(str(part) for part in error.absolute_path)
        raise ValidationError("schema_validation_failed", f"{pointer}: {error.message}")


def validate_consistency(payload: dict[str, Any]) -> None:
    data = payload["data"]
    objects = data["model_objects"]
    entries = data["furnlist_entries"]
    if data["model_object_count"] != len(objects):
        raise ValidationError("model_object_count_mismatch", "model_object_count does not match model_objects length")
    if data["furnlist_entry_count"] != len(entries):
        raise ValidationError("furnlist_entry_count_mismatch", "furnlist_entry_count does not match furnlist_entries length")

    records = data["records"]
    record_locators = [record["locator"] for record in records]
    if len(record_locators) != len(set(record_locators)):
        raise ValidationError("duplicate_record_locator", "records contains duplicate source locators")
    record_locator_set = set(record_locators)
    for record in records:
        parent = record["parent_locator"]
        if parent is not None and parent not in record_locator_set:
            raise ValidationError("dangling_parent_locator", f"{record['locator']} references missing parent {parent}")
        for relation in record["relationships"]:
            if relation["target_locator"] not in record_locator_set:
                raise ValidationError("dangling_relationship_target", f"{record['locator']} references missing target {relation['target_locator']}")
    parents = {record["locator"]: record["parent_locator"] for record in records}
    for locator in parents:
        visited: set[str] = set()
        current: str | None = locator
        while current is not None:
            if current in visited:
                raise ValidationError("parent_cycle", f"Structural parent cycle detected at {current}")
            visited.add(current)
            current = parents.get(current)
    if any(locator not in record_locator_set for locator in [item["locator"] for item in objects]):
        raise ValidationError("model_object_record_missing", "A model object locator is absent from flat records")
    if any(locator not in record_locator_set for locator in [item["locator"] for item in entries]):
        raise ValidationError("furnlist_record_missing", "A FurnList entry locator is absent from flat records")

    type_counts: dict[str, int] = {}
    for item in objects:
        code = item.get("source_type_code")
        if code is not None:
            key = str(code)
            type_counts[key] = type_counts.get(key, 0) + 1
    if type_counts != data["model_type_code_counts"]:
        raise ValidationError("type_code_count_mismatch", "model_type_code_counts does not match model_objects")

    object_locators = [item["locator"] for item in objects]
    entry_locators = [item["locator"] for item in entries]
    if len(object_locators) != len(set(object_locators)):
        raise ValidationError("duplicate_object_locator", "model_objects contains duplicate source locators")
    if len(entry_locators) != len(set(entry_locators)):
        raise ValidationError("duplicate_furnlist_locator", "furnlist_entries contains duplicate source locators")
    entry_locator_set = set(entry_locators)

    resolved_links = 0
    for item in objects:
        link = item.get("fastener_definition_link")
        if not link:
            continue
        status = link.get("resolution_status")
        target = link.get("target_locator")
        if status == "resolved_by_viewer_observed_f_key_convention":
            if target not in entry_locator_set:
                raise ValidationError("dangling_fastener_definition_link", f"{item['locator']} points to missing FurnList locator {target}")
            resolved_links += 1
        elif status == "unresolved" and target is not None:
            raise ValidationError("invalid_unresolved_fastener_link", f"{item['locator']} has a target despite unresolved status")
    if resolved_links != data["resolved_fastener_definition_links"]:
        raise ValidationError("resolved_link_count_mismatch", "resolved_fastener_definition_links does not match resolved links")

    observed_fastid_relations = sum(
        1 for record in records for relation in record["relationships"]
        if relation["relation_type"] == "viewer_fast_id_lookup"
    )
    if observed_fastid_relations != resolved_links:
        raise ValidationError("fastid_relationship_count_mismatch", "flat FastID relationships do not match resolved object links")

    for entry in entries:
        holes = entry["source_collections"]["Holes"]
        if holes is None:
            continue
        if holes["entry_count"] != len(holes["entries"]):
            raise ValidationError("furnlist_hole_count_mismatch", f"{entry['locator']} has inconsistent Holes entry_count")
        hole_locators = [hole["entry_locator"] for hole in holes["entries"]]
        if len(hole_locators) != len(set(hole_locators)):
            raise ValidationError("duplicate_furnlist_hole_locator", f"{entry['locator']} contains duplicate Hole locators")

    for item in objects:
        collections = item["source_collections"]
        for name in ("Butts", "Plastics"):
            collection = collections[name]
            if collection is None:
                continue
            if collection["entry_count"] != len(collection["entries"]):
                raise ValidationError("collection_entry_count_mismatch", f"{item['locator']} collection {name} has inconsistent entry_count")
            entry_ids = [entry["entry_locator"] for entry in collection["entries"]]
            if len(entry_ids) != len(set(entry_ids)):
                raise ValidationError("duplicate_collection_entry_locator", f"{item['locator']} collection {name} contains duplicate entry locators")

        contour = item["contour_observation"]
        if contour and contour.get("decode_status") == "decoded_observed_record_layout":
            if contour["segment_count"] != len(contour["segments"]):
                raise ValidationError("contour_segment_count_mismatch", f"{item['locator']} contour segment_count is inconsistent")
            if contour["source_blob_sha256"] != item["raw_fields"].get("Contour", {}).get("typed_value", {}).get("sha256"):
                raise ValidationError("contour_source_hash_mismatch", f"{item['locator']} contour hash differs from raw Contour field hash")


def validate_observations(source: Path, payload: Any, schema: dict[str, Any]) -> dict[str, Any]:
    digest, size = fingerprint(source)
    validate_schema(payload, schema)
    if payload["source_sha256"] != digest:
        raise ValidationError("source_fingerprint_mismatch", "Observation envelope refers to a different source file")
    validate_consistency(payload)
    final_digest, final_size = fingerprint(source)
    if (digest, size) != (final_digest, final_size):
        raise ValidationError("source_changed_during_validation", "Source changed while observations were validated")
    return {"source_sha256": digest, "source_bytes": size, "model_objects": payload["data"]["model_object_count"],
            "furnlist_entries": payload["data"]["furnlist_entry_count"],
            "resolved_fastener_links": payload["data"]["resolved_fastener_definition_links"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--observations", type=Path, required=True)
    parser.add_argument("--schema", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = validate_observations(args.source, load_json(args.observations), load_json(args.schema))
    except ValidationError as exc:
        print(json.dumps({"status": "rejected", "code": exc.code, "message": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({"status": "validated", **result}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
