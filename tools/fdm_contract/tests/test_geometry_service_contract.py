"""Tests for the provider-neutral geometry service contract."""
import json, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from geometry_service import ResourceReference, ScriptedGeometryService
FIXTURE=ROOT/"verification"/"fixtures"/"cgm-panel-2d"/"valid-region-with-hole.json"
class GeometryServiceContractTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.descriptor=json.loads(FIXTURE.read_text(encoding="utf-8"))
  cls.reference=ResourceReference("cgm:door-01-nesting","geomrev:12","sha256:synthetic-region-payload")
 def test_resolves_exact_revision_and_fingerprint(self):
  service=ScriptedGeometryService({("cgm:door-01-nesting","geomrev:12"):self.descriptor})
  result=service.resolve_planar_region(self.reference)
  self.assertEqual("success_exact",result.outcome); self.assertFalse(service.production_capable)
 def test_missing_revision_is_indeterminate(self):
  service=ScriptedGeometryService()
  self.assertEqual("indeterminate",service.resolve_planar_region(self.reference).outcome)
 def test_fingerprint_mismatch_fails_closed(self):
  service=ScriptedGeometryService({("cgm:door-01-nesting","geomrev:12"):self.descriptor})
  bad=ResourceReference(self.reference.resource_id,self.reference.revision,"sha256:wrong")
  self.assertIn("CGM_RESOURCE_FINGERPRINT_MISMATCH",service.resolve_planar_region(bad).diagnostics)
 def test_validation_requires_exact_tolerance_match(self):
  key=("cgm:door-01-nesting","geomrev:12")
  report={"state":"valid","checked_tolerance":{"value":0.01,"unit":"mm","dimension":"length"}}
  service=ScriptedGeometryService(validation_reports={key:report})
  result=service.validate_planar_region(self.descriptor,{"value":0.01,"unit":"mm","dimension":"length"})
  self.assertEqual("success_exact",result.outcome)
  mismatch=service.validate_planar_region(self.descriptor,{"value":0.1,"unit":"mm","dimension":"length"})
  self.assertEqual("indeterminate",mismatch.outcome)
 def test_missing_geometric_evidence_is_not_assumed_valid(self):
  service=ScriptedGeometryService()
  self.assertEqual("indeterminate",service.validate_planar_region(self.descriptor,{"value":0.01,"unit":"mm","dimension":"length"}).outcome)
 def test_approximation_assessment_is_explicit_and_fail_closed(self):
  key=("cgm:door-01-nesting","geomrev:12")
  margin={"value":0.05,"unit":"mm","dimension":"length"}
  service=ScriptedGeometryService(error_assessments={key:{"state":"exceeds-margin","decision_margin":margin}})
  self.assertEqual("invalid_input",service.assess_error_bound(self.descriptor,margin).outcome)
if __name__=="__main__": unittest.main()
