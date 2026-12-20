# BAZIS structural intake snapshot

This prototype builds a normalized **source-structure snapshot** from an adapter
observation envelope. It is intentionally not a B3D/FR3D decoder and does not
map records into FDM entities.

## Input boundary

The adapter supplies a JSON envelope using the existing
`schemas/bazis-adapter-observations.schema.json` contract. Its `data` object
contains:

- `records[]`: stable source locators, raw record type identifiers, raw fields,
  parent locators and raw relationships;
- `opaque_payloads[]`: byte offset, length and SHA-256 references into the
  original source file;
- optional source identity and diagnostics.

## Run

    python tools/bazis_intake_snapshot/snapshot_builder.py \
      --source path/to/source.b3d \
      --observations path/to/adapter-observations.json \
      --schema schemas/bazis-structural-snapshot.schema.json \
      --output path/to/structural-snapshot.json

The builder validates the generic adapter envelope, the decoded-structure data payload and the output snapshot against their dedicated schemas. It independently fingerprints the source and rejects observation
envelopes bound to another file. It validates unique record locators,
parent/relationship references, parent hierarchy cycles, opaque byte ranges
and opaque payload hashes. The output is validated against the structural
snapshot schema.

## Guarantees and non-guarantees

- Source files are read-only and symlink paths are rejected.
- Raw values and source locators are retained without assigning FDM semantics.
- Opaque payloads are references into the original source, not copied blobs.
- No BAZIS build, face side, finish side, grain direction or machining side is
  inferred.
- Profile resolution remains `not_attempted`.
- A successful snapshot means structural consistency only. It does not certify
  the upstream decoder or BAZIS semantic interpretation.
