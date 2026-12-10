import io
import py_compile

p = 'build_site.py'
s = io.open(p, encoding='utf-8').read()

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
  document.addEventListener('click', function(){ setTimeout(sync, 30); }, true);
})();
"""

'''

if 'THEME_ICON_JS' not in s:
    s = s.replace('DESK_THEME_JS = """', icon_js + 'DESK_THEME_JS = """', 1)
    s = s.replace("f'<script>{DESK_THEME_JS}</script>'",
                  "f'<script>{THEME_ICON_JS}</script><script>{DESK_THEME_JS}</script>'", 1)
    s = s.replace('<script>{THEME_LANG_JS}</script>',
                  '<script>{THEME_ICON_JS}</script><script>{THEME_LANG_JS}</script>', 1)

io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)
print('icon js refs:', s.count('THEME_ICON_JS'))
