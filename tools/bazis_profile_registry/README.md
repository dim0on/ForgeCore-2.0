# BAZIS Mapping Profile Registry Tool

This reference tool validates profile JSON against the repository's JSON Schema
Draft 2020-12, performs cross-field semantic checks, and resolves a profile only
by exact source identity. It is not a BAZIS parser and does not prove that a
mapping is true merely because the profile passes validation. Active profiles must also reference catalogued fixtures with recorded PASS results.

## Requirements

- Python 3.11+
- jsonschema 4.21 or later, below 5

Install dependencies:

    python -m pip install -r tools/bazis_profile_registry/requirements.txt

## Validate and resolve

    python tools/bazis_profile_registry/loader.py \
      --profiles profiles/bazis \
      --schema schemas/bazis-mapping-profile.schema.json \
      --vendor BAZIS \
      --product "Exact product/module" \
      --build "Exact build string" \
      --path native_b3d \
      --format-revision "Exact format revision"

Exit code 0 means exactly one active profile was selected. Exit code 2 means
validation or resolution was rejected; stdout contains a machine-readable JSON
diagnostic. No nearest-version fallback is implemented.

Run tests:

    python -m unittest discover -s tools/bazis_profile_registry/tests -v

The current registry contains only a non-loadable template. A selection attempt
must therefore fail with no_exact_active_profile. This is intentional.
