//! Read-only, source-structure decoder for BAZIS B3D/FR3D BZ85 containers.
//!
//! This crate decodes the observed BZ85 section envelope and typed node tree.
//! It deliberately does not map node names or values to manufacturing semantics.

use flate2::read::ZlibDecoder;
use serde::Serialize;
use std::collections::BTreeMap;
use std::io::Read;
use std::path::Path;
use sha2::{Digest, Sha256};

const SIGNATURE: &[u8; 4] = b"BZ85";
const SECTION_MARKER: &[u8; 5] = &[1, 0, 0, 255, 1];
const MAX_FILE_BYTES: usize = 256 * 1024 * 1024;
const MAX_HEADER_BYTES: usize = 64 * 1024 * 1024;
const MAX_DOCUMENT_BYTES: usize = 512 * 1024 * 1024;
const MAX_STRINGS: usize = 1_000_000;
const MAX_STRING_BYTES: usize = 16 * 1024 * 1024;
const MAX_BLOB_BYTES: usize = 128 * 1024 * 1024;
const MAX_NODES: usize = 2_000_000;
const MAX_DEPTH: usize = 256;

#[derive(Clone, Debug, PartialEq, Serialize)]
#[serde(tag = "kind", content = "value", rename_all = "snake_case")]
pub enum NodeValue {
    None,
    Bool(bool),
    I8(i8),
    I32(i32),
    F64(f64),
    Text(String),
    RawText { lossy: String, raw_bytes: Vec<u8> },
    Blob(Vec<u8>),
    Unknown,
}

#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Node {
    pub name: Option<String>,
    pub value: NodeValue,
    pub children: Vec<Node>,
    /// Offset in the decoded section byte stream, not an offset in the source file.
    pub section_offset: usize,
}

#[derive(Clone, Debug, Serialize)]
pub struct Section {
    pub strings: Vec<String>,
    pub root: Node,
    pub node_count: usize,
    pub max_depth: usize,
    pub tag_counts: BTreeMap<u8, usize>,
}

#[derive(Clone, Debug, Serialize)]
pub struct Report {
    pub format_candidate: String,
    pub file_name: String,
    pub file_bytes: usize,
    pub source_sha256: String,
    pub header: Section,
    pub document: Section,
    pub compressed_document_bytes: usize,
    pub decompressed_document_bytes: usize,
    /// Offset of the section marker in the original file.
    pub marker_offset: usize,
    pub limitations: Vec<String>,
}

struct Reader<'a> {
    bytes: &'a [u8],
    pos: usize,
    node_count: usize,
    max_depth: usize,
    tag_counts: BTreeMap<u8, usize>,
}

impl<'a> Reader<'a> {
    fn new(bytes: &'a [u8]) -> Self {
        Self { bytes, pos: 0, node_count: 0, max_depth: 0, tag_counts: BTreeMap::new() }
    }

