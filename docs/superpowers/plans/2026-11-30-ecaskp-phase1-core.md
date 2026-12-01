# ECASKP Phase 1 — Deterministic Core Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build Ariadne’s Phase 1 deterministic core: canonical URIs, labeled property graph, bitemporal snapshots, Terraform/CI ingest plugins, drift edges, and blast-radius pathfinding — with LLM disabled by default.

**Architecture:** Python package `ariadne` with a Core Domain Schema (nodes/edges + canonical URIs), an in-memory labeled property graph for topology queries, SQLite bitemporal document store for raw snapshots, versioned parser plugins that emit graph mutations, and a deterministic analytics module for drift + N-hop / reachability pathfinding. No LLM, LeanIX, or ontology projector in Phase 1.

**Tech Stack:** Python 3.12+, pydantic v2, networkx, sqlite3 (stdlib), typer, pytest, uv/hatchling packaging.

## Global Constraints

- Product name in code/package: `ariadne` (platform concept: ECASKP).
- Deterministic core only: no LLM calls; default LLM mode is `DISABLED` (`NFR-SEC-01` air-gap safe).
- Every node must have immutable `canonical_uri` minted as `urn:ecaskp:<kind>:<opaque>` (e.g. `urn:ecaskp:aws:123456789012:rds:prod-core-db`).
- Every node/edge carries provenance: `source_artifact`, `parser_version`, `ingested_at`, `confidence_score`.
- Core node labels (Phase 1 subset): `Repository`, `Commit`, `Artifact`, `Pipeline`, `PipelineStage`, `IaCModule`, `CloudResource`, `NetworkBoundary`, `IAMPrincipal`, `IAMPolicy`, `ConfigSnapshot`, `LogicalService`.
- Core edge types (Phase 1 subset): `CONTAINS`, `TRIGGERS`, `DEPLOYS`, `PROVISIONS`, `ROUTES_TO`, `READS_FROM`, `WRITES_TO`, `ASSUMES_ROLE`, `BOUND_TO`, `ALLOWS_INGRESS`, `ALLOWS_EGRESS`, `DRIFTED_FROM`.
- Performance intent: 4-hop blast-radius queries must be designed for `< 250ms` p95 on in-memory graphs (measure in tests with synthetic graphs; no Neo4j yet).
- Parsers implement a versioned plugin interface so new tools can be added without modifying core storage (`NFR-EXT-01`).
- Tests: pytest; TDD required; no network calls in unit tests.
- Do not implement LeanIX, ServiceNow, ontology projector, Pattern Library, OPA compliance engine, or LLM GraphRAG in this plan (Phases 2–4).

---

## File Structure

```
ariadne/
  pyproject.toml
  README.md
  src/ariadne/
    __init__.py
    uri.py                 # canonical URI minting
    schema.py              # node/edge enums + GraphNode/GraphEdge models
    provenance.py          # Provenance model
    graph/
      __init__.py
      store.py             # PropertyGraphStore (networkx-backed)
    temporal/
      __init__.py
      store.py             # BitemporalDocumentStore (sqlite)
    ingest/
      __init__.py
      plugin.py            # ParserPlugin protocol + IngestResult
      terraform.py         # Terraform JSON plan subset parser
      codepipeline.py      # AWS CodePipeline definition parser
    analytics/
      __init__.py
      drift.py             # declared vs actual → DRIFTED_FROM
      pathfinding.py       # blast-radius / reachability
    llm.py                 # LLMMode enum only (DISABLED default)
    cli.py                 # typer CLI
  tests/
    test_uri.py
    test_schema.py
    test_graph_store.py
    test_temporal_store.py
    test_plugin_contract.py
    test_terraform_parser.py
    test_codepipeline_parser.py
    test_drift.py
    test_pathfinding.py
    test_cli.py
    fixtures/
      terraform_plan_s3.json
      codepipeline_def.json
```

---

### Task 1: Package scaffold, canonical URI, core schema

**Files:**
- Create: `pyproject.toml`, `README.md`, `src/ariadne/__init__.py`, `src/ariadne/uri.py`, `src/ariadne/provenance.py`, `src/ariadne/schema.py`, `src/ariadne/llm.py`, `tests/test_uri.py`, `tests/test_schema.py`
- Test: `tests/test_uri.py`, `tests/test_schema.py`

