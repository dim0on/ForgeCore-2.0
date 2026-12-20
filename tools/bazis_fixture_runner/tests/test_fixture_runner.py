import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fixture_runner import FixtureError, execute, pointer_get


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
        self.observations = {"panel": {"type": 4002, "face": "unknown"}}

    def tearDown(self):
        self.temp.cleanup()

    def test_matching_observations_pass(self):
        record = execute(self.manifest, self.observations, self.source, self.catalog)
        self.assertEqual(record["status"], "passed")
        self.assertEqual(record["source"]["size_bytes"], len(b"synthetic fixture bytes"))
        self.assertEqual(len(record["source"]["sha256"]), 64)

    def test_mismatch_fails(self):
        self.observations["panel"]["face"] = "FaceA"
        record = execute(self.manifest, self.observations, self.source, self.catalog)
        self.assertEqual(record["status"], "failed")
        self.assertEqual(record["assertions"][1]["status"], "failed")

    def test_unknown_fixture_rejected(self):
        self.manifest["fixture_id"] = "BZ-F99"
        with self.assertRaises(FixtureError) as ctx:
            execute(self.manifest, self.observations, self.source, self.catalog)
        self.assertEqual(ctx.exception.code, "unknown_fixture")

    def test_missing_observation_rejected(self):
        with self.assertRaises(FixtureError) as ctx:
            execute(self.manifest, {}, self.source, self.catalog)
        self.assertEqual(ctx.exception.code, "observation_path_missing")

    def test_expected_source_hash_is_enforced(self):
        self.manifest["expected_source_sha256"] = "0" * 64
        with self.assertRaises(FixtureError) as ctx:
            execute(self.manifest, self.observations, self.source, self.catalog)
        self.assertEqual(ctx.exception.code, "source_fingerprint_mismatch")

    def test_json_pointer_escapes(self):
        self.assertEqual(pointer_get({"a/b": {"~key": 7}}, "/a~1b/~0key"), 7)

    def test_non_object_manifest_rejected(self):
        with self.assertRaises(FixtureError) as ctx:
            execute([], self.observations, self.source, self.catalog)
        self.assertEqual(ctx.exception.code, "invalid_manifest")


if __name__ == "__main__":
    unittest.main()
