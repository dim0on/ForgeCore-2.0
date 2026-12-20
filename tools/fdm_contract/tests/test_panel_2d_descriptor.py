"""Structural contract tests for the CGM-Panel-2D resource descriptor."""
import json, sys, unittest
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from validator import validate_planar_region_descriptor
SCHEMA_PATH=ROOT/"schemas"/"cgm-panel-2d-resource.schema.json"
FIXTURE_PATH=ROOT/"verification"/"fixtures"/"cgm-panel-2d"/"valid-region-with-hole.json"
class Panel2DDescriptorTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.schema=json.loads(SCHEMA_PATH.read_text(encoding="utf-8")); cls.fixture=json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
  Draft202012Validator.check_schema(cls.schema); cls.validator=Draft202012Validator(cls.schema)
 def test_reference_fixture_conforms_and_passes_structural_checks(self):
  self.assertEqual([],list(self.validator.iter_errors(self.fixture))); self.assertEqual([],validate_planar_region_descriptor(self.fixture))
 def test_valid_topology_cannot_contain_open_loop(self):
  p=json.loads(json.dumps(self.fixture)); p["topology"]["loops"][0]["closure_state"]="open"; self.assertTrue(any("closed loops" in e for e in validate_planar_region_descriptor(p)))
 def test_inner_loop_must_reference_outer_parent(self):
  p=json.loads(json.dumps(self.fixture)); p["topology"]["loops"][1]["containment_parent_loop_id"]="loop:missing"; self.assertTrue(any("containment parent" in e for e in validate_planar_region_descriptor(p)))
 def test_loop_and_segment_ids_must_be_unique(self):
  p=json.loads(json.dumps(self.fixture)); p["topology"]["loops"][1]["segments"][0]["segment_id"]="seg:outer-01-1"; self.assertTrue(any("duplicate topology IDs" in e for e in validate_planar_region_descriptor(p)))
 def test_bounded_approximation_requires_explicit_error_bound(self):
  p=json.loads(json.dumps(self.fixture)); p["quality"]["state"]="bounded-approximation"; self.assertTrue(any("maximum deviation" in e for e in validate_planar_region_descriptor(p)))
 def test_opaque_representation_cannot_claim_valid_exact_topology(self):
  p=json.loads(json.dumps(self.fixture)); p["representation"]["kind"]="opaque"; p["quality"]["state"]="opaque"; self.assertTrue(any("opaque geometry" in e for e in validate_planar_region_descriptor(p)))
if __name__=="__main__": unittest.main()
