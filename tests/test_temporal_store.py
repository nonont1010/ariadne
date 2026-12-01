from datetime import datetime, timedelta, timezone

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