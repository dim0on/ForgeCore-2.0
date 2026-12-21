# BAZIS Semantic Observation Contract Tests

This Python package validates BZ85 semantic observation envelopes against the Draft 2020-12 schema and the original source file. It checks source SHA-256 binding, object/type counts, FastID target references, collection entry counts, contour segment counts and source stability. It does not promote source observations into FDM semantics.

Run:

```sh
python -m unittest discover -s tools/bazis_semantic_contract/tests -v
```

Validate an observation file:

```sh
python tools/bazis_semantic_contract/validator.py \
  --source path/to/project.b3d \
  --observations observations.json \
  --schema schemas/bazis-b3d-semantic-observations.schema.json
```

A successful result means the observation envelope is structurally valid and bound to the exact source bytes. It does not certify that the viewer-derived interpretation is universally correct or that the file is ready for manufacturing.
