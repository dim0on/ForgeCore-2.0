#!/usr/bin/env python3
"""Exact-match validator/resolver for ForgeCore BAZIS Mapping Profiles.

Requires Python 3.11+ and jsonschema>=4.21,<5. This tool validates profile
artifacts; it does not parse BAZIS files or prove semantic correctness.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


class ProfileError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class SourceIdentity:
    vendor: str
    product: str
    build: str
    path: str
    format_revision: str | None = None
    api_revision: str | None = None
    exporter_revision: str | None = None


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ProfileError("invalid_profile_json", f"{path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ProfileError("invalid_profile_shape", f"{path}: root must be an object")
    return value


def validate_schema(profile: dict[str, Any], schema: dict[str, Any], source: str) -> None:
    try:
        Draft202012Validator.check_schema(schema)
    except Exception as exc:
        raise ProfileError("invalid_schema", str(exc)) from exc
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(profile), key=lambda e: list(map(str, e.absolute_path)))
    if errors:
        details = "; ".join(
            f"{source} at {'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
            for e in errors
        )
        raise ProfileError("schema_validation_failed", details)


def validate_semantics(profile: dict[str, Any], source: str) -> None:
    status = profile["profile_status"]
    src = profile["source"]
    if status in {"active", "deprecated"}:
        if not src.get("product") or not src["product"].strip():
            raise ProfileError("missing_exact_product", f"{source}: exact source product/module required")
        if not src.get("build") or src["build"].strip().lower() in {"unknown", "latest", "any", "*"}:
            raise ProfileError("missing_exact_build", f"{source}: exact source build required")
        required_revision = {
            "native_b3d": "format_revision",
            "native_fr3d": "format_revision",
            "script_api": "api_revision",
            "production_xml": "exporter_revision",
        }[src["path"]]
        if not src.get(required_revision) or not str(src[required_revision]).strip():
            raise ProfileError("missing_exact_path_revision",
                               f"{source}: exact {required_revision} required for {src['path']}")
        if not profile["fixture_set"]["fixture_ids"] or not profile["rules"]:
            raise ProfileError("missing_fixtures_or_rules", f"{source}: fixtures and rules are required")

    evidence_ids = [item["evidence_id"] for item in profile["evidence_manifest"]]
    if len(evidence_ids) != len(set(evidence_ids)):
        raise ProfileError("duplicate_evidence_id", f"{source}: evidence IDs must be unique")
    evidence_set = set(evidence_ids)

    expected_namespace = {
        "native_b3d": "bazis.b3d",
        "native_fr3d": "bazis.fr3d",
        "script_api": "bazis.script_api",
        "production_xml": "bazis.production_xml",
    }[src["path"]]

    seen: dict[tuple[str, str, str], tuple[str, str]] = {}
    verified_count = 0
    for rule in profile["rules"]:
        rid = rule["rule_id"]
        if rule["source_namespace"] != expected_namespace:
            raise ProfileError("source_namespace_path_mismatch",
                               f"{source}: rule {rid} namespace does not match source path")
        dangling = set(rule["evidence_refs"]) - evidence_set
        if dangling:
            raise ProfileError("dangling_evidence_reference",
                               f"{source}: rule {rid} references {sorted(dangling)}")
        supported_builds = rule["supported_builds"]
        if src.get("build") not in supported_builds:
            raise ProfileError("rule_build_scope_mismatch", f"{source}: rule {rid} does not declare the profile build")
        if rule["evidence_status"] == "verified":
            verified_count += 1
            if not rule["evidence_refs"]:
                raise ProfileError("verified_rule_without_evidence", f"{source}: {rid}")
        if rule["evidence_status"] != "verified":
            if rule["transform"]["kind"] not in {"preserve_raw", "opaque_preserve"}:
                raise ProfileError("unsafe_nonverified_transform",
                                   f"{source}: {rid} promotes {rule['evidence_status']} data")
        if rule["transform"]["kind"] == "coordinate_transform":
            params = rule["transform"].get("parameters")
            if not isinstance(params, dict) or not params:
                raise ProfileError("missing_transform_parameters", f"{source}: {rid}")
        selector = (
            rule["source_namespace"],
            rule["source_locator"]["path"],
            json.dumps(rule.get("source_value_match"), sort_keys=True, separators=(",", ":")),
        )
        signature = (rule["target_field"], json.dumps(rule["transform"], sort_keys=True))
        if selector in seen and seen[selector] != signature:
            raise ProfileError("conflicting_rules", f"{source}: conflicting source selector in {rid}")
        seen[selector] = signature

    if status == "active" and verified_count == 0:
        raise ProfileError("no_verified_capability", f"{source}: no verified rules")
    if status in {"active", "deprecated"}:
        fixture_ids = set(profile["fixture_set"]["fixture_ids"])
        for rule in profile["rules"]:
            if rule["evidence_status"] != "verified":
                continue
            for evidence_id in rule["evidence_refs"]:
                evidence = next(item for item in profile["evidence_manifest"]
                                if item["evidence_id"] == evidence_id)
                if evidence["kind"] == "fixture_run" and evidence["reference"] not in fixture_ids:
                    raise ProfileError("fixture_evidence_outside_profile_set",
                                       f"{source}: rule {rule['rule_id']} cites fixture "
                                       f"{evidence['reference']} outside fixture_set")



def validate_fixture_evidence(profile: dict[str, Any], fixture_map: dict[str, dict[str, Any]],
                               source: str) -> None:
    evidence_by_id = {e["evidence_id"]: e for e in profile["evidence_manifest"]}
    for rule in profile["rules"]:
        if rule["evidence_status"] != "verified":
            continue
        fixture_evidence = [
            evidence_by_id[eid] for eid in rule["evidence_refs"]
            if evidence_by_id[eid]["kind"] == "fixture_run"
        ]
        if profile["profile_status"] == "active" and not fixture_evidence:
            raise ProfileError("verified_rule_without_fixture_evidence",
                               f"{source}: verified rule {rule['rule_id']} lacks fixture-run evidence")
        for evidence in fixture_evidence:
            fixture_id = evidence["reference"]
            fixture = fixture_map.get(fixture_id)
            if fixture is None or fixture["status"] != "passed":
                raise ProfileError("fixture_evidence_not_passed",
                                   f"{source}: evidence {evidence['evidence_id']} does not reference a passed fixture")
            if fixture_id not in profile["fixture_set"]["fixture_ids"]:
                raise ProfileError("fixture_evidence_outside_profile_set",
                                   f"{source}: evidence {evidence['evidence_id']} is outside the profile fixture set")
            if evidence["evidence_id"] not in fixture["evidence_refs"]:
                raise ProfileError("fixture_catalog_evidence_mismatch",
                                   f"{source}: fixture {fixture_id} does not cite "
                                   f"profile evidence {evidence['evidence_id']}")


def load_registry(profile_dir: Path, schema_path: Path, fixture_catalog_path: Path) -> list[dict[str, Any]]:
    schema = read_json(schema_path)
    fixture_schema_path = schema_path.with_name("bazis-fixture-catalog.schema.json")
    fixture_schema = read_json(fixture_schema_path)
    catalog = read_json(fixture_catalog_path)
    validate_schema(catalog, fixture_schema, str(fixture_catalog_path))
    fixture_entries = catalog["fixtures"]
    fixture_map = {item["id"]: item for item in fixture_entries}
    if len(fixture_map) != len(fixture_entries):
        raise ProfileError("duplicate_fixture_id", "Fixture catalog IDs must be unique")
    profiles = []
    for path in sorted(profile_dir.glob("*.profile.json")):
        profile = read_json(path)
        validate_schema(profile, schema, str(path))
        validate_semantics(profile, str(path))
        unknown_fixtures = set(profile["fixture_set"]["fixture_ids"]) - set(fixture_map)
        if unknown_fixtures:
            raise ProfileError("unknown_fixture_reference",
                               f"{path}: unknown fixture IDs {sorted(unknown_fixtures)}")
        if profile["profile_status"] in {"active", "deprecated"}:
            expected_fixture_path = profile["source"]["path"]
            wrong_path = [
                fid for fid in profile["fixture_set"]["fixture_ids"]
                if fixture_map[fid]["source_path"] != expected_fixture_path
            ]
            if wrong_path:
                raise ProfileError("fixture_source_path_mismatch",
                                   f"{path}: fixtures do not match {expected_fixture_path}: {sorted(wrong_path)}")
            not_passed = [
                fid for fid in profile["fixture_set"]["fixture_ids"]
                if fixture_map[fid]["status"] != "passed"
            ]
            if not_passed:
                raise ProfileError("fixture_not_passed",
                                   f"{path}: fixtures are not passed: {sorted(not_passed)}")
        validate_fixture_evidence(profile, fixture_map, str(path))
        profile["_registry_path"] = str(path)
        profiles.append(profile)

    identities = set()
    active_keys = set()
    for profile in profiles:
        identity = (profile["profile_id"], profile["profile_revision"])
        if identity in identities:
            raise ProfileError("duplicate_profile_revision", f"Duplicate profile identity: {identity}")
        identities.add(identity)
        if profile["profile_status"] == "active":
            src = profile["source"]
            key = tuple(src.get(field) for field in (
                "vendor", "product", "build", "path",
                "format_revision", "api_revision", "exporter_revision",
            ))
            if key in active_keys:
                raise ProfileError("duplicate_active_compatibility_key",
                                   f"More than one active profile declares source identity {key}")
            active_keys.add(key)
    return profiles


def resolve_profile(profiles: list[dict[str, Any]], identity: SourceIdentity) -> dict[str, Any]:
    if identity.vendor != "BAZIS":
        raise ProfileError("unknown_source_vendor", identity.vendor)
    if not identity.build or not identity.path:
        raise ProfileError("incomplete_source_identity", "Exact build and import path are required")
    requested = {
        "vendor": identity.vendor,
        "product": identity.product,
        "build": identity.build,
        "path": identity.path,
        "format_revision": identity.format_revision,
        "api_revision": identity.api_revision,
        "exporter_revision": identity.exporter_revision,
    }
    matches = [
        p for p in profiles
        if p["profile_status"] == "active"
        and all(p["source"].get(key) == value for key, value in requested.items())
    ]
    if not matches:
        raise ProfileError("no_exact_active_profile", "No active profile exactly matches source identity")
    if len(matches) != 1:
        raise ProfileError("ambiguous_profile", f"{len(matches)} profiles match source identity")
    return matches[0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles", type=Path, required=True)
    parser.add_argument("--schema", type=Path, required=True)
    parser.add_argument("--fixture-catalog", type=Path, required=True)
    parser.add_argument("--vendor", default="BAZIS")
    parser.add_argument("--product", required=True)
    parser.add_argument("--build", required=True)
    parser.add_argument("--path", required=True,
                        choices=["native_b3d", "native_fr3d", "script_api", "production_xml"])
    parser.add_argument("--format-revision")
    parser.add_argument("--api-revision")
    parser.add_argument("--exporter-revision")
    args = parser.parse_args()
    try:
        profiles = load_registry(args.profiles, args.schema, args.fixture_catalog)
        selected = resolve_profile(profiles, SourceIdentity(
            args.vendor, args.product, args.build, args.path,
            args.format_revision, args.api_revision, args.exporter_revision))
    except ProfileError as exc:
        print(json.dumps({"status": "rejected", "code": exc.code, "message": str(exc)},
                         ensure_ascii=False))
        return 2
    print(json.dumps({
        "status": "selected",
        "profile_id": selected["profile_id"],
        "profile_revision": selected["profile_revision"],
        "profile_path": selected["_registry_path"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