**Interfaces:**
- Consumes: nothing
- Produces:
  - `mint_uri(kind: str, *parts: str) -> str` → `urn:ecaskp:{kind}:{parts joined by :}`
  - `Provenance(source_artifact: str, parser_version: str, ingested_at: datetime, confidence_score: float)`
  - `NodeLabel` StrEnum, `EdgeType` StrEnum
  - `GraphNode(id: str, label: NodeLabel, canonical_uri: str, properties: dict, provenance: Provenance, valid_from: datetime, valid_to: datetime | None)`
  - `GraphEdge(id: str, type: EdgeType, source_id: str, target_id: str, properties: dict, provenance: Provenance)`
  - `LLMMode` StrEnum with `DISABLED`, `LOCAL_MODEL`, `EXTERNAL_API`; default constant `DEFAULT_LLM_MODE = LLMMode.DISABLED`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_uri.py
from ariadne.uri import mint_uri

def test_mint_uri_aws_rds():
    assert mint_uri("aws", "123456789012", "rds", "prod-core-db") == (
        "urn:ecaskp:aws:123456789012:rds:prod-core-db"
    )

def test_mint_uri_rejects_empty_part():
    import pytest
    with pytest.raises(ValueError):
        mint_uri("aws", "", "rds")
```

```python
# tests/test_schema.py
from datetime import datetime, timezone
from ariadne.schema import NodeLabel, EdgeType, GraphNode, GraphEdge
from ariadne.provenance import Provenance
from ariadne.llm import LLMMode, DEFAULT_LLM_MODE
from ariadne.uri import mint_uri

def test_default_llm_disabled():
    assert DEFAULT_LLM_MODE == LLMMode.DISABLED

def test_graph_node_requires_canonical_uri():
    now = datetime.now(timezone.utc)
    prov = Provenance(
        source_artifact="test://x",
        parser_version="0.1.0",
        ingested_at=now,
        confidence_score=1.0,
    )
    uri = mint_uri("aws", "111", "s3", "bucket-a")
    node = GraphNode(
        id="n1",
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=uri,
        properties={"resource_type": "AWS::S3::Bucket"},
        provenance=prov,
        valid_from=now,
        valid_to=None,
    )
    assert node.canonical_uri.startswith("urn:ecaskp:")
    edge = GraphEdge(
        id="e1",
        type=EdgeType.PROVISIONS,
        source_id="n0",
        target_id="n1",
        properties={},
        provenance=prov,
    )
    assert edge.type == EdgeType.PROVISIONS
```

- [ ] **Step 2: Run tests — expect FAIL**

Run: `cd /home/bill/src/software_dev/ariadne && uv run pytest tests/test_uri.py tests/test_schema.py -v`
Expected: FAIL (package/modules missing)

- [ ] **Step 3: Implement scaffold + modules**

`pyproject.toml`:
```toml
[project]
name = "ariadne"
version = "0.1.0"
description = "Enterprise Configuration, Architecture & Security Knowledge Platform — Phase 1 core"
requires-python = ">=3.12"
dependencies = [
  "pydantic>=2.0",
  "networkx>=3.0",
  "typer>=0.12",
]

[project.optional-dependencies]
dev = ["pytest>=8.0"]

[project.scripts]
ariadne = "ariadne.cli:app"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/ariadne"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

Implement `mint_uri`, enums, models, and `LLMMode` exactly as Interfaces prescribe. `NodeLabel` values: `Repository`, `Commit`, `Artifact`, `Pipeline`, `PipelineStage`, `IaCModule`, `CloudResource`, `NetworkBoundary`, `IAMPrincipal`, `IAMPolicy`, `ConfigSnapshot`, `LogicalService`. `EdgeType` values match Global Constraints list.

- [ ] **Step 4: Run tests — expect PASS**

Run: `uv sync --extra dev && uv run pytest tests/test_uri.py tests/test_schema.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml README.md src/ariadne tests/test_uri.py tests/test_schema.py
git commit -m "feat: scaffold ariadne with URI minting and core schema"
```

---

### Task 2: Property graph store

**Files:**
- Create: `src/ariadne/graph/__init__.py`, `src/ariadne/graph/store.py`, `tests/test_graph_store.py`
- Test: `tests/test_graph_store.py`

