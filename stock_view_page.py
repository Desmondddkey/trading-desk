# -*- coding: utf-8 -*-
"""stock_view_page.py — Stock View（DeepVue 式個股頁）

?t=SYM 指定股票；數據由 stock_bars.json（build 時 copy 到 docs/）。
圖表：K 線 + **三條 EMA（10 藍 / 20 紫 / 50 灰）** + Base 方框（depth% · weeks）
右邊：Trend Signals 檢查表；下面：RS 線（股價÷SPY）＋其 20 日平均
全部數字由 Python 預先算好寫入 JSON，前端只負責畫。
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "stock_bars.json")

CSS = """
.sv-wrap{font-size:12px}
.sv-top{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:0 0 8px}
.sv-tk{font-size:18px;font-weight:800}
.sv-px{font-size:15px;font-weight:700;font-variant-numeric:tabular-nums}
.sv-sel{appearance:none;background:rgba(148,163,184,.12);border:1px solid rgba(148,163,184,.3);
  border-radius:6px;padding:3px 8px;font-size:12px;color:inherit;font-family:inherit}
.sv-chart{border:1px solid rgba(148,163,184,.22);border-radius:9px;padding:6px;background:transparent}
.sv-lg{display:flex;gap:12px;font-size:11px;opacity:.75;margin:4px 0 0 4px;flex-wrap:wrap}
.sv-lg i{display:inline-block;width:14px;height:2px;vertical-align:middle;margin-right:4px}
.sv-cols{display:grid;grid-template-columns:1fr 220px;gap:12px;margin-top:10px}
.sv-box{border:1px solid rgba(148,163,184,.22);border-radius:9px;padding:9px 10px}
.sv-bh{font-size:12px;font-weight:800;margin-bottom:6px}
.sv-sig{display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid rgba(148,163,184,.10)}
.sv-dot{width:9px;height:9px;border-radius:50%;display:inline-block}
.sv-note{font-size:11px;opacity:.55;margin-top:10px;line-height:1.6}
@media(max-width:820px){.sv-cols{grid-template-columns:1fr}}
"""

JS = r"""
<script>
(function(){
  var D=null, cur=null;
  var COL={up:'#3b82f6',dn:'#ec4899',e10:'#3b82f6',e20:'#a78bfa',e50:'#94a3b8',rs:'#f5c542'};
  function $(id){return document.getElementById(id);}
  function fmt(v,d){return (v===null||v===undefined)?'—':Number(v).toFixed(d);}

  function draw(tk){
    var o=D.tickers[tk]; if(!o) return;
    cur=tk;
    $('svTk').textContent=tk;
    $('svPx').textContent=fmt(o.px,2)+'  ('+(o.chg>0?'+':'')+fmt(o.chg,2)+'%)';
    $('svPx').style.color=o.chg>=0?COL.up:COL.dn;

    var W=760,H=300,PR=46,PB=18,PT=8;
    var n=o.c.length, maxV=Math.max.apply(null,o.h), minV=Math.min.apply(null,o.l);
    var pad=(maxV-minV)*0.06; maxV+=pad; minV-=pad;
    var iw=W-PR, ih=H-PT-PB, step=iw/n, bw=Math.max(1.5,step*0.62);
    function X(i){return i*step+step/2;}
    function Y(v){return PT+(maxV-v)/(maxV-minV)*ih;}
    var s=['<svg viewBox="0 0 '+W+' '+H+'" width="100%" height="'+H+'">'];

    // Base 方框（畫喺 K 線後面）
    (o.base||[]).forEach(function(b,ix){
      var x0=X(b.i0)-step/2, x1=X(b.i1)+step/2;
      s.push('<rect x="'+x0.toFixed(1)+'" y="'+PT+'" width="'+(x1-x0).toFixed(1)+'" height="'+ih+
             '" fill="rgba(59,130,246,.07)" stroke="rgba(59,130,246,.35)" stroke-width=".8"/>');
      s.push('<text x="'+(x0+4).toFixed(1)+'" y="'+(PT+12)+'" font-size="9" fill="#3b82f6" opacity=".9">Base '+
             (ix+1)+' · '+b.depth+'% · '+b.weeks+'w</text>');
    });

    // K 線
    for(var i=0;i<n;i++){
      var up=o.c[i]>=o.o[i], col=up?COL.up:COL.dn;
      s.push('<line x1="'+X(i).toFixed(1)+'" y1="'+Y(o.h[i]).toFixed(1)+'" x2="'+X(i).toFixed(1)+
             '" y2="'+Y(o.l[i]).toFixed(1)+'" stroke="'+col+'" stroke-width="1" opacity=".85"/>');
      var y1=Y(Math.max(o.o[i],o.c[i])), y2=Y(Math.min(o.o[i],o.c[i]));
      s.push('<rect x="'+(X(i)-bw/2).toFixed(1)+'" y="'+y1.toFixed(1)+'" width="'+bw.toFixed(1)+
             '" height="'+Math.max(1,y2-y1).toFixed(1)+'" fill="'+col+'"/>');
    }
    // 三條 EMA
    [['e10',COL.e10],['e20',COL.e20],['e50',COL.e50]].forEach(function(p){
      var arr=o[p[0]], d='';
      for(var i=0;i<arr.length;i++){ d+=(i?'L':'M')+X(i).toFixed(1)+' '+Y(arr[i]).toFixed(1)+' '; }
      s.push('<path d="'+d+'" fill="none" stroke="'+p[1]+'" stroke-width="1.4" opacity=".95"/>');
    });
    // 價軸
    [maxV,(maxV+minV)/2,minV].forEach(function(v){
      s.push('<text x="'+(iw+4)+'" y="'+(Y(v)+3).toFixed(1)+'" font-size="9" fill="currentColor" opacity=".45">'+
             v.toFixed(1)+'</text>');
    });
    s.push('</svg>');
    $('svChart').innerHTML=s.join('');

    // RS 線 + 20 日平均
    var rv=o.rs, W2=760,H2=90;
    var rmax=Math.max.apply(null,rv), rmin=Math.min.apply(null,rv);
    var pad2=(rmax-rmin)*0.08||0.01; rmax+=pad2; rmin-=pad2;
    function Y2(v){return 6+(rmax-v)/(rmax-rmin)*(H2-14);}
    function X2(i){return i*(W2-46)/n+2;}
    var r=['<svg viewBox="0 0 '+W2+' '+H2+'" width="100%" height="'+H2+'">'];
    var d2=''; for(var i=0;i<rv.length;i++){ d2+=(i?'L':'M')+X2(i).toFixed(1)+' '+Y2(rv[i]).toFixed(1)+' '; }
    r.push('<path d="'+d2+'" fill="none" stroke="'+COL.rs+'" stroke-width="1.3"/>');
    var ma=[],k=20;
    for(var i=0;i<rv.length;i++){
      if(i<k-1){ma.push(null);continue;}
      var sum=0; for(var j=i-k+1;j<=i;j++) sum+=rv[j];
      ma.push(sum/k);
    }
    var d3='',started=false;
    for(var i=0;i<ma.length;i++){
      if(ma[i]===null) continue;
      d3+=(started?'L':'M')+X2(i).toFixed(1)+' '+Y2(ma[i]).toFixed(1)+' '; started=true;
    }
    r.push('<path d="'+d3+'" fill="none" stroke="currentColor" stroke-width="1" opacity=".45"/>');
    r.push('<text x="'+(W2-40)+'" y="14" font-size="9" fill="currentColor" opacity=".5">RS</text>');
    r.push('</svg>');
    $('svRs').innerHTML=r.join('');

    // Trend Signals
    var sg=o.sig||{};
    var rows=[['MA 排列（10>20>50）',sg.ma_align],['Power Trend',sg.power],
              ['1 週新高',sg.new_high_1w],['RS 線向上（>20 日平均）',sg.rs_up],
              ['12 週高位（≥98%）',sg.high_12w],['50MA 之上',sg.above_ma]];
    $('svSig').innerHTML=rows.map(function(x){
      var on=!!x[1];
      return '<div class="sv-sig"><span>'+x[0]+'</span><span class="sv-dot" style="background:'+
             (on?'#22c55e':'#ef4444')+'"></span></div>';
    }).join('');
  }

  function init(){
    fetch('stock_bars.json?x='+Date.now().toString(36)).then(function(r){return r.json();}).then(function(j){
      D=j;
      var keys=Object.keys(j.tickers||{}).sort();
      var sel=$('svSel');
      sel.innerHTML=keys.map(function(k){return '<option>'+k+'</option>';}).join('');
      var want=new URLSearchParams(location.search).get('t');
      var pick=(want&&j.tickers[want])?want:(keys[0]||null);
      if(pick){ sel.value=pick; draw(pick); }
      sel.addEventListener('change',function(){ draw(sel.value); });
    }).catch(function(){ $('svChart').textContent='DATA_UNAVAILABLE — stock_bars.json 讀唔到'; });
  }
  init();
})();
</script>
"""


def build():
    try:
        d = json.load(io.open(SRC, encoding="utf-8"))
        n = len(d.get("tickers") or {})
        as_of = d.get("as_of")
    except Exception:                                          # noqa: BLE001
        n, as_of = 0, None
    body = f"""<style>{CSS}</style>
