import io
import py_compile

p = 'screener_page.py'
s = io.open(p, encoding='utf-8').read()

# 1) top-2% 門檻嵌入 + NELL preset
if 'SCR_TOP2' not in s:
    s = s.replace("""        _meta = {}""",
"""        def _p98(key):
            vals = sorted(v for v in ((_r.get("perf") or {}).get(key) for _r in rows)
                          if isinstance(v, (int, float)))
            return round(vals[int(len(vals) * 0.98)], 1) if len(vals) > 20 else None
        body.append('<script>window.SCR_TOP2=' + json.dumps(
            {"m1": _p98("1m"), "m3": _p98("3m"), "m6": _p98("6m")}) + ';</script>')
        _meta = {}""", 1)

if "NELL 非延伸領導" not in s:
    s = s.replace("""    'All':       {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:''},""",
"""    'All':       {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:''},
    'NELL 非延伸領導': {fRs:'',fAtrx:'4',fTight:'',fD52:'',fDvol:'30',fTag:'',top2:1},""", 1)
    s = s.replace('    presets = ["All",', '    presets = ["All", "NELL 非延伸領導",', 1)

# 2) row dataset：m1/m3/m6
if 'data-m1=' not in s:
    s = s.replace("""            f' data-dvol=\"{_blank(r.get("dvol_m"))}\" data-tags=\"{tags_txt}\"'""",
"""            f' data-dvol=\"{_blank(r.get("dvol_m"))}\" data-tags=\"{tags_txt}\"'
            f' data-m1=\"{_blank((r.get("perf") or {}).get("1m"))}\"'
            f' data-m3=\"{_blank((r.get("perf") or {}).get("3m"))}\"'
            f' data-m6=\"{_blank((r.get("perf") or {}).get("6m"))}\"'""", 1)

# 3) JS：top2On 變數 + 過濾條件
if 'top2On' not in s:
    s = s.replace("var WS=window.WS||{}, wsOn=false;",
                  "var WS=window.WS||{}, wsOn=false, top2On=false;", 1)
    s = s.replace("""      if(ok && wsOn && !WS[d.t]) ok=false;""",
"""      if(ok && wsOn && !WS[d.t]) ok=false;
      if(ok && top2On){
        var T=window.SCR_TOP2||{};
        var m1=parseFloat(d.m1), m3=parseFloat(d.m3), m6=parseFloat(d.m6);
        if(T.m1!=null && (isNaN(m1)||m1<T.m1)) ok=false;
        if(ok && T.m3!=null && (isNaN(m3)||m3<T.m3)) ok=false;
        if(ok && T.m6!=null && (isNaN(m6)||m6<T.m6)) ok=false;
      }""", 1)

# 4) preset 點擊要設 top2On
if 'top2On = !!p.top2;' not in s:
    s = s.replace("""      wsOn = !!p.ws;                     // 單選：只有 Weekly Scan 會開""",
"""      wsOn = !!p.ws;                     // 單選：只有 Weekly Scan 會開
      top2On = !!p.top2;                 // 單選：NELL 用 top-2% 三重過濾""", 1)

io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('NELL wired:', all(k in s for k in ('SCR_TOP2', 'top2On', 'data-m1=')), len(s))
