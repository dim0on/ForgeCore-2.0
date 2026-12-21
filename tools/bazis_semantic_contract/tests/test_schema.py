import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = ROOT / "schemas" / "bazis-b3d-semantic-observations.schema.json"


def minimal_observation():
    source_node = {
        "locator": "header/root",
        "node_name": "Header",
        "typed_value": {"kind": "none"},
        "section_offset": 0,
        "section_offset_basis": "decoded_section_bytes",
        "child_count": 0,
        "children": [],
    }
    return {
        "observation_schema_version": "1.0",
        "adapter_id": "forgecore.bazis.bz85-semantic-observer",
        "adapter_version": "0.1.0",
        "source_sha256": "a" * 64,
        "data": {
            "format_candidate": "bazis_bz85_container",
            "records": [],
            "header": source_node,
            "model_source_tree": {
                **source_node,
                "locator": "document/root/Model",
                "node_name": "Model",
            },
            "furnlist_source_tree": {
                **source_node,
                "locator": "document/root/FurnList",
                "node_name": "FurnList",
            },
            "document_root": {
                "locator": "document/root",
                "node_name": "Document",
                "immediate_child_names": ["Model", "FurnList"],
            },
            "model_object_count": 1,
            "model_type_code_counts": {"4002": 1},
            "model_objects": [{
                "locator": "document/root/Model/children/0",
                "source_node_name": "Obj",
                "source_type_code": 4002,
                "viewer_type_interpretation": "panel",
                "viewer_type_interpretation_evidence": "inspected_b3d_viewer_source_not_official_registry",
                "source_id": {"kind": "i32", "value": 7},
                "source_name": None,
                "source_material": None,
                "source_transform": None,
                "raw_fields": {},
                "source_collections": {"Butts": None, "Plastics": None},
                "contour_observation": None,
                "fastener_definition_link": None,
                "semantic_status": "source_observation_only",
            }],
            "furnlist_entry_count": 0,
            "furnlist_entries": [],
            "resolved_fastener_definition_links": 0,
            "container_report": {
                "file_bytes": 100,
                "marker_offset": 50,
                "compressed_document_bytes": 50,
                "decompressed_document_bytes": 100,
                "header_node_count": 1,
                "document_node_count": 1,
                "limitations": [],
            },
            "diagnostics": [],
            "semantic_boundary": [],
        },
    }


class SemanticObservationSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(cls.schema)
        cls.validator = Draft202012Validator(cls.schema)

    def test_minimal_observation_envelope_is_valid(self):
        self.assertEqual(list(self.validator.iter_errors(minimal_observation())), [])

    def test_invalid_source_fingerprint_is_rejected(self):
        payload = minimal_observation()
        payload["source_sha256"] = "not-a-sha256"
        self.assertTrue(list(self.validator.iter_errors(payload)))

    def test_unknown_format_candidate_is_rejected(self):
        payload = minimal_observation()
        payload["data"]["format_candidate"] = "guessed-format"
        self.assertTrue(list(self.validator.iter_errors(payload)))


if __name__ == "__main__":
    unittest.main()