<div class="sv-wrap">
  <div class="sv-top">
    <span class="sv-tk" id="svTk">—</span>
    <span class="sv-px" id="svPx"></span>
    <select class="sv-sel" id="svSel"></select>
    <span style="opacity:.55">{as_of or ''}｜{n} 隻</span>
  </div>
  <div class="sv-chart" id="svChart"></div>
  <div class="sv-lg">
    <span><i style="background:#3b82f6"></i>EMA10</span>
    <span><i style="background:#a78bfa"></i>EMA20</span>
    <span><i style="background:#94a3b8"></i>EMA50</span>
    <span style="opacity:.6">藍框 = Base（深度% · 週數）</span>
  </div>
  <div class="sv-cols">
    <div class="sv-box"><div class="sv-bh">RS 線（股價 ÷ SPY）＋20 日平均</div><div id="svRs"></div></div>
    <div class="sv-box"><div class="sv-bh">Trend Signals</div><div id="svSig"></div></div>
  </div>
  <p class="sv-note">全部數值由 build 時計算：EMA = 收市價指數平均（10/20/50）；Base = 連續 ≥15 個交易日內波幅 ≤25%，
  且之後 5 日內創新高；RS 線 = 收市 ÷ SPY 同日收市。Earnings／Sales 加速需要基本面數據，本頁未提供（不填 0）。</p>
</div>
{JS}"""
    return ("Stock View", body)
