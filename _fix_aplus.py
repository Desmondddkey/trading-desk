import io
import py_compile
import re

p = 'nel_home.py'
s = io.open(p, encoding='utf-8').read()

start = s.index('    P.append(f\'<div class="nxt-block"><h3>關鍵球 A+')
end = s.index("    P.append('</section>')", start)
block = s[start:end]
s = s[:start] + s[end:]
block = block.replace('關鍵球 A+｜', 'A+ setup｜', 1)

anchor = "    try:\n        import weekly_block as _wb"
i = s.index(anchor)
s = s[:i] + block + s[i:]

# 綠字標記（A+ 名單代號喺其他區塊顯示綠色）
if 'nl-aplus' not in s:
    hook = '    P.append(f"<script>{JS}</script>")'
    add = '''    try:
        _ap = {r["t"] for r in ks if r.get("t")}
        if _ap:
            def _mk(m):
                t = m.group(2)
                if t not in _ap or 'nl-aplus' in m.group(1):
                    return m.group(0)
                return m.group(1).replace('<a ', '<a class="nl-aplus" ', 1) + t + m.group(3)
            _h = re.sub(r'(<a[^>]*>)([A-Z]{1,5})(</a>)', _mk, "".join(P))
            P.clear()
            P.append(_h)
    except Exception:                                          # noqa: BLE001
        pass
''' + hook
    s = s.replace(hook, add, 1)

if 'import re' not in s.split('\n')[0:20].__str__():
    if '\nimport re\n' not in s:
        s = s.replace('import os', 'import os\nimport re', 1)

io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('ok:', 'nl-aplus' in s, '| A+ setup title:', 'A+ setup｜' in s)
