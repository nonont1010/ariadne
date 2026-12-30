# How-to recipes

[← Docs index](README.md) · [← Project README](../README.md)

## Table of Contents

- [Ingest a Terraform plan](#ingest-a-terraform-plan)
- [Detect configuration drift](#detect-configuration-drift)
- [Compute blast radius](#compute-blast-radius)
- [Persist and query a graph with --db](#persist-and-query-a-graph-with---db)
- [What did the graph look like before?](#what-did-the-graph-look-like-before)
- [What depends on this resource?](#what-depends-on-this-resource)
- [What will this plan affect?](#what-will-this-plan-affect)
- [Regenerate documentation graphics](#regenerate-documentation-graphics)

## Ingest a Terraform plan

![Ingest workflow](assets/examples/ingest-workflow.svg)

```bash
uv sync --extra dev
uv run ariadne ingest terraform tests/fixtures/terraform_plan_s3.json
```

**Expected output:**

```json
{"nodes":3,"edges":2}
```

Managed resources become `CloudResource` nodes with `PROVISIONS` edges from an `IaCModule`. Data sources (`mode: "data"`) are skipped.

## Detect configuration drift

```bash
uv run ariadne drift --demo \
  --declared-uri urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs \
  --actual-uri urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs \
  --declared-hash aaa \
  --actual-hash bbb
```

**Expected:** `{"drifted":true}` — unequal hashes create a `DRIFTED_FROM` edge. Equal hashes clear any existing drift edges between the pair.

## Compute blast radius

![Blast-radius workflow](assets/examples/blast-radius-workflow.svg)

```bash
uv run ariadne blast-radius urn:ecaskp:network:internet --hops 4 --demo
```

**Expected:** JSON list including the internet boundary and the reachable S3 resource URI.

## Persist and query a graph with `--db`

```bash
uv run ariadne ingest terraform plan.json --db ariadne.db
uv run ariadne blast-radius URI --db ariadne.db
```

`URI` is a node's canonical URI, for example `urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs`. The same file also holds property snapshots:

```bash
uv run ariadne ingest terraform tests/fixtures/terraform_plan_s3.json --db /tmp/ariadne-snapshots.db
```

Each upserted node's `properties` are stored as a bitemporal document under its `canonical_uri`.

## What did the graph look like before?

```bash
uv run ariadne graph --db ariadne.db --at 2026-12-28T15:00:00Z
uv run ariadne blast-radius URI --db ariadne.db --at 2026-12-28T15:00:00Z
```

**Expected:** the nodes and edges, or the reachable URIs, as saved at that time, including resources removed since. See [running.md](running.md) for the limits.

## What depends on this resource?

```bash
uv run ariadne ingest terraform plan.json --db ariadne.db
uv run ariadne blast-radius URI --db ariadne.db --dependents
```

**Expected:** a JSON list of the start node and everything that uses it, directly or transitively, up to `--hops`. If the ingest output listed `unresolved` references, the answer may be incomplete.

## What will this plan affect?

```bash
uv run ariadne impact plan.json --db ariadne.db
```

`plan.json` is the output of `terraform show -json`. The database is not changed. **Expected:** JSON with `changed`, `affected`, `upstream` and `unknown`; `unknown` means "not in the graph", not "nothing is affected". See [running.md](running.md) for the keys and limits.

## Regenerate documentation graphics

```bash
python3 scripts/render-graphics.py
uv run pytest tests/test_docs_assets.py -v
```
