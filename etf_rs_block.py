# -*- coding: utf-8 -*-
"""etf_rs_block.py — 主題頁「ETF RS」卡（Desmond 2026-12-06）

放喺「主題表現」上一張卡：Top 10 ETF mover，可揀 Today／1W／1M／3M／YTD。
資料由 etf_rs.py 產生（data/etf_rs.json），排序／切換喺前端做，零額外請求。
"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "etf_rs.json")

CSS = """
.ers{border:1px solid rgba(148,163,184,.28);border-radius:10px;padding:10px 12px;margin:0 0 12px}
.ers-h{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}
.ers-h b{font-size:13px}
.ers-p{display:flex;gap:4px;margin-left:auto}
.ers-p button{appearance:none;background:transparent;border:1px solid rgba(148,163,184,.35);
  border-radius:6px;padding:2px 7px;font-size:11px;color:inherit;cursor:pointer;font-family:inherit}
.ers-p button.on{background:rgba(37,99,235,.16);border-color:#2563eb;font-weight:700}
.ers-t{width:100%;border-collapse:collapse;font-size:12px}
.ers-row{cursor:pointer}
.ers-row:hover td{background:rgba(148,163,184,.10)}
.ers-tk{color:inherit;text-decoration:none;font-weight:600}
.ers-t td{padding:3px 0;border-bottom:1px solid rgba(148,163,184,.10)}
.ers-t td:first-child{font-weight:700}
.ers-t td:last-child{text-align:left;font-variant-numeric:tabular-nums;font-weight:700}
.ers-up{color:#16a34a}.ers-dn{color:#dc2626}
.ers-note{opacity:.5;font-size:11px;margin:6px 0 0}
"""


def _data():
    try:
        return json.load(io.open(SRC, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def block() -> str:
    d = _data()
    rows = d.get("rows") or []
    if not rows:
        return ('<div class="ers"><b>ETF RS</b>'
                '<p class="ers-note">— 未有數據（etf_rs.py 未跑過）。唔會當 0。</p></div>')
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    return f"""<style>{CSS}</style>
<div class="ers" id="ersCard">
  <div class="ers-h"><b>ETF RS</b>
    <span class="ers-note" style="margin:0">as of {d.get("as_of","")}｜{d.get("n",len(rows))} 隻</span>
    <span class="ers-p" id="ersP">
      <button data-p="1d">Today</button><button data-p="1w" class="on">1W</button>
      <button data-p="1m">1M</button><button data-p="3m">3M</button><button data-p="ytd">YTD</button>
    </span>
  </div>
  <table class="ers-t"><tbody id="ersBody"></tbody></table>
</div>
<script>
(function(){{
  var R={payload}, P='1w';
  function draw(){{
    var a=R.filter(function(x){{return x[P]!==null&&x[P]!==undefined;}})
            .sort(function(x,y){{return y[P]-x[P];}}).slice(0,10);
    document.getElementById('ersBody').innerHTML=a.map(function(x){{
      var v=x[P], c=v>=0?'ers-up':'ers-dn', s=(v>=0?'+':'')+v.toFixed(2)+'%';
      var u='https://www.tradingview.com/chart/?symbol='+encodeURIComponent(x.t);
      return '<tr class="ers-row" data-u="'+u+'">'
        +'<td><a class="ers-tk" href="'+u+'" target="_blank" rel="noopener">'+x.t+'</a></td>'
        +'<td class="'+c+'">'+s+'</td></tr>';
    }}).join('');
  }}
  var body=document.getElementById('ersBody');
  if(body && !body.dataset.bound){{
    body.dataset.bound='1';
    body.addEventListener('click', function(e){{
      var tr=e.target.closest('tr.ers-row');
      if(tr && tr.dataset.u) window.open(tr.dataset.u,'_blank','noopener');
    }});
  }}
  var box=document.getElementById('ersP');
  box.addEventListener('click',function(e){{
    var b=e.target.closest('button[data-p]'); if(!b) return;
    P=b.dataset.p;
    box.querySelectorAll('button').forEach(function(x){{x.classList.toggle('on',x===b);}});
    draw();
  }});
  draw();
}})();
</script>"""


def build():
    return block()