    fn take(&mut self, len: usize, what: &str) -> Result<&'a [u8], String> {
        let end = self.pos.checked_add(len)
            .ok_or_else(|| format!("Integer overflow while reading {what}"))?;
        if end > self.bytes.len() {
            return Err(format!("Truncated section while reading {what} at offset {}", self.pos));
        }
        let out = &self.bytes[self.pos..end];
        self.pos = end;
        Ok(out)
    }

    fn u8(&mut self, what: &str) -> Result<u8, String> {
        Ok(self.take(1, what)?[0])
    }

    fn u32(&mut self, what: &str) -> Result<u32, String> {
        let b = self.take(4, what)?;
        Ok(u32::from_le_bytes([b[0], b[1], b[2], b[3]]))
    }

    fn i32(&mut self, what: &str) -> Result<i32, String> {
        let b = self.take(4, what)?;
        Ok(i32::from_le_bytes([b[0], b[1], b[2], b[3]]))
    }

    fn f64(&mut self, what: &str) -> Result<f64, String> {
        let b = self.take(8, what)?;
        Ok(f64::from_le_bytes([b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7]]))
    }

    fn read_node(&mut self, strings: &[String], depth: usize) -> Result<Node, String> {
        if depth > MAX_DEPTH {
            return Err(format!("Maximum node depth {MAX_DEPTH} exceeded"));
        }
        self.node_count += 1;
        if self.node_count > MAX_NODES {
            return Err(format!("Maximum node count {MAX_NODES} exceeded"));
        }
        self.max_depth = self.max_depth.max(depth);
        let section_offset = self.pos;
        let name_index = self.u32("node name index")?;
        let child_count = self.u32("child count")? as usize;
        if child_count > MAX_NODES {
            return Err("Invalid child count".into());
        }
        let tag = self.u8("value tag")?;
        *self.tag_counts.entry(tag).or_insert(0) += 1;
        let name = if name_index == u32::MAX {
            None
        } else {
            Some(strings.get(name_index as usize)
                .ok_or_else(|| format!("Name index {name_index} outside string table at {section_offset}"))?
                .clone())
        };

        let value = match tag {
            0 => NodeValue::None,
            1 | 2 | 8 => NodeValue::Bool(tag == 2),
            3 => NodeValue::I8(self.u8("i8 value")? as i8),
            4 => NodeValue::I32(self.i32("i32 value")?),
            5 | 9 => NodeValue::F64(self.f64("f64 value")?),
            6 => {
                let units = self.u32("UTF-16 code unit count")? as usize;
                let byte_len = units.checked_mul(2).ok_or("UTF-16 byte length overflow")?;
                if byte_len > MAX_STRING_BYTES {
                    return Err("UTF-16 string exceeds configured limit".into());
                }
                let raw = self.take(byte_len, "UTF-16 string")?.to_vec();
                let words = raw.chunks_exact(2)
                    .map(|pair| u16::from_le_bytes([pair[0], pair[1]]))
                    .collect::<Vec<_>>();
                let lossy = String::from_utf16_lossy(&words);
                if raw.starts_with(SECTION_MARKER) || String::from_utf16(&words).is_err() {
                    NodeValue::RawText { lossy, raw_bytes: raw }
                } else {
                    NodeValue::Text(lossy)
                }
            }
            7 => {
                let len = self.u32("blob length")? as usize;
                if len > MAX_BLOB_BYTES {
                    return Err("Blob exceeds configured limit".into());
                }
                NodeValue::Blob(self.take(len, "blob bytes")?.to_vec())
            }
            other => return Err(format!("Unknown value tag {other} at offset {section_offset}")),
        };

        let mut children = Vec::with_capacity(child_count.min(100_000));
        for _ in 0..child_count {
            children.push(self.read_node(strings, depth + 1)?);
        }
        Ok(Node { name, value, children, section_offset })
    }
}

pub fn parse_section(bytes: &[u8], section_name: &str) -> Result<Section, String> {
    if bytes.len() > MAX_DOCUMENT_BYTES {
        return Err(format!("Section {section_name} exceeds configured size limit"));
    }
    let mut reader = Reader::new(bytes);
    let count = reader.u32("string table count")? as usize;
    if count > MAX_STRINGS {
        return Err("String table count exceeds configured limit".into());
    }
    let mut strings = Vec::with_capacity(count.min(100_000));
    let mut total_string_bytes = 0usize;
    for _ in 0..count {
        let len = reader.u32("string byte length")? as usize;
        if len > MAX_STRING_BYTES {
            return Err("String table entry exceeds configured limit".into());
        }
        total_string_bytes = total_string_bytes.checked_add(len).ok_or("String table size overflow")?;
        if total_string_bytes > MAX_HEADER_BYTES {
            return Err("String table exceeds aggregate size limit".into());
        }
        let raw = reader.take(len, "string table entry")?;
        strings.push(raw.iter().map(|byte| char::from(*byte)).collect());
    }
    let root = reader.read_node(&strings, 0)?;
    if bytes[reader.pos..].iter().any(|byte| *byte != 0) {
        return Err(format!("Non-zero trailing bytes after {section_name} root at {}", reader.pos));
    }
    Ok(Section {
        strings,
        root,
        node_count: reader.node_count,
        max_depth: reader.max_depth,
        tag_counts: reader.tag_counts,
    })
}

fn decompress_document(compressed: &[u8]) -> Result<Vec<u8>, String> {
    let mut decoder = ZlibDecoder::new(compressed);
    let mut limited = (&mut decoder).take((MAX_DOCUMENT_BYTES + 1) as u64);
    let mut output = Vec::new();
    limited.read_to_end(&mut output).map_err(|error| format!("ZLIB decompression failed: {error}"))?;
    drop(limited);
    if output.len() > MAX_DOCUMENT_BYTES {
        return Err("Decompressed Document exceeds configured size limit".into());
    }
    if decoder.total_in() as usize != compressed.len() {
        return Err("Trailing bytes after ZLIB Document stream".into());
    }
    Ok(output)
}

