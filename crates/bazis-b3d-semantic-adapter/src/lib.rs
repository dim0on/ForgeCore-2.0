//! BAZIS BZ85 semantic observation adapter.
//!
//! This layer projects selected viewer-observed object structure from the
//! native reader. It is not a production FDM mapper: source fields remain
//! observations, unknown values remain opaque, and no physical side,
//! coordinate convention, or machining intent is inferred.

use base64::{engine::general_purpose::STANDARD, Engine as _};
use forgecore_bazis_contour_decoder::{decode_contour, ContourSegment};
use forgecore_bazis_native_reader::{Node, NodeValue, Report};
use serde_json::{json, Map, Value};
use sha2::{Digest, Sha256};

pub const ADAPTER_ID: &str = "forgecore.bazis.bz85-semantic-observer";
pub const ADAPTER_VERSION: &str = env!("CARGO_PKG_VERSION");

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn value_json(value: &NodeValue) -> Value {
    match value {
        NodeValue::None => json!({"kind": "none"}),
        NodeValue::Bool(v) => json!({"kind": "bool", "value": v}),
        NodeValue::I8(v) => json!({"kind": "i8", "value": v}),
        NodeValue::I32(v) => json!({"kind": "i32", "value": v}),
        NodeValue::F64(v) if v.is_finite() => json!({"kind": "f64", "value": v}),
        NodeValue::F64(v) => json!({"kind": "f64_non_finite", "raw_bits_hex": format!("{:016x}", v.to_bits())}),
        NodeValue::Text(v) => json!({"kind": "text", "value": v}),
        NodeValue::RawText { lossy, raw_bytes } => json!({
            "kind": "raw_text", "lossy": lossy,
            "raw_bytes_base64": STANDARD.encode(raw_bytes),
            "raw_bytes_sha256": digest(raw_bytes)
        }),
        NodeValue::Blob(bytes) => json!({
            "kind": "blob", "length_bytes": bytes.len(),
            "bytes_base64": STANDARD.encode(bytes), "sha256": digest(bytes)
        }),
        NodeValue::Unknown => json!({"kind": "unknown"}),
    }
}

fn integer_value(value: &NodeValue) -> Option<i64> {
    match value {
        NodeValue::I8(v) => Some(*v as i64),
        NodeValue::I32(v) => Some(*v as i64),
        NodeValue::F64(v) if v.is_finite() && v.fract() == 0.0 && *v >= i64::MIN as f64 && *v <= i64::MAX as f64 => Some(*v as i64),
        _ => None,
    }
}

fn value_summary(value: &NodeValue) -> Value {
    match value {
        NodeValue::Blob(bytes) => json!({"kind": "blob", "length_bytes": bytes.len(), "sha256": digest(bytes)}),
        NodeValue::RawText { lossy, raw_bytes } => json!({
            "kind": "raw_text", "lossy": lossy,
            "raw_bytes_length": raw_bytes.len(), "raw_bytes_sha256": digest(raw_bytes)
        }),
        other => value_json(other),
    }
}

fn transform_observation(node: Option<&Node>, locator: &str) -> Value {
    let Some(node) = node else { return Value::Null };
    let fields = node.children.iter().map(|item| json!({
        "field_name": item.name,
        "typed_value": value_summary(&item.value),
        "section_offset": item.section_offset,
        "child_count": item.children.len()
    })).collect::<Vec<_>>();
    json!({
        "source_locator": locator,
        "source_node_name": node.name,
        "typed_value": value_summary(&node.value),
        "section_offset": node.section_offset,
        "child_fields": fields,
        "semantic_status": "raw_transform_observation_no_coordinate_interpretation"
    })
}

fn collection_observation(parent: &Node, collection_name: &str, parent_locator: &str) -> Value {
    let Some((collection_index, collection)) = parent.children.iter().enumerate()
        .find(|(_, item)| item.name.as_deref() == Some(collection_name)) else {
            return Value::Null;
        };
    let collection_locator = format!("{parent_locator}/children/{collection_index}");
    let entries = collection.children.iter().enumerate().map(|(entry_index, entry)| {
        let entry_locator = format!("{collection_locator}/children/{entry_index}");
        let fields = entry.children.iter().enumerate().map(|(field_index, field)| json!({
            "field_locator": format!("{entry_locator}/children/{field_index}"),
            "field_name": field.name,
            "typed_value": value_summary(&field.value),
            "section_offset": field.section_offset,
            "child_count": field.children.len()
        })).collect::<Vec<_>>();
        json!({
            "entry_locator": entry_locator,
            "source_node_name": entry.name,
            "typed_value": value_summary(&entry.value),
            "section_offset": entry.section_offset,
            "child_count": entry.children.len(),
            "direct_fields": fields
        })
    }).collect::<Vec<_>>();
    json!({
        "collection_locator": collection_locator,
        "source_collection_name": collection.name,
        "entry_count": entries.len(),
        "entries": entries,
        "semantic_status": "raw_collection_observation_no_manufacturing_mapping"
    })
}

