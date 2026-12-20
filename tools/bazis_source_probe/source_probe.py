#!/usr/bin/env python3
"""Read-only, evidence-preserving probe for BAZIS candidate source files.

The probe deliberately does not infer a BAZIS build or decode native records.
It reports file identity and conservative format candidates only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import sys
from pathlib import Path
from typing import Any


MAX_HEADER_BYTES = 65536
HASH_CHUNK_BYTES = 1024 * 1024
EXTENSION_CANDIDATES = {
    ".b3d": "native_b3d",
    ".fr3d": "native_fr3d",
    ".xml": "production_xml_candidate",
}


class ProbeError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def sha256_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    with path.open("rb") as stream:
        while chunk := stream.read(HASH_CHUNK_BYTES):
            digest.update(chunk)
            total += len(chunk)
    return digest.hexdigest(), total


def xml_root_candidate(header: bytes) -> str | None:
    # Intentionally lexical only: no XML parsing, DTD resolution or entity expansion.
    sample = header.lstrip(b"\xef\xbb\xbf \t\r\n")
    sample = re.sub(rb"^<\?xml[^?]*\?>\s*", b"", sample, count=1, flags=re.IGNORECASE)
    match = re.match(rb"<([A-Za-z_][A-Za-z0-9_.:-]*)\b", sample)
    if not match:
        return None
    return match.group(1).decode("ascii", errors="strict")


def probe(path: Path) -> dict[str, Any]:
    try:
        if path.is_symlink():
            raise ProbeError("symlink_not_allowed", "Source path must not be a symbolic link")
        before = path.stat()
        if not stat.S_ISREG(before.st_mode):
            raise ProbeError("not_regular_file", "Source path is not a regular file")
        with path.open("rb") as stream:
            header = stream.read(MAX_HEADER_BYTES)
        digest, hashed_size = sha256_file(path)
        after = path.stat()
    except ProbeError:
        raise
    except OSError as exc:
        raise ProbeError("source_read_failed", str(exc)) from exc

    if (before.st_size, before.st_mtime_ns, before.st_ino) != (
        after.st_size, after.st_mtime_ns, after.st_ino
    ) or hashed_size != after.st_size:
        raise ProbeError("source_changed_during_probe",
                         "File identity changed while it was being fingerprinted")

    extension = path.suffix.lower()
    candidate = EXTENSION_CANDIDATES.get(extension, "unknown")
    root = xml_root_candidate(header) if extension == ".xml" else None
    if extension == ".xml" and root is None:
        candidate = "unknown"
    elif extension == ".xml":
        candidate = "production_xml_candidate"

    return {
        "probe_schema_version": "1.0",
        "probe_status": "completed",
        "source": {
            "file_name": path.name,
            "extension": extension,
            "size_bytes": after.st_size,
            "sha256": digest,
            "header_hex": header[:64].hex(),
            "header_bytes_examined": min(len(header), MAX_HEADER_BYTES),
            "format_candidate": candidate,
            "xml_root_name_candidate": root,
        },
        "identity": {
            "vendor": "unknown",
            "product": "unknown",
            "build": None,
            "format_revision": None,
            "api_revision": None,
            "exporter_revision": None,
            "identity_status": "unresolved",
        },
        "limitations": [
            "File extension is a candidate hint, not proof of format.",
            "No BAZIS build or format revision is inferred from undocumented bytes.",
            "Native B3D/FR3D payloads are not decoded.",
            "XML root recognition is lexical and does not validate XML well-formedness.",
            "A completed probe does not authorize semantic import or profile selection.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        result = probe(args.source)
    except ProbeError as exc:
        print(json.dumps({"probe_status": "rejected", "code": exc.code,
                          "message": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
