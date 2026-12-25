"""bottom_tabs.py — 共用底部導航條（同 nel.html 一樣 5 個 tab），
畀獨立頁（screenwall.html / screener.html）用，避免入去之後冇底 bar。

用法：body.append(bottom_tabs.html(active="scan"))
"""
from __future__ import annotations

TABS = [("list", "FOCUS"), ("market", "Market"), ("theme", "Theme"),
        ("scan", "Scan"), ("tools", "工具")]
HREF = {"list": "nel.html#list", "market": "nel.html#market",
        "theme": "nel.html#theme", "scan": "screenwall.html",
        "tools": "nel.html#tools"}

CSS = """
.nxt-tabs{position:fixed;left:0;right:0;bottom:0;margin:0 auto;max-width:760px;
  box-sizing:border-box;z-index:60;display:grid;grid-auto-flow:column;
  grid-auto-columns:minmax(0,1fr);
  background:rgba(8,13,26,.97);backdrop-filter:blur(12px);
  border-top:1px solid rgba(148,163,184,.25)}
.nxt-tabs a{appearance:none;background:transparent!important;border:0!important;
  border-radius:0!important;color:inherit;text-decoration:none;opacity:.5;
  display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;
  padding:8px 0 7px;font-size:12.5px;font-weight:700;letter-spacing:.04em;min-height:52px}
.nxt-tabs .nxt-dot{width:5px;height:5px;border-radius:50%;background:transparent;display:block}
.nxt-tabs a.on{opacity:1}
.nxt-tabs a.on .nxt-dot{background:#f5c542}
html[data-theme="light"] .nxt-tabs{background:rgba(246,248,251,.97)}
html[data-theme="light"] .nxt-tabs a{color:#1f1e1d}
@media(min-width:768px){
  .nxt-tabs{max-width:1024px}
  .nxt-tabs a{font-size:14px;min-height:60px;gap:4px}
}
@media(min-width:901px){
  .nxt-tabs{left:236px;right:0;margin:0;max-width:none}
  body.sb-collapsed .nxt-tabs{left:62px}
}
@media(max-width:420px){.nxt-tabs a{font-size:12px}}
"""


def html(active: str = "scan") -> str:
    out = [f"<style>{CSS}</style>", '<nav class="nxt-tabs">']
    for k, name in TABS:
        cls = ' class="on"' if k == active else ""
        out.append(f'<a href="{HREF[k]}" data-tab="{k}"{cls}>'
                   f'<span>{name}</span><span class="nxt-dot"></span></a>')
    out.append("</nav>")
    return "".join(out)
