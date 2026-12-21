import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "bazis_profile_registry"))
from runtime import _matches, _typed_value


class MappingRuntimeCompatibilityTests(unittest.TestCase):
    def test_flat_bazis_record_matches_exact_mapping_rule(self):
        record = {
            "locator": "document/root/Model/children/0/children/1",
            "record_type": None,
            "parent_locator": "document/root/Model/children/0",
            "raw_fields": {
                "node_name": "Type",
                "typed_value": {"kind": "i32", "value": 4002},
                "section_offset": 120,
                "section_offset_basis": "decoded_section_bytes",
                "child_count": 0,
                "source_branch": "Document",
            },
            "relationships": [],
        }
        rule = {
            "source_locator": {"path": "document/root/Model/children/0/children/1"},
            "source_type": "i32",
            "source_value_match": {"kind": "i32", "value": 4002},
        }
        self.assertEqual(_typed_value(record), {"kind": "i32", "value": 4002})
        self.assertTrue(_matches(rule, record))

    def test_raw_blob_record_is_available_to_preservation_rules(self):
        record = {
            "locator": "document/root/Model/children/0/children/4",
            "raw_fields": {
                "typed_value": {
                    "kind": "blob",
                    "length_bytes": 64,
                    "bytes_base64": "AA==",
                    "sha256": "a" * 64,
                }
            },
        }
        self.assertEqual(_typed_value(record)["kind"], "blob")


if __name__ == "__main__":
    unittest.main()
