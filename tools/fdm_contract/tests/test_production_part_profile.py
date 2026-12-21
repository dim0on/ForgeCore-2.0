"""Contract tests for the canonical FDM Production Part Profile."""

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validator import validate_semantics

ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = ROOT / "schemas" / "fdm-production-part.schema.json"
CATALOG_PATH = ROOT / "schemas" / "fdm-production-part-catalog.json"
FIXTURE_PATH = ROOT / "verification" / "fixtures" / "fdm-production-part" / "asymmetric-carved-front.json"


def load_json(path):
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


class ProductionPartProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = load_json(SCHEMA_PATH)
        cls.fixture = load_json(FIXTURE_PATH)
        cls.catalog = load_json(CATALOG_PATH)
        Draft202012Validator.check_schema(cls.schema)
        cls.validator = Draft202012Validator(cls.schema)

    def test_catalog_type_and_relation_ids_are_unique(self):
        type_ids = [item["type_id"] for item in self.catalog["entity_types"]]
        relation_ids = [item["relation_type_id"] for item in self.catalog["relation_types"]]
        self.assertEqual(len(type_ids), len(set(type_ids)))
        self.assertEqual(len(relation_ids), len(set(relation_ids)))
        self.assertTrue(all(value.startswith("forgecore.fdm.") for value in type_ids))

    def test_semantic_validator_accepts_reference_fixture(self):
        self.assertEqual([], validate_semantics(self.fixture))

    def test_semantic_validator_rejects_missing_face_assignment(self):
        profile = json.loads(json.dumps(self.fixture))
        profile["physical_faces"] = [x for x in profile["physical_faces"] if x["side"] != "face-b"]
        self.assertTrue(any("exactly one Face A and one Face B" in e for e in validate_semantics(profile)))

    def test_semantic_validator_rejects_missing_feature_reference(self):
        profile = json.loads(json.dumps(self.fixture))
        profile["manufacturing_operations"][0]["target_feature_ids"] = ["feature:missing"]
        self.assertTrue(any("references missing features" in e for e in validate_semantics(profile)))

    def test_semantic_validator_blocks_untrusted_feature_in_validated_operation(self):
        profile = json.loads(json.dumps(self.fixture))
        profile["manufacturing_operations"][0]["status"] = "validated"
        profile["manufacturing_features"][0]["status"] = "opaque"
        profile["manufacturing_features"][0]["source_confidence"] = "opaque"
        errors = validate_semantics(profile)
        self.assertTrue(any("targets untrusted feature" in e for e in errors))
        self.assertTrue(any("without verified source confidence" in e for e in errors))

    def test_reference_fixture_conforms_to_schema(self):
        errors = sorted(self.validator.iter_errors(self.fixture), key=lambda e: list(e.path))
        self.assertEqual([], [f"{list(e.path)}: {e.message}" for e in errors])

    def test_physical_face_a_and_b_are_both_present_exactly_once(self):
        sides = [face["side"] for face in self.fixture["physical_faces"]]
        self.assertEqual(["face-a", "face-b"], sorted(sides))

    def test_entity_ids_are_unique_within_profile(self):
        ids = [self.fixture["part_definition"]["entity_id"]]
        ids += [x["geometry_set_id"] for x in self.fixture["geometry_sets"]]
        ids += [x["feature_id"] for x in self.fixture["manufacturing_features"]]
        ids += [x["operation_id"] for x in self.fixture["manufacturing_operations"]]
        ids += [x["loop_id"] for x in self.fixture["boundary_assignments"]]
        ids += [segment["segment_id"] for loop in self.fixture["boundary_assignments"] for segment in loop["edge_segments"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_face_feature_references_resolve(self):
        feature_ids = {x["feature_id"] for x in self.fixture["manufacturing_features"]}
        for face in self.fixture["physical_faces"]:
            self.assertTrue(set(face["features"]).issubset(feature_ids))

    def test_operations_reference_existing_features(self):
        feature_ids = {x["feature_id"] for x in self.fixture["manufacturing_features"]}
        for operation in self.fixture["manufacturing_operations"]:
            self.assertTrue(set(operation["target_feature_ids"]).issubset(feature_ids))

    def test_validated_operation_cannot_target_untrusted_feature(self):
        features = {x["feature_id"]: x for x in self.fixture["manufacturing_features"]}
        for operation in self.fixture["manufacturing_operations"]:
            if operation["status"] != "validated":
                continue
            for feature_id in operation["target_feature_ids"]:
                feature = features[feature_id]
                self.assertIn(feature["status"], {"authored", "imported-explicit", "recognized"})
                self.assertEqual("verified", feature["source_confidence"])

    def test_face_b_hinge_bore_remains_reverse_side_blind_feature(self):
        feature = next(x for x in self.fixture["manufacturing_features"] if x["feature_id"] == "feature:hinge-cup-b")
        self.assertEqual("face-b", feature["physical_side"])
        self.assertEqual("face-b", feature["entry_side"])
        self.assertEqual("blind", feature["through_blind_state"])


if __name__ == "__main__":
    unittest.main()
