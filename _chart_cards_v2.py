import io
import py_compile

p = 'screener_page.py'
s = io.open(p, encoding='utf-8').read()

# ── 1) 注入每隻股票嘅統計（1M/3M/6M/EXT/行業），圖卡 header 用 ──
if 'SCR_META' not in s:
    s = s.replace("""        _ex = _load(os.path.join(HERE, "data", "exchanges.json"), {}) or {}""",
"""        _meta = {}
        for _r in rows:
            _p = _r.get("perf") or {}
            _meta[_r.get("t")] = {
                "m1": _p.get("1m"), "m3": _p.get("3m"), "m6": _p.get("6m"),
                "ext": _r.get("atrx"), "ind": _r.get("industry") or _r.get("sector") or "",
            }
        body.append('<script>window.SCR_META=' + json.dumps(_meta) + ';</script>')
        _ex = _load(os.path.join(HERE, "data", "exchanges.json"), {}) or {}""", 1)

# ── 2) 圖卡 HTML：header（代號＋1M/3M/6M/EXT＋行業）＋ 高圖 ──
old_card = """      return '<article class="scr-cchart"><div class="hd"><a href="https://www.tradingview.com/chart/?symbol='+t+'" target="_blank" rel="noopener">'+t+'</a><span>D · EMA9</span></div><div class="tvbox" id="tv'+i+'" data-sym="'+t+'"></div></article>';"""
new_card = """      var M=(window.SCR_META||{})[t]||{};
      var f=function(v){return (v===null||v===undefined)?'—':(v>0?'+':'')+Number(v).toFixed(1)+'%';};
      var cls=function(v){return v>0?'up':(v<0?'dn':'');};
      return '<article class="scr-cchart"><div class="hd"><div class="l"><a href="https://www.tradingview.com/chart/?symbol='+t+'" target="_blank" rel="noopener">'+t+'</a><small>'+((M.ind)||'')+'</small></div><div class="st"><span>1M <b class="'+cls(M.m1)+'">'+f(M.m1)+'</b></span><span>3M <b class="'+cls(M.m3)+'">'+f(M.m3)+'</b></span><span>6M <b class="'+cls(M.m6)+'">'+f(M.m6)+'</b></span><span>EXT <b>'+((M.ext===null||M.ext===undefined)?'—':Number(M.ext).toFixed(2)+'\\u00d7')+'</b></span></div></div><div class="tvbox" id="tv'+i+'" data-sym="'+t+'"></div></article>';"""
assert old_card in s
s = s.replace(old_card, new_card, 1)

# ── 3) widget 選項：無工具列、白 EMA9、成交量、綠/粉紅、高圖 ──
old_w = """      container_id: box.id, symbol: ((window.SCR_EXCH&&window.SCR_EXCH[sym])||'NASDAQ')+':'+sym, interval:'D', timezone:'America/New_York',
      theme:'dark', style:'1', locale:'zh_Hant', toolbar_bg:'#0b1220', hide_side_toolbar:true,
      withdateranges:false, allow_symbol_change:false, save_image:false, hide_legend:true,
      studies:['MAExp@tv-basicstudies'], autosize:true,
      overrides:{'paneProperties.background':'#0b1220','paneProperties.backgroundType':'solid',
                 'mainSeriesProperties.candleStyle.upColor':'#3b82f6',
                 'mainSeriesProperties.candleStyle.downColor':'#ec4899'}"""
new_w = """      container_id: box.id, symbol: ((window.SCR_EXCH&&window.SCR_EXCH[sym])||'NASDAQ')+':'+sym, interval:'D', timezone:'America/New_York',
      theme:'dark', style:'1', locale:'zh_Hant', toolbar_bg:'#131722', hide_side_toolbar:true,
      hide_top_toolbar:true, hide_legend:true, hide_symbol_header:true, hide_volume:false,
      withdateranges:false, allow_symbol_change:false, save_image:false, autosize:true,
      studies:['MAExp@tv-basicstudies','Volume@tv-basicstudies'],
      studies_overrides:{'moving average exponential.length':9,
                         'moving average exponential.plot.color':'#ffffff',
                         'moving average exponential.plot.linewidth':2},
      overrides:{'paneProperties.background':'#131722','paneProperties.backgroundType':'solid',
                 'paneProperties.gridProperties.color':'#1f2430',
                 'mainSeriesProperties.candleStyle.upColor':'#3fb950',
                 'mainSeriesProperties.candleStyle.downColor':'#f472b6',
                 'mainSeriesProperties.candleStyle.borderUpColor':'#3fb950',
                 'mainSeriesProperties.candleStyle.borderDownColor':'#f472b6',
                 'mainSeriesProperties.candleStyle.wickUpColor':'#3fb950',
                 'mainSeriesProperties.candleStyle.wickDownColor':'#f472b6'}"""
assert old_w in s
s = s.replace(old_w, new_w, 1)

# ── 4) CSS：卡片高、header 兩行、統計色 ──
s = s.replace('.scr-cchart .hd{display:flex;justify-content:space-between;align-items:center;padding:5px 8px;font-size:11.5px}',
'''.scr-cchart .hd{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;padding:7px 9px 4px;font-size:11.5px;flex-wrap:wrap}
.scr-cchart .hd .l{display:flex;flex-direction:column;gap:1px;min-width:0}
.scr-cchart .hd .l small{font-size:9.5px;opacity:.55;font-weight:400}
.scr-cchart .hd .st{display:flex;gap:7px;font-size:9.5px;opacity:.9;font-variant-numeric:tabular-nums;flex-wrap:wrap}
.scr-cchart .hd .st b{font-weight:600}
.scr-cchart .hd .st b.up{color:#3fb950} .scr-cchart .hd .st b.dn{color:#f472b6}''')
s = s.replace('.scr-cchart .tvbox{height:170px}', '.scr-cchart .tvbox{height:300px}')
s = s.replace('@media(max-width:700px){.scr-charts{grid-template-columns:1fr}}',
              '@media(max-width:700px){.scr-charts{grid-template-columns:1fr}.scr-cchart .tvbox{height:320px}}')
s = s.replace(".scr-cchart{background:rgba(148,163,184,.06);border:1px solid rgba(148,163,184,.18);border-radius:8px;overflow:hidden}",
              ".scr-cchart{background:#131722;border:1px solid rgba(148,163,184,.18);border-radius:10px;overflow:hidden}")

# ── 5) 數量提示：「29 of 69 shown」 ──
s = s.replace("""      noteEl.textContent = vis.all.length>vis.cut.length
        ? '顯示首 '+vis.cut.length+' 張（共 '+vis.all.length+' 隻）；收窄篩選睇其餘。'
        : '共 '+vis.all.length+' 張圖。';""",
"""      noteEl.textContent = vis.cut.length+' of '+vis.all.length+' shown'+(vis.all.length>vis.cut.length?'（收窄篩選睇其餘）':'');""")

io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('chart cards upgraded', len(s))
