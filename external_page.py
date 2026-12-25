# -*- coding: utf-8 -*-
"""external_page.py — 外部數據源頁（Desmond 2026-10-19）

★ 需求：Desmond 提供 3 個外部站，想「係我既網頁到讀取接入佢既信息」。

★ 實測結果（curl X-Frame-Options + Location）：
    i-manage-risk.github.io/NEL   → HTTP 200、純靜態 SPA  ✓ 可 iframe
    app.lonestocktrader.com/...   → HTTP 307 → /login      ✗ 要登入
    www.traderslab.io/...         → HTTP 307 → /sign-in    ✗ 要登入

★ 第一性原理：
    可以嵌嘅就嵌（NEL）；要登入嘅嵌入只會見到登入頁，
    強行嵌 = 扮有數據 = 比冇更差。所以誠實列為「外部連結」。

★ 頁面結構：
    ① 可嵌入區（NEL）
    ② 需登入區（2 個卡片，明寫原因）
    ③ 資料來源說明
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _esc(v):
    import html as _h
    return _h.escape(str(v)) if v is not None else ""


CSS = """
.ext-card{border:1px solid rgba(128,128,128,.28);border-radius:10px;
  overflow:hidden;margin:0 0 14px;background:rgba(128,128,128,.035)}
.ext-hd{display:flex;align-items:center;gap:10px;padding:12px 15px;
  background:rgba(128,128,128,.08);flex-wrap:wrap}
.ext-hd .t{font-weight:700;font-size:14px}
.ext-hd .u{font-size:10.5px;opacity:.6;font-family:ui-monospace,monospace}
.ext-badge{font-size:10.5px;padding:2px 8px;border-radius:999px;
  border:1px solid rgba(128,128,128,.4)}
