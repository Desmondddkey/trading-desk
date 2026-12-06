# -*- coding: utf-8 -*-
"""app.py — App 骨架（DeepVue / TradingView 風格）

唔重複計算任何數字：全部 fetch 既有 JSON（signals_today / screener / wall_series）。
本檔只負責：① 佈局 ② 自選清單（localStorage）③ 快捷鍵 ④ 一致嘅視覺。

設計原則（第一性原理）：
  · 一個數字只有一個生產者 → 前端只 render，不計算指標
  · 狀態要留得住 → 自選清單存 localStorage，關頁再開仍在
  · 鍵盤優先 → 「/」搜尋、Esc 離開、g+s 去 Scan
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))

CSS = r"""
.ap{--bg:#0b0f14;--card:#121821;--line:#1e2836;--txt:#e8eef6;--mut:#8b9bb0;--acc:#3b82f6;--up:#3b82f6;--dn:#ec4899}
.ap{display:grid;grid-template-columns:64px 1fr;min-height:78vh;background:var(--bg);color:var(--txt);
  border:1px solid var(--line);border-radius:12px;overflow:hidden}
.ap-rail{background:#0d1219;border-right:1px solid var(--line);display:flex;flex-direction:column;
  align-items:center;gap:2px;padding:10px 0}
.ap-rail a{width:52px;padding:7px 0;text-align:center;font-size:10px;color:var(--mut);
  text-decoration:none;border-radius:8px;line-height:1.3}
.ap-rail a:hover{background:#151d28;color:var(--txt)}
.ap-rail a.on{background:#182231;color:inherit}
.ap-rail .ic{display:block;font-size:15px;margin-bottom:2px}
.ap-main{display:flex;flex-direction:column;min-width:0}
.ap-bar{display:flex;align-items:center;gap:10px;padding:9px 12px;border-bottom:1px solid var(--line);
  background:#0e141c}
.ap-title{font-weight:800;font-size:14px;letter-spacing:.02em}
.ap-sub{font-size:11.5px;color:var(--mut)}
.ap-search{margin-left:auto;display:flex;align-items:center;gap:6px;background:#0b1118;
  border:1px solid var(--line);border-radius:8px;padding:5px 9px}
.ap-search input{background:transparent;border:0;color:var(--txt);font-size:12px;width:150px;outline:none}
.ap-body{padding:12px;overflow:auto}
.ap-sec{margin-bottom:16px}
.ap-h{display:flex;align-items:center;gap:8px;font-size:12px;font-weight:700;
  color:var(--mut);text-transform:uppercase;letter-spacing:.06em;margin:0 0 7px}
.ap-tbl{width:100%;border-collapse:collapse;font-size:12px;font-variant-numeric:tabular-nums}
.ap-tbl th{text-align:right;color:var(--mut);font-weight:600;padding:5px 7px;
  border-bottom:1px solid var(--line);white-space:nowrap}
.ap-tbl th:first-child,.ap-tbl td:first-child{text-align:left}
.ap-tbl td{text-align:right;padding:5px 7px;border-bottom:1px solid rgba(30,40,54,.6)}
.ap-tbl tr:hover td{background:#101720}
.ap-tk{color:inherit;font-weight:700;text-decoration:none}
.ap-tag{font-size:10px;padding:1px 5px;border-radius:4px;background:#1b2534;color:#9fb3c8;margin-left:5px}
.ap-star{cursor:pointer;color:#4b5b70;font-size:13px;user-select:none}
.ap-star.on{color:#f5c542}
.ap-empty{color:var(--mut);font-size:12px;padding:10px 0}
.ap-wl{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px}
.ap-card{background:var(--card);border:1px solid var(--line);border-radius:9px;padding:8px}
.ap-card .t{font-weight:800;font-size:13px}
.ap-card .r{font-size:11px;color:var(--mut);margin-top:2px}
.ap-kbd{font-size:10px;border:1px solid var(--line);border-radius:4px;padding:1px 4px;color:var(--mut)}
@media(max-width:640px){
  .ap{grid-template-columns:52px 1fr}
  .ap-rail a{width:44px;font-size:9px}
  .ap-search input{width:104px}
}
"""

JS = r"""
<script>
(function(){
  var KEY='td_watch';
  function wl(){ try{ return JSON.parse(localStorage.getItem(KEY)||'[]'); }catch(e){ return []; } }
  function save(a){ localStorage.setItem(KEY, JSON.stringify(a)); }
  function has(t){ return wl().indexOf(t)>=0; }
  function toggle(t){ var a=wl(); var i=a.indexOf(t); if(i>=0){a.splice(i,1);}else{a.push(t);} save(a); paint(); }
  window.apToggle=function(t){ toggle(t); };

  var data = window.AP_DATA || {signals:null, screener:null};

  function chip(n){ return n===null||n===undefined?'—':n; }

  function renderSignals(){
    var box=document.getElementById('apSig'); if(!box) return;
    var d=data.signals;
    if(!d || !d.signals || !d.signals.length){ box.innerHTML='<div class="ap-empty">未有訊號（signals.py 未跑或今日無觸發）</div>'; return; }
    var h='<table class="ap-tbl"><thead><tr><th>時間</th><th>代號</th><th>Setup</th><th>參考入</th>'+
          '<th>參考止</th><th>風險%</th><th>倉%</th><th>3R</th><th></th></tr></thead><tbody>';
    d.signals.forEach(function(s){
      h+='<tr><td>'+s.et+'</td><td><a class="ap-tk" href="https://www.tradingview.com/chart/?symbol='+s.t+'" target="_blank" rel="noopener">'+s.t+'</a></td>'+
         '<td><span class="ap-tag">'+s.setup+'</span></td><td>'+chip(s.entry)+'</td><td>'+chip(s.stop)+'</td>'+
         '<td>'+chip(s.risk_pct)+'</td><td>'+chip(s.pos_pct)+'</td><td>'+chip(s.target)+'</td>'+
         '<td><span class="ap-star'+(has(s.t)?' on':'')+'" onclick="apToggle(\''+s.t+'\')">★</span></td></tr>';
    });
    box.innerHTML=h+'</tbody></table>';
  }

  function renderWatch(){
    var box=document.getElementById('apWl'); if(!box) return;
    var a=wl();
    if(!a.length){ box.innerHTML='<div class="ap-empty">自選清單空 — 喺上面任何一行撳 ★ 加入</div>'; return; }
    var sc={}; (data.screener&&data.screener.rows||[]).forEach(function(r){ sc[r.t]=r; });
    box.innerHTML='<div class="ap-wl">'+a.map(function(t){
      var r=sc[t]||{};
      return '<div class="ap-card"><div class="t">'+t+' <span class="ap-star on" onclick="apToggle(\''+t+'\')">★</span></div>'+
        '<div class="r">RS '+chip(r.rs)+' · EXT '+chip(r.atrx)+' · TIGHT '+chip(r.tight)+'</div>'+
        '</div>';
    }).join('')+'</div>';
  }

  function paint(){ renderSignals(); renderWatch(); }

  function load(){ paint(); }

  var s=document.getElementById('apQ');
  if(s){ s.addEventListener('input', function(){
      var q=this.value.trim().toUpperCase();
      document.querySelectorAll('#apSig tbody tr').forEach(function(tr){
        tr.style.display = !q || tr.innerText.toUpperCase().indexOf(q)>=0 ? '' : 'none';
      });
  }); }

  document.addEventListener('keydown', function(e){
    if(e.key==='/' && document.activeElement.tagName!=='INPUT'){ e.preventDefault(); if(s) s.focus(); }
    if(e.key==='Escape' && document.activeElement.tagName==='INPUT'){ document.activeElement.blur(); }
  });

  paint(); load();
})();
</script>
"""


def _n(x, d=1):
    try:
        return f"{float(x):.{d}f}"
    except Exception:                                          # noqa: BLE001
        return "—"


def build():
    meta = ""
    try:
        d = json.load(io.open(os.path.join(HERE, "data", "signals_today.json"), encoding="utf-8"))
        meta = f"session {d.get('session')}｜{d.get('n')} 個訊號"
    except Exception:                                          # noqa: BLE001
        meta = "未跑 signals.py"

    rail = [("nel.html#list", "◧", "FOCUS"), ("screener.html", "▤", "Scan"),
            ("screenwall.html", "▦", "Wall"), ("setupedge.html", "◈", "Edge"),
            ("nel.html#theme", "◉", "主題"), ("dailyscan.html", "≡", "Daily"),
            ("regimeheat.html", "▩", "環境")]

    h = [f"<style>{CSS}</style><div class='ap'>"]
    h.append("<nav class='ap-rail'>" + "".join(
        f"<a href='{u}'><span class='ic'>{i}</span>{n}</a>" for u, i, n in rail) + "</nav>")
    h.append("<div class='ap-main'>")
    h.append("<div class='ap-bar'><div><div class='ap-title'>Trading Desk</div>"
             f"<div class='ap-sub'>{meta}｜<span class='ap-kbd'>/</span> 搜尋　"
             "<span class='ap-kbd'>Esc</span> 離開</div></div>"
             "<div class='ap-search'><span>⌕</span>"
             "<input id='apQ' placeholder='代號 / setup' autocomplete='off'></div></div>")
    h.append("<div class='ap-body'>")
    h.append("<div class='ap-sec'><div class='ap-h'>今日訊號 <span class='ap-sub'>"
             "研究紀錄・只供人手覆核</span></div><div id='apSig'></div></div>")
    h.append("<div class='ap-sec'><div class='ap-h'>自選清單</div><div id='apWl'></div></div>")
    h.append("</div></div></div>")
    sig = None
    try:
        sig = json.load(io.open(os.path.join(HERE, "data", "signals_today.json"), encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        sig = None
    slim = {"rows": []}
    try:
        sc = json.load(io.open(os.path.join(HERE, "data", "screener.json"), encoding="utf-8"))
        slim = {"rows": [{"t": r.get("t"), "rs": r.get("rs"), "atrx": r.get("atrx"),
                          "tight": r.get("tight")} for r in (sc.get("rows") or [])]}
    except Exception:                                          # noqa: BLE001
        slim = {"rows": []}
    h.append("<script>window.AP_DATA=" + json.dumps({"signals": sig, "screener": slim},
                                                    ensure_ascii=False, separators=(",", ":")) + ";</script>")
    h.append(JS)
    return ("App", "".join(h))