**Interfaces:**
- Consumes: `GraphNode`, `GraphEdge`, `NodeLabel`, `EdgeType` from Task 1
- Produces:
  - `PropertyGraphStore` with:
    - `upsert_node(node: GraphNode) -> None`
    - `upsert_edge(edge: GraphEdge) -> None`
    - `get_node(node_id: str) -> GraphNode | None`
    - `get_node_by_uri(canonical_uri: str) -> GraphNode | None`
    - `neighbors(node_id: str, edge_types: set[EdgeType] | None = None, direction: str = "out") -> list[GraphNode]`
    - `subgraph(node_ids: set[str]) -> PropertyGraphStore`
    - `node_count() -> int` / `edge_count() -> int`

- [ ] **Step 1: Write failing test**

```python
# tests/test_graph_store.py
from datetime import datetime, timezone
from ariadne.graph.store import PropertyGraphStore
from ariadne.schema import GraphNode, GraphEdge, NodeLabel, EdgeType
from ariadne.provenance import Provenance
from ariadne.uri import mint_uri

def _prov():
    return Provenance("t://a", "0.1.0", datetime.now(timezone.utc), 1.0)

def test_upsert_and_lookup_by_uri():
    g = PropertyGraphStore()
    uri = mint_uri("aws", "1", "lambda", "api")
    n = GraphNode("n1", NodeLabel.CLOUD_RESOURCE, uri, {"resource_type": "AWS::Lambda::Function"}, _prov(), datetime.now(timezone.utc), None)
    g.upsert_node(n)
    assert g.get_node_by_uri(uri).id == "n1"
    assert g.node_count() == 1

def test_neighbors_filtered_by_edge_type():
    g = PropertyGraphStore()
    now = datetime.now(timezone.utc)
    a = GraphNode("a", NodeLabel.IAC_MODULE, mint_uri("iac", "mod", "a"), {}, _prov(), now, None)
    b = GraphNode("b", NodeLabel.CLOUD_RESOURCE, mint_uri("aws", "1", "s3", "b"), {}, _prov(), now, None)
    c = GraphNode("c", NodeLabel.CLOUD_RESOURCE, mint_uri("aws", "1", "s3", "c"), {}, _prov(), now, None)
    g.upsert_node(a); g.upsert_node(b); g.upsert_node(c)
    g.upsert_edge(GraphEdge("e1", EdgeType.PROVISIONS, "a", "b", {}, _prov()))
    g.upsert_edge(GraphEdge("e2", EdgeType.ROUTES_TO, "b", "c", {}, _prov()))
    neigh = g.neighbors("a", edge_types={EdgeType.PROVISIONS}, direction="out")
    assert [n.id for n in neigh] == ["b"]
```

- [ ] **Step 2: Run test — expect FAIL**

Run: `uv run pytest tests/test_graph_store.py -v`
Expected: FAIL (module missing)

- [ ] **Step 3: Implement `PropertyGraphStore`** using networkx `MultiDiGraph`; store full `GraphNode`/`GraphEdge` objects as node/edge attributes; index `canonical_uri → node_id`.

- [ ] **Step 4: Run tests — expect PASS**

Run: `uv run pytest tests/test_graph_store.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/ariadne/graph tests/test_graph_store.py
git commit -m "feat: add in-memory labeled property graph store"
```

---

### Task 3: Bitemporal document store

**Files:**
- Create: `src/ariadne/temporal/__init__.py`, `src/ariadne/temporal/store.py`, `tests/test_temporal_store.py`
- Test: `tests/test_temporal_store.py`

**Interfaces:**
- Consumes: nothing beyond stdlib/pydantic
- Produces:
  - `BitemporalDocumentStore(db_path: str | Path)`
  - `put(canonical_uri: str, payload: dict, valid_from: datetime, valid_to: datetime | None, tx_time: datetime | None = None) -> str` (returns snapshot id)
  - `get_at(canonical_uri: str, at: datetime) -> dict | None` — document whose `valid_from <= at` and (`valid_to is None` or `at < valid_to`), choosing latest `tx_time`
  - `history(canonical_uri: str) -> list[dict]` ordered by `valid_from`

Schema SQL:
```sql
CREATE TABLE IF NOT EXISTS snapshots (
  id TEXT PRIMARY KEY,
  canonical_uri TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  valid_from TEXT NOT NULL,
  valid_to TEXT,
  tx_time TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_snapshots_uri_valid ON snapshots(canonical_uri, valid_from, tx_time);
```

