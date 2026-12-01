from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path


def _to_utc_iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.isoformat()


_SCHEMA = """
CREATE TABLE IF NOT EXISTS snapshots (
  id TEXT PRIMARY KEY,
  canonical_uri TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  valid_from TEXT NOT NULL,
  valid_to TEXT,
  tx_time TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_snapshots_uri_valid ON snapshots(canonical_uri, valid_from, tx_time);
-- Snapshot identity: one row per (uri, validity window, transaction time).
-- SQLite UNIQUE treats NULLs as distinct, so coalesce open-ended valid_to to ''.
CREATE UNIQUE INDEX IF NOT EXISTS idx_snapshots_identity
  ON snapshots(canonical_uri, valid_from, COALESCE(valid_to, ''), tx_time);
"""


class BitemporalDocumentStore:
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        self._conn = sqlite3.connect(self._db_path)
        self._conn.executescript(_SCHEMA)

    def put(
        self,
        canonical_uri: str,
        payload: dict,
        valid_from: datetime,
        valid_to: datetime | None,
        tx_time: datetime | None = None,
    ) -> str:
        snapshot_id = str(uuid.uuid4())
        if tx_time is None:
            tx_time = datetime.now(timezone.utc)
        self._conn.execute(
            """
            INSERT INTO snapshots (id, canonical_uri, payload_json, valid_from, valid_to, tx_time)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                snapshot_id,
                canonical_uri,
                json.dumps(payload),
                _to_utc_iso(valid_from),
                _to_utc_iso(valid_to) if valid_to is not None else None,
                _to_utc_iso(tx_time),
            ),
        )
        self._conn.commit()
        return snapshot_id

    def get_at(self, canonical_uri: str, at: datetime) -> dict | None:
        at_iso = _to_utc_iso(at)
        row = self._conn.execute(
            """
            SELECT payload_json FROM snapshots
            WHERE canonical_uri = ?
              AND valid_from <= ?
              AND (valid_to IS NULL OR ? < valid_to)
            ORDER BY tx_time DESC
            LIMIT 1
            """,
            (canonical_uri, at_iso, at_iso),
        ).fetchone()
        if row is None:
            return None
        return json.loads(row[0])

    def history(self, canonical_uri: str) -> list[dict]:
        rows = self._conn.execute(
            """
            SELECT payload_json FROM snapshots
            WHERE canonical_uri = ?
            ORDER BY valid_from ASC
            """,
            (canonical_uri,),
        ).fetchall()
        return [json.loads(row[0]) for row in rows]