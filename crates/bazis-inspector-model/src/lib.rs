//! UI-independent presentation model for BAZIS source observations.
//! This is a navigation layer, not a manufacturing-semantic interpreter.

use serde::Deserialize;
use serde_json::Value;
use std::collections::HashMap;
use std::fmt;

pub const MAX_PAGE_SIZE: usize = 500;
pub const MAX_RECORDS: usize = 1_000_000;
pub const EXPECTED_ADAPTER_ID: &str = "forgecore.bazis.bz85-semantic-observer";

#[derive(Debug)]
pub enum InspectorError {
    Json(String),
    UnsupportedSchema(String),
    UnsupportedAdapter(String),
    InvalidSourceHash,
    TooManyRecords(usize),
    DuplicateLocator(String),
    DanglingParent { locator: String, parent: String },
    DanglingRelationship { locator: String, target: String },
    ParentCycle(String),
    ChildCountMismatch { locator: String, declared: usize, actual: usize },
    UnknownLocator(String),
    InvalidPageSize(usize),
    PageOffsetOverflow,
}

impl fmt::Display for InspectorError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Json(message) => write!(f, "invalid observation JSON: {message}"),
            Self::UnsupportedSchema(value) => write!(f, "unsupported observation schema version: {value}"),
            Self::UnsupportedAdapter(value) => write!(f, "unsupported observation adapter: {value}"),
            Self::InvalidSourceHash => write!(f, "source_sha256 must be 64 lowercase hexadecimal characters"),
            Self::TooManyRecords(count) => write!(f, "record count {count} exceeds safety limit {MAX_RECORDS}"),
            Self::DuplicateLocator(locator) => write!(f, "duplicate source locator: {locator}"),
            Self::DanglingParent { locator, parent } => write!(f, "{locator} references missing parent {parent}"),
            Self::DanglingRelationship { locator, target } => write!(f, "{locator} references missing relationship target {target}"),
            Self::ParentCycle(locator) => write!(f, "parent cycle detected at {locator}"),
            Self::ChildCountMismatch { locator, declared, actual } => write!(f, "{locator} declares {declared} children but has {actual}"),
            Self::UnknownLocator(locator) => write!(f, "unknown source locator: {locator}"),
            Self::InvalidPageSize(size) => write!(f, "page size must be between 1 and {MAX_PAGE_SIZE}, got {size}"),
            Self::PageOffsetOverflow => write!(f, "page offset overflow"),
        }
    }
}
impl std::error::Error for InspectorError {}

#[derive(Debug, Deserialize)]
struct Envelope {
    observation_schema_version: String,
    adapter_id: String,
    adapter_version: String,
    source_sha256: String,
    data: ObservationData,
}
#[derive(Debug, Deserialize)]
struct ObservationData {
    records: Vec<SourceRecord>,
    #[serde(default)]
    diagnostics: Vec<Value>,
    #[serde(default)]
    model_object_count: usize,
    #[serde(default)]
    furnlist_entry_count: usize,
}
#[derive(Debug, Deserialize)]
struct SourceRecord {
    locator: String,
    parent_locator: Option<String>,
    raw_fields: RawFields,
    #[serde(default)]
    relationships: Vec<Relationship>,
}
#[derive(Debug, Deserialize)]
struct RawFields {
    node_name: Option<String>,
    typed_value: Value,
    section_offset: u64,
    child_count: usize,
    source_branch: String,
}
#[derive(Debug, Deserialize)]
struct Relationship {
    target_locator: String,
}

#[derive(Debug, Clone, PartialEq)]
pub struct ValueSummary {
    pub kind: String,
    pub display_value: Option<String>,
    pub length_bytes: Option<u64>,
    pub sha256: Option<String>,
    pub truncated: bool,
}
#[derive(Debug, Clone, PartialEq)]
pub struct RecordSummary {
    pub locator: String,
    pub parent_locator: Option<String>,
    pub node_name: Option<String>,
    pub source_branch: String,
    pub section_offset: u64,
    pub child_count: usize,
    pub relationship_count: usize,
    pub value: ValueSummary,
}
#[derive(Debug, Clone, PartialEq)]
pub struct DocumentSummary {
    pub adapter_id: String,
    pub adapter_version: String,
    pub source_sha256: String,
    pub record_count: usize,
    pub root_count: usize,
    pub model_object_count: usize,
    pub furnlist_entry_count: usize,
    pub diagnostic_count: usize,
}

