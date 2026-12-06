# -*- coding: utf-8 -*-
"""screener_page.py — 一個頁面做晒選股（Finviz 式篩選）。

數據：data/screener.json（screener_cache.py）
唯一尺：所有數字由 screener_cache.py 計，呢頁只負責篩選／顯示，唔准自己再計一次。

欄位定義（同 cache 一致，唔准改寫法）
  RS       本池百分位 0–99（3/6/9/12 個月相對 SPY 加權超額）
  ATR%     ATR14 ÷ 價
  ATRX     (價 − 50MA) ÷ ATR14
  TIGHT    100 × (1 − 10日高低箱 ÷ ATR50 ÷ 6)
  距21EMA  (價 − EMA21) ÷ ATR14
  距20日高 (價 ÷ 20日最高 − 1) × 100
  距52高   (價 ÷ 52週最高 − 1) × 100
"""
from __future__ import annotations

import io
import json
import os
import html as H

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "screener.json")

CSS = """
.scr-head{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;margin:0 0 2px}
.scr-head h2{margin:0;font-size:19px;font-weight:800;letter-spacing:.01em}
.scr-meta{font-size:11px;opacity:.6}
.scr-tools{display:flex;flex-wrap:wrap;gap:6px;align-items:flex-end;margin:12px 0 8px}
.scr-f{display:flex;flex-direction:column;gap:2px}
.scr-f label{font-size:10px;opacity:.55;letter-spacing:.03em;white-space:nowrap}
.scr-f input,.scr-f select{background:rgba(148,163,184,.10);color:inherit;
  border:1px solid rgba(148,163,184,.30);border-radius:4px;padding:4px 6px;
  font-size:12px;font-variant-numeric:tabular-nums;min-width:64px}
.scr-f input:focus,.scr-f select:focus{outline:none;border-color:#3b82f6}
.scr-f.wide input{min-width:130px}
.scr-ind.hot-ind{color:#22c55e;font-weight:700}
.scr-btn.on{background:#3b82f6;border-color:#3b82f6;color:#fff}
.scr-btn{background:rgba(148,163,184,.10);color:inherit;border:1px solid rgba(148,163,184,.30);
  border-radius:4px;padding:5px 9px;font-size:11.5px;cursor:pointer;white-space:nowrap}
.scr-btn:hover{border-color:#3b82f6}
.scr-btn.on{background:rgba(59,130,246,.16);border-color:#3b82f6;font-weight:700}
.scr-count{font-size:11.5px;opacity:.7;margin-left:auto;font-variant-numeric:tabular-nums}
.scr-wrap{max-height:calc(100vh - 196px);overflow:auto;overscroll-behavior:contain;
  border-top:1px solid rgba(148,163,184,.22);scroll-margin-top:125px}
.scr-tbl{width:100%;border-collapse:separate;border-spacing:0;font-size:12.5px;table-layout:auto}
.scr-tbl th{position:sticky;top:0;z-index:3;background:#0b1220!important;color:inherit;
  text-align:left;font-size:10.5px;font-weight:800;letter-spacing:.04em;
  padding:7px 7px;border-bottom:1px solid rgba(148,163,184,.30);white-space:nowrap;
  cursor:pointer;user-select:none}
.scr-tbl td{padding:3px 7px;border-bottom:1px solid rgba(148,163,184,.10);
  white-space:nowrap;font-variant-numeric:tabular-nums;text-align:left}
.scr-tbl tr:hover td{background:rgba(148,163,184,.08)}
.scr-tk{font-weight:800;text-decoration:none;color:inherit}
.scr-tk:hover{color:#f97316}
.scr-ind{max-width:230px;overflow:hidden;text-overflow:ellipsis;opacity:.75;font-size:11.5px}
.scr-tag{display:inline-block;font-size:10px;padding:0 4px;margin-right:3px;border-radius:3px;
  border:1px solid rgba(148,163,184,.35);opacity:.95}
.scr-tag.g{color:#22c55e;border-color:rgba(34,197,94,.55)}
.scr-tag.b{color:#3b82f6;border-color:rgba(59,130,246,.55)}
.scr-tag.o{color:#f97316;border-color:rgba(249,115,22,.55)}
.scr-up{color:#22c55e}.scr-dn{color:#ef4444}
.scr-ws{border:1px solid rgba(148,163,184,.25);border-radius:8px;padding:8px 10px;margin:8px 0 12px;font-size:12px}
.ws-h{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap;margin-bottom:6px}
.ws-h span{opacity:.6;font-size:11px}.ws-h i{opacity:.45;font-size:10.5px;font-style:normal;margin-left:auto}
.ws-row{display:flex;gap:8px;padding:2px 0;align-items:baseline}
.ws-ind{min-width:190px;opacity:.7}
.ws-chips{display:flex;gap:10px;flex-wrap:wrap}
.ws-c{text-decoration:none;color:inherit;font-weight:700}
.ws-c i{font-style:normal;opacity:.55;font-size:10.5px;margin-left:2px}
.coladd{cursor:pointer;color:#2563eb;font-weight:700;text-align:center}
th[draggable]{cursor:grab}
.scr-gnote{font-size:11.5px;opacity:.6;margin:8px 0 6px;line-height:1.5}
.scr-nm{display:block;font-size:10.5px;opacity:.5}
.scr-up{color:#22c55e}
.scr-sel{appearance:none;background:rgba(148,163,184,.12);border:1px solid rgba(148,163,184,.3);
  border-radius:6px;padding:3px 8px;font-size:11.5px;color:inherit;font-family:inherit}
.scr-gsep{font-size:11px;opacity:.55;margin:0 4px 0 8px;align-self:center}
.scr-tbl.num td.scr-tags .scr-tag{display:none}
.scr-tbl.num td.scr-tags::before{content:attr(data-n);font-weight:800}
.scr-up{color:#16a34a}
.scr-dn{color:#dc2626}
.scr-tbl td.scr-up{color:#16a34a!important}
.scr-tbl td.scr-dn{color:#dc2626!important}
.scr-note{font-size:10.5px;line-height:1.7;opacity:.6;margin:10px 0 0;max-width:900px}
html[data-theme="light"] .scr-tbl th{background:#f6f8fb!important}
/* 手機隱藏欄由 build 時按【欄名】計 index（見 _hide_css），唔再寫死位置 */
.SM_HIDE_MARK{}
@media (max-width:900px){
  .scr-tbl{font-size:12px}
  .scr-tbl th,.scr-tbl td{padding:3px 5px}
  .scr-f input,.scr-f select{min-width:58px}
  .scr-f.wide input{min-width:120px}
}
"""

