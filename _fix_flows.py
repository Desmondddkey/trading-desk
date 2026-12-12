import io
import py_compile

p = 'flows.py'
s = io.open(p, encoding='utf-8').read()

s = s.replace('MAX_NAMES = 45\nMAX_EXPIRIES = 2\nMIN_PREM = 250_000',
              'MAX_NAMES = 55\nMAX_EXPIRIES = 3\nMIN_PREM = 250_000\nMIN_ROW = 25_000')

# 逐隻股票掃描：加 retry、記錄錯誤（唔再靜靜吞）
old_scan = s[s.index('def _scan(t):'):s.index('def _prev_days():')]
new_scan = '''def _scan(t):
    """回傳單一股票嘅合約層紀錄；失敗會回傳 (t, 錯誤) 供上層統計。"""
    import yfinance as yf
    exps, spot = [], None
    for attempt in range(2):
        try:
            tk = yf.Ticker(t)
            exps = list(tk.options or [])[:MAX_EXPIRIES]
            try:
                spot = float(tk.fast_info.get("lastPrice") or 0) or None
            except Exception:                                    # noqa: BLE001
                spot = None
            if exps:
                break
        except Exception as e:                                   # noqa: BLE001
            if attempt == 1:
                return [], f"{t}:{type(e).__name__}"
            time.sleep(1.5)
    if not exps:
        return [], f"{t}:no_options"

    out, err = [], None
    for e in exps:
        ch = None
        for attempt in range(2):
            try:
                ch = yf.Ticker(t).option_chain(e)
                break
            except Exception as ex:                              # noqa: BLE001
                err = f"{t}:{type(ex).__name__}"
                time.sleep(1.2)
        if ch is None:
            continue
        dte = (time.mktime(time.strptime(e, "%Y-%m-%d")) - time.time()) / 86400
        for kind, df in (("call", ch.calls), ("put", ch.puts)):
            if df is None or df.empty:
                continue
            for _, r in df.iterrows():
                vol = float(r.get("volume") or 0)
                if vol <= 0:
                    continue
                px = float(r.get("lastPrice") or 0)
                prem = px * vol * 100
                if prem < MIN_ROW:
                    continue
                bid, ask = float(r.get("bid") or 0), float(r.get("ask") or 0)
                agg = ((px - bid) / (ask - bid)) if ask > bid > 0 else None
                out.append({"t": t, "kind": kind, "exp": e, "dte": round(dte),
                            "strike": float(r.get("strike") or 0), "vol": int(vol),
                            "prem": round(prem), "agg": agg,
                            "spot": spot, "oi": int(float(r.get("openInterest") or 0))})
    return out, err


'''
s = s.replace(old_scan, new_scan, 1)

s = s.replace('''    rows = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for part in ex.map(_scan, names):
            rows.extend(part)''',
'''    rows, errs = [], []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for part, err in ex.map(_scan, names):
            rows.extend(part)
            if err:
                errs.append(err)''')

s = s.replace('''    print(f"✓ flows：{out['as_of']}''',
'''    if errs:
        print(f"⚠ 抓唔到（{len(errs)}）：" + ", ".join(errs[:8]), file=__import__("sys").stderr)
    print(f"✓ flows：{out['as_of']}''')

io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('patched', len(s))
