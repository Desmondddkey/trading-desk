# -*- coding: utf-8 -*-
"""nel_home.py — 交易台首頁（Desmond 2026-11-16 手機設計稿 × 我哋數據層）。

5 個 panel＋底部固定 tab：FOCUS / Market / Theme / Scan / 工具
數據邏輯全部 import 自 nel.py（單一實作），呢個模組只負責呈現。
"""
from __future__ import annotations

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from nel import (_load, _key_shots, _sector_agg, _zh_sector,      # noqa: E402
                 _f, _cls, _j)
import theme_stage_page as _tsp                                 # noqa: E402
import breadth_panel as _bn                                     # noqa: E402
import index_cards as _ix                                       # noqa: E402
import momentum_block as _mb                                    # noqa: E402
import subnav as _sn                                            # noqa: E402

HW = os.path.join(HERE, "data", "headwinds.json")
CR = os.path.join(HERE, "data", "correction_risk.json")
SP13 = os.path.join(HERE, "data", "spark13.json")
TH20 = os.path.join(HERE, "data", "thrust20.json")

CSS = """
.nxt{width:100%;max-width:760px;margin:0 auto;padding:0 0 84px;box-sizing:border-box;
  overflow-x:clip}
.nxt *{min-width:0}
.nxt-top{position:sticky;top:0;z-index:30;display:flex;align-items:baseline;
  justify-content:space-between;gap:10px;padding:12px 16px 10px;
  background:rgba(7,11,22,.94);backdrop-filter:blur(10px);
  border-bottom:1px solid rgba(148,163,184,.25)}
html[data-theme="light"] .nxt-top{background:rgba(246,248,251,.95)}
.nxt-brand{font-size:13px;font-weight:700;letter-spacing:.08em;opacity:.72}
.nxt-asof{font-size:11.5px;opacity:.55;font-variant-numeric:tabular-nums}
.nxt-panel{display:none;padding:16px 16px 24px}
.nxt-panel.on{display:block}
.nxt-hero{border:1px solid rgba(245,197,66,.4);background:rgba(245,197,66,.12);
  border-radius:16px;padding:18px 18px 16px;margin:0 0 12px}
.nxt-k{font-size:11.5px;letter-spacing:.14em;font-weight:800;opacity:.75;margin:0 0 3px}
.nxt-lamp{font-size:44px;line-height:1;font-weight:800;margin:0 0 2px;color:#f5c542}
.nxt-dir{font-size:18px;font-weight:700;opacity:.85;margin:0 0 14px}
.nxt-vd{font-size:28px;font-weight:800;margin:0 0 8px;letter-spacing:-.02em}
.nxt-sig{font-size:14px;line-height:1.5;margin:0;opacity:.9}
.nxt-meta{font-size:12.5px;opacity:.6;margin:12px 0 0;line-height:1.6;
  font-variant-numeric:tabular-nums}
.nxt-block{border:1px solid rgba(148,163,184,.22);border-radius:13px;padding:13px 15px;
  margin:0 0 10px;background:rgba(148,163,184,.05)}
.nxt-block h3{margin:0 0 9px;font-size:11.5px;letter-spacing:.08em;opacity:.62;font-weight:800}
.nxt-kv{display:flex;justify-content:space-between;gap:10px;padding:6px 0;font-size:14px;
  border-bottom:1px solid rgba(148,163,184,.12)}
.nxt-kv:last-child{border-bottom:0}
.nxt-kv .k{opacity:.66}
.nxt-kv .v{font-weight:700;font-variant-numeric:tabular-nums;text-align:right}
.nxt-pills{display:flex;flex-wrap:wrap;gap:6px;margin-top:4px}
.nxt-pill{background:rgba(148,163,184,.12);border:1px solid rgba(148,163,184,.28);
  border-radius:999px;padding:4px 10px;font-size:13px;font-weight:700;text-decoration:none;
  color:inherit}
.nxt-pill.hot{border-color:rgba(245,197,66,.55);color:#f5c542}
.nxt-pill.bad{color:#ff8b8b;border-color:rgba(255,107,107,.4)}
.nxt-note{font-size:11.5px;opacity:.55;line-height:1.6;margin:8px 0 0}
.nxt-next{font-size:15px;line-height:1.5;margin:0}
.nxt-tbl{width:100%;border-collapse:collapse;font-size:12px;font-variant-numeric:tabular-nums}
.nxt-tbl th{text-align:left;font-size:10px;letter-spacing:.04em;opacity:.6;font-weight:700;
  padding:5px 5px;border-bottom:1px solid rgba(148,163,184,.3);white-space:nowrap}
.nxt-tbl td{padding:4px 5px;border-bottom:1px solid rgba(148,163,184,.1);white-space:nowrap}
.nxt-tbl a{color:inherit;text-decoration:none;font-weight:800}
.nxt-tbl a:hover{color:#f97316}
.nxt-pos{color:#3ddc97}.nxt-neg{color:#ff8b8b}
.nxt-hscroll{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:0 -15px;padding:0 15px}
.nxt-tabs{position:fixed;left:0;right:0;bottom:0;margin:0 auto;max-width:760px;
  box-sizing:border-box;z-index:60;display:grid;grid-auto-flow:column;
  grid-auto-columns:minmax(0,1fr);
  background:rgba(8,13,26,.97);backdrop-filter:blur(12px);
  border-top:1px solid rgba(148,163,184,.25)}
@media(min-width:768px){
  .nxt{max-width:1024px;padding:0 8px 96px}
  .nxt-tabs{max-width:1024px}
  .nxt-tabs a,.nxt-tabs button{font-size:14px;min-height:60px;gap:4px}
  .nxt-block h3{font-size:15.5px}
}
/* 桌面／iPad 橫向：側欄佔 236px，fixed 底 bar 要讓開，否則 FOCUS 被遮 */
@media(min-width:901px){
  .nxt-tabs{left:236px;right:0;margin:0;max-width:none}
  body.sb-collapsed .nxt-tabs{left:62px}
}
@media(max-width:420px){.nxt-vd{font-size:24px}.nxt-lamp{font-size:38px}
  .nxt-tabs a,.nxt-tabs button{font-size:12px}}
html[data-theme="light"] .nxt-tabs{background:rgba(246,248,251,.97)}
.nxt-tabs a,.nxt-tabs button{appearance:none;background:transparent!important;border:0!important;
  border-radius:0!important;color:inherit;text-decoration:none;opacity:.5;
  display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;
  padding:8px 0 7px;font-size:12.5px;font-weight:700;letter-spacing:.04em;min-height:52px}
.nxt-tabs .nxt-dot{margin:0}
.nxt-tabs a.on,.nxt-tabs button.on{opacity:1}
.nxt-dot{display:block;width:4px;height:4px;border-radius:50%;background:transparent}
.nxt-tabs a.on .nxt-dot,.nxt-tabs button.on .nxt-dot{background:#f5c542}
/* 成長週期嵌入 Market 分頁（2026-12-12）：收細內文，避免同其他 block 唔一致 */
.cyc-embed h2{font-size:16px;margin:0 0 6px;line-height:1.3}
.cyc-embed h2 small{font-size:11.5px;opacity:.6}
.cyc-embed h3{font-size:13px;margin:14px 0 6px;letter-spacing:0;opacity:.85}
.cyc-embed .crumb{font-size:11px;opacity:.6;margin:0 0 8px}
.cyc-embed .card{margin:0 0 10px}
.cyc-embed .pf-note{font-size:11.5px;opacity:.55;line-height:1.6;margin:8px 0 0}
.cyc-embed table{width:100%;border-collapse:collapse;font-size:12px}
.cyc-embed th,.cyc-embed td{padding:4px 6px;text-align:left;vertical-align:top}
.cyc-embed th.n,.cyc-embed td.n{text-align:right;font-variant-numeric:tabular-nums}
"""

