# 01 — Getting started

[← Back to Project README](../../README.md) · [Manual index](README.md)

## Prerequisites

- Python 3.12+
- `uv` recommended

## Bootstrap

```bash
uv sync --extra dev
uv run pytest -q
uv run ariadne --help
```

## First run

```bash
uv run ariadne ingest terraform tests/fixtures/terraform_plan_s3.json
uv run ariadne blast-radius urn:ecaskp:network:internet --hops 4 --demo
```

You should see JSON node/edge counts, then a JSON array of reachable URIs.
