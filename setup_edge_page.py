# -*- coding: utf-8 -*-
"""Setup Edge 頁：把「勝率／EV」用一格一格嘅樣本講清楚，樣本不足就明講唔准做。"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "setup_edge.json")

CSS = """
.se-wrap{max-width:980px}
.se-basis{font-size:11.5px;opacity:.72;margin:2px 0 10px;line-height:1.55}
.se-tbl{width:100%;border-collapse:collapse;font-size:12px;font-variant-numeric:tabular-nums}
.se-tbl th{text-align:right;font-weight:600;opacity:.62;padding:6px 8px;border-bottom:1px solid rgba(148,163,184,.28);white-space:nowrap}
.se-tbl th:first-child,.se-tbl td:first-child{text-align:left}
.se-tbl td{text-align:right;padding:6px 8px;border-bottom:1px solid rgba(148,163,184,.10)}
.se-tbl tr:last-child td{border-bottom:0}
.se-ok{color:#22c55e;font-weight:700}
.se-bad{color:#ef4444;font-weight:700}
.se-mut{opacity:.55}
.se-h{font-size:13px;font-weight:700;margin:18px 0 6px}
.se-note{font-size:11.5px;opacity:.62;margin-top:12px;line-height:1.6}
.se-warn{background:rgba(239,68,68,.10);border:1px solid rgba(239,68,68,.35);border-radius:8px;
  padding:8px 10px;font-size:12px;margin:10px 0}
"""


def _load():
    try:
        return json.load(io.open(SRC, encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        return None


def _row(r, first):
    v = r.get("verdict") or "無樣本"
    cls = "se-ok" if v == "可以做" else ("se-bad" if v in ("停", "邊際") else "se-mut")
    return (f'<tr><td><b>{first}</b></td><td>{r.get("n", 0)}</td>'
            f'<td>{r.get("win_pct", "—")}%</td>'
            f'<td>{r.get("avg_win", "—")}</td><td>{r.get("avg_loss", "—")}</td>'
            f'<td>{r.get("ev", "—")}</td><td class="{cls}">{v}</td></tr>')


def build():
    d = _load()
    if not d:
        return ("Setup Edge", "<p>DATA_UNAVAILABLE — 未跑 setup_edge.py</p>")
    p = [f"<style>{CSS}</style>", '<div class="se-wrap">']
    p.append('<h2 style="font-size:20px;font-weight:800;margin:0">Setup Edge</h2>')
    p.append(f'<div class="se-basis">樣本日 {d.get("as_of")}｜出場基準 <b>{d.get("basis")}</b>：'
             f'{d.get("basis_zh")}｜可量 {d.get("measurable")}/{d.get("total")} 單'
             f'（{d.get("coverage_pct")}%）｜剔除不合理值 {d.get("dropped_implausible")} 單'
             f'（|R| > 10，拆股／ATR 壞值）</div>')

    short = [r for r in (d.get("by_setup") or []) if (r.get("n") or 0) < (d.get("min_n") or 30)]
    if short:
        p.append(f'<div class="se-warn">⚠ 目前 <b>{len(short)}</b> 個 setup 全部未夠 '
                 f'{d.get("min_n")} 單樣本。以下數字只係<b>方向</b>，唔可以當 edge，'
                 f'亦唔可以照住加倉。</div>')

    p.append('<div class="se-h">按 Setup（總）</div>')
    p.append('<table class="se-tbl"><thead><tr><th>Setup</th><th>n</th><th>勝率</th>'
             '<th>平均贏 (ATR)</th><th>平均輸 (ATR)</th><th>EV (ATR)</th><th>判定</th>'
             '</tr></thead><tbody>')
    for r in d.get("by_setup") or []:
        p.append(_row(r, r.get("k")))
    p.append('</tbody></table>')

    rows = d.get("rows") or []
    if rows:
        p.append(f'<div class="se-h">Setup × 環境（Q1 低波×趨勢｜Q2 高波×趨勢｜Q3 低波×區間｜Q4 高波×區間）</div>')
        p.append('<table class="se-tbl"><thead><tr><th>Setup / 環境</th><th>n</th><th>勝率</th>'
                 '<th>平均贏</th><th>平均輸</th><th>EV</th><th>判定</th></tr></thead><tbody>')
        for r in rows:
            p.append(_row(r, f'{r.get("setup")} · {r.get("q")}'))
        p.append('</tbody></table>')
        p.append(f'<div class="se-note">環境象限只覆蓋 {d.get("q_days_available")} 個交易日'
                 f'（regime_heat_history 由 2026-11-12 開始），同警報日重疊極少，'
                 f'所以大部分格係「樣本不足」，唔係「無 edge」。</div>')

    p.append('<div class="se-note">'
             '① 一個出場基準：t10_r（入場價 → 第 10 個交易日收市，ATR 單位）。'
             '換基準就會換答案，所以全頁只有一個。'
             '② 分母只計有數嘅單；缺失 ≠ 輸。'
             f'③ 判定寫死：n ≥ {d.get("min_n")} 且 EV > 0 → 可以做；EV ≥ {d.get("ev_min")} 才算有肉。'
             '④ 呢頁係「今日邊個 setup 有資格」嘅閘，唔係入場訊號。'
             '</div>')
    p.append('</div>')
    return ("Setup Edge", "".join(p))