JS = """
(function(){
  // ★ 2026-12-12 修：原本有 var ok={market,theme,list,tools} 白名單，
  //   加咗 panel-scan 之後唔記得加落白名單 → 撳 Scan 永遠跳返 FOCUS（子頁開唔到）。
  //   白名單本身係多餘：下面一句 document.getElementById 已經驗證存在。
  function show(id){
    if(!document.getElementById('panel-'+id)) id='list';
    document.querySelectorAll('.nxt-panel').forEach(function(p){
      p.classList.toggle('on', p.id==='panel-'+id);});
    document.querySelectorAll('.nxt-tabs a,.nxt-tabs button').forEach(function(b){
      b.classList.toggle('on', b.getAttribute('data-tab')===id);});
    if(history.replaceState) history.replaceState(null,'','#'+id);
  }
  document.querySelectorAll('.nxt-tabs a,.nxt-tabs button').forEach(function(b){
    b.addEventListener('click',function(){
      // ★ 2026-12-12 Desmond：「禁左 Scan 要跳去 Stock Wall」→ data-href 交返 browser 跳頁
      if(b.getAttribute('data-href')) return;
      show(b.getAttribute('data-tab'));window.scrollTo(0,0);});});
  show((location.hash||'#list').replace('#',''));
  window.addEventListener('hashchange',function(){
    show((location.hash||'#list').replace('#',''));});
})();
"""


def _thrust_block(t):
    """20% 廣度（Stockbee study）：5 日升/跌 20% 家數＋淨值。"""
    if not t.get("latest"):
        return ""
    L = t["latest"]
    col = {"極端偏空": "#3ddc97", "極端偏多": "#ff8b8b"}.get(t.get("signal"), "#94a3b8")
    ser = t.get("series") or {}
    net = ser.get("net") or []
    bars = ""
    if net:
        mx = max(1, max(abs(v) for v in net))
        w = 3.0
        parts = []
        for i, v in enumerate(net):
            h = max(1.0, 16 * abs(v) / mx)
            c = "#3ddc97" if v >= 0 else "#ff6b6b"
            parts.append(f'<rect x="{i*(w+1):.0f}" y="{16-h:.1f}" width="{w}" height="{h:.1f}" '
                         f'fill="{c}" opacity=".85"/>')
        W = len(net) * (w + 1)
        bars = (f'<svg viewBox="0 0 {W:.0f} 16" preserveAspectRatio="none" '
                f'style="display:block;width:100%;height:16px;margin:6px 0;overflow:hidden">'
                f'{"".join(parts)}</svg>')
    return (f'<div class="nxt-block"><h3>20% 廣度（5 日）</h3>'
            + _hint("5 日升／跌 20% 家數。極端偏空 → 之後多數反彈；極端偏多 → 之後多數回調。")
            + f'<p class="nxt-next" style="color:{col};font-weight:800;font-size:16px;margin:0 0 6px">'
              f'{t.get("signal","—")}</p>'
            f'<div class="nxt-kv"><span class="k">升 ≥20%（5日）</span>'
            f'<span class="v">{L["up20"]}（p{L["up_pctile"]}）｜50MA {L["up_ma50"]}</span></div>'
            f'<div class="nxt-kv"><span class="k">跌 ≥20%（5日）</span>'
            f'<span class="v">{L["dn20"]}（p{L["dn_pctile"]}）</span></div>'
            f'<div class="nxt-kv"><span class="k">淨值</span>'
            f'<span class="v">{L["net"]:+d}｜50MA {L["net_ma50"]:+.1f}</span></div>'
            + bars
            + f'<p class="nxt-next">{t.get("note","")}</p>'
            f'<p class="nxt-note">資料 {t.get("asOf","—")}｜池 {t.get("pool","—")} 隻'
            f'（本地流動池，唔係全美股，只可同自己歷史比較）</p></div>')



