import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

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


def test_get_at_prefers_latest_tx_time_in_overlapping_valid_window(tmp_path):
    store = BitemporalDocumentStore(tmp_path / "t.db")
    uri = "urn:ecaskp:aws:1:s3:bucket"
    valid_from = datetime(2024, 1, 1, tzinfo=timezone.utc)
    valid_to = datetime(2024, 12, 31, tzinfo=timezone.utc)
    at = datetime(2024, 6, 1, tzinfo=timezone.utc)
    tx_early = datetime(2024, 1, 2, 10, 0, 0, tzinfo=timezone.utc)
    tx_late = datetime(2024, 1, 2, 12, 0, 0, tzinfo=timezone.utc)
    store.put(
        uri,
        {"version": "early"},
        valid_from=valid_from,
        valid_to=valid_to,
        tx_time=tx_early,
    )
    store.put(
        uri,
        {"version": "late"},
        valid_from=valid_from,
        valid_to=valid_to,
        tx_time=tx_late,
    )
    assert store.get_at(uri, at)["version"] == "late"


def test_put_rejects_duplicate_snapshot_identity(tmp_path):
    store = BitemporalDocumentStore(tmp_path / "t.db")
    uri = "urn:ecaskp:aws:1:s3:bucket"
    valid_from = datetime(2024, 1, 1, tzinfo=timezone.utc)
    tx_time = datetime(2024, 1, 2, tzinfo=timezone.utc)
    store.put(uri, {"version": 1}, valid_from=valid_from, valid_to=None, tx_time=tx_time)
    with pytest.raises(sqlite3.IntegrityError):
        store.put(uri, {"version": 2}, valid_from=valid_from, valid_to=None, tx_time=tx_time)