pub struct InspectorDocument {
    envelope: Envelope,
    index_by_locator: HashMap<String, usize>,
    child_indices: Vec<Vec<usize>>,
    root_indices: Vec<usize>,
}

impl InspectorDocument {
    pub fn from_json_str(input: &str) -> Result<Self, InspectorError> {
        let envelope: Envelope = serde_json::from_str(input)
            .map_err(|error| InspectorError::Json(error.to_string()))?;
        Self::from_envelope(envelope)
    }

    fn from_envelope(envelope: Envelope) -> Result<Self, InspectorError> {
        if envelope.observation_schema_version != "1.0" {
            return Err(InspectorError::UnsupportedSchema(envelope.observation_schema_version));
        }
        if envelope.adapter_id != EXPECTED_ADAPTER_ID {
            return Err(InspectorError::UnsupportedAdapter(envelope.adapter_id));
        }
        if envelope.source_sha256.len() != 64
            || !envelope.source_sha256.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        {
            return Err(InspectorError::InvalidSourceHash);
        }

        let records = &envelope.data.records;
        if records.len() > MAX_RECORDS {
            return Err(InspectorError::TooManyRecords(records.len()));
        }
        let mut index_by_locator = HashMap::with_capacity(records.len());
        for (index, record) in records.iter().enumerate() {
            if index_by_locator.insert(record.locator.clone(), index).is_some() {
                return Err(InspectorError::DuplicateLocator(record.locator.clone()));
            }
        }

        let mut parent_indices = vec![None; records.len()];
        let mut child_indices = vec![Vec::new(); records.len()];
        let mut root_indices = Vec::new();
        for (index, record) in records.iter().enumerate() {
            match &record.parent_locator {
                Some(parent) => {
                    let Some(&parent_index) = index_by_locator.get(parent) else {
                        return Err(InspectorError::DanglingParent {
                            locator: record.locator.clone(), parent: parent.clone()
                        });
                    };
                    parent_indices[index] = Some(parent_index);
                    child_indices[parent_index].push(index);
                }
                None => root_indices.push(index),
            }
            for relation in &record.relationships {
                if !index_by_locator.contains_key(&relation.target_locator) {
                    return Err(InspectorError::DanglingRelationship {
                        locator: record.locator.clone(), target: relation.target_locator.clone()
                    });
                }
            }
        }

        for (index, record) in records.iter().enumerate() {
            let actual = child_indices[index].len();
            if actual != record.raw_fields.child_count {
                return Err(InspectorError::ChildCountMismatch {
                    locator: record.locator.clone(),
                    declared: record.raw_fields.child_count,
                    actual,
                });
            }
        }

        // Iterative parent-chain coloring avoids recursion on deep/untrusted trees.
        let mut state = vec![0u8; records.len()];
        for start in 0..records.len() {
            if state[start] == 2 { continue; }
            let mut path = Vec::new();
            let mut current = Some(start);
            while let Some(index) = current {
                if state[index] == 1 {
                    return Err(InspectorError::ParentCycle(records[index].locator.clone()));
                }
                if state[index] == 2 { break; }
                state[index] = 1;
                path.push(index);
                current = parent_indices[index];
            }
            for index in path { state[index] = 2; }
        }

        Ok(Self { envelope, index_by_locator, child_indices, root_indices })
    }

