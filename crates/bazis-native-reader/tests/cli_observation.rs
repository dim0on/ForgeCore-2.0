use flate2::{write::ZlibEncoder, Compression};
use serde_json::Value;
use std::io::Write;
use std::process::Command;

fn node(name_index: u32, child_count: u32, tag: u8, value: &[u8]) -> Vec<u8> {
    let mut out = Vec::new();
    out.extend_from_slice(&name_index.to_le_bytes());
    out.extend_from_slice(&child_count.to_le_bytes());
    out.push(tag);
    out.extend_from_slice(value);
    out
}

fn section(strings: &[&str], root: Vec<u8>) -> Vec<u8> {
    let mut out = Vec::new();
    out.extend_from_slice(&(strings.len() as u32).to_le_bytes());
    for value in strings {
        out.extend_from_slice(&(value.len() as u32).to_le_bytes());
        out.extend_from_slice(value.as_bytes());
    }
    out.extend(root);
    out
}

fn sample_file() -> Vec<u8> {
    let header = section(&["Header"], node(0, 0, 0, &[]));
    let mut root = node(0, 1, 0, &[]);
    root.extend(node(1, 0, 4, &18i32.to_le_bytes()));
    let document = section(&["Document", "Panel"], root);
    let mut encoder = ZlibEncoder::new(Vec::new(), Compression::default());
    encoder.write_all(&document).unwrap();
    let compressed = encoder.finish().unwrap();
    let mut file = b"BZ85".to_vec();
    file.extend_from_slice(&[1, 0, 0, 255, 0]);
    file.extend(header);
    file.extend_from_slice(&[1, 0, 0, 255, 1]);
    file.extend(compressed);
    file
}

#[test]
fn cli_emits_source_bound_observation_envelope() {
    let path = std::env::temp_dir().join(format!("forgecore-bazis-cli-{}.b3d", std::process::id()));
    std::fs::write(&path, sample_file()).unwrap();
    let output = Command::new(env!("CARGO_BIN_EXE_bazis-observe"))
        .arg(&path)
        .output()
        .expect("run bazis-observe");
    let _ = std::fs::remove_file(&path);
    assert!(output.status.success(), "{}", String::from_utf8_lossy(&output.stderr));
    let envelope: Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(envelope["observation_schema_version"], "1.0");
    assert_eq!(envelope["adapter_id"], "forgecore.bazis.bz85-reader");
    assert_eq!(envelope["source_sha256"].as_str().unwrap().len(), 64);
    assert_eq!(envelope["data"]["records"].as_array().unwrap().len(), 3);
    assert_eq!(envelope["data"]["records"][2]["raw_fields"]["typed_value"]["value"], 18);
    assert_eq!(envelope["data"]["container_report"]["format_candidate"], "bazis_bz85_container");
}
