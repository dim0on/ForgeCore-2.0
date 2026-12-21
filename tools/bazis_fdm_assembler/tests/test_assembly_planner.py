import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from assembly_planner import AssemblyError, build_candidates, validate_plan


class AssemblyPlannerTests(unittest.TestCase):
    def setUp(self):
        self.schema = json.loads((ROOT / "schemas/bazis-assembly-plan.schema.json").read_text())
        self.plan = {
            "schema_version": "1.0",
            "plan_id": "test.bazis.assembly",
            "plan_revision": "1",
            "compatibility": {
                "source_format": "native_b3d",
                "vendor": "BAZIS",
                "product": "BAZIS-Mebelshchik",
                "build": "test-build",
                "format_revision": "test-format",
                "adapter_id": "bazis-native-reader",
                "adapter_version": "0.1.0",
                "profile_id": "test.profile",
                "profile_revision": "1"
            },
            "entity_bindings": [
                {
                    "rule_id": "BIND-1",
                    "source_locator": "/Document/Panel[0]",
                    "entity_type_id": "forgecore.part_definition",
                    "required_runtime_fields": ["panel.width"],
                    "property_map": {"panel.width": "part.width"},
                    "relation_map": {}
                },
                {
                    "rule_id": "BIND-2",
                    "source_locator": "/Document/Material[0]",
                    "entity_type_id": "forgecore.material",
                    "required_runtime_fields": ["material.name"],
                    "property_map": {"material.name": "material.name"},
                    "relation_map": {}
                }
            ]
        }
        self.snapshot = {
            "source": {"sha256": "a" * 64},
            "source_identity": {
                "vendor": "BAZIS",
                "product": "BAZIS-Mebelshchik",
                "build": "test-build",
                "format_revision": "test-format",
                "identity_status": "verified"
            },
            "adapter": {"adapter_id": "bazis-native-reader", "adapter_version": "0.1.0"},
            "records": [
                {"locator": "/Document/Panel[0]", "relationships": []},
                {"locator": "/Document/Material[0]", "relationships": []},
                {"locator": "/Document/Unknown[0]", "relationships": []}
            ]
        }
        def field(value, rule):
            return {"value": value, "rule_id": rule, "profile_id": "test.profile",
                    "profile_revision": "1", "evidence_refs": ["EV-1"]}
        self.runtime = {
            "source_sha256": "a" * 64,
            "profile": {"profile_id": "test.profile", "profile_revision": "1"},
            "source_identity": {"vendor": "BAZIS", "product": "BAZIS-Mebelshchik", "build": "test-build",
                                "path": "native_b3d", "format_revision": "test-format",
                                "api_revision": None, "exporter_revision": None},
            "adapter": {"adapter_id": "bazis-native-reader", "adapter_version": "0.1.0"},
            "records": [
                {"source_locator": "/Document/Panel[0]", "fields": {"panel.width": field(600, "R-W")},
                 "relationships": {}},
                {"source_locator": "/Document/Material[0]", "fields": {"material.name": field("Oak", "R-M")},
                 "relationships": {}}
            ]
        }

    def test_schema_and_explicit_bindings(self):
        validate_plan(self.plan, self.schema)
        result = build_candidates(self.plan, self.snapshot, self.runtime)
        self.assertEqual(len(result["entity_candidates"]), 2)
        self.assertFalse(result["persistent_fdm_document_created"])
        self.assertEqual(result["entity_candidates"][0]["candidate_status"], "unpersisted_candidate")

    def test_source_hash_mismatch_rejected(self):
        runtime = copy.deepcopy(self.runtime)
        runtime["source_sha256"] = "b" * 64
        with self.assertRaisesRegex(AssemblyError, "fingerprint mismatch"):
            build_candidates(self.plan, self.snapshot, runtime)

    def test_source_path_mismatch_rejected(self):
        runtime = copy.deepcopy(self.runtime)
        runtime["source_identity"]["path"] = "production_xml"
        with self.assertRaisesRegex(AssemblyError, "source identity mismatch for path"):
            build_candidates(self.plan, self.snapshot, runtime)

    def test_adapter_mismatch_rejected(self):
        runtime = copy.deepcopy(self.runtime)
        runtime["adapter"]["adapter_version"] = "other"
        with self.assertRaisesRegex(AssemblyError, "adapter does not match"):
            build_candidates(self.plan, self.snapshot, runtime)

    def test_profile_revision_mismatch_rejected(self):
        runtime = copy.deepcopy(self.runtime)
        runtime["profile"]["profile_revision"] = "2"
        with self.assertRaisesRegex(AssemblyError, "profile does not match"):
            build_candidates(self.plan, self.snapshot, runtime)

    def test_missing_required_field_rejected(self):
        runtime = copy.deepcopy(self.runtime)
        runtime["records"][0]["fields"] = {}
        with self.assertRaisesRegex(AssemblyError, "required runtime fields missing"):
            build_candidates(self.plan, self.snapshot, runtime)

    def test_missing_property_provenance_rejected(self):
        runtime = copy.deepcopy(self.runtime)
        del runtime["records"][0]["fields"]["panel.width"]["evidence_refs"]
        with self.assertRaisesRegex(AssemblyError, "lacks required provenance"):
            build_candidates(self.plan, self.snapshot, runtime)

    def test_duplicate_entity_binding_rejected(self):
        plan = copy.deepcopy(self.plan)
        plan["entity_bindings"].append(copy.deepcopy(plan["entity_bindings"][0]))
        with self.assertRaisesRegex(AssemblyError, "multiple entity bindings"):
            build_candidates(plan, self.snapshot, self.runtime)

    def test_duplicate_property_target_rejected(self):
        plan = copy.deepcopy(self.plan)
        plan["entity_bindings"][0]["property_map"]["panel.width.copy"] = "part.width"
        runtime = copy.deepcopy(self.runtime)
        runtime["records"][0]["fields"]["panel.width.copy"] = copy.deepcopy(runtime["records"][0]["fields"]["panel.width"])
        with self.assertRaisesRegex(AssemblyError, "multiple runtime fields target"):
            build_candidates(plan, self.snapshot, runtime)

    def test_unverified_snapshot_identity_rejected(self):
        snapshot = copy.deepcopy(self.snapshot)
        snapshot["source_identity"]["identity_status"] = "declared"
        with self.assertRaisesRegex(AssemblyError, "identity is not verified"):
            build_candidates(self.plan, snapshot, self.runtime)

    def test_explicit_relation_is_assembled_with_target_type_check(self):
        plan = copy.deepcopy(self.plan)
        plan["entity_bindings"][0]["relation_map"] = {
            "part.material": {
                "relation_type": "uses_material",
                "cardinality": "one",
                "allowed_target_entity_types": ["forgecore.material"]
            }
        }
        runtime = copy.deepcopy(self.runtime)
        runtime["records"][0]["relationships"] = {
            "part.material": [{
                "relation_type": "uses_material",
                "target_locator": "/Document/Material[0]",
                "raw_value": 17,
                "rule_id": "R-REL",
                "profile_id": "test.profile",
                "profile_revision": "1",
                "evidence_refs": ["EV-REL"],
                "source_observation_index": 3
            }]
        }
        result = build_candidates(plan, self.snapshot, runtime)
        part = next(x for x in result["entity_candidates"] if x["source_locator"].endswith("Panel[0]"))
        self.assertEqual(part["relations"][0]["relation_type"], "uses_material")
        self.assertEqual(part["relations"][0]["target_locator"], "/Document/Material[0]")
        self.assertEqual(part["relations"][0]["source_observation_index"], 3)

    def test_relation_type_mismatch_rejected(self):
        plan = copy.deepcopy(self.plan)
        plan["entity_bindings"][0]["relation_map"] = {
            "part.material": {
                "relation_type": "uses_material",
                "cardinality": "one",
                "allowed_target_entity_types": ["forgecore.material"]
            }
        }
        runtime = copy.deepcopy(self.runtime)
        runtime["records"][0]["relationships"] = {
            "part.material": [{
                "relation_type": "other_relation",
                "target_locator": "/Document/Material[0]",
                "raw_value": 17,
                "rule_id": "R-REL",
                "profile_id": "test.profile",
                "profile_revision": "1",
                "evidence_refs": ["EV-REL"]
            }]
        }
        with self.assertRaisesRegex(AssemblyError, "relation type does not match"):
            build_candidates(plan, self.snapshot, runtime)

    def test_coverage_reports_unmapped_source_records(self):
        result = build_candidates(self.plan, self.snapshot, self.runtime)
        self.assertEqual(result["coverage"]["snapshot_source_record_count"], 3)
        self.assertEqual(result["coverage"]["runtime_mapped_record_count"], 2)
        self.assertEqual(result["coverage"]["candidate_entity_count"], 2)
        self.assertEqual(result["coverage"]["snapshot_records_without_runtime_mapping"],
                         ["/Document/Unknown[0]"])
        self.assertTrue(result["coverage"]["raw_source_relationships_remain_in_snapshot"])

    def test_runtime_record_absent_from_snapshot_rejected(self):
        runtime = copy.deepcopy(self.runtime)
        runtime["records"][0]["source_locator"] = "/Document/NotInSnapshot[0]"
        with self.assertRaisesRegex(AssemblyError, "absent from source snapshot"):
            build_candidates(self.plan, self.snapshot, runtime)

    def test_candidate_id_is_deterministic(self):
        first = build_candidates(self.plan, self.snapshot, self.runtime)
        second = build_candidates(self.plan, self.snapshot, self.runtime)
        self.assertEqual(
            [x["candidate_id"] for x in first["entity_candidates"]],
            [x["candidate_id"] for x in second["entity_candidates"]]
        )


if __name__ == "__main__":
    unittest.main()