JS = r"""
(function(){
  var root=document.getElementById('scrRoot');
  if(!root) return;
  var rows=[].slice.call(root.querySelectorAll('tbody tr'));
  var $=function(id){return document.getElementById(id)};
  var msg=$('scrCount');
  var WS=window.WS||{}, wsOn=false;
  function num(id,dflt){var v=parseFloat(($(id).value||'').trim());return isNaN(v)?dflt:v}
  function txt(id){return ($(id).value||'').trim().toLowerCase()}
  function apply(){
    var q=txt('fQ'), sec=$('fSector').value, tag=$('fTag').value, avw=$('fAvw').value;
    var rs=num('fRs',null), ax=num('fAtrx',null), tg=num('fTight',null),
        ap=num('fAtrp',null), rv=num('fRvol',null), d52=num('fD52',null),
        dv=num('fDvol',null);
    var shown=0;
    for(var i=0;i<rows.length;i++){
      var r=rows[i], d=r.dataset, ok=true;
      if(q && d.t.toLowerCase().indexOf(q)<0 && d.ind.toLowerCase().indexOf(q)<0) ok=false;
      if(ok && sec && d.sector!==sec) ok=false;
      if(ok && tag && d.tags.indexOf(tag)<0) ok=false;
      if(ok && rs!==null && (d.rs==='' || parseFloat(d.rs)<rs)) ok=false;
      if(ok && ax!==null && (d.atrx==='' || parseFloat(d.atrx)>ax)) ok=false;
      if(ok && tg!==null && (d.tight==='' || parseFloat(d.tight)<tg)) ok=false;
      if(ok && ap!==null && (d.atrp==='' || parseFloat(d.atrp)<ap)) ok=false;
      if(ok && rv!==null && (d.rvol==='' || parseFloat(d.rvol)<rv)) ok=false;
      if(ok && d52!==null && (d.d52==='' || parseFloat(d.d52)<d52)) ok=false;
      if(ok && dv!==null && (d.dvol==='' || parseFloat(d.dvol)<dv)) ok=false;
      if(ok && avw && d.avw!==avw) ok=false;
      if(ok && wsOn && !WS[d.t]) ok=false;
      r.style.display=ok?'':'none';
      if(ok) shown++;
    }
    msg.textContent='顯示 '+shown+' / '+rows.length+' 隻';
    shares();
  }
  function shares(){
    var acct=parseFloat(($('fAcct').value||'30000'));
    if(isNaN(acct)||acct<=0) acct=30000;
    for(var i=0;i<rows.length;i++){
      var r=rows[i], cell=r.querySelector('td.sh');
      if(!cell) continue;
      var c=parseFloat(r.dataset.c), st=parseFloat(r.dataset.st);
      if(!c||!st||c<=st){cell.textContent='—';continue;}
      var n=Math.floor(Math.min(acct*0.005/(c-st), acct*0.33/c));
      cell.textContent = n>0 ? n : '—';
    }
  }
  var ids=['fQ','fSector','fRs','fAtrx','fTight','fAtrp','fRvol','fD52','fDvol','fTag','fAvw'];
  ids.forEach(function(id){
    var el=$(id); if(!el) return;
    el.addEventListener('input',apply); el.addEventListener('change',apply);
  });
  var acctEl=$('fAcct');
  if(acctEl){acctEl.addEventListener('input',shares);acctEl.addEventListener('change',shares);}
  var hideBtn=$('scrHide'), filt=$('scrFilters');
  if(hideBtn&&filt){
    hideBtn.addEventListener('click',function(){
      var open=filt.hasAttribute('hidden');
      if(open){filt.removeAttribute('hidden');hideBtn.textContent='Hide ▾';}
      else{filt.setAttribute('hidden','');hideBtn.textContent='Hide ▴';}
    });
  }
  ['scrSelSetup','scrSelRS'].forEach(function(id){
    var el=$(id); if(!el) return;
    el.addEventListener('change', function(){
      if(!el.value) return;
      var b=document.querySelector('[data-p="'+el.value.replace(/"/g,'')+'"]');
      if(b) b.click();
      el.value='';
    });
  });
  var numBtn=$('scrNum');
  if(numBtn){
    numBtn.addEventListener('click',function(){
      var t=document.querySelector('table.scr-tbl');
      if(!t) return;
      var on=t.classList.toggle('num');
      numBtn.classList.toggle('on',on);
    });
  }
  var wallBtn=$('scrWall');
  if(wallBtn){wallBtn.addEventListener('click',function(){
    var list=[];
    for(var i=0;i<rows.length;i++){ if(rows[i].style.display!=='none') list.push(rows[i].dataset.t); }
    if(!list.length) return;
    var cur=document.querySelector('.scr-presets .scr-btn.on, [data-p].on');
    var pname=cur?cur.dataset.p:'';
    var url='screenwall.html?t='+encodeURIComponent(list.slice(0,60).join(','))
            +'&p='+encodeURIComponent(pname)
            +'&v='+Date.now().toString(36);
    window.open(url,'_blank');
  });}
  var PRESETS={
    'All':       {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:''},
    'A+ Candidate': {fRs:'80',fAtrx:'4',fTight:'40',fD52:'-15',fDvol:'30',fTag:''},
    'Weekly Scan':{fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'',ws:1},
    'Gainers 250':{gain:1},
    'A+ Setup':  {fRs:'90',fAtrx:'4',fTight:'45',fD52:'-10',fDvol:'',fTag:''},
    'M.E.T.A':   {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'META'},
    '領導':      {fRs:'90',fAtrx:'',fTight:'',fD52:'-10',fDvol:'',fTag:'領導'},
    '近突破':    {fRs:'',fAtrx:'4',fTight:'',fD52:'-2',fDvol:'30',fTag:''},
    '回調':      {fRs:'75',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'回調'},
    '收縮':      {fRs:'70',fAtrx:'',fTight:'45',fD52:'-15',fDvol:'',fTag:''},
    'Tight Range':{fRs:'',fAtrx:'',fTight:'60',fD52:'',fDvol:'',fTag:''},
    'PEG':       {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'PEG'},
    'YOYO Ball': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'YOYO'},
    'JS Week':   {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'JS Week'},
    'Launchpad': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'Launchpad'},
    'Launchpad Reclaim': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'Launchpad Reclaim'},
    'Launchpad Shakeout': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'Launchpad Shakeout'},
    'TSF Uptrend': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'TSF Uptrend'},
    'Jona Momentum': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'Jona Momentum'},
    'TSF Liquid Leaders': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'TSF Liquid Leaders'},
    'EMA21 Pullback': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'EMA21 Pullback'},
    'EMA8 Pullback': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'EMA8 Pullback'},
    'Base Builder': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'Base Builder'},
    'High Tight Flag': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'High Tight Flag'},
    'TSF Tightness': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'TSF Tightness'},
    '52w High Breakout': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'52w High Breakout'},
    'Daily Gappers': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'Daily Gappers'},
    'Daily Strength': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'Daily Strength'},
    '6-Day Velocity': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'6-Day Velocity'},
    'HVE Watchlist': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'HVE Watchlist'},
    'HV Watchlist': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'HV Watchlist'},
    '新高':      {fRs:'',fAtrx:'',fTight:'',fD52:'-1',fDvol:'',fTag:'新高'},
    'RS新高':    {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'RS新高'},
    'iain 6':    {fRs:'80',fAtrx:'10',fTight:'',fD52:'-3',fDvol:'50',fTag:'IAIN6'},
    'AVWAP52 重疊': {fRs:'80',fAtrx:'6',fTight:'',fD52:'-12',fDvol:'30',fTag:'',fAvw:'重疊'}
  };
  var btns=[].slice.call(root.querySelectorAll('.scr-presets .scr-btn'));
  if(!btns.length) btns=[].slice.call(root.querySelectorAll('[data-p]'));
  btns.forEach(function(b){
    b.addEventListener('click',function(){
      var p=PRESETS[b.dataset.p]||{};
      Object.keys(p).forEach(function(k){ var e=$(k); if(e) e.value=p[k]; });
      wsOn = !!p.ws;                     // 單選：只有 Weekly Scan 會開
      var _gw=document.getElementById('gainWrap');
      var _tw=document.querySelector('.scr-wrap');
      if(_gw){ _gw.style.display = p.gain ? '' : 'none'; }
      if(_tw){ _tw.style.display = p.gain ? 'none' : ''; }
      btns.forEach(function(x){x.classList.remove('on')});
      b.classList.add('on');
      apply();
    });
  });
  $('scrReset').addEventListener('click',function(){
    ['fQ','fRs','fAtrx','fTight','fAtrp','fRvol','fD52','fDvol'].forEach(function(k){$(k).value=''});
    $('fSector').value=''; $('fTag').value=''; apply();
  });
  $('scrCsv').addEventListener('click',function(){
    var hdrs=[].slice.call(root.querySelectorAll('thead th')).map(function(th){
      return th.textContent.replace(/[▼▲]/g,'').trim()});
    var out=[hdrs.join(',')];
    rows.forEach(function(r){
      if(r.style.display==='none') return;
      var cs=[].slice.call(r.cells).map(function(td){
        var s=(td.dataset.txt||td.textContent).replace(/\s+/g,' ').trim();
        return /[",\n]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s;
      });
      out.push(cs.join(','));
    });
    var blob=new Blob(['\ufeff'+out.join('\n')],{type:'text/csv;charset=utf-8'});
    var a=document.createElement('a');
    a.href=URL.createObjectURL(blob);
    a.download='screener_'+new Date().toISOString().slice(0,10)+'.csv';
    document.body.appendChild(a); a.click(); a.remove();
  });
  apply();
})();
"""


