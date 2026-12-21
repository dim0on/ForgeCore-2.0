import hashlib
import json
import tempfile
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validator import ValidationError, validate_observations


ROOT = Path(__file__).resolve().parents[3]
SCHEMA = json.loads((ROOT / "schemas" / "bazis-b3d-semantic-observations.schema.json").read_text(encoding="utf-8"))


def source_tree(locator, name, children=None):
    children = children or []
    return {
        "locator": locator,
        "node_name": name,
        "typed_value": {"kind": "none"},
        "section_offset": 0,
        "section_offset_basis": "decoded_section_bytes",
        "child_count": len(children),
        "children": children,
    }


def flatten_source_tree(node, parent=None, branch="Model"):
    record = {
        "locator": node["locator"],
        "record_type": None,
        "parent_locator": parent,
        "raw_fields": {
            "node_name": node["node_name"],
            "typed_value": node["typed_value"],
            "section_offset": node["section_offset"],
            "section_offset_basis": node["section_offset_basis"],
            "child_count": node["child_count"],
            "source_branch": branch,
        },
        "relationships": [],
    }
    result = [record]
    for child in node["children"]:
        result.extend(flatten_source_tree(child, node["locator"], branch))
    return result


def envelope(digest):
    model_tree = source_tree("document/root/children/0", "Model", [
        source_tree("document/root/children/0/children/0", "Obj", [
            source_tree("document/root/children/0/children/0/children/0", "Type")
        ])
    ])
    furn_tree = source_tree("document/root/children/1", "FurnList", [
        source_tree("document/root/children/1/children/0", "F42", [
            source_tree("document/root/children/1/children/0/children/0", "FastID"),
            source_tree("document/root/children/1/children/0/children/1", "Holes", [
                source_tree("document/root/children/1/children/0/children/1/children/0", "Hole")
            ]),
        ])
    ])
    obj = {
        "locator": "document/root/children/0/children/0",
        "source_node_name": "Obj",
        "source_type_code": 4002,
        "viewer_type_interpretation": "panel",
        "viewer_type_interpretation_evidence": "inspected_b3d_viewer_source_not_official_registry",
        "source_id": None,
        "source_name": None,
        "source_material": None,
        "source_transform": None,
        "raw_fields": {"Type": {"typed_value": {"kind": "i32", "value": 4002}, "section_offset": 1, "child_count": 0}},
        "source_collections": {"Butts": None, "Plastics": None},
        "contour_observation": None,
        "fastener_definition_link": None,
        "semantic_status": "source_observation_only",
    }
    return {
        "observation_schema_version": "1.0",
        "adapter_id": "forgecore.bazis.bz85-semantic-observer",
        "adapter_version": "0.1.0",
        "source_sha256": digest,
        "data": {
            "format_candidate": "bazis_bz85_container",
            "records": flatten_source_tree(model_tree, branch="Document") + flatten_source_tree(furn_tree, branch="Document"),
            "document_root": {"locator": "document/root", "node_name": "Document", "immediate_child_names": ["Model", "FurnList"]},
            "model_object_count": 1,
            "model_type_code_counts": {"4002": 1},
            "model_objects": [obj],
            "furnlist_entry_count": 1,
            "furnlist_entries": [{
                "locator": "document/root/children/1/children/0",
                "source_key": "F42",
                "child_count": 2,
                "raw_fields": {
                    "FastID": {"typed_value": {"kind": "i32", "value": 42}, "section_offset": 1, "child_count": 0},
                    "Holes": {"typed_value": {"kind": "none"}, "section_offset": 2, "child_count": 1},
                },
                "source_collections": {"Holes": None},
                "semantic_status": "reusable_definition_source_observation",
            }],
            "resolved_fastener_definition_links": 0,
            "container_report": {
                "file_bytes": 4, "marker_offset": 0, "compressed_document_bytes": 1,
                "decompressed_document_bytes": 1, "header_node_count": 1, "document_node_count": 1,
                "limitations": []
            },
            "diagnostics": [],
            "semantic_boundary": [],
        },
    }


class SemanticObservationValidatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.source = Path(self.temp.name) / "sample.b3d"
        self.source.write_bytes(b"test")
        self.digest = hashlib.sha256(b"test").hexdigest()
        self.payload = envelope(self.digest)

    def tearDown(self):
        self.temp.cleanup()

    def test_valid_source_bound_observation_passes(self):
        result = validate_observations(self.source, self.payload, SCHEMA)
        self.assertEqual(result["model_objects"], 1)

    def test_source_fingerprint_mismatch_is_rejected(self):
        self.payload["source_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValidationError, "different source file"):
            validate_observations(self.source, self.payload, SCHEMA)

    def test_object_count_mismatch_is_rejected(self):
        self.payload["data"]["model_object_count"] = 2
        with self.assertRaisesRegex(ValidationError, "model_object_count"):
            validate_observations(self.source, self.payload, SCHEMA)

    def test_furnlist_entry_count_mismatch_is_rejected(self):
        self.payload["data"]["furnlist_entry_count"] = 2
        with self.assertRaisesRegex(ValidationError, "furnlist_entry_count"):
            validate_observations(self.source, self.payload, SCHEMA)

    def test_furnlist_hole_count_mismatch_is_rejected(self):
        self.payload["data"]["furnlist_entries"][0]["source_collections"]["Holes"] = {
            "collection_locator": "document/root/children/1/children/0/children/1",
            "source_collection_name": "Holes",
            "entry_count": 1,
            "entries": [],
            "semantic_status": "raw_collection_observation_no_manufacturing_mapping",
        }
        with self.assertRaisesRegex(ValidationError, "Holes entry_count"):
            validate_observations(self.source, self.payload, SCHEMA)

    def test_panel_collection_count_mismatch_is_rejected(self):
        self.payload["data"]["model_objects"][0]["source_collections"]["Butts"] = {
            "collection_locator": "document/root/children/0/children/0/children/1",
            "source_collection_name": "Butts",
            "entry_count": 1,
            "entries": [],
            "semantic_status": "raw_collection_observation_no_manufacturing_mapping",
        }
        with self.assertRaisesRegex(ValidationError, "collection Butts"):
            validate_observations(self.source, self.payload, SCHEMA)

    def test_structural_parent_cycle_is_rejected(self):
        records = self.payload["data"]["records"]
        records[0]["parent_locator"] = records[1]["locator"]
        records[1]["parent_locator"] = records[0]["locator"]
        with self.assertRaisesRegex(ValidationError, "parent cycle"):
            validate_observations(self.source, self.payload, SCHEMA)

    def test_type_code_count_mismatch_is_rejected(self):
        self.payload["data"]["model_type_code_counts"] = {"4001": 1}
        with self.assertRaisesRegex(ValidationError, "model_type_code_counts"):
            validate_observations(self.source, self.payload, SCHEMA)

    def test_symlink_source_is_rejected(self):
        link = Path(self.temp.name) / "link.b3d"
        link.symlink_to(self.source)
        with self.assertRaisesRegex(ValidationError, "symbolic link"):
            validate_observations(link, self.payload, SCHEMA)


if __name__ == "__main__":
    unittest.main()
