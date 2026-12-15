# Running & Configuration

[← Docs index](README.md) · [← Project README](../README.md)

## Table of Contents

- [Prerequisites](#prerequisites)
- [Install](#install)
- [CLI reference](#cli-reference)
- [Environment variables](#environment-variables)
- [Exit codes](#exit-codes)

## Prerequisites

- Python **≥ 3.12**
- [`uv`](https://github.com/astral-sh/uv) (recommended) or pip
- Optional: Inkscape or ImageMagick to regenerate docs graphics via `scripts/render-graphics.py`

## Install

From the repository root:

```bash
uv sync --extra dev
uv run ariadne --help
```

Editable install alternative:

```bash
uv pip install -e ".[dev]"
```

## CLI reference

Entry point: `ariadne` → `ariadne.cli:app` (Typer).

### `ariadne ingest terraform PLAN.json [--db PATH]`

Parse a Terraform JSON plan, build a graph, print `{"nodes": N, "edges": M}`. References that could not be traced to a resource are listed under `"unresolved"`; the field is omitted when there are none.

With `--db PATH`, merge into the graph saved in that SQLite file (counts then cover the whole graph) and write each ingested node's `properties` into the `BitemporalDocumentStore`. Merge only: resources removed from a later plan stay in the graph.

### `ariadne ingest codepipeline DEF.json [--db PATH]`

Parse an AWS CodePipeline definition JSON; same output shape as terraform ingest.

### `ariadne drift --declared-uri URI --actual-uri URI --declared-hash H1 --actual-hash H2 (--db PATH | --demo)`

Reconcile drift on a graph; with `--db` the result is saved. `--demo` loads the bundled Terraform plan plus an internet `NetworkBoundary`. Prints `{"drifted": true|false}`.

### `ariadne blast-radius START_URI [--hops 4] [--dependents] (--db PATH | --demo)`

BFS reachability from `START_URI`. Prints a JSON array of canonical URIs (includes the start node). With `--dependents`, lists what depends on `START_URI` instead.

## Environment variables

| Variable | Effect |
| --- | --- |
| `ARIADNE_SKIP_PERF=1` | Skip the pathfinding wall-clock assertion in tests |

No other runtime env vars are required for Phase 1.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Success |
| Non-zero | Typer / uncaught error (e.g. missing file, invalid URI lookup, JSON decode) |