- [ ] **Step 1: Write failing test**

```python
# tests/test_temporal_store.py
from datetime import datetime, timezone, timedelta
from ariadne.temporal.store import BitemporalDocumentStore

def test_point_in_time_reconstruction(tmp_path):
    store = BitemporalDocumentStore(tmp_path / "t.db")
    uri = "urn:ecaskp:aws:1:s3:bucket"
    t0 = datetime(2024, 1, 1, tzinfo=timezone.utc)
    t1 = datetime(2024, 6, 1, tzinfo=timezone.utc)
    store.put(uri, {"version": 1}, valid_from=t0, valid_to=t1)
    store.put(uri, {"version": 2}, valid_from=t1, valid_to=None)
    assert store.get_at(uri, t0 + timedelta(days=1))["version"] == 1
    assert store.get_at(uri, t1 + timedelta(days=1))["version"] == 2
    assert len(store.history(uri)) == 2
```

- [ ] **Step 2: Run — expect FAIL**

Run: `uv run pytest tests/test_temporal_store.py -v`

- [ ] **Step 3: Implement store** with UUID snapshot ids; store datetimes as ISO-8601 UTC.

- [ ] **Step 4: Run — expect PASS**

- [ ] **Step 5: Commit**

```bash
git add src/ariadne/temporal tests/test_temporal_store.py
git commit -m "feat: add bitemporal document store for config snapshots"
```

---

### Task 4: Parser plugin interface + Terraform & CodePipeline parsers

**Files:**
- Create: `src/ariadne/ingest/__init__.py`, `src/ariadne/ingest/plugin.py`, `src/ariadne/ingest/terraform.py`, `src/ariadne/ingest/codepipeline.py`, `tests/test_plugin_contract.py`, `tests/test_terraform_parser.py`, `tests/test_codepipeline_parser.py`, `tests/fixtures/terraform_plan_s3.json`, `tests/fixtures/codepipeline_def.json`
- Test: listed tests

**Interfaces:**
- Consumes: `PropertyGraphStore`, schema types, `mint_uri`, `Provenance`
- Produces:
  - `IngestResult(nodes: list[GraphNode], edges: list[GraphEdge])`
  - Protocol `ParserPlugin` with `name: str`, `version: str`, `parse(raw: bytes | str, *, source_artifact: str) -> IngestResult`
  - `apply_ingest(store: PropertyGraphStore, result: IngestResult) -> None` upserts all nodes/edges
  - `TerraformPlanParser` — parses Terraform JSON plan `resource_changes[]`; for each change with `type`/`name`/`change.after`, emit `IaCModule` (one per source file/module address) and `CloudResource` nodes + `PROVISIONS` edges. Map common types: `aws_s3_bucket` → resource_type `AWS::S3::Bucket`, `aws_iam_role` → `AWS::IAM::Role`, `aws_security_group` → `AWS::EC2::SecurityGroup`. URI: `mint_uri("aws", account_id or "unknown", type, name)`.
  - `CodePipelineParser` — parses pipeline JSON with `pipeline.name`, `pipeline.roleArn`, `pipeline.stages[].name`, `actions[].configuration` (optional `ProjectName`/`BranchName`); emit `Pipeline`, `PipelineStage`, `IAMPrincipal` (from roleArn), edges `CONTAINS` (pipeline→stage), `BOUND_TO` omitted if no policy, and `ASSUMES_ROLE` not required; link role via property `execution_role_arn` on Pipeline and a `IAMPrincipal` node with edge type custom: use `BOUND_TO` only if policy present; otherwise store role as related via properties and create edge using a dedicated approach: emit `Pipeline` → create `IAMPrincipal` and connect with edge type — add `EdgeType` usage: store as properties on Pipeline AND create IAMPrincipal node; connect Pipeline to IAMPrincipal using a new edge only if already in enum — use `DEPLOYS` is wrong. **Use edge `ASSUMES_ROLE` from a synthetic pipeline principal to the role, OR attach `execution_role_uri` property.** Spec: create `IAMPrincipal` for the role and an edge from Pipeline to IAMPrincipal of type — **extend is forbidden mid-plan**. Solution: put `role_principal_id` in Pipeline properties and also upsert the `IAMPrincipal` node; analytics can join by property. Tests must assert principal node exists and pipeline.properties["execution_role_arn"] matches.

