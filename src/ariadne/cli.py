from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import typer

from ariadne.analytics.drift import reconcile_drift
from ariadne.analytics.impact import assess_impact
from ariadne.analytics.pathfinding import blast_radius, dependents
from ariadne.graph.persistence import NoHistoryError, open_graph, read_graph
from ariadne.graph.store import PropertyGraphStore
from ariadne.ingest.codepipeline import CodePipelineParser
from ariadne.ingest.plugin import apply_ingest
from ariadne.ingest.terraform import TerraformPlanParser
from ariadne.ingest.terraform_changes import planned_changes
from ariadne.provenance import Provenance
from ariadne.schema import EdgeType, GraphEdge, GraphNode, NodeLabel
from ariadne.temporal.store import BitemporalDocumentStore
from ariadne.data import read_demo_terraform_plan_bytes
from ariadne.uri import mint_uri

app = typer.Typer(help="Ariadne ECASKP Phase 1 CLI")
ingest_app = typer.Typer(help="Ingest artifacts into the property graph")
app.add_typer(ingest_app, name="ingest")

_AT_HELP = "Use the graph as it was at this ISO 8601 time (UTC unless it has an offset)"
_INTERNET_URI = mint_uri("network", "internet")


def _cli_provenance(source_artifact: str) -> Provenance:
    return Provenance(
        source_artifact=source_artifact,
        parser_version="0.1.0",
        ingested_at=datetime.now(timezone.utc),
        confidence_score=1.0,
    )


def _emit_json(data: object) -> None:
    typer.echo(json.dumps(data, separators=(",", ":")))


def build_demo_graph(
    fixture_path: Path | None = None,
    *,
    source_artifact: str = "tf://ariadne/demo.tfplan",
) -> PropertyGraphStore:
    raw = (
        fixture_path.read_bytes()
        if fixture_path is not None
        else read_demo_terraform_plan_bytes()
    )
    parser = TerraformPlanParser()
    result = parser.parse(raw, source_artifact=source_artifact)
    store = PropertyGraphStore()
    apply_ingest(store, result)

    s3 = next(
        (
            n
            for n in result.nodes
            if n.label == NodeLabel.CLOUD_RESOURCE
            and n.properties.get("resource_type") == "AWS::S3::Bucket"
        ),
        None,
    )
    if s3 is None:
        raise typer.BadParameter("demo terraform fixture has no S3 bucket resource")

    now = datetime.now(timezone.utc)
    prov = _cli_provenance("ariadne://demo/network")
    internet = GraphNode(
        id="network:internet",
        label=NodeLabel.NETWORK_BOUNDARY,
        canonical_uri=_INTERNET_URI,
        properties={"name": "internet"},
        provenance=prov,
        valid_from=now,
        valid_to=None,
    )
    store.upsert_node(internet)
    for idx, edge_type in enumerate((EdgeType.ALLOWS_INGRESS, EdgeType.ROUTES_TO), start=1):
        store.upsert_edge(
            GraphEdge(
                id=f"demo:internet:s3:{idx}",
                type=edge_type,
                source_id=internet.id,
                target_id=s3.id,
                properties={},
                provenance=prov,
            )
        )
    return store


def _apply_ingest_file(
    parser_name: str,
    path: Path,
    *,
    db: Path | None = None,
) -> tuple[PropertyGraphStore, list[str], list[str]]:
    raw = path.read_bytes()
    source = f"{parser_name}://{path.resolve()}"
    if parser_name == "terraform":
        parser = TerraformPlanParser()
    else:
        parser = CodePipelineParser()

    result = parser.parse(raw, source_artifact=source)
    if db is None:
        store = PropertyGraphStore()
        removed = apply_ingest(store, result)
    else:
        with _db_errors(db), open_graph(db) as store:
            removed = apply_ingest(store, result)
        temporal = BitemporalDocumentStore(db)
        stamp = datetime.now(timezone.utc)
        for node in result.nodes:
            temporal.put(
                node.canonical_uri,
                dict(node.properties),
                valid_from=stamp,
                valid_to=None,
                tx_time=stamp,
            )

    return store, result.unresolved, removed


def _report_ingest(store: PropertyGraphStore, unresolved: list[str], removed: list[str]) -> None:
    report: dict = {"nodes": store.node_count(), "edges": store.edge_count()}
    if unresolved:
        report["unresolved"] = unresolved
    if removed:
        report["removed"] = removed
    _emit_json(report)


@contextmanager
def _db_errors(db: Path) -> Iterator[None]:
    """Report an unusable database as a usage error."""
    try:
        yield
    except sqlite3.Error as exc:
        raise typer.BadParameter(f"cannot use {db} as an Ariadne graph: {exc}") from exc
    except NoHistoryError as exc:
        raise typer.BadParameter(f"{db}: {exc}") from exc


