import io
import py_compile

p = 'flows.py'
s = io.open(p, encoding='utf-8').read()

helper = '''def _num(x, d=0.0):
    """NaN / None 一律當 0（pandas 會回 NaN）。"""
    try:
        v = float(x)
    except Exception:                                            # noqa: BLE001
        return d
    return d if v != v else v


'''
if 'def _num(' not in s:
    s = s.replace('def _scan(t):', helper + 'def _scan(t):', 1)

s = s.replace('''                vol = float(r.get("volume") or 0)
                if vol <= 0:
                    continue
                px = float(r.get("lastPrice") or 0)''',
'''                vol = _num(r.get("volume"))
                if vol <= 0:
                    continue
                px = _num(r.get("lastPrice"))''')
s = s.replace('''                bid, ask = float(r.get("bid") or 0), float(r.get("ask") or 0)''',
'''                bid, ask = _num(r.get("bid")), _num(r.get("ask"))''')
s = s.replace('''                            "strike": float(r.get("strike") or 0), "vol": int(vol),
                            "prem": round(prem), "agg": agg,
                            "spot": spot, "oi": int(float(r.get("openInterest") or 0))})''',
'''                            "strike": _num(r.get("strike")), "vol": int(vol),
                            "prem": round(prem), "agg": agg,
                            "spot": spot, "oi": int(_num(r.get("openInterest")))})''')
s = s.replace('''                spot = float(tk.fast_info.get("lastPrice") or 0) or None''',
'''                spot = _num(tk.fast_info.get("lastPrice")) or None''')

io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('nan-safe', s.count('_num('))
