#!/usr/bin/env python3
"""Run native BZ85 observation and structural snapshot construction as one intake step."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from snapshot_builder import IntakeError, build_snapshot, read_json


def run_reader(source: Path, reader: Path | None, crate_manifest: Path,
               cargo: str, timeout_seconds: int) -> dict[str, Any]:
    if reader is not None:
        command = [str(reader), str(source)]
    else:
        command = [
            cargo, "run", "--quiet", "--manifest-path", str(crate_manifest),
            "--bin", "bazis-observe", "--", str(source)
        ]
    try:
        completed = subprocess.run(command, capture_output=True, text=True,
                                   encoding="utf-8", timeout=timeout_seconds, check=False)
    except subprocess.TimeoutExpired as exc:
        raise IntakeError("native_reader_timeout", f"Native reader exceeded {timeout_seconds}s") from exc
    except OSError as exc:
        raise IntakeError("native_reader_unavailable", str(exc)) from exc
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or f"exit code {completed.returncode}"
        raise IntakeError("native_reader_rejected", detail[-4000:])
    try:
        observations = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise IntakeError("native_reader_invalid_json", f"Reader output is not valid JSON: {exc}") from exc
    if not isinstance(observations, dict):
        raise IntakeError("native_reader_invalid_envelope", "Reader output root must be a JSON object")
    return observations


def validate_output_target(source: Path, output: Path) -> None:
    if output.is_symlink():
        raise IntakeError("output_symlink_not_allowed", "Output path must not be a symbolic link")
    if output.exists():
        try:
            if os.path.samefile(source, output):
                raise IntakeError("output_is_source", "Output path resolves to the source artifact")
        except OSError as exc:
            raise IntakeError("output_identity_check_failed", str(exc)) from exc


def publish_snapshot(output: Path, snapshot: dict[str, Any]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\\n",
            dir=output.parent, prefix=f".{output.name}.", suffix=".tmp",
            delete=False
        ) as stream:
            temporary_path = Path(stream.name)
            json.dump(snapshot, stream, ensure_ascii=False, indent=2)
            stream.write("\\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_path, output)
        temporary_path = None
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--reader", type=Path,
                        help="Optional prebuilt bazis-observe executable; defaults to cargo run")
    parser.add_argument("--cargo", default="cargo")
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--snapshot-schema", type=Path,
                        default=root / "schemas" / "bazis-structural-snapshot.schema.json")
    parser.add_argument("--observation-schema", type=Path,
                        default=root / "schemas" / "bazis-adapter-observations.schema.json")
    parser.add_argument("--structure-schema", type=Path,
                        default=root / "schemas" / "bazis-decoded-structure-observations.schema.json")
    args = parser.parse_args()
    try:
        if args.timeout <= 0:
            raise IntakeError("invalid_timeout", "Timeout must be greater than zero")
        source = args.source.absolute()
        output = args.output.absolute()
        if source == output:
            raise IntakeError("output_is_source", "Output path must not overwrite the source artifact")
        validate_output_target(source, output)
        crate_manifest = root / "crates" / "bazis-native-reader" / "Cargo.toml"
        observations = run_reader(source, args.reader, crate_manifest, args.cargo, args.timeout)
        snapshot = build_snapshot(
            source,
            observations,
            read_json(args.snapshot_schema),
            read_json(args.observation_schema),
            read_json(args.structure_schema),
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (IntakeError, OSError) as exc:
        code = exc.code if isinstance(exc, IntakeError) else "intake_pipeline_failed"
        print(json.dumps({"status": "rejected", "code": code, "message": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({
        "status": "completed",
        "snapshot_id": snapshot["snapshot_id"],
        "source_sha256": snapshot["source"]["sha256"],
        "records": len(snapshot["records"]),
        "output": str(output),
        "profile_resolution": snapshot["profile_resolution"]["status"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
