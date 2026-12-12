import io
import py_compile

p = 'screener_page.py'
s = io.open(p, encoding='utf-8').read()

# 1) meta 加 rs
s = s.replace('''                "ext": _r.get("atrx"), "ind": _r.get("industry") or _r.get("sector") or "",''',
'''                "ext": _r.get("atrx"), "rs": _r.get("rs"),
                "ind": _r.get("industry") or _r.get("sector") or "",''', 1)

# 2) header 加 RS
old = """<span>EXT <b>'+((M.ext===null||M.ext===undefined)?'—':Number(M.ext).toFixed(2)+'\\u00d7')+'</b></span></div>"""
new = """<span>EXT <b>'+((M.ext===null||M.ext===undefined)?'—':Number(M.ext).toFixed(2)+'\\u00d7')+'</b></span><span>RS <b>'+(M.rs==null?'—':Math.round(M.rs))+'</b></span></div>"""
assert old in s
s = s.replace(old, new, 1)

# 3) CSS：代號永遠白色（卡片本身深色，唔跟頁面主題）；統計可換行唔准裁走
s = s.replace(".scr-cchart .hd .tk{font-size:18px;font-weight:800;letter-spacing:.2px;text-decoration:none;color:inherit;white-space:nowrap}",
              ".scr-cchart .hd .tk{font-size:18px;font-weight:800;letter-spacing:.2px;text-decoration:none;color:#eef2f8!important;white-space:nowrap}\nhtml[data-theme=\"light\"] .scr-cchart .hd .tk{color:#eef2f8!important}")
s = s.replace(".scr-cchart .hd .st{display:flex;gap:8px;font-size:10.5px;opacity:.92;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden}",
              ".scr-cchart .hd .st{display:flex;gap:7px;font-size:10px;opacity:.92;font-variant-numeric:tabular-nums;flex-wrap:wrap;justify-content:flex-end;row-gap:2px;overflow:visible;color:#c9d3e0}")
s = s.replace(".scr-cchart .ind{padding:1px 10px 7px;font-size:10px;opacity:.5;font-weight:400}",
              ".scr-cchart .ind{padding:1px 10px 7px;font-size:10px;opacity:.55;font-weight:400;color:#9aa8bb}")

# 4) EMA9 白色加粗（多寫幾個 key，TV 版本間差異）
s = s.replace("'moving average exponential.plot.linewidth':2,", "'moving average exponential.plot.linewidth':3,")
s = s.replace("'EMA.ma.linewidth':2,", "'EMA.ma.linewidth':3,")

io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('meta rs + white ticker + wrap ok', len(s))
