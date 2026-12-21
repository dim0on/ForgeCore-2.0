import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loader import ProfileError, SourceIdentity
from runtime import execute_profile

def profile():
    return {"profile_status": "active", "profile_id": "bazis.test.native", "profile_revision": "1.0.0",
        "source": {"vendor": "BAZIS", "product": "Furniture", "build": "2026.1",
            "path": "native_b3d", "format_revision": "B3D-1", "api_revision": None, "exporter_revision": None},
        "adapter": {"id": "test.reader", "version": "1.2.0"},
        "fixture_set": {"fixture_ids": ["BZ-F01"]},
        "evidence_manifest": [{"evidence_id": "EV-1", "kind": "fixture_run", "reference": "BZ-F01", "summary": "controlled test evidence"}],
        "rules": [{"rule_id": "PANEL.TYPE", "source_namespace": "bazis.b3d",
            "source_locator": {"kind": "record_path", "path": "document/root/children/0"},
            "source_type": "i32", "source_value_match": {"kind": "i32", "value": 4002},
            "target_field": "part.kind", "transform": {"kind": "enum_map", "parameters": {"4002": "panel"}},
            "evidence_status": "verified", "evidence_refs": ["EV-1"], "supported_builds": ["2026.1"]}]}

def observation(value=4002, adapter="test.reader", version="1.2.0"):
    return {"observation_schema_version": "1.0", "adapter_id": adapter, "adapter_version": version,
        "source_sha256": "a" * 64, "data": {"records": [{"locator": "document/root/children/0",
        "raw_fields": {"typed_value": {"kind": "i32", "value": value}}, "relationships": []}]}}

def relation_profile(cardinality="many"):
    p = profile()
    p["rules"][0]["transform"] = {"kind": "relation",
        "parameters": {"relation_type": "panel_child", "cardinality": cardinality}}
    p["rules"][0]["target_field"] = "part.children"
    return p

