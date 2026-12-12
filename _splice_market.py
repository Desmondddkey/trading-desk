# -*- coding: utf-8 -*-
"""_splice_market.py — 一次性：把 nel_home.py 的 panel-market 拆成 5 個子分頁。

跑完自己刪。守則：新段落必須包含舊段落每一行（除咗刻意改寫嘅 5 行），
否則唔寫入 —— 寧願報錯，唔好靜靜漏一個 block。
"""
import ast
import io
import sys

P = r"C:/Users/rain0/trading-os-web/nel_home.py"
src = io.open(P, encoding="utf-8").read()

START = "    # ── 今日 ──\n    # ── 大市 ──\n"
END = "    P.append('</section>')\n\n    # ── 主題（四階段 S1–S4）──"

i = src.index(START)
j = src.index(END)
old = src[i:j]

NEW = '''    # ── 大市（Desmond 2026-12-12：16 個 block 太亂，分 5 個子分頁）──
    #   大市／廣度／風險／板塊／資金。子分頁 bar = subnav（唯一實作），
    #   bar 排最後才 sticky 貼住底部 nav 跟住 scroll 走。
    import subnav as _sn
    P.append('<section class="nxt-panel" id="panel-market">')

    # ① 大市 — 指數卡、指數 vs 均線、MRI、成長週期
    P.append(_sn.pane_open("m1", on=True))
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

'''

# ── 守門：舊段落每一行（除刻意改寫）都要在新段落出現過 ──
ALLOW_GONE = {
    "P.append('<section class=\"nxt-panel\" id=\"panel-market\">')",
    "if secs:",
    "# ── 今日 ──",
    "# ── 大市 ──",
}
old_lines = [ln.rstrip() for ln in old.splitlines() if ln.strip()]
new_lines = {ln.strip() for ln in NEW.splitlines()}
missing = [ln for ln in old_lines if ln.strip() not in new_lines
           and ln.strip() not in ALLOW_GONE]
if missing:
    print("ABORT — 新段落漏咗 %d 行：" % len(missing))
    for ln in missing:
        print("   ", ln)
    sys.exit(1)

out = src[:i] + NEW + src[j:]
ast.parse(out)
io.open(P, "w", encoding="utf-8", newline="\n").write(out)
print("OK 寫入 nel_home.py（舊 %d 行 → 新 %d 行）" % (len(old.splitlines()),
                                                   len(NEW.splitlines())))
