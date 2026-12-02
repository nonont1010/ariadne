import hashlib
import json
from datetime import datetime, timezone

import pytest

from ariadne.analytics.drift import hash_payload, reconcile_drift
from ariadne.graph.store import PropertyGraphStore
from ariadne.provenance import Provenance
from ariadne.schema import EdgeType, GraphEdge, GraphNode, NodeLabel
from ariadne.uri import mint_uri


def _prov() -> Provenance:
    return Provenance(
        source_artifact="t://drift",
        parser_version="0.1.0",
        ingested_at=datetime.now(timezone.utc),
        confidence_score=1.0,
    )


def _iac_module(node_id: str, uri_suffix: str) -> GraphNode:
    now = datetime.now(timezone.utc)
    return GraphNode(
        id=node_id,
        label=NodeLabel.IAC_MODULE,
        canonical_uri=mint_uri("iac", "terraform", uri_suffix, "abc"),
        properties={},
        provenance=_prov(),
        valid_from=now,
        valid_to=None,
    )


def _cloud_resource(node_id: str, uri_suffix: str) -> GraphNode:
    now = datetime.now(timezone.utc)
    return GraphNode(
        id=node_id,
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=mint_uri("aws", "111", "s3", uri_suffix),
        properties={"resource_type": "AWS::S3::Bucket"},
        provenance=_prov(),
        valid_from=now,
        valid_to=None,
    )


def test_hash_payload_is_stable_under_key_order():
    a = {"z": 1, "a": {"y": 2, "b": 3}}
    b = {"a": {"b": 3, "y": 2}, "z": 1}
    assert hash_payload(a) == hash_payload(b)
    canonical = json.dumps(a, sort_keys=True, separators=(",", ":"))
    assert hash_payload(a) == hashlib.sha256(canonical.encode()).hexdigest()


def test_reconcile_drift_creates_drifted_from_when_hashes_differ():
    store = PropertyGraphStore()
    iac = _iac_module("mod", "root")
    actual = _cloud_resource("bucket", "my-bucket")
    store.upsert_node(iac)
    store.upsert_node(actual)

    prov = _prov()
    edge = reconcile_drift(
        store,
        declared_uri=iac.canonical_uri,
        actual_uri=actual.canonical_uri,
        declared_hash="declared-aaa",
        actual_hash="actual-bbb",
        provenance=prov,
    )

    assert edge is not None
    assert edge.provenance == prov
    assert edge.type == EdgeType.DRIFTED_FROM
    assert edge.source_id == "bucket"
    assert edge.target_id == "mod"
    assert edge.properties["attribute_diff"] == {
        "declared_hash": "declared-aaa",
        "actual_hash": "actual-bbb",
    }
    assert store.edge_count() == 1
    neigh = store.neighbors("bucket", edge_types={EdgeType.DRIFTED_FROM}, direction="out")
    assert [n.id for n in neigh] == ["mod"]

    updated = store.get_node("bucket")
    assert updated.properties["declared_hash"] == "declared-aaa"
    assert updated.properties["actual_hash"] == "actual-bbb"


def test_reconcile_drift_clears_edge_when_hashes_equal():
    store = PropertyGraphStore()
    iac = _iac_module("mod", "root")
    actual = _cloud_resource("bucket", "my-bucket")
    store.upsert_node(iac)
    store.upsert_node(actual)
    reconcile_drift(
        store,
        declared_uri=iac.canonical_uri,
        actual_uri=actual.canonical_uri,
        declared_hash="h1",
        actual_hash="h2",
        provenance=_prov(),
    )
    assert store.edge_count() == 1

    result = reconcile_drift(
        store,
        declared_uri=iac.canonical_uri,
        actual_uri=actual.canonical_uri,
        declared_hash="same",
        actual_hash="same",
        provenance=_prov(),
    )
    assert result is None
    assert store.edge_count() == 0


def test_reconcile_drift_clears_custom_drift_edge_id_when_hashes_equal():
    store = PropertyGraphStore()
    iac = _iac_module("mod", "root")
    actual = _cloud_resource("bucket", "my-bucket")
    store.upsert_node(iac)
    store.upsert_node(actual)
    store.upsert_edge(
        GraphEdge(
            id="custom-drift-edge-id",
            type=EdgeType.DRIFTED_FROM,
            source_id=actual.id,
            target_id=iac.id,
            properties={},
            provenance=_prov(),
        )
    )
    assert store.edge_count() == 1

    result = reconcile_drift(
        store,
        declared_uri=iac.canonical_uri,
        actual_uri=actual.canonical_uri,
        declared_hash="same",
        actual_hash="same",
        provenance=_prov(),
    )
    assert result is None
    assert store.edge_count() == 0
    neigh = store.neighbors(
        actual.id, edge_types={EdgeType.DRIFTED_FROM}, direction="out"
    )
    assert neigh == []


def test_reconcile_drift_raises_when_node_missing():
    store = PropertyGraphStore()
    iac = _iac_module("mod", "root")
    store.upsert_node(iac)
    with pytest.raises(KeyError, match="actual"):
        reconcile_drift(
            store,
            declared_uri=iac.canonical_uri,
            actual_uri=mint_uri("aws", "111", "s3", "missing"),
            declared_hash="a",
            actual_hash="b",
            provenance=_prov(),
        )


def test_reconcile_drift_target_declared_cloud_resource():
    store = PropertyGraphStore()
    declared = _cloud_resource("declared", "declared-bucket")
    actual = _cloud_resource("actual", "live-bucket")
    store.upsert_node(declared)
    store.upsert_node(actual)

    prov = _prov()
    edge = reconcile_drift(
        store,
        declared_uri=declared.canonical_uri,
        actual_uri=actual.canonical_uri,
        declared_hash="x",
        actual_hash="y",
        provenance=prov,
    )
    assert edge is not None
    assert edge.provenance == prov
    assert edge.source_id == "actual"
    assert edge.target_id == "declared"


def _artifact(node_id: str, uri_suffix: str) -> GraphNode:
    now = datetime.now(timezone.utc)
    return GraphNode(
        id=node_id,
        label=NodeLabel.ARTIFACT,
        canonical_uri=mint_uri("artifact", "repo", "path", uri_suffix),
        properties={},
        provenance=_prov(),
        valid_from=now,
        valid_to=None,
    )


def test_reconcile_drift_rejects_non_cloud_resource_actual():
    store = PropertyGraphStore()
    iac = _iac_module("mod", "root")
    wrong_actual = _iac_module("not-resource", "other")
    store.upsert_node(iac)
    store.upsert_node(wrong_actual)
    with pytest.raises(ValueError, match="actual node must be CloudResource"):
        reconcile_drift(
            store,
            declared_uri=iac.canonical_uri,
            actual_uri=wrong_actual.canonical_uri,
            declared_hash="a",
            actual_hash="b",
            provenance=_prov(),
        )


def test_reconcile_drift_rejects_invalid_declared_label():
    store = PropertyGraphStore()
    declared = _artifact("art", "main.tf")
    actual = _cloud_resource("bucket", "my-bucket")
    store.upsert_node(declared)
    store.upsert_node(actual)
    with pytest.raises(ValueError, match="declared node must be IaCModule or CloudResource"):
        reconcile_drift(
            store,
            declared_uri=declared.canonical_uri,
            actual_uri=actual.canonical_uri,
            declared_hash="a",
            actual_hash="b",
            provenance=_prov(),
        )