import io
import py_compile

p = 'screener_page.py'
s = io.open(p, encoding='utf-8').read()

# ── 1) 工具列：Wall → List / Charts / Export ────────────────────────────
old_btn = '''<button class="scr-btn" id="scrWall" title="圖表牆：把現時篩選結果排成圖表（最多 60 隻）"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" style="vertical-align:-2px"><rect x="3" y="3" width="7" height="7" rx="1.6"/><rect x="14" y="3" width="7" height="7" rx="1.6"/><rect x="3" y="14" width="7" height="7" rx="1.6"/><rect x="14" y="14" width="7" height="7" rx="1.6"/></svg></button>'''
new_btn = '''<span class="scr-seg" id="scrSeg"><button class="scr-btn on" id="scrViewList">List</button><button class="scr-btn" id="scrViewCharts">Charts</button></span><button class="scr-btn" id="scrExport" title="匯出目前篩選結果嘅代號（同時複製到剪貼板）">Export symbols</button>'''
assert old_btn in s, 'wall button not found'
s = s.replace(old_btn, new_btn, 1)

# ── 2) 圖表容器（表格後面） ─────────────────────────────────────────────
s = s.replace("    body.append('</tbody></table></div>')",
              "    body.append('</tbody></table></div>')\n"
              "    body.append('<div class=\"scr-charts\" id=\"scrCharts\" hidden></div>')\n"
              "    body.append('<p class=\"scr-hint\" id=\"scrChartNote\" hidden></p>')", 1)

# ── 3) CSS ─────────────────────────────────────────────────────────────
s = s.replace('.scr-wrap{max-height:calc(100vh - 196px);',
'''.scr-seg{display:inline-flex;gap:0;border:1px solid rgba(148,163,184,.35);border-radius:7px;overflow:hidden}
.scr-seg .scr-btn{border:0;border-radius:0;padding:4px 10px}
.scr-seg .scr-btn.on{background:rgba(148,163,184,.22)}
.scr-charts{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px;padding:2px 0 10px}
.scr-cchart{background:rgba(148,163,184,.06);border:1px solid rgba(148,163,184,.18);border-radius:8px;overflow:hidden}
.scr-cchart .hd{display:flex;justify-content:space-between;align-items:center;padding:5px 8px;font-size:11.5px}
.scr-cchart .hd a{font-weight:700;color:inherit;text-decoration:none}
.scr-cchart .hd span{opacity:.65;font-variant-numeric:tabular-nums}
.scr-cchart .tvbox{height:170px}
.scr-hint{font-size:10.5px;opacity:.6;margin:4px 0 8px}
@media(max-width:700px){.scr-charts{grid-template-columns:1fr}}
.scr-wrap{max-height:calc(100vh - 196px);''', 1)