def _load(p, d):
    try:
        return json.load(io.open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return d


def _n(v, d=1, plus=False):
    if v is None or v == "":
        return "—"
    try:
        f = float(v)
    except (TypeError, ValueError):
        return "—"
    return (f"{f:+.{d}f}" if plus else f"{f:.{d}f}")


def _ext_cls(v):
    """EXT：>7.5 紅（過熱），≤4 綠（可入場範圍），其餘中性。"""
    if v is None:
        return ""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return ""
    if f != f:
        return ""
    if f > 7.5:
        return "scr-dn"
    if f <= 4:
        return "scr-up"
    return ""


def _pct(v, d=1):
    """回傳 (數值字串, class)：正數綠色、負數紅色，唔顯示 +，加 %。"""
    if v is None or v == "":
        return "—", ""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return "—", ""
    if f != f:
        return "—", ""
    cls = "scr-up" if f > 0 else ("scr-dn" if f < 0 else "")
    return f"{f:.{d}f}%", cls


def _cls(v):
    if v is None:
        return ""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return ""
    return "scr-up" if f > 0 else ("scr-dn" if f < 0 else "")


def _tight_cell(t):
    if t is None:
        return "—"
    try:
        f = float(t)
    except (TypeError, ValueError):
        return "—"
    c = "#22c55e" if f >= 70 else ("#f97316" if f >= 55 else "")
    style = f' style="color:{c};font-weight:700"' if c else ""
    return f'<span{style}>{f:.0f}</span>'


def _avw_cell(a):
    if not a:
        return "—"
    d = a.get("d_atr")
    st = a.get("state") or ""
    if d is None:
        return "—"
    c = "#22c55e" if st == "在上" else ("#f59e0b" if st == "重疊" else "#94a3b8")
    return f'<span style="color:{c};font-weight:700">{st} {d:+.2f}</span>'


TAGCLS = {"領導": "g", "新高": "g", "RS新高": "b", "突破": "b",
          "回調": "o", "收縮": "o", "HTF": "b", "沙灘球": "o",
          "IAIN6": "g", "Pocket": "b"}


def _hist_days():
    import glob
    fs = sorted(glob.glob(os.path.join(HERE, "data", "screener_hist", "*.json")))
    return [os.path.basename(f)[:10] for f in fs][-8:]


def _ws_block() -> str:
    """Jeff Sun 每週最強 19 隻（成交額 ≥$100M、1W 最強、按行業分組）。

    呢個清單嚟自【全美股】，唔係下面 540 隻池，所以一定要獨立顯示 ——
    用 filter 只會見到交集（通常 5 隻左右）。
    """
    import json as _j
    try:
        d = _j.load(io.open(os.path.join(HERE, "data", "weekly_scan.json"),
                            encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    if d.get("status") != "OK" or not d.get("rows"):
        return ""
    rows = d["rows"]
    by = {}
    for r in rows:
        by.setdefault(r.get("industry") or "—", []).append(r)
    parts = ['<div class="scr-ws"><div class="ws-h">'
             f'<b>Weekly Scan</b><span>{d.get("rule") or ""}</span>'
             f'<i>{d.get("n", len(rows))} 隻｜{len(by)} 個行業｜'
             f'{str(d.get("generated") or "")[:16]}</i></div>']
    for ind, arr in by.items():
        chips = "".join(
            f'<a class="ws-c" href="https://www.tradingview.com/chart/?symbol={r["t"]}"'
            f' target="_blank" rel="noopener">{r["t"]}'
            f'<i>{r["w1"]:+.0f}%</i></a>' for r in arr)
        parts.append(f'<div class="ws-row"><span class="ws-ind">{ind}</span>'
                     f'<span class="ws-chips">{chips}</span></div>')
    parts.append('</div>')
    return "".join(parts)


def build(snap=None):
    d = _load(snap or SRC, {})
    rows = d.get("rows") or []
    if not rows:
        return ("Scan",
                "<p>DATA_UNAVAILABLE — 未跑 screener_cache.py（data/screener.json）</p>")

    _avw = _load(os.path.join(HERE, "data", "avwap52.json"), {}) or {}
    avw_rows = _avw.get("rows") or {}
    if avw_rows:
        for _r in rows:
            _r["_avw"] = avw_rows.get(_r.get("t"))

    sectors = sorted({(r.get("sector") or "") for r in rows if r.get("sector")})
    sec_opts = "".join(f'<option value="{s}">{s}</option>' for s in sectors)

    body = []

    body.append('<div class="card" id="scrRoot">')
    body.append(
        '<div class="scr-head"><h2>SCAN</h2>'
        f'<span class="scr-meta">{len(rows)} 隻｜價格截至 {d.get("as_of") or "—"}'
        f'｜掃描 {str(d.get("scan_generated") or "")[:10] or "—"}'
        f'｜RS = 本池百分位（基準 SPY）</span></div>')

    presets = ["All", "Weekly Scan", "A+ Candidate", "A+ Setup", "M.E.T.A", "AVWAP52 重疊", "iain 6", "領導", "近突破", "回調", "收縮", "Tight Range", "PEG", "YOYO Ball", "JS Week"] + ['Launchpad', 'Launchpad Reclaim', 'Launchpad Shakeout', 'TSF Uptrend', 'Jona Momentum', 'TSF Liquid Leaders', 'EMA21 Pullback', 'EMA8 Pullback', 'Base Builder', 'High Tight Flag', 'TSF Tightness', '52w High Breakout', 'Daily Gappers', 'Daily Strength', '6-Day Velocity', 'HVE Watchlist', 'HV Watchlist'] + ["新高", "RS新高"]
    RS_LEADER = ["領導", "新高", "RS新高", "TSF Uptrend", "Jona Momentum",
                 "TSF Liquid Leaders", "52w High Breakout", "Base Builder", "High Tight Flag"]
    SETUP = ["Gainers 250"] + [p for p in presets if p not in RS_LEADER and p != "All"]
    _b = lambda p, on=False: (f'<button class="scr-btn{" on" if on else ""}"'
                              f' data-p="{p}">{p}</button>')
    def _sel(sid, label, items):
        opts = "".join(f'<option value="{p}">{p}</option>' for p in items)
        return (f'<select id="{sid}" class="scr-sel"><option value="">{label} ▾</option>'
                f'{opts}</select>')
    pbtn = (_b("All", True) + _b("Weekly Scan")
            + _sel("scrSelSetup", "Setup 類", SETUP)
            + _sel("scrSelRS", "RS Leader 類", RS_LEADER)
            + '<span style="display:none">' + "".join(_b(p) for p in SETUP + RS_LEADER) + '</span>')
    days = _hist_days()
    cur = (d.get("as_of") or "")[:10]
    dsel = ""
    if days:
        opts = "".join(
            '<option value="screener%s.html"%s>%s</option>'
            % ("" if x == days[-1] else "_" + x, " selected" if x == cur else "", x)
            for x in reversed(days))
        dsel = ('<div class="scr-f"><label for="fDay">日期</label>'
                '<select id="fDay" onchange="location.href=this.value">' + opts + '</select></div>')
    import json as _json
    _ws = {}
    try:
        _d = _json.load(io.open(os.path.join(HERE, "data", "weekly_scan.json"),
                                encoding="utf-8"))
        _ws = {r["t"]: 1 for r in (_d.get("rows") or [])}
        _ws_n = len(_ws)
    except (OSError, ValueError):
        _ws_n = 0
    ws_label = f'⭐ Weekly Scan {_ws_n}' 
    body.append(f'<div class="scr-tools">{pbtn}{dsel}'
                '<div class="scr-f"><label for="fAcct">帳戶淨值</label>'
                '<input id="fAcct" type="number" step="1000" value="30000" style="min-width:92px"></div>'
                '<button class="scr-btn" id="scrHide" title="收起／展開上面嘅篩選條件">Hide ▴</button>'
                '<button class="scr-btn" id="scrNum" title="預設顯示 EDGE 數字；撳一下轉文字標籤" class="scr-btn on">EDGE</button>'
                '<button class="scr-btn" id="scrWall" title="圖表牆：把現時篩選結果排成圖表（最多 60 隻）"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" style="vertical-align:-2px"><rect x="3" y="3" width="7" height="7" rx="1.6"/><rect x="14" y="3" width="7" height="7" rx="1.6"/><rect x="3" y="14" width="7" height="7" rx="1.6"/><rect x="14" y="14" width="7" height="7" rx="1.6"/></svg></button>'
                '<span class="scr-count" id="scrCount"></span></div>')

    def fld(fid, label, ph="", wide=False, typ="number", step="any"):
        cls = "scr-f wide" if wide else "scr-f"
        return (f'<div class="{cls}"><label for="{fid}">{label}</label>'
                f'<input id="{fid}" type="{typ}" step="{step}" placeholder="{ph}"></div>')

    body.append('<div id="scrFilters" hidden>')
    body.append('<div class="scr-tools">')
    body.append(fld("fQ", "搜尋 代號／行業", "NVDA / Semi", wide=True, typ="text"))
    body.append('<div class="scr-f"><label for="fSector">板塊</label>'
                f'<select id="fSector"><option value="">全部</option>{sec_opts}</select></div>')
    body.append(fld("fRs", "RS ≥", "0"))
    body.append(fld("fAtrx", "EXT ≤", "99"))
    body.append(fld("fTight", "TIGHT ≥", "0"))
    body.append(fld("fAtrp", "ATR% ≥", "0"))
    body.append(fld("fRvol", "RVOL ≥", "0"))
    body.append(fld("fD52", "距52高 ≥ %", "-100"))
    body.append(fld("fDvol", "成交額 ≥ $M", "0"))
    body.append('<div class="scr-f"><label for="fTag">訊號</label>'
                '<select id="fTag"><option value="">全部</option>'
                '<option>領導</option><option>突破</option><option>回調</option>'
                '<option>收縮</option><option>新高</option><option>RS新高</option>'
                '<option>IB</option><option>IB2</option><option>PEG</option><option>YOYO</option><option>JS Week</option><option>Launchpad</option><option>Launchpad Reclaim</option><option>Launchpad Shakeout</option><option>TSF Uptrend</option><option>Jona Momentum</option><option>TSF Liquid Leaders</option><option>EMA21 Pullback</option><option>EMA8 Pullback</option><option>Base Builder</option><option>High Tight Flag</option><option>TSF Tightness</option><option>52w High Breakout</option><option>Daily Gappers</option><option>Daily Strength</option><option>6-Day Velocity</option><option>HVE Watchlist</option><option>HV Watchlist</option><option>META</option><option>JLAW</option></select></div>')
    body.append('<div class="scr-f"><label for="fAvw">52W AVWAP</label>'
                '<select id="fAvw"><option value="">全部</option>'
                '<option>重疊</option><option>在上</option><option>在下</option></select></div>')
    body.append('<button class="scr-btn" id="scrReset">重設</button>')
    body.append('<button class="scr-btn" id="scrCsv">下載 CSV</button>')
    body.append('</div></div>')

    heads = [
        ("RS", "本池 RS 百分位 0–99（3/6/9/12 個月相對 SPY 加權）"),
        ("代號", "股票代號"), ("行業", "TradingView 行業"),
        ("EXT", "（價 − 50MA）÷ ATR14；≤4 可入場；>4 過熱"),
        ("RVOL", "成交額相對 50 日平均（TradingView）"),
        ("1D", "一日變動 %"),
        ("1W", "一週 %"), ("1M", "一個月 %"), ("3M", "三個月 %"),
        ("ATR%", "ATR14 ÷ 價"),
        ("TIGHT", "100 ×（1 − 10日箱 ÷ ATR50 ÷ 6）；本池中位約 25、≥45 已算收縮（同 tight_scan 同一條公式）"),
        ("距21EMA", "（價 − EMA21）÷ ATR14；0 = 貼住 21EMA"),
        ("距20日高", "（價 ÷ 20日最高 − 1）× 100；0 = 喺突破位"),
        ("距52高", "（價 ÷ 52週最高 − 1）× 100"),
        ("止蝕", "3% 係上限；10 日低點更緊（距入場 <0.60 ATR）就用 LOD — 同 daily_plan.stop_plan 同一條規則"),
        ("股數", "min(帳戶 × 0.5% ÷ (價 − 止蝕), 帳戶 × 33% ÷ 價)；帳戶喺頁頂可改"),
        ("EDGE", "訊號數量＝幾個獨立優勢疊加（越多理論上勝率越高）。撳「EDGE」鍵切換文字標籤。領導 RS≥90 且距52高≥−10｜新高 距52高≥−0.5｜突破 距20日高≥−0.3 且 RVOL≥1.5｜回調 距21EMA ±0.5 且 RS≥75 且喺50MA上｜收縮 TIGHT≥70 且距52高≥−12｜RS新高 RS line 距自己52週高≤0.5%"),
        ("AVWAP52", "由 52 週最高價當日 anchor 起計嘅成交量加權平均價；距線以 ATR 表示。重疊＝|距| ≤0.5 ATR（可執行入場區）、在上＝已重奪、在下＝未收復（The Setup Factory）"),
    ]
    SM_HIDE = {"1D", "1W", "1M", "3M"}
    _hide_idx = [i + 1 for i, (h, _t) in enumerate(heads) if h in SM_HIDE]
    _hide_css = ("@media (max-width:900px){"
                 + ",".join(f".scr-tbl th:nth-child({i}),.scr-tbl td:nth-child({i})"
                            for i in _hide_idx)
                 + "{display:none}}") if _hide_idx else ""
    body.append(f"<style>{CSS}{_hide_css}</style>")
    th = "".join(f'<th title="{t}">{h}</th>' for h, t in heads)

    rows = sorted(rows, key=lambda r: -(r.get("rs") if r.get("rs") is not None else -1))
    body.append('<div class="scr-wrap"><table class="scr-tbl num" data-colctl="1" data-ownscroll="1"><thead><tr>' + th + '</tr></thead><tbody>')
    for r in rows:
        perf = r.get("perf") or {}
        tags = r.get("tags") or []
        tg = "".join(f'<span class="scr-tag {TAGCLS.get(x, "")}">{x}</span>' for x in tags)
        ind = r.get("industry") or r.get("sector") or ""
        ind_s = (ind[:30] + "…") if len(ind) > 30 else ind
        rs = r.get("rs")
        d52 = r.get("d52w")
        tags_txt = " ".join(tags)
        _blank = lambda v: "" if v is None else v          # noqa: E731
        body.append(
            f'<tr data-t="{r["t"]}" data-ind="{ind}" data-sector="{r.get("sector") or ""}"'
            f' data-c="{_blank(r.get("close"))}" data-st="{_blank(r.get("stop"))}"'
            f' data-rs="{_blank(rs)}" data-atrx="{_blank(r.get("atrx"))}"'
            f' data-tight="{_blank(r.get("tight"))}" data-atrp="{_blank(r.get("atr_pct"))}"'
            f' data-rvol="{_blank(r.get("rvol"))}" data-d52="{_blank(d52)}"'
            f' data-dvol="{_blank(r.get("dvol_m"))}" data-tags="{tags_txt}"'
            f' data-avw="{(r.get("_avw") or {}).get("state") or ""}"'
            f' data-avwd="{(r.get("_avw") or {}).get("d_atr") if (r.get("_avw") or {}).get("d_atr") is not None else ""}">'
            f'<td>{_n(rs, 0)}</td>'
            f'<td><a class="scr-tk" href="https://www.tradingview.com/chart/?symbol={r["t"]}"'
            f' target="_blank" rel="noopener" data-sym="{r["t"]}">{r["t"]}</a></td>'
            f'<td class="scr-ind{(r.get("indrs") or -1) >= 80 and " hot-ind" or ""}"'
            f' data-txt="{ind}">{ind_s}</td>'
            f'<td class="{_ext_cls(r.get("atrx"))}">{_n(r.get("atrx"), 2)}</td>'
            f'<td>{_n(r.get("rvol"), 1)}×</td>'
            f'<td class="{_pct(r.get("chg1d"))[1]}">{_pct(r.get("chg1d"))[0]}</td>'
            f'<td class="{_pct(perf.get("1w"))[1]}">{_pct(perf.get("1w"))[0]}</td>'
            f'<td class="{_pct(perf.get("1m"))[1]}">{_pct(perf.get("1m"))[0]}</td>'
            f'<td class="{_pct(perf.get("3m"))[1]}">{_pct(perf.get("3m"))[0]}</td>'
            f'<td>{_n(r.get("atr_pct"), 1)}</td>'
            f'<td>{_tight_cell(r.get("tight"))}</td>'
            f'<td>{_n(r.get("d21"), 2)}</td>'
            f'<td>{_n(r.get("dist_pivot"), 1)}</td>'
            f'<td>{_n(d52, 1)}</td>'
            f'<td>{_n(r.get("stop"), 2)} <span style="opacity:.45;font-size:9.5px">{r.get("stop_kind") or ""}</span></td>'
            f'<td class="sh">—</td>'
            f'<td class="scr-tags" data-n="{len(tags)}">{tg}</td>'
            f'<td data-v="{(r.get("_avw") or {}).get("d_atr") if (r.get("_avw") or {}).get("d_atr") is not None else ""}">{_avw_cell(r.get("_avw"))}</td></tr>')
    body.append('</tbody></table></div>')

    # ── Gainers 250（每日 update；唔喺池嘅欄位顯示 —，唔填 0）─────────────
    try:
        _g = json.load(io.open(os.path.join(HERE, "data", "gainers250.json"), encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        _g = {}
    _gr = _g.get("rows") or []
    body.append('<div id="gainWrap" style="display:none">')
    body.append(f'<div class="scr-gnote">Top 250 美股升幅｜{H.escape(str(_g.get("generated","")))[:16]}'
                f'｜{len(_gr)} 隻｜{H.escape(_g.get("basis","") )}</div>')
    body.append('<div class="scr-wrap"><table class="scr-tbl num" data-ownscroll="1"><thead><tr>'
                '<th>#</th><th>代號</th><th>1D%</th><th>價</th><th>成交額$M</th>'
                '<th>行業</th><th>RS</th><th>EXT</th><th>TIGHT</th><th>距52高</th></tr></thead><tbody>')
    for _i, _r in enumerate(_gr, 1):
        _def = lambda v, d=2: ("—" if v is None else (f"{v:.{d}f}"))
        body.append(
            '<tr>'
            f'<td>{_i}</td>'
            f'<td class="l"><a class="scr-sym" href="https://www.tradingview.com/chart/?symbol={H.escape(_r["t"])}" target="_blank" rel="noopener">{H.escape(_r["t"])}</a>'
            f'<span class="scr-nm">{H.escape(_r.get("name") or "")}</span></td>'
            f'<td class="scr-up">{_r["chg"]:+.2f}%</td>'
            f'<td>{_r["px"]:.2f}</td>'
            f'<td>{_r["dvol_m"]}</td>'
            f'<td class="l scr-ind">{H.escape(_r.get("industry") or "—")}</td>'
            f'<td>{_def(_r.get("rs"), 0)}</td>'
            f'<td>{_def(_r.get("ax"))}</td>'
            f'<td>{_def(_r.get("tg"), 0)}</td>'
            f'<td>{_def(_r.get("d52"), 1)}</td>'
            '</tr>')
    body.append('</tbody></table></div></div>')


    body.append(
        '<p class="scr-note">'
        '① 全部數字同其他頁共用同一條尺：ATR14 / EMA21 / 50MA 由 rs_scan 定義，TIGHT 由 tight_scan 定義，'
        'RS 百分位用真百分位（唔用飽和公式）。'
        '② 缺失顯示 —（例：上市未夠一年冇 12 個月回報 → 冇 RS），唔會當 0。'
        '③ 止蝕＝3% 上限，10 日低點更緊且距入場 <0.60 ATR 才改用 LOD（同 daily_plan.stop_plan 同一條規則）；'
        '股數＝min(帳戶×0.5% ÷ 風險距離, 帳戶×33% ÷ 價)，帳戶喺頁頂可改。'
        '④ 訊號 tag：領導／新高／突破／回調／收縮／RS新高／HTF／沙灘球／IAIN6／Pocket。'
        'IAIN6（iain @ohiain 六工具）：收市 > 9EMA > 21EMA > 50MA、距52高 ≥−3%、ADR ≥3%、'
        '成交額 ≥$50M、RS ≥80、ATRX ≤10，而且近 3 日有 Pocket Pivot 或貼住 21EMA（±0.5 ATR）。'
        '⑤ 日期下拉＝最近 6 個交易日，用同一條尺重算；📊 Stock Wall 會把現時篩選結果排成圖表牆（最多 60 隻）。'
        '⑥ 744 隻嚟自 TV 掃描（成交額 ≥$30M、ADR ≥4%、無 Biotech），唔係全美股。'
        '</p>')
    body.append('</div>')
    body.append('<script>window.WS=' +
                _json.dumps(_ws, ensure_ascii=False, separators=(",", ":")) +
                ';</script>')
    body.append(f"<script>{JS}</script>")
    return ("Scan", "".join(body))


if __name__ == "__main__":
    t, b = build()
    print(t, len(b))
