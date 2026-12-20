# BAZIS source probe

`source_probe.py` performs a read-only, conservative fingerprint of a candidate
source file. It records the file name, extension, byte size, SHA-256, a short
header sample and a lexical XML root candidate where applicable.

It intentionally does **not** decode B3D/FR3D, infer a BAZIS build, assign a
format revision, or resolve a Mapping Profile. A `.b3d` extension is only a
candidate hint. Exact identity must be established by a separately verified
version detector or explicit, auditable operator/source metadata.

Run:

    python tools/bazis_source_probe/source_probe.py path/to/source.b3d

Exit code 0 means the read-only fingerprint completed. Exit code 2 means the
probe rejected the source or could not read it. The tool does not modify the
source file. It rejects symlink paths and detects basic file changes during
fingerprinting.
