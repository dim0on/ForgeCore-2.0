# BAZIS FDM assembly planner

This is a deterministic reference planner for explicit, evidence-backed assembly bindings. It consumes:
- a versioned assembly plan;
- a source-hash-bound structural snapshot;
- Mapping Profile Runtime output.

It validates source/profile/adapter identity, exact source locators, required mapped fields, property provenance, and explicitly declared relation endpoints. It emits **unpersisted entity candidates**, not FDM entity IDs or a persistent document.

It does not decode BAZIS semantics or geometry, infer entity types, create CGM resources, or grant nesting/CAM/NC eligibility.

Run the unit tests from the repository root:

    python -m unittest discover -s tools/bazis_fdm_assembler/tests -v

Run the planner:

    python tools/bazis_fdm_assembler/assembly_planner.py \
      --plan plan.json \
      --plan-schema schemas/bazis-assembly-plan.schema.json \
      --snapshot snapshot.json \
      --runtime-result runtime-result.json \
      --output assembly-candidates.json

The result also contains a `coverage` section. It reports source snapshot records without mapping output, mapped runtime records without explicit entity bindings, relationship edge counts, and runtime relationship fields not consumed by the assembly plan. This is coverage accounting, not a declaration that omitted source records are semantically irrelevant.
