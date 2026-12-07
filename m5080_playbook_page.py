# -*- coding: utf-8 -*-
"""m5080_playbook_page.py — PLAYBOOK：Mark Minervini 50/80 規律（資料照圖整理，不自行加規則）"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "m5080_cases.json")

CSS = """
.mp-wrap{max-width:940px;line-height:1.7}
.mp-lead{background:rgba(148,163,184,.10);border-left:3px solid #f59e0b;padding:10px 12px;
  border-radius:0 8px 8px 0;margin:8px 0 16px;font-size:13px}
.mp-lead b{color:#f59e0b}
.mp-h{font-size:13px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;
  color:#8b9bb0;margin:22px 0 8px}
.mp-scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
.mp-tbl{width:100%;min-width:480px;border-collapse:collapse;font-size:12.5px;font-variant-numeric:tabular-nums}
.mp-tbl th{text-align:left;color:#8b9bb0;font-weight:600;padding:6px 8px;
  border-bottom:1px solid rgba(148,163,184,.25);white-space:nowrap}
.mp-tbl td{padding:6px 8px;border-bottom:1px solid rgba(148,163,184,.10)}
.mp-tbl td:last-child{text-align:right}
.mp-num{font-variant-numeric:tabular-nums}
.mp-neg{color:#ef4444;font-weight:700}
.mp-box{border:1px solid rgba(148,163,184,.25);border-radius:10px;padding:12px;margin:10px 0}
.mp-box h4{margin:0 0 6px;font-size:13px}
.mp-cards{display:none}
.mp-card{border:1px solid rgba(148,163,184,.22);border-radius:9px;padding:9px 10px;margin-bottom:8px}
.mp-card .tk{font-weight:800;font-size:13px}
.mp-card .row{font-size:12px;margin-top:3px;display:flex;justify-content:space-between;gap:10px}
.mp-card .row span:last-child{font-variant-numeric:tabular-nums}
@media(max-width:700px){
  .mp-scroll{display:none}
  .mp-cards{display:block}
}
.mp-src{font-size:11.5px;opacity:.6;margin-top:18px;line-height:1.6}
"""

BODY = """
<div class="mp-wrap">
  <h2 style="font-size:20px;font-weight:800;margin:0">50/80 規律 · Mark Minervini</h2>

  <div class="mp-lead">
    長期領漲股見了<strong>大頂</strong>之後：<b>80% 會跌掉一半</b>，<b>50% 會跌掉 80%</b>。<br>
    平均要跌 <b>70%</b>，不少跌掉 <b>90% 以上</b>，再回不來。
  </div>

  <div class="mp-h">兩個數的讀法</div>
  <div class="mp-box">
    <h4>① 跌掉一半的裡面，62.5% 會接着跌到 80%</h4>
    <div>所以「跌了一半」不是終點，而是<strong>下一段跌幅的起點</strong>。</div>
  </div>
  <div class="mp-box">
    <h4>② 跌掉一半不算便宜</h4>
    <div>看着打折去買龍頭之前，先想 50/80 規律（原文：2020 年 2 月）。</div>
  </div>
  <div class="mp-box">
    <h4>③ 跌幅從最高價算，不是從買入價</h4>
    <div>跌掉一半＝<strong>離最高價少了一半</strong>；你自己的成本同呢條線無關。</div>
  </div>

  <div class="mp-h">規律適用嘅對象</div>
  <div><strong>長期領漲股</strong> —— 一輪牛市裡漲得最多、帶着大盤走的那批。跌得差不多了，也跟着大盤走。</div>

  <div class="mp-h">案例（圖中數字）</div>
  <div class="mp-scroll"><table class="mp-tbl">
    <thead><tr><th>股票</th><th>最高</th><th>跌一半</th><th>最新（12/4）</th><th>距最高</th></tr></thead>
    <tbody>
      <tr><td>Intel</td><td class="mp-num">142.35（6/30）</td><td class="mp-num">71.17</td>
          <td class="mp-num">49.16（11/25）</td><td class="mp-neg">−65.5%</td></tr>
      <tr><td>Coinbase</td><td class="mp-num">444.65（2025-07-18）</td><td class="mp-num">222.32</td>
          <td class="mp-num">90.67（12/4）</td><td class="mp-neg">−79.6%</td></tr>
      <tr><td>MicroStrategy</td><td class="mp-num">457.22（2025-07-16）</td><td class="mp-num">228.61</td>
          <td class="mp-num">63.53（12/4）</td><td class="mp-neg">−86.1%</td></tr>
      <tr><td>NVIDIA</td><td class="mp-num">243.37（10/6）</td><td class="mp-num">121.69</td>
          <td class="mp-num">138.81（12/4）</td><td class="mp-num">−43.0%</td></tr>
    </tbody>
  </table></div>

  <div class="mp-cards">
    <div class="mp-card"><div class="tk">Intel</div>
      <div class="row"><span>最高 6/30</span><span>142.35</span></div>
      <div class="row"><span>跌一半</span><span>71.17</span></div>
      <div class="row"><span>最新 11/25</span><span>49.16</span></div>
      <div class="row"><span>距最高</span><span class="mp-neg">−65.5%</span></div></div>
    <div class="mp-card"><div class="tk">Coinbase</div>
      <div class="row"><span>最高 2025-07-18</span><span>444.65</span></div>
      <div class="row"><span>跌一半</span><span>222.32</span></div>
      <div class="row"><span>最新 12/4</span><span>90.67</span></div>
      <div class="row"><span>距最高</span><span class="mp-neg">−79.6%</span></div></div>
    <div class="mp-card"><div class="tk">MicroStrategy</div>
      <div class="row"><span>最高 2025-07-16</span><span>457.22</span></div>
      <div class="row"><span>跌一半</span><span>228.61</span></div>
      <div class="row"><span>最新 12/4</span><span>63.53</span></div>
      <div class="row"><span>距最高</span><span class="mp-neg">−86.1%</span></div></div>
    <div class="mp-card"><div class="tk">NVIDIA</div>
      <div class="row"><span>最高 10/6</span><span>243.37</span></div>
      <div class="row"><span>跌一半</span><span>121.69</span></div>
      <div class="row"><span>最新 12/4</span><span>138.81</span></div>
      <div class="row"><span>距最高</span><span>−43.0%</span></div></div>
  </div>
  <div style="font-size:12px;opacity:.7;margin-top:6px">
    NVIDIA 未跌到一半線（最低 124.50 距一半線只差 2.81）—— 圖中標題：「英偉達離這兩條線多遠」。
  </div>

  <div class="mp-h">關於作者</div>
  <div>Mark Minervini：兩屆美國投資錦標賽冠軍（1997 年 155%、2021 年 334.8%）。50/80 是規律的名字，2020 年起常提；
    2020 年 10 月 15 日起做空，11 月 19 日回補。</div>

  <div class="mp-src">
    來源：Desmond 提供之圖（2026-12-06）。價格為 Nasdaq 官網日線，每根為一週的開、高、低、收；
    規律語句出自 Minervini 2021 年 1 月與 2020 年 2 月在 X 上的貼文。<br>
    本頁只整理原文，不加入我自己的推論；任何衍生指標（例如掃描器標籤）會另行標明定義。
  </div>
</div>
"""


def build():
    return ("50/80 規律", f"<style>{CSS}</style>" + BODY)
