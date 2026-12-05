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

  // ── 迷你 K 線 + 成交量 + 10/21 EMA（2026-12-04：移除進場線，改畫 EMA）──
  function candles(bars) {
    if (!bars || !bars.length) return '';
    var W = 148, H = 80, pad = 2;
    var volTop = 49, volH = 11, pTop = 2, pBot = 44;
    var nhTop = 64, nhH = 12;

    var hi = -Infinity, lo = Infinity, maxV = 0;
    for (var k = 0; k < bars.length; k++) {
      if (bars[k][1] > hi) hi = bars[k][1];
      if (bars[k][2] < lo) lo = bars[k][2];
      if (bars[k][4] > maxV) maxV = bars[k][4];
    }
    var rg = (hi - lo) || 1;
    var plotW = W - 2 * pad;
    var y = function (v) { return pTop + (pBot - pTop) * (1 - (v - lo) / rg); };
    var n = bars.length, bw = plotW / n;
    var bd = Math.max(1.4, bw * 0.62);
    var out = '';

    // EMA 先畫（喺 K 線下面），超出圖框會自動被 SVG 裁走
    function ema(idx, col) {
      var pts = '';
      for (var i = 0; i < n; i++) {
        var v = bars[i][idx];
        if (v === null || v === undefined) continue;
        pts += (pad + bw * (i + 0.5)) + ',' + y(v).toFixed(1) + ' ';
      }
      return pts ? "<polyline fill='none' stroke='" + col + "' stroke-width='1.1' " +
                    "stroke-linejoin='round' points='" + pts + "'/>" : '';
    }
    out += ema(6, '#a78bfa');   // 21EMA
    out += ema(5, '#f5c542');   // 10EMA

    for (var i2 = 0; i2 < n; i2++) {
      var b = bars[i2];
      var cx = pad + bw * (i2 + 0.5);
      var col = (b[3] >= b[0]) ? '#3b82f6' : '#ec4899';
      out += "<line x1='" + cx + "' x2='" + cx + "' y1='" + y(b[1]) + "' y2='" + y(b[2]) +
             "' stroke='" + col + "' stroke-width='1'/>";
      var top = y(Math.max(b[0], b[3])), bot = y(Math.min(b[0], b[3]));
      out += "<rect x='" + (cx - bd / 2) + "' y='" + top + "' width='" + bd +
             "' height='" + Math.max(1, bot - top) + "' fill='" + col + "'/>";
      if (maxV > 0 && b[4] > 0) {
        var vh = Math.max(0.6, (b[4] / maxV) * volH);
        out += "<rect x='" + (cx - bd / 2) + "' y='" + (volTop + volH - vh) + "' width='" + bd +
               "' height='" + vh + "' fill='" + col + "' fill-opacity='.45'/>";
      }
      // NHBP（new high before price）：RS 線創 20 日新高但價格未創 → 藍點
      if (b[7] === 1) {
        out += "<circle cx='" + cx + "' cy='" + (nhTop + nhH / 2) + "' r='1.9' " +
               "fill='#3b82f6'/>";
      }
    }
    return "<svg class='thc-svg' viewBox='0 0 " + W + " " + H +
           "' preserveAspectRatio='none'>" + out + '</svg>';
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
      var rsCol = (typeof r.rs === 'number' && r.rs >= 70) ? '#3ddc97' : '#3b82f6';
      h += '<a class="thc-card" target="_blank" rel="noopener" ' +
           'href="https://www.tradingview.com/chart/?symbol=' + r.t + '">' +
           '<div class="thc-top"><b class="thc-tk">' + r.t + '</b>' +
           (r.L ? '<span class="thc-star" title="True Leader：RS 最高且 ≥85">★</span>' : '') +
           '<span class="thc-rs" style="color:' + rsCol + '">' + rs + '</span></div>' +
           candles(r.c) +
           '<div class="thc-px">1M <span style="color:' + c + '">' + pct(r.m) +
           '</span>　1W ' + pct(r.w) + '</div>' +
           '<div class="thc-px2">EXT <span style="color:' + xc + '">' + xv + '</span></div>' +
           '<div class="thc-px2">52高 ' + pct(r.d) + '</div></a>';
    });
    h += '</div><p class="nxt-note">RS 0-99（同 Stock Screener 同一把尺）；' +
         (anyChart ? 'K 線 = 最近 30 個交易日（只有 RS 頭 10 隻有）；藍點 = NHBP（RS 線新高、價格未新高）。' : '') +
         '52高 = 距 52 週高 %；EXT = 距 50MA 幾多個 ATR，> 4 標黃（過熱）。' +
         '黃線 = 10EMA、紫線 = 21EMA（Qullamaggie：貼 10/21EMA 嘅回調最好做）。' +
         '★ = 該組 True Leader（RS 最高且 ≥85；唔夠 85 唔標，因為矮仔裏面最高唔算領導股）。撳卡片開 TradingView。</p>';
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

// 行業分佈：Top 5 / 全部（預設 Top 5，server 端已收起 rank>5）
document.addEventListener('click', function (e) {
  var b = e.target.closest ? e.target.closest('.thi-b') : null;
  if (!b) return;
  e.preventDefault(); e.stopPropagation();
  var n = parseInt(b.getAttribute('data-n'), 10) || 0;
  var seg = b.parentElement;
  Array.prototype.forEach.call(seg.querySelectorAll('.thi-b'), function (x) {
    x.classList.toggle('on', x === b);
  });
  Array.prototype.forEach.call(document.querySelectorAll('.thi-row'), function (r) {
    var k = parseInt(r.getAttribute('data-rank'), 10) || 0;
    r.style.display = (n > 0 && k > n) ? 'none' : '';
  });
});
