# -*- coding: utf-8 -*-
"""subnav.py — 子分頁 pill bar（全站唯一實作）

Desmond 2026-12-12：
  「market 內既所有內容都做返個子分頁既 bar，好似圖咁，我 market 內既內容太亂」
  「呢個無跟住底bar走既?」→ bar 要 sticky 貼住底部 nav 上面，跟住 scroll 走。

用法（兩步，兩步都要做）：
    from subnav import pane, pane_open, bar, CSS, SCRIPT

    1. 每組內容：pane("key", html, on=True/False)
       或者分段 append：pane_open("key", on=...) + 自己收 '</div>'
    2. panel 最後：SCRIPT + bar([("key", "標籤"), ...], on="key")

★ DOM 次序必須係「內容 → SCRIPT → bar」：
   bar 係 position:sticky;bottom，排最後先會一入頁就貼住底部 nav 上面、跟住 scroll 走。
   排喺內容前面只會跟住內容走（即「無跟住底 bar」）。

鐵律
  · 一個 panel 只放一個 bar；pane key 喺同一 panel 內唯一。
  · 唔准喺個別頁面再寫第二個 toggle 函數（同 sortable.js 同一原則）。
  · 預設選中 pane 用 on=True 標記，唔好靠 JS 猜第幾個。
"""
from __future__ import annotations

CSS = """
.nx-sub{position:sticky;bottom:calc(58px + env(safe-area-inset-bottom));z-index:40;
  display:flex;gap:4px;overflow-x:auto;white-space:nowrap;margin:0 0 2px;
  -webkit-overflow-scrolling:touch;scrollbar-width:none;
  background:rgba(148,163,184,.12);backdrop-filter:blur(10px);
  padding:6px 5px;border-radius:10px;border:1px solid rgba(148,163,184,.25)}
.nx-sub::-webkit-scrollbar{display:none}
html[data-theme="light"] .nx-sub{background:rgba(241,245,249,.94)}
.nx-sub button,.nx-sub a{flex:0 0 auto;padding:4px 11px;font-size:12.5px;line-height:1.3;
  border-radius:8px;border:1px solid rgba(148,163,184,.35);background:transparent;
  color:inherit;cursor:pointer;font-weight:700;text-decoration:none;white-space:nowrap}
.nx-sub button.on{background:#2563eb;border-color:#2563eb;color:#fff}
.nx-sub a:after{content:" ↗";font-size:9.5px;opacity:.5;font-weight:400}
.nx-pane{display:none}
.nx-pane.on{display:block}
"""

SCRIPT = """<script>
(function(){
  function apply(bar,key){
    var panel=bar.closest('.nxt-panel')||document.body;
    bar.querySelectorAll('button[data-sub]').forEach(function(b){
      b.classList.toggle('on',b.getAttribute('data-sub')===key);});
    panel.querySelectorAll('.nx-pane').forEach(function(p){
      p.classList.toggle('on',p.getAttribute('data-sub')===key);});
  }
  function boot(){
    document.querySelectorAll('.nx-sub').forEach(function(bar){
      if(bar.dataset.nxBound) return;              /* 兩個 panel = 兩段 script，只綁一次 */
      bar.dataset.nxBound='1';
      bar.addEventListener('click',function(e){
        var b=e.target.closest?e.target.closest('button[data-sub]'):null;
        if(!b) return;
        apply(bar,b.getAttribute('data-sub'));
        var panel=bar.closest('.nxt-panel');
        if(panel){
          var y=panel.getBoundingClientRect().top+window.scrollY-8;
          window.scrollTo({top:(y<0?0:y),behavior:'smooth'});
        }
      });
      var cur=bar.querySelector('button[data-sub].on')||bar.querySelector('button[data-sub]');
      if(cur) apply(bar,cur.getAttribute('data-sub'));
    });
  }
  /* ★ inline script 喺 bar 之前執行 → 一定要等 DOMContentLoaded，否則綁唔到後面的 bar */
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',boot);
  else boot();
})();
</script>"""


def pane(key: str, html: str, on: bool = False) -> str:
    """一組分頁內容。同一 panel 內 key 唯一。"""
    return pane_open(key, on) + html + "</div>"


def pane_open(key: str, on: bool = False) -> str:
    """分段 append 用：開 pane，內容之後自己寫 '</div>' 收。"""
    return f'<div class="nx-pane{" on" if on else ""}" data-sub="{key}">'


def bar(items, on=None) -> str:
    """items = [(key, label)] 或 [(key, label, href)]。

    兩格 = 同一 panel 內嘅分頁（toggle pane）；三格 = **跳去另一頁**嘅連結
    （唔會 toggle，帶 ↗ 記號）。on = 預設選中 key（預設第一個）。
    """
    on = on or (items[0][0] if items else "")
    out = []
    for it in items:
        k, lb = it[0], it[1]
        href = it[2] if len(it) > 2 else None
        if href:
            out.append(f'<a href="{href}">{lb}</a>')
        else:
            out.append(f'<button type="button" data-sub="{k}"'
                       + (' class="on"' if k == on else "") + f">{lb}</button>")
    return f'<div class="nx-sub" role="tablist">{"".join(out)}</div>'
