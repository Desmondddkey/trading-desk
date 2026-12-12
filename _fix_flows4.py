import io
import py_compile

p = 'flows.py'
s = io.open(p, encoding='utf-8').read()

old = '''    grp = {}
    for r in rows:
        k = (r["t"], r["kind"], r["exp"], r["strike"])
        grp[k] = grp.get(k, 0) + r["prem"]
    for t, a in agg.items():
        gs = [v for k, v in grp.items() if k[0] == t]
        a["clusters"] = sum(1 for v in gs if v >= MIN_PREM)
        a["whale"] = sum(1 for v in gs if v >= WHALE)'''

new = '''    # 集群 = 同 (方向, 到期) 嘅合計 premium（一個到期日 = 一個集群）；whale = 單一合約日 premium ≥ $1M
    grp = {}
    for r in rows:
        k = (r["t"], r["kind"], r["exp"])
        grp[k] = grp.get(k, 0) + r["prem"]
    for t, a in agg.items():
        gs = [v for k, v in grp.items() if k[0] == t]
        a["clusters"] = sum(1 for v in gs if v >= MIN_PREM)
        a["whale"] = sum(1 for r in rows if r["t"] == t and r["prem"] >= WHALE)'''

assert old in s
s = s.replace(old, new, 1)
io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('cluster redefined')
