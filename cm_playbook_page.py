# -*- coding: utf-8 -*-
"""cm_playbook_page.py — 1CHARTMASTER PLAYBOOK（Desmond 2026-12-06）

全文照 Desmond 貼嘅內容整理成分節可掃讀版本（唔改佢意思、唔加自己解釋）。
放喺側欄 PLAYBOOK 分組。
"""
from __future__ import annotations

CSS = """
.cmp h2{margin-bottom:4px}
.cmp .lead{opacity:.72;margin:0 0 14px;line-height:1.65}
.cmp .box{border:1px solid rgba(148,163,184,.28);border-radius:10px;
  padding:12px 14px;margin:0 0 12px}
.cmp .box h3{margin-top:0}
.cmp h4{margin:14px 0 4px;font-size:12.5px;opacity:.7;font-weight:700;letter-spacing:.2px}
.cmp ul{margin:6px 0 0;padding-left:16px}
.cmp li{margin:0 0 5px;line-height:1.6}
.cmp b{font-weight:700}
.cmp .k{color:#16a34a;font-weight:700}
.cmp .warn{color:#ef4444;font-weight:700}
.cmp .math{border-left:3px solid #2563eb;padding-left:12px;margin:10px 0}
"""


def build():
    body = f"""<style>{CSS}</style><div class="cmp">
<h2>1CHARTMASTER PLAYBOOK <small>結構性動能 × HVE 系統</small></h2>
<p class="lead">結合「機構最迫切買盤需求」＋「價格結構壓縮」＋「數學化風險管理」，
捕捉高速成長股爆發走勢。進場同失效判斷，嚴格依據乾淨嘅日線／週線價格走勢。</p>

<div class="box">
<h3>策略 1：核心結構性波段交易系統</h3>
<p class="lead" style="margin-bottom:8px">只做相對強度最強嘅優質標的，喺日線／週線直接針對關鍵均線做結構性壓縮交易。</p>

<h4>第一階段：篩選與選股</h4>
<ul>
<li><b>頂尖相對強度（RS）</b>：鎖定積極跑贏 $SPY／$QQQ 嘅市場龍頭。優先選<b>正突破至「藍天」區</b>、
創歷史新高，或<b>緊貼歷史阻力下方盤整</b>嘅標的 —— 證明佢唔受大市賣壓影響。</li>
<li><b>真正嘅基本面引擎</b>：要有無可辯駁嘅機構買盤動力，例如近期「<b>財報超預期並上調指引</b>」，
或強勁長期趨勢（AI 資料中心基建、下一代半導體元件）。</li>
</ul>

<h4>第二階段：交易形態與波動率壓縮</h4>
<ul>
<li>絕不追高遠離支撐嘅標的。耐心等短期賣壓枯竭，讓均線追上股價。</li>
<li><b>高位緊密旗形（HTF）</b>：急漲後橫向整理、拒絕大幅回檔 → 機構正在護盤。</li>
<li><b>「蹲姿」形態</b>：股價緊貼關鍵動態均線蹲下 —— <b>週線用 8 週 EMA</b>、
<b>日線用 21 日 EMA</b>，作為回檔最終參考，判斷佢係「準備即刻發動」定「需要更多時間」。</li>
<li><b>內包日 + 成交量枯竭（VDU）</b>：窄幅日 K 完全落喺前一日區間內。
蹲姿時成交量必須完全消失 → 流通籌碼已被吸收。</li>
</ul>

<h4>第三階段：日線執行與失效判斷</h4>
<ul>
<li><b>觸發</b>：股價乾淨突破當前日線盤整樞紐（內包日高點、旗形高點、下降趨勢阻力）。</li>
<li><b>停損</b>：以<b>盤整形態結構性低點</b>為依據 —— 蹲姿 K 線低點、內包日低點、
或關鍵支撐均線（8 週 EMA）正下方。</li>
<li><span class="warn">一觸發即反向跌破該低點 ⇒ 蹲姿未準備好，立即平倉，不猶豫。</span></li>
</ul>
</div>

<div class="box">
<h3>策略 2：HVE（歷史最高成交量）突破</h3>
<p class="lead" style="margin-bottom:8px">專用超高確信策略，只用於公司歷史上嘅里程碑事件 ＋ 機構需求絕對迫切嘅情況。</p>
<ul>
<li><b>形態</b>：掃描創下<b>歷史最高成交量</b>嘅股票，通常伴隨大幅跳空上漲、突破歷史新高，
或由機構數月盤整區間突破。</li>
<li><b>市場心理</b>：市場結構永久性轉變 —— 大型基金爭相同時建倉。
呢個歷史性成交量特徵，<b>永久改變股票嘅走勢特性</b>。</li>
</ul>
<h4>執行</h4>
<ul>
<li><b>HVE 當日進場</b>：若突破 K 線乾淨突破關鍵價位、且日線結構性低點明確，即日進場。</li>
<li><b>首次回檔（高勝率）</b>：若跳空太大、日線風險難控 → 放入高優先觀察清單，
等<b>首次有序回檔／蹲姿回落至 8 週 EMA</b> 才買，因為機構會守住 HVE 當日底部。</li>
</ul>
</div>

<div class="box">
<h3>系統數學：非對稱期望值</h3>
<div class="math">
<ul>
<li><b>風險</b>：喺緊密旗形／結構性蹲姿轉折點進場，到日線停損通常只有 <span class="k">1%–3%</span>。</li>
<li><b>報酬</b>：高 RS 龍頭或 HVE 催化股突破樞紐後，數日可走 <span class="k">10%–15%+</span>。</li>
<li><b>比率</b>：清晰嘅 <span class="k">1 : 5</span>（冒 $1 賺 $5）。</li>
<li><b>期望值</b>：唔需要高勝率。<b>勝率 25%–30%</b> 已足夠 ——
超大獲利單放大嚴格控管嘅小額虧損，令帳戶喺大量樣本下幾何級成長。</li>
</ul>
</div>
</div>
</div>"""
    try:
        import playbook_notes as _pn
        body += ('<div class="nxt-block" style="margin-top:14px"><h3>文章庫</h3>'
                 + _pn.html() + '</div>')
    except Exception as _e_pn:                              # noqa: BLE001
        body += f'<p class="nxt-note">文章庫未載入：{type(_e_pn).__name__}</p>'
    return "1CHARTMASTER PLAYBOOK", body, {"kind": "playbook", "src": "1chartmaster"}
