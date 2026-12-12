import io
import py_compile

p = 'screener_page.py'
s = io.open(p, encoding='utf-8').read()

# ── A. Python：embed 百分位 + Top D 名單 ──
old_embed = """        def _p98(key):
            vals = sorted(v for v in ((_r.get("perf") or {}).get(key) for _r in rows)
                          if isinstance(v, (int, float)))
            return round(vals[int(len(vals) * 0.98)], 1) if len(vals) > 20 else None
        body.append('<script>window.SCR_TOP2=' + json.dumps(
            {"m1": _p98("1m"), "m3": _p98("3m"), "m6": _p98("6m")}) + ';</script>')"""
new_embed = """        def _ranks(key):
            pairs = sorted(((v, _r.get("t")) for _r in rows
                            for v in [(_r.get("perf") or {}).get(key)] if isinstance(v, (int, float))))
            n = len(pairs)
            return {t: round(100.0 * (idx + 1) / n) for idx, (v, t) in enumerate(pairs)}
        _r1, _r3, _r6, _r1y = _ranks("1m"), _ranks("3m"), _ranks("6m"), _ranks("1y")
        _pct = {t: [_r1.get(t, 0), _r3.get(t, 0), _r6.get(t, 0), _r1y.get(t, 0)] for t in _r1}
        body.append('<script>window.SCR_PCT=' + json.dumps(_pct) + ';</script>')
        try:
            _td = json.load(io.open(os.path.join(HERE, "data", "topd.json"), encoding="utf-8"))
            _td = {t: v for t, v in _td.items() if v.get("ok")}
            _td = dict(sorted(_td.items(), key=lambda kv: -kv[1].get("p20", 0))[:25])
        except Exception:                                      # noqa: BLE001
            _td = {}
        body.append('<script>window.SCR_TOPD=' + json.dumps(_td) + ';</script>')"""
assert old_embed in s
s = s.replace(old_embed, new_embed, 1)

# ── B. JS 狀態 + 三個新掃描 ──
s = s.replace("var WS=window.WS||{}, wsOn=false, top2On=false;",
              "var WS=window.WS||{}, wsOn=false, top2On=false, nelOn=false, osbOn=false, topdOn=false;", 1)

old_cond = """      if(ok && top2On){
        var T=window.SCR_TOP2||{};
        var m1=parseFloat(d.m1), m3=parseFloat(d.m3), m6=parseFloat(d.m6);
        if(T.m1!=null && (isNaN(m1)||m1<T.m1)) ok=false;
        if(ok && T.m3!=null && (isNaN(m3)||m3<T.m3)) ok=false;
        if(ok && T.m6!=null && (isNaN(m6)||m6<T.m6)) ok=false;
      }"""
new_cond = """      if(ok && (nelOn||osbOn)){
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
      if(ok && topdOn){ if(!(window.SCR_TOPD||{})[d.t]) ok=false; }"""
assert old_cond in s
s = s.replace(old_cond, new_cond, 1)

# ── C. PRESETS 加三個掃描 + 各自不設欄位（旗標）──
s = s.replace("""    'NELL 非延伸領導': {fRs:'',fAtrx:'4',fTight:'',fD52:'',fDvol:'30',fTag:'',top2:1},""",
"""    'NELL · Non-extended Liquid Leaders': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'',nel:1},
    'OSB · Oversold Bounce': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'',osb:1},
    'Top D': {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:'',topd:1},""", 1)

# ── D. chips 頂行 ──
s = s.replace("""    pbtn = (_b("All", True) + _b("NELL 非延伸領導") + _b("Weekly Scan")""",
"""    pbtn = (_b("All", True) + _b("NELL · Non-extended Liquid Leaders") + _b("OSB · Oversold Bounce") + _b("Top D") + _b("Weekly Scan")""", 1)

# ── E. 點擊時設定旗標 + methodology 文字 ──
s = s.replace("""      top2On = !!p.top2;                 // 單選：NELL 用 top-2% 三重過濾""",
"""      top2On = !!p.top2;
      nelOn = !!p.nel; osbOn = !!p.osb; topdOn = !!p.topd;
      var mo=document.getElementById('scrMethodo');
      if(mo){ var MT=METHOD[mapName(b.dataset.p)]; mo.textContent = MT?('Methodology: '+MT):''; mo.hidden=!MT; }""", 1)

# ── F. METHODOLOGY 字典 + chips 下方容器 ──
s = s.replace("""  var WS=window.WS||{}, wsOn=false""",
"""  var METHOD={
    'NELL': '$30M average dollar volume and 350K average shares. Top 2% in 1M, 3M and 6M performance, combined without duplicates (union of the three lists, not the overlap).',
    'OSB': '$30M average dollar volume and 350K average shares. Top 10% in trailing 1Y performance, then the weakest 25% over 3M.',
    'Top D': 'Independent liquid universe; at least one 30% advance over 20 sessions in the past year. Ranked by power, smoothness, 10/20-day respect and upside participation versus RSP. Defaults: $250M average dollar volume, 1M shares and 5% ADR. Must beat RSP in at least 60% of positive RSP weeks, with at least 12 observations. Highest-ranked 25 matching stocks only.'
  };
  function mapName(p){ return p.indexOf('NELL')===0?'NELL':(p.indexOf('OSB')===0?'OSB':(p==='Top D'?'Top D':'')); }
  var WS=window.WS||{}, wsOn=false""", 1)

io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('scans + methodology wired', len(s))