    pub fn summary(&self) -> DocumentSummary {
        DocumentSummary {
            adapter_id: self.envelope.adapter_id.clone(),
            adapter_version: self.envelope.adapter_version.clone(),
            source_sha256: self.envelope.source_sha256.clone(),
            record_count: self.envelope.data.records.len(),
            root_count: self.root_indices.len(),
            model_object_count: self.envelope.data.model_object_count,
            furnlist_entry_count: self.envelope.data.furnlist_entry_count,
            diagnostic_count: self.envelope.data.diagnostics.len(),
        }
    }

    pub fn roots_page(&self, offset: usize, limit: usize) -> Result<Vec<RecordSummary>, InspectorError> {
        self.page_from_indices(&self.root_indices, offset, limit)
    }

    pub fn children_page(&self, locator: &str, offset: usize, limit: usize) -> Result<Vec<RecordSummary>, InspectorError> {
        let index = self.index(locator)?;
        self.page_from_indices(&self.child_indices[index], offset, limit)
    }

    pub fn record_summary(&self, locator: &str) -> Result<RecordSummary, InspectorError> {
        let index = self.index(locator)?;
        Ok(self.summarize(index))
    }

    /// Returns the original typed value only on explicit request. Blob values
    /// may contain large base64 payloads; ordinary tree views should use summaries.
    pub fn raw_typed_value(&self, locator: &str) -> Result<&Value, InspectorError> {
        let index = self.index(locator)?;
        Ok(&self.envelope.data.records[index].raw_fields.typed_value)
    }

    fn index(&self, locator: &str) -> Result<usize, InspectorError> {
        self.index_by_locator.get(locator).copied()
            .ok_or_else(|| InspectorError::UnknownLocator(locator.to_string()))
    }

    fn page_from_indices(&self, indices: &[usize], offset: usize, limit: usize) -> Result<Vec<RecordSummary>, InspectorError> {
        if limit == 0 || limit > MAX_PAGE_SIZE {
            return Err(InspectorError::InvalidPageSize(limit));
        }
        let end = offset.checked_add(limit).ok_or(InspectorError::PageOffsetOverflow)?;
        Ok(indices.iter().skip(offset).take(end - offset).map(|index| self.summarize(*index)).collect())
    }

    fn summarize(&self, index: usize) -> RecordSummary {
        let record = &self.envelope.data.records[index];
        RecordSummary {
            locator: record.locator.clone(),
            parent_locator: record.parent_locator.clone(),
            node_name: record.raw_fields.node_name.clone(),
            source_branch: record.raw_fields.source_branch.clone(),
            section_offset: record.raw_fields.section_offset,
            child_count: self.child_indices[index].len(),
            relationship_count: record.relationships.len(),
            value: summarize_value(&record.raw_fields.typed_value),
        }
    }
}