pub fn decode_embedded_section(raw: &[u8], section_name: &str) -> Result<Section, String> {
    if !raw.starts_with(SECTION_MARKER) {
        return Err(format!("Embedded section {section_name} has an invalid marker"));
    }
    if raw.len() <= SECTION_MARKER.len() {
        return Err(format!("Embedded section {section_name} has no ZLIB stream"));
    }
    let decompressed = decompress_document(&raw[SECTION_MARKER.len()..])?;
    parse_section(&decompressed, section_name)
}

pub fn parse_bytes(bytes: &[u8], file_name: impl Into<String>) -> Result<Report, String> {
    if bytes.len() > MAX_FILE_BYTES {
        return Err("File exceeds configured size limit".into());
    }
    if bytes.len() < 14 || bytes.get(..4) != Some(SIGNATURE.as_slice()) {
        return Err("BZ85 signature not found".into());
    }
    if bytes.get(4..8) != Some(&[1, 0, 0, 255][..]) || bytes.get(8) != Some(&0) {
        return Err("Unsupported BZ85 header variant".into());
    }
    let marker_offset = bytes[9..].windows(SECTION_MARKER.len())
        .position(|window| window == SECTION_MARKER)
        .map(|position| position + 9)
        .ok_or("Header/Document section marker not found")?;
    if marker_offset <= 9 || marker_offset + SECTION_MARKER.len() >= bytes.len() {
        return Err("Invalid BZ85 section boundaries".into());
    }
    let header_bytes = &bytes[9..marker_offset];
    if header_bytes.len() > MAX_HEADER_BYTES {
        return Err("Header section exceeds configured size limit".into());
    }
    let header = parse_section(header_bytes, "Header")?;
    let compressed = &bytes[marker_offset + SECTION_MARKER.len()..];
    let document_bytes = decompress_document(compressed)?;
    let document = parse_section(&document_bytes, "Document")?;
    Ok(Report {
        format_candidate: "bazis_bz85_container".into(),
        file_name: file_name.into(),
        file_bytes: bytes.len(),
        source_sha256: format!("{:x}", Sha256::digest(bytes)),
        header,
        document,
        compressed_document_bytes: compressed.len(),
        decompressed_document_bytes: document_bytes.len(),
        marker_offset,
        limitations: vec![
            "The decoder recognizes an observed BZ85 container layout; it does not identify an exact BAZIS build.".into(),
            "Node names and values are decoded as source structure only; no FDM or manufacturing semantics are assigned.".into(),
            "Node section offsets refer to decoded section byte streams, not original file byte offsets.".into(),
            "Unknown or opaque node payloads are preserved as raw typed values.".into(),
        ],
    })
}

pub fn parse_file(path: &Path) -> Result<Report, String> {
    let link_meta = std::fs::symlink_metadata(path).map_err(|error| format!("Cannot inspect source: {error}"))?;
    if link_meta.file_type().is_symlink() {
        return Err("Symbolic link source paths are not accepted".into());
    }
    if !link_meta.is_file() {
        return Err("Source path is not a regular file".into());
    }
    if link_meta.len() > MAX_FILE_BYTES as u64 {
        return Err("File exceeds configured size limit".into());
    }
    let bytes = std::fs::read(path).map_err(|error| format!("Cannot read source: {error}"))?;
    if bytes.len() as u64 != link_meta.len() {
        return Err("Source size changed while reading".into());
    }
    parse_bytes(&bytes, path.file_name().and_then(|name| name.to_str()).unwrap_or("BAZIS"))
}

