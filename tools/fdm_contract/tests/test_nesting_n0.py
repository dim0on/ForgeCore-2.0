"""N0 eligibility gate tests using only the scripted geometry service."""
import json, sys, unittest
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from geometry_service import ScriptedGeometryService
from nesting_n0 import evaluate_nesting_eligibility
JOB=ROOT/"verification"/"fixtures"/"fdm-production-job-input"/"synthetic-job-001.json"
REGION=ROOT/"verification"/"fixtures"/"cgm-panel-2d"/"valid-region-with-hole.json"
REPORT_SCHEMA=ROOT/"schemas"/"nesting-eligibility-report.schema.json"
class NestingN0Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.job=json.loads(JOB.read_text(encoding="utf-8")); cls.region=json.loads(REGION.read_text(encoding="utf-8"))
  cls.report_validator=Draft202012Validator(json.loads(REPORT_SCHEMA.read_text(encoding="utf-8")))
 def service(self,validation_state="valid"):
  key=(self.region["geometry_id"],self.region["revision_id"])
  tolerance=self.region["plane"]["planarity_tolerance"]
  return ScriptedGeometryService(
   descriptors={key:self.region},
   validation_reports={key:{"state":validation_state,"checked_tolerance":tolerance}}
  )
 def evaluate(self,job=None,service=None):
  return evaluate_nesting_eligibility(job or self.job,service or self.service())
 def test_valid_fixture_is_eligible_and_report_conforms(self):
  report=self.evaluate()
  self.assertEqual("eligible",report["overall_state"])
  self.assertEqual("eligible",report["evaluations"][0]["state"])
  self.assertEqual([],list(self.report_validator.iter_errors(report)))
 def test_unknown_face_mapping_blocks_occurrence(self):
  job=json.loads(json.dumps(self.job)); job["part_definitions"][0]["face_mapping_state"]="unknown"
  report=self.evaluate(job); self.assertEqual("blocked",report["evaluations"][0]["state"])
  self.assertIn("NESTING_FACE_MAPPING_UNRESOLVED",[x["code"] for x in report["diagnostics"]])
 def test_free_angle_policy_is_rejected_by_initial_profile(self):
  job=json.loads(json.dumps(self.job)); job["job"]["orientation_policy"]="free-angle"
  report=self.evaluate(job); self.assertEqual("blocked",report["overall_state"])
  self.assertIn("NESTING_ORIENTATION_POLICY_UNSUPPORTED",[x["code"] for x in report["diagnostics"]])
 def test_missing_geometry_evidence_is_indeterminate(self):
  report=self.evaluate(service=ScriptedGeometryService())
  self.assertEqual("indeterminate",report["evaluations"][0]["state"])
 def test_provider_rejection_blocks_invalid_region(self):
  report=self.evaluate(service=self.service("invalid"))
  self.assertEqual("blocked",report["evaluations"][0]["state"])
  self.assertIn("NESTING_PLANAR_REGION_VALIDATION_FAILED",[x["code"] for x in report["diagnostics"]])
 def test_wrong_resource_fingerprint_is_indeterminate(self):
  job=json.loads(json.dumps(self.job)); job["part_definitions"][0]["nesting_profile_resource"]["content_fingerprint"]="sha256:wrong"
  report=self.evaluate(job)
  self.assertEqual("indeterminate",report["evaluations"][0]["state"])
 def test_not_applicable_grain_does_not_require_direction_vectors(self):
  job=json.loads(json.dumps(self.job)); job["part_definitions"][0]["grain_state"]="not-applicable"; job["part_definitions"][0].pop("grain_direction",None); job["stocks"][0].pop("grain_direction",None)
  report=self.evaluate(job); self.assertEqual("eligible",report["overall_state"])
 def test_unknown_stock_face_mapping_blocks_nesting(self):
  job=json.loads(json.dumps(self.job)); job["stocks"][0]["face_mapping_state"]="unknown"
  report=self.evaluate(job); self.assertEqual("blocked",report["evaluations"][0]["state"])
  self.assertIn("NESTING_STOCK_FACE_MAPPING_UNRESOLVED",[x["code"] for x in report["diagnostics"]])
 def test_source_diagnostic_blocking_nesting_is_honored(self):
  job=json.loads(json.dumps(self.job)); job["diagnostics"]=[{"diagnostic_id":"diag:source","code":"FDM_PROFILE_INVALID","domain":"fdm","severity":"blocking","message":"Part profile is invalid","blocking_actions":["nesting"]}]
  report=self.evaluate(job); self.assertEqual("blocked",report["evaluations"][0]["state"])
  self.assertIn("NESTING_SOURCE_DIAGNOSTIC_BLOCKS",[x["code"] for x in report["diagnostics"]])
 def test_incompatible_stock_blocks_nesting(self):
  job=json.loads(json.dumps(self.job)); job["stocks"][0]["thickness"]["value"]=18
  report=self.evaluate(job); self.assertEqual("blocked",report["evaluations"][0]["state"])
if __name__=="__main__": unittest.main()
