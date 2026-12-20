import sys
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fixture_runner import FixtureError, execute, pointer_get, validate_manifest
from jsonschema import Draft202012Validator, FormatChecker


class FixtureRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.source = Path(self.temp.name) / "sample.b3d"
        self.source.write_bytes(b"synthetic fixture bytes")
        self.catalog = {"fixtures": [{"id": "BZ-F01", "status": "unverified"}]}
        self.manifest = {
            "fixture_id": "BZ-F01",
            "manifest_revision": "0.1.0",
            "adapter_id": "test.adapter",
            "adapter_version": "0.0.1",
            "assertions": [
                {"pointer": "/panel/type", "expected": 4002},
                {"pointer": "/panel/face", "expected": "unknown"},
            ],
        }
        self.observations = {
            "observation_schema_version": "1.0",
            "adapter_id": "test.adapter",
            "adapter_version": "0.0.1",
            "source_sha256": hashlib.sha256(b"synthetic fixture bytes").hexdigest(),
            "data": {"panel": {"type": 4002, "face": "unknown"}},
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_matching_observations_pass(self):
        record = execute(self.manifest, self.observations, self.source, self.catalog)
        self.assertEqual(record["status"], "passed")
        self.assertEqual(record["source"]["size_bytes"], len(b"synthetic fixture bytes"))
        self.assertEqual(len(record["source"]["sha256"]), 64)

    def test_mismatch_fails(self):
        self.observations["data"]["panel"]["face"] = "FaceA"
        record = execute(self.manifest, self.observations, self.source, self.catalog)
        self.assertEqual(record["status"], "failed")
        self.assertEqual(record["assertions"][1]["status"], "failed")

    def test_adapter_identity_mismatch_rejected(self):
        self.observations["adapter_version"] = "9.9.9"
        with self.assertRaises(FixtureError) as ctx:
            execute(self.manifest, self.observations, self.source, self.catalog)
        self.assertEqual(ctx.exception.code, "adapter_identity_mismatch")

    def test_observation_source_fingerprint_mismatch_rejected(self):
        self.observations["source_sha256"] = "0" * 64
        with self.assertRaises(FixtureError) as ctx:
            execute(self.manifest, self.observations, self.source, self.catalog)
        self.assertEqual(ctx.exception.code, "observation_source_mismatch")

    def test_observation_schema_is_valid(self):
        root = Path(__file__).resolve().parents[3]
        schema = json.loads((root / "schemas" / "bazis-adapter-observations.schema.json").read_text())
        errors = list(Draft202012Validator(
            schema, format_checker=FormatChecker()
        ).iter_errors(self.observations))
        self.assertEqual(errors, [])

    def test_unknown_fixture_rejected(self):
        self.manifest["fixture_id"] = "BZ-F99"
        with self.assertRaises(FixtureError) as ctx:
            execute(self.manifest, self.observations, self.source, self.catalog)
        self.assertEqual(ctx.exception.code, "unknown_fixture")

    def test_missing_observation_rejected(self):
        with self.assertRaises(FixtureError) as ctx:
            execute(self.manifest, {**self.observations, "data": {}}, self.source, self.catalog)
        self.assertEqual(ctx.exception.code, "observation_path_missing")

    def test_expected_source_hash_is_enforced(self):
        self.manifest["expected_source_sha256"] = "0" * 64
        with self.assertRaises(FixtureError) as ctx:
            execute(self.manifest, self.observations, self.source, self.catalog)
        self.assertEqual(ctx.exception.code, "source_fingerprint_mismatch")

    def test_json_pointer_escapes(self):
        self.assertEqual(pointer_get({"a/b": {"~key": 7}}, "/a~1b/~0key"), 7)

    def test_emitted_record_matches_schema(self):
        root = Path(__file__).resolve().parents[3]
        schema = json.loads((root / "schemas" / "bazis-fixture-run-record.schema.json").read_text())
        record = execute(self.manifest, self.observations, self.source, self.catalog)
        errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(record))
        self.assertEqual(errors, [])

    def test_catalog_schema_is_valid(self):
        root = Path(__file__).resolve().parents[3]
        schema = json.loads((root / "schemas" / "bazis-fixture-catalog.schema.json").read_text())
        catalog = json.loads((root / "verification" / "fixtures" / "bazis-fixtures.catalog.json").read_text())
        errors = list(Draft202012Validator(
            schema, format_checker=FormatChecker()
        ).iter_errors(catalog))
        self.assertEqual(errors, [])

    def test_manifest_schema_rejects_unknown_fields(self):
        root = Path(__file__).resolve().parents[3]
        schema = json.loads((root / "schemas" / "bazis-fixture-manifest.schema.json").read_text())
        invalid = dict(self.manifest)
        invalid["unexpected"] = True
        with self.assertRaises(FixtureError) as ctx:
            validate_manifest(invalid, self.catalog, schema)
        self.assertEqual(ctx.exception.code, "manifest_schema_invalid")

    def test_symlink_source_rejected(self):
        link = Path(self.temp.name) / "alias.b3d"
        try:
            link.symlink_to(self.source)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable")
        with self.assertRaises(FixtureError) as ctx:
            execute(self.manifest, self.observations, link, self.catalog)
        self.assertEqual(ctx.exception.code, "symlink_not_allowed")

    def test_non_object_manifest_rejected(self):
        with self.assertRaises(FixtureError) as ctx:
            execute([], self.observations, self.source, self.catalog)
        self.assertEqual(ctx.exception.code, "invalid_manifest")


if __name__ == "__main__":
    unittest.main()