def _parse_time(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError as exc:
        raise typer.BadParameter(f"not an ISO 8601 time: {value!r}") from exc
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def _read_saved(db: Path, at: str | None = None) -> PropertyGraphStore:
    moment = _parse_time(at)
    with _db_errors(db):
        return read_graph(db, at=moment)


@contextmanager
def _writable_graph(db: Path | None, demo: bool) -> Iterator[PropertyGraphStore]:
    if demo == (db is not None):
        raise typer.BadParameter("pass exactly one of --db or --demo")
    if db is None:
        yield build_demo_graph()
        return
    with _db_errors(db), open_graph(db) as store:
        yield store


@ingest_app.command("terraform")
def ingest_terraform(
    plan: Path = typer.Argument(..., exists=True, readable=True, dir_okay=False),
    db: Path | None = typer.Option(None, "--db", help="SQLite file to save the graph and snapshots to"),
) -> None:
    """Parse a Terraform plan JSON file and report graph counts."""
    _report_ingest(*_apply_ingest_file("terraform", plan, db=db))


@ingest_app.command("codepipeline")
def ingest_codepipeline(
    definition: Path = typer.Argument(..., exists=True, readable=True, dir_okay=False),
    db: Path | None = typer.Option(None, "--db", help="SQLite file to save the graph and snapshots to"),
) -> None:
    """Parse a CodePipeline definition JSON file and report graph counts."""
    _report_ingest(*_apply_ingest_file("codepipeline", definition, db=db))


@app.command("drift")
def drift(
    declared_uri: str = typer.Option(..., "--declared-uri"),
    actual_uri: str = typer.Option(..., "--actual-uri"),
    declared_hash: str = typer.Option(..., "--declared-hash"),
    actual_hash: str = typer.Option(..., "--actual-hash"),
    demo: bool = typer.Option(False, "--demo", help="Use demo graph from terraform fixture"),
    db: Path | None = typer.Option(
        None, "--db", exists=True, dir_okay=False, help="Graph saved by ingest --db"
    ),
) -> None:
    """Reconcile declared vs actual configuration drift."""
    with _writable_graph(db, demo) as store:
        try:
            edge = reconcile_drift(
                store,
                declared_uri=declared_uri,
                actual_uri=actual_uri,
                declared_hash=declared_hash,
                actual_hash=actual_hash,
                provenance=_cli_provenance("ariadne://cli/drift"),
            )
        except (KeyError, ValueError) as exc:
            raise typer.BadParameter(str(exc.args[0])) from exc
    _emit_json({"drifted": edge is not None})


@app.command("blast-radius")
def blast_radius_cmd(
    start_uri: str = typer.Argument(..., help="Canonical URI of the blast-radius start node"),
    hops: int = typer.Option(4, "--hops"),
    show_dependents: bool = typer.Option(
        False, "--dependents", help="List what depends on the start node instead"
    ),
    demo: bool = typer.Option(False, "--demo", help="Use demo graph from terraform fixture"),
    db: Path | None = typer.Option(
        None, "--db", exists=True, dir_okay=False, help="Graph saved by ingest --db (read only)"
    ),
    at: str | None = typer.Option(None, "--at", help=_AT_HELP),
) -> None:
    """Compute reachable nodes within hop limit from a start URI."""
    if demo == (db is not None):
        raise typer.BadParameter("pass exactly one of --db or --demo")
    if demo and at is not None:
        raise typer.BadParameter("--at needs --db")
    store = build_demo_graph() if db is None else _read_saved(db, at)
    start = store.get_node_by_uri(start_uri)
    if start is None:
        raise typer.BadParameter(f"unknown start URI: {start_uri!r}")

    search = dependents if show_dependents else blast_radius
    reached_ids = search(store, start.id, max_hops=hops)
    _emit_json(
        sorted(
            node.canonical_uri
            for nid in reached_ids
            if (node := store.get_node(nid)) is not None
        )
    )


@app.command("graph")
def graph_cmd(
    db: Path = typer.Option(
        ..., "--db", exists=True, dir_okay=False, help="Graph saved by ingest --db (read only)"
    ),
    at: str | None = typer.Option(None, "--at", help=_AT_HELP),
) -> None:
    """Print the saved nodes and edges, now or at an earlier time."""
    store = _read_saved(db, at)
    uri_of = {node.id: node.canonical_uri for node in store.nodes()}
    nodes = [
        {"uri": n.canonical_uri, "label": n.label, "properties": n.properties} for n in store.nodes()
    ]
    edges = [
        {"type": e.type, "source": uri_of[e.source_id], "target": uri_of[e.target_id]}
        for e in store.edges()
    ]
    _emit_json(
        {
            "nodes": sorted(nodes, key=lambda n: n["uri"]),
            "edges": sorted(edges, key=lambda e: (e["source"], e["type"], e["target"])),
        }
    )


@app.command("impact")
def impact_cmd(
    plan: Path = typer.Argument(..., exists=True, readable=True, dir_okay=False),
    hops: int = typer.Option(4, "--hops"),
    db: Path | None = typer.Option(
        None, "--db", exists=True, dir_okay=False, help="Graph saved by ingest --db (read only)"
    ),
) -> None:
    """List the resources a Terraform plan changes and what depends on them."""
    raw = plan.read_bytes()
    store = _read_saved(db) if db is not None else PropertyGraphStore()
    known = {node.canonical_uri for node in store.nodes()} if db is not None else None
    # The plan is overlaid in memory only: new resources and edges count, nothing is saved.
    # Nothing is removed either: what depends on a deleted resource is the question.
    planned = TerraformPlanParser().parse(raw, source_artifact=f"terraform://{plan.resolve()}")
    apply_ingest(store, planned, remove=False)
    _emit_json(assess_impact(store, planned_changes(json.loads(raw)), max_hops=hops, known=known))
