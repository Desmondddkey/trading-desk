# -*- coding: utf-8 -*-
"""RS Leader Tracker 後端。前端只讀 cache。"""
from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

from engine import compute, definitions, store

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(HERE, "public")
HKT = ZoneInfo("Asia/Hong_Kong")
ET = ZoneInfo("America/New_York")

STATE = {
    "refreshing": False,
    "progress": "",
    "error": None,
    "lastOk": None,
}
LOCK = threading.Lock()


def refresh(reason="manual"):
    with LOCK:
        if STATE["refreshing"]:
            return
        STATE["refreshing"] = True
        STATE["progress"] = reason
        STATE["error"] = None
    try:
        def progress(msg):
            STATE["progress"] = msg
            print(msg, flush=True)

        snap = compute.build(progress)
        store.save_snapshot(snap)
        STATE["lastOk"] = snap.get("generatedHkt")
        STATE["progress"] = "完成"
    except Exception as exc:  # noqa: BLE001
        STATE["error"] = str(exc)
        STATE["progress"] = "失敗，保留舊數據"
        print("refresh failed", exc, flush=True)
    finally:
        STATE["refreshing"] = False


def stale():
    snap = store.load_snapshot()
    if not snap:
        return True
    try:
        gen = datetime.fromisoformat(snap["generatedAt"])
    except Exception:
        return True
    age = (datetime.now(gen.tzinfo) - gen).total_seconds()
    now_et = datetime.now(ET)
    minutes = now_et.hour * 60 + now_et.minute
    open_now = now_et.weekday() < 5 and 9 * 60 + 30 <= minutes < 16 * 60
    return age > (300 if open_now else 6 * 3600)


def scheduler():
    last_full = None
    last_focus_bucket = None
    while True:
        try:
            now = datetime.now(HKT)
            stamp = now.strftime("%Y-%m-%d %H:%M")
            # 開市前星期一至五 20:30 HKT；收市後星期二至六 05:30 HKT
            if now.weekday() < 5 and now.hour == 20 and now.minute == 30 and last_full != stamp:
                refresh("開市前完整更新")
                last_full = stamp
            if now.weekday() in (1, 2, 3, 4, 5) and now.hour == 5 and now.minute == 30 and last_full != stamp:
                refresh("收市後完整更新")
                last_full = stamp
            et = datetime.now(ET)
            open_now = et.weekday() < 5 and 9 * 60 + 30 <= et.hour * 60 + et.minute < 16 * 60
            if open_now and stale() and not STATE["refreshing"]:
                refresh("盤中更新")
            bucket = et.strftime("%Y-%m-%d %H:") + str(et.minute // 15)
            if open_now and bucket != last_focus_bucket and not STATE["refreshing"]:
                refresh("FOCUS EXT 15 分鐘")
                last_focus_bucket = bucket
        except Exception as exc:  # noqa: BLE001
            print("scheduler", exc, flush=True)
        time.sleep(20)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=PUBLIC, **kwargs)

    def log_message(self, fmt, *args):
        print("[%s] %s" % (self.log_date_time_string(), fmt % args), flush=True)

    def _json(self, code, payload):
        raw = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            return {}
        return json.loads(self.rfile.read(n).decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/desk":
            if stale() and not STATE["refreshing"]:
                threading.Thread(target=refresh, args=("開 app 過期自動更新",), daemon=True).start()
            snap = store.load_snapshot()
            self._json(200, {
                "snapshot": snap,
                "refreshing": STATE["refreshing"],
                "progress": STATE["progress"],
                "error": STATE["error"],
                "stale": stale(),
            })
            return
        if parsed.path == "/api/definitions":
            self._json(200, definitions.DEFS)
            return
        if parsed.path == "/api/metric":
            q = parse_qs(parsed.query)
            key = (q.get("name") or [""])[0]
            self._json(200, definitions.DEFS.get(key) or {"name": key, "note": "未有獨立定義頁"})
            return
        if parsed.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/settings":
            body = self._read()
            allowed = {}
            cur = store.settings()
            ranges = {
                "capital": (0.01, 1e12),
                "rvolMin": (0.5, 5),
                "adrMin": (0.5, 15),
                "stopMaxPct": (0.2, 10),
                "stopAdrMult": (0.1, 3),
                "wickBodyMult": (0.5, 10),
            }
            for k, (lo, hi) in ranges.items():
                if k in body and body[k] is not None:
                    v = float(body[k])
                    if not (lo <= v <= hi) and k != "capital":
                        self._json(400, {"error": f"{k} 超出範圍"})
                        return
                    if k == "capital" and v <= 0:
                        self._json(400, {"error": "本金要 > 0"})
                        return
                    allowed[k] = v
            if "riskOverride" in body:
                allowed["riskOverride"] = None if body["riskOverride"] in ("", None) else float(body["riskOverride"])
            if "theme" in body and body["theme"] in ("dark", "light"):
                allowed["theme"] = body["theme"]
            saved = store.update_settings(allowed)
            threading.Thread(target=refresh, args=("設定已改，重算",), daemon=True).start()
            self._json(200, saved)
            return
        if parsed.path == "/api/watchlist":
            body = self._read()
            items = body.get("items")
            if not isinstance(items, list):
                self._json(400, {"error": "items 要係名單"})
                return
            saved = store.set_watchlist(items)
            threading.Thread(target=refresh, args=("watchlist 已改，重算",), daemon=True).start()
            self._json(200, {"items": saved})
            return
        self._json(404, {"error": "unknown"})


def main():
    store.init()
    if store.load_snapshot() is None or stale():
        threading.Thread(target=refresh, args=("啟動更新",), daemon=True).start()
    threading.Thread(target=scheduler, daemon=True).start()
    port = int(os.environ.get("PORT", "8787"))
    httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"RS Leader Tracker http://127.0.0.1:{port}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
