const NAV = {
  "流程": ["Daily", "Focus", "Weekly Check", "情境·機會訓練"],
  "Market": ["Regime", "Stage", "廣度", "環境", "流動性", "情景", "估值", "板塊·COT"],
  "Theme": ["主題", "新高低", "下一輪", "Lead", "Alpha", "位置", "JS RS"],
  "Desk": ["Long Desk", "Short Side"],
  "Scan": ["Walker 統計", "RS Leader", "Guru", "Fifty", "全池", "FOCUS LIST", "RS NH", "三訊號", "V 反轉"],
  "標籤": ["組合", "組合回測", "單標籤回測", "共現回測", "命中股"],
  "Alert": ["買入", "持倉", "RS NH", "EXT", "歷史"],
  "工具": ["Watchlist", "倉位", "回測", "訊號歷史", "定義"],
};
const PHASE1 = new Set([
  "流程/Daily", "Market/廣度", "Theme/主題", "Scan/FOCUS LIST", "Scan/全池",
  "Alert/買入", "Alert/持倉", "Alert/EXT", "Alert/歷史",
  "工具/Watchlist", "工具/倉位", "工具/定義",
]);

const state = { desk: null, defs: {}, cat: "流程", sub: "Daily", focusFilter: "EXT<4", sortKey: "rsScore", sortDir: -1 };

const $ = (id) => document.getElementById(id);
const fmt = (v, d = 2) => (v === null || v === undefined || Number.isNaN(v) ? "—" : Number(v).toFixed(d));
const pct = (v, d = 2) => (v === null || v === undefined ? "—" : (v * 100).toFixed(d) + "%");

function tv(ticker) {
  const a = document.createElement("a");
  a.className = "tk";
  a.href = "https://www.tradingview.com/chart/?symbol=" + encodeURIComponent(ticker);
  a.target = "_blank";
  a.rel = "noopener";
  a.textContent = ticker;
  return a;
}
function tk(ticker) {
  return `<a class="tk" href="https://www.tradingview.com/chart/?symbol=${encodeURIComponent(ticker)}" target="_blank" rel="noopener">${ticker}</a>`;
}
function extTag(ext) {
  if (ext === null || ext === undefined) return `<button class="tag nodata" data-metric="EXT">EXT —</button>`;
  let zone = "green";
  if (ext < 0) zone = "neg";
  else if (ext > 7) zone = "orange";
  else if (ext > 4) zone = "extended";
  else if (ext > 2) zone = "yellow";
  return `<button class="tag ${zone}" data-metric="EXT">EXT ${fmt(ext)}</button>`;
}
function metricBtn(name, text) {
  return `<button class="tag" data-metric="${name}">${text}</button>`;
}