def _mmtw_block(t):
    """MMTW 縮圖（Stockbee Market Monitor：5 日升 ≥25% 佔比），自建、可覆核。"""
    m = (t or {}).get("mmtw") or {}
    ser = m.get("series") or []
    if not ser:
        return ""
    ma = m.get("ma_series") or []
    W, H = 300, 46
    mx = max(ser + [1])
    step = W / max(1, len(ser))
    bars = []
    for i, v in enumerate(ser):
        hh = max(0.8, (H - 6) * v / mx)
        bars.append(f'<rect x="{i*step:.1f}" y="{H-hh:.1f}" width="{max(1.2, step*0.62):.1f}" '
                    f'height="{hh:.1f}" fill="#38bdf8" opacity=".55"/>')
    line = ""
    if ma:
        pts = " ".join(f"{i*step + step/2:.1f},{H - (H-6)*v/mx:.1f}" for i, v in enumerate(ma))
        line = f'<polyline points="{pts}" fill="none" stroke="#f59e0b" stroke-width="1.4"/>'
    cur = m.get("pct")
    ma10 = m.get("ma10")
    col = "#22c55e" if (cur is not None and ma10 is not None and cur >= ma10) else "#ef4444"
    return (f'<div class="nxt-block"><h3>MMTW · 25% 動能廣度</h3>'
            + _hint("Stockbee Market Monitor：5 日內升 ≥25% 嘅股票佔比。高＝動能廣；跌穿 10 日均線＝動能收縮。")
            + f'<div style="display:flex;align-items:baseline;gap:10px;margin:0 0 2px">'
              f'<span style="font-size:22px;font-weight:800;color:{col};font-variant-numeric:tabular-nums">'
              f'{cur:.2f}%</span>'
              f'<span style="font-size:10.5px;opacity:.65">10MA {ma10:.2f}%</span></div>'
            + f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" style="display:block;width:100%;'
              f'height:46px;margin:4px 0 2px;overflow:hidden">{line}{"".join(bars)}</svg>'
            + f'<p class="nxt-note">自建：本地池 {t.get("pool","—")} 隻 · {t.get("asOf","")} · '
              f'唔可以同 Stockbee 全美股數字直接比較</p></div>')

def _spark(vals, pos4=""):
    """Jeff Sun 風格 13 週 mini bars：最後一根藍色。"""
    if not vals:
        return "—"
    mx = max(abs(v) for v in vals) or 1.0
    bw, gap, hmax = 4.4, 1.6, 16
    w = len(vals) * (bw + gap)
    bars = []
    for i, v in enumerate(vals):
        h = max(1.5, hmax * abs(v) / mx)
        col = "#2563eb" if i == len(vals) - 1 else ("#94a3b8" if v >= 0 else "#e2e8f0")
        x = i * (bw + gap)
        bars.append(f'<rect x="{x:.1f}" y="{hmax - h:.1f}" width="{bw}" height="{h:.1f}" '
                    f'rx="1" fill="{col}"/>')
    return (f'<span style="display:inline-flex;align-items:center;gap:6px">'
            f'<svg width="{w:.0f}" height="{hmax}" style="overflow:visible">'
            f'{"".join(bars)}</svg>'
            f'<b style="font-size:11px">{pos4}</b></span>')


def _hint(t):
    return f'<p class="nxt-note" style="margin:0 0 8px;opacity:.62">{t}</p>'


def _cr_block(cr):
    """修正風險模型（自建）——大市 tab 最頂。"""
    if not cr.get("components"):
        return ""
    lv = int(cr.get("level") or 0)
    col = {0: "#3ddc97", 1: "#3ddc97", 2: "#f5c542", 3: "#f97316", 4: "#ff6b6b"}.get(lv, "#94a3b8")
    P = [f'<div class="nxt-block" style="border-color:{col}55">'
         f'<h3>修正風險模型 · 自建</h3>'
         + _hint("4 級制：3 級新倉減半、4 級唔開新倉。黏性＝降級要連續 5 日確認。") +
         f'<p class="nxt-next" style="color:{col};font-weight:800;font-size:24px;margin:0">'
         f'LEVEL {lv} / 4</p>'
         f'<p class="nxt-note" style="margin:2px 0 8px">'
         f'{cr.get("rawScore")}/5 構件成立｜黏性 {cr.get("stickyDays",0)} 日</p>']
    for c in cr["components"]:
        mark = "⚠" if c.get("on") else "·"
        P.append(f'<div class="nxt-kv"><span class="k">{mark} {c.get("name","")}</span>'
                 f'<span class="v" style="font-size:12px;font-weight:600">{c.get("value","—")}</span></div>')
    P.append(f'<p class="nxt-next" style="margin-top:8px">{cr.get("advice","")}</p>')
    P.append('<div class="nxt-note">')
    for c in cr["components"]:
        if c.get("on"):
            P.append(f'· {c.get("desc","")}<br>')
    P.append(f'資料 {cr.get("asOf","—")}｜非價格主導：廣度背離／信貸／利率美元／波動結構／新高動能。'
             '原作者未公開公式，呢個係同思路自建，唔可以當成 TSF 官方評分。</div></div>')
    return "".join(P)


def _hw_block(hw):
    """四大宏觀逆風——放喺大市 tab 最頂。"""
    if not hw.get("flags"):
        return ""
    cnt, risk = hw.get("count"), hw.get("risk") or "—"
    col = "#ff6b6b" if cnt >= 3 else ("#f5c542" if cnt == 2 else "#3ddc97")
    P = [f'<div class="nxt-block"><h3>四大宏觀逆風 · {cnt}/4</h3>'
         + _hint("2 項＝放慢；3 項＝新倉減半；4 項＝2000／2022 式，唔開新倉。") +
         f'<p class="nxt-next" style="color:{col};font-weight:800;font-size:17px;margin:0 0 6px">'
         f'{risk}風險</p>']
    for f in hw["flags"]:
        mark = "⚠" if f.get("on") else "·"
        P.append(f'<div class="nxt-kv"><span class="k">{mark} {f.get("name","")}</span>'
                 f'<span class="v" style="font-size:12px;font-weight:600">{f.get("value","—")}</span></div>')
    P.append(f'<p class="nxt-next" style="margin-top:8px">{hw.get("advice","")}</p>')
    P.append('<div class="nxt-note">')
    for f in hw["flags"]:
        if f.get("on"):
            P.append(f'· {f.get("desc","")}<br>')
    P.append(f'資料 {hw.get("asOf","—")}｜來源 Ted Zhang（Revere）四項條件，'
             '已用 DXY／XLP÷SPY／10Y／2Y−聯邦基金 每日重算。</div></div>')
    return "".join(P)


