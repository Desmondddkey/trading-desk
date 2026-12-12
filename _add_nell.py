import io
import py_compile

p = 'screener_page.py'
s = io.open(p, encoding='utf-8').read()

# ── 1) 計算 top-2% 門檻（NELL 用），嵌入頁面 ──
if 'SCR_TOP2' not in s:
    s = s.replace("""        _meta = {}""",
"""        def _p98(key):
            vals = sorted(v for v in ((_r.get("perf") or {}).get(key) for _r in rows) if isinstance(v, (int, float)))
            return round(vals[int(len(vals) * 0.98)], 1) if len(vals) > 20 else None
        body.append('<script>window.SCR_TOP2=' + json.dumps(
            {"m1": _p98("1m"), "m3": _p98("3m"), "m6": _p98("6m")}) + ';</script>')
        _meta = {}""", 1)

# ── 2) NELL preset（照 NEL 公開方法：$30M ADV、top 2% 1M/3M/6M、非延伸 ≤4）──
s = s.replace('''    'All':       {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:''},''',
'''    'All':       {fRs:'',fAtrx:'',fTight:'',fD52:'',fDvol:'',fTag:''},
    'NELL 非延伸領導': {fRs:'',fAtrx:'4',fTight:'',fD52:'',fDvol:'30',fTag:'',top2:1},''', 1)

# ── 3) apply()：支援 top2（1M/3M/6M 同時喺池內前 2%）──
s = s.replace("""      wsOn = !!p.ws;""",
"""      wsOn = !!p.ws;
      top2On = !!p.top2;""", 1)

io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('NELL preset added', len(s))
