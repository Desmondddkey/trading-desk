import io
import py_compile

p = 'screener_page.py'
s = io.open(p, encoding='utf-8').read()

# ── header 重排：代號（大字）＋ 右邊一行統計；行業另起一行 ──
old = """      var M=(window.SCR_META||{})[t]||{};
      var f=function(v){return (v===null||v===undefined)?'—':(v>0?'+':'')+Number(v).toFixed(1)+'%';};
      var cls=function(v){return v>0?'up':(v<0?'dn':'');};
      return '<article class="scr-cchart"><div class="hd"><div class="l"><a href="https://www.tradingview.com/chart/?symbol='+t+'" target="_blank" rel="noopener">'+t+'</a><small></small></div><div class="st"><span>1M <b class="'+cls(M.m1)+'">'+f(M.m1)+'</b></span><span>3M <b class="'+cls(M.m3)+'">'+f(M.m3)+'</b></span><span>6M <b class="'+cls(M.m6)+'">'+f(M.m6)+'</b></span><span>EXT <b>'+((M.ext===null||M.ext===undefined)?'—':Number(M.ext).toFixed(2)+'\\u00d7')+'</b></span></div></div><div class="tvbox" id="tv'+i+'" data-sym="'+t+'"></div></article>';"""
new = """      var M=(window.SCR_META||{})[t]||{};
      var f=function(v){return (v===null||v===undefined)?'—':(v>0?'+':'')+Number(v).toFixed(1)+'%';};
      var cls=function(v){return v>0?'up':(v<0?'dn':'');};
      return '<article class="scr-cchart"><div class="hd"><a class="tk" href="https://www.tradingview.com/chart/?symbol='+t+'" target="_blank" rel="noopener">'+t+'</a><div class="st"><span>1M <b class="'+cls(M.m1)+'">'+f(M.m1)+'</b></span><span>3M <b class="'+cls(M.m3)+'">'+f(M.m3)+'</b></span><span>6M <b class="'+cls(M.m6)+'">'+f(M.m6)+'</b></span><span>EXT <b>'+((M.ext===null||M.ext===undefined)?'—':Number(M.ext).toFixed(2)+'\\u00d7')+'</b></span></div></div><div class="ind">'+((M.ind)||'')+'</div><div class="tvbox" id="tv'+i+'" data-sym="'+t+'"></div></article>';"""
if old not in s:
    print('!! header block not found')
else:
    s = s.replace(old, new, 1)

# ── CSS 對齊參考站：代號 18px/800、統計同一行右邊、行業獨立細字 ──
old_css_start = '.scr-cchart .hd{'
i = s.index(old_css_start)
j = s.index('.scr-cchart .tvbox{', i)
s = s[:i] + """.scr-cchart .hd{display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:10px 10px 0;flex-wrap:nowrap}
.scr-cchart .hd .tk{font-size:18px;font-weight:800;letter-spacing:.2px;text-decoration:none;color:inherit;white-space:nowrap}
.scr-cchart .hd .st{display:flex;gap:8px;font-size:10.5px;opacity:.92;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden}
.scr-cchart .hd .st b{font-weight:700}
.scr-cchart .hd .st b.up{color:#3fb950} .scr-cchart .hd .st b.dn{color:#f472b6}
.scr-cchart .ind{padding:1px 10px 7px;font-size:10px;opacity:.5;font-weight:400}
""" + s[j:]

# ── 數量提示加 preset 名：「2 of 549 NELL 非延伸領導 shown」 ──
s = s.replace("""      noteEl.textContent = vis.cut.length+' of '+vis.all.length+' shown'""",
"""      var _on=document.querySelector('.scr-btn.on'), _pn=(_on&&_on.textContent.trim()!=='All')?_on.textContent.trim():'';
      noteEl.textContent = vis.cut.length+' of '+vis.all.length+' '+(_pn?_pn+' ':'')+'shown'""")

io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('header v3 ok', len(s))