_TV_CSS = """<style>
.tvr-copy{float:right;font:inherit;font-size:11px;font-weight:700;padding:1px 10px;
  border-radius:999px;border:1px solid #3b82f6;color:#3b82f6;background:transparent;cursor:pointer}
.tvr-src{position:absolute;left:-9999px;width:1px;height:1px;opacity:0}
.tvr-row{display:block;padding:6px 0;
  border-bottom:1px solid rgba(148,163,184,.1);font-size:13px}
.tvr-hd{display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.tvr-ps{display:flex;gap:14px;flex-wrap:wrap;margin-top:3px;padding-left:2px}
.tvr-n{font-size:11px;opacity:.55;font-variant-numeric:tabular-nums}
.tvr-s{text-decoration:none;font-weight:700;font-size:12.5px;color:inherit}
.tvr-s i{font-style:normal;opacity:.55;font-size:10.5px;margin-left:3px}
</style>"""
_TV_JS = """<script>
function nxtTvCopy(btn){
  var box = btn.closest('.nxt-block');
  var ta = box ? box.querySelector('.tvr-src') : null;
  if(!ta){ return; }
  ta.removeAttribute('aria-hidden');
  ta.select(); ta.setSelectionRange(0, ta.value.length);
  var ok = false;
  try { ok = document.execCommand('copy'); } catch(e) {}
  if(!ok && navigator.clipboard){ navigator.clipboard.writeText(ta.value); ok = true; }
  var old = btn.textContent;
  btn.textContent = ok ? '✓ 已複製' : '長按選取';
  setTimeout(function(){ btn.textContent = old; }, 1600);
}
</script>"""


TV_RS_FLOOR = 70.0      # 入 TradingView 清單嘅最低 RS（唔夠就唔列入）


def _tv_block(top_n: int = 10) -> str:
    """板塊按強度排序 × 每組最強 3 隻 + COPY 到 TradingView。

    Desmond 2026-12-05：「之後再係主題入面揀出最強按順序排列板塊，
    每個板塊揀三個個股…提供一個按鍵寫住 COPY 可以比我複製去 TRADING VIEW，
    格式 OKTA,NTSK,」
    ★ 排序公式同輪動圖 ①②③ 完全一樣：1W 超額 + 1M 超額。
    """
    import io as _io
    import json as _json
    import os as _os
    try:
        d = _json.load(_io.open(_os.path.join(HERE, "data", "theme_perf.json"),
                               encoding="utf-8"))
    except (OSError, ValueError):
        return ('<div class="nxt-block"><h3>RS Theme / Leader</h3>'
                '<p class="nxt-note" style="margin:0">⛔ DATA_UNAVAILABLE'
                '（讀唔到 theme_perf.json）</p></div>')
    bench = d.get("bench") or {}
    b1w = float(bench.get("1W") or 0)
    b1m = float(bench.get("1M") or 0)
    rows = []
    for t in d.get("themes") or []:
        r = t.get("r") or {}
        if r.get("1W") is None or r.get("1M") is None:
            continue
        score = (float(r["1W"]) - b1w) + (float(r["1M"]) - b1m)
        # RS < 70 嘅成員唔入清單：RS 24 / 13 嘅股貼去 TradingView 只會製造噪音。
        # 兩層：RS ≥70（唔係射程）＋ EXT 0–4（已延伸嘅唔入清單，同買入區同一把尺）
        picks = [m for m in (t.get("top") or [])
                 if m.get("rs") is not None and float(m["rs"]) >= TV_RS_FLOOR
                 and m.get("x") is not None
                 and 0.0 <= float(m["x"]) <= 4.0][:3]
        if not picks:
            continue
        rows.append((score, t.get("name") or "—", picks))
    if not rows:
        return ('<div class="nxt-block"><h3>RS Theme / Leader</h3>'
                '<p class="nxt-note" style="margin:0">今日冇足夠數據。</p></div>')
    rows.sort(key=lambda z: -z[0])
    rows = rows[:top_n]

    flat = [m["t"] for _s, _n, ps in rows for m in ps]
    csv = ("".join(f"{t}," for t in flat))
    gl = "①②③④⑤⑥⑦⑧⑨⑩"
    body = []
    for i, (score, name, ps) in enumerate(rows):
        g = gl[i] if i < len(gl) else f"{i+1}."
        cells = "".join(
            f'<a class="tvr-s" href="https://www.tradingview.com/chart/?symbol={m["t"]}"'
            f' target="_blank" rel="noopener">{m["t"]}'
            f'<i>{int(round(float(m["rs"])))}</i>'
            f'{"★" if m.get("L") else ""}</a>' for m in ps)
        body.append(f'<div class="tvr-row">'
                    f'<div class="tvr-hd"><b>{g} {name}</b>'
                    f'<span class="tvr-n">{score:+.1f}</span></div>'
                    f'<div class="tvr-ps">{cells}</div></div>')
    return (_TV_CSS + _TV_JS + '<div class="nxt-block"><h3>RS Theme / Leader'
            f'<button class="tvr-copy" onclick="nxtTvCopy(this)">COPY</button></h3>'
            f'<textarea class="tvr-src" readonly aria-hidden="true">{csv}</textarea>'
            + "".join(body) +
            '<p class="nxt-note">板塊順序 = 1W 超額 + 1M 超額（同輪動圖 ①②③ 同一條式）；'
            '每組按 RS 取前三，並且 RS ≥ ' + str(int(TV_RS_FLOOR)) + '、EXT 0–4（已延伸嘅唔入清單）。COPY = 上面 ' + str(len(rows)) + ' 組全部代號，'
            '貼去 TradingView 觀察清單即可。★ = 該組 True Leader。</p></div>')

