import io
import py_compile

p = 'flows.py'
s = io.open(p, encoding='utf-8').read()

old = '''    for t, a in agg.items():
        a["clusters"] = sum(1 for r in rows if r["t"] == t and r["prem"] >= MIN_PREM)
        a["whale"] = sum(1 for r in rows if r["t"] == t and r["prem"] >= WHALE)'''
new = '''    # 集群 = 同 (類型, 到期, 行使價) 合計 premium；whale = 同組 ≥$1M
    grp = {}
    for r in rows:
        k = (r["t"], r["kind"], r["exp"], r["strike"])
        grp[k] = grp.get(k, 0) + r["prem"]
    for t, a in agg.items():
        gs = [v for k, v in grp.items() if k[0] == t]
        a["clusters"] = sum(1 for v in gs if v >= MIN_PREM)
        a["whale"] = sum(1 for v in gs if v >= WHALE)'''
assert old in s
s = s.replace(old, new, 1)

# 只保留最有代表性嘅合約（最大 premium 群組），避免重複計算
io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('cluster logic fixed')
