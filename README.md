# Ariadne

![Ariadne hero banner](docs/assets/logo.svg)

**Enterprise Configuration, Architecture & Security Knowledge Platform (ECASKP) — Phase 1 deterministic core.**

Graph-backed tracking for configuration, Terraform/CodePipeline ingest, drift reconciliation, and blast-radius pathfinding. LLM integration defaults to **disabled** (`LLMMode.DISABLED`).

[Documentation hub](docs/README.md) · [GitHub Pages showcase](docs/index.html) · [User manual](docs/usermanual/README.md)

## Visual architecture

![Architecture overview](docs/assets/examples/architecture-overview.svg)

## Quickstart

```bash
uv sync --extra dev
uv run ariadne ingest terraform tests/fixtures/terraform_plan_s3.json
uv run ariadne blast-radius urn:ecaskp:network:internet --hops 4 --demo
uv run pytest -v
```

## Capabilities (Phase 1)

| Area | Surface |
| --- | --- |
| Schema / URI | `mint_uri`, frozen `GraphNode` / `GraphEdge`, provenance |
| Graph | `PropertyGraphStore` (networkx) |
| Temporal | `BitemporalDocumentStore` (SQLite) |
| Ingest | Terraform plan + CodePipeline plugins |
| Analytics | `reconcile_drift`, `blast_radius` / `shortest_path` |
| CLI | `ingest`, `drift`, `blast-radius`, `impact`, `graph` |

## Docs map

| Doc | Description |
| --- | --- |
| [docs/purpose.md](docs/purpose.md) | Problem, tenets, threat model |
| [docs/architecture.md](docs/architecture.md) | Layers & schema |
| [docs/running.md](docs/running.md) | Install & CLI |
| [docs/how-to.md](docs/how-to.md) | Recipes |
| [docs/usermanual/](docs/usermanual/README.md) | User manual |
| [docs/TESTING.md](docs/TESTING.md) | Test guide |
| [docs/EVIDENCE.md](docs/EVIDENCE.md) | Captured evidence |

Regenerate brand graphics: `python3 scripts/render-graphics.py`

## Development

```bash
scripts/ci.sh                          # tests, build, CLI smoke test
git config core.hooksPath .githooks    # once per clone: run it before every push
```
