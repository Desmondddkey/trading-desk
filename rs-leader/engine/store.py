# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(HERE, "data", "rs.sqlite")

DEFAULT_SETTINGS = {
    "capital": 100000,
    "riskOverride": None,
    "rvolMin": 1.5,
    "adrMin": 5.0,
    "stopMaxPct": 1.5,
    "stopAdrMult": 0.5,
    "wickBodyMult": 2.0,
    "theme": "dark",
}


def connect():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    return con


def init():
    con = connect()
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS kv (
          k TEXT PRIMARY KEY,
          v TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS alerts (
          dedupe TEXT PRIMARY KEY,
          session TEXT NOT NULL,
          ticker TEXT NOT NULL,
          playbook TEXT NOT NULL,
          recorded_hkt TEXT NOT NULL,
          trigger_ts TEXT,
          gate_level TEXT NOT NULL,
          tier TEXT NOT NULL,
          status TEXT NOT NULL,
          payload TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS positions (
          id TEXT PRIMARY KEY,
          alert_dedupe TEXT,
          ticker TEXT NOT NULL,
          playbook TEXT NOT NULL,
          status TEXT NOT NULL,
          payload TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS focus_ext_alerts (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          session TEXT NOT NULL,
          ticker TEXT NOT NULL,
          kind TEXT NOT NULL,
          recorded_hkt TEXT NOT NULL,
          gate_level TEXT,
          payload TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS focus_ext_baseline (
          ticker TEXT PRIMARY KEY,
          ext REAL,
          session TEXT
        );
        """
    )
    if get_kv(con, "settings") is None:
        set_kv(con, "settings", DEFAULT_SETTINGS)
    if get_kv(con, "watchlist") is None:
        from .universe import WATCHLIST
        set_kv(con, "watchlist", list(WATCHLIST))
    con.commit()
    con.close()


def get_kv(con, key, default=None):
    row = con.execute("SELECT v FROM kv WHERE k=?", (key,)).fetchone()
    if not row:
        return default
    return json.loads(row["v"])


def set_kv(con, key, value):
    con.execute(
        "INSERT INTO kv(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
        (key, json.dumps(value, ensure_ascii=False)),
    )


def save_snapshot(snapshot: dict):
    con = connect()
    set_kv(con, "snapshot", snapshot)
    set_kv(con, "snapshot_saved_at", datetime.now(timezone.utc).isoformat())
    con.commit()
    con.close()


def load_snapshot():
    con = connect()
    snap = get_kv(con, "snapshot")
    con.close()
    return snap


def settings():
    con = connect()
    s = get_kv(con, "settings", dict(DEFAULT_SETTINGS))
    con.close()
    merged = dict(DEFAULT_SETTINGS)
    merged.update(s or {})
    return merged


def update_settings(patch: dict):
    con = connect()
    cur = get_kv(con, "settings", dict(DEFAULT_SETTINGS)) or dict(DEFAULT_SETTINGS)
    cur.update(patch)
    set_kv(con, "settings", cur)
    con.commit()
    con.close()
    return settings()


def watchlist():
    con = connect()
    wl = get_kv(con, "watchlist", [])
    con.close()
    return wl or []


def set_watchlist(items):
    clean = []
    for t in items:
        sym = str(t).strip().upper()
        if sym and sym not in clean:
            clean.append(sym)
    con = connect()
    set_kv(con, "watchlist", clean)
    con.commit()
    con.close()
    return clean


def insert_alert(row: dict) -> bool:
    """同一去重鍵只記一次。回傳是否新記錄。"""
    con = connect()
    try:
        con.execute(
            """INSERT INTO alerts(dedupe, session, ticker, playbook, recorded_hkt, trigger_ts,
               gate_level, tier, status, payload)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (
                row["dedupe"], row["session"], row["ticker"], row["playbook"],
                row["recorded_hkt"], row.get("trigger_ts"), row["gate_level"],
                row["tier"], row["status"], json.dumps(row["payload"], ensure_ascii=False),
            ),
        )
        con.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        con.close()


def upgrade_alert(dedupe: str, status: str, payload: dict, trigger_ts: str | None):
    con = connect()
    con.execute(
        "UPDATE alerts SET status=?, trigger_ts=?, payload=? WHERE dedupe=?",
        (status, trigger_ts, json.dumps(payload, ensure_ascii=False), dedupe),
    )
    con.commit()
    con.close()


def get_alert(dedupe: str):
    con = connect()
    row = con.execute("SELECT * FROM alerts WHERE dedupe=?", (dedupe,)).fetchone()
    con.close()
    if not row:
        return None
    item = dict(row)
    item["payload"] = json.loads(item["payload"])
    return item


def list_alerts():
    con = connect()
    rows = con.execute("SELECT * FROM alerts ORDER BY recorded_hkt DESC").fetchall()
    con.close()
    out = []
    for r in rows:
        item = dict(r)
        item["payload"] = json.loads(item["payload"])
        out.append(item)
    return out


def upsert_position(row: dict):
    con = connect()
    con.execute(
        """INSERT INTO positions(id, alert_dedupe, ticker, playbook, status, payload)
           VALUES(?,?,?,?,?,?)
           ON CONFLICT(id) DO UPDATE SET status=excluded.status, payload=excluded.payload""",
        (row["id"], row.get("alert_dedupe"), row["ticker"], row["playbook"], row["status"],
         json.dumps(row["payload"], ensure_ascii=False)),
    )
    con.commit()
    con.close()


def list_positions():
    con = connect()
    rows = con.execute("SELECT * FROM positions ORDER BY ticker").fetchall()
    con.close()
    out = []
    for r in rows:
        item = dict(r)
        item["payload"] = json.loads(item["payload"])
        out.append(item)
    return out


def focus_baseline():
    con = connect()
    rows = con.execute("SELECT ticker, ext, session FROM focus_ext_baseline").fetchall()
    con.close()
    return {r["ticker"]: {"ext": r["ext"], "session": r["session"]} for r in rows}


def save_focus_baseline(session: str, values: dict):
    con = connect()
    for ticker, ext in values.items():
        con.execute(
            """INSERT INTO focus_ext_baseline(ticker, ext, session) VALUES(?,?,?)
               ON CONFLICT(ticker) DO UPDATE SET ext=excluded.ext, session=excluded.session""",
            (ticker, ext, session),
        )
    con.commit()
    con.close()


def insert_focus_alert(row: dict):
    con = connect()
    con.execute(
        """INSERT INTO focus_ext_alerts(session, ticker, kind, recorded_hkt, gate_level, payload)
           VALUES(?,?,?,?,?,?)""",
        (row["session"], row["ticker"], row["kind"], row["recorded_hkt"], row.get("gate_level"),
         json.dumps(row.get("payload") or {}, ensure_ascii=False)),
    )
    con.commit()
    con.close()


def list_focus_alerts():
    con = connect()
    rows = con.execute("SELECT * FROM focus_ext_alerts ORDER BY id DESC").fetchall()
    con.close()
    out = []
    for r in rows:
        item = dict(r)
        item["payload"] = json.loads(item["payload"])
        out.append(item)
    return out
