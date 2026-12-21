# BAZIS Semantic Observation Contract Tests

This small Python test suite validates the Draft 2020-12 schema for the BZ85 semantic observation envelope. It checks schema validity, a minimal conforming observation and rejection of invalid source fingerprints or format candidates.

Run:

```sh
python -m unittest discover -s tools/bazis_semantic_contract/tests -v
```