fn summarize_value(value: &Value) -> ValueSummary {
    let kind = value.get("kind").and_then(Value::as_str).unwrap_or("unclassified").to_string();
    let mut display_value = None;
    let mut truncated = false;
    if matches!(kind.as_str(), "bool" | "i8" | "i32" | "f64" | "text") {
        if let Some(raw) = value.get("value") {
            display_value = Some(match raw {
                Value::String(text) if text.chars().count() > 256 => {
                    truncated = true;
                    format!("{}…", text.chars().take(256).collect::<String>())
                }
                Value::String(text) => text.clone(),
                other => other.to_string(),
            });
        }
    }
    ValueSummary {
        kind,
        display_value,
        length_bytes: value.get("length_bytes").and_then(Value::as_u64)
            .or_else(|| value.get("raw_bytes_length").and_then(Value::as_u64)),
        sha256: value.get("sha256").and_then(Value::as_str)
            .or_else(|| value.get("raw_bytes_sha256").and_then(Value::as_str))
            .map(str::to_string),
        truncated,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn record(locator: &str, parent: Option<&str>, name: &str, children: usize, value: Value) -> Value {
        json!({
            "locator": locator, "record_type": null, "parent_locator": parent,
            "raw_fields": {
                "node_name": name, "typed_value": value, "section_offset": 0,
                "section_offset_basis": "decoded_section_bytes",
                "child_count": children, "source_branch": "Document"
            },
            "relationships": []
        })
    }

    fn fixture(records: Vec<Value>) -> String {
        json!({
            "observation_schema_version": "1.0",
            "adapter_id": EXPECTED_ADAPTER_ID,
            "adapter_version": "0.1.0",
            "source_sha256": "a".repeat(64),
            "data": {
                "records": records, "diagnostics": [],
                "model_object_count": 1, "furnlist_entry_count": 0
            }
        }).to_string()
    }

    #[test]
    fn builds_a_paginated_source_tree() {
        let input = fixture(vec![
            record("/Header", None, "Header", 1, json!({"kind":"none"})),
            record("/Header/children/0", Some("/Header"), "Document", 2, json!({"kind":"none"})),
            record("/Header/children/0/children/0", Some("/Header/children/0"), "Model", 0, json!({"kind":"none"})),
            record("/Header/children/0/children/1", Some("/Header/children/0"), "FurnList", 0, json!({"kind":"none"}))
        ]);
        let document = InspectorDocument::from_json_str(&input).unwrap();
        assert_eq!(document.summary().record_count, 4);
        assert_eq!(document.roots_page(0, 10).unwrap().len(), 1);
        let page = document.children_page("/Header/children/0", 1, 1).unwrap();
        assert_eq!(page[0].node_name.as_deref(), Some("FurnList"));
    }

    #[test]
    fn blob_summary_does_not_expose_base64_payload() {
        let input = fixture(vec![record("/Blob", None, "Blob", 0, json!({
            "kind":"blob", "length_bytes":4096, "bytes_base64":"SECRET_PAYLOAD", "sha256":"b".repeat(64)
        }))]);
        let document = InspectorDocument::from_json_str(&input).unwrap();
        let summary = document.record_summary("/Blob").unwrap();
        let expected_hash = "b".repeat(64);
        assert_eq!(summary.value.length_bytes, Some(4096));
        assert_eq!(summary.value.sha256.as_deref(), Some(expected_hash.as_str()));
        assert!(document.raw_typed_value("/Blob").unwrap().get("bytes_base64").is_some());
    }

    #[test]
    fn rejects_dangling_parent_and_child_count_mismatch() {
        let dangling = fixture(vec![record("/A", Some("/missing"), "A", 0, json!({"kind":"none"}))]);
        assert!(matches!(InspectorDocument::from_json_str(&dangling), Err(InspectorError::DanglingParent { .. })));
        let mismatch = fixture(vec![record("/A", None, "A", 1, json!({"kind":"none"}))]);
        assert!(matches!(InspectorDocument::from_json_str(&mismatch), Err(InspectorError::ChildCountMismatch { .. })));
    }

    #[test]
    fn rejects_parent_cycles() {
        let cycle = fixture(vec![
            record("/A", Some("/B"), "A", 1, json!({"kind":"none"})),
            record("/B", Some("/A"), "B", 1, json!({"kind":"none"}))
        ]);
        assert!(matches!(InspectorDocument::from_json_str(&cycle), Err(InspectorError::ParentCycle(_))));
    }

    #[test]
    fn enforces_page_size_and_locator_identity() {
        let input = fixture(vec![record("/A", None, "A", 0, json!({"kind":"none"}))]);
        let document = InspectorDocument::from_json_str(&input).unwrap();
        assert!(matches!(document.roots_page(0, 0), Err(InspectorError::InvalidPageSize(0))));
        assert!(matches!(document.children_page("/missing", 0, 1), Err(InspectorError::UnknownLocator(_))));
    }

    #[test]
    fn rejects_duplicate_locators() {
        let duplicate = fixture(vec![
            record("/A", None, "A", 0, json!({"kind":"none"})),
            record("/A", None, "A", 0, json!({"kind":"none"}))
        ]);
        assert!(matches!(InspectorDocument::from_json_str(&duplicate), Err(InspectorError::DuplicateLocator(_))));
    }
}
