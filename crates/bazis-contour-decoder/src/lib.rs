//! Loss-preserving decoder for contour blobs observed in BAZIS B3D files.
//!
//! The record layout follows the inspected b3d-viewer implementation.
//! Decoded geometry remains source evidence: units, loop ownership, physical
//! side, and manufacturing intent are deliberately not inferred here.

const MAX_SEGMENTS: usize = 20_000;

#[derive(Clone, Debug, PartialEq)]
pub struct Contour {
    pub segments: Vec<ContourSegment>,
    /// Exact input blob, retained for provenance and future round-trip work.
    pub source_bytes: Vec<u8>,
}

#[derive(Clone, Debug, PartialEq)]
pub enum ContourSegment {
    Line {
        start: [f64; 2],
        end: [f64; 2],
        source_tag: u8,
        raw_record: Vec<u8>,
    },
    CircularArc {
        center: [f64; 2],
        start: [f64; 2],
        end: [f64; 2],
        /// Original byte from the source record. Its CW/CCW meaning is not
        /// assigned by this decoder.
        direction_flag: u8,
        source_tag: u8,
        raw_record: Vec<u8>,
    },
    FullCircle {
        center: [f64; 2],
        radius: f64,
        source_tag: u8,
        raw_record: Vec<u8>,
    },
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct DecodeError {
    pub code: &'static str,
    pub offset: usize,
    pub message: String,
}

impl std::fmt::Display for DecodeError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{} at byte {}: {}", self.code, self.offset, self.message)
    }
}

impl std::error::Error for DecodeError {}

struct Reader<'a> {
    bytes: &'a [u8],
    offset: usize,
}

impl<'a> Reader<'a> {
    fn new(bytes: &'a [u8]) -> Self {
        Self { bytes, offset: 0 }
    }

