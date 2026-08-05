import sqlite3
import json
from datetime import datetime
from typing import Optional

from .config import DB_PATH
from .models import CameraSighting, ShodanResult


SCHEMA = """
CREATE TABLE IF NOT EXISTS cameras (
    device_id  TEXT NOT NULL,
    ssid       TEXT,
    bssid      TEXT,
    first_seen TEXT,
    last_seen  TEXT,
    lat        REAL,
    lon        REAL,
    signal     REAL,
    channel    INTEGER,
    encryption TEXT,
    source     TEXT,
    device_type TEXT,
    raw_data   TEXT,
    PRIMARY KEY (device_id, source)
);

CREATE TABLE IF NOT EXISTS sightings (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT NOT NULL,
    timestamp TEXT,
    lat       REAL,
    lon       REAL,
    signal    REAL,
    channel   INTEGER,
    source    TEXT,
    raw_data  TEXT
);

CREATE TABLE IF NOT EXISTS shodan_results (
    ip         TEXT NOT NULL,
    port       INTEGER NOT NULL,
    transport  TEXT,
    lat        REAL,
    lon        REAL,
    hostnames  TEXT,
    org        TEXT,
    data       TEXT,
    timestamp  TEXT,
    source     TEXT DEFAULT 'shodan',
    PRIMARY KEY (ip, port)
);

CREATE TABLE IF NOT EXISTS scan_sessions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    source       TEXT,
    bounding_box TEXT,
    started      TEXT,
    completed    TEXT,
    results_count INTEGER DEFAULT 0,
    status       TEXT DEFAULT 'running'
);
"""


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


# ── Cameras ──────────────────────────────────────────────────────────────

def upsert_camera(s: CameraSighting):
    conn = get_conn()
    existing = conn.execute(
        "SELECT first_seen FROM cameras WHERE device_id = ? AND source = ?",
        (s.device_id, s.source),
    ).fetchone()

    if existing:
        conn.execute(
            """UPDATE cameras SET
               last_seen=?, lat=?, lon=?, signal=?, channel=?,
               encryption=?, raw_data=?, ssid=?, bssid=?,
               device_type=COALESCE(?, device_type)
               WHERE device_id=? AND source=?""",
            (s.last_seen.isoformat(), s.lat, s.lon, s.signal, s.channel,
             s.encryption, s.raw_data, s.ssid, s.bssid, s.device_type,
             s.device_id, s.source),
        )
    else:
        conn.execute(
            """INSERT INTO cameras
               (device_id, ssid, bssid, first_seen, last_seen, lat, lon,
                signal, channel, encryption, source, device_type, raw_data)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (s.device_id, s.ssid, s.bssid, s.first_seen.isoformat(),
             s.last_seen.isoformat(), s.lat, s.lon, s.signal, s.channel,
             s.encryption, s.source, s.device_type, s.raw_data),
        )

    conn.execute(
        """INSERT INTO sightings
           (device_id, timestamp, lat, lon, signal, channel, source, raw_data)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (s.device_id, s.last_seen.isoformat(), s.lat, s.lon,
         s.signal, s.channel, s.source, s.raw_data),
    )
    conn.commit()
    conn.close()


def get_cameras(source: Optional[str] = None, limit: int = 1000) -> list[dict]:
    conn = get_conn()
    if source:
        rows = conn.execute(
            "SELECT * FROM cameras WHERE source = ? ORDER BY last_seen DESC LIMIT ?",
            (source, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM cameras ORDER BY last_seen DESC LIMIT ?",
            (limit,),
        ).fetchall()
    conn.close()
    cols = ["device_id", "ssid", "bssid", "first_seen", "last_seen",
            "lat", "lon", "signal", "channel", "encryption",
            "source", "device_type", "raw_data"]
    return [dict(zip(cols, r)) for r in rows]


# ── Shodan ────────────────────────────────────────────────────────────────

def upsert_shodan(r: ShodanResult):
    conn = get_conn()
    conn.execute(
        """INSERT OR REPLACE INTO shodan_results
           (ip, port, transport, lat, lon, hostnames, org, data, timestamp, source)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (r.ip, r.port, r.transport, r.lat, r.lon,
         json.dumps(r.hostnames), r.org, r.data,
         r.timestamp.isoformat(), r.source),
    )
    conn.commit()
    conn.close()


def get_shodan_results(limit: int = 1000) -> list[dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM shodan_results ORDER BY timestamp DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    cols = ["ip", "port", "transport", "lat", "lon", "hostnames",
            "org", "data", "timestamp", "source"]
    return [dict(zip(cols, r)) for r in rows]


# ── Scan sessions ─────────────────────────────────────────────────────────

def start_scan(source: str, bounding_box: Optional[str] = None) -> int:
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO scan_sessions (source, bounding_box, started, status) VALUES (?, ?, ?, 'running')",
        (source, bounding_box, datetime.utcnow().isoformat()),
    )
    session_id = cur.lastrowid
    if session_id is None:
        raise RuntimeError("failed to create scan session")
    conn.commit()
    conn.close()
    return session_id


def finish_scan(session_id: int, count: int, status: str = "completed"):
    conn = get_conn()
    conn.execute(
        "UPDATE scan_sessions SET completed=?, results_count=?, status=? WHERE id=?",
        (datetime.utcnow().isoformat(), count, status, session_id),
    )
    conn.commit()
    conn.close()


def get_recent_scans(limit: int = 10) -> list[dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM scan_sessions ORDER BY started DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    cols = ["id", "source", "bounding_box", "started", "completed",
            "results_count", "status"]
    return [dict(zip(cols, r)) for r in rows]


# ── Stats ─────────────────────────────────────────────────────────────────

def get_stats(source: Optional[str] = None) -> dict:
    conn = get_conn()
    where = "WHERE source = ?" if source else ""
    params = (source,) if source else ()

    total = conn.execute(
        f"SELECT COUNT(*) FROM cameras {where}", params
    ).fetchone()[0]

    by_type = conn.execute(
        f"SELECT device_type, COUNT(*) FROM cameras {where} GROUP BY device_type", params
    ).fetchall()

    recent = conn.execute(
        f"SELECT COUNT(*) FROM cameras WHERE last_seen >= datetime('now', '-7 days') {where.replace('WHERE', 'AND') if source else ''}",
        params if source else (),
    ).fetchone()[0]

    conn.close()
    return {"total_cameras": total, "by_type": dict(by_type), "last_7_days": recent}