Fixture `tests/fixtures/terraform_plan_s3.json`:
```json
{
  "format_version": "1.2",
  "resource_changes": [
    {
      "address": "aws_s3_bucket.logs",
      "module_address": "",
      "mode": "managed",
      "type": "aws_s3_bucket",
      "name": "logs",
      "change": {
        "actions": ["create"],
        "after": {
          "bucket": "acme-logs",
          "tags": {"AccountId": "123456789012"}
        }
      }
    },
    {
      "address": "aws_iam_role.pipeline",
      "module_address": "",
      "mode": "managed",
      "type": "aws_iam_role",
      "name": "pipeline",
      "change": {
        "actions": ["create"],
        "after": {
          "name": "pipeline-role",
          "assume_role_policy": "{}"
        }
      }
    }
  ]
}
```

Fixture `tests/fixtures/codepipeline_def.json`:
```json
{
  "pipeline": {
    "name": "app-deploy",
    "roleArn": "arn:aws:iam::123456789012:role/pipeline-role",
    "stages": [
      {"name": "Source", "actions": [{"name": "Src", "configuration": {"BranchName": "main"}}]},
      {"name": "Build", "actions": [{"name": "Build", "configuration": {"ProjectName": "app-build"}}]},
      {"name": "Deploy", "actions": [{"name": "Deploy", "configuration": {}}]}
    ]
  }
}
```

- [ ] **Step 1: Write failing tests** asserting plugin protocol attributes, terraform emits ≥1 `IaCModule` + `CloudResource` + `PROVISIONS`, codepipeline emits `Pipeline` + 3 `PipelineStage` + `IAMPrincipal`, then `apply_ingest` increases store counts.

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement plugin + both parsers + fixtures + `apply_ingest`**

- [ ] **Step 4: Run — expect PASS**

Run: `uv run pytest tests/test_plugin_contract.py tests/test_terraform_parser.py tests/test_codepipeline_parser.py -v`

- [ ] **Step 5: Commit**

```bash
git add src/ariadne/ingest tests/test_plugin_contract.py tests/test_terraform_parser.py tests/test_codepipeline_parser.py tests/fixtures
git commit -m "feat: add ingest plugins for Terraform plans and CodePipeline"
```

---

### Task 5: Drift reconciliation

**Files:**
- Create: `src/ariadne/analytics/__init__.py`, `src/ariadne/analytics/drift.py`, `tests/test_drift.py`
- Test: `tests/test_drift.py`

**Interfaces:**
- Consumes: `PropertyGraphStore`, schema, temporal store optional
- Produces:
  - `reconcile_drift(store: PropertyGraphStore, *, declared_uri: str, actual_uri: str, declared_hash: str, actual_hash: str, provenance: Provenance) -> GraphEdge | None`
  - If hashes differ: ensure both nodes exist (or raise `KeyError` if missing); set `declared_hash`/`actual_hash` on the actual `CloudResource` properties; upsert `DRIFTED_FROM` edge from actual CloudResource → IaCModule (or declared CloudResource); edge properties include `attribute_diff` summary `{"declared_hash": ..., "actual_hash": ...}`; return the edge.
  - If hashes equal: remove existing `DRIFTED_FROM` between the pair if present; return `None`.
  - Helper `hash_payload(payload: dict) -> str` = sha256 of canonical JSON (`sort_keys=True`, separators=(`,`, `:`)).

- [ ] **Step 1: Write failing tests** for drift created when hashes differ, cleared when equal, and `hash_payload` stability.

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement drift module**

- [ ] **Step 4: Run — expect PASS**

- [ ] **Step 5: Commit**

```bash
git add src/ariadne/analytics/drift.py src/ariadne/analytics/__init__.py tests/test_drift.py
git commit -m "feat: reconcile IaC vs runtime drift as DRIFTED_FROM edges"
```

---

### Task 6: Blast-radius and reachability pathfinding

**Files:**
- Create: `src/ariadne/analytics/pathfinding.py`, `tests/test_pathfinding.py`
- Test: `tests/test_pathfinding.py`