# ── 4) JS：view toggle + TV widget + export ─────────────────────────────
old_js_start = "  var wallBtn=$('scrWall');"
i = s.index(old_js_start)
j = s.index("  var PRESETS={", i)
new_js = '''  // ── List / Charts 切換（同 NEL 一樣：同一個篩選結果，兩種視圖）──
  var view='list', tvLoaded=false, tvCards=[], io=null;
  var chartsEl=$('scrCharts'), noteEl=$('scrChartNote');
  var btnL=$('scrViewList'), btnC=$('scrViewCharts');

  function loadTV(){
    if(tvLoaded) return Promise.resolve();
    return new Promise(function(res,rej){
      var sc=document.createElement('script');
      sc.src='https://s3.tradingview.com/tv.js';
      sc.onload=function(){tvLoaded=true;res();};
      sc.onerror=rej;
      document.head.appendChild(sc);
    });
  }
  function visibleTickers(cap){
    var out=[];
    for(var i=0;i<rows.length;i++){ if(rows[i].style.display!=='none') out.push(rows[i].dataset.t); }
    return {all:out, cut:out.slice(0,cap||30)};
  }
  function mountChart(box, sym){
    if(!window.TradingView) return;
    new window.TradingView.widget({
      container_id: box.id, symbol: sym, interval:'D', timezone:'America/New_York',
      theme:'dark', style:'1', locale:'zh_Hant', toolbar_bg:'#0b1220', hide_side_toolbar:true,
      withdateranges:false, allow_symbol_change:false, save_image:false, hide_legend:true,
      studies:['MAExp@tv-basicstudies'], autosize:true,
      overrides:{'paneProperties.background':'#0b1220','paneProperties.backgroundType':'solid',
                 'mainSeriesProperties.candleStyle.upColor':'#3b82f6',
                 'mainSeriesProperties.candleStyle.downColor':'#ec4899'}
    });
  }
  function renderCharts(){
    if(!chartsEl) return;
    var vis=visibleTickers(30);
    if(!vis.cut.length){chartsEl.innerHTML='<p class="scr-hint">冇符合篩選嘅股票。</p>';return;}
    chartsEl.innerHTML=vis.cut.map(function(t,i){
      return '<article class="scr-cchart"><div class="hd"><a href="https://www.tradingview.com/chart/?symbol='+t+'" target="_blank" rel="noopener">'+t+'</a><span>D · EMA9</span></div><div class="tvbox" id="tv'+i+'" data-sym="'+t+'"></div></article>';
    }).join('');
    if(noteEl){
      noteEl.hidden=false;
      noteEl.textContent = vis.all.length>vis.cut.length
        ? '顯示首 '+vis.cut.length+' 張（共 '+vis.all.length+' 隻）；收窄篩選睇其餘。'
        : '共 '+vis.all.length+' 張圖。';
    }
    loadTV().then(function(){
      var boxes=[].slice.call(chartsEl.querySelectorAll('.tvbox'));
      if('IntersectionObserver' in window){
        io=new IntersectionObserver(function(es){
          es.forEach(function(e){
            if(e.isIntersecting && !e.target.dataset.mounted){
              e.target.dataset.mounted='1';
              mountChart(e.target, e.target.dataset.sym);
              io.unobserve(e.target);
            }
          });
        },{rootMargin:'200px'});
        boxes.forEach(function(b){io.observe(b);});
      } else {
        boxes.forEach(function(b){b.dataset.mounted='1';mountChart(b,b.dataset.sym);});
      }
    }).catch(function(){
      if(noteEl){noteEl.hidden=false;noteEl.textContent='TradingView 載入失敗（可能被封鎖），請重試。';}
    });
  }
  function setView(v){
    view=v;
    if(btnL) btnL.classList.toggle('on', v==='list');
    if(btnC) btnC.classList.toggle('on', v==='charts');
    var wrap=root.querySelector('.scr-wrap');
    if(wrap) wrap.hidden = (v==='charts');
    if(chartsEl) chartsEl.hidden = (v!=='charts');
    if(noteEl && v!=='charts') noteEl.hidden=true;
    if(io){io.disconnect();io=null;}
    if(chartsEl) chartsEl.innerHTML='';
    if(v==='charts') renderCharts();
  }
  if(btnL) btnL.addEventListener('click',function(){setView('list');});
  if(btnC) btnC.addEventListener('click',function(){setView('charts');});

  // ── Export current symbols ──
  var expBtn=$('scrExport');
  if(expBtn) expBtn.addEventListener('click',function(){
    var vis=visibleTickers(999).all;
    if(!vis.length) return;
    var txt=vis.join(',');
    try{navigator.clipboard.writeText(txt);}catch(e){}
    var blob=new Blob([vis.join('\\n')],{type:'text/plain'});
    var a=document.createElement('a');
    a.href=URL.createObjectURL(blob);
    a.download='symbols_'+new Date().toISOString().slice(0,10)+'.txt';
    document.body.appendChild(a); a.click(); a.remove();
    expBtn.textContent='Copied '+vis.length;
    setTimeout(function(){expBtn.textContent='Export symbols';},1400);
  });

  // 篩選改動時，如果喺 Charts 視圖就重畫
  var _apply=apply;
  apply=function(){
    _apply();
    if(view==='charts'){ if(io){io.disconnect();io=null;} if(chartsEl) chartsEl.innerHTML=''; renderCharts(); }
  };

'''
s = s[:i] + new_js + s[j:]

io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('patched screener_page.py', len(s))
