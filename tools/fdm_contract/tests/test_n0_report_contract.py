"""Tests for shared diagnostics and N0 eligibility report contracts."""
import json, unittest
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[3]
DIAG=ROOT/"schemas"/"forgecore-diagnostic.schema.json"
REPORT=ROOT/"schemas"/"nesting-eligibility-report.schema.json"
FIXTURE=ROOT/"verification"/"fixtures"/"nesting-n0"/"blocked-unresolved-face-mapping.json"
class N0ReportContractTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.diag_schema=json.loads(DIAG.read_text(encoding="utf-8")); cls.report_schema=json.loads(REPORT.read_text(encoding="utf-8"))
  Draft202012Validator.check_schema(cls.diag_schema); Draft202012Validator.check_schema(cls.report_schema)
  cls.diag_validator=Draft202012Validator(cls.diag_schema); cls.report_validator=Draft202012Validator(cls.report_schema)
  cls.report=json.loads(FIXTURE.read_text(encoding="utf-8"))
 def test_diagnostic_and_report_fixture_conform(self):
  self.assertEqual([],list(self.report_validator.iter_errors(self.report)))
  for diagnostic in self.report["diagnostics"]: self.assertEqual([],list(self.diag_validator.iter_errors(diagnostic)))
 def test_unknown_severity_is_rejected(self):
  d=dict(self.report["diagnostics"][0]); d["severity"]="fatal"; self.assertTrue(list(self.diag_validator.iter_errors(d)))
 def test_report_must_pin_exact_input_snapshot(self):
  p=json.loads(json.dumps(self.report)); del p["input_snapshot"]["source_fingerprint"]; self.assertTrue(list(self.report_validator.iter_errors(p)))
 def test_unresolved_face_mapping_remains_blocking(self):
  d=self.report["diagnostics"][0]; self.assertEqual("blocking",d["severity"]); self.assertIn("nesting",d["blocking_actions"])
if __name__=="__main__": unittest.main()