    fn take(&mut self, len: usize, what: &'static str) -> Result<&'a [u8], DecodeError> {
        let start = self.offset;
        let end = start.checked_add(len).ok_or_else(|| DecodeError {
            code: "length_overflow",
            offset: start,
            message: format!("length overflow while reading {what}"),
        })?;
        if end > self.bytes.len() {
            return Err(DecodeError {
                code: "truncated_record",
                offset: start,
                message: format!("not enough bytes for {what}: need {len}, have {}", self.bytes.len().saturating_sub(start)),
            });
        }
        self.offset = end;
        Ok(&self.bytes[start..end])
    }

    fn i32(&mut self, what: &'static str) -> Result<i32, DecodeError> {
        let b = self.take(4, what)?;
        Ok(i32::from_le_bytes([b[0], b[1], b[2], b[3]]))
    }

    fn u8(&mut self, what: &'static str) -> Result<u8, DecodeError> {
        Ok(self.take(1, what)?[0])
    }

    fn f64(&mut self, what: &'static str) -> Result<f64, DecodeError> {
        let at = self.offset;
        let b = self.take(8, what)?;
        let value = f64::from_le_bytes(b.try_into().expect("eight-byte slice"));
        if !value.is_finite() {
            return Err(DecodeError {
                code: "non_finite_coordinate",
                offset: at,
                message: format!("{what} is not finite"),
            });
        }
        Ok(value)
    }

    fn point(&mut self, what: &'static str) -> Result<[f64; 2], DecodeError> {
        Ok([self.f64(what)?, self.f64(what)?])
    }
}

/// Decode a BAZIS contour blob using the record layout observed in
/// b3d-viewer. The exact source bytes are retained on the returned contour.
pub fn decode_contour(bytes: &[u8]) -> Result<Contour, DecodeError> {
    let mut reader = Reader::new(bytes);
    let count_at = reader.offset;
    let count = reader.i32("segment count")?;
    if count < 0 || count as usize > MAX_SEGMENTS {
        return Err(DecodeError {
            code: "invalid_segment_count",
            offset: count_at,
            message: format!("segment count {count} is outside 0..={MAX_SEGMENTS}"),
        });
    }

    let mut segments = Vec::with_capacity(count as usize);
    for _ in 0..count {
        let record_start = reader.offset;
        let tag = reader.u8("segment tag")?;
        let segment = match tag {
            16 => {
                let start = reader.point("line endpoint")?;
                let end = reader.point("line endpoint")?;
                ContourSegment::Line {
                    start,
                    end,
                    source_tag: tag,
                    raw_record: bytes[record_start..reader.offset].to_vec(),
                }
            }
            18 => {
                let center = reader.point("arc center")?;
                let start = reader.point("arc start")?;
                let end = reader.point("arc end")?;
                let direction_flag = reader.u8("arc direction flag")?;
                ContourSegment::CircularArc {
                    center,
                    start,
                    end,
                    direction_flag,
                    source_tag: tag,
                    raw_record: bytes[record_start..reader.offset].to_vec(),
                }
            }
            17 | 20 => {
                let center = reader.point("circle center")?;
                let radius = reader.f64("circle radius")?;
                if radius <= 0.0 {
                    return Err(DecodeError {
                        code: "invalid_circle_radius",
                        offset: record_start,
                        message: format!("circle radius must be positive, got {radius}"),
                    });
                }
                ContourSegment::FullCircle {
                    center,
                    radius,
                    source_tag: tag,
                    raw_record: bytes[record_start..reader.offset].to_vec(),
                }
            }
            other => {
                return Err(DecodeError {
                    code: "unsupported_segment_tag",
                    offset: record_start,
                    message: format!("unsupported contour segment tag {other}"),
                });
            }
        };
        segments.push(segment);
    }

    if reader.offset != bytes.len() {
        return Err(DecodeError {
            code: "trailing_bytes",
            offset: reader.offset,
            message: format!("{} unconsumed bytes after declared contour records", bytes.len() - reader.offset),
        });
    }

    Ok(Contour {
        segments,
        source_bytes: bytes.to_vec(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn f64_bytes(value: f64, out: &mut Vec<u8>) {
        out.extend_from_slice(&value.to_le_bytes());
    }

    fn contour(records: &[Vec<u8>]) -> Vec<u8> {
        let mut out = (records.len() as i32).to_le_bytes().to_vec();
        for record in records {
            out.extend_from_slice(record);
        }
        out
    }

    #[test]
    fn decodes_line_and_preserves_record_bytes() {
        let mut record = vec![16];
        for value in [1.0, 2.0, 3.0, 4.0] { f64_bytes(value, &mut record); }
        let bytes = contour(&[record.clone()]);
        let decoded = decode_contour(&bytes).unwrap();
        assert_eq!(decoded.segments, vec![ContourSegment::Line {
            start: [1.0, 2.0], end: [3.0, 4.0], source_tag: 16, raw_record: record,
        }]);
        assert_eq!(decoded.source_bytes, bytes);
    }

    #[test]
    fn decodes_arc_and_preserves_uninterpreted_direction_byte() {
        let mut record = vec![18];
        for value in [5.0, 6.0, 7.0, 8.0, 9.0, 10.0] { f64_bytes(value, &mut record); }
        record.push(7);
        let decoded = decode_contour(&contour(&[record.clone()])).unwrap();
        assert_eq!(decoded.segments, vec![ContourSegment::CircularArc {
            center: [5.0, 6.0], start: [7.0, 8.0], end: [9.0, 10.0],
            direction_flag: 7, source_tag: 18, raw_record: record,
        }]);
    }

    #[test]
    fn decodes_full_circle_tags_17_and_20() {
        for tag in [17, 20] {
            let mut record = vec![tag];
            for value in [2.0, 3.0, 4.0] { f64_bytes(value, &mut record); }
            let decoded = decode_contour(&contour(&[record.clone()])).unwrap();
            assert_eq!(decoded.segments, vec![ContourSegment::FullCircle {
                center: [2.0, 3.0], radius: 4.0, source_tag: tag, raw_record: record,
            }]);
        }
    }

    #[test]
    fn rejects_negative_and_excessive_segment_counts() {
        assert_eq!(decode_contour(&(-1i32).to_le_bytes()).unwrap_err().code, "invalid_segment_count");
        assert_eq!(decode_contour(&((MAX_SEGMENTS as i32) + 1).to_le_bytes()).unwrap_err().code, "invalid_segment_count");
    }

    #[test]
    fn rejects_truncated_line_record() {
        let bytes = contour(&[vec![16, 0, 0, 0]]);
        assert_eq!(decode_contour(&bytes).unwrap_err().code, "truncated_record");
    }

    #[test]
    fn rejects_truncated_arc_direction_flag() {
        let mut record = vec![18];
        for value in [0.0; 6] { f64_bytes(value, &mut record); }
        let bytes = contour(&[record]);
        assert_eq!(decode_contour(&bytes).unwrap_err().code, "truncated_record");
    }

    #[test]
    fn rejects_unknown_segment_tag() {
        let bytes = contour(&[vec![99]]);
        assert_eq!(decode_contour(&bytes).unwrap_err().code, "unsupported_segment_tag");
    }

    #[test]
    fn rejects_non_finite_coordinates() {
        let mut record = vec![16];
        for value in [f64::NAN, 0.0, 1.0, 1.0] { f64_bytes(value, &mut record); }
        assert_eq!(decode_contour(&contour(&[record])).unwrap_err().code, "non_finite_coordinate");
    }

    #[test]
    fn rejects_non_positive_circle_radius() {
        let mut record = vec![17];
        for value in [0.0, 0.0, 0.0] { f64_bytes(value, &mut record); }
        assert_eq!(decode_contour(&contour(&[record])).unwrap_err().code, "invalid_circle_radius");
    }

    #[test]
    fn rejects_trailing_bytes() {
        let mut bytes = 0i32.to_le_bytes().to_vec();
        bytes.push(0xAA);
        assert_eq!(decode_contour(&bytes).unwrap_err().code, "trailing_bytes");
    }
}
