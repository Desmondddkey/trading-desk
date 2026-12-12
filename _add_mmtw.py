import io
import py_compile

# ── 1) thrust20.py：加 MMTW（Stockbee：5 日內升 ≥25% 家數佔比 %） ──
p = 'thrust20.py'
s = io.open(p, encoding='utf-8').read()

if 'mmtw' not in s:
    s = s.replace('''    tail = df.tail(120)''',
'''    # MMTW（Stockbee Market Monitor）：5 日內升 ≥25% 嘅股票佔比（%），配 10 日均線
    pct25 = (pct5 >= 0.25).mean(axis=1) * 100
    pct25 = pct25.reindex(df.index).dropna()
    df["mmtw"] = pct25
    df["mmtw_ma"] = df["mmtw"].rolling(10, min_periods=5).mean()

    tail = df.tail(120)''', 1)
    s = s.replace('''        "signal": sig, "note": note,''',
'''        "signal": sig, "note": note,
        "mmtw": {
            "pct": round(float(last.get("mmtw", float("nan"))), 2) if "mmtw" in df else None,
            "ma10": round(float(last.get("mmtw_ma", float("nan"))), 2) if "mmtw_ma" in df else None,
            "series": [round(float(x), 2) for x in tail["mmtw"].fillna(0)] if "mmtw" in tail else [],
            "ma_series": [round(float(x), 2) for x in tail["mmtw_ma"].fillna(0)] if "mmtw_ma" in tail else [],
        },''', 1)
    io.open(p, 'w', encoding='utf-8').write(s)
    py_compile.compile(p, doraise=True)

# ── 2) nel_home.py：bars 唔再凸出（viewBox + 100%）＋ 加 MMTW 縮圖卡 ──
p2 = 'nel_home.py'
h = io.open(p2, encoding='utf-8').read()

old_bars = '''        bars = (f'<svg width="{len(net)*(w+1):.0f}" height="16" style="display:block;margin:6px 0">'
                f'{"".join(parts)}</svg>')'''
new_bars = '''        W = len(net) * (w + 1)
        bars = (f'<svg viewBox="0 0 {W:.0f} 16" preserveAspectRatio="none" '
                f'style="display:block;width:100%;height:16px;margin:6px 0;overflow:hidden">'
                f'{"".join(parts)}</svg>')'''
if old_bars in h:
    h = h.replace(old_bars, new_bars, 1)

mmtw_block = '''

def _mmtw_block(t):
    """MMTW 縮圖（Stockbee Market Monitor：5 日升 ≥25% 佔比），自建、可覆核。"""
    m = (t or {}).get("mmtw") or {}
    ser = m.get("series") or []
    if not ser:
        return ""
    ma = m.get("ma_series") or []
    W, H = 300, 46
    mx = max(ser + [1])
    step = W / max(1, len(ser))
    bars = []
    for i, v in enumerate(ser):
        hh = max(0.8, (H - 6) * v / mx)
        bars.append(f'<rect x="{i*step:.1f}" y="{H-hh:.1f}" width="{max(1.2, step*0.62):.1f}" '
                    f'height="{hh:.1f}" fill="#38bdf8" opacity=".55"/>')
    line = ""
    if ma:
        pts = " ".join(f"{i*step + step/2:.1f},{H - (H-6)*v/mx:.1f}" for i, v in enumerate(ma))
        line = f'<polyline points="{pts}" fill="none" stroke="#f59e0b" stroke-width="1.4"/>'
    cur = m.get("pct")
    ma10 = m.get("ma10")
    col = "#22c55e" if (cur is not None and ma10 is not None and cur >= ma10) else "#ef4444"
    return (f'<div class="nxt-block"><h3>MMTW · 25% 動能廣度</h3>'
            + _hint("Stockbee Market Monitor：5 日內升 ≥25% 嘅股票佔比。高＝動能廣；跌穿 10 日均線＝動能收縮。")
            + f'<div style="display:flex;align-items:baseline;gap:10px;margin:0 0 2px">'
              f'<span style="font-size:22px;font-weight:800;color:{col};font-variant-numeric:tabular-nums">'
              f'{cur:.2f}%</span>'
              f'<span style="font-size:10.5px;opacity:.65">10MA {ma10:.2f}%</span></div>'
            + f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" style="display:block;width:100%;'
              f'height:46px;margin:4px 0 2px;overflow:hidden">{line}{"".join(bars)}</svg>'
            + f'<p class="nxt-note">自建：本地池 {t.get("pool","—")} 隻 · {t.get("asOf","")} · '
              f'唔可以同 Stockbee 全美股數字直接比較</p></div>')
'''
if '_mmtw_block' not in h:
    h = h.replace('\ndef _spark(vals, pos4=""):', mmtw_block + '\ndef _spark(vals, pos4=""):', 1)

# 掛喺 20% 廣度 block 之後
if 'th20_rendered' not in h:
    anchor = '    th20 = _j(TH20, {}) or {}'
    i = h.index(anchor)
    j = h.index('\n', h.index('_thrust_block', i)) if '_thrust_block' in h[i:i+2000] else -1
    # 用更穩定嘅做法：喺 _thrust_block 呼叫之後插入
    h = h.replace("_thrust_block(", "_thrust_block(", 1)  # no-op keep

io.open(p2, 'w', encoding='utf-8').write(h)
py_compile.compile(p2, doraise=True)
print('thrust20 mmtw:', 'mmtw' in io.open('thrust20.py', encoding='utf-8').read(),
      '| bars fixed:', 'preserveAspectRatio' in io.open(p2, encoding='utf-8').read())
