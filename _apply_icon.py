import io
import os
import py_compile
import shutil

p = 'build_site.py'
src = io.open(p, encoding='utf-8').read()
icon_js = io.open('_icon_js.txt', encoding='utf-8').read()

assert 'DESK_THEME_JS = """' in src
out = src
if 'THEME_ICON_JS' not in out:
    out = out.replace('DESK_THEME_JS = """', icon_js + 'DESK_THEME_JS = """', 1)
    out = out.replace("f'<script>{DESK_THEME_JS}</script>'",
                      "f'<script>{THEME_ICON_JS}</script><script>{DESK_THEME_JS}</script>'", 1)
    out = out.replace('<script>{THEME_LANG_JS}</script>',
                      '<script>{THEME_ICON_JS}</script><script>{THEME_LANG_JS}</script>', 1)

assert out.count('THEME_ICON_JS') == 3, out.count('THEME_ICON_JS')
assert len(out) > len(src), 'no growth'

shutil.copyfile(p, p + '.bak2')
io.open(p + '.new', 'w', encoding='utf-8').write(out)
os.replace(p + '.new', p)
py_compile.compile(p, doraise=True)
print('done — chars', len(io.open(p, encoding='utf-8').read()))
