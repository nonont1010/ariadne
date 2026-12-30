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

With `--db PATH`, merge into the graph saved in that SQLite file (counts then cover the whole graph) and write each ingested node's `properties` into the `BitemporalDocumentStore`. Earlier versions are kept, see `ariadne graph --at`.

With `--db`, ingest also removes from the current graph what the plan says is gone, and lists the removed nodes under `"removed"` (omitted when there are none):

- resources the plan deletes, and the old address of a moved resource
- `DEPENDS_ON` edges between two resources in the plan that its `configuration` no longer has

Ingest records the planned state, so ingest the plans you apply. A resource that is only absent from a plan stays, because a `-target` plan is partial. If you never ingest the plan that deletes a resource, it stays in the graph.

### `ariadne ingest codepipeline DEF.json [--db PATH]`

Parse an AWS CodePipeline definition JSON; same output shape as terraform ingest. A definition is the whole pipeline, so stages and the role edge it no longer has are removed.

### `ariadne drift --declared-uri URI --actual-uri URI --declared-hash H1 --actual-hash H2 (--db PATH | --demo)`

Reconcile drift on a graph; with `--db` the result is saved. `--demo` loads the bundled Terraform plan plus an internet `NetworkBoundary`. Prints `{"drifted": true|false}`.

### `ariadne blast-radius START_URI [--hops 4] [--dependents] (--db PATH [--at TIME] | --demo)`

BFS reachability from `START_URI`. Prints a JSON array of canonical URIs (includes the start node). With `--dependents`, lists what depends on `START_URI` instead. `--at` uses the graph as it was at that time. The saved graph is only read.

### `ariadne graph --db PATH [--at TIME]`

Print the saved graph as `{"nodes": [{uri, label, properties}], "edges": [{type, source, target}]}`, now or as it was at `TIME`.

`TIME` is ISO 8601, for example `2026-12-28T15:00:00Z`; it is UTC unless it has an offset, and a date alone means midnight. Known limits:

- Times are when Ariadne saved a change, not when it was applied in the cloud.
- A time before the first recorded one is an error. A database made before history was kept starts its history at the next write.
- Reading the same configuration again, or from another path, adds no version.
- A module node stays when its last resource is removed.
- Property snapshots (`BitemporalDocumentStore`) are not closed when a resource is removed.

### `ariadne impact PLAN.json [--hops 4] [--db PATH]`

List what a Terraform plan changes and what depends on it. Prints:

| Key | Contents |
| --- | --- |
| `changed` | One entry per created, updated, deleted or replaced resource: `uri`, `address`, `action`, `affected` |
| `affected` | Unchanged nodes that depend on a changed node |
| `upstream` | Unchanged nodes that a changed node depends on |
| `unknown` | Changed addresses that are not in the graph, so nothing can be said about them |

With `--db PATH` the saved graph is read, never written. Without it only the plan is used, so deleted resources are `unknown`.

Known limits:

- The answer is only as accurate as the saved graph. References through Terraform locals are `unresolved` at ingest, so they are missing here.
- References the plan itself removes still count, because the saved graph is what is running.
- A resource whose tags are unknown at plan time gets the account `unknown`. If the saved graph used a real account, the address is listed under `unknown`.
- Destroying a deposed object is reported as a `delete` of its address. `forget` actions are not reported.
- Only Terraform plans are read. Incident collisions are not checked.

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