def build():
    br, ins, dash, bud, scr, pos = _load()
    rows = scr.get("rows") or []
    ks = _key_shots(rows)
    hw = _j(HW, {}) or {}
    cr = _j(CR, {}) or {}
    sp13 = (_j(SP13, {}) or {}).get("rows") or {}
    th20 = _j(TH20, {}) or {}
    day = (br.get("as_of") or "")[:10] or scr.get("as_of") or "—"
    regime = dash.get("regime") or br.get("regime") or "—"
    cap = dash.get("trade_cap")
    lamp = "綠燈" if regime == "BULL" else ("黃燈" if regime == "CHOP" else "紅燈")
    verdict = ("唔做新多" if cap == 0 else
               f"可以做 {cap} 單（只做 A+）" if isinstance(cap, int) else "—")
    status = br.get("status") or "—"

    P = [f"<style>{CSS}{_tsp.CSS}{_tsp.PCSS}{_bn.CSS}{_sn.CSS}</style>", '<div class="nxt">']
    # 2026-12-05 Desmond：最頂「交易台／日期」bar 唔再顯示（☰ 選單仍由共用 shell 提供）。
    # 保留 46px 頂部留白，否則懸浮選單會壓住第一個卡。
    P.append('<div style="height:54px"></div>')

    # 2026-12-06 Desmond：刪「今日燈」「做定唔做」兩個小標，只留燈／CHOP／可以做幾多
    _hero = [f'<div class="nxt-hero">'
             f'<p class="nxt-lamp">{lamp}</p><p class="nxt-dir">{regime}</p>'
             f'<p class="nxt-vd">{verdict}</p>'
             f'<p class="nxt-sig">{status}｜關鍵球 {len(ks)} 隻｜配額 剩 {bud.get("left", "—")}</p>'
             f'<p class="nxt-meta">SPY {_f(dash.get("spy_close") or br.get("spy_close"), 2)}'
             f'｜ADL {_f((br.get("adl") or {}).get("value"), 1)}'
             f'｜站上40MA {_f(br.get("pct40ma"), 1)}%</p>']
    if hw.get("flags") and (hw.get("count") or 0) >= 2:
        _hc = "#ff6b6b" if hw.get("count") >= 3 else "#f5c542"
        _hero.append(f'<p class="nxt-sig" style="color:{_hc};font-weight:800;margin-top:10px">'
                 f'⚠️ 宏觀逆風 {hw.get("count")}/4（{hw.get("risk")}）'
                 f'｜{hw.get("advice","")}</p>')
    _hero.append('</div>')


    _hero_html = "".join(_hero)

    # ── 大市（Desmond 2026-12-12：16 個 block 太亂，分 5 個子分頁）──
    #   大市／廣度／風險／板塊／資金。子分頁 bar = subnav（唯一實作），
    #   bar 排最後才 sticky 貼住底部 nav 跟住 scroll 走。
    P.append('<section class="nxt-panel" id="panel-market">')

    # ① 大市 —（最頂）紅黃綠燈 hero → 指數卡、指數 vs 均線、MRI、成長週期
    P.append(_sn.pane_open("m1", on=True))
    P.append(_hero_html)
    try:
        import market_conditions_panel as _mcp
        P.append('<div class="nxt-block">' + _mcp.html() + '</div>')
    except Exception:                                          # noqa: BLE001
        pass
    try:
        import breadth_env_panel as _bep
        P.append('<div class="nxt-block"><h3>Environment · 市場內部'
                 '<span style="font-size:10px;opacity:.5;font-weight:400">　自建（NEL 原公式未公開）</span></h3>'
                 + _bep.html_block() + '</div>')
    except Exception:                                          # noqa: BLE001
        pass
    P.append(_ix.block())

    ix = ins.get("indices") or {}
    if ix:
        P.append('<div class="nxt-block"><h3>Tape · 指數 vs 均線</h3>'
                 + _hint("全部企 20MA 上 = 順風；龍頭跌穿 20MA 先算轉弱。")
                 + '<div class="nxt-hscroll">'
                 '<table class="nxt-tbl"><thead><tr><th>指數</th><th>收市</th>'
                 '<th>vs 20MA</th><th>vs 50MA</th><th>vs 200MA</th></tr></thead><tbody>')
        for sym in ("SPY", "QQQ", "IWM", "DIA"):
            d = ix.get(sym) or {}
            if d.get("last") is None:
                continue
            cells = []
            for ma in ("ma20", "ma50", "ma200"):
                m = d.get(ma)
                cells.append(f'{_f(100 * (d["last"] / m - 1), 1, True)}%' if m else "—")
            P.append(f'<tr><td><b>{sym}</b></td><td>{_f(d["last"], 2)}</td>'
                     + "".join(f'<td>{c}</td>' for c in cells) + '</tr>')
        P.append('</tbody></table></div></div>')

    # ── Market Regime MRI（Desmond 2026-12-12：MARKET REGIME 整頁搬入「大市」分頁）──
    try:
        import market_regime as _mrg
        _mrb = _mrg.build()[1]
        P.append('<div class="nxt-block"><h3>Market Regime · MRI 0–100</h3>'
                 + _mrb + '</div>')
    except Exception as _e_mr:                                  # noqa: BLE001
        P.append(f'<div class="nxt-block"><p class="nxt-note">Market Regime 出唔到：'
                 f'{type(_e_mr).__name__}</p></div>')

    # ── 成長週期（Desmond 2026-12-12：「將成長週期放返入去 FOCUS 既 Market 子頁」）──
    #   整頁搬入「大市」分頁，唔再喺工具分頁／側欄重複入口。
    try:
        import cycle_page as _cyc
        _cyb = _cyc.build()[1]
        P.append('<div class="nxt-block cyc-embed">' + _cyb + '</div>')
    except Exception as _e_cy:                                  # noqa: BLE001
        P.append(f'<div class="nxt-block"><p class="nxt-note">成長週期出唔到：'
                 f'{type(_e_cy).__name__}</p></div>')
    P.append('</div>')

    # ② 廣度 — Market Breadth、Momentum、20% 廣度、MMTW、主尺、站上均線
    P.append(_sn.pane_open("m2"))
    P.append(_bn.block_html())
    P.append(_mb.block())
    P.append(_thrust_block(th20))
    P.append(_mmtw_block(th20))
    P.append('<div class="nxt-block"><h3>主尺 · 廣度</h3>'
             + _hint("ADL 同新高新低淨值同時 > 0 = 健康；一正一負 = 背離，減注。"))
    for k, v in [("Regime／Posture",
                  f'{br.get("regime","—")}／{(br.get("posture") or {}).get("posture","—")}'),
                 ("多空比", _f(br.get("ls_ratio_proxy"), 2)),
                 ("ADL", _f((br.get("adl") or {}).get("value"), 1)),
                 ("新高新低淨值", _f((br.get("nnnl") or {}).get("value"), 1)),
                 ("站上 40MA", _f(br.get("pct40ma"), 1) + "%"),
                 ("SPY 收市", _f(br.get("spy_close"), 2))]:
        P.append(f'<div class="nxt-kv"><span class="k">{k}</span><span class="v">{v}</span></div>')
    P.append(f'<p class="nxt-note">{br.get("universe","—")}｜狀態 {status}。'
             '呢把係主尺；Stockbee 4% 尺係另一把，唔可以加減。</p></div>')

    b = ins.get("breadth") or {}
    if b:
        P.append('<div class="nxt-block"><h3>Breadth · 站上均線</h3>'
                 + _hint("50MA 比例 < 40% ＝ 內部弱，突破容易失敗。"))
        for k, v in [("20MA", b.get("above20")), ("50MA", b.get("above50")),
                     ("200MA", b.get("above200")), ("20日新高", b.get("new_highs")),
                     ("20日新低", b.get("new_lows"))]:
            P.append(f'<div class="nxt-kv"><span class="k">{k}</span>'
                     f'<span class="v">{_f(v,1) if isinstance(v,float) else (v if v is not None else "—")}</span></div>')
        P.append('</div>')
    P.append('</div>')

    # ③ 風險 — 修正風險、宏觀逆風、Situational、VIX 16
    P.append(_sn.pane_open("m3"))
    P.append(_cr_block(cr))
    P.append(_hw_block(hw))

    # ── Situational Awareness（風險燈／延伸／結構）──
    try:
        import situational_panel as _sap
        _sah = _sap.html_block()
        if _sah:
            P.append('<div class="nxt-block"><h3>Situational · 風險狀態</h3>'
                     + _hint("三條線同一件事：價喺 21 日線上下、距 10 日／10 週線有幾延伸、結構係 HH/HL 定 LH/LL。")
                     + _sah + '</div>')
    except Exception as _e_sap:                            # noqa: BLE001
        pass

    _vx = (ins.get("vix") or {}).get("last")
    _sp = (ins.get("indices") or {}).get("SPY", {}).get("last") or br.get("spy_close")
    if _vx and _sp:
        _mv = _vx / 16.0
        P.append('<div class="nxt-block"><h3>VIX 16 規則</h3>'
                 + _hint("預期日波幅 ≈ VIX ÷ 16。波幅大 → 止蝕要闊、倉要細。")
                 + f'<div class="nxt-kv"><span class="k">VIX</span>'
                   f'<span class="v">{_vx:.2f}</span></div>'
                 f'<div class="nxt-kv"><span class="k">預期日波幅</span>'
                   f'<span class="v">±{_mv:.2f}%</span></div>'
                 f'<div class="nxt-kv"><span class="k">SPY 點數</span>'
                   f'<span class="v">±{_sp * _mv / 100:.2f}</span></div>'
                 '<p class="nxt-note">參考：12 → ±0.75%｜16 → ±1.0%｜20 → ±1.25%｜'
                 '24 → ±1.5%｜32 → ±2.0%｜40 → ±2.5%</p></div>')
    P.append('</div>')

    # ④ 板塊 — Sector Top4/Bottom2、Stages
    P.append(_sn.pane_open("m4"))
    secs = _sector_agg(rows)
    if secs:
        P.append('<div class="nxt-block"><h3>Sector · Top4 / Bottom2</h3>'
                 + _hint("Top4 揀方向，Bottom2 用嚟避開；唔好買 Bottom2 嘅反彈。")
                 + '<div class="nxt-hscroll">'
                 '<table class="nxt-tbl"><thead><tr><th>板塊</th><th>隻數</th>'
                 '<th>中位 RS</th><th>平均 1M</th></tr></thead><tbody>')
        for s in secs[:4] + secs[-2:]:
            P.append(f'<tr><td>{_zh_sector(s["sector"])}</td><td>{s["n"]}</td>'
                     f'<td>{_f(s["rs"], 0)}</td>'
                     f'<td class="{_cls(s["m1"])}">{_f(s["m1"], 1, True)}%</td></tr>')
        P.append('</tbody></table></div><p class="nxt-note">'
                 '聚合自本地有 OHLC 嘅股票，唔係官方 sector ETF。</p></div>')

    # ── Stages（Weinstein 階段分布）──
    try:
        import stages_panel as _stg
        _sh = _stg.build()
        if _sh:
            P.append('<div class="nxt-block"><h3>Stages · 階段分布</h3>'
                     + _hint("Stage 2 佔比升 = 財富效應擴散；Stage 4 過半 = 唔好做多。")
                     + _sh + '</div>')
    except Exception as _e_stg:                            # noqa: BLE001
        pass
    P.append('</div>')

    # ⑤ 資金 — Flow（機構資金）、Positioning（COT）
    P.append(_sn.pane_open("m5"))

    # ── Flow · 機構資金（@mmonis 三步重建）──
    try:
        import flows_panel as _flp
        _fh = _flp.html_block()
        if _fh:
            P.append(_fh)
    except Exception as _e_flp:                            # noqa: BLE001
        pass

    ms = pos.get("markets") or []
    if ms:
        P.append('<div class="nxt-block"><h3>Positioning · COT 大戶倉位</h3>'
                 + _hint("≤10 = 擁擠空（反彈燃料）；≥90 = 擁擠多（回落風險）。")
                 + '<div class="nxt-pills">')
        for m in ms:
            c = m.get("crowded") or "—"
            cls = "bad" if "Short" in c else ("hot" if "Long" in c else "")
            P.append(f'<span class="nxt-pill {cls}">{m.get("etf","—")} {c}</span>')
        P.append('</div><div class="nxt-hscroll"><table class="nxt-tbl"><thead><tr>'
                 '<th>市場</th><th>大戶淨倉</th><th>5年%</th><th>狀態</th></tr></thead><tbody>')
        for m in ms:
            lg = (m.get("participants") or {}).get("large") or {}
            P.append(f'<tr><td>{m.get("name","—")}</td>'
                     f'<td class="{_cls(lg.get("net"))}">{lg.get("net","—")}</td>'
                     f'<td>{_f(lg.get("idx5y"),0)}</td><td>{m.get("crowded","—")}</td></tr>')
        P.append(f'</tbody></table></div><p class="nxt-note">CFTC｜報告日 {ms[0].get("date","—")}。'
                 '≤10 擁擠空、≥90 擁擠多。</p></div>')
    else:
        P.append('<div class="nxt-block"><h3>Positioning</h3>'
                 '<p class="nxt-note" style="margin:0">DATA_UNAVAILABLE — 未跑 positioning.py</p></div>')
    P.append('</div>')

    P.append(_sn.SCRIPT)
    P.append(_sn.bar([("m1", "大市"), ("m2", "廣度"), ("m3", "風險"),
                      ("m4", "板塊"), ("m5", "資金")], on="m1"))
    P.append('</section>')

    P.append('</section>')

    # ── 主題（四階段 S1–S4）──
    try:
        P.append(_tsp.panel_html())
    except Exception as _e_th:                                  # noqa: BLE001
        P.append('<section class="nxt-panel" id="panel-theme">'
                 '<div class="nxt-block"><h3>主題 · 四階段</h3>'
                 f'<p class="nxt-note" style="margin:0">— 渲染失敗：{type(_e_th).__name__}</p>'
                 '</div></section>')

    # ── Scan（Desmond 2026-12-12：Theme 同 工具 中間加一個 Scan）──
    P.append('<section class="nxt-panel" id="panel-scan">')
    _scn = [r for r in rows if r.get("_ohlc") and r.get("rs") is not None]
    _scn.sort(key=lambda r: (r.get("rs") or 0, r.get("tight") or 0), reverse=True)
    _n_scan = len(_scn)
    _n_a50 = sum(1 for r in _scn if (r.get("above50") or 0) > 0)
    _n_hi = sum(1 for r in _scn if (r.get("newhi") or 0) > 0)
    _n_tight = sum(1 for r in _scn if (r.get("tight") or 0) >= 70)
    P.append('<div class="nxt-block"><h3>掃描 · 今日</h3>')
    for _k, _v in [("掃描總數", f"{_n_scan} 隻"),
                   ("站上 50MA", f"{_n_a50}／{_n_scan}"),
                   ("創新高", f"{_n_hi} 隻"),
                   ("TIGHT ≥70（可做突破）", f"{_n_tight} 隻")]:
        P.append(f'<div class="nxt-kv"><span class="k">{_k}</span><span class="v">{_v}</span></div>')
    P.append(f'<p class="nxt-note">掃描時間 {scr.get("as_of", "—")}｜價格至 {day}。'
             'TIGHT 低過 40 = 鬆圖，唔做突破。</p></div>')

    P.append(f'<div class="nxt-block"><h3>RS 前 20</h3>')
    if _scn:
        P.append('<div class="nxt-hscroll"><table class="nxt-tbl"><thead><tr>'
                 '<th>代號</th><th>RS</th><th>ATRX</th><th>TIGHT</th>'
                 '<th>距52高</th><th>距pivot</th><th>1M</th></tr></thead><tbody>')
        for r in _scn[:20]:
            _perf = (r.get("perf") or {}).get("1m")
            P.append(f'<tr><td><a href="https://www.tradingview.com/chart/?symbol={r["t"]}"'
                     f' target="_blank" rel="noopener">{r["t"]}</a></td>'
                     f'<td>{int(r["rs"])}</td>'
                     f'<td>{_f(r.get("atrx"), 1)}</td>'
                     f'<td>{_f(r.get("tight"), 0)}</td>'
                     f'<td>{_f(r.get("d52w", r.get("off52_tv")), 1)}%</td>'
                     f'<td>{_f(r.get("dist_pivot"), 1)}%</td>'
                     f'<td>{_f(_perf, 1)}%</td></tr>')
        P.append('</tbody></table></div>')
        P.append('<p class="nxt-note">按 RS 排。RS 高分 ≠ 可入；入場要 <a href="#panel-list">'
                 'A+ 名單</a> 嗰套（RS≥90、ATRX 0–4、距52高 ≥−10、TIGHT ≥45）。</p>')
    else:
        P.append('<p class="nxt-note" style="margin:0">今日冇掃描數據（顯示 —，唔會當 0）。</p>')
    P.append('</div>')

    P.append('<div class="nxt-block"><h3>掃描工具</h3><div class="nxt-pills">'
             + "".join(f'<a class="nxt-pill" href="{h}">{n}</a>' for n, h in [
                 ("Stock Screener", "screener.html"), ("Charts", "screenwall.html"),
                 ("Daily Scan", "dailyscan.html"), ("Setup Alert", "alerts.html"),
                 ("RS 新高", "rsnewhigh.html"), ("Tight Range", "tightscan.html"),
                 ("RS Pullback", "cm.html"), ("Weekly MM", "week.html"),
                 ("財報日曆", "earningscal.html")])
             + '</div></div>')
    P.append('</section>')

    # ── 名單 ──
    P.append('<section class="nxt-panel on" id="panel-list">')
    P.append('<div class="nxt-block"><h3>下一步</h3>'
             f'<p class="nxt-next">配額 {bud.get("quota", "—")}（{bud.get("regime", "—")}）'
             f'｜已用 {bud.get("used", "—")}｜剩 {bud.get("left", "—")}'
             f'｜{"收工" if bud.get("closed") else "可以做（只做 A+）"}</p>'
             '<p class="nxt-note">連蝕 2 單 → 當日停手；10:30 ET 後一律收工。'
             '關鍵球 0.5%（≤0.6%）、非關鍵球 0.2% 探路。</p></div>')

    P.append(f'<div class="nxt-block"><h3>A+ setup｜{len(ks)} 隻</h3>')
    if ks:
        P.append('<div class="nxt-hscroll"><table class="nxt-tbl"><thead><tr>'
                 '<th>代號</th><th>推移（13週）</th><th>4週</th><th>RS</th><th>EXT</th>'
                 '<th>TIGHT</th><th>距52高</th><th>距pivot</th></tr></thead><tbody>')
        for r in ks:
            d52 = r.get("d52w", r.get("off52_tv"))
            P.append(f'<tr><td><a href="https://www.tradingview.com/chart/?symbol={r["t"]}"'
                     f' target="_blank" rel="noopener">{r["t"]}</a></td>'
                     f'<td>{_spark((sp13.get(r["t"]) or {}).get("v"), (sp13.get(r["t"]) or {}).get("pos4",""))}</td>'
                     f'<td>{(sp13.get(r["t"]) or {}).get("pos4","—")}</td>'
                     f'<td>{int(r["rs"])}</td>'
                     f'<td>{_f(r.get("atrx"),1)}</td><td>{_f(r.get("tight"),0)}</td>'
                     f'<td>{_f(d52,1)}%</td>'
                     f'<td>{_f(r.get("dist_pivot"),1)}%</td></tr>')
        P.append('</tbody></table></div>')
    else:
        P.append('<p class="nxt-note" style="margin:0">今日冇 A+ 候選。</p>')
    P.append('<p class="nxt-note"><a href="screener.html">Stock Screener（744 隻）</a>｜'
             '<a href="peg.html">PEG 清單</a>｜<a href="alerts.html">Setup Alert</a>｜'
             '<a href="screenwall.html">Charts</a></p></div>')
    try:
        import weekly_block as _wb
        P.append(_wb.block())
    except Exception:                                         # noqa: BLE001
        pass
    try:
        import wl_panel as _wl
        P.append('<div class="nxt-block">' + _wl.build() + '</div>')
    except Exception as _e:                                    # noqa: BLE001
        P.append(f'<div class="nxt-block"><p class="nxt-note">WL 清單出唔到：{type(_e).__name__}</p></div>')
    P.append(_tv_block())
    P.append('</section>')

    # ── 工具 ──
    P.append('<section class="nxt-panel" id="panel-tools">')
    for g, items in [
            ("選股", [("Stock Screener", "screener.html"), ("Charts", "screenwall.html"),
                      ("PEG 清單", "peg.html"), ("Setup Alert", "alerts.html"),
                      ("Daily Scan", "dailyscan.html"), ("RS 新高", "rsnewhigh.html"),
                      ("財報日曆", "earningscal.html")]),
            ("大市", [("環境熱力圖", "regimeheat.html"), ("市場簡報", "briefing.html"),
                      ("Market Monitor", "mm.html"),
                      ("Put/Call", "putcall.html"), ("投降儀表", "feargauge.html")]),
            ("成績", [("Review", "review.html"), ("覆盤（R／期望值）", "review2.html"),
                      ("Think in R", "thinkinr.html"), ("Backtest", "backtest.html"),
                      ("系統審計", "audit.html"), ("Edge Improving", "edgeimprove.html")]),
            ("流程", [("每日流程", "process.html"), ("使用手冊", "howto.html"),
                      ("倉位計算機", "calculator.html"), ("交易日誌", "logbook.html")]),
            ("方法", [("Luk 手冊", "lukplaybook.html"), ("Qullamaggie 手冊", "qmb.html"),
                      ("MODEL BOOK", "modelbook.html"), ("外部數據源", "external.html")])]:
        P.append(f'<div class="nxt-block"><h3>{g}</h3><div class="nxt-pills">')
        P.append("".join(f'<a class="nxt-pill" href="{h}">{n}</a>' for n, h in items))
        P.append('</div></div>')
    P.append('<p class="nxt-note">全部唯讀、研究用途，非買入指令。'
             '缺失顯示 —，唔會當 0。</p>')
    P.append('</section>')

    P.append('<nav class="nxt-tabs">')
    # ★ Desmond 2026-12-12：「之後我禁左 scan 需要幫我跳去呢頁」→ Scan = Stock Wall 真連結。
    #   唔帶 ?t=/?p=/?v=：v 係 cache-buster 會過期、t 係上次揀嘅股會過時。
    _scan_url = "screenwall.html"
    for _id, _n in [("list", "FOCUS"), ("market", "Market"), ("theme", "Theme"),
                    ("scan", "Scan"), ("tools", "工具")]:
        if _id == "scan":
            P.append(f'<a href="{_scan_url}" data-tab="scan" data-href="{_scan_url}">'
                     f'<span>{_n}</span><span class="nxt-dot"></span></a>')
            continue
        _on = ' class="on"' if _id == "list" else ""
        P.append(f'<a href="#{_id}" data-tab="{_id}"{_on}>'
                 f'<span>{_n}</span><span class="nxt-dot"></span></a>')
    P.append('</nav>')
    try:
        _ap = {r["t"] for r in ks if r.get("t")}
        if _ap:
            def _mk(m):
                t = m.group(2)
                if t not in _ap or 'nl-aplus' in m.group(1):
                    return m.group(0)
                return m.group(1).replace('<a ', '<a class="nl-aplus" ', 1) + t + m.group(3)
            _h = re.sub(r'(<a[^>]*>)([A-Z]{1,5})(</a>)', _mk, "".join(P))
            P.clear()
            P.append(_h)
    except Exception:                                          # noqa: BLE001
        pass
    P.append(f"<script>{JS}</script>")
    P.append('</div>')
    return ("交易台 · 今日", "".join(P))