fn child<'a>(node: &'a Node, name: &str) -> Option<&'a Node> {
    node.children.iter().find(|item| item.name.as_deref() == Some(name))
}

fn direct_field(node: &Node, name: &str) -> Value {
    child(node, name).map(|item| value_json(&item.value)).unwrap_or(Value::Null)
}

fn direct_field_summaries(node: &Node) -> Map<String, Value> {
    let mut fields = Map::new();
    for item in &node.children {
        let name = item.name.clone().unwrap_or_else(|| "<unnamed>".into());
        let value = json!({
            "typed_value": value_summary(&item.value),
            "section_offset": item.section_offset,
            "child_count": item.children.len()
        });
        match fields.remove(&name) {
            None => { fields.insert(name, value); }
            Some(previous) => {
                let mut values = match previous {
                    Value::Array(values) => values,
                    other => vec![other]
                };
                values.push(value);
                fields.insert(name, Value::Array(values));
            }
        }
    }
    fields
}

fn contour_observation(blob: &[u8]) -> Value {
    match decode_contour(blob) {
        Ok(contour) => {
            let segments = contour.segments.iter().map(|segment| match segment {
                ContourSegment::Line { start, end, source_tag, raw_record } => json!({
                    "kind": "line", "source_tag": source_tag, "start": start, "end": end,
                    "raw_record_sha256": digest(raw_record)
                }),
                ContourSegment::CircularArc { center, start, end, direction_flag, source_tag, raw_record } => json!({
                    "kind": "circular_arc", "source_tag": source_tag, "center": center,
                    "start": start, "end": end, "direction_flag_raw": direction_flag,
                    "raw_record_base64": STANDARD.encode(raw_record), "raw_record_sha256": digest(raw_record)
                }),
                ContourSegment::FullCircle { center, radius_parameter, source_tag, raw_record } => json!({
                    "kind": "full_circle_record", "source_tag": source_tag,
                    "center": center, "radius_parameter_raw": radius_parameter,
                    "raw_record_base64": STANDARD.encode(raw_record), "raw_record_sha256": digest(raw_record)
                }),
            }).collect::<Vec<_>>();
            json!({
                "decode_status": "decoded_observed_record_layout",
                "source_blob_length_bytes": blob.len(),
                "source_blob_sha256": digest(blob),
                "segment_count": segments.len(),
                "segments": segments,
                "limitations": [
                    "No contour joining or loop closure inference is performed.",
                    "No outer/inner loop role, units, plane, coordinate frame, or physical side is inferred.",
                    "Arc direction byte and signed circle radius parameter remain raw source parameters."
                ]
            })
        }
        Err(error) => json!({
            "decode_status": "rejected",
            "source_blob_length_bytes": blob.len(),
            "source_blob_sha256": digest(blob),
            "diagnostic": {"code": error.code, "offset_bytes": error.offset, "message": error.message}
        })
    }
}

fn viewer_type_label(code: i64) -> Option<&'static str> {
    match code {
        1001 => Some("bounding_frame"),
        1002 => Some("layer"),
        1005 => Some("assembly"),
        2001 => Some("body_by_trajectory"),
        2002 => Some("revolved_body"),
        2004 => Some("profile"),
        3001 => Some("fastener_or_hole_instance"),
        4001 | 4004 => Some("hardware"),
        4002 => Some("panel"),
        4006 => Some("cutout_label_observed"),
        9000 => Some("dimension"),
        10000 => Some("polygonal_model"),
        _ => None
    }
}

fn collect_named<'a>(node: &'a Node, name: &str, locator: &str, out: &mut Vec<(&'a Node, String)>) {
    if node.name.as_deref() == Some(name) {
        out.push((node, locator.to_string()));
    }
    for (index, item) in node.children.iter().enumerate() {
        collect_named(item, name, &format!("{locator}/children/{index}"), out);
    }
}

fn flatten_records(node: &Node, locator: &str, parent: Option<&str>, source_branch: &str,
                   furnlist: Option<&Node>, furnlist_locator: Option<&str>, records: &mut Vec<Value>) {
    let type_code = child(node, "Type").and_then(|item| integer_value(&item.value));
    let relationships = if source_branch == "Model" && node.name.as_deref() == Some("Obj") && type_code == Some(3001) {
        child(node, "FastID").and_then(|item| integer_value(&item.value)).and_then(|fast_id| {
            let key = format!("F{fast_id}");
            furnlist.and_then(|list| list.children.iter().position(|item| item.name.as_deref() == Some(&key)))
                .and_then(|index| furnlist_locator.map(|base| vec![json!({
                    "relation_type": "viewer_fast_id_lookup",
                    "target_locator": format!("{base}/children/{index}"),
                    "raw_value": value_summary(&child(node, "FastID").expect("FastID exists").value)
                })]))
        }).unwrap_or_default()
    } else {
        Vec::new()
    };
    records.push(json!({
        "locator": locator,
        "record_type": Value::Null,
        "parent_locator": parent,
        "raw_fields": {
            "node_name": node.name,
            "typed_value": value_json(&node.value),
            "section_offset": node.section_offset,
            "section_offset_basis": "decoded_section_bytes",
            "child_count": node.children.len(),
            "source_branch": source_branch
        },
        "relationships": relationships
    }));
    for (index, item) in node.children.iter().enumerate() {
        let child_branch = if node.name.as_deref() == Some("Document") {
            item.name.as_deref().unwrap_or(source_branch)
        } else {
            source_branch
        };
        flatten_records(item, &format!("{locator}/children/{index}"), Some(locator), child_branch, furnlist, furnlist_locator, records);
    }
}

fn observe_object(node: &Node, locator: &str, furnlist: Option<&Node>, furnlist_locator: Option<&str>) -> Value {
    let type_code = child(node, "Type").and_then(|n| integer_value(&n.value));
    let fast_id = child(node, "FastID").and_then(|n| integer_value(&n.value));
    let fastener_locator = fast_id.and_then(|id| {
        let key = format!("F{id}");
        furnlist.and_then(|list| list.children.iter().position(|item| item.name.as_deref() == Some(&key)))
            .and_then(|index| furnlist_locator.map(|base| format!("{base}/children/{index}")))
    });

    let contour = child(node, "Contour").and_then(|item| match &item.value {
        NodeValue::Blob(bytes) => Some(contour_observation(bytes)),
        _ => None
    });
    let source_collections = json!({
        "Butts": collection_observation(node, "Butts", locator),
        "Plastics": collection_observation(node, "Plastics", locator)
    });

    let raw_fields = direct_field_summaries(node);

    json!({
        "locator": locator,
        "source_node_name": node.name,
        "source_type_code": type_code,
        "viewer_type_interpretation": type_code.and_then(viewer_type_label),
        "viewer_type_interpretation_evidence": "inspected_b3d_viewer_source_not_official_registry",
        "source_id": direct_field(node, "ID"),
        "source_name": direct_field(node, "Name"),
        "source_material": direct_field(node, "Mat"),
        "source_transform": node.children.iter().enumerate()
            .find(|(_, item)| item.name.as_deref() == Some("Trans"))
            .map(|(index, item)| transform_observation(Some(item), &format!("{locator}/children/{index}")))
            .unwrap_or(Value::Null),
        "raw_fields": raw_fields,
        "source_collections": source_collections,
        "contour_observation": contour,
        "fastener_definition_link": if type_code == Some(3001) {
            json!({
                "fast_id": fast_id,
                "target_locator": fastener_locator,
                "resolution_status": if fast_id.is_none() { "missing_fast_id" } else if fastener_locator.is_some() { "resolved_by_viewer_observed_f_key_convention" } else { "unresolved" }
            })
        } else { Value::Null },
        "semantic_status": "source_observation_only"
    })
}

pub fn observe(report: &Report) -> Value {
    let document = &report.document.root;
    let model = child(document, "Model");
    let furnlist = child(document, "FurnList");
    let model_locator = document.children.iter().enumerate()
        .find(|(_, item)| item.name.as_deref() == Some("Model"))
        .map(|(index, _)| format!("document/root/children/{index}"));
    let furnlist_locator = document.children.iter().enumerate()
        .find(|(_, item)| item.name.as_deref() == Some("FurnList"))
        .map(|(index, _)| format!("document/root/children/{index}"));

    let mut object_nodes = Vec::new();
    if let (Some(model_node), Some(locator)) = (model, model_locator.as_deref()) {
        collect_named(model_node, "Obj", locator, &mut object_nodes);
    }
    let mut records = Vec::new();
    flatten_records(&report.header.root, "header/root", None, "Header", None, None, &mut records);
    flatten_records(document, "document/root", None, "Document", furnlist, furnlist_locator.as_deref(), &mut records);
    let objects = object_nodes.iter().map(|(node, locator)| observe_object(node, locator, furnlist, furnlist_locator.as_deref())).collect::<Vec<_>>();

    let furnlist_entries = furnlist.map(|list| list.children.iter().enumerate().map(|(index, item)| {
        let locator = format!("{}/children/{index}", furnlist_locator.as_deref().unwrap_or("document/root/children/unknown"));
        json!({
            "locator": locator,
            "source_key": item.name,
            "child_count": item.children.len(),
            "raw_fields": direct_field_summaries(item),
            "source_collections": {
                "Holes": collection_observation(item, "Holes", &locator)
            },
            "semantic_status": "reusable_definition_source_observation"
        })
    }).collect::<Vec<_>>()).unwrap_or_default();

    let mut type_counts = Map::new();
    for object in &objects {
        if let Some(code) = object.get("source_type_code").and_then(Value::as_i64) {
            let key = code.to_string();
            let count = type_counts.get(&key).and_then(Value::as_u64).unwrap_or(0) + 1;
            type_counts.insert(key, json!(count));
        }
    }
    let resolved_fastener_links = objects.iter().filter(|item| {
        item.get("fastener_definition_link").and_then(|v| v.get("resolution_status")).and_then(Value::as_str)
            == Some("resolved_by_viewer_observed_f_key_convention")
    }).count();

    json!({
        "observation_schema_version": "1.0",
        "adapter_id": ADAPTER_ID,
        "adapter_version": ADAPTER_VERSION,
        "source_sha256": report.source_sha256,
        "data": {
            "format_candidate": report.format_candidate,
            "records": records,
            "document_root": {
                "locator": "document/root",
                "node_name": document.name,
                "immediate_child_names": document.children.iter().map(|n| n.name.clone()).collect::<Vec<_>>()
            },
            "model_object_count": objects.len(),
            "model_type_code_counts": type_counts,
            "model_objects": objects,
            "furnlist_entry_count": furnlist_entries.len(),
            "furnlist_entries": furnlist_entries,
            "resolved_fastener_definition_links": resolved_fastener_links,
            "container_report": {
                "file_bytes": report.file_bytes,
                "marker_offset": report.marker_offset,
                "compressed_document_bytes": report.compressed_document_bytes,
                "decompressed_document_bytes": report.decompressed_document_bytes,
                "header_node_count": report.header.node_count,
                "document_node_count": report.document.node_count,
                "limitations": report.limitations
            },
            "diagnostics": [],
            "semantic_boundary": [
                "Object type labels are viewer-observed interpretations, not a complete official BAZIS type registry.",
                "Fields and relationships are source observations; no physical FaceA/FaceB mapping is inferred.",
                "No transform order, units, axis convention, topology ownership, or machining intent is inferred.",
                "FastID linkage uses the viewer-observed FurnList key convention F{FastID}; it is not asserted as a universal format rule.",
                "Contour records preserve analytic source parameters; no tessellation, loop joining, or manufacturing classification is performed."
            ]
        }
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use forgecore_bazis_native_reader::{Node, NodeValue, Report, Section};
    use std::collections::BTreeMap;

    fn node(name: &str, value: NodeValue, children: Vec<Node>, offset: usize) -> Node {
        Node { name: Some(name.into()), value, children, section_offset: offset }
    }

    fn section(root: Node) -> Section {
        Section { strings: vec![], root, node_count: 1, max_depth: 1, tag_counts: BTreeMap::new() }
    }

    fn report(document: Node) -> Report {
        Report {
            format_candidate: "bazis_bz85_container".into(),
            file_name: "synthetic.b3d".into(),
            file_bytes: 10,
            source_sha256: "a".repeat(64),
            header: section(node("Header", NodeValue::None, vec![], 0)),
            document: section(document),
            compressed_document_bytes: 1,
            decompressed_document_bytes: 1,
            marker_offset: 9,
            limitations: vec![],
        }
    }

    #[test]
    fn locates_model_objects_and_preserves_unmapped_fields() {
        let object = node("Obj", NodeValue::None, vec![
            node("Type", NodeValue::I32(4002), vec![], 10),
            node("ID", NodeValue::I32(77), vec![], 20),
            node("Mystery", NodeValue::Blob(vec![1, 2, 3]), vec![], 30),
        ], 9);
        let model = node("Model", NodeValue::None, vec![object], 8);
        let document = node("Document", NodeValue::None, vec![model], 7);
        let result = observe(&report(document));
        assert_eq!(result["data"]["model_object_count"], 1);
        assert_eq!(result["data"]["model_objects"][0]["source_type_code"], 4002);
        assert_eq!(result["data"]["model_objects"][0]["viewer_type_interpretation"], "panel");
        assert_eq!(result["data"]["model_objects"][0]["raw_fields"]["Mystery"]["typed_value"]["kind"], "blob");
        assert_eq!(result["data"]["model_objects"][0]["semantic_status"], "source_observation_only");
    }

    #[test]
    fn exposes_furnlist_holes_as_raw_collection_observations() {
        let hole = node("Hole", NodeValue::None, vec![
            node("X", NodeValue::F64(10.0), vec![], 30),
            node("Y", NodeValue::F64(20.0), vec![], 31),
            node("Radius", NodeValue::F64(3.0), vec![], 32),
            node("Depth", NodeValue::F64(12.0), vec![], 33),
        ], 29);
        let definition = node("F42", NodeValue::None, vec![
            node("FastID", NodeValue::I32(42), vec![], 20),
            node("Holes", NodeValue::None, vec![hole], 28),
        ], 19);
        let document = node("Document", NodeValue::None, vec![
            node("Model", NodeValue::None, vec![], 8),
            node("FurnList", NodeValue::None, vec![definition], 18),
        ], 7);
        let result = observe(&report(document));
        let entry = &result["data"]["furnlist_entries"][0];
        assert_eq!(entry["raw_fields"]["FastID"]["typed_value"]["value"], 42);
        assert_eq!(entry["source_collections"]["Holes"]["entry_count"], 1);
        assert_eq!(entry["source_collections"]["Holes"]["entries"][0]["direct_fields"][2]["field_name"], "Radius");
    }

    #[test]
    fn integrates_analytic_contour_observation_without_tessellation() {
        let mut contour = 1i32.to_le_bytes().to_vec();
        contour.push(18);
        for value in [5.0f64, 6.0, 7.0, 8.0, 9.0, 10.0] {
            contour.extend_from_slice(&value.to_le_bytes());
        }
        contour.push(1);
        let object = node("Obj", NodeValue::None, vec![
            node("Type", NodeValue::I32(4002), vec![], 10),
            node("Contour", NodeValue::Blob(contour), vec![], 11),
        ], 9);
        let result = observe(&report(node("Document", NodeValue::None,
            vec![node("Model", NodeValue::None, vec![object], 8)], 7)));
        let observation = &result["data"]["model_objects"][0]["contour_observation"];
        assert_eq!(observation["decode_status"], "decoded_observed_record_layout");
        assert_eq!(observation["segment_count"], 1);
        assert_eq!(observation["segments"][0]["kind"], "circular_arc");
        assert_eq!(observation["segments"][0]["direction_flag_raw"], 1);
    }

    #[test]
    fn emits_flat_records_for_mapping_runtime_with_raw_fastid_relationship() {
        let fastener = node("Obj", NodeValue::None, vec![
            node("Type", NodeValue::I32(3001), vec![], 10),
            node("FastID", NodeValue::I32(42), vec![], 11),
        ], 9);
        let model = node("Model", NodeValue::None, vec![fastener], 8);
        let definition = node("F42", NodeValue::None, vec![], 12);
        let furnlist = node("FurnList", NodeValue::None, vec![definition], 13);
        let other_data = node("Data", NodeValue::None, vec![
            node("Type", NodeValue::I32(3001), vec![], 14),
            node("FastID", NodeValue::I32(42), vec![], 15),
        ], 13);
        let other = node("Other", NodeValue::None, vec![other_data], 12);
        let document = node("Document", NodeValue::None, vec![model, furnlist, other], 7);
        let result = observe(&report(document));
        let records = result["data"]["records"].as_array().unwrap();
        let object_record = records.iter().find(|item| item["locator"] == "document/root/children/0/children/0").unwrap();
        assert_eq!(object_record["raw_fields"]["typed_value"]["kind"], "none");
        assert_eq!(records.iter().find(|item| item["locator"] == "document/root/children/0").unwrap()["raw_fields"]["source_branch"], "Model");
        assert_eq!(records.iter().find(|item| item["locator"] == "document/root/children/1").unwrap()["raw_fields"]["source_branch"], "FurnList");
        assert_eq!(object_record["relationships"][0]["relation_type"], "viewer_fast_id_lookup");
        assert_eq!(object_record["relationships"][0]["target_locator"], "document/root/children/1/children/0");
        assert!(records.iter().any(|item| item["locator"] == "document/root/children/0/children/0/children/1"));
        let other_record = records.iter().find(|item| item["locator"] == "document/root/children/2/children/0").unwrap();
        assert_eq!(other_record["relationships"].as_array().unwrap().len(), 0);
    }

    #[test]
    fn resolves_fastener_definition_only_by_observed_key_convention() {
        let fastener = node("Obj", NodeValue::None, vec![
            node("Type", NodeValue::I32(3001), vec![], 10),
            node("FastID", NodeValue::I32(42), vec![], 11),
        ], 9);
        let model = node("Model", NodeValue::None, vec![fastener], 8);
        let definition = node("F42", NodeValue::None, vec![], 12);
        let furnlist = node("FurnList", NodeValue::None, vec![definition], 13);
        let document = node("Document", NodeValue::None, vec![model, furnlist], 7);
        let result = observe(&report(document));
        assert_eq!(result["data"]["resolved_fastener_definition_links"], 1);
        assert_eq!(result["data"]["model_objects"][0]["fastener_definition_link"]["resolution_status"],
                   "resolved_by_viewer_observed_f_key_convention");
    }

    #[test]
    fn exposes_edge_and_face_covering_collections_as_raw_observations() {
        let butt = node("Butt", NodeValue::None, vec![
            node("Mat", NodeValue::Text("Edge material".into()), vec![], 40),
            node("Thick", NodeValue::F64(1.0), vec![], 41),
            node("Elem", NodeValue::I32(2), vec![], 42),
        ], 39);
        let plastic = node("Plastic", NodeValue::None, vec![
            node("Mat", NodeValue::Text("Veneer".into()), vec![], 50),
            node("Thick", NodeValue::F64(0.6), vec![], 51),
        ], 49);
        let object = node("Obj", NodeValue::None, vec![
            node("Type", NodeValue::I32(4002), vec![], 10),
            node("Butts", NodeValue::None, vec![butt], 38),
            node("Plastics", NodeValue::None, vec![plastic], 48),
        ], 9);
        let result = observe(&report(node("Document", NodeValue::None,
            vec![node("Model", NodeValue::None, vec![object], 8)], 7)));
        let item = &result["data"]["model_objects"][0];
        assert_eq!(item["source_collections"]["Butts"]["entry_count"], 1);
        assert_eq!(item["source_collections"]["Butts"]["entries"][0]["direct_fields"][0]["field_name"], "Mat");
        assert_eq!(item["source_collections"]["Plastics"]["entry_count"], 1);
        assert_eq!(item["source_collections"]["Plastics"]["semantic_status"],
                   "raw_collection_observation_no_manufacturing_mapping");
    }

    #[test]
    fn does_not_invent_face_mapping_or_transform_semantics() {
        let object = node("Obj", NodeValue::None, vec![
            node("Type", NodeValue::I32(4002), vec![], 10),
            node("FrontFace", NodeValue::I32(0), vec![], 11),
            node("Trans", NodeValue::Blob(vec![9, 8, 7]), vec![], 12),
        ], 9);
        let result = observe(&report(node("Document", NodeValue::None,
            vec![node("Model", NodeValue::None, vec![object], 8)], 7)));
        let item = &result["data"]["model_objects"][0];
        assert_eq!(item["raw_fields"]["FrontFace"]["typed_value"]["value"], 0);
        assert!(item.get("physical_face_assignment").is_none());
        assert!(item.get("transform_semantics").is_none());
    }
}
