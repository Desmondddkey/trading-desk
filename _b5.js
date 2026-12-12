
(function(){
  var root=document.getElementById('scrRoot');
  if(!root) return;
  var rows=[].slice.call(root.querySelectorAll('tbody tr'));
  var $=function(id){return document.getElementById(id)};
  var msg=$('scrCount');
  var METHOD={
    'NELL': '$30M average dollar volume and 350K average shares. Top 2% in 1M, 3M and 6M performance, combined without duplicates (union of the three lists, not the overlap).',
    'OSB': '$30M average dollar volume and 350K average shares. Top 10% in trailing 1Y performance, then the weakest 25% over 3M.',
    'Top D': 'Independent liquid universe; at least one 30% advance over 20 sessions in the past year. Ranked by power, smoothness, 10/20-day respect and upside participation versus RSP. Defaults: $250M average dollar volume, 1M shares and 5% ADR. Must beat RSP in at least 60% of positive RSP weeks, with at least 12 observations. Highest-ranked 25 matching stocks only.'
  };
  function mapName(p){ return p.indexOf('NELL')===0?'NELL':(p.indexOf('OSB')===0?'OSB':(p==='Top D'?'Top D':'')); }
  var WS=window.WS||{}, wsOn=false, top2On=false, nelOn=false, osbOn=false, topdOn=false, a50On=false;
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
      if(ok && a50On && (d.atrx==='' || parseFloat(d.atrx)<=0)) ok=false;   // ALL = 只留 50MA 上（EXT>0）
      if(ok && wsOn && !WS[d.t]) ok=false;
      if(ok && (nelOn||osbOn)){
        var P=(window.SCR_PCT||{})[d.t]||[0,0,0,0];
        var adv=parseFloat(d.dvol)||0, px=parseFloat(d.c)||0;
        var shM=px>0?adv/px:0;                       // 百萬股 = $M / 價
        var base=adv>=30 && shM>=0.35;               // $30M ADV + 350K 股
        if(nelOn){
          // top 2% in 1M / 3M / 6M，三者 union（唔係交集）
          if(!(base && (P[0]>=98 || P[1]>=98 || P[2]>=98))) ok=false;
        } else if(osbOn){
          // top 10% 1Y，然後 3M 最弱 25%
          if(!(base && P[3]>=90 && P[1]<=25)) ok=false;
        }
      }
      if(ok && topdOn){ if(!(window.SCR_TOPD||{})[d.t]) ok=false; }
      r.style.display=ok?'':'none';
      if(ok) shown++;
    }
    msg.textContent='顯示 '+shown+' / '+rows.length+' 隻';
    shares();
  }
  function sortByRS(){
    var tb=document.querySelector('table.scr-tbl tbody'); if(!tb) return;
    var trs=[].slice.call(tb.querySelectorAll('tr'));
    trs.sort(function(a,b){ return (parseFloat(b.dataset.rs)||0)-(parseFloat(a.dataset.rs)||0); });
    trs.forEach(function(tr){ tb.appendChild(tr); });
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
  // ── List / Charts 切換（同 NEL 一樣：同一個篩選結果，兩種視圖）──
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
      container_id: box.id, symbol: ((window.SCR_EXCH&&window.SCR_EXCH[sym])||'NASDAQ')+':'+sym, interval:'1D', range:'1M', timezone:'America/New_York',
      theme:'dark', style:'1', locale:'zh_Hant', toolbar_bg:'#131722', hide_side_toolbar:true,
      hide_top_toolbar:true, hide_legend:true, hide_symbol_header:true, hide_volume:false,
      withdateranges:false, allow_symbol_change:false, save_image:false, autosize:true,
      studies:['MAExp@tv-basicstudies'],
      studies_overrides:{'moving average exponential.length':9,
                         'moving average exponential.plot.color':'#ffffff',
                         'moving average exponential.plot.linewidth':3,
                         'moving average exponential.ma.color':'#ffffff',
                         'moving average exponential.ma.linewidth':2,
                         'EMA.ma.color':'#ffffff','EMA.ma.linewidth':3,
                         'MAExp.plot.color':'#ffffff','MAExp.plot.linewidth':3,
                         'MAExp.ma.color':'#ffffff','MAExp.ma.linewidth':3,
                         'EMA.plot.color':'#ffffff','EMA.plot.linewidth':2,
                         'volume.volume.transparency':70},
      overrides:{'paneProperties.background':'#131722','paneProperties.backgroundType':'solid',
                 'paneProperties.gridProperties.color':'#1f2430',
                 'mainSeriesProperties.candleStyle.upColor':'#3fb950',
                 'mainSeriesProperties.candleStyle.downColor':'#f472b6',
                 'mainSeriesProperties.candleStyle.borderUpColor':'#3fb950',
                 'mainSeriesProperties.candleStyle.borderDownColor':'#f472b6',
                 'mainSeriesProperties.candleStyle.wickUpColor':'#3fb950',
                 'mainSeriesProperties.candleStyle.wickDownColor':'#f472b6'}
    });
  }
  function renderCharts(){
    if(!chartsEl) return;
    var vis=visibleTickers(30);
    if(!vis.cut.length){chartsEl.innerHTML='<p class="scr-hint">冇符合篩選嘅股票。</p>';return;}
    chartsEl.innerHTML=vis.cut.map(function(t,i){
      var M=(window.SCR_META||{})[t]||{};
      var f=function(v){return (v===null||v===undefined)?'—':(v>0?'+':'')+Number(v).toFixed(1)+'%';};
      var cls=function(v){return v>0?'up':(v<0?'dn':'');};
      return '<article class="scr-cchart"><div class="hd"><a class="tk" href="https://www.tradingview.com/chart/?symbol='+t+'" target="_blank" rel="noopener">'+t+'</a><div class="st"><span>1M <b class="'+cls(M.m1)+'">'+f(M.m1)+'</b></span><span>3M <b class="'+cls(M.m3)+'">'+f(M.m3)+'</b></span><span>6M <b class="'+cls(M.m6)+'">'+f(M.m6)+'</b></span><span>EXT <b>'+((M.ext===null||M.ext===undefined)?'—':Number(M.ext).toFixed(2)+'\u00d7')+'</b></span><span>RS <b>'+(M.rs==null?'—':Math.round(M.rs))+'</b></span></div></div><div class="ind">'+((M.ind)||'')+'</div><div class="tvbox" id="tv'+i+'" data-sym="'+t+'"></div></article>';
    }).join('');
    if(noteEl){
      noteEl.hidden=false;
      var _on=document.querySelector('.scr-btn.on'), _pn=(_on&&_on.textContent.trim()!=='All')?_on.textContent.trim():'';
      noteEl.textContent = vis.cut.length+' of '+vis.all.length+' '+(_pn?_pn+' ':'')+'shown'+(vis.all.length>vis.cut.length?'（收窄篩選睇其餘）':'');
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
    var blob=new Blob([vis.join('\n')],{type:'text/plain'});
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

  var PRESETS={
    'All':       {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'',a50:1},
    'NELL · Non-extended Liquid Leaders': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'',nel:1},
    'OSB · Oversold Bounce': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'',osb:1},
    'Top D': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'',topd:1},
    'A+ Candidate': {fRs:'80',fAtrx:'4',fTight:'40',fD52:'-15',fDvol:'30',fTag:''},
    'Weekly Scan':{fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'',ws:1},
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
    'Liquid Leaders 21EMA': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'Liquid Leaders 21EMA'},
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
    'RS Before Price': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'RS Before Price'},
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
      top2On = !!p.top2;
      nelOn = !!p.nel; osbOn = !!p.osb; topdOn = !!p.topd; a50On = !!p.a50;
      var mo=document.getElementById('scrMethodo');
      if(mo){ var MT=METHOD[mapName(b.dataset.p)]; mo.textContent = MT?('Methodology: '+MT):''; mo.hidden=!MT; }
      btns.forEach(function(x){x.classList.remove('on')});
      b.classList.add('on');
      apply();
      if(a50On) sortByRS();               // ALL = 50MA 上、按 RS 排名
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