#[cfg(test)]
mod tests {
    use super::*;
    use flate2::{write::ZlibEncoder, Compression};
    use std::io::Write;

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
        for item in strings {
            out.extend_from_slice(&(item.len() as u32).to_le_bytes());
            out.extend_from_slice(item.as_bytes());
        }
        out.extend(root);
        out
    }

    fn sample_file() -> Vec<u8> {
        let header = section(&["Header"], node(0, 0, 0, &[]));
        let document = section(&["Document", "Panel"], {
            let mut root = node(0, 1, 0, &[]);
            root.extend(node(1, 0, 4, &18i32.to_le_bytes()));
            root
        });
        let mut encoder = ZlibEncoder::new(Vec::new(), Compression::default());
        encoder.write_all(&document).unwrap();
        let compressed = encoder.finish().unwrap();
        let mut file = b"BZ85".to_vec();
        file.extend_from_slice(&[1, 0, 0, 255, 0]);
        file.extend(header);
        file.extend_from_slice(SECTION_MARKER);
        file.extend(compressed);
        file
    }

    #[test]
    fn parses_observed_bz85_container_and_tree() {
        let report = parse_bytes(&sample_file(), "fixture.b3d").unwrap();
        assert_eq!(report.format_candidate, "bazis_bz85_container");
        assert_eq!(report.source_sha256.len(), 64);
        assert_eq!(report.header.node_count, 1);
        assert_eq!(report.document.node_count, 2);
        assert_eq!(report.document.root.children[0].name.as_deref(), Some("Panel"));
        assert_eq!(report.document.root.children[0].value, NodeValue::I32(18));
    }

    #[test]
    fn rejects_wrong_signature() {
        assert!(parse_bytes(b"not-bazis-container", "bad.b3d").unwrap_err().contains("signature"));
    }

    #[test]
    fn rejects_wrong_header_variant() {
        let mut bytes = sample_file();
        bytes[4] = 9;
        assert!(parse_bytes(&bytes, "bad.b3d").unwrap_err().contains("header variant"));
    }

    #[test]
    fn rejects_missing_section_marker() {
        let mut bytes = sample_file();
        bytes[9..].fill(0);
        assert!(parse_bytes(&bytes, "bad.b3d").unwrap_err().contains("marker"));
    }

    #[test]
    fn rejects_truncated_node() {
        let raw = section(&["Root"], vec![0, 0, 0]);
        assert!(parse_section(&raw, "test").unwrap_err().contains("Truncated"));
    }

    #[test]
    fn rejects_unknown_value_tag() {
        let raw = section(&["Root"], node(0, 0, 42, &[]));
        assert!(parse_section(&raw, "test").unwrap_err().contains("Unknown value tag"));
    }

    #[test]
    fn matches_viewer_boolean_tag_mapping() {
        for (tag, expected) in [(1, false), (2, true), (8, false)] {
            let raw = section(&["Bool"], node(0, 0, tag, &[]));
            let parsed = parse_section(&raw, "boolean").unwrap();
            assert_eq!(parsed.root.value, NodeValue::Bool(expected), "tag {tag}");
        }
    }

    #[test]
    fn preserves_blob_bytes() {
        let blob = vec![0, 1, 2, 255];
        let raw = section(&["Blob"], node(0, 0, 7, &[4, 0, 0, 0, 0, 1, 2, 255]));
        let parsed = parse_section(&raw, "test").unwrap();
        assert_eq!(parsed.root.value, NodeValue::Blob(blob));
    }

    #[test]
    fn preserves_invalid_utf16_as_raw_text() {
        let raw = section(&["Raw"], node(0, 0, 6, &[1, 0, 0, 0, 0x00, 0xD8]));
        let parsed = parse_section(&raw, "test").unwrap();
        match parsed.root.value {
            NodeValue::RawText { raw_bytes, .. } => assert_eq!(raw_bytes, vec![0x00, 0xD8]),
            other => panic!("Expected raw UTF-16, got {other:?}"),
        }
    }

    #[test]
    fn rejects_name_index_outside_table() {
        let raw = section(&["Root"], node(7, 0, 0, &[]));
        assert!(parse_section(&raw, "test").unwrap_err().contains("outside string table"));
    }

    #[test]
    fn rejects_trailing_nonzero_section_bytes() {
        let mut raw = section(&["Root"], node(0, 0, 0, &[]));
        raw.push(1);
        assert!(parse_section(&raw, "test").unwrap_err().contains("trailing bytes"));
    }

    #[test]
    fn rejects_trailing_bytes_after_zlib_stream() {
        let mut bytes = sample_file();
        bytes.push(0x7f);
        assert!(parse_bytes(&bytes, "trailing.b3d").unwrap_err().contains("Trailing bytes after ZLIB"));
    }

    #[test]
    fn decodes_embedded_section() {
        let inner = section(&["Embedded"], node(0, 0, 0, &[]));
        let mut encoder = ZlibEncoder::new(Vec::new(), Compression::default());
        encoder.write_all(&inner).unwrap();
        let compressed = encoder.finish().unwrap();
        let mut raw = SECTION_MARKER.to_vec();
        raw.extend(compressed);
        assert_eq!(decode_embedded_section(&raw, "embedded").unwrap().root.name.as_deref(), Some("Embedded"));
    }
}
