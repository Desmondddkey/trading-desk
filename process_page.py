# -*- coding: utf-8 -*-
"""process_page.py — 每日流程（Jeff Sun 版）

Desmond 2026-10-24：
  「我想執到好似 Jeff 咁每日做一個流程 俾我充分了解當前嘅情況
   之後我就可以 9:30 去 ready」

Jeff Sun 嘅流程 = 一個決策漏斗，唔係一堆 page：
  ① 市場環境（5 燈）→ ② 廣度 → ③ 板塊 RS → ④ 候選
  → ⑤ 計劃（pivot/stop/size）→ ⑥ 9:30 READY

原則（寫死，唔准改）：
  · 環境 > setup：5 燈唔過，後面全部唔使睇
  · 計劃先於觸發：pivot/stop/size 寫好先算 ready
  · 冇 A+ = 0 單，唔硬做

數據源（全部係既有產物，唔自己再算一次）：
  output/daily_plan_card_<date>.txt   5 燈 + 風控參數
  output/today_six.json               regime / trade_cap / picks
  output/breadth_<date>.json          ADL / NNNL / %40MA
  output/group_rs_<date>.json         板塊 RS + 創新高家數
  output/rs_select_<date>.json        買入區候選
  sim_ledger/fleet/champion/equity.csv 錢
"""
import csv
import datetime
import glob
import html as _h
import io
import json
import os
import re
import sys

sys.path.insert(0, r"C:/Users/rain0/trading-os")

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = r"C:/Users/rain0/trading-os/output"
CHAMP = r"C:/Users/rain0/trading-os/sim_ledger/fleet/champion"


def _newest(pat):
    fs = sorted(glob.glob(os.path.join(DATA, pat)))
    return fs[-1] if fs else None


def _esc(v):
    return _h.escape(str(v)) if v is not None else ""


def _num(v, d=1):
    try:
        return f"{float(v):,.{d}f}"
    except (TypeError, ValueError):
        return "—"


CSS = """
.pf-h{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:0 0 4px}
.pf-h h2{margin:0;font-size:20px}
.pf-sub{font-size:11.5px;opacity:.66}
.pf-step{border-left:4px solid rgba(128,128,128,.35);padding:10px 14px;
  margin:12px 0;border-radius:0 10px 10px 0;background:rgba(128,128,128,.05)}
.pf-step.ok{border-left-color:#22c55e}
.pf-step.warn{border-left-color:#f59e0b}
.pf-step.bad{border-left-color:#ef4444}
.pf-dec{width:100%;border-collapse:collapse;font-size:12.5px;text-align:left}
.pf-dec td{padding:4px 6px;border-bottom:1px solid rgba(128,128,128,.12);
  text-align:left}
.pf-dec td:first-child{width:74px;font-weight:700;opacity:.8;white-space:nowrap}
.pf-dec td:nth-child(2){width:64px}
.pf-dec .why{opacity:.7;font-size:11.5px}
.ex-idx{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:6px 0 9px}
.ex-card{border:1px solid rgba(128,128,128,.3);border-radius:8px;padding:7px 9px;
  background:rgba(128,128,128,.05)}
.ex-card .tk{font-size:12.5px;font-weight:800;letter-spacing:.02em}
.ex-card .ph{font-size:11.5px;font-weight:700;margin:1px 0 3px}
.ex-card .row{font-size:10.5px;opacity:.82}
.ex-card .row b{font-weight:800}
@media(max-width:700px){.ex-idx{grid-template-columns:1fr}}
.ex-bar{display:flex;height:12px;border-radius:6px;overflow:hidden;
  background:rgba(128,128,128,.15);margin:6px 0 5px}
.ex-bar>i{display:block;height:100%}
.ex-legend{display:flex;flex-wrap:wrap;gap:10px;font-size:10.5px;opacity:.8;margin-bottom:8px}
.ex-legend em{font-style:normal;font-weight:800}
.ex-tbl{width:100%;border-collapse:collapse;font-size:11.5px;
  font-variant-numeric:tabular-nums}
.ex-tbl th{text-align:left;font-size:10px;font-weight:700;opacity:.55;
  padding:4px;border-bottom:1px solid rgba(128,128,128,.3)}
.ex-tbl td{padding:3px 4px;border-bottom:1px solid rgba(128,128,128,.1)}
.ex-tbl tr:hover td{background:rgba(249,115,22,.05)}
@media(max-width:700px){.ex-tbl th:nth-child(6),.ex-tbl td:nth-child(6),
  .ex-tbl th:nth-child(7),.ex-tbl td:nth-child(7){display:none}}
.pf-step h3{margin:0 0 6px;font-size:14px;display:flex;gap:8px;
  align-items:baseline;flex-wrap:wrap}
.pf-step h3 small{font-weight:400;font-size:10.5px;opacity:.6}
.pf-row{display:flex;gap:10px;align-items:baseline;padding:3px 0;
  font-size:12.5px;flex-wrap:wrap}
.pf-row b{min-width:8.5em;font-weight:700;opacity:.85}
.pf-tag{font-size:10px;padding:1px 7px;border-radius:999px;font-weight:800}
.pf-tag.g{background:rgba(34,197,94,.18);color:#22c55e;border:1px solid rgba(34,197,94,.5)}
.pf-tag.r{background:rgba(239,68,68,.16);color:#ef4444;border:1px solid rgba(239,68,68,.5)}
.pf-tag.y{background:rgba(245,158,11,.16);color:#f59e0b;border:1px solid rgba(245,158,11,.5)}
.pf-verdict{font-size:17px;font-weight:800;margin:6px 0 2px}
.pf-list{margin:6px 0 0;padding-left:20px;font-size:12.5px;line-height:1.85}
.pf-note{font-size:11.5px;opacity:.62;margin-top:6px;line-height:1.7}
.pf-cands{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}
.pf-cand{font-size:11.5px;padding:2px 8px;border-radius:6px;
  border:1px solid rgba(128,128,128,.3);font-weight:700;
  text-decoration:none;cursor:pointer;display:inline-block}
a.pf-cand:hover{filter:brightness(1.12)}
.pf-cand.buy{background:#f97316;border-color:#f97316;color:#fff}
.pf-bar{height:9px;border-radius:999px;background:rgba(128,128,128,.18);
  position:relative;width:100%;max-width:280px}
.pf-bar>span{display:block;height:100%;border-radius:999px;transition:width .2s}
.pf-bar>i{position:absolute;top:-3px;bottom:-3px;width:2px;
  background:rgba(215,215,215,.85);border-radius:1px;transform:translateX(-1px)}
.pf-mini2 th.sortable{cursor:pointer;user-select:none}
.pf-mini2 th.sortable:hover{opacity:.9}
.pf-mini2 .arr{font-size:8px;opacity:.5;margin-left:3px}
.pf-mini2 table{width:100%;border-collapse:collapse;font-size:12px}
.pf-mini2 th{text-align:left;font-size:10px;letter-spacing:.04em;opacity:.55;
  font-weight:800;padding:4px 6px;border-bottom:1px solid rgba(148,163,184,.25);
  white-space:nowrap}
.pf-mini2 td{padding:4px 6px;border-bottom:1px solid rgba(148,163,184,.1);
  font-variant-numeric:tabular-nums;white-space:nowrap}
.pf-mini2 td.n,.pf-mini2 th.n{text-align:right}
.pf-mini{display:inline-block;width:56px;height:5px;border-radius:3px;
  background:rgba(128,128,128,.18);vertical-align:2px;margin:0 6px}
.pf-mini i{display:block;height:5px;border-radius:3px}
.pf-big{margin:12px 0 14px}
.pf-big .top{display:flex;justify-content:space-between;gap:14px;
  align-items:baseline;flex-wrap:wrap}
.pf-big .lab{font-size:10.5px;letter-spacing:.06em;font-weight:700;opacity:.66}
.pf-big .zn{font-size:11.5px;font-weight:800}
.pf-big .num{font-size:34px;font-weight:800;line-height:1.05;margin:2px 0 4px}
.pf-big .bar{position:relative;height:10px;border-radius:999px;background:rgba(128,128,128,.16);overflow:hidden;}
.pf-big .bar span{position:absolute;top:0;bottom:0}
.pf-big .bar:after{content:'';position:absolute;left:50%;top:-2px;bottom:-2px;width:1px;background:rgba(148,163,184,.55)}
  position:relative;width:100%}
.pf-big .bar>span{display:block;height:100%;border-radius:999px}
.pf-big .desc{font-size:10.5px;opacity:.62;margin-top:5px;line-height:1.5}
.pf-sub2{margin:14px 0 4px;font-size:10.5px;letter-spacing:.05em;
  text-transform:uppercase;opacity:.5;font-weight:700}
.pf-brow{display:grid;grid-template-columns:92px 60px minmax(150px,300px) 1fr;
  gap:12px;align-items:center;padding:6px 0;font-size:12.5px}
.pf-brow .nm{font-weight:700;opacity:.92}
.pf-tvsym{color:inherit;text-decoration:none;cursor:pointer;
  border-bottom:1px dotted rgba(128,128,128,.55)}
.pf-tvsym:hover{color:#f97316;border-bottom-color:#f97316}
.pf-brow .vv{font-variant-numeric:tabular-nums;font-weight:800;text-align:right}
.pf-brow .bw{display:flex;justify-content:center}
.pf-brow .nt{font-size:10.5px;opacity:.72;line-height:1.4;white-space:normal}
@media(max-width:720px){
  .pf-brow{grid-template-columns:84px 54px 1fr;grid-template-areas:"nm vv bw" "nt nt nt"}
  .pf-brow .nt{grid-area:nt;margin-top:2px}
}
"""


