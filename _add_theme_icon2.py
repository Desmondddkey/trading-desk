import io
import os
import py_compile
import shutil

p = 'build_site.py'
src = io.open(p, encoding='utf-8').read()
assert 'DESK_THEME_JS = """' in src, 'anchor missing'

icon_js = '''THEME_ICON_JS = """
(function(){
  var SUN = String.fromCodePoint(0x2600, 0xFE0F), MOON = String.fromCodePoint(0x1F319);
  function sync(){
    var light = document.documentElement.getAttribute('data-theme') === 'light';
    var b = document.getElementById('themebtn2');
    if (b) b.textContent = light ? SUN : MOON;
  }
  function flip(){
    var cur = document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark';
    var nxt = cur === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', nxt);
    try { localStorage.setItem('desk-theme', JSON.stringify(nxt)); } catch(e) {}
    sync();
  }
  function boot(){
    var b = document.getElementById('themebtn2');
    if (b) b.addEventListener('click', function(e){ e.preventDefault(); e.stopPropagation(); flip(); });
    sync();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
"""

'''

out = src
if 'THEME_ICON_JS' not in out:
    out = out.replace('DESK_THEME_JS = """', icon_js + 'DESK_THEME_JS = """', 1)
    out = out.replace("f'<script>{DESK_THEME_JS}</script>'",
                      "f'<script>{THEME_ICON_JS}</script><script>{DESK_THEME_JS}</script>'", 1)
    out = out.replace('<script>{THEME_LANG_JS}</script>',
                      '<script>{THEME_ICON_JS}</script><script>{THEME_LANG_JS}</script>', 1)

assert len(out) > 150000, f'suspicious size {len(out)}'
shutil.copyfile(p, p + '.bak')
tmp = p + '.new'
io.open(tmp, 'w', encoding='utf-8').write(out)
os.replace(tmp, p)
py_compile.compile(p, doraise=True)
final = io.open(p, encoding='utf-8').read()
print('size', len(final), '| icon refs', final.count('THEME_ICON_JS'))
