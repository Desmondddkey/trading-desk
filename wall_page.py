# -*- coding: utf-8 -*-
"""wall_page.py — Stock Wall：把 Stock Screener 篩出嚟嘅股票排成圖表牆。

用法：screenwall.html?t=CAKE,CVLT,AMD …（最多 60 隻，由 screener 一撳帶過來）
數據：docs/wall_series.json（screener_extra.py 產生；45 根日線 delta 編碼）
呢頁唔會自己計任何選股條件，只畫圖；數值全部由 screener 帶入。
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))

CSS = """
.wl-top{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:0 0 10px}
.wl-top h2{margin:0;font-size:19px;font-weight:800}
.wl-meta{font-size:11px;opacity:.6}
.wl-back{font-size:11.5px;text-decoration:none;color:inherit;opacity:.7}
.wl-back:hover{opacity:1;color:#f97316}
.wl-grid{display:grid;gap:10px;grid-template-columns:repeat(4,minmax(0,1fr))}
@media (max-width:1250px){.wl-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:680px){.wl-grid{grid-template-columns:1fr}}
.wl-card{border:1px solid rgba(148,163,184,.24);border-radius:6px;padding:8px 9px 6px;
  background:rgba(148,163,184,.04);min-width:0}
.wl-h{display:flex;align-items:baseline;gap:6px;min-width:0}
.wl-tk{font-size:13.5px;font-weight:800;text-decoration:none;color:inherit;letter-spacing:.02em}
.wl-tk:hover{color:#f97316}
.wl-nm{font-size:11px;opacity:.68;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.wl-sub{font-size:10.5px;opacity:.55;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:1px}
.wl-num{font-size:11px;margin-top:2px;font-variant-numeric:tabular-nums;opacity:.9}
.wl-up{color:#22c55e}.wl-dn{color:#ef4444}
.wl-chart{margin-top:4px}
.wl-f{display:flex;gap:8px;flex-wrap:wrap;font-size:10px;opacity:.62;margin-top:2px;
  font-variant-numeric:tabular-nums}
.wl-empty{font-size:12px;opacity:.7;padding:20px 0}
.wl-fw{opacity:1;color:inherit;margin:2px 0 1px;font-size:10.5px}
.wl-fw b{font-weight:700}
.wl-card.aplus{border-color:rgba(148,163,184,.42);box-shadow:none}
.wl-grade{font-size:9.5px;font-weight:800;padding:1px 5px;border-radius:999px;
  border:1px solid currentColor;letter-spacing:.03em}
.wl-g0{color:#22c55e}.wl-g1{color:#f5c542}
.wl-ok{color:#22c55e}.wl-hot{color:#ef4444}
.wl-stg{font-size:10px;padding:1px 4px;border-radius:4px;margin-left:4px;
  background:rgba(148,163,184,.16);opacity:.85;white-space:nowrap}
.wl-rs70{color:#22c55e;font-weight:700}
.wl-d52neg{color:#ef4444}
.wl-legend{font-size:10.5px;opacity:.55}
.wl-presets{display:flex;flex-wrap:wrap;gap:5px;margin:10px 0 12px}
.wl-p{appearance:none;background:rgba(148,163,184,.10);border:1px solid rgba(148,163,184,.30);
  border-radius:6px;padding:3px 8px;font-size:11.5px;color:inherit;cursor:pointer;font-family:inherit}
.wl-p.on{background:rgba(220,38,38,.14);border-color:#dc2626;font-weight:700}
.wl-gsep{font-size:11px;opacity:.55;margin:0 4px 0 8px;align-self:center}
.wl-sel{appearance:none;background:rgba(148,163,184,.12);border:1px solid rgba(148,163,184,.3);
  border-radius:6px;padding:3px 8px;font-size:11.5px;color:inherit;font-family:inherit}
.wl-card.wl-focus{outline:2px solid #f97316;outline-offset:1px}
.wl-pos{font-size:11px;font-weight:700;color:#f97316;margin:-4px 0 10px;min-height:14px}
"""

JS = r"""
(function(){
  var q=new URLSearchParams(location.search);
  var list=(q.get('t')||'').split(',').map(function(s){return s.trim().toUpperCase()}).filter(Boolean);
  var root=document.getElementById('wlRoot');
  var head=document.getElementById('wlMeta');
  var grid=document.getElementById('wlGrid');
  if(list.length>60) list=list.slice(0,60);
  // ── preset（同 Stock Screener 一致；預設 All，用返 wall_series 全部池）──
  var PR={'All':{},'A+ Candidate':{rs:80,ax:4,tg:40,d52:-15},'A+ Setup':{rs:90,ax:4,tg:45,d52:-10},
    'M.E.T.A':{tag:'META'},
    '領導':{tag:'領導'},'新高':{tag:'新高'},'RS新高':{tag:'RS新高'},
    'RS Before Price':{tag:'RS Before Price'},
    '近突破':{ax:4,d52:-2},'回調':{tag:'回調'},'收縮':{rs:70,tg:45,d52:-15},
    'Tight Range':{tg:60},'PEG':{tag:'PEG'},'YOYO Ball':{tag:'YOYO'},'JS Week':{tag:'JS Week'},
    'Launchpad':{tag:'Launchpad'},'Launchpad Reclaim':{tag:'Launchpad Reclaim'},
    'Launchpad Shakeout':{tag:'Launchpad Shakeout'},'TSF Uptrend':{tag:'TSF Uptrend'},
    'Jona Momentum':{tag:'Jona Momentum'},'TSF Liquid Leaders':{tag:'TSF Liquid Leaders'},
    'EMA21 Pullback':{tag:'EMA21 Pullback'},'Liquid Leaders 21EMA':{tag:'Liquid Leaders 21EMA'},'EMA8 Pullback':{tag:'EMA8 Pullback'},
    'Base Builder':{tag:'Base Builder'},'High Tight Flag':{tag:'High Tight Flag'},
    'TSF Tightness':{tag:'TSF Tightness'},'52w High Breakout':{tag:'52w High Breakout'},
    'Daily Gappers':{tag:'Daily Gappers'},'Daily Strength':{tag:'Daily Strength'},
    '6-Day Velocity':{tag:'6-Day Velocity'},'HVE Watchlist':{tag:'HVE Watchlist'},
    'HV Watchlist':{tag:'HV Watchlist'}};
  var RS_LEADER=['領導','新高','RS新高','RS Before Price','TSF Uptrend','Jona Momentum','TSF Liquid Leaders',
                 '52w High Breakout','Base Builder','High Tight Flag'];
  var cur=q.get('p')||'All'; if(cur==='全部') cur='All';
  function go(k){
    location.search='?p='+encodeURIComponent(k)
      +(list.length?('&t='+encodeURIComponent(list.join(','))):'');
  }
  function okp(o,k){
    var p=PR[k]||{};
    if(p.tag && (o.tags||[]).indexOf(p.tag)<0) return false;
    if(p.rs!=null && !((o.rs||0)>=p.rs)) return false;
    if(p.ax!=null && !(o.ax!=null && o.ax>=0 && o.ax<=p.ax)) return false;
    if(p.tg!=null && !((o.tg||0)>=p.tg)) return false;
    if(p.d52!=null && !(o.d52!=null && o.d52>=p.d52)) return false;
    return true;
  }
  // ── 鍵盤／滑動導覽（2026-12-12 Desmond）──────────────────────────
  //   ← → ：上一個／下一個股票（手機向左／右滑一樣）
  //   ↑ ↓ ：上一個／下一個 preset，只喺「當前組別」內轉（Setup 類 / RS Leader 類）
  var _cards=[], _fi=-1;
  var PR_SETUP=Object.keys(PR).filter(function(k){return k!=='All'&&RS_LEADER.indexOf(k)<0;});
  function focusCard(i){
    if(!_cards.length) return;
    i=Math.max(0,Math.min(_cards.length-1,i));
    if(_fi>=0&&_cards[_fi]) _cards[_fi].classList.remove('wl-focus');
    _fi=i;
    var el=_cards[i]; el.classList.add('wl-focus');
    try{ el.scrollIntoView({block:'center',behavior:'smooth'}); }catch(_e){ el.scrollIntoView(); }
    var p=document.getElementById('wlPos');
    if(p) p.textContent=(i+1)+' / '+_cards.length+'　'+(el.dataset.tk||'');
  }
  function stepPreset(dir){
    var inRS=RS_LEADER.indexOf(cur)>=0;
    var arr=inRS?RS_LEADER:PR_SETUP;
    var i=arr.indexOf(cur);
    if(i<0) i=(dir>0?-1:0);
    var nx=arr[(i+dir+arr.length)%arr.length];
    if(nx) go(nx);                       // 換 preset 會 reload（同下拉選單一致）
  }
  document.addEventListener('keydown',function(e){
    var tg=(e.target&&e.target.tagName)||'';
    if(tg==='SELECT'||tg==='INPUT'||tg==='TEXTAREA') return;   // 下拉自己食箭頭
    if(e.metaKey||e.ctrlKey||e.altKey) return;
    if(e.key==='ArrowRight'){focusCard(_fi+1);e.preventDefault();}
    else if(e.key==='ArrowLeft'){focusCard(_fi-1);e.preventDefault();}
    else if(e.key==='ArrowDown'){stepPreset(1);e.preventDefault();}
    else if(e.key==='ArrowUp'){stepPreset(-1);e.preventDefault();}
    else if(e.key==='Enter'&&_fi>=0){
      var a=_cards[_fi]&&_cards[_fi].querySelector('a.wl-tk');
      if(a){e.preventDefault();a.click();}
    }
  });
  var _tx=0,_ty=0,_touching=false;
  document.addEventListener('touchstart',function(e){
    if(e.touches.length!==1) return;
    _tx=e.touches[0].clientX; _ty=e.touches[0].clientY; _touching=true;
  },{passive:true});
  document.addEventListener('touchend',function(e){
    if(!_touching) return; _touching=false;
    var t=e.changedTouches[0]; if(!t) return;
    var dx=t.clientX-_tx, dy=t.clientY-_ty;
    // 左右滑 = 鍵盤上／下（換 scan）；上下滑 = 鍵盤左／右（換股票）
    if(Math.abs(dx)>=50 && Math.abs(dx)>Math.abs(dy)*1.5){ stepPreset(dx<0?1:-1); return; }
    if(Math.abs(dy)>=70 && Math.abs(dy)>Math.abs(dx)*1.5){ focusCard(_fi+(dy<0?1:-1)); }
  },{passive:true});

  var ver=q.get('v')||'';
  fetch('wall_series.json'+(ver?('?v='+ver):''),{cache:'no-store'})
   .then(function(r){return r.json()})
   .then(function(d){
     var T=d.tickers||{}, bars=d.bars||45, out=[];
     var all=Object.keys(T);
     var src=list.length?list:all;
     var keep=src.filter(function(t){var o=T[t];return o && okp(o,cur);}).slice(0,120);
     var bar=document.getElementById('wlP');
     if(bar && !bar.dataset.done){
       bar.dataset.done='1';
       var all=document.createElement('button');
       all.className='wl-p'+(cur==='All'?' on':''); all.textContent='All';
       all.onclick=function(){go('All');}; bar.appendChild(all);
       var setupKeys=Object.keys(PR).filter(function(k){return k!=='All'&&RS_LEADER.indexOf(k)<0;});
       [['Setup 類',setupKeys],['RS Leader 類',RS_LEADER]].forEach(function(pair){
         var sel=document.createElement('select');
         sel.className='wl-sel';
         var o0=document.createElement('option'); o0.value=''; o0.textContent=pair[0]+' ▾';
         sel.appendChild(o0);
         pair[1].forEach(function(k){
           var op=document.createElement('option'); op.value=k; op.textContent=k;
           if(k===cur) op.selected=true;
           sel.appendChild(op);
         });
         sel.onchange=function(){ if(sel.value) go(sel.value); };
         bar.appendChild(sel);
       });
     }
     var EMA=[10,20];
     // 等級（同 budget_gate 嘅 A+ 條件一致；門檻寫喺畫面，讀者可以自己覆核）
     function grade(o){
       if(!o) return 9;
       var rs=o.rs, ax=o.ax, d52=o.d52, tg=o.tg;
       if(rs>=90 && ax!==null && ax>=0 && ax<=4 && d52>=-10 && tg>=45) return 0;
       if(rs>=80 && ax!==null && ax>=0 && ax<=4 && (d52===null||d52>=-15)) return 1;
       if(rs>=70 && ax!==null && ax<=5) return 2;
       return 3;
     }
     var nAPlus=0;
     // ── 排序：A+ → A → B → C，同級再按 RS 高→低，RS 同分按 EXT 細→大 ──
     keep.sort(function(a,b){
       var oa=T[a]||{}, ob=T[b]||{};
       var ga=grade(oa), gb=grade(ob);
       if(ga!==gb) return ga-gb;
       var ra=oa.rs||0, rb=ob.rs||0;
       if(ra!==rb) return rb-ra;
       return (oa.ax||0)-(ob.ax||0);
     });
     keep.forEach(function(tk){ if(grade(T[tk])===0) nAPlus++; });
     list.sort(function(a,b){
       var ga=grade(T[a]), gb=grade(T[b]);
       if(ga!==gb) return ga-gb;
       return ((T[b]&&T[b].rs)||0)-((T[a]&&T[a].rs)||0);
     });
     keep.forEach(function(tk){
       var o=T[tk];
       if(!o){ out.push('<div class="wl-card"><div class="wl-h"><a class="wl-tk" href="https://www.tradingview.com/chart/?symbol='+tk+'" target="_blank" rel="noopener">'+tk+'</a></div><div class="wl-sub">冇圖表數據</div></div>'); return; }
       out.push(card(tk,o,bars,EMA,grade(o)));
     });
     grid.innerHTML=out.join('');
     head.textContent=cur+'：'+keep.length+' 隻（A+ '+nAPlus+'）｜按 A+ → A → B → C 排｜圖表截至 '+(d.as_of||'—');
     _cards=[].slice.call(grid.querySelectorAll('.wl-card')); _fi=-1;
     var _p=document.getElementById('wlPos');
     if(_p) _p.textContent='← → 上一隻／下一隻｜↑ ↓ 換 preset｜滑動同效';
   })
   .catch(function(e){
     grid.innerHTML='<div class="wl-empty">圖表包讀唔到（wall_series.json）：'+e+'</div>';
   });

  function dec(s){
    var arr=[], prev=null;
    s.split(';').forEach(function(b){
      var p=b.split(',').map(Number);
      if(p.length<4||p.some(isNaN)) return;
      var base = prev===null ? 0 : prev;
      var o=p[0]+base,h=p[1]+base,l=p[2]+base,c=p[3]+base;
      arr.push([o/100,h/100,l/100,c/100, (p.length>4?p[4]:0)]); prev=c;
    });
    return arr;
  }
  function ema(vals,span){
    if(!vals.length) return [];
    var k=2/(span+1), out=[], seed=0, n=Math.min(span,vals.length);
    for(var i=0;i<n;i++) seed+=vals[i];
    seed/=n; out[n-1]=seed;
    for(var i=n;i<vals.length;i++) out[i]=vals[i]*k+out[i-1]*(1-k);
    for(var i=0;i<n-1;i++) out[i]=null;
    return out;
  }
  function card(tk,o,bars,spans,g){
    var B=dec(o.k||'');
    if(B.length<5){return '<div class="wl-card"><div class="wl-h"><a class="wl-tk" href="https://www.tradingview.com/chart/?symbol='+tk+'" target="_blank" rel="noopener">'+tk+'</a></div><div class="wl-sub">K 線唔夠</div></div>';}
    var W=340,H=152,PL=3,PR=30,PT=4,PB=4;
    var PH=92, volTop=PT+PH+6, volH=24, dotY=volTop+volH+8;
    var lo=Infinity,hi=-Infinity;
    B.forEach(function(b){lo=Math.min(lo,b[2]);hi=Math.max(hi,b[1]);});
    var closes=B.map(function(b){return b[3];});
    var es=spans.map(function(n){return ema(closes,n)});
    es.forEach(function(e){e.forEach(function(v){if(v!==null){lo=Math.min(lo,v);hi=Math.max(hi,v);}})});
    if(o.s50){
      // 只納入「同 K 線同一量級」嘅 SMA50 值；數據入面偶爾有壞值（例如 11.47 應為 111.47），
      // 一個壞值就會把 Y 軸拉到負數，所以用價位 ±25% 做關卡。
      var lo0=lo, hi0=hi;
      o.s50.split(',').slice(-B.length).forEach(function(v){
        var f=parseFloat(v);
        if(isNaN(f)||!isFinite(f)) return;
        if(f < lo0*0.75 || f > hi0*1.25) return;
        lo=Math.min(lo,f); hi=Math.max(hi,f);
      });
    }
    var pad=(hi-lo)*0.06; lo-=pad; hi+=pad;
    var pw=W-PL-PR, ph=PH;
    function X(i){return PL+(i+0.5)*pw/B.length;}
    function Y(v){return PT+(hi-v)/(hi-lo)*ph;}
    var bw=Math.max(1.6,pw/B.length*0.62);
    var svg=['<svg class="wl-chart" viewBox="0 0 '+W+' '+H+'" width="100%" height="'+H+'" preserveAspectRatio="none">'];
    // ── base / RS base 區間：30% 透明橙色框（2026-12-21 Desmond）──
    function shade(arr,label){
      if(!arr||!arr.length) return;
      arr.forEach(function(rg){
        var a=rg[0], b=rg[1];
        if(a<0||b>=B.length||b<a) return;
        var hi=0, lo=1e18;
        for(var k=a;k<=b;k++){ hi=Math.max(hi,B[k][1]); lo=Math.min(lo,B[k][2]); }
        var x1=X(a)-bw/2, x2=X(b)+bw/2;
        var y1=Y(hi), y2=Y(lo);
        svg.push('<rect x="'+x1.toFixed(1)+'" y="'+y1.toFixed(1)+'" width="'+(x2-x1).toFixed(1)+
                 '" height="'+Math.max(1,(y2-y1)).toFixed(1)+'" fill="#f97316" opacity="0.30"/>');
      });
    }
    shade(o.base,'base');
    shade(o.rsbase,'rsbase');
    for(var i=0;i<B.length;i++){
      var b=B[i], up=b[3]>=b[0], col=up?'#3b82f6':'#ec4899';
      var x=X(i);
      svg.push('<line x1="'+x.toFixed(1)+'" y1="'+Y(b[1]).toFixed(1)+'" x2="'+x.toFixed(1)+'" y2="'+Y(b[2]).toFixed(1)+'" stroke="'+col+'" stroke-width="0.8" opacity="0.75"/>');
      var y1=Y(Math.max(b[0],b[3])), y2=Y(Math.min(b[0],b[3]));
      svg.push('<rect x="'+(x-bw/2).toFixed(1)+'" y="'+y1.toFixed(1)+'" width="'+bw.toFixed(1)+'" height="'+Math.max(0.8,(y2-y1)).toFixed(1)+'" fill="'+col+'" opacity="0.85"/>');
    }
    // ── 成交量（底部）──
    var maxV=0; B.forEach(function(b){ if((b[4]||0)>maxV) maxV=b[4]||0; });
    if(maxV>0){
      for(var i=0;i<B.length;i++){
        var vv=B[i][4]||0; if(!vv) continue;
        var vh=Math.max(0.8, vv/maxV*volH);
        svg.push('<rect x="'+(X(i)-bw/2).toFixed(1)+'" y="'+(volTop+volH-vh).toFixed(1)+
                 '" width="'+bw.toFixed(1)+'" height="'+vh.toFixed(1)+'" fill="'+
                 (B[i][3]>=B[i][0]?'#3b82f6':'#ec4899')+'" opacity="0.30"/>');
      }
    }
    // ── SMA50（灰線，由 producer 計好）──
    if(o.s50){
      var s50v=o.s50.split(',').slice(-B.length), d50='', st50=false;
      for(var i=0;i<s50v.length && i<B.length;i++){
        if(!s50v[i]) continue;
        var yv=Y(parseFloat(s50v[i]));
        if(yv<PT||yv>PT+PH) continue;
        d50+=(st50?'L':'M')+X(i).toFixed(1)+' '+yv.toFixed(1)+' '; st50=true;
      }
      if(d50) svg.push('<path d="'+d50+'" fill="none" stroke="#94a3b8" stroke-width="1.3" opacity="0.95"/>');
    }
    // ── EXT > 6：圖頂橙色點（2026-12-05 Desmond）──
    if(o.x6){
      for(var i=0;i<o.x6.length && i<B.length;i++){
        if(o.x6.charAt(i)!=='1') continue;
        var cy=Math.max(PT+2, Y(B[i][1])-3.5);
        svg.push('<circle cx="'+X(i).toFixed(1)+'" cy="'+cy.toFixed(1)+'" r="1.9" fill="#f97316"/>');
      }
    }
    // ── EXT < 2：K 線底部綠點（2026-12-21 Desmond）──
    if(o.x2){
      for(var i=0;i<o.x2.length && i<B.length;i++){
        if(o.x2.charAt(i)!=='1') continue;
        var cy2=Math.min(PT+PH-1, Y(B[i][2])+3.5);
        svg.push('<circle cx="'+X(i).toFixed(1)+'" cy="'+cy2.toFixed(1)+'" r="1.8" fill="#22c55e"/>');
      }
    }
    // ── NHBP 藍點（成交量下面一行）──
    if(o.nb){
      for(var i=0;i<o.nb.length && i<B.length;i++){
        if(o.nb.charAt(i)!=='1') continue;
        svg.push('<circle cx="'+X(i).toFixed(1)+'" cy="'+dotY+'" r="1.6" fill="#3b82f6"/>');
      }
    }
    var COLS=['#f97316','#3b82f6'];
    es.forEach(function(e,k){
      var d='', started=false;
      e.forEach(function(v,i){
        if(v===null) return;
        d+=(started?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1)+' ';
        started=true;
      });
      if(d) svg.push('<path d="'+d+'" fill="none" stroke="'+COLS[k]+'" stroke-width="1.05" opacity="'+(k===1?0.95:0.75)+'"/>');
    });
    // 右邊價位（高／中／低）
    [[hi,''], [ (hi+lo)/2,''], [lo,'']].forEach(function(p){
      svg.push('<text x="'+(W-PR+3)+'" y="'+(Y(p[0])+3).toFixed(1)+'" font-size="8" fill="currentColor" opacity="0.45">'+(p[0]<10?p[0].toFixed(2):p[0].toFixed(1))+'</text>');
    });
    svg.push('</svg>');
    var chg=o.chg===null||o.chg===undefined?'—':((o.chg>0?'+':'')+o.chg.toFixed(1)+'%');
    var cls=(o.chg>0)?'wl-up':(o.chg<0?'wl-dn':'');
    var n=function(v,d){return (v===null||v===undefined)?'—':Number(v).toFixed(d)};
    var gname=['A+','A','B','C'][g]||'';
      var badge=(g<=1)?('<span class="wl-grade wl-g'+g+'">'+gname+'</span>'):'';
      var extv=n(o.ax,2);
      var extcls=(o.ax!==null&&o.ax!==undefined&&o.ax>4)?'wl-hot':'wl-ok';
      return '<div class="wl-card'+(g===0?' aplus':'')+'" data-tk="'+tk+'">'
      +'<div class="wl-h"><a class="wl-tk" href="https://www.tradingview.com/chart/?symbol='+tk+'" target="_blank" rel="noopener">'+tk+'</a>'
      +badge
      +(function(){
         var MAP={'HVE Watchlist':'HVE','High Tight Flag':'HTF','EMA21 Pullback':'EMA X',
           'EMA8 Pullback':'W-EMA8','52w High Breakout':'BO','Base Builder':'BASE',
           'TSF Tightness':'TIGHT','Launchpad':'LP','Launchpad Reclaim':'LP-R',
           'Launchpad Shakeout':'WP','Daily Gappers':'GAP'};
         var tg=(o.tags||[]).map(function(t){return MAP[t];}).filter(Boolean).slice(0,2);
         var h='';
         tg.forEach(function(x){h+='<span class="wl-stg">'+x+'</span>';});
         if((o.tags||[]).length){h+='<span class="wl-stg" title="疊加優勢數量">EDGE '+(o.tags||[]).length+'</span>';}
         return h;
       })()+'</div>'
      +'<div class="wl-sub">'+(o.s||'')+(o.i?(' · '+o.i):'')+'</div>'
      +'<div class="wl-f wl-fw"><span>RS <b>'+n(o.rs,0)+'</b></span>'
      +'<span>EXT <b>'+extv+'</b></span>'
      +'<span>TIGHT '+n(o.tg,0)+'</span><span>距52高 '+n(o.d52,1)+'%</span></div>'
      +'<div class="wl-num">收 '+n(o.c,2)+' <span class="'+cls+'">('+chg+')</span> · ATR% '+n(o.atr,1)+'</div>'
      +svg.join('')
      +'</div>';
  }
})();
"""


def build():
    body = [
        f"<style>{CSS}</style>",
        '<div class="card" id="wlRoot">',
        '<div class="wl-top"><h2>STOCK WALL</h2>'
        '<span class="wl-meta" id="wlMeta">載入中…</span>'
        '<span class="wl-legend">EXT ≤4 綠＝未過熱（綠唔等於好，負數＝跌穿 50MA）／'
        '&gt;4 紅＝過熱</span>'
        '<a class="wl-back" href="screener.html">← 返 Scan</a></div>',
        '<div class="wl-presets" id="wlP"></div>',
        '<div class="wl-pos" id="wlPos"></div>',
        '<div class="wl-grid" id="wlGrid"></div>',
        '</div>',
        f"<script>{JS}</script>",
    ]
    return ("Charts", "".join(body))
