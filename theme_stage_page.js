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

  // ── 迷你 K 線 + 成交量 + Jeff Sun 進場線（entry / stop）──
  function fmtPx(v) {
    if (v === null || v === undefined) return '';
    if (v >= 100) return String(Math.round(v));
    return v >= 10 ? v.toFixed(1) : v.toFixed(2);
  }

  function candles(bars, e, s) {
    if (!bars || !bars.length) return '';
    var W = 148, H = 66, pad = 2, gut = 26;
    var plotW = W - 2 * pad - gut;
    var volTop = 49, volH = 13, pTop = 2, pBot = 45;

    var hi = -Infinity, lo = Infinity, maxV = 0;
    for (var k = 0; k < bars.length; k++) {
      if (bars[k][1] > hi) hi = bars[k][1];
      if (bars[k][2] < lo) lo = bars[k][2];
      if (bars[k][4] > maxV) maxV = bars[k][4];
    }
    var last = bars[bars.length - 1][3];
    // 進場線只喺 pivot 唔太遠時畫：遠過 +25% 會壓扁整條 K 線
    var es = (e && s && e > 0 && s > 0 && e <= last * 1.25 && s >= last * 0.80);
    if (es) { if (e > hi) hi = e; if (s < lo) lo = s; }
    var rg = (hi - lo) || 1;
    var y = function (v) { return pTop + (pBot - pTop) * (1 - (v - lo) / rg); };
    var n = bars.length, bw = plotW / n;
    var bd = Math.max(1.4, bw * 0.62);
    var out = '';

    if (es) {
      var yE = y(e), yS = y(s);
      out += "<rect x='" + pad + "' y='" + Math.min(yE, yS) + "' width='" + plotW +
             "' height='" + Math.max(1, Math.abs(yS - yE)) +
             "' fill='#ec4899' fill-opacity='.12'/>";
      out += "<line x1='" + pad + "' x2='" + (pad + plotW) + "' y1='" + yE + "' y2='" + yE +
             "' stroke='#3b82f6' stroke-width='1'/>";
      out += "<line x1='" + pad + "' x2='" + (pad + plotW) + "' y1='" + yS + "' y2='" + yS +
             "' stroke='#ef4444' stroke-width='1' stroke-dasharray='3 2'/>";
      out += "<text x='" + (pad + plotW + 3) + "' y='" + (yE + 2.2) +
             "' font-size='7' fill='#3b82f6'>" + fmtPx(e) + "</text>";
      out += "<text x='" + (pad + plotW + 3) + "' y='" + (yS + 2.2) +
             "' font-size='7' fill='#ef4444'>" + fmtPx(s) + "</text>";
    }

    for (var i = 0; i < n; i++) {
      var b = bars[i];
      var cx = pad + bw * (i + 0.5);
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
    }
    out += "<circle cx='" + (pad + bw * (n - 0.5)) + "' cy='" + y(last) +
           "' r='2.2' fill='#3b82f6'/>";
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
           '<span class="thc-rs" style="color:' + rsCol + '">' + rs + '</span></div>' +
           candles(r.c, r.e, r.s) +
           '<div class="thc-px">1M <span style="color:' + c + '">' + pct(r.m) +
           '</span>　1W ' + pct(r.w) + '</div>' +
           '<div class="thc-px2">EXT <span style="color:' + xc + '">' + xv + '</span></div>' +
           '<div class="thc-px2">52高 ' + pct(r.d) + '</div></a>';
    });
    h += '</div><p class="nxt-note">RS 0-99（同 Stock Screener 同一把尺）；' +
         (anyChart ? 'K 線 = 最近 16 個交易日（只有 RS 頭 10 隻有）。' : '') +
         '52高 = 距 52 週高 %；EXT = 距 50MA 幾多個 ATR，> 4 標黃（過熱）。' +
         '藍線 = 入場 pivot、紅虛線 = 止蝕（pivot 距現價 >25% 就唔畫，免得壓扁 K 線）。' +
         '撳卡片開 TradingView。</p>';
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
