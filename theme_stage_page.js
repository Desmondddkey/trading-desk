// theme_stage_page.js — 主題面板嘅互動（期間切換 + 撳主題睇最強個股）
// ★ 獨立檔案，唔再用 Python f-string 砌 JS：嵌套引號曾經令輸出變成
//   `+" stroke="'` 而 SyntaxError，整段 script 死咗但畫面照樣 render（靜靜壞）。
//   tests/test_theme_render.py 會跑 `node --check` 守住語法。
(function () {
  var w = document.getElementById('thp-wrap');
  if (!w) return;

  // ── 期間切換 ──
  w.querySelectorAll('.thp-pill').forEach(function (b) {
    b.addEventListener('click', function (e) {
      e.preventDefault();
      var p = b.getAttribute('data-p');
      w.querySelectorAll('.thp-pill').forEach(function (x) {
        x.classList.toggle('on', x === b);
      });
      w.querySelectorAll('.thp-list').forEach(function (x) {
        x.classList.toggle('on', x.getAttribute('data-p') === p);
      });
      window.scrollTo(0, 0);
    });
  });

  var el = document.getElementById('thp-data');
  var D = {};
  try { D = JSON.parse((el && el.textContent) || '{}'); } catch (_e) { D = {}; }
  // 兩格詳情：主題 → 圖下面；行業 → 行業列表下面（唔會撳完跳去好遠）
  function boxFor(name) {
    return document.getElementById(name.indexOf('IND:') === 0 ? 'thi-detail' : 'thp-detail');
  }

  // ── 迷你 K 線（每張卡 20 根）──
  function candles(bars) {
    if (!bars || !bars.length) return '';
    var W = 148, H = 64, pd = 2;
    var hi = -Infinity, lo = Infinity;
    for (var k = 0; k < bars.length; k++) {
      if (bars[k][1] > hi) hi = bars[k][1];
      if (bars[k][2] < lo) lo = bars[k][2];
    }
    var rg = (hi - lo) || 1;
    var n = bars.length;
    var bw = (W - 2 * pd) / n;
    var bd = Math.max(1.6, bw * 0.62);
    var y = function (v) { return pd + (H - 2 * pd) * (1 - (v - lo) / rg); };
    var s = '';
    for (var i = 0; i < n; i++) {
      var b = bars[i];
      var cx = pd + bw * (i + 0.5);
      var col = (b[3] >= b[0]) ? '#3b82f6' : '#ec4899';
      s += "<line x1='" + cx + "' x2='" + cx + "' y1='" + y(b[1]) + "' y2='" + y(b[2]) +
           "' stroke='" + col + "' stroke-width='1'/>";
      var top = y(Math.max(b[0], b[3]));
      var bot = y(Math.min(b[0], b[3]));
      s += "<rect x='" + (cx - bd / 2) + "' y='" + top + "' width='" + bd +
           "' height='" + Math.max(1, bot - top) + "' fill='" + col + "'/>";
    }
    return "<svg class='thc-svg' viewBox='0 0 " + W + " " + H +
           "' preserveAspectRatio='none'>" + s + '</svg>';
  }

  function pct(v) {
    if (v === null || v === undefined) return '—';
    return (v > 0 ? '+' : '') + v.toFixed(1) + '%';
  }

  // ── 撳主題 → 卡片 ──
  function pick(name) {
    var box = boxFor(name);
    if (!box) return;
    var rows = D[name] || [];
    if (!rows.length) { box.style.display = 'none'; return; }
    var label = (name.indexOf('IND:') === 0) ? name.slice(4) : name;
    var anyChart = false;
    for (var z = 0; z < rows.length; z++) { if (rows[z].c && rows[z].c.length) { anyChart = true; break; } }
    var h = '<h3>' + label + ' · 最強個股（按 RS）</h3><div class="thc-grid">';
    rows.forEach(function (r) {
      var c = (r.m >= 0) ? '#3b82f6' : '#ec4899';
      var rs = (r.rs === null || r.rs === undefined) ? '—' : r.rs;
      var xv = (r.x === null || r.x === undefined) ? '—' : r.x.toFixed(1);
      var xc = (r.x !== null && r.x !== undefined && r.x > 4) ? '#f5c542' : 'inherit';
      h += '<a class="thc-card" target="_blank" rel="noopener" ' +
           'href="https://www.tradingview.com/chart/?symbol=' + r.t + '">' +
           '<div class="thc-top"><b class="thc-tk">' + r.t + '</b>' +
           '<span class="thc-rs">' + rs + '</span></div>' +
           candles(r.c) +
           '<div class="thc-px">1M <span style="color:' + c + '">' + pct(r.m) +
           '</span>　1W ' + pct(r.w) + '</div>' +
           '<div class="thc-px2">52高 ' + pct(r.d) + '　<span style="color:' + xc +
           '">ATRX ' + xv + '</span></div></a>';
    });
    h += '</div><p class="nxt-note">RS 0-99（同 Stock Screener 同一把尺）；' +
         (anyChart ? 'K 線 = 最近 16 個交易日（只有 RS 頭 10 隻有）。' : '') +
         '52高 = 距 52 週高 %；ATRX > 4 標黃（過熱）。撳卡片開 TradingView。</p>';
    box.innerHTML = h;
    box.style.display = 'block';
    if (box.scrollIntoView) box.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }

  // ★ 用事件委派：行業列表喺呢段 script 之後才 render，
  //   逐個 addEventListener 會漏掉（實測撳行業名完全冇反應）。
  var root = document.getElementById('panel-theme') || document;
  root.addEventListener('click', function (ev) {
    var el = ev.target && ev.target.closest ? ev.target.closest('[data-thm]') : null;
    if (!el || !root.contains(el)) return;
    ev.preventDefault();
    pick(el.getAttribute('data-thm'));
  });
})();
