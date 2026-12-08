# -*- coding: utf-8 -*-
"""stages_panel.py — 大市 › Stages 面板（甜甜圈 + 堆疊面積，3M/6M/12M）

數據：data/stages_market.json（stages_market.py 產生）
全部百分比以「當日有數據的股票」為分母；缺失不計入（不會當 0）。
"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "stages_market.json")

C = {"adv": "#3b82f6", "base": "#a78bfa", "top": "#f5c542", "dec": "#ec4899"}
NAME = {"adv": "Stage 2 · Advancing", "base": "Stage 1 · Basing",
        "top": "Stage 3 · Topping", "dec": "Stage 4 · Declining"}

CSS = """
.st-wrap{font-size:12px}
.st-grid{display:grid;grid-template-columns:300px 1fr;gap:12px}
.st-box{border:1px solid rgba(148,163,184,.22);border-radius:10px;padding:10px}
.st-h{font-size:12.5px;font-weight:800;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center}
.st-btn{border:1px solid rgba(148,163,184,.3);background:transparent;color:inherit;border-radius:5px;
  padding:2px 8px;font-size:11px;cursor:pointer;margin-left:4px}
.st-btn.on{background:#3b82f6;border-color:#3b82f6;color:#fff}
.st-legend{display:flex;gap:12px;flex-wrap:wrap;font-size:11px;margin-bottom:6px}
.st-legend b{font-weight:700}
.st-row{display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid rgba(148,163,184,.10)}
.st-dot{width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:5px}
.st-note{font-size:11px;opacity:.55;margin-top:10px;line-height:1.6}
@media(max-width:820px){.st-grid{grid-template-columns:1fr}}
"""

JS = r"""
<script>
(function(){
  var D=window.__STG__; if(!D) return;
  var C={adv:'#3b82f6',base:'#a78bfa',top:'#f5c542',dec:'#ec4899'};
  var K=['adv','base','top','dec'];
  function donut(){
    var W=220,H=220,r=88,ri=58,cx=W/2,cy=H/2;
    var last=D.last, tot=0; K.forEach(function(k){tot+=last[k]||0;});
    var a=-Math.PI/2, out=['<svg viewBox="0 0 '+W+' '+H+'" width="100%" height="220">'];
    K.forEach(function(k){
      var v=(last[k]||0)/ (tot||1), a2=a+v*2*Math.PI;
      var x1=cx+r*Math.cos(a), y1=cy+r*Math.sin(a), x2=cx+r*Math.cos(a2), y2=cy+r*Math.sin(a2);
      var xi2=cx+ri*Math.cos(a2), yi2=cy+ri*Math.sin(a2), xi1=cx+ri*Math.cos(a), yi1=cy+ri*Math.sin(a);
      var lg=(a2-a)>Math.PI?1:0;
      out.push('<path d="M'+x1.toFixed(1)+' '+y1.toFixed(1)+' A'+r+' '+r+' 0 '+lg+' 1 '+x2.toFixed(1)+' '+y2.toFixed(1)+
               ' L'+xi2.toFixed(1)+' '+yi2.toFixed(1)+' A'+ri+' '+ri+' 0 '+lg+' 0 '+xi1.toFixed(1)+' '+yi1.toFixed(1)+' Z" fill="'+C[k]+'"/>');
      a=a2;
    });
    out.push('<text x="'+cx+'" y="'+(cy-2)+'" text-anchor="middle" font-size="26" font-weight="800" fill="currentColor">'+
             Math.round(last.adv)+'%</text>');
    out.push('<text x="'+cx+'" y="'+(cy+16)+'" text-anchor="middle" font-size="10" fill="currentColor" opacity=".6">Stage 2</text>');
    out.push('</svg>');
    document.getElementById('stDonut').innerHTML=out.join('');
  }
  function area(months){
    var h=D.hist.slice(-Math.round(months*4.33));
    var W=560,H=210,PB=16,PT=6;
    var n=h.length; if(!n) return;
    var step=(W-2)/Math.max(1,n-1);
    function X(i){return 1+i*step;}
    function Y(p){return PT+(100-p)/100*(H-PT-PB);}
    var cum=[], out=['<svg viewBox="0 0 '+W+' '+H+'" width="100%" height="'+H+'">'];
    var prev={adv:0,base:0,top:0,dec:0};
    K.forEach(function(k){
      var top=[], bot=[];
      for(var i=0;i<n;i++){
        var b=prev[k], t=prev[k]+(h[i][k]||0);
        bot.push([X(i),Y(b)]); top.push([X(i),Y(t)]);
        prev[k]=t;
      }
      var d='M'+bot[0][0].toFixed(1)+' '+bot[0][1].toFixed(1);
      for(var i=1;i<n;i++) d+='L'+bot[i][0].toFixed(1)+' '+bot[i][1].toFixed(1);
      for(var i=n-1;i>=0;i--) d+='L'+top[i][0].toFixed(1)+' '+top[i][1].toFixed(1);
      d+='Z';
      out.push('<path d="'+d+'" fill="'+C[k]+'" opacity=".82"/>');
    });
    [0,25,50,75,100].forEach(function(p){
      out.push('<line x1="0" y1="'+Y(p).toFixed(1)+'" x2="'+W+'" y2="'+Y(p).toFixed(1)+'" stroke="currentColor" stroke-width=".5" opacity=".12"/>');
      out.push('<text x="'+(W+2)+'" y="'+(Y(p)+3).toFixed(1)+'" font-size="8" fill="currentColor" opacity=".4">'+p+'%</text>');
    });
    out.push('</svg>');
    document.getElementById('stArea').innerHTML=out.join('');
  }
  document.querySelectorAll('.st-btn').forEach(function(b){
    b.addEventListener('click',function(){
      document.querySelectorAll('.st-btn').forEach(function(x){x.classList.remove('on');});
      b.classList.add('on'); area(parseFloat(b.dataset.m));
    });
  });
  donut(); area(12);
})();
</script>
"""


def build():
    try:
        d = json.load(io.open(SRC, encoding="utf-8"))
        last = d.get("last") or {}
        hist = d.get("hist") or []
        n, as_of = d.get("n"), d.get("as_of")
    except Exception:                                          # noqa: BLE001
        return ""
    if not hist:
        return ""

    legend = "".join(
        f"<span><i class='st-dot' style='background:{C[k]}'></i>{NAME[k]} <b>{last.get(k,0)}%</b></span>"
        for k in ("adv", "base", "top", "dec"))

    rows = "".join(
        f"<div class='st-row'><span><i class='st-dot' style='background:{C[k]}'></i>{NAME[k]}</span>"
        f"<b>{last.get(k,0)}%</b></div>" for k in ("adv", "base", "top", "dec"))

    body = f"""<style>{CSS}</style><div class="st-wrap">
<div class="st-grid">
  <div class="st-box">
    <div class="st-h">Stages last close</div>
    <div id="stDonut"></div>
    <div style="margin-top:8px">{rows}</div>
  </div>
  <div class="st-box">
    <div class="st-h">Stage distribution
      <span>
        <button class="st-btn" data-m="3">3M</button>
        <button class="st-btn" data-m="6">6M</button>
        <button class="st-btn on" data-m="12">12M</button>
      </span>
    </div>
    <div class="st-legend">{legend}</div>
    <div id="stArea"></div>
  </div>
</div>
<p class="st-note">{as_of}｜樣本 {n} 隻（池內有 150 日以上歷史者）｜
MA150（30 週）＋其 20 日斜率：>+0.3% 且價在上 = Stage 2；≤+0.3% 且價在上 = Stage 1；
≥−0.3% 且價在下 = Stage 3；<−0.3% 且價在下 = Stage 4。每 5 個交易日取樣一點。</p>
</div>
<script>window.__STG__={{'last':{json.dumps(last)},'hist':{json.dumps(hist,separators=(',', ':'))}}};</script>
{JS}"""
    return body
