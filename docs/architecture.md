# Architecture

[← Docs index](README.md) · [← Project README](../README.md)

## Table of Contents

- [Layered overview](#layered-overview)
- [Core schema](#core-schema)
- [Persistence](#persistence)
- [Ingest plugins](#ingest-plugins)
- [Analytics](#analytics)
- [LLM boundary](#llm-boundary)

## Layered overview

![Architecture overview](assets/examples/architecture-overview.svg)

*Figure: Phase 1 data flow from ingest plugins through schema and stores into drift/pathfinding and the Typer CLI.*

| Layer | Module path | Responsibility |
| --- | --- | --- |
| Schema & URI | `ariadne.uri`, `ariadne.schema`, `ariadne.provenance` | `mint_uri`, frozen `GraphNode`/`GraphEdge`, labels & edge types |
| Property graph | `ariadne.graph.store` | In-memory labeled property graph (`networkx.MultiDiGraph`) |
| Graph persistence | `ariadne.graph.persistence` | Current graph and its version history in SQLite |
| Bitemporal store | `ariadne.temporal.store` | SQLite snapshots keyed by URI + valid/tx time |
| Ingest | `ariadne.ingest.*` | `ParserPlugin`, Terraform plan, CodePipeline |
| Analytics | `ariadne.analytics.drift`, `pathfinding`, `impact` | `DRIFTED_FROM`, BFS blast-radius, plan impact |
| CLI | `ariadne.cli` | `ingest`, `drift`, `blast-radius`, `impact`, `graph` |

## Core schema

**Node labels (Phase 1):** `Repository`, `Commit`, `Artifact`, `Pipeline`, `PipelineStage`, `IaCModule`, `CloudResource`, `NetworkBoundary`, `IAMPrincipal`, `IAMPolicy`, `ConfigSnapshot`, `LogicalService`.

**Edge types (Phase 1):** `CONTAINS`, `TRIGGERS`, `DEPLOYS`, `PROVISIONS`, `ROUTES_TO`, `READS_FROM`, `WRITES_TO`, `ASSUMES_ROLE`, `BOUND_TO`, `ALLOWS_INGRESS`, `ALLOWS_EGRESS`, `DRIFTED_FROM`, `DEPENDS_ON`.

`DEPENDS_ON` points from the dependent to the thing it depends on.

Canonical URIs: `urn:ecaskp:<kind>:<opaque…>` via `mint_uri`. Terraform CloudResource identity includes the full plan `address` so modules and `count`/`for_each` instances do not collide.

## Persistence

1. **PropertyGraphStore** — topology for multi-hop queries; URI index; rejects missing edge endpoints and URI collisions.
2. **Graph history** — table `graph_history` has one row per version of a node or edge with `valid_from` / `valid_to`. `open_graph` compares the graph before and after each write, closes what changed or went away, and opens the new versions in the same transaction. `read_graph(db, at=T)` rebuilds the graph at `T`.
3. **BitemporalDocumentStore** — raw/config snapshots with `valid_from` / `valid_to` / `tx_time`; unique identity index with `COALESCE(valid_to, '')`.

## Ingest plugins

![Ingest workflow](assets/examples/ingest-workflow.svg)

`ParserPlugin` exposes `name`, `version`, and `parse(...) -> IngestResult`. `apply_ingest` upserts nodes then edges, then removes what the result says is gone (`removed` nodes, and edges missing from a listed `EdgeScope`). Terraform skips `mode != "managed"` (data sources). CodePipeline emits `Pipeline`, `PipelineStage`, and `IAMPrincipal` with `execution_role_arn` + `role_principal_id` on the pipeline.

## Analytics

![Blast-radius workflow](assets/examples/blast-radius-workflow.svg)

- **Drift:** `reconcile_drift` compares hashes; emits or clears `DRIFTED_FROM` (actual CloudResource → declared IaCModule/CloudResource).
- **Pathfinding:** outbound BFS with deterministic neighbor sort; default edge set includes network, IAM, deploy, and provision relations; `max_hops` default `4`. `DEPENDS_ON` is not in the default set.
- **Dependents:** `dependents` walks `DEPENDS_ON` and `ASSUMES_ROLE` backwards to find what a change affects.
- **Impact:** `assess_impact` takes the changes in a Terraform plan and walks `dependents` (affected) and `dependencies` (upstream) from each changed node. The saved graph is read only; the plan is overlaid in memory.

## LLM boundary

```python
from ariadne.llm import DEFAULT_LLM_MODE, LLMMode
assert DEFAULT_LLM_MODE == LLMMode.DISABLED
```

Modes reserved for later: `LOCAL_MODEL`, `EXTERNAL_API`. Phase 1 never invokes them.