**Interfaces:**
- Consumes: `PropertyGraphStore`, `EdgeType`
- Produces:
  - `blast_radius(store, start_id: str, max_hops: int = 4, edge_types: set[EdgeType] | None = None) -> set[str]` — BFS outbound (and inbound if `edge_types` includes network/IAM types? **Outbound only** along given types; default types: `{ROUTES_TO, READS_FROM, WRITES_TO, ALLOWS_INGRESS, ALLOWS_EGRESS, ASSUMES_ROLE, DEPLOYS, PROVISIONS}`)
  - `shortest_path(store, source_id: str, target_id: str, edge_types: set[EdgeType] | None = None) -> list[str] | None` — node id path inclusive
  - `reachable(store, source_id: str, target_id: str, max_hops: int = 4, edge_types: set[EdgeType] | None = None) -> bool`
  - Performance smoke: build a chain of 500 nodes with `ROUTES_TO`; assert `blast_radius(..., max_hops=4)` returns in under 250ms wall time (pytest timing; skip assertion under CI if env `ARIADNE_SKIP_PERF=1`).

- [ ] **Step 1: Write failing tests** for a small diamond graph (ingress → a → jewel, ingress → b → jewel), assert shortest path length, blast_radius within 2 hops, reachable true/false, and optional perf smoke.

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement pathfinding with networkx or manual BFS**

- [ ] **Step 4: Run — expect PASS**

- [ ] **Step 5: Commit**

```bash
git add src/ariadne/analytics/pathfinding.py tests/test_pathfinding.py
git commit -m "feat: add deterministic blast-radius and reachability pathfinding"
```

---

### Task 7: CLI + end-to-end smoke

**Files:**
- Create: `src/ariadne/cli.py`, `tests/test_cli.py`
- Modify: `README.md` (usage section)
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: all prior modules
- Produces Typer app `app` with commands:
  - `ariadne ingest terraform PLAN.json [--db PATH]` — parse, apply to in-memory graph, print node/edge counts as JSON `{"nodes": N, "edges": M}`
  - `ariadne ingest codepipeline DEF.json` — same
  - `ariadne drift --declared-uri URI --actual-uri URI --declared-hash H1 --actual-hash H2` — operates on a demo graph built from fixtures when `--demo` passed; print `{"drifted": true|false}`
  - `ariadne blast-radius START_URI --hops 4 --demo` — load terraform+synthetic routes demo, print sorted list of reachable URIs
  - Default working graph for `--demo`: parse terraform fixture, add `NetworkBoundary` internet node routing to the S3 resource via `ALLOWS_INGRESS` + `ROUTES_TO` as needed for blast-radius demo.

- [ ] **Step 1: Write failing CLI tests** using `typer.testing.CliRunner`:
  - ingest terraform fixture → exit 0, JSON contains nodes > 0
  - blast-radius --demo → exit 0

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement CLI + README usage**

- [ ] **Step 4: Run full suite**

Run: `uv run pytest -v`
Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add src/ariadne/cli.py tests/test_cli.py README.md
git commit -m "feat: add CLI for ingest, drift, and blast-radius demos"
```

---

## Spec coverage (self-review)

| Spec item | Task |
| --- | --- |
| Canonical URI minting | 1 |
| Core schema labels/edges (Phase 1 subset) | 1 |
| Labeled property graph | 2 |
| Bitemporal document store | 3 |
| Parser plugin interface (`NFR-EXT-01`) | 4 |
| Terraform IaC parsing (`FR-ING-02` subset) | 4 |
| AWS CodePipeline parsing (`FR-ING-03` subset) | 4 |
| Drift `DRIFTED_FROM` (`FR-ING-05`) | 5 |
| Blast-radius / reachability (`FR-SEC-01` subset) | 6 |
| LLM disabled default (`FR-LLM-01` / `NFR-SEC-01`) | 1 |
| CLI surface for local use | 7 |
| LeanIX / ontology / Pattern Library / OPA / GraphRAG | Deferred Phases 2–4 (explicitly out of scope) |
| AST/source parsers, CloudFormation/CDK, live AWS APIs | Deferred (plugin interface ready in Task 4) |

## Placeholder scan

No TBD/TODO steps; fixtures and signatures specified.

## Type consistency

`GraphNode`/`GraphEdge`/`Provenance`/`mint_uri`/`PropertyGraphStore`/`IngestResult`/`ParserPlugin` names are stable across tasks as defined in Task 1–4 Interfaces blocks.
