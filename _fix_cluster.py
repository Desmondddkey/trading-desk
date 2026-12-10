import io
import py_compile

p = 'leaders_map_panel2.py'
s = io.open(p, encoding='utf-8').read()

start = s.index('def _cluster(d):')
end = s.index('def html_block():')
new = '''def _cluster(d):
    """按主題分組（同 DeepVue「Where they cluster」）：主題名 / set-up 數 / 進度條 / 成員代號＋RS。"""
    groups = {}
    for q in d["pts"]:
        th = q.get("theme") or q.get("sec") or "其他"
        groups.setdefault(th, []).append(q)
    rows = sorted(groups.items(), key=lambda kv: (-sum(1 for q in kv[1] if _z(q) == "action"), -len(kv[1])))
    mx = max([len(v) for _, v in rows] or [1])
    out = []
    for th, qs in rows[:12]:
        n = len(qs)
        a = sum(1 for q in qs if _z(q) == "action")
        qs_sorted = sorted(qs, key=lambda q: -(q["rs"] or 0))
        chips = "".join(
            f'<span class="lm-tk" style="color:{COL[_z(q)]};opacity:{1 if _z(q)=="action" else .62}">'
            f'{html.escape(q["t"])}<i>{int(q["rs"]) if q["rs"] is not None else "—"}</i></span>'
            for q in qs_sorted[:10])
        out.append(
            f'<div class="lm-th"><div class="lm-tt"><span>{html.escape(th)}</span><b>{a}/{n}</b></div>'
            f'<div class="lm-tb"><i style="width:{a/mx*100:.1f}%"></i><u style="width:{(n-a)/mx*100:.1f}%"></u></div>'
            f'<div class="lm-tks">{chips}</div></div>')
    return "".join(out)


'''
s = s[:start] + new + s[end:]

# CSS：加主題行樣式，右欄闊少少
s = s.replace('.lm2-right{{flex:0 0 172px}}', '.lm2-right{{flex:0 0 214px}}', 1)
s = s.replace(""".lm-cr{{display:block;margin:0 0 5px;font-size:8.5px;line-height:1.25}}""",
""".lm-th{{margin:0 0 7px}}
.lm-tt{{display:flex;justify-content:space-between;font-size:8.6px;color:#c3cfdd}}
.lm-tt b{{color:#7c8ba1;font-weight:600;font-variant-numeric:tabular-nums}}
.lm-tb{{display:flex;height:3px;border-radius:2px;overflow:hidden;background:#141c27;margin:2px 0 3px}}
.lm-tb i{{background:#22c55e;display:block}}
.lm-tb u{{background:#22303f;display:block}}
.lm-tks{{display:flex;flex-wrap:wrap;gap:0 6px;font-size:7.2px;letter-spacing:.02em;line-height:1.3}}
.lm-tks .lm-tk i{{font-style:normal;opacity:.75;margin-left:2px;font-size:6.6px}}
.lm-cr{{display:block;margin:0 0 5px;font-size:8.5px;line-height:1.25}}""", 1)
io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)

import importlib
import leaders_map_panel2 as lp
importlib.reload(lp)
h = lp.html_block()
print('themes rows:', h.count('class="lm-th"'), '| ticker chips:', h.count('lm-tk"'), '| kb', len(h) // 1024)
