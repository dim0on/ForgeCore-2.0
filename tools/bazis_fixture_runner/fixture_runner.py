#!/usr/bin/env python3
"""Compare adapter observations with a controlled BAZIS fixture manifest.

This runner verifies declared assertions and records provenance. It does not
validate the correctness of a BAZIS parser or certify source semantics.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import stat
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


RUNNER_VERSION = "0.1.0"


class FixtureError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise FixtureError("file_read_failed", f"{path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise FixtureError("invalid_json", f"{path}:{exc.lineno}:{exc.colno}: {exc.msg}") from exc


def sha256_file(path: Path) -> tuple[str, int]:
    if path.is_symlink():
        raise FixtureError("symlink_not_allowed", "Source path must not be a symbolic link")
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise FixtureError("not_regular_file", "Source path is not a regular file")
    except OSError as exc:
        raise FixtureError("source_read_failed", f"{path}: {exc}") from exc
    digest = hashlib.sha256()
    size = 0
    try:
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
                size += len(chunk)
    except OSError as exc:
        raise FixtureError("source_read_failed", f"{path}: {exc}") from exc
    return digest.hexdigest(), size


def pointer_get(document: Any, pointer: str) -> Any:
    if pointer == "":
        return document
    if not pointer.startswith("/"):
        raise FixtureError("invalid_json_pointer", f"JSON Pointer must be empty or start with '/': {pointer}")
    value = document
    for raw in pointer[1:].split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict):
            if token not in value:
                raise FixtureError("observation_path_missing", f"JSON Pointer not found: {pointer}")
            value = value[token]
        elif isinstance(value, list):
            if token == "-" or not token.isdigit():
                raise FixtureError("invalid_json_pointer", f"Invalid array index in pointer: {pointer}")
            index = int(token)
            if index >= len(value):
                raise FixtureError("observation_path_missing", f"JSON Pointer not found: {pointer}")
            value = value[index]
        else:
            raise FixtureError("observation_path_missing", f"JSON Pointer not found: {pointer}")
    return value


def validate_manifest(manifest: Any, catalog: dict[str, Any], schema: dict[str, Any] | None = None) -> None:
    if schema is not None:
        errors = sorted(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(manifest),
                        key=lambda error: list(error.absolute_path))
        if errors:
            first = errors[0]
            location = "/" + "/".join(str(part) for part in first.absolute_path)
            raise FixtureError("manifest_schema_invalid", f"{location}: {first.message}")
    if not isinstance(manifest, dict):
        raise FixtureError("invalid_manifest", "Fixture manifest must be a JSON object")
    required = {"fixture_id", "manifest_revision", "adapter_id", "adapter_version", "assertions"}
    missing = required - set(manifest)
    if missing:
        raise FixtureError("invalid_manifest", f"Missing manifest fields: {sorted(missing)}")
    if manifest["fixture_id"] not in {item["id"] for item in catalog["fixtures"]}:
        raise FixtureError("unknown_fixture", f"Fixture is not in catalog: {manifest['fixture_id']}")
    if not all(isinstance(manifest[key], str) and manifest[key].strip()
               for key in ("fixture_id", "manifest_revision", "adapter_id", "adapter_version")):
        raise FixtureError("invalid_manifest", "Manifest identity fields must be non-empty strings")
    if "expected_source_sha256" in manifest:
        value = manifest["expected_source_sha256"]
        if not isinstance(value, str) or len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
            raise FixtureError("invalid_manifest", "expected_source_sha256 must be 64 lowercase hex characters")
    if not isinstance(manifest["assertions"], list) or not manifest["assertions"]:
        raise FixtureError("invalid_manifest", "At least one assertion is required")
    for index, assertion in enumerate(manifest["assertions"]):
        if (not isinstance(assertion, dict) or set(assertion) != {"pointer", "expected"}
                or not isinstance(assertion["pointer"], str)):
            raise FixtureError("invalid_manifest", f"Assertion {index} requires only pointer and expected")
        if assertion["pointer"] and not assertion["pointer"].startswith("/"):
            raise FixtureError("invalid_manifest", f"Assertion {index} has an invalid JSON Pointer")


def execute(manifest: dict[str, Any], observations: Any, source: Path,
            catalog: dict[str, Any], source_identity: dict[str, Any] | None = None,
            manifest_schema: dict[str, Any] | None = None,
            observation_schema: dict[str, Any] | None = None) -> dict[str, Any]:
    validate_manifest(manifest, catalog, manifest_schema)
    digest, size = sha256_file(source)
    if observation_schema is not None:
        errors = sorted(Draft202012Validator(
            observation_schema, format_checker=FormatChecker()
        ).iter_errors(observations), key=lambda error: list(error.absolute_path))
        if errors:
            first = errors[0]
            location = "/" + "/".join(str(part) for part in first.absolute_path)
            raise FixtureError("observation_schema_invalid", f"{location}: {first.message}")
    if not isinstance(observations, dict) or not {"adapter_id", "adapter_version", "source_sha256", "data"} <= set(observations):
        raise FixtureError("invalid_observation_envelope", "Observations must include adapter identity, source SHA-256 and data")
    if observations["adapter_id"] != manifest["adapter_id"] or observations["adapter_version"] != manifest["adapter_version"]:
        raise FixtureError("adapter_identity_mismatch", "Observation adapter identity does not match fixture manifest")
    if observations["source_sha256"] != digest:
        raise FixtureError("observation_source_mismatch", "Adapter observations reference a different source SHA-256")
    expected_digest = manifest.get("expected_source_sha256")
    if expected_digest is not None and digest != expected_digest:
        raise FixtureError("source_fingerprint_mismatch",
                           f"Expected {expected_digest}, got {digest}")
    results = []
    for index, assertion in enumerate(manifest["assertions"]):
        actual = pointer_get(observations["data"], assertion["pointer"])
        passed = actual == assertion["expected"]
        results.append({
            "assertion_index": index,
            "pointer": assertion["pointer"],
            "expected": assertion["expected"],
            "actual": actual,
            "status": "passed" if passed else "failed",
        })
    status = "passed" if all(item["status"] == "passed" for item in results) else "failed"
    return {
        "run_record_schema_version": "1.0",
        "run_id": str(uuid.uuid4()),
        "fixture_id": manifest["fixture_id"],
        "fixture_manifest_revision": manifest["manifest_revision"],
        "runner": {"name": "forgecore-bazis-fixture-runner", "version": RUNNER_VERSION},
        "adapter": {"id": manifest["adapter_id"], "version": manifest["adapter_version"]},
        "source": {
            "file_name": source.name,
            "size_bytes": size,
            "sha256": digest,
            "identity": source_identity or {"status": "unresolved"},
        },
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "assertions": results,
        "limitations": [
            "PASS means declared observations matched this manifest; it does not prove adapter correctness.",
            "Expected values and adapter observations require independent review.",
            "A run record does not update the fixture catalog automatically.",
            "Catalog promotion requires a separately reviewed evidence workflow.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--observations", type=Path, required=True,
                        help="JSON emitted by the adapter under test")
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--catalog-schema", type=Path, required=True)
    parser.add_argument("--manifest-schema", type=Path, required=True)
    parser.add_argument("--observation-schema", type=Path, required=True)
    parser.add_argument("--run-record-schema", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        manifest = read_json(args.manifest)
        observations = read_json(args.observations)
        catalog = read_json(args.catalog)
        catalog_schema = read_json(args.catalog_schema)
        catalog_errors = sorted(Draft202012Validator(
            catalog_schema, format_checker=FormatChecker()
        ).iter_errors(catalog), key=lambda error: list(error.absolute_path))
        if catalog_errors:
            first = catalog_errors[0]
            location = "/" + "/".join(str(part) for part in first.absolute_path)
            raise FixtureError("catalog_schema_invalid", f"{location}: {first.message}")
        manifest_schema = read_json(args.manifest_schema)
        observation_schema = read_json(args.observation_schema)
        run_record_schema = read_json(args.run_record_schema)
        record = execute(manifest, observations, args.source, catalog, manifest_schema=manifest_schema, observation_schema=observation_schema)
        errors = sorted(Draft202012Validator(
            run_record_schema, format_checker=FormatChecker()
        ).iter_errors(record), key=lambda error: list(error.absolute_path))
        if errors:
            first = errors[0]
            location = "/" + "/".join(str(part) for part in first.absolute_path)
            raise FixtureError("run_record_schema_invalid", f"{location}: {first.message}")
        args.output.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
    except FixtureError as exc:
        print(json.dumps({"status": "rejected", "code": exc.code,
                          "message": str(exc)}, ensure_ascii=False))
        return 2
    except OSError as exc:
        print(json.dumps({"status": "rejected", "code": "output_write_failed",
                          "message": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({"status": record["status"], "fixture_id": record["fixture_id"],
                      "assertions": len(record["assertions"]), "output": str(args.output)},
                     ensure_ascii=False))
    return 0 if record["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