def relation_observation(targets=("document/root/children/1",)):
    source = {"locator": "document/root/children/0",
        "raw_fields": {"typed_value": {"kind": "i32", "value": 4002}},
        "relationships": [{"relation_type": "panel_child", "target_locator": target, "raw_value": 1}
                          for target in targets]}
    children = [{"locator": target, "raw_fields": {"typed_value": {"kind": "i32", "value": 7}},
                 "relationships": []} for target in targets]
    return {"observation_schema_version": "1.0", "adapter_id": "test.reader",
        "adapter_version": "1.2.0", "source_sha256": "a" * 64,
        "data": {"records": [source, *children]}}

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.identity = SourceIdentity("BAZIS", "Furniture", "2026.1", "native_b3d", "B3D-1")
    def test_verified_rule_promotes_with_provenance(self):
        result = execute_profile(profile(), self.identity, observation(), "a" * 64)
        field = result["records"][0]["fields"]["part.kind"]
        self.assertEqual(field["value"], "panel")
        self.assertEqual(field["rule_id"], "PANEL.TYPE")
    def test_nonmatching_value_does_not_promote(self):
        self.assertEqual(execute_profile(profile(), self.identity, observation(4003))["mapping_status"],
                         "no_semantics_promoted")
    def test_adapter_mismatch_rejected(self):
        with self.assertRaises(ProfileError) as ctx:
            execute_profile(profile(), self.identity, observation(adapter="other"))
        self.assertEqual(ctx.exception.code, "runtime_adapter_mismatch")
    def test_source_hash_mismatch_rejected(self):
        with self.assertRaises(ProfileError) as ctx:
            execute_profile(profile(), self.identity, observation(), "b" * 64)
        self.assertEqual(ctx.exception.code, "runtime_source_hash_mismatch")
    def test_wrong_build_rejected(self):
        identity = SourceIdentity("BAZIS", "Furniture", "2026.2", "native_b3d", "B3D-1")
        with self.assertRaises(ProfileError) as ctx:
            execute_profile(profile(), identity, observation())
        self.assertEqual(ctx.exception.code, "no_exact_active_profile")
    def test_nonverified_rule_never_promotes(self):
        p = profile()
        p["rules"][0]["evidence_status"] = "observed"
        p["rules"][0]["transform"] = {"kind": "preserve_raw"}
        verified = dict(p["rules"][0])
        verified.update({"rule_id": "OTHER.VERIFIED", "source_locator": {"kind": "record_path", "path": "not-present"},
                         "source_value_match": {"kind": "i32", "value": 9}, "target_field": "part.other",
                         "transform": {"kind": "enum_map", "parameters": {"9": "other"}},
                         "evidence_status": "verified"})
        p["rules"].append(verified)
        result = execute_profile(p, self.identity, observation())
        self.assertEqual(result["mapping_status"], "no_semantics_promoted")
        self.assertEqual(result["diagnostics"][0]["code"], "rule_not_verified")
    def test_explicit_relationship_resolves_existing_target_with_provenance(self):
        result = execute_profile(relation_profile(), self.identity, relation_observation())
        edge = result["records"][0]["relationships"]["part.children"][0]
        self.assertEqual(edge["target_locator"], "document/root/children/1")
        self.assertEqual(edge["relation_type"], "panel_child")
        self.assertEqual(edge["source_observation_index"], 0)
        self.assertEqual(edge["rule_id"], "PANEL.TYPE")

    def test_relationship_source_order_is_preserved(self):
        obs = relation_observation(("document/root/children/1", "document/root/children/2"))
        obs["data"]["records"][0]["relationships"].insert(0, {
            "relation_type": "unmapped_edge",
            "target_locator": "document/root/children/1",
            "raw_value": 99
        })
        result = execute_profile(relation_profile(), self.identity, obs)
        edges = result["records"][0]["relationships"]["part.children"]
        self.assertEqual([edge["source_observation_index"] for edge in edges], [1, 2])
        self.assertEqual([edge["target_locator"] for edge in edges],
                         ["document/root/children/1", "document/root/children/2"])

    def test_relationship_dangling_target_rejected(self):
        obs = relation_observation()
        obs["data"]["records"] = obs["data"]["records"][:1]
        with self.assertRaises(ProfileError) as ctx:
            execute_profile(relation_profile(), self.identity, obs)
        self.assertEqual(ctx.exception.code, "runtime_relation_target_missing")

    def test_one_cardinality_rejects_multiple_targets(self):
        obs = relation_observation(("document/root/children/1", "document/root/children/2"))
        with self.assertRaises(ProfileError) as ctx:
            execute_profile(relation_profile("one"), self.identity, obs)
        self.assertEqual(ctx.exception.code, "runtime_relation_cardinality_conflict")

    def test_unknown_relation_type_is_not_guessed(self):
        obs = relation_observation()
        obs["data"]["records"][0]["relationships"][0]["relation_type"] = "unmapped_edge"
        result = execute_profile(relation_profile(), self.identity, obs)
        self.assertEqual(result["records"][0]["relationships"], {"part.children": []})

    def test_malformed_relationship_observation_rejected(self):
        obs = relation_observation()
        del obs["data"]["records"][0]["relationships"][0]["raw_value"]
        with self.assertRaises(ProfileError) as ctx:
            execute_profile(relation_profile(), self.identity, obs)
        self.assertEqual(ctx.exception.code, "runtime_relationship_record_invalid")

    def test_conflicting_target_rules_fail_closed(self):
        p = profile()
        rule = dict(p["rules"][0])
        rule["rule_id"], rule["transform"] = "PANEL.TYPE.CONFLICT", {"kind": "enum_map", "parameters": {"4002": "door"}}
        p["rules"].append(rule)
        with self.assertRaises(ProfileError) as ctx:
            execute_profile(p, self.identity, observation())
        self.assertEqual(ctx.exception.code, "conflicting_rules")

if __name__ == "__main__":
    unittest.main()
