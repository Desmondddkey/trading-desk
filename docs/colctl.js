/* colctl.js — 表格欄位自由控制（Desmond 2026-12-06）
 *
 * 「個表格可唔可以做到自由移動唔同欄？可以係最後整個+ 比我新增，
 *   按右鍵可以比我自行修改唔同欄」
 *
 * 只對 <table data-colctl="1"> 生效，其餘表零影響。
 * 功能：
 *   ① 拖拽欄頭 → 移動欄（連同所有 tbody 嘅同名格一齊搬）
 *   ② 表頭最後一個「+」→ 揀返隱藏咗嘅欄出嚟
 *   ③ 右鍵欄頭 → 改名 / 隱藏 / 移最左 / 移最右 / 還原全部
 * 狀態（次序、自訂名、隱藏）存 localStorage，跟表 data-colctl 分開儲。
 *
 * ★ 唯一實作：排序仍然由 sortable.js 負責；呢個檔只搬欄，唔碰排序邏輯。
 *   搬欄之後 sortable 用 click 時嘅即時 index（已改 sortable.js），所以唔會錯位。
 */
(function () {
  var STORE = 'colctl:';
  var tables = [];

  function keyOf(th) {
    return th.dataset.k || (th.textContent || '').replace(/[▼▲]/g, '').trim();
  }

  function load(tbl) {
    try { return JSON.parse(localStorage.getItem(STORE + (tbl.dataset.colctl || 't')) || '{}') || {}; }
    catch (e) { return {}; }
  }
  function save(tbl, st) {
    try { localStorage.setItem(STORE + (tbl.dataset.colctl || 't'), JSON.stringify(st)); } catch (e) {}
  }

  function cellsOf(tbl, idx) {
    var out = [];
    tbl.querySelectorAll('tr').forEach(function (tr) {
      if (tr.children[idx]) out.push(tr.children[idx]);
    });
    return out;
  }

  function moveCol(tbl, fromIdx, toIdx) {
    if (fromIdx === toIdx) return;
    tbl.querySelectorAll('tr').forEach(function (tr) {
      var c = tr.children[fromIdx];
      if (!c) return;
      var ref = tr.children[toIdx] || null;
      if (fromIdx < toIdx) ref = ref ? ref.nextSibling : null;
      tr.insertBefore(c, ref);
    });
  }

  function indexOfKey(tbl, k) {
    var ths = [].slice.call(tbl.tHead.rows[0].children);
    for (var i = 0; i < ths.length; i++) if (keyOf(ths[i]) === k) return i;
    return -1;
  }

  function ensureAddBtn(tbl) {
    var row = tbl.tHead.rows[0];
    if (row.querySelector('.coladd')) return;
    var th = document.createElement('th');
    th.className = 'coladd';
    th.setAttribute('data-no-sort', '1');
    th.textContent = '+';
    th.title = '新增／還原欄位';
    row.appendChild(th);
  }

  function menu(x, y, items) {
    var old = document.querySelector('.colmenu');
    if (old) old.remove();
    var d = document.createElement('div');
    d.className = 'colmenu';
    d.style.cssText = 'position:fixed;z-index:99999;background:#fff;color:#1a2433;' +
      'border:1px solid #dbe2ec;border-radius:8px;padding:4px;font-size:13px;' +
      'box-shadow:0 8px 24px rgba(0,0,0,.18);min-width:150px';
    items.forEach(function (it) {
      if (it.sep) { var hr = document.createElement('div'); hr.style.cssText = 'height:1px;background:#eef2f7;margin:4px 2px'; d.appendChild(hr); return; }
      var b = document.createElement('div');
      b.textContent = it.label;
      b.style.cssText = 'padding:6px 10px;border-radius:6px;cursor:pointer';
      b.onmouseenter = function () { b.style.background = '#f1f5fb'; };
      b.onmouseleave = function () { b.style.background = ''; };
      b.onclick = function () { d.remove(); it.run(); };
      d.appendChild(b);
    });
    document.body.appendChild(d);
    var r = d.getBoundingClientRect();
    d.style.left = Math.min(x, innerWidth - r.width - 8) + 'px';
    d.style.top = Math.min(y, innerHeight - r.height - 8) + 'px';
    setTimeout(function () {
      document.addEventListener('click', function close() {
        d.remove(); document.removeEventListener('click', close);
      }, { once: true });
    }, 0);
  }

  function applyState(tbl) {
    var st = load(tbl);
    var row = tbl.tHead.rows[0];
    var ths = [].slice.call(row.children).filter(function (th) { return !th.classList.contains('coladd'); });

    // 自訂名
    ths.forEach(function (th) {
      var k = keyOf(th);
      if (!th.dataset.orig) th.dataset.orig = th.textContent.replace(/[▼▲]/g, '').trim();
      var lab = (st.labels || {})[k];
      var arr = th.querySelector('.arr');
      th.textContent = lab || th.dataset.orig;
      if (arr) th.appendChild(arr);
    });
    // 隱藏
    var hid = st.hidden || [];
    ths.forEach(function (th) {
      var k = keyOf(th), i = [].indexOf.call(row.children, th);
      cellsOf(tbl, i).forEach(function (c) { c.style.display = hid.indexOf(k) >= 0 ? 'none' : ''; });
    });
  }

  function simpleOrder(tbl, st) {
    // 逐個 key 移到最右 → 套用完整次序
    (st.order || []).forEach(function (k) {
      var idx = indexOfKey(tbl, k);
      var lastTh = [].slice.call(tbl.tHead.rows[0].children)
        .filter(function (t) { return !t.classList.contains('coladd'); }).length - 1;
      if (idx >= 0 && idx !== lastTh) moveCol(tbl, idx, lastTh);
    });
  }

  function makeBar(tbl) {
    var bar = document.createElement('div');
    bar.className = 'colctl-bar';
    bar.style.cssText = 'display:flex;gap:6px;align-items:center;margin:0 0 6px;font-size:11px';
    var tip = document.createElement('span');
    tip.textContent = '欄位：按住欄頭拖動可移動；右鍵改欄；＋還原隱藏欄';
    tip.style.cssText = 'opacity:.55;margin-right:auto';
    function mk(label, fn) {
      var b = document.createElement('button');
      b.textContent = label;
      b.style.cssText = 'appearance:none;background:rgba(148,163,184,.12);border:1px solid '
        + 'rgba(148,163,184,.3);border-radius:6px;padding:2px 9px;font-size:11px;'
        + 'color:inherit;cursor:pointer;font-family:inherit';
      b.onclick = fn;
      return b;
    }
    var save = mk('SAVE 排位', function () {
      persistOrder(tbl);
      var st = load(tbl); save(tbl, st);
      save.textContent = '✓ 已存';
      setTimeout(function () { save.textContent = 'SAVE 排位'; }, 1400);
    });
    var reset = mk('↺ 還原', function () {
      try { localStorage.removeItem(STORE + (tbl.dataset.colctl || 't')); } catch (e) {}
      location.reload();
    });
    bar.appendChild(tip);
    bar.appendChild(save);
    bar.appendChild(reset);
    tbl.parentNode.insertBefore(bar, tbl);
  }

  function init(tbl) {
    ensureAddBtn(tbl);
    makeBar(tbl);
    var row = tbl.tHead.rows[0];
    var ths = [].slice.call(row.children).filter(function (th) { return !th.classList.contains('coladd'); });
    ths.forEach(function (th) {
      if (!th.dataset.k) th.dataset.k = keyOf(th);
      th.draggable = true;
      th.style.cursor = 'grab';
      th.addEventListener('dragstart', function (e) {
        tbl.dataset.drag = th.dataset.k;
        e.dataTransfer.effectAllowed = 'move';
        try { e.dataTransfer.setData('text/plain', th.dataset.k); } catch (err) {}
      });
      th.addEventListener('dragover', function (e) { e.preventDefault(); });
      th.addEventListener('drop', function (e) {
        e.preventDefault();
        var from = indexOfKey(tbl, tbl.dataset.drag || '');
        var to = [].indexOf.call(row.children, th);
        if (from < 0 || to < 0) return;
        moveCol(tbl, from, to);
        persistOrder(tbl);
      });
      th.addEventListener('contextmenu', function (e) {
        e.preventDefault();
        var k = th.dataset.k;
        menu(e.clientX, e.clientY, [
          { label: '✏️ 改名…', run: function () {
              var v = prompt('欄名（留空 = 還原）', th.dataset.orig || k);
              if (v === null) return;
              var st = load(tbl); st.labels = st.labels || {};
              if (v.trim()) st.labels[k] = v.trim(); else delete st.labels[k];
              save(tbl, st); applyState(tbl); }
          },
          { label: '⬅️ 移到最左', run: function () { moveCol(tbl, [].indexOf.call(row.children, th), 0); persistOrder(tbl); } },
          { label: '➡️ 移到最右', run: function () {
              var last = [].slice.call(row.children).filter(function (t) { return !t.classList.contains('coladd'); }).length - 1;
              moveCol(tbl, [].indexOf.call(row.children, th), last); persistOrder(tbl); } },
          { sep: true },
          { label: '🙈 隱藏此欄', run: function () {
              var st = load(tbl); st.hidden = st.hidden || [];
              if (st.hidden.indexOf(k) < 0) st.hidden.push(k);
              save(tbl, st); applyState(tbl); } },
          { label: '♻️ 還原全部', run: function () {
              try { localStorage.removeItem(STORE + (tbl.dataset.colctl || 't')); } catch (err) {}
              location.reload(); } }
        ]);
      });
    });

    // 「+」→ 還原隱藏欄
    var add = row.querySelector('.coladd');
    add.addEventListener('click', function (e) {
      e.stopPropagation();
      var st = load(tbl), hid = st.hidden || [];
      if (!hid.length) {
        menu(e.clientX, e.clientY, [{ label: '冇隱藏欄（右鍵欄頭可隱藏）', run: function () {} }]);
        return;
      }
      menu(e.clientX, e.clientY, hid.map(function (k) {
        return { label: '＋ ' + k, run: function () {
            st.hidden = hid.filter(function (x) { return x !== k; }); save(tbl, st); applyState(tbl); } };
      }).concat([{ sep: true }, { label: '♻️ 全部顯示', run: function () {
        st.hidden = []; save(tbl, st); applyState(tbl); } }]));
    });

    applyState(tbl);
    simpleOrder(tbl, load(tbl));
  }

  function persistOrder(tbl) {
    var st = load(tbl);
    st.order = [].slice.call(tbl.tHead.rows[0].children)
      .filter(function (t) { return !t.classList.contains('coladd'); })
      .map(function (t) { return t.dataset.k; });
    save(tbl, st);
  }

  function boot() {
    document.querySelectorAll('table[data-colctl="1"]').forEach(function (t) {
      if (t.dataset.colctlInit === '1') return;
      t.dataset.colctlInit = '1';
      tables.push(t);
      init(t);
    });
  }
  document.addEventListener('DOMContentLoaded', boot);
  window.addEventListener('load', boot);
  window.COLCTL = { boot: boot };
})();