function route() {
  const hash = decodeURIComponent(location.hash.replace(/^#\/?/, ""));
  const [cat, sub] = hash.split("/");
  if (cat && NAV[cat]) {
    state.cat = cat;
    state.sub = NAV[cat].includes(sub) ? sub : NAV[cat][0];
  }
  renderNav();
  render();
}

function renderNav() {
  $("bottom").innerHTML = Object.keys(NAV).map((c) =>
    `<a href="#/${encodeURIComponent(c)}/${encodeURIComponent(NAV[c][0])}" class="${c === state.cat ? "on" : ""}">${c}</a>`
  ).join("");
  $("subnav").innerHTML = NAV[state.cat].map((s) =>
    `<a href="#/${encodeURIComponent(state.cat)}/${encodeURIComponent(s)}" class="${s === state.sub ? "on" : ""}">${s}</a>`
  ).join("");
}

function snap() { return state.desk && state.desk.snapshot; }

function renderTop() {
  const s = snap();
  if (!s) {
    $("expo").textContent = state.desk && state.desk.refreshing ? "更新中" : "未有數據";
    return;
  }
  const g = s.gate || {};
  $("expo").textContent = g.level ? `${g.level} ${fmt(g.riskPct, 1)}%` : "gate —";
  const themes = (s.themes || []).filter((t) => !t.insufficient);
  $("focusTheme").textContent = themes[0] ? themes[0].theme : "主線 —";
  const names = (s.stalk || []).slice(0, 4);
  $("fourNames").innerHTML = names.map((r) => tk(r.ticker)).join("") || "<span class='mut'>stalk —</span>";
  const breadth = s.breadth && s.breadth.pctAbove50;
  const bars = [
    ["市況", g.score],
    ["市闊", breadth],
    ["曝險", g.riskPct == null ? null : g.riskPct / 0.4 * 100],
  ];
  $("bars").innerHTML = bars.map(([lab, val]) => {
    const w = val == null ? 0 : Math.max(0, Math.min(100, val));
    return `<div class="barwrap"><div class="barlab">${lab} ${val == null ? "—" : fmt(val, 0)}</div><div class="bar" title="${lab}"><i style="width:${w}%"></i></div></div>`;
  }).join("");
  $("infoBox").innerHTML = [
    `記錄／數據 ${s.generatedHkt || "—"}`,
    `session ${s.session || "—"} ET`,
    s.source || "",
    s.delayed ? "延遲數據" : "",
    state.desk.error ? `更新失敗：${state.desk.error}。舊數據保留。` : "",
    state.desk.refreshing ? `更新中：${state.desk.progress || ""}` : "",
    s.universe ? `掃描池 ${s.universe.poolCount}（NEL ${s.universe.nelCount}，檔名 ${s.universe.nelDate || "—"}，session ${s.session}），唔係全美股` : "",
  ].filter(Boolean).join(" · ");
}

function render() {
  renderTop();
  const key = state.cat + "/" + state.sub;
  const view = $("view");
  if (!snap()) {
    view.innerHTML = `<div class="banner">${state.desk && state.desk.error ? "更新失敗：" + state.desk.error : "數據準備中，未有數字就唔顯示 0。"}</div>`;
    return;
  }
  if (key === "流程/Daily") view.innerHTML = homeHtml();
  else if (key === "Market/廣度") view.innerHTML = breadthHtml();
  else if (key === "Theme/主題") view.innerHTML = themeHtml();
  else if (key === "Scan/FOCUS LIST") view.innerHTML = focusHtml();
  else if (key === "Scan/全池") view.innerHTML = poolHtml();
  else if (key === "Alert/買入" || key === "Alert/歷史") view.innerHTML = alertHtml();
  else if (key === "Alert/持倉") view.innerHTML = posHtml();
  else if (key === "Alert/EXT") view.innerHTML = extAlertHtml();
  else if (key === "工具/定義") view.innerHTML = defHtml();
  else if (key === "工具/倉位") view.innerHTML = settingsHtml();
  else if (key === "工具/Watchlist") view.innerHTML = watchHtml();
  else view.innerHTML = laterHtml(key);
  bind();
}

function homeHtml() {
  const s = snap();
  const h = s.home || {};
  const best = h.best;
  const g = s.gate || {};
  let how = "無計劃。等 gate、group move、tight setup、playbook trigger 齊。";
  let when = "未有觸發。取消條件：gate 轉非 GREEN、EXT>4、group 孤立、追價。";
  if (best) {
    how = `${best.playbook} · 入場 ${fmt(best.entry)} · stop ${fmt(best.stop)} · +2R 減半 ${fmt(best.entry + 2 * (best.entry - best.stop))} · 股數 ${best.shares ?? "—"}`;
    when = best.triggerTs ? `trigger ${best.triggerTs} ET` : "已觸發，記錄時間見 Alert";
  }
  const stalk = (s.stalk || []).map((r) =>
    `<div class="rowline"><span>${tk(r.ticker)} <span class="mut">${r.theme || ""}</span></span><span>${metricBtn("RS", "RS " + fmt(r.rsScore, 0))} ${extTag(r.ext)}</span></div>`
  ).join("");
  return `
    <div class="banner">${s.disclaimer} ${s.universe.label}。${state.desk.error ? "上次更新失敗，而家顯示舊數據同錯誤。" : ""}</div>
    <div class="qgrid">
      <div class="card"><h2>今日做唔做</h2><div class="big">${h["做唔做"] || "—"}</div><div class="mut">${h.why || ""}</div><div>${metricBtn("GATE", (g.level || "—") + " " + fmt(g.score, 1))}</div></div>
      <div class="card"><h2>做邊隻</h2><div class="big">${best ? tk(best.ticker) : "無"}</div><div class="mut">${best ? "只得一隻" : "未有過晒硬條件嘅股票"}</div></div>
      <div class="card"><h2>點做</h2><div>${how}</div></div>
      <div class="card"><h2>幾時做</h2><div>${when}</div></div>
    </div>
    <details class="card" style="margin-top:8px"><summary>展開完整流程</summary>
      <p class="mut">分析次序：Market → Theme → RS → Setup → Tight → RVOL。Discovery 唔係入場。</p>
      <p>${metricBtn("GATE", "gate " + fmt(g.score, 1))} · 掃描池企上 50MA ${s.breadth.pctAbove50 == null ? "—" : s.breadth.pctAbove50 + "%"}（${s.breadth.universe}）</p>
      <p class="mut">${h.liquidity || ""}</p>
    </details>
    <div class="card" style="margin-top:8px"><h2>Stalk 優先序 · 唔係買入</h2>${stalk || "<div class='mut'>無</div>"}</div>
  `;
}

function breadthHtml() {
  const s = snap();
  const b = s.breadth || {};
  return `<div class="card"><h2>廣度</h2>
    <div class="big">${b.pctAbove50 == null ? "—" : b.pctAbove50 + "%"}</div>
    <div class="mut">企上 50MA · ${b.universe} · n=${b.n ?? "—"}。${b.note || ""}</div>
    <p class="mut">市闊影響突破成功率，但唔用掃描池 proxy 推翻 gate。</p>
  </div>`;
}

function themeHtml() {
  const rows = (snap().themes || []).map((t) => {
    if (t.insufficient) return `<tr><td>${t.theme}</td><td colspan="6" class="mut">少過 3 隻或數據不足</td></tr>`;
    return `<tr><td>${t.theme}</td><td>${t.n}</td><td>${t.quadrant}</td><td>${fmt(t.rankScore)}</td><td>${metricBtn("GROUP", fmt(t.groupMove, 1))}</td><td>${t.verdict}</td><td>${t.rsNh}</td></tr>`;
  }).join("");
  return `<div class="banner">主題統計用掃描池。至少 3 隻先出。Group Move 係第二道閘，孤立股降級。</div>
    <div class="scroll"><table><thead><tr><th>主題</th><th>n</th><th>象限</th><th>rankScore</th><th>Group</th><th>verdict</th><th>RS NH</th></tr></thead><tbody>${rows}</tbody></table></div>`;
}

function focusHtml() {
  const f = snap().focusExt || {};
  const items = (f.items || []).filter((r) => state.focusFilter === "all" || (r.ext !== null && r.ext < 4));
  const body = items.map((r) => `<tr><td>${tk(r.ticker)}</td><td>${r.theme || ""}</td><td>${fmt(r.price)}</td><td>${extTag(r.ext)}</td><td>${fmt(r.rsScore, 0)}</td><td>${r.band}</td></tr>`).join("");
  return `<div class="banner">${f.note || ""} 名單 ${f.n} 隻。而家顯示 ${items.length} 行。預設 EXT&lt;4。</div>
    <div class="chips">
      <button data-ff="EXT<4" class="${state.focusFilter !== "all" ? "on" : ""}">EXT&lt;4</button>
      <button data-ff="all" class="${state.focusFilter === "all" ? "on" : ""}">全部</button>
      <button id="copyFocus">複製而家名單</button>
    </div>
    <div class="scroll"><table><thead><tr><th>代號</th><th>主題</th><th>價</th><th>EXT</th><th>RS</th><th>級</th></tr></thead><tbody>${body}</tbody></table></div>`;
}

function poolHtml() {
  const rows = [...(snap().rows || [])];
  const k = state.sortKey;
  rows.sort((a, b) => {
    const av = a[k], bv = b[k];
    if (av == null && bv == null) return 0;
    if (av == null) return 1;
    if (bv == null) return -1;
    return (av > bv ? 1 : av < bv ? -1 : 0) * state.sortDir;
  });
  const body = rows.map((r) => `<tr>
    <td>${tk(r.ticker)}</td><td>${fmt(r.price)}</td><td>${fmt(r.changePct)}</td>
    <td>${metricBtn("RS", fmt(r.rsScore, 0))}</td><td>${extTag(r.ext)}</td>
    <td>${metricBtn("TIGHT", fmt(r.tight, 0))}</td><td>${fmt(r.adr)}</td>
    <td>${r.stage || "—"}</td><td>${r.theme || ""}</td><td>${r.bucket || "—"}</td>
    <td>${r.rsNH ? "RS NH" : "—"}</td><td>${r.insufficient ? "數據不足" : ""}</td>
  </tr>`).join("");
  return `<div class="banner">全池係 discovery，唔係買入 alert。eligible ${snap().eligible}／scored ${snap().scored}。缺數據顯示 —。</div>
    <div style="overflow:auto"><table><thead><tr>
      <th data-sort="ticker">代號</th><th data-sort="price">價</th><th data-sort="changePct">日變</th>
      <th data-sort="rsScore">RS</th><th data-sort="ext">EXT</th><th data-sort="tight">TIGHT</th>
      <th data-sort="adr">ADR%</th><th>Stage</th><th>主題</th><th>bucket</th><th>RS NH</th><th></th>
    </tr></thead><tbody>${body}</tbody></table></div>`;
}

function alertHtml() {
  const alerts = snap().alerts || [];
  if (!alerts.length) return `<div class="banner">未有 Alert 記錄。高概率 Alert 幾星期一隻係正常。記錄時間係 HKT，唔係觸發時刻。</div>`;
  return `<table><thead><tr><th>記錄 HKT</th><th>代號</th><th>Playbook</th><th>狀態</th><th>tier</th><th>gate</th><th>certainty</th></tr></thead><tbody>
    ${alerts.map((a) => `<tr><td>${a.recorded_hkt}</td><td>${tk(a.ticker)}</td><td>${a.playbook}</td><td>${a.status}</td><td>${a.tier}</td><td>${a.gate_level}</td><td>${a.payload.certainty ?? "—"}</td></tr>`).join("")}
  </tbody></table>`;
}

function posHtml() {
  const ps = snap().positions || [];
  const d = snap().rDist || {};
  const rows = ps.map((p) => `<tr><td>${tk(p.ticker)}</td><td>${p.status}</td><td>${fmt(p.payload.openR)}</td><td>${fmt(p.payload.realizedR)}</td><td>${p.payload.exit || p.payload.engine || ""}</td></tr>`).join("");
  return `<div class="banner">持倉走完波段：+2R 減半 → 21EMA trailing。無 +3R 封頂。${d.note || ""}</div>
    <div class="card"><h2>R 分佈</h2><div>n ${d.n ?? 0} · expectancy ${fmt(d.expectancy)} · total R ${fmt(d.totalR)}</div></div>
    <table><thead><tr><th>代號</th><th>狀態</th><th>現 R</th><th>已實現 R</th><th>判讀</th></tr></thead><tbody>${rows || "<tr><td colspan='5' class='mut'>未有持倉</td></tr>"}</tbody></table>`;
}

function extAlertHtml() {
  const rows = (snap().focusExt && snap().focusExt.alerts) || [];
  if (!rows.length) return `<div class="banner">未有新跌入。Baseline 已喺門檻下會靜默。低 EXT 唔係買入 alert。</div>`;
  return `<table><thead><tr><th>HKT</th><th>代號</th><th>種類</th><th>gate</th></tr></thead><tbody>
    ${rows.map((a) => `<tr><td>${a.recorded_hkt}</td><td>${tk(a.ticker)}</td><td>${a.kind}</td><td>${a.gate_level || "—"}</td></tr>`).join("")}
  </tbody></table>`;
}

function defHtml() {
  return Object.values(state.defs).map((d) => `<div class="card" style="margin-bottom:8px"><h2>${d.name}</h2><div>${d.formula}</div><div class="mut">${d.source} · ${d.delay}</div><p>${d.note}</p></div>`).join("");
}

function settingsHtml() {
  const s = snap().settings || {};
  return `<div class="card"><h2>設定</h2>
    ${["capital", "rvolMin", "adrMin", "stopMaxPct", "stopAdrMult", "wickBodyMult"].map((k) => `<label>${k}<input data-set="${k}" value="${s[k] ?? ""}"></label>`).join("")}
    <label>每注風險 override<input data-set="riskOverride" value="${s.riskOverride ?? ""}" placeholder="跟 gate"></label>
    <button class="btn" id="saveSet">保存</button>
    <p class="mut">股數 = floor(本金 × 風險% ÷ 每股風險)，單一倉位 ≤ 本金 25%。保存後下次計算跟新設定。</p>
    <button class="btn" id="themeBtn">切換 light／dark</button>
  </div>`;
}

function watchHtml() {
  const items = snap().watchlist || [];
  return `<div class="card"><h2>Watchlist 種子</h2>
    <div>${items.map((t) => tk(t)).join(" ")}</div>
    <label>加入或重寫，逗號分隔<input id="wlInput" style="width:100%" value="${items.join(",")}"></label>
    <button class="btn" id="saveWl">保存</button>
    <p class="mut">種子只保證睇得見，唔係推介。新代號要等下一次完整更新先入掃描池。</p>
  </div>`;
}

function laterHtml(key) {
  const phase = key.startsWith("流程") || key.startsWith("Scan") || key.startsWith("Theme") || key.startsWith("標籤") ? 2 : 3;
  return `<div class="card"><h2>${key}</h2><p>呢頁屬 Phase ${phase}。SOP 要 Phase 1 驗收過先加，唔做半套假掃描。</p><p class="mut">導航會跳到呢頁。公式、門檻未喺呢度另寫一套。</p></div>`;
}

function bind() {
  document.querySelectorAll("[data-metric]").forEach((el) => {
    el.onclick = () => openMetric(el.getAttribute("data-metric"));
  });
  document.querySelectorAll("[data-ff]").forEach((el) => {
    el.onclick = () => { state.focusFilter = el.getAttribute("data-ff"); render(); };
  });
  document.querySelectorAll("[data-sort]").forEach((el) => {
    el.onclick = () => {
      const k = el.getAttribute("data-sort");
      if (state.sortKey === k) state.sortDir *= -1;
      else { state.sortKey = k; state.sortDir = -1; }
      render();
    };
  });
  const copy = $("copyFocus");
  if (copy) copy.onclick = () => {
    const f = snap().focusExt;
    const items = (f.items || []).filter((r) => state.focusFilter === "all" || (r.ext !== null && r.ext < 4));
    navigator.clipboard.writeText(items.map((r) => r.ticker).join(","));
  };
  const save = $("saveSet");
  if (save) save.onclick = async () => {
    const patch = {};
    document.querySelectorAll("[data-set]").forEach((inp) => {
      patch[inp.getAttribute("data-set")] = inp.value === "" ? null : Number(inp.value);
    });
    await fetch("/api/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(patch) });
    await load();
  };
  const themeBtn = $("themeBtn");
  if (themeBtn) themeBtn.onclick = toggleTheme;
  const saveWl = $("saveWl");
  if (saveWl) saveWl.onclick = async () => {
    const items = $("wlInput").value.split(",").map((s) => s.trim()).filter(Boolean);
    await fetch("/api/watchlist", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ items }) });
    await load();
  };
}

function openMetric(name) {
  const d = state.defs[name] || { name, note: "未有定義" };
  $("sheetBody").innerHTML = `<h2>${d.name}</h2><p>${d.formula || ""}</p><p class="mut">${d.source || ""} · ${d.delay || ""}</p><p>${d.note || ""}</p><p class="mut">as-of ${snap() ? snap().generatedHkt : "—"}</p>`;
  $("sheet").hidden = false;
}

function toggleTheme() {
  const next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", next);
  localStorage.setItem("rs-theme", next);
}

async function load() {
  const r = await fetch("/api/desk");
  state.desk = await r.json();
  render();
}

async function boot() {
  const theme = localStorage.getItem("rs-theme") || "dark";
  document.documentElement.setAttribute("data-theme", theme);
  const d = await fetch("/api/definitions");
  state.defs = await d.json();
  $("infoBtn").onclick = () => { $("infoBox").hidden = !$("infoBox").hidden; };
  $("foldBtn").onclick = () => $("topbar").classList.toggle("fold");
  $("sheetClose").onclick = () => { $("sheet").hidden = true; };
  window.addEventListener("hashchange", route);
  if (!location.hash) location.hash = "#/流程/Daily";
  else route();
  await load();
  setInterval(load, 15000);
}
boot();
