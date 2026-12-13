"""Snapshot history in local SQLite (stdlib)."""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

DEFAULT_DB = Path.home() / ".subnetpulse" / "snapshots.db"


def _conn(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS snapshots "
        "(ts REAL, netuid INTEGER, payload TEXT)"
    )
    return conn


def save_snapshot(rows: list[dict], db_path: Path = DEFAULT_DB) -> float:
    ts = time.time()
    conn = _conn(db_path)
    conn.executemany(
        "INSERT INTO snapshots VALUES (?, ?, ?)",
        [(ts, r["netuid"], json.dumps(r)) for r in rows],
    )
    conn.commit()
    conn.close()
    return ts


def previous_snapshot(db_path: Path = DEFAULT_DB) -> list[dict]:
    """Most recent stored snapshot rows (empty if none)."""
    if not db_path.exists():
        return []
    conn = _conn(db_path)
    row = conn.execute("SELECT MAX(ts) FROM snapshots").fetchone()
    if not row or row[0] is None:
        conn.close()
        return []
    cur = conn.execute(
        "SELECT payload FROM snapshots WHERE ts = ?", (row[0],)
    )
    rows = [json.loads(p) for (p,) in cur.fetchall()]
    conn.close()
    return rows


def history(netuid: int, limit: int = 50,
            db_path: Path = DEFAULT_DB) -> list[tuple[float, dict]]:
    """Stored snapshots for one subnet, oldest first."""
    if not db_path.exists():
        return []
    conn = _conn(db_path)
    cur = conn.execute(
        "SELECT ts, payload FROM snapshots WHERE netuid = ? "
        "ORDER BY ts DESC LIMIT ?", (netuid, limit))
    rows = [(ts, json.loads(p)) for ts, p in cur.fetchall()]
    conn.close()
    return list(reversed(rows))


def snapshot_times(db_path: Path = DEFAULT_DB) -> list[float]:
    if not db_path.exists():
        return []
    conn = _conn(db_path)
    cur = conn.execute("SELECT DISTINCT ts FROM snapshots ORDER BY ts")
    times = [t for (t,) in cur.fetchall()]
    conn.close()
    return times
