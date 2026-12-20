use base64::{engine::general_purpose::STANDARD, Engine as _};
use forgecore_bazis_native_reader::{parse_file, Node, NodeValue};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::path::PathBuf;

const ADAPTER_ID: &str = "forgecore.bazis.bz85-reader";
const ADAPTER_VERSION: &str = env!("CARGO_PKG_VERSION");

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn encoded_value(value: &NodeValue) -> Value {
    match value {
        NodeValue::None => json!({"kind": "none"}),
        NodeValue::Bool(value) => json!({"kind": "bool", "value": value}),
        NodeValue::I8(value) => json!({"kind": "i8", "value": value}),
        NodeValue::I32(value) => json!({"kind": "i32", "value": value}),
        NodeValue::F64(value) if value.is_finite() => json!({"kind": "f64", "value": value}),
        NodeValue::F64(value) => json!({"kind": "f64_non_finite", "raw_bits_hex": format!("{:016x}", value.to_bits())}),
        NodeValue::Text(value) => json!({"kind": "text", "value": value}),
        NodeValue::RawText { lossy, raw_bytes } => json!({
            "kind": "raw_text",
            "lossy": lossy,
            "raw_bytes_base64": STANDARD.encode(raw_bytes),
            "raw_bytes_sha256": digest(raw_bytes)
        }),
        NodeValue::Blob(bytes) => json!({
            "kind": "blob",
            "length_bytes": bytes.len(),
            "bytes_base64": STANDARD.encode(bytes),
            "sha256": digest(bytes)
        }),
        NodeValue::Unknown => json!({"kind": "unknown"}),
    }
}

fn flatten(node: &Node, locator: &str, parent: Option<&str>, records: &mut Vec<Value>) {
    records.push(json!({
        "locator": locator,
        "record_type": null,
        "parent_locator": parent,
        "raw_fields": {
            "node_name": node.name,
            "typed_value": encoded_value(&node.value),
            "section_offset": node.section_offset,
            "section_offset_basis": "decoded_section_bytes",
            "child_count": node.children.len()
        },
        "relationships": []
    }));
    for (index, child) in node.children.iter().enumerate() {
        let child_locator = format!("{locator}/children/{index}");
        flatten(child, &child_locator, Some(locator), records);
    }
}

fn main() {
    let mut args = std::env::args_os().skip(1);
    let Some(source_arg) = args.next() else {
        eprintln!("usage: bazis-observe <source.b3d|source.fr3d>");
        std::process::exit(2);
    };
    if args.next().is_some() {
        eprintln!("expected exactly one source path");
        std::process::exit(2);
    }
    let source = PathBuf::from(source_arg);
    let bytes = match std::fs::read(&source) {
        Ok(value) => value,
        Err(error) => {
            eprintln!("cannot read source: {error}");
            std::process::exit(2);
        }
    };
    let report = match parse_file(&source) {
        Ok(value) => value,
        Err(error) => {
            eprintln!("BAZIS structural decode rejected: {error}");
            std::process::exit(2);
        }
    };

    let mut records = Vec::new();
    flatten(&report.header.root, "header/root", None, &mut records);
    flatten(&report.document.root, "document/root", None, &mut records);
    let envelope = json!({
        "observation_schema_version": "1.0",
        "adapter_id": ADAPTER_ID,
        "adapter_version": ADAPTER_VERSION,
        "source_sha256": digest(&bytes),
        "data": {
            "records": records,
            "opaque_payloads": [],
            "source_identity": {
                "vendor": "unknown",
                "product": null,
                "build": null,
                "format_revision": null,
                "identity_status": "unresolved"
            },
            "diagnostics": [],
            "container_report": {
                "format_candidate": report.format_candidate,
                "file_bytes": report.file_bytes,
                "marker_offset": report.marker_offset,
                "compressed_document_bytes": report.compressed_document_bytes,
                "decompressed_document_bytes": report.decompressed_document_bytes,
                "header_node_count": report.header.node_count,
                "document_node_count": report.document.node_count,
                "limitations": report.limitations
            }
        }
    });
    println!("{}", serde_json::to_string_pretty(&envelope).expect("JSON serialization failed"));
}
