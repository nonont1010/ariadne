# Ariadne

Enterprise Configuration, Architecture & Security Knowledge Platform (ECASKP) — Phase 1 deterministic core.

Python 3.12+ package providing canonical URI minting, labeled property graph schema, and provenance models. LLM integration is disabled by default (`LLMMode.DISABLED`).

## Usage

```bash
uv sync --extra dev

# Ingest Terraform plan (prints node/edge counts as JSON)
uv run ariadne ingest terraform tests/fixtures/terraform_plan_s3.json

# Ingest CodePipeline definition
uv run ariadne ingest codepipeline tests/fixtures/codepipeline_def.json

# Drift demo (terraform fixture graph)
uv run ariadne drift --demo \
  --declared-uri urn:ecaskp:aws:123456789012:aws_s3_bucket:logs \
  --actual-uri urn:ecaskp:aws:123456789012:aws_s3_bucket:logs \
  --declared-hash aaa --actual-hash bbb

# Blast-radius demo from internet boundary
uv run ariadne blast-radius urn:ecaskp:network:internet --hops 4 --demo
```

## Usage

```bash
uv sync --extra dev

# Ingest Terraform plan (prints node/edge counts as JSON)
uv run ariadne ingest terraform tests/fixtures/terraform_plan_s3.json

# Ingest CodePipeline definition
uv run ariadne ingest codepipeline tests/fixtures/codepipeline_def.json

# Drift demo (terraform fixture graph)
uv run ariadne drift --demo \
  --declared-uri urn:ecaskp:aws:123456789012:aws_s3_bucket:logs \
  --actual-uri urn:ecaskp:aws:123456789012:aws_s3_bucket:logs \
  --declared-hash aaa --actual-hash bbb

# Blast-radius demo from internet boundary
uv run ariadne blast-radius urn:ecaskp:network:internet --hops 4 --demo
```

## Development

```bash
uv sync --extra dev
uv run pytest -v
```