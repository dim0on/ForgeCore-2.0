import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from loader import ProfileError, SourceIdentity, load_registry, resolve_profile, validate_semantics


def make_profile(status="active", build="2026.1"):
    return {
        "profile_status": status,
        "source": {
            "vendor": "BAZIS", "product": "Furniture", "build": build,
            "path": "native_b3d", "format_revision": "B3D-1",
            "api_revision": None, "exporter_revision": None,
        },
        "fixture_set": {"fixture_ids": ["BZ-F01"]},
        "evidence_manifest": [{
            "evidence_id": "EV-1", "kind": "fixture_run",
            "reference": "BZ-F01", "summary": "controlled fixture run",
        }],
        "rules": [{
            "rule_id": "PANEL.TYPE",
            "source_namespace": "bazis.b3d",
            "source_locator": {"kind": "record_path", "path": "Panel.Type"},
            "source_type": "integer",
            "target_field": "part.kind",
            "transform": {"kind": "enum_map", "parameters": {"4002": "panel"}},
            "evidence_status": "verified",
            "evidence_refs": ["EV-1"],
            "supported_builds": ["2026.1"],
            "conflict_policy": "fail_closed",
            "missing_policy": "leave_unset",
            "loss_policy": "preserve_raw_with_diagnostic",
        }],
    }


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.identity = SourceIdentity(
            "BAZIS", "Furniture", "2026.1", "native_b3d", "B3D-1"
        )

    def test_checked_in_template_is_valid_but_not_selectable(self):
        root = Path(__file__).resolve().parents[3]
        profiles = load_registry(
            root / "profiles" / "bazis",
            root / "schemas" / "bazis-mapping-profile.schema.json",
            root / "verification" / "fixtures" / "bazis-fixtures.catalog.json",
        )
        self.assertEqual(len(profiles), 1)
        with self.assertRaises(ProfileError) as ctx:
            resolve_profile(profiles, self.identity)
        self.assertEqual(ctx.exception.code, "no_exact_active_profile")

    def test_exact_identity_selects_profile(self):
        profile = make_profile()
        self.assertIs(resolve_profile([profile], self.identity), profile)

    def test_nearby_build_does_not_fallback(self):
        with self.assertRaises(ProfileError) as ctx:
            resolve_profile([make_profile()], SourceIdentity(
                "BAZIS", "Furniture", "2026.2", "native_b3d", "B3D-1"
            ))
        self.assertEqual(ctx.exception.code, "no_exact_active_profile")

    def test_template_is_never_selected(self):
        with self.assertRaises(ProfileError):
            resolve_profile([make_profile(status="template")], self.identity)

    def test_source_namespaces_are_isolated(self):
        profile = make_profile()
        profile["rules"][0]["source_namespace"] = "bazis.production_xml"
        with self.assertRaises(ProfileError) as ctx:
            validate_semantics(profile, "test-profile")
        self.assertEqual(ctx.exception.code, "source_namespace_path_mismatch")

    def test_dangling_evidence_reference_is_rejected(self):
        profile = make_profile()
        profile["rules"][0]["evidence_refs"] = ["MISSING"]
        with self.assertRaises(ProfileError) as ctx:
            validate_semantics(profile, "test-profile")
        self.assertEqual(ctx.exception.code, "dangling_evidence_reference")

    def test_opaque_mapping_cannot_promote_semantics(self):
        profile = make_profile()
        profile["rules"][0]["evidence_status"] = "opaque"
        with self.assertRaises(ProfileError) as ctx:
            validate_semantics(profile, "test-profile")
        self.assertEqual(ctx.exception.code, "unsafe_nonverified_transform")

    def test_rule_must_declare_exact_profile_build(self):
        profile = make_profile()
        profile["rules"][0]["supported_builds"] = ["2026.2"]
        with self.assertRaises(ProfileError) as ctx:
            validate_semantics(profile, "test-profile")
        self.assertEqual(ctx.exception.code, "rule_build_scope_mismatch")

    def test_inferred_mapping_cannot_promote_semantics(self):
        profile = make_profile()
        profile["rules"][0]["evidence_status"] = "inferred"
        with self.assertRaises(ProfileError) as ctx:
            validate_semantics(profile, "test-profile")
        self.assertEqual(ctx.exception.code, "unsafe_nonverified_transform")

    def test_conflicting_rules_are_rejected(self):
        profile = make_profile()
        conflict = dict(profile["rules"][0])
        conflict["rule_id"] = "PANEL.TYPE.CONFLICT"
        conflict["target_field"] = "part.material"
        profile["rules"].append(conflict)
        with self.assertRaises(ProfileError) as ctx:
            validate_semantics(profile, "test-profile")
        self.assertEqual(ctx.exception.code, "conflicting_rules")



    def test_active_profile_requires_exact_source_product(self):
        profile = make_profile()
        profile["source"]["product"] = None
        with self.assertRaises(ProfileError) as ctx:
            validate_semantics(profile, "test-profile")
        self.assertEqual(ctx.exception.code, "missing_exact_product")

    def test_active_profile_requires_path_specific_revision(self):
        profile = make_profile()
        profile["source"]["format_revision"] = None
        with self.assertRaises(ProfileError) as ctx:
            validate_semantics(profile, "test-profile")
        self.assertEqual(ctx.exception.code, "missing_exact_path_revision")

    def test_verified_rule_fixture_must_belong_to_profile_fixture_set(self):
        profile = make_profile()
        profile["fixture_set"]["fixture_ids"] = ["BZ-F02"]
        with self.assertRaises(ProfileError) as ctx:
            validate_semantics(profile, "test-profile")
        self.assertEqual(ctx.exception.code, "fixture_evidence_outside_profile_set")


    def test_active_profile_rejects_fixture_from_another_source_path(self):
        root = Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            profile_dir = temp / "profiles"
            profile_dir.mkdir()
            schema_path = temp / "bazis-mapping-profile.schema.json"
            fixture_schema_path = temp / "bazis-fixture-catalog.schema.json"
            catalog_path = temp / "bazis-fixtures.catalog.json"
            shutil.copyfile(root / "schemas" / schema_path.name, schema_path)
            shutil.copyfile(root / "schemas" / fixture_schema_path.name, fixture_schema_path)
            shutil.copyfile(root / "verification" / "fixtures" / catalog_path.name, catalog_path)

            profile = make_profile()
            profile.update({
                "schema_version": "1.0",
                "profile_id": "bazis.test.native",
                "profile_revision": "1.0.0",
                "adapter": {"id": "test.adapter", "version": "1.0.0"},
            })
            profile["fixture_set"] = {
                "revision": "test",
                "fixture_ids": ["BZ-XML-01"],
            }
            profile["evidence_manifest"][0]["reference"] = "BZ-XML-01"
            (profile_dir / "test.profile.json").write_text(
                json.dumps(profile), encoding="utf-8"
            )

            with self.assertRaises(ProfileError) as ctx:
                load_registry(profile_dir, schema_path, catalog_path)
            self.assertEqual(ctx.exception.code, "fixture_source_path_mismatch")


    def test_passed_fixture_must_cite_the_profile_evidence_id(self):
        root = Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            profile_dir = temp / "profiles"
            profile_dir.mkdir()
            schema_path = temp / "bazis-mapping-profile.schema.json"
            fixture_schema_path = temp / "bazis-fixture-catalog.schema.json"
            catalog_path = temp / "bazis-fixtures.catalog.json"
            shutil.copyfile(root / "schemas" / schema_path.name, schema_path)
            shutil.copyfile(root / "schemas" / fixture_schema_path.name, fixture_schema_path)
            catalog = json.loads((root / "verification" / "fixtures" / catalog_path.name).read_text())
            fixture = next(item for item in catalog["fixtures"] if item["id"] == "BZ-F01")
            fixture["status"] = "passed"
            fixture["evidence_refs"] = ["EV-OTHER"]
            catalog_path.write_text(json.dumps(catalog), encoding="utf-8")

            profile = make_profile()
            profile.update({
                "schema_version": "1.0",
                "profile_id": "bazis.test.native",
                "profile_revision": "1.0.0",
                "adapter": {"id": "test.adapter", "version": "1.0.0"},
            })
            (profile_dir / "test.profile.json").write_text(
                json.dumps(profile), encoding="utf-8"
            )

            with self.assertRaises(ProfileError) as ctx:
                load_registry(profile_dir, schema_path, catalog_path)
            self.assertEqual(ctx.exception.code, "fixture_catalog_evidence_mismatch")


    def test_catalog_rejects_passed_fixture_without_evidence_refs(self):
        root = Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            catalog_path = temp / "bazis-fixtures.catalog.json"
            catalog = json.loads(
                (root / "verification" / "fixtures" / catalog_path.name).read_text()
            )
            fixture = next(item for item in catalog["fixtures"] if item["id"] == "BZ-F01")
            fixture["status"] = "passed"
            fixture["evidence_refs"] = []
            catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
            with self.assertRaises(ProfileError) as ctx:
                load_registry(
                    root / "profiles" / "bazis",
                    root / "schemas" / "bazis-mapping-profile.schema.json",
                    catalog_path,
                )
            self.assertEqual(ctx.exception.code, "schema_validation_failed")

if __name__ == "__main__":
    unittest.main()