def _parse_card(path):
    """由每日卡抽 5 燈 + 風控參數"""
    if not path or not os.path.exists(path):
        return dict(lights=[], risks=[], day="", raw="")
    txt = io.open(path, encoding="utf-8", errors="replace").read()
    day = ""
    m = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(path))
    if m:
        day = m.group(1)
    lights = []
    for line in txt.split("\n"):
        s = line.strip()
        if not s:
            continue
        if not re.match(r"^[🔴🟢🔔⚠️🟡]", s):
            continue
        if not re.search(r"入市|價格行為|新高|動能", s):
            continue
        ok = "🟢" in s
        # 抽出主標題（第一個 ｜ 之前）
        head = re.sub(r"^[^\w（(]*", "", s.split("｜")[0]).strip()
        note = s.split("｜", 1)[1].strip() if "｜" in s else ""
        lights.append(dict(ok=ok, head=head, note=note))
    risks = []
    for line in txt.split("\n"):
        m = re.match(r"^\s*\d+\.\s*([A-Z][A-Z0-9.]{0,5})\s*(?:入|entry)\s*"
                     r"([\d.]+)\s*[｜|]\s*(?:止|stop)\s*([\d.]+)(.*)$", line.strip())
        if m:
            risks.append(dict(sym=m.group(1), entry=float(m.group(2)),
                              stop=float(m.group(3)), rest=m.group(4).strip()))
    return dict(lights=lights, risks=risks, day=day, raw=txt)


def _breadth():
    p = _newest("breadth_*.json")
    if not p:
        return {}
    try:
        d = json.load(io.open(p, encoding="utf-8"))
        return dict(asof=(d.get("as_of") or "")[:10],
                    adl=(d.get("adl") or {}).get("value"),
                    nnnl=(d.get("nnnl") or {}).get("value"),
                    pct40=d.get("pct40ma"),
                    lsr=d.get("ls_ratio_proxy"),
                    regime=d.get("regime"),
                    posture=((d.get("posture") or {}) or {}).get("posture"),
                    spy=d.get("spy_close"))
    except Exception:                                         # noqa: BLE001
        return {}


def _groups():
    p = _newest("group_rs_*.json")
    if not p:
        return dict(rows=[], n_new=None, total=None, trend="")
    try:
        d = json.load(io.open(p, encoding="utf-8"))
        return dict(rows=d.get("rows") or [],
                    n_new=d.get("new_high_count"),
                    total=d.get("groups_total"),
                    trend=d.get("trend") or "")
    except Exception:                                         # noqa: BLE001
        return dict(rows=[], n_new=None, total=None, trend="")


def _six():
    p = os.path.join(DATA, "today_six.json")
    if not os.path.exists(p):
        return {}
    try:
        return json.load(io.open(p, encoding="utf-8"))
    except Exception:                                         # noqa: BLE001
        return {}