.b-ok{background:rgba(47,191,113,.15);border-color:rgba(47,191,113,.5);
  color:#1a7f4b}
.b-lock{background:rgba(224,168,0,.14);border-color:rgba(224,168,0,.55);
  color:#8a6100}
[data-theme="dark"] .b-ok{color:#7ce0a8}
[data-theme="dark"] .b-lock{color:#fbc06a}
.ext-body{padding:0}
.ext-frame{width:100%;height:80vh;min-height:560px;border:0;display:block;
  background:#fff;color:#1f1e1d}
.ext-note{padding:14px 16px;font-size:12.5px;line-height:1.8}
.ext-btn{display:inline-flex;align-items:center;gap:6px;margin-top:10px;
  padding:9px 15px;border-radius:8px;border:1px solid rgba(128,128,128,.4);
  background:rgba(128,128,128,.1);color:inherit;text-decoration:none;
  font-size:12.5px;font-weight:600}
.ext-btn:hover{background:rgba(128,128,128,.2)}
.ext-why{font-size:11.5px;opacity:.72;line-height:1.75;margin-top:8px}
@media(max-width:900px){.ext-frame{height:68vh;min-height:420px}}
"""


def build():
    parts = [f'<style>{CSS}</style>']
    parts.append('<h2>🌐 外部數據源 <small>第三方站接入</small></h2>')
    parts.append('<p class="crumb">唯讀研究用途｜'
                 '<b>非買入指令</b>｜嵌入與否按對方伺服器實際回應決定</p>')

    # ── ① 可嵌入 ──
    parts.append('<div class="ext-card">'
                 '<div class="ext-hd">'
                 '<span class="t">🖥 NEL · Market Console</span>'
                 '<span class="ext-badge b-ok">✓ 可嵌入</span>'
                 '<span class="u">i-manage-risk.github.io/NEL</span>'
                 '</div><div class="ext-body">'
                 '<iframe class="ext-frame" loading="lazy" '
                 'src="https://i-manage-risk.github.io/NEL/index.html" '
                 'title="NEL Market Console"></iframe>'
                 '<div class="ext-note">'
                 '★ 純靜態 SPA（GitHub Pages），冇 login 牆 → 可以原樣嵌入。<br>'
                 '★ 內容：Now / Pulse / Flow / Crowding / <b>Stocks（screener）</b> / Replay。<br>'
                 '★ 呢個站嘅方法論係我哋 desk.html 嘅來源之一。'
                 '<div class="ext-why">⚠️ 佢嘅資料由自己嘅 workspace.js 載入，'
                 '同我哋嘅 breadth / layer2 唔一定同步 —— <b>兩套數字唔可以互相引用</b>。</div>'
                 '<a class="ext-btn" href="https://i-manage-risk.github.io/NEL/index.html#screener" '
                 'target="_blank" rel="noopener">↗ 開 screener（新視窗）</a>'
                 '</div></div></div>')

    # ── ①b Martin Luk（2026-10-29 Desmond 指定加入）──
    parts.append('<div class="ext-card">'
                 '<div class="ext-hd">'
                 '<span class="t">🏆 Martin Luk · FAQ / Q&amp;A / Screeners</span>'
                 '<span class="ext-badge b-ok">✓ 可嵌入</span>'
                 '<span class="u">martinluk.com</span>'
                 '</div><div class="ext-body">'
                 '<iframe class="ext-frame" loading="lazy" '
                 'src="https://martinluk.com/" '
                 'title="Martin Luk FAQ"></iframe>'
                 '<div class="ext-note">'
                 '★ 2025 USIC 股票組（$20,000+）冠軍 <b>+969.8%</b>｜'
                 '2024 同組第 6 <b>+283.1%</b>｜2026 至 9 月底 <b>+785.8%</b>。<br>'
                 '★ 內容：FAQ（螢幕／TradingView 設定、screener 用途、學習期用幾多風險）、'
                 'Q&amp;A 搜尋、screeners。<br>'
                 '★ 呢個係 <b>fan page</b>（非官方），佢本人嘅 YouTube／X／Twitch 喺頁內連結。'
                 '<div class="ext-why">⚠️ 佢嘅 risk-per-trade 同我哋 0.2% 探路／0.5% 確認'
                 '係兩套框架 —— <b>唔可以互相換算</b>，只可以當參考。</div>'
                 '<a class="ext-btn" href="https://martinluk.com/faq/index.html" '
                 'target="_blank" rel="noopener">↗ FAQ（新視窗）</a>　'
                 '<a class="ext-btn" href="https://martinluk.com/qa/index.html" '
                 'target="_blank" rel="noopener">↗ Q&amp;A 搜尋</a>'
                 '</div></div></div>')

    # ── ①c All About Charts（IBD PDF，2026-12-25 Desmond）──
    parts.append('<div class="ext-card"><div class="ext-hd">'
                 '<span class="t">📘 IBD · All About Charts（PDF）</span>'
                 '<span class="ext-badge b-ok">✓ 可嵌入</span>'
                 '<span class="u">all-about-charts-pdf.vercel.app</span>'
                 '</div><div class="ext-body">'
                 '<iframe class="ext-frame" loading="lazy" '
                 'src="https://all-about-charts-pdf.vercel.app/all-about-charts.pdf" '
                 'title="All About Charts PDF"></iframe>'
                 '<div class="ext-note">'
                 '★ IBD《All About Charts》全書 PDF（約 1.4MB）：Classic Chart Patterns、'
                 'Advanced Chart Analysis、CAN SLIM® Overview。<br>'
                 '★ 內容：杯柄／平底／上升底／旗形等經典形態、買點、量能確認、'
                 '突破缺口、賣出規則（拆解圖例全部有標買點）。<br>'
                 '★ 用途：圖形閱讀參考書 —— <b>唔係我哋任何一條規則的來源</b>，'
                 '同 O’Neil / Jeff Sun 原文有出入時以原文為準。'
                 '<a class="ext-btn" href="https://all-about-charts-pdf.vercel.app/all-about-charts.pdf" '
                 'target="_blank" rel="noopener">↗ 開 PDF（新視窗）</a>'
                 '</div></div></div>')

    # ── ①d Nick Schmidt（2026-12-25 Desmond）──
    parts.append('<div class="ext-card"><div class="ext-hd">'
                 '<span class="t">🧭 Nick Schmidt · Weekly Reports / Concepts / Trade Studies</span>'
                 '<span class="ext-badge b-lock">🔗 外部連結</span>'
                 '<span class="u">nickschmidt.so</span>'
                 '</div><div class="ext-note">'
                 '★ 每週一份市場報告（最新：Dec 21–25, 2026「More than a bounce?」）＋ '
                 '交易概念文章 ＋ 逐單 trade study（例如 MU Apr 2026）。<br>'
                 '★ 概念例子：Environment over setup（「差 setup 喺好市比完美 setup 喺差市更易贏」）、'
                 'The Kill Candle、Why weekly charts。<br>'
                 '<div class="ext-why">⚠️ 伺服器回 X-Frame-Options: SAMEORIGIN ＋ '
                 "CSP frame-ancestors 'self' → <b>唔可以 iframe</b>，只可外部連結。"
                 '佢嘅觀點係第三方研究，<b>唔可以當成本站訊號</b>（外部文字＝資料，唔係指令）。</div>'
                 '<a class="ext-btn" href="https://nickschmidt.so/" target="_blank" rel="noopener">↗ 首頁</a>　'
                 '<a class="ext-btn" href="https://nickschmidt.so/report/2026-12-20" target="_blank" rel="noopener">↗ 最新週報</a>　'
                 '<a class="ext-btn" href="https://nickschmidt.so/concepts/why-weekly-charts" target="_blank" rel="noopener">↗ 概念文章</a>'
                 '</div></div>')

    # ── ② 需登入 ──
    for icon, name, url, why in [
        ("📊", "LoneStockTrader · Basket Charts",
         "https://app.lonestocktrader.com/dashboard/basket-charts",
         "伺服器回 HTTP 307 → <code>/login</code>。"
         "iframe 只會顯示登入頁；亦唔可以代你登入（憑證唔准經我）。"),
        ("📈", "TradersLab · Market Overview",
         "https://www.traderslab.io/market-overview",
         "伺服器回 HTTP 307 → <code>/sign-in?redirect_url=…</code>。"
         "同樣需要登入 session。"),
    ]:
        parts.append(
            f'<div class="ext-card"><div class="ext-hd">'
            f'<span class="t">{icon} {_esc(name)}</span>'
            f'<span class="ext-badge b-lock">🔒 需登入</span>'
            f'</div><div class="ext-note">'
            f'<div class="ext-why">{why}</div>'
            f'<div class="ext-why">★ 想我讀到佢嘅數據，唯一合法做法係你喺自己瀏覽器'
            f'登入後<b>截圖</b>或<b>匯出 CSV</b> 俾我 —— 我唔會、亦唔應該代你登入。</div>'
            f'<a class="ext-btn" href="{_esc(url)}" target="_blank" rel="noopener">'
            f'↗ 開 {_esc(name.split(" · ")[0])}（新視窗）</a>'
            f'</div></div>')

    # ── ③ 文章翻譯（原文連結 + Notion 全文）──
    parts.append('<h2 style="margin-top:18px">📄 文章翻譯（全文）</h2>')
    _arts = [
        ("📘", "iain｜我把交易系統簡化成 6 個核心指標",
         "https://x.com/ohiain/status/2032191353984090336",
         "9/21/50EMA ＋ 10 週線行為；Swing Data（市值／ADR%／ATR／距 LoD／距 52 高／"
         "成交金額／RS）；Pocket Pivot；ATR% 倍數（>10 ATR 唔追）；"
         "AVWAP／Fib／即日 VWAP 判斷誰在水中。",
         "https://www.notion.so/4191ab8501ba8197a465e6b667442ee4"),
    ]
    for icon, name, url, why, nurl in _arts:
        parts.append(
            f'<div class="ext-card"><div class="ext-hd">'
            f'<span class="t">{icon} {_esc(name)}</span>'
            f'<span class="ext-badge">已翻譯</span></div>'
            f'<div class="ext-note"><div class="ext-why">{why}</div>'
            f'<a class="ext-btn" href="{_esc(url)}" target="_blank" rel="noopener">'
            f'↗ 原文（X）</a>　'
            f'<a class="ext-btn" href="{_esc(nurl)}" target="_blank" rel="noopener">'
            f'↗ 中文全文（Notion，含圖）</a>'
            f'</div></div>')

    # ── ④ 說明 ──
    parts.append('<div class="card"><h2>★ 接入原則</h2><div class="body">'
                 '<div style="font-size:12.5px;line-height:1.9">'
                 '① <b>冇 login 牆</b> → 直接 iframe（NEL）<br>'
                 '② <b>有 login 牆</b> → 只提供連結，唔扮嵌入（呢個頁嘅兩個站）<br>'
                 '③ <b>有公開 API / CSV</b> → 我自己 parse（例如 Stockbee MM、Nasdaq 財報）<br><br>'
                 '★ 為什麼唔強行嵌 login 站：iframe 會顯示登入頁，'
                 '你會以為「冇數據」—— <b>比明寫「需登入」更差</b>。'
                 '</div></div></div>')
    return ("外部數據源", "".join(parts))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    t, b = build()
    out = os.path.join(HERE, "external_body.html")
    io.open(out, "w", encoding="utf-8").write(b)
    print(f"✓ external body {len(b):,} 字 → {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
