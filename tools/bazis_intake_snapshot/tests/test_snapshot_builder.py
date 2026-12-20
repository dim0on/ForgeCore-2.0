import hashlib
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from snapshot_builder import IntakeError, build_snapshot, build_structural_index
from intake_pipeline import publish_snapshot, run_reader, validate_output_target


ROOT = Path(__file__).resolve().parents[3]


class SnapshotBuilderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.source = Path(self.temp.name) / "fixture.b3d"
        self.source.write_bytes(b"BAZIS-SYNTHETIC-RAW-RECORDS")
        self.schema = json.loads((ROOT / "schemas" / "bazis-structural-snapshot.schema.json").read_text())
        self.observations = {
            "observation_schema_version": "1.0",
            "adapter_id": "test.bazis.decoder",
            "adapter_version": "0.1.0",
            "source_sha256": hashlib.sha256(self.source.read_bytes()).hexdigest(),
            "data": {
                "records": [
                    {"locator": "/objects/0", "record_type": 4002,
                     "raw_fields": {"Name": "Panel-A", "ThicknessRaw": 18},
                     "relationships": [], "parent_locator": None},
                    {"locator": "/objects/1", "record_type": "Butt",
                     "raw_fields": {"Elem": 2}, "relationships": [
                         {"relation_type": "source_parent", "target_locator": "/objects/0", "raw_value": 0}
                     ], "parent_locator": "/objects/0"}
                ],
                "opaque_payloads": [],
                "source_identity": {
                    "vendor": "unknown", "product": None, "build": None,
                    "format_revision": None, "identity_status": "unresolved"
                },
                "diagnostics": []
            }
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_atomic_publish_writes_complete_json(self):
        target = Path(self.temp.name) / "nested" / "snapshot.json"
        publish_snapshot(target, {"status": "complete", "records": [1, 2, 3]})
        self.assertEqual(json.loads(target.read_text(encoding="utf-8")),
                         {"status": "complete", "records": [1, 2, 3]})
        self.assertEqual(list(target.parent.glob("*.tmp")), [])

    def test_atomic_publish_replaces_existing_snapshot(self):
        target = Path(self.temp.name) / "snapshot.json"
        target.write_text('{"old": true}', encoding="utf-8")
        publish_snapshot(target, {"new": True})
        self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {"new": True})

    def test_atomic_publish_failure_keeps_previous_snapshot_and_cleans_temp(self):
        target = Path(self.temp.name) / "snapshot.json"
        target.write_text('{"previous": true}', encoding="utf-8")
        with self.assertRaises(TypeError):
            publish_snapshot(target, {"not_serializable": object()})
        self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {"previous": True})
        self.assertEqual(list(Path(self.temp.name).glob(".snapshot.json.*.tmp")), [])

    def test_output_target_rejects_source_alias(self):
        alias = Path(self.temp.name) / "hardlink.b3d"
        try:
            alias.hardlink_to(self.source)
        except (OSError, NotImplementedError):
            self.skipTest("hard links unavailable")
        with self.assertRaises(IntakeError) as ctx:
            validate_output_target(self.source, alias)
        self.assertEqual(ctx.exception.code, "output_is_source")

    def test_output_target_rejects_symlink(self):
        alias = Path(self.temp.name) / "output-link.json"
        try:
            alias.symlink_to(self.source)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable")
        with self.assertRaises(IntakeError) as ctx:
            validate_output_target(self.source, alias)
        self.assertEqual(ctx.exception.code, "output_symlink_not_allowed")

    @patch("intake_pipeline.subprocess.run")
    def test_reader_pipeline_parses_valid_observation_json(self, mocked_run):
        mocked_run.return_value = subprocess.CompletedProcess(
            args=["reader"], returncode=0, stdout='{"adapter_id":"demo"}', stderr=""
        )
        result = run_reader(self.source, Path("/fake/reader"), Path("/fake/Cargo.toml"), "cargo", 10)
        self.assertEqual(result["adapter_id"], "demo")
        self.assertEqual(mocked_run.call_args.args[0], ["/fake/reader", str(self.source)])

    @patch("intake_pipeline.subprocess.run")
    def test_reader_pipeline_reports_nonzero_exit(self, mocked_run):
        mocked_run.return_value = subprocess.CompletedProcess(
            args=["reader"], returncode=2, stdout="", stderr="invalid BZ85"
        )
        with self.assertRaises(IntakeError) as ctx:
            run_reader(self.source, Path("/fake/reader"), Path("/fake/Cargo.toml"), "cargo", 10)
        self.assertEqual(ctx.exception.code, "native_reader_rejected")

    @patch("intake_pipeline.subprocess.run")
    def test_reader_pipeline_reports_timeout(self, mocked_run):
        mocked_run.side_effect = subprocess.TimeoutExpired(["reader"], 10)
        with self.assertRaises(IntakeError) as ctx:
            run_reader(self.source, Path("/fake/reader"), Path("/fake/Cargo.toml"), "cargo", 10)
        self.assertEqual(ctx.exception.code, "native_reader_timeout")

    @patch("intake_pipeline.subprocess.run")
    def test_reader_pipeline_rejects_invalid_json(self, mocked_run):
        mocked_run.return_value = subprocess.CompletedProcess(
            args=["reader"], returncode=0, stdout="not json", stderr=""
        )
        with self.assertRaises(IntakeError) as ctx:
            run_reader(self.source, Path("/fake/reader"), Path("/fake/Cargo.toml"), "cargo", 10)
        self.assertEqual(ctx.exception.code, "native_reader_invalid_json")

    def test_decoded_structure_schema_is_valid(self):
        structure_schema = json.loads((ROOT / "schemas" / "bazis-decoded-structure-observations.schema.json").read_text())
        from jsonschema import Draft202012Validator
        errors = list(Draft202012Validator(structure_schema).iter_errors(self.observations["data"]))
        self.assertEqual(errors, [])

    def test_structural_index_groups_raw_node_shapes_without_semantics(self):
        records = [
            {"locator": "/root/a", "parent_locator": "/root", "raw_fields": {"node_name": "Panel", "typed_value": {"kind": "i32"}}},
            {"locator": "/root/b", "parent_locator": "/root", "raw_fields": {"node_name": "Panel", "typed_value": {"kind": "i32"}}},
            {"locator": "/other/c", "parent_locator": "/other", "raw_fields": {"node_name": "Panel", "typed_value": {"kind": "blob"}}},
            {"locator": "/root/d", "parent_locator": "/root", "raw_fields": {"node_name": "Cut", "typed_value": {"kind": "none"}}},
        ]
        records.extend([
            {"locator": "/root", "raw_fields": {"node_name": "Root"}},
            {"locator": "/other", "raw_fields": {"node_name": "Other"}},
        ])
        index = build_structural_index(records)
        self.assertEqual(index["index_version"], "1.1")
        self.assertEqual(len(index["groups"]), 5)
        panel_i32 = next(group for group in index["groups"]
                         if group["parent_node_name"] == "Root" and group["node_name"] == "Panel"
                         and group["typed_value_kind"] == "i32")
        self.assertEqual(panel_i32["occurrence_count"], 2)
        self.assertEqual(panel_i32["source_locators"], ["/root/a", "/root/b"])
        self.assertEqual(panel_i32["classification_status"], "unclassified_source_structure")
        self.assertEqual(panel_i32["semantic_mapping_status"], "not_attempted")

    def test_structural_index_is_deterministic_for_same_record_order(self):
        records = [
            {"locator": "/z", "raw_fields": {"node_name": "Z", "typed_value": {"kind": "blob"}}},
            {"locator": "/a", "raw_fields": {"node_name": "A", "typed_value": {"kind": "i32"}}},
        ]
        self.assertEqual(build_structural_index(records), build_structural_index(records))

    def test_structural_index_preserves_unknown_shape_bucket(self):
        records = [{"locator": "/unknown", "raw_fields": {}}]
        group = build_structural_index(records)["groups"][0]
        self.assertIsNone(group["node_name"])
        self.assertIsNone(group["typed_value_kind"])
        self.assertEqual(group["source_locators"], ["/unknown"])

    def test_builds_with_all_three_schemas(self):
        observation_schema = json.loads((ROOT / "schemas" / "bazis-adapter-observations.schema.json").read_text())
        structure_schema = json.loads((ROOT / "schemas" / "bazis-decoded-structure-observations.schema.json").read_text())
        result = build_snapshot(self.source, self.observations, self.schema, observation_schema, structure_schema)
        self.assertEqual(result["profile_resolution"]["status"], "not_attempted")

    def test_preserves_native_container_report(self):
        self.observations["data"]["container_report"] = {
            "format_candidate": "bazis_bz85_container", "file_bytes": self.source.stat().st_size,
            "marker_offset": 100, "compressed_document_bytes": 50,
            "decompressed_document_bytes": 100, "header_node_count": 2,
            "document_node_count": 4, "limitations": ["synthetic"]
        }
        result = build_snapshot(self.source, self.observations, self.schema)
        self.assertEqual(result["container_report"]["format_candidate"], "bazis_bz85_container")

    def test_builds_source_only_snapshot(self):
        result = build_snapshot(self.source, self.observations, self.schema)
        self.assertEqual(len(result["records"]), 2)
        self.assertEqual(result["profile_resolution"]["status"], "not_attempted")
        self.assertEqual(result["source_identity"]["identity_status"], "unresolved")
        self.assertEqual(result["records"][0]["raw_fields"]["ThicknessRaw"], 18)

    def test_rejects_source_fingerprint_mismatch(self):
        self.observations["source_sha256"] = "0" * 64
        with self.assertRaises(IntakeError) as ctx:
            build_snapshot(self.source, self.observations, self.schema)
        self.assertEqual(ctx.exception.code, "source_fingerprint_mismatch")

    def test_rejects_duplicate_locators(self):
        self.observations["data"]["records"].append(dict(self.observations["data"]["records"][0]))
        with self.assertRaises(IntakeError) as ctx:
            build_snapshot(self.source, self.observations, self.schema)
        self.assertEqual(ctx.exception.code, "duplicate_record_locator")

    def test_rejects_dangling_parent(self):
        self.observations["data"]["records"][1]["parent_locator"] = "/missing"
        with self.assertRaises(IntakeError) as ctx:
            build_snapshot(self.source, self.observations, self.schema)
        self.assertEqual(ctx.exception.code, "dangling_parent_reference")

    def test_rejects_dangling_relationship(self):
        self.observations["data"]["records"][1]["relationships"][0]["target_locator"] = "/missing"
        with self.assertRaises(IntakeError) as ctx:
            build_snapshot(self.source, self.observations, self.schema)
        self.assertEqual(ctx.exception.code, "dangling_relationship")

    def test_rejects_parent_cycle(self):
        self.observations["data"]["records"][0]["parent_locator"] = "/objects/1"
        with self.assertRaises(IntakeError) as ctx:
            build_snapshot(self.source, self.observations, self.schema)
        self.assertEqual(ctx.exception.code, "parent_cycle")

    def test_validates_opaque_payload_hash(self):
        raw = self.source.read_bytes()
        payload = raw[0:5]
        self.observations["data"]["opaque_payloads"] = [{
            "locator": "/opaque/0", "offset_bytes": 0, "length_bytes": 5,
            "sha256": hashlib.sha256(payload).hexdigest()
        }]
        result = build_snapshot(self.source, self.observations, self.schema)
        self.assertEqual(result["opaque_payloads"][0]["length_bytes"], 5)

    def test_rejects_opaque_payload_hash_mismatch(self):
        self.observations["data"]["opaque_payloads"] = [{
            "locator": "/opaque/0", "offset_bytes": 0, "length_bytes": 5,
            "sha256": "0" * 64
        }]
        with self.assertRaises(IntakeError) as ctx:
            build_snapshot(self.source, self.observations, self.schema)
        self.assertEqual(ctx.exception.code, "opaque_payload_hash_mismatch")

    def test_rejects_opaque_payload_out_of_bounds(self):
        self.observations["data"]["opaque_payloads"] = [{
            "locator": "/opaque/0", "offset_bytes": 1000, "length_bytes": 5,
            "sha256": "0" * 64
        }]
        with self.assertRaises(IntakeError) as ctx:
            build_snapshot(self.source, self.observations, self.schema)
        self.assertEqual(ctx.exception.code, "opaque_payload_out_of_bounds")

    def test_rejects_symlink_source(self):
        link = Path(self.temp.name) / "link.b3d"
        try:
            link.symlink_to(self.source)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable")
        with self.assertRaises(IntakeError) as ctx:
            build_snapshot(link, self.observations, self.schema)
        self.assertEqual(ctx.exception.code, "symlink_not_allowed")


if __name__ == "__main__":
    unittest.main()
