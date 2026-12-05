# -*- coding: utf-8 -*-
"""ap_blocks_notion.py — 把 A+ 區塊記錄寫入 Notion（database「🎯 A+ 區塊雷達」）

Desmond 2026-12-05：「記錄底既資料開一個新 NOTION FILE 幫我記錄」

原則：
  · 憑證只由 trading-os/.env 讀（NOTION_API_KEY / NOTION_PAGE_ID），唔經對話
  · 第一次跑會喺根頁建立 database；之後只 upsert（同名 row 更新，唔會重複）
  · 失敗要出聲，唔准靜靜當成功（Missing ≠ Zero）
"""
from __future__ import annotations

import io
import json
import os
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = r"C:/Users/rain0/trading-os/.env"
API = "https://api.notion.com/v1"
VER = {"Notion-Version": "2022-06-28"}
TITLE = "🎯 A+ 區塊雷達"


def _env() -> dict:
    env = {}
    if os.path.exists(ENV):
        for ln in io.open(ENV, encoding="utf-8").read().splitlines():
            if "=" in ln and not ln.strip().startswith("#"):
                k, v = ln.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    for k in ("NOTION_API_KEY", "NOTION_PAGE_ID"):
        if not env.get(k):
            raise SystemExit(f"缺少 {k}（放喺 {ENV}）")
    # 環境變數優先
    for k in ("NOTION_API_KEY", "NOTION_PAGE_ID"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    return env


def api(env, method, path, body=None, tries=3):
    h = {"Authorization": f"Bearer {env['NOTION_API_KEY']}",
         "Content-Type": "application/json", **VER}
    last = ""
    for i in range(tries):
        r = requests.request(method, API + path, headers=h,
                             data=json.dumps(body) if body else None, timeout=30)
        if r.status_code < 400:
            return r.json()
        last = f"{r.status_code} {r.text[:300]}"
        if r.status_code in (429, 500, 502, 503):
            time.sleep(2 * (i + 1))
            continue
        break
    raise RuntimeError(f"Notion {method} {path} → {last}")


def ensure_db(env) -> str:
    kids = api(env, "GET", f"/blocks/{env['NOTION_PAGE_ID']}/children?page_size=100")
    for b in kids.get("results", []):
        if b.get("type") == "child_database":
            t = (b.get("child_database") or {}).get("title") or ""
            if TITLE in t:
                return b["id"]
    props = {
        "名稱": {"title": {}},
        "週": {"rich_text": {}},
        "日期": {"date": {}},
        "區塊": {"rich_text": {}},
        "類型": {"select": {"options": [{"name": "行業", "color": "blue"}]}},
        "出現日數": {"number": {"format": "number"}},
        "累計A+": {"number": {"format": "number"}},
        "最新A+": {"number": {"format": "number"}},
        "名單": {"rich_text": {}},
    }
    db = api(env, "POST", "/databases", {
        "parent": {"type": "page_id", "page_id": env["NOTION_PAGE_ID"]},
        "title": [{"type": "text", "text": {"content": TITLE}}],
        "properties": props,
    })
    return db["id"]


def _rt(s: str):
    return {"rich_text": [{"type": "text", "text": {"content": str(s)[:1900]}}]}


def upsert(env, db_id: str, week: str, rows: list[dict]) -> tuple[int, int]:
    created = updated = 0
    for row in rows:
        key = f"{week} · {row['block']}"
        q = api(env, "POST", f"/databases/{db_id}/query", {
            "filter": {"property": "名稱", "title": {"equals": key}},
            "page_size": 1})
        props = {
            "名稱": {"title": [{"type": "text", "text": {"content": key}}]},
            "週": _rt(week),
            "日期": {"date": {"start": row["date"]}},
            "區塊": _rt(row["block"]),
            "類型": {"select": {"name": "行業"}},
            "出現日數": {"number": row["days"]},
            "累計A+": {"number": row["total"]},
            "最新A+": {"number": row["last_n"]},
            "名單": _rt(", ".join(row.get("tickers") or [])),
        }
        hit = q.get("results") or []
        if hit:
            api(env, "PATCH", f"/pages/{hit[0]['id']}", {"properties": props})
            updated += 1
        else:
            api(env, "POST", "/pages",
                {"parent": {"database_id": db_id}, "properties": props})
            created += 1
        time.sleep(0.34)          # Notion 限流：3 req/s
    return created, updated


def push(rows: list[dict], week: str) -> str:
    env = _env()
    db = ensure_db(env)
    c, u = upsert(env, db, week, rows)
    return f"Notion：新增 {c}、更新 {u}｜database {db}"


if __name__ == "__main__":
    print("請由 ap_blocks_weekly.py 呼叫（需要 rows）", file=sys.stderr)
    sys.exit(2)