def _rs_buybox():
    p = _newest("rs_select_*.json")
    if not p:
        return [], 0
    try:
        d = json.load(io.open(p, encoding="utf-8"))
        rows = d.get("rows") or []
        box = [r for r in rows if r.get("in_buy_box")]
        return box, d.get("n_buy_box_all") or len(box)
    except Exception:                                         # noqa: BLE001
        return [], 0


def _champion():
    eq = os.path.join(CHAMP, "equity.csv")
    nav, day = None, ""
    if os.path.exists(eq):
        try:
            with io.open(eq, encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            if rows:
                nav = float(rows[-1].get("equity") or 0)
                day = rows[-1].get("date") or ""
        except Exception:                                     # noqa: BLE001
            pass
    return nav, day



# ── 廣度 bar + 更新時間（Desmond 2026-10-24：「加返條 BAR + MMTW/MMFI」）──
def _regime_live():
    """讀 docs/regime_live.json（market_regime 產物）—— 唔自己再算"""
    p = os.path.join(HERE, "docs", "regime_live.json")
    if not os.path.exists(p):
        return {}
    try:
        return json.load(io.open(p, encoding="utf-8"))
    except Exception:                                         # noqa: BLE001
        return {}


def _bar(pct, color="#f59e0b", mid=None):
    """橫向 bar；mid = 中線（牛熊分界）。有中線你先一眼睇到偏多定偏空。"""
    pct = max(0.0, min(100.0, float(pct or 0)))
    tick = ("" if mid is None
            else '<i style="left:%.1f%%"></i>' % max(0.0, min(100.0, float(mid))))
    return ('<div class="pf-bar"><span style="width:%.1f%%;background:%s">'
            '</span>%s</div>' % (pct, color, tick))


def _tone(v, lo=40, hi=60):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return "#9ca3af", "—"
    if x >= hi:
        return "#22c55e", "強"
    if x >= lo:
        return "#f59e0b", "中性"
    return "#ef4444", "弱"


def _next_update():
    """site-auto-rebuild = 08:50 + 23:50 HKT"""
    now = datetime.datetime.now()
    slots = [now.replace(hour=8, minute=50, second=0, microsecond=0),
             now.replace(hour=23, minute=50, second=0, microsecond=0)]
    for s in slots:
        if s > now:
            return s
    return slots[0] + datetime.timedelta(days=1)


# ── EXT 階段分析（RS Alpha v9.0 日線部分）────────────────────────────
RS_ALPHA = r"C:/Users/rain0/trading-os/output/rs_alpha_latest.json"
PHASE_ORDER = ["EXPANSION 7+", "NO NEW RISK 4-7", "GREEN 0-4",
               "RESET -2/0", "RESET -4/-2", "DEEP <-4"]
PHASE_COL = {"EXPANSION 7+": "#ef4444", "NO NEW RISK 4-7": "#f97316",
             "GREEN 0-4": "#22c55e", "RESET -2/0": "#38bdf8",
             "RESET -4/-2": "#6366f1", "DEEP <-4": "#94a3b8"}



def _alpha_map():
    import io, json, os
    if not os.path.exists(RS_ALPHA):
        return {}
    try:
        d = json.load(io.open(RS_ALPHA, encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        return {}
    return {r.get("sym"): r for r in (d.get("rows") or [])}


def _streak():
    """Champion 帳本尾段連續蝕幾多單（漸進式持倉：連蝕 3 停手）。"""
    import io, json, os
    p = r"C:/Users/rain0/trading-os/sim_ledger/fleet/champion/trades.jsonl"
    if not os.path.exists(p):
        return None
    rs = []
    for ln in io.open(p, encoding="utf-8"):
        try:
            j = json.loads(ln)
            rs.append(float(j.get("r") or 0))
        except Exception:                                      # noqa: BLE001
            continue
    n = 0
    for r in reversed(rs):
        if r < 0:
            n += 1
        else:
            break
    return n


def _chip(v):
    col = {"GO": "#22c55e", "WATCH": "#f59e0b", "NO-GO": "#ef4444"}.get(v, "#94a3b8")
    return (f'<span style="color:{col};font-weight:800;white-space:nowrap">'
            f'{v}</span>')


PF_SORT_JS = """
<script>
function pfSort(th,i){
  var tb=th.closest('table').tBodies[0];
  var rows=Array.prototype.slice.call(tb.rows);
  var dir=th.dataset.dir==='asc'?-1:1;
  th.dataset.dir=dir===1?'desc':'asc';
  rows.sort(function(a,b){
    var x=parseFloat(a.cells[i].dataset.v), y=parseFloat(b.cells[i].dataset.v);
    if(isNaN(x))x=-1e9; if(isNaN(y))y=-1e9;
    return (y-x)*dir;
  });
  rows.forEach(function(r){tb.appendChild(r);});
}
</script>
"""


def _idle_days(last_day):
    """由最後成交日到今日，數工作日（用嚟講「已停手 N 日」，唔好扮停更）。"""
    try:
        d0 = datetime.date.fromisoformat(str(last_day)[:10])
    except Exception:                                         # noqa: BLE001
        return ""
    d1 = datetime.date.today()
    n = 0
    d = d0
    while d < d1:
        d += datetime.timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    if n <= 0:
        return ""
    return f"（已停手 {n} 個交易日；NAV 每晚更新）"


def _ex_grade(r):
    """EXT 階段表嘅 SETUP 評分（A+ 最高）。只用表內已有數字。"""
    x = r.get("atrx")
    if x is None:
        return "—", 0
    if x > 4:
        return "D", 0
    pts = 3 if 0 <= x <= 2 else 2
    rs = r.get("rs_rating")
    if rs is not None:
        pts += 3 if rs >= 95 else (2 if rs >= 90 else (1 if rs >= 80 else 0))
    if str(r.get("launch") or "").startswith("READY"):
        pts += 1
    if r.get("alpha") and not r.get("lead_weak"):
        pts += 1
    return ("A+" if pts >= 7 else "A" if pts >= 5
            else "B" if pts >= 3 else "C"), pts


def _gcol(g):
    return {"A+": "#a855f7", "A": "#22c55e", "B": "#f59e0b",
            "C": "#94a3b8", "D": "#ef4444"}.get(g, "#94a3b8")


def _ext_phase():
    import io
    import json
    import os
    if not os.path.exists(RS_ALPHA):
        return ('<div class="pf-step"><h3>🧪 EXT 階段（RS Alpha v9）</h3>'
                '<div class="pf-dim">DATA_UNAVAILABLE — 未跑 rs_alpha.py</div></div>')
    try:
        d = json.load(io.open(RS_ALPHA, encoding="utf-8"))
    except Exception as e:                                     # noqa: BLE001
        return (f'<div class="pf-step"><h3>🧪 EXT 階段（RS Alpha v9）</h3>'
                f'<div class="pf-dim">讀唔到：{type(e).__name__}</div></div>')

    rows = d.get("rows") or []
    if not rows:
        return ('<div class="pf-step"><h3>🧪 EXT 階段（RS Alpha v9）</h3>'
                '<div class="pf-dim">今日冇數據</div></div>')

    cnt = {k: 0 for k in PHASE_ORDER}
    for r in rows:
        cnt[r.get("phase")] = cnt.get(r.get("phase"), 0) + 1
    tot = sum(cnt.values()) or 1

    P = [PF_SORT_JS,'<div class="pf-step"><h3>🧪 EXT 階段（RS Alpha v9）'
         f'<small>{len(rows)} 隻｜資料 {_esc(d.get("as_of"))}｜'
         'EXT＝距 50MA 嘅 ATR 倍數｜大盤 SPY／QQQ／IWM 用同一把尺</small></h3>']

    # ── 大盤指數（SPY / QQQ / IWM）同一套 EXT 階段 ──
    idx = d.get("indices") or []
    if idx:
        P.append('<div class="ex-idx">')
        for r in idx:
            col = PHASE_COL.get(r.get("phase"), "#94a3b8")
            tk = r.get("sym") or ""
            P.append(
                f'<div class="ex-card" style="border-color:{col}66">'
                f'<div class="tk"><a class="tv" data-sym="{_esc(tk)}" '
                f'href="https://www.tradingview.com/chart/?symbol={_esc(tk)}" '
                f'target="_blank" rel="noopener">{_esc(tk)}</a></div>'
                f'<div class="ph" style="color:{col}">{_esc(r.get("phase"))}</div>'
                f'<div class="row">EXT <b>{_num(r.get("atrx"), 2)}</b>'
                f'　距MA {_num(r.get("ma_dist"), 2)}%'
                f'　ATR% {_num(r.get("atr_pct"), 2)}</div>'
                '</div>')
        P.append('</div>')

    # 階段分佈條
    P.append('<div class="ex-bar">')
    for k in PHASE_ORDER:
        if not cnt.get(k):
            continue
        w = cnt[k] / tot * 100
        P.append(f'<i style="width:{w:.1f}%;background:{PHASE_COL[k]}" '
                 f'title="{k} {cnt[k]} 隻"></i>')
    P.append('</div><div class="ex-legend">')
    P.append("".join(
        f'<span><b style="color:{PHASE_COL[k]}">■</b> {k} <em>{cnt[k]}</em></span>'
        for k in PHASE_ORDER if cnt.get(k)))
    P.append('</div>')

    # 表：按階段順序，再按 RS 降序
    # ── SETUP 評分（2026-10-24 Desmond：「欠缺 SETUP 評分 最高質量為 A+」）──
    #   只用現有欄位計分，唔引入新數據。原則：冇 A+ = 0 單，唔硬做。
    def _grade(r):
        pts, hard = 0, False
        x = r.get("atrx")
        if x is not None:
            if 0 <= x <= 2:
                pts += 3          # 貼近 50MA＝最佳入場區
            elif 2 < x <= 4:
                pts += 1          # 可接受
            elif x > 7:
                hard = True       # 極端延伸，結構性否定
        rs = r.get("rs_rating") or 0
        pts += 3 if rs >= 95 else (2 if rs >= 90 else (1 if rs >= 80 else 0))
        if r.get("alpha") and not r.get("lead_weak"):
            pts += 2              # α 穩健
        t = (r.get("t_state") or "").upper()
        if t.startswith("CONFIRMED"):
            pts += 2
        elif t.startswith("FAILED"):
            hard = True
        elif t.startswith("T"):
            pts += 1
        ph = (r.get("phase") or "").upper()
        if ph.startswith("GREEN"):
            pts += 1
        elif ph.startswith("EXPANSION"):
            hard = True
        elif ph.startswith("NO NEW RISK"):
            pts -= 1
        if (r.get("launch") or "").upper() in ("BUILD", "NH"):
            pts += 1
        if r.get("nh_age") is not None and r["nh_age"] <= 3:
            pts += 1
        if hard:
            return "D", pts
        if pts >= 12:
            return "A+", pts
        if pts >= 9:
            return "A", pts
        if pts >= 6:
            return "B", pts
        return "C", pts

    rows = sorted(rows, key=lambda r: (
        PHASE_ORDER.index(r["phase"]) if r.get("phase") in PHASE_ORDER else 9,
        -(r.get("rs_rating") or 0)))
    P.append('<table class="ex-tbl"><thead><tr>'
             '<th>代號</th><th>評分</th><th>階段</th><th>EXT</th><th>RS</th>'
             '<th>α</th><th>Launch</th><th>NH</th><th>T</th>'
             '</tr></thead><tbody>')
    # ★ 2026-10-28 Desmond：EXT 階段只顯示 B 評分以上，且 EXT 0–4
    rows = [r for r in rows
            if _ex_grade(r)[0] in ("A+", "A", "B")
            and isinstance(r.get("atrx"), (int, float))
            and 0 <= float(r["atrx"]) <= 4]
    for r in rows:
        ph = r.get("phase")
        col = PHASE_COL.get(ph, "#94a3b8")
        tk = r.get("sym") or ""
        alpha = r.get("alpha")
        a_txt = ("穩健" if alpha and not r.get("lead_weak")
                 else ("轉弱" if alpha else "未確認"))
        a_col = ("#22c55e" if alpha and not r.get("lead_weak")
                 else ("#f59e0b" if alpha else "#94a3b8"))
        t = r.get("t_state") or "WAIT"
        t_col = ("#22c55e" if t.startswith("CONFIRMED") else
                 "#ef4444" if t.startswith("FAILED") else
                 "#38bdf8" if t.startswith("T") else "#94a3b8")
        P.append(
            '<tr>'
            f'<td><a class="tv" data-sym="{_esc(tk)}" '
            f'href="https://www.tradingview.com/chart/?symbol={_esc(tk)}" '
            f'target="_blank" rel="noopener">{_esc(tk)}</a></td>'
            f'<td><b style="color:{_gcol(_ex_grade(r)[0])}">'
            f'{_ex_grade(r)[0]}</b></td>'
            f'<td style="color:{col};font-weight:700">{_esc(ph)}</td>'
            f'<td>{_num(r.get("atrx"), 2)}</td>'
            f'<td>{_esc(r.get("rs_rating"))}</td>'
            f'<td style="color:{a_col}">{a_txt}</td>'
            f'<td>{_esc(r.get("launch"))}</td>'
            f'<td>{_esc(r.get("nh_age")) if r.get("nh_age") is not None else "—"}</td>'
            f'<td style="color:{t_col}">{_esc(t)}</td>'
            '</tr>')
    P.append('</tbody></table>')
    P.append('<div class="pf-dim" style="margin-top:6px">'
             '階段：<b>GREEN 0-4</b>＝可新增風險區｜<b>NO NEW RISK 4-7</b>＝持有唔加｜'
             '<b>EXPANSION 7+</b>＝極端延伸｜<b>RESET</b>＝回氣區｜'
             '<b>DEEP</b>＝跌穿 4 ATR。'
             '<br>⚠ 5 分鐘 intraday 觸發／Margin 資格／TV alert 係 TradingView 專有，'
             '網站只計日線部分。</div>')
    P.append('</div>')
    return "".join(P)


def build():
    card = _parse_card(_newest("daily_plan_card_*.txt"))
    b = _breadth()
    g = _groups()
    six = _six()
    box, n_box = _rs_buybox()
    nav, nav_day = _champion()

    red = sum(1 for L in card["lights"] if not L["ok"])
    total_l = len(card["lights"])
    regime = six.get("regime") or b.get("regime") or "—"
    cap = six.get("trade_cap")
    veto = (regime == "BEAR" or cap == 0)
    ready = (total_l >= 4 and red <= 2 and not veto)

    P = [f"<style>{CSS}</style>"]
    _now = datetime.datetime.now()
    _nxt = _next_update()
    P.append('<div class="pf-h"><h2>每日流程</h2>'
             f'<span class="pf-sub">Jeff Sun 決策漏斗｜卡片 {_esc(card["day"])}'
             f'｜{total_l} 燈中 {red} 紅</span></div>')
    P.append(f'<div style="font-size:11.5px;opacity:.66;margin:0 0 6px">'
             f'🕒 頁面生成 {_now:%Y-%m-%d %H:%M}（HKT）｜'
             f'資料截止 卡片 {_esc(card["day"])}／廣度 {_esc(b.get("asof") or b.get("as_of") or "—")}｜'
             f'下次自動更新 {_nxt:%m-%d %H:%M}</div>')
    try:
        import ntmflow_page as _ntfp
        P.append(_ntfp.strip())
    except Exception:                                        # noqa: BLE001
        pass
    P.append('<div style="font-size:12.5px;opacity:.75;margin:2px 0 6px">'
             '順序 = 環境 → 廣度 → 板塊 → 候選 → 計劃 → 9:30 ready。'
             '<b>5 燈唔過，後面唔使睇。</b></div>')

    # ── ① 市場 ──
    st = "bad" if red >= 3 else ("warn" if red >= 1 else "ok")
    # ── ★ 2026-10-24 改1：七步判決表（3 分鐘睇完，唔使腦內連七個判斷）──
    _am = _alpha_map()
    _box_ok = []
    for _r in (box or []):
        _a = _am.get(_r.get("ticker")) or {}
        _g = _ex_grade(_a)[0] if _a else "—"
        _nh = _a.get("nh_age")
        # 突破需要新鮮 NH（≤10 日）；回調買入（X ≤0.5，貼 21EMA）唔需要
        _x = _r.get("x")
        _nh_ok = (_nh is None) or (_nh <= 10) or (_x is not None and _x <= 0.5)
        if _g in ("A+", "A", "B") and _nh_ok:
            _box_ok.append(_r)
    _v1 = ("NO-GO" if (veto or red >= 4) else
           "WATCH" if red >= 2 else "GO")
    _v2 = ("NO-GO" if (b.get("regime") or "").upper().startswith("BEAR")
           else "WATCH" if (b.get("posture") or "").upper().find("FLAT") >= 0
           else "GO")
    _v3 = ("GO" if (g.get("trend") or "").find("擴") >= 0 else "WATCH")
    _v4 = "GO" if _box_ok else "NO-GO"
    _v5 = "NO-GO" if veto else ("GO" if _box_ok else "WATCH")
    _v6 = "GO" if ready else "NO-GO"
    # ★ 2026-10-26 Jeff Sun #5：10/20 MA 死叉 ＋ 下降通道 → 唔做突破
    _sixd = _six()          # ★ 唔可以用 _six 呢個名，會 shadow 模組函數
    _ma_txt = ""
    if _sixd.get("ma10"):
        _ma_txt = (f"｜10MA {_sixd['ma10']} / 20MA {_sixd['ma20']}｜"
                   + ("死叉＋通道向下 ⛔ 唔做突破"
                      if _sixd.get("breakout_veto") else "排列 OK"))
    _rows = [
        ("① 環境", _v1, (f"{red}/{total_l} 紅" if total_l else "冇數據")
         + ("｜環境否決 cap=0" if veto else "") + _ma_txt),
        ("② 廣度", _v2, f"{_esc(b.get('regime') or '—')}｜{_esc(b.get('posture') or '—')}"),
        ("③ 板塊", _v3, f"創新高 {_esc(g.get('n_new'))}/{_esc(g.get('total'))}"
                       f"｜{_esc(g.get('trend'))}"),
        ("FOCUS LIST", _v4, f"合格 {len(_box_ok)}／買入區 {len(box or [])}"),
        ("⑤ 計劃", _v5, "0 單" if veto else f"{len(_box_ok)} 隻可掛單"),
        ("⑥ READY", _v6, "可以落場" if ready else "唔需要盯盤"),
    ]
    P.append('<div class="pf-step"><h3>⚡ 七步判決</h3>'
             '<table class="pf-dec"><tbody>')
    for _n, _v, _why in _rows:
        P.append(f'<tr><td>{_n}</td><td>{_chip(_v)}</td>'
                 f'<td class="why">{_why}</td></tr>')
    P.append('</tbody></table></div>')

    P.append(f'<div class="pf-step {st}"><h3>① 市場環境 '
             f'<small>5 燈｜{red}/{total_l} 紅</small></h3>')
    for L in card["lights"]:
        tag = ('<span class="pf-tag g">綠</span>' if L["ok"]
               else '<span class="pf-tag r">紅</span>')
        P.append(f'<div class="pf-row">{tag}<b>{_esc(L["head"])}</b>'
                 f'<span style="opacity:.8">{_esc(L["note"])}</span></div>')
    if not card["lights"]:
        P.append('<div class="dim">讀唔到每日卡</div>')
    P.append('</div>')

    # ── ② 廣度（bar + MMTW/MMFI）──
    rl = _regime_live()
    P.append('<div class="pf-step"><h3>② 廣度 '
             f'<small>{_esc(b.get("regime") or "—")}｜'
             f'{_esc(b.get("posture") or "—")}</small></h3>')

    _bl = []

    def brow(name, val, pct, mid=50.0, note="", sym=None):
        """一行廣度指標。

        ★ 2026-10-24 Desmond：「係支 BAR 中間個條線，咁我就知佢 bearish 定 bullish」
          → 每個指標都有中線（mid）＝牛熊分界；顏色同標籤全部由「偏離中線」決定，
            唔再靠我自己寫嘅含糊描述。
        """
        try:
            p = float(pct)
        except (TypeError, ValueError):
            p = 0.0
        p = max(0.0, min(100.0, p))
        mid = float(mid)
        d = p - mid
        if d > 4:
            tag, col = "▲ 偏多", "#22c55e"
        elif d < -4:
            tag, col = "▼ 偏空", "#ef4444"
        else:
            tag, col = "— 中性", "#f59e0b"
        if sym:
            nm = ('<a class="pf-tvsym tv" data-sym="%s" '
                  'href="https://www.tradingview.com/chart/?symbol=%s" '
                  'target="_blank" rel="noopener">%s</a>' % (sym, sym, name))
        else:
            nm = name
        _bl.append("%s %s <b style=\"color:%s\">%s</b>"
                   % (name, val, col, tag.replace("▲ ", "").replace("▼ ", "")
                      .replace("— ", "")))

    # ── 大卡：MMTW / MMFI（同 Market Regime 同一把尺，唔自己寫第二套）──
    try:
        import market_regime as _mr
        _mmtw_lab, _mmfi_lab = _mr._mmtw_label, _mr._mmfi_label
    except Exception:                                         # noqa: BLE001
        _mmtw_lab = _mmfi_lab = None

    def big(name, sub, val, pct, zone, col, desc, sym=None):
        nm = name
        if sym:
            nm = ('<a class="pf-tvsym tv" data-sym="%s" '
                  'href="https://www.tradingview.com/chart/?symbol=%s" '
                  'target="_blank" rel="noopener">%s</a>' % (sym, sym, name))
        P.append('<div class="pf-big"><div class="top">'
                 '<span class="lab">%s <span style="opacity:.75">%s</span></span>'
                 '<span class="zn" style="color:%s">%s</span></div>'
                 '<div class="num" style="color:%s">%s</div>'
                 '<div class="bar"><span style="left:%.1f%%;width:%.1f%%;'
                 'background:%s"></span></div><div class="desc">%s</div></div>'
                 % (nm, sub, col, zone, col, val,
                    min(50.0, max(0.0, min(100.0, float(pct)))),
                    abs(max(0.0, min(100.0, float(pct))) - 50.0), col, desc))

    if rl.get("mmtw") is not None:
        _v = float(rl["mmtw"])
        if _mmtw_lab:
            z, c, d = _mmtw_lab(_v, rl.get("mmtw_rising"))
        else:
            c, z, d = "#f59e0b", "—", ""
        big("MMTW 寬度", "（% ABOVE 20MA）· 短線廣度振盪",
            "%.1f%%" % _v, _v, z, c, d, sym="MMTW")
    if rl.get("mmfi") is not None:
        _v = float(rl["mmfi"])
        if _mmfi_lab:
            z, c, d = _mmfi_lab(_v)
        else:
            c, z, d = "#f59e0b", "—", ""
        big("MMFI", "（% ABOVE 50MA）· 中期趨勢參與度",
            "%.1f%%" % _v, _v, z, c, d, sym="MMFI")
    P.append('<div class="pf-sub2">其他廣度</div>')
    if b.get("pct40") is not None:
        brow("% 企 40MA", "%s%%" % _num(b.get("pct40")), b.get("pct40"), 50,
             "中期參與度")
    if b.get("adl") is not None:
        try:
            av = float(b.get("adl"))
        except (TypeError, ValueError):
            av = 0
        brow("ADL", _num(av), (av + 200) / 400 * 100, 50,
             "0 以上偏多、0 以下偏空（升跌線，−200…+200）")
    if b.get("nnnl") is not None:
        try:
            nv = float(b.get("nnnl"))
        except (TypeError, ValueError):
            nv = 0
        brow("NNNL", _num(nv), (nv + 100) / 200 * 100, 50,
             "0 以上偏多、0 以下偏空（新高−新低）")
    if b.get("lsr") is not None:
        try:
            lv = float(b.get("lsr"))
        except (TypeError, ValueError):
            lv = 0
        # LS ratio：0–2.5 映射（≥2.5:1 已經極強），中線 1.0 → 40%
        brow("LS ratio", "%s : 1" % _num(lv, 2),
             min(100, lv / 2.5 * 100), 40,
             "1.0 以上偏多（升股 ÷ 跌股）")
    if rl.get("mri") is not None:
        try:
            mv = float(rl.get("mri"))
        except (TypeError, ValueError):
            mv = 0
        brow("MRI 0–100", "%.0f" % mv, mv, 50,
             _esc(rl.get("state") or ""))
    if _bl:
        P.append('<div class="pf-note">其他廣度（結構性、滯後）：'
                 + "　·　".join(_bl) + '</div>')
    P.append('<div class="pf-note">MMTW/MMFI 來源：'
             + _esc(rl.get("asof") or "—")
             + f'｜更新 {_esc(rl.get("updated") or "—")}'
             '（Market Regime 頁同一個源，唔會兩把尺）</div>')
    P.append('<div class="pf-note">每條 bar 中間嘅細線 = 分界線：'
             '右邊偏多、左邊偏空（今日全部喺同一邊，就只有嗰邊出標籤）。</div>')
    P.append('</div>')

    # ── ③ 板塊 ──
    P.append('<div class="pf-step"><h3>RS THEME '
             f'<small>創新高 {_esc(g.get("n_new"))}/{_esc(g.get("total"))}'
             f'｜趨勢 {_esc(g.get("trend"))}</small></h3>')
    _grows = sorted(g.get("rows") or [], key=lambda r: -(r.get("rs") or 0))[:5]
    # RS 用 0–100：優先對 industry_rs 嘅百分位（同行業 RS 表同一把尺）
    _irs = {}
    try:
        import glob as _g3
        _f3 = sorted(_g3.glob(os.path.join(HERE, "output", "industry_rs_20*.json")))
        if _f3:
            _d3 = json.load(io.open(_f3[-1], encoding="utf-8"))
            _irs = {str(x.get("industry") or "").lower(): x.get("rs")
                    for x in (_d3.get("rows") or [])}
    except Exception:                                         # noqa: BLE001
        _irs = {}
    # ★ 2026-10-28 Desmond：「執正齊啲，一前一後，用列表格式」→ 固定欄寬表格
    P.append('<table class="pf-mini2"><thead><tr>'
             '<th>名稱</th><th class="n">RS</th><th>強度</th>'
             '<th class="n">成員</th><th></th></tr></thead><tbody>')
    for r in _grows:
        _raw = r.get("rs") or 0
        _rs100 = _irs.get(str(r.get("group") or "").lower())
        if _rs100 is None:                    # 冇百分位 → 線性映射 −0.1…+0.4 → 0–100
            _rs100 = max(0.0, min(100.0, (_raw + 0.10) / 0.50 * 100))
        _c3 = "#22c55e" if _rs100 >= 80 else ("#f97316" if _rs100 >= 50 else "#94a3b8")
        P.append('<tr>'
                 f'<td>{_esc(r.get("group"))}</td>'
                 f'<td class="n" style="color:{_c3};font-weight:700">{_rs100:.0f}</td>'
                 f'<td><span class="pf-mini" style="width:64px;margin:0">'
                 f'<i style="width:{min(100.0, _rs100):.0f}%;background:{_c3}"></i>'
                 f'</span></td>'
                 f'<td class="n" style="opacity:.6">{_esc(r.get("n"))} 隻</td>'
                 f'<td>{"🆕" if r.get("new_high") else ""}</td></tr>')
    P.append('</tbody></table>')
    if not _grows:
        P.append('<div class="dim">讀唔到 RS THEME</div>')
    P.append('</div>')

    # ── ④ 候選 ──
    P.append('<div class="pf-step"><h3>FOCUS LIST '
             f'<small>合格 {len(_box_ok)}／買入區 {_esc(n_box)} 隻'
             '（評分 B+ 且〈NH ≤10 日 或 貼 21EMA〉）</small></h3>')
    _drop = [r for r in (box or []) if r not in _box_ok]
    if _drop:
        P.append('<div class="pf-note">已剔除 '
                 f'{len(_drop)} 隻（評分 C/D 或 NH 太舊）：'
                 + _esc("、".join((r.get("ticker") or "") for r in _drop[:10]))
                 + '</div>')
    if _box_ok:
        P.append('<div class="pf-cands">')
        for r in _box_ok[:14]:
            _tk = _esc(r.get("ticker"))
            # ★ 2026-10-24 Desmond：hover 出 TV 預覽，左鍵入 TradingView
            # ★ JS 只認 a.tv（closest('a.tv')）—— 冇 tv class 就唔會彈
            P.append(f'<a class="pf-cand buy tv" data-sym="{_tk}" '
                     f'href="https://www.tradingview.com/chart/?symbol={_tk}" '
                     f'target="_blank" rel="noopener">{_tk}</a>')
        P.append('</div>')
        P.append('<div class="pf-note">來源：RS Daily Scan（6 閘：價／成交額／ADR／'
                 'ATRX／距 52 高／財報黑名單）</div>')
    else:
        P.append('<div class="dim">今日冇買入區候選</div>')
    P.append('</div>')

    # ── ⑤ 計劃 ──
    P.append(_ext_phase())
    try:
        _pm = os.path.getmtime(os.path.join(DATA, "today_six.json"))
        _pcap = datetime.datetime.fromtimestamp(_pm).strftime("%m-%d %H:%M")
    except Exception:                                         # noqa: BLE001
        _pcap = "?"
    P.append('<div class="pf-step"><h3>⑤ 計劃（pivot／止蝕／倉位）'
             f'<small>卡片 {_pcap}</small></h3>')
    if veto:
        P.append(f'<div class="pf-verdict" style="color:#ef4444">'
                 f'🛑 環境否決：regime={_esc(regime)}／trade_cap={_esc(cap)} → 0 單</div>')
        P.append('<div class="pf-note">卡片仍然列出候選（觀察用），'
                 '但環境否決期間唔入場。呢個就係「唔硬做」。</div>')
    if card["risks"]:
        # ★ 2026-10-28 Desmond：「做返列表格式」→ 由逐行文字改成表格
        P.append('<div class="pf-mini2"><table><thead><tr>'
                 '<th class="sortable" onclick="pfSort(this,0)" data-dir="">代號'
                 '<span class="arr">▼</span></th>'
                 '<th class="n sortable" onclick="pfSort(this,1)" data-dir="">入'
                 '<span class="arr">▼</span></th>'
                 '<th class="n sortable" onclick="pfSort(this,2)" data-dir="">止'
                 '<span class="arr">▼</span></th>'
                 '<th class="n sortable" onclick="pfSort(this,3)" data-dir="">停%'
                 '<span class="arr">▼</span></th>'
                 '<th class="n sortable" onclick="pfSort(this,4)" data-dir="">倉%'
                 '<span class="arr">▼</span></th>'
                 '<th class="n sortable" onclick="pfSort(this,5)" data-dir="">3:1 目標'
                 '<span class="arr">▼</span></th>'
                 '<th class="n sortable" onclick="pfSort(this,6)" data-dir="">ATRX'
                 '<span class="arr">▼</span></th>'
                 '<th>止蝕基準</th></tr></thead><tbody>')
        for r in card["risks"][:8]:
            pct = (r["stop"] / r["entry"] - 1) * 100 if r["entry"] else 0
            rest = r.get("rest") or ""
            import re as _re
            def _pick(pat, d=""):
                m = _re.search(pat, rest)
                return m.group(1) if m else d
            _pos = _pick(r"倉\s*([\d.]+)%")
            _tgt = _pick(r"目標\s*≥?\s*([\d.]+)")
            _ax = _pick(r"ATRX\s*([\d.]+)")
            _base = "LOD" if "LOD" in rest else ("3%" if "3%" in rest else "—")
            _tk = _esc(r["sym"])
            P.append('<tr>'
                     f'<td><a class="tv" data-sym="{_tk}" '
                     f'href="https://www.tradingview.com/chart/?symbol={_tk}" '
                     f'target="_blank" rel="noopener">{_tk}</a></td>'
                     f'<td class="n" data-v="{r["entry"] or 0}">{_num(r["entry"], 2)}</td>'
                     f'<td class="n" data-v="{r["stop"] or 0}">{_num(r["stop"], 2)}</td>'
                     f'<td class="n" data-v="{pct:.3f}">{pct:+.1f}%</td>'
                     f'<td class="n" data-v="{_pos or 0}">{_pos or "—"}{"%" if _pos else ""}</td>'
                     f'<td class="n" data-v="{_tgt or 0}">{_tgt or "—"}</td>'
                     f'<td class="n" data-v="{_ax or 0}">{_ax or "—"}</td>'
                     f'<td>{_base}</td></tr>')
        P.append('</tbody></table></div>')

        # ⛽ 油門（Clement Ang 0.2% → 0.5% → 全倉）— 公式用 daily_plan.stop_plan（唯一實作）
        try:
            import daily_plan as _dp
        except Exception:                                     # noqa: BLE001
            _dp = None
        if _dp:
            P.append('<div class="pf-mini2" style="margin-top:8px"><table><thead><tr>'
                     '<th>油門</th><th class="n">① 探路 0.20%</th>'
                     '<th class="n">② 加至 0.50%</th><th class="n">③ 全倉上限</th>'
                     '<th>條件</th></tr></thead><tbody>')
            for r in card["risks"][:8]:
                _e, _s0 = r.get("entry"), r.get("stop")
                if not _e or not _s0:
                    continue
                _risk = _e - _s0
                _risk_frac = _risk / _e if _e else 0
                if _risk_frac <= 0:
                    continue
                _probe = min(100 * _dp.PROBE_RISK_PCT / _risk_frac, _dp.MAX_POS_PCT)
                _conf = min(100 * _dp.CONFIRM_RISK_PCT / _risk_frac, _dp.MAX_POS_PCT)
                _tk = _esc(r["sym"])
                P.append('<tr>'
                         f'<td>{_tk}</td>'
                         f'<td class="n">{_probe:.1f}%</td>'
                         f'<td class="n">{_conf:.1f}%　@{_e + 0.5 * _risk:,.2f}</td>'
                         f'<td class="n">{_dp.MAX_POS_PCT:.0f}%　@{_e + _risk:,.2f}</td>'
                         '<td>達價＋止蝕先升 BE；唔准跟時間加</td></tr>')
            P.append('</tbody></table></div>')
            P.append('<div class="pf-note">⛽ 第一注 0.20% 係向市場問一個問題；'
                     '答對才加。時間到唔等於可以加。</div>')
    elif not veto:
        P.append('<div class="dim">今日卡冇風控參數段</div>')
    P.append('</div>')

    # ── ⑥ 9:30 READY ──
    if ready:
        P.append('<div class="pf-step ok"><h3>⑥ 9:30 READY</h3>'
                 '<div class="pf-verdict" style="color:#22c55e">✅ 可以落場（最多 3 條）</div>'
                 '<div class="pf-note">條件：5 燈 ≤2 紅 + 環境未否決 + 有買入區候選。<br>'
                 '入場只做計劃內嘅 pivot，止蝕用 LOD（≤0.60 ATR），'
                 '單筆風險 0.5%。</div></div>')
    else:
        reason = []
        if veto:
            reason.append(f"環境否決（regime={regime}／cap={cap}）")
        if total_l and red >= 3:
            reason.append(f"5 燈有 {red} 紅")
        P.append('<div class="pf-step bad"><h3>⑥ 9:30 READY</h3>'
                 '<div class="pf-verdict" style="color:#ef4444">❌ 未 READY — 今日 0 單</div>'
                 f'<div class="pf-note">原因：{_esc("；".join(reason) or "環境未確認")}。<br>'
                 '唔需要盯盤。等下一次流程重跑（市場狀態改變）再判斷。</div>'
                 '</div>')

    # ── ⑦ 錢（只留 NAV + 連蝕；曲線喺首頁）──
    _st = _streak()
    _sk = (f'<div class="pf-note">連蝕 {_st} 單'
           + ("（≥3 停手，SOUL §4.4）" if (_st or 0) >= 3 else "")
           + f'｜最後成交 {_esc(nav_day)}'
           + _idle_days(nav_day) + '</div>') if _st is not None else ""
    if nav:
        ret = (nav / 100000 - 1) * 100
        cls = "#22c55e" if ret >= 0 else "#ef4444"
        P.append('<div class="pf-step"><h3>⑦ 錢（Champion 組合）</h3>'
                 f'<div class="pf-verdict" style="color:{cls}">'
                 f'${nav:,.0f}　{ret:+.2f}%</div>'
                 + _sk)
    P.append('</div>')

    P.append('<div class="pf-note">★ 整個流程嘅目的：開市前用 3 分鐘知道'
             '「做／唔做、做邊隻、止蝕喺邊」。唔需要即場判斷。</div>')
    return ("每日流程", "".join(P))


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    t, bd = build()
    print(f"{t} — {len(bd):,} chars")
    for probe in ("每日流程", "9:30 READY", "板塊 RS", "買入區"):
        print(("OK  " if probe in bd else "MISS") + f" {probe}")
