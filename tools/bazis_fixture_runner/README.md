# BAZIS fixture runner

This tool compares adapter-produced JSON observations wrapped in a schema-validated envelope bound to the exact adapter version and source SHA-256 against a versioned fixture
manifest and emits a provenance-rich run record validated against its own JSON Schema.

It is deliberately parser-agnostic. It does not open or decode B3D/FR3D itself,
does not establish BAZIS version identity, and does not decide whether a mapping
is semantically correct. A PASS means only that the supplied observation JSON
matched the manifest assertions for the fingerprinted source file.

## Run

    python tools/bazis_fixture_runner/fixture_runner.py \
      --manifest path/to/fixture.manifest.json \
      --observations path/to/adapter-observations.json \
      --source path/to/source.b3d \
      --catalog verification/fixtures/bazis-fixtures.catalog.json \
      --output path/to/run-record.json

Exit code: 0 means all assertions matched; 1 means one or more assertions
failed; 2 means invalid input or execution error.

Run records never update the fixture catalog automatically. Promotion to
catalog status `passed` requires independent review of the manifest,
observations, source fingerprint, adapter identity and run record. Do not use
private production source files as public fixtures.
