"""Tests for the manufacturing job input snapshot contract."""
import json, sys, unittest
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from validator import validate_job_snapshot
SCHEMA_PATH=ROOT/"schemas"/"fdm-production-job-input.schema.json"
def sample():
 return {
 "schema_version":"1.0","catalog_version":"0.1.0","snapshot_id":"snapshot:job-001","snapshot_revision":"snapshotrev:1","source_fingerprint":"sha256:synthetic-snapshot",
 "job":{"job_id":"job:001","revision":"jobrev:3","state":"prepared","orientation_policy":"orthogonal-90","grain_policy":"preserve","geometry_error_budget":{"value":0.02,"unit":"mm","dimension":"length"}},
 "materials":[{"material_id":"mat:mdf-19","revision":"matrev:1","identity_state":"resolved","material_class":"sheet-good","nominal_thickness":{"value":19,"unit":"mm","dimension":"length"},"texture_direction":"fixed"}],
 "part_definitions":[{"part_definition_id":"part:door-01","part_revision":"partrev:4","profile_resource":{"resource_id":"fdm:part-door-01","revision":"partrev:4","content_fingerprint":"sha256:part-profile"},"nesting_profile_resource":{"resource_id":"cgm:door-01-nesting","revision":"geomrev:12","content_fingerprint":"sha256:synthetic-region-payload"},"material_id":"mat:mdf-19","nominal_thickness":{"value":19,"unit":"mm","dimension":"length"},"face_mapping_state":"verified","face_state":"asymmetric","grain_state":"known","grain_direction":[1,0]}],
 "occurrences":[{"occurrence_id":"occ:door-01-a","part_definition_id":"part:door-01","part_revision":"partrev:4","quantity":2,"material_id":"mat:mdf-19","orientation_policy":"inherit","grain_policy":"inherit","face_up_policy":"face-a"}],
 "stocks":[{"stock_id":"stock:mdf-2440x1220","revision":"stockrev:2","material_id":"mat:mdf-19","thickness":{"value":19,"unit":"mm","dimension":"length"},"length":{"value":2440,"unit":"mm","dimension":"length"},"width":{"value":1220,"unit":"mm","dimension":"length"},"available_quantity":4,"identity_state":"resolved","face_state":"known","face_mapping_state":"verified","grain_direction":[1,0]}],
 "diagnostics":[]}
class ProductionJobInputTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.schema=json.loads(SCHEMA_PATH.read_text(encoding="utf-8")); Draft202012Validator.check_schema(cls.schema); cls.validator=Draft202012Validator(cls.schema)
 def assert_schema_valid(self,p):
  errors=sorted(self.validator.iter_errors(p),key=lambda e:list(e.path)); self.assertEqual([],[f"{list(e.path)}: {e.message}" for e in errors])
 def test_reference_snapshot_is_schema_and_semantically_valid(self):
  p=sample(); self.assert_schema_valid(p); self.assertEqual([],validate_job_snapshot(p))
 def test_occurrence_must_resolve_exact_part_revision(self):
  p=sample(); p["occurrences"][0]["part_revision"]="partrev:stale"; self.assertTrue(any("does not resolve" in e for e in validate_job_snapshot(p)))
 def test_occurrence_material_must_match_definition(self):
  p=sample(); p["occurrences"][0]["material_id"]="mat:other"; self.assertTrue(any("material" in e for e in validate_job_snapshot(p)))
 def test_stock_material_must_resolve(self):
  p=sample(); p["stocks"][0]["material_id"]="mat:missing"; self.assertTrue(any("unknown material" in e for e in validate_job_snapshot(p)))
 def test_duplicate_persistent_ids_are_rejected(self):
  p=sample(); p["stocks"][0]["stock_id"]=p["occurrences"][0]["occurrence_id"]; self.assertTrue(any("duplicate persistent IDs" in e for e in validate_job_snapshot(p)))
 def test_nonmatching_material_and_stock_thickness_are_rejected(self):
  p=sample(); p["stocks"][0]["thickness"]["value"]=18; self.assertTrue(any("thickness" in e for e in validate_job_snapshot(p)))
 def test_missing_resource_fingerprint_is_rejected_by_schema(self):
  p=sample(); del p["part_definitions"][0]["nesting_profile_resource"]["content_fingerprint"]; self.assertTrue(list(self.validator.iter_errors(p)))

 def test_unsupported_length_unit_is_rejected(self):
  p=sample(); p["stocks"][0]["thickness"]["unit"]="furlong"; self.assertTrue(any("unsupported thickness unit" in e for e in validate_job_snapshot(p)))
 def test_duplicate_part_revision_is_rejected(self):
  p=sample(); p["part_definitions"].append(dict(p["part_definitions"][0])); self.assertTrue(any("duplicate Part Definition revision" in e for e in validate_job_snapshot(p)))
if __name__=="__main__": unittest.main()
