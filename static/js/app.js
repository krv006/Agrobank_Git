/* Narx Indeks — frontend (vanilla JS, DRF API'dan foydalanadi) */
const $ = (s, el = document) => el.querySelector(s);
const api = (path) => fetch("/api/" + path).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); });
const fmt = (n) => n == null ? "—" : Math.round(Number(n)).toLocaleString("ru-RU").replace(/,/g, " ") + " so'm";
const fmtShort = (n) => { n = Number(n); return n >= 1e6 ? (n / 1e6).toFixed(n >= 1e7 ? 0 : 1) + " mln" : n >= 1e3 ? Math.round(n / 1e3) + " ming" : String(n); };
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// Grafiklarda marketplace rangi (kategorial palitra, qat'iy tartib) — CSS o'zgaruvchilaridan
const seriesColor = (slug) => getComputedStyle(document.documentElement).getPropertyValue("--s-" + slug).trim() || "#888";
const MARKET_SHORT = { uzum: "U", olx: "OLX", olcha: "O", wb: "WB", yandex: "Я", chakana: "Ch" };

let MARKETS = {}, CATEGORIES = [];

/* ---------- solishtirish ro'yxati (localStorage) ---------- */
const Compare = {
  get: () => JSON.parse(localStorage.getItem("cmp") || "[]"),
  set(ids) { localStorage.setItem("cmp", JSON.stringify(ids.slice(0, 6))); this.render(); },
  toggle(id) { const ids = this.get(); const i = ids.indexOf(id); i >= 0 ? ids.splice(i, 1) : ids.push(id); this.set(ids); return ids.includes(id); },
  has: (id) => Compare.get().includes(id),
  render() { const c = $("#cmp-count"); const n = this.get().length; c.textContent = n; c.hidden = !n; },
};

function marketLogo(m, size) {
  const s = size ? `display:inline-grid;vertical-align:middle;width:${size}px;height:${size}px;font-size:${Math.round(size * 0.42)}px;` : "";
  return `<span class="m-logo" style="${s}background:${esc(m.color)}">${MARKET_SHORT[m.slug] || esc(m.name[0])}</span>`;
}
function catIcon(slug) { return (CATEGORIES.find((c) => c.slug === slug) || {}).icon || "🛒"; }

async function boot() {
  const [markets, cats] = await Promise.all([api("marketplaces/"), api("categories/")]);
  markets.forEach((m) => (MARKETS[m.slug] = m));
  CATEGORIES = cats;
  const params = new URLSearchParams(location.search);
  const activeCat = params.get("category") || "";
  $("#cat-bar").innerHTML = `<a class="chip ${activeCat ? "" : "active"}" href="/">🏬 Barchasi</a>` +
    cats.map((c) => `<a class="chip ${c.slug === activeCat ? "active" : ""}" href="/?category=${c.slug}">${c.icon} ${esc(c.name)}</a>`).join("");
  $("#q").value = params.get("q") || "";
  const page = document.body.dataset.page;
  document.querySelectorAll(`[data-nav="${page}"]`).forEach((a) => a.classList.add("active"));
  Compare.render();
  ({ home: initHome, product: initProduct, index: initIndex, compare: initCompare }[page] || (() => {}))();
}

/* =================== KATALOG =================== */
function productCard(p) {
  const offers = [...p.offers].filter((o) => o.in_stock).sort((a, b) => a.price - b.price);
  const best = offers[0];
  const minis = offers.slice(0, 4).map((o, i) => {
    const m = MARKETS[o.marketplace] || { name: o.marketplace };
    return `<span class="mini-m ${i === 0 ? "best" : ""}" title="${esc(m.name)}: ${fmt(o.price)}">${esc(m.name.split(" ")[0])} ${fmtShort(o.price)}</span>`;
  }).join("");
  const on = Compare.has(p.id);
  return `<article class="card">
    <a href="/product/${p.id}/" class="thumb">${p.image ? `<img src="${esc(p.image)}" alt="" loading="lazy">` : catIcon(p.category.slug)}
      ${p.savings_percent >= 3 ? `<span class="badge">−${Math.round(p.savings_percent)}% tejash</span>` : ""}</a>
    <div class="body">
      <div class="price-from">${fmt(p.min_price)} <small>dan</small></div>
      <div class="range">${p.offers_count} ta do'konda · ${best ? "eng arzoni " + esc((MARKETS[best.marketplace] || {}).name || "") : ""}</div>
      <a href="/product/${p.id}/" class="name">${esc(p.name)}</a>
      <div class="markets">${minis}</div>
      <div class="actions">
        <a href="/product/${p.id}/" class="btn">Narxlarni ko'rish</a>
        <button class="cmp-btn ${on ? "on" : ""}" data-cmp="${p.id}" title="Solishtirishga qo'shish">⚖</button>
      </div>
    </div></article>`;
}

function initHome() {
  const params = new URLSearchParams(location.search);
  const state = { page: 1, next: null };
  const catSel = $("#f-category"), mSel = $("#f-market");
  CATEGORIES.forEach((c) => catSel.insertAdjacentHTML("beforeend", `<option value="${c.slug}">${c.icon} ${esc(c.name)}</option>`));
  Object.values(MARKETS).forEach((m) => mSel.insertAdjacentHTML("beforeend", `<option value="${m.slug}">${esc(m.name)}</option>`));
  catSel.value = params.get("category") || "";
  mSel.value = params.get("marketplace") || "";
  $("#f-min").value = params.get("min_price") || "";
  $("#f-max").value = params.get("max_price") || "";
  $("#f-sort").value = params.get("ordering") || "";
  $("#f-multi").checked = params.get("min_offers") === "4";

  api("stats/").then((s) => {
    const vals = [s.products, s.categories, s.marketplaces, s.offers];
    document.querySelectorAll("#hero-stats b").forEach((b, i) => (b.textContent = vals[i].toLocaleString("ru-RU")));
  });
  $("#market-strip").innerHTML = Object.values(MARKETS).map((m) =>
    `<a class="market-tile ${m.slug === mSel.value ? "active" : ""}" href="/?marketplace=${m.slug}">${marketLogo(m)}<span><b>${esc(m.name)}</b><small>${m.offers_count.toLocaleString("ru-RU")} ta narx</small></span></a>`).join("");

  const cat = CATEGORIES.find((c) => c.slug === catSel.value);
  const q = params.get("q");
  $("#list-title").firstChild.textContent = q ? `“${q}” bo'yicha natijalar` : cat ? `${cat.icon} ${cat.name}` : "Barcha mahsulotlar";

  function query(page) {
    const qp = new URLSearchParams({ page });
    if (q) qp.set("search", q);
    [["category", catSel.value], ["marketplace", mSel.value], ["min_price", $("#f-min").value], ["max_price", $("#f-max").value],
     ["ordering", $("#f-sort").value], ["min_offers", $("#f-multi").checked ? "4" : ""]].forEach(([k, v]) => v && qp.set(k, v));
    return qp;
  }
  async function load(reset) {
    if (reset) { state.page = 1; $("#grid").innerHTML = `<div class="loading">Yuklanmoqda…</div>`; }
    const data = await api("products/?" + query(state.page));
    const html = data.results.map(productCard).join("");
    if (reset) $("#grid").innerHTML = html || `<div class="empty">Hech narsa topilmadi 😕</div>`;
    else $("#grid").insertAdjacentHTML("beforeend", html);
    $("#list-count").textContent = ` · ${data.count.toLocaleString("ru-RU")} ta`;
    $("#more").hidden = !data.next;
  }
  function apply() {
    const qp = query(1); qp.delete("page");
    for (const [k, v] of [...qp]) if (k === "search") { qp.delete("search"); qp.set("q", v); }
    history.replaceState(null, "", "/?" + qp);
    load(true);
  }
  $("#f-apply").onclick = apply;
  $("#f-sort").onchange = apply;
  $("#f-reset").onclick = () => (location.href = "/");
  $("#more").onclick = () => { state.page++; load(false); };
  $("#grid").addEventListener("click", (e) => {
    const b = e.target.closest("[data-cmp]");
    if (b) b.classList.toggle("on", Compare.toggle(+b.dataset.cmp));
  });
  load(true);
}

/* =================== MAHSULOT =================== */
async function initProduct() {
  const root = $("#product-root");
  let p;
  try { p = await api(`products/${root.dataset.id}/`); } catch { root.innerHTML = `<div class="empty">Mahsulot topilmadi</div>`; return; }
  document.title = p.name + " — narxlar";
  const inStock = p.offers.filter((o) => o.in_stock);
  const maxP = Math.max(...inStock.map((o) => +o.price));
  const anyDemo = p.offers.some((o) => o.is_demo);
  const on = Compare.has(p.id);
  root.innerHTML = `
  <div class="crumbs"><a href="/">Bosh sahifa</a> / <a href="/?category=${p.category.slug}">${esc(p.category.name)}</a> / ${esc(p.name)}</div>
  <div class="product-head">
    <div class="product-img">${p.image ? `<img src="${esc(p.image)}" alt="">` : p.category.icon}</div>
    <div>
      <h1 class="product-title">${esc(p.name)}</h1>
      <div class="kv">
        <span>Brend</span><span>${esc(p.brand)}</span>
        <span>Kategoriya</span><span>${p.category.icon} ${esc(p.category.name)}</span>
        <span>Do'konlar</span><span>${p.offers_count} ta marketplace'da</span>
        <span>Narx oralig'i</span><span>${fmt(p.min_price)} — ${fmt(p.max_price)}</span>
        ${anyDemo ? `<span>Manba</span><span>Demo ma'lumot (generatsiya qilingan)</span>` : ""}
      </div>
    </div>
    <aside class="best-box">
      ${p.cheapest ? `<div class="label">✓ ENG ARZON NARX</div>
      <div class="big">${fmt(p.cheapest.price)}</div>
      <div>${marketLogo(MARKETS[p.cheapest.slug], 26)} ${esc(p.cheapest.marketplace)}</div>
      <div class="save">Eng qimmat taklifdan <b>${fmt(p.max_price - p.min_price)}</b> tejaysiz (−${p.savings_percent}%)</div>` : `<div class="empty">Sotuvda yo'q</div>`}
      <a class="btn block" style="display:block;text-align:center" href="${esc((p.offers[0] || {}).url || "#")}" target="_blank" rel="noopener">Do'konga o'tish ↗</a>
      <button class="btn ghost block" style="margin-top:8px" id="cmp-one">${on ? "✓ Solishtirishda" : "⚖ Solishtirishga qo'shish"}</button>
    </aside>
  </div>

  <div class="panel" style="margin-top:22px">
    <h2>Marketplace'lar bo'yicha narxlar</h2>
    <p class="sub">Arzondan qimmatga. Farq — eng arzon taklifga nisbatan.</p>
    <table class="offers">
      <thead><tr><th>Marketplace</th><th>Narx</th><th>Taqqoslash</th><th>Farq</th><th>Holat</th><th></th></tr></thead>
      <tbody>${p.offers.map((o, i) => {
        const best = i === 0 && o.in_stock;
        const w = maxP ? Math.max(4, (o.price / maxP) * 100) : 0;
        return `<tr class="${best ? "best" : ""}">
          <td><div class="m-name">${marketLogo(o.marketplace)}${esc(o.marketplace.name)}</div></td>
          <td class="price-cell"><b>${fmt(o.price)}</b>${o.old_price ? `<span class="old">${fmt(o.old_price)}</span>` : ""}</td>
          <td><div class="bar-track"><div class="bar-fill" style="width:${w}%;background:${seriesColor(o.marketplace.slug)}"></div></div></td>
          <td>${best ? `<span class="tag-best">Eng arzon</span>` : o.diff_from_min ? `<span class="diff-up">+${fmt(o.diff_from_min.amount)} (+${o.diff_from_min.percent}%)</span>` : "—"}</td>
          <td>${o.in_stock ? "✅ Sotuvda" : "⛔ Tugagan"}${o.is_demo ? ` <small style="color:var(--muted)">demo</small>` : ""}</td>
          <td><a class="btn ghost" href="${esc(o.url)}" target="_blank" rel="noopener">O'tish ↗</a></td></tr>`;
      }).join("")}</tbody>
    </table>
  </div>

  <div class="panel">
    <h2>Narx tarixi</h2>
    <p class="sub">Oxirgi ${Math.max(0, ...p.offers.map((o) => o.history.length))} kun, so'mda. Grafik ustida kursorni yurgizing.</p>
    <div class="legend" id="hist-legend"></div>
    <div class="chart-wrap" id="hist-chart"></div>
  </div>`;
  $("#cmp-one").onclick = (e) => { e.target.textContent = Compare.toggle(p.id) ? "✓ Solishtirishda" : "⚖ Solishtirishga qo'shish"; };
  drawHistory(p.offers.filter((o) => o.history.length));
}

function drawHistory(offers) {
  const box = $("#hist-chart");
  if (!offers.length) { box.innerHTML = `<div class="empty">Tarix hali yig'ilmagan</div>`; return; }
  $("#hist-legend").innerHTML = offers.map((o) =>
    `<span><i style="background:${seriesColor(o.marketplace.slug)}"></i>${esc(o.marketplace.name)}</span>`).join("");
  const W = 1000, H = 280, L = 70, R = 16, T = 10, B = 28;
  const dates = [...new Set(offers.flatMap((o) => o.history.map((h) => h.date)))].sort();
  const all = offers.flatMap((o) => o.history.map((h) => +h.price));
  let lo = Math.min(...all), hi = Math.max(...all);
  const pad = (hi - lo) * 0.08 || hi * 0.05; lo -= pad; hi += pad;
  const x = (d) => L + (dates.indexOf(d) / Math.max(1, dates.length - 1)) * (W - L - R);
  const y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  const ticks = 4;
  let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Narx tarixi grafigi"><g class="axis">`;
  for (let i = 0; i <= ticks; i++) {
    const v = lo + ((hi - lo) * i) / ticks, yy = y(v);
    svg += `<line class="grid-line" x1="${L}" x2="${W - R}" y1="${yy}" y2="${yy}"/><text x="${L - 8}" y="${yy + 4}" text-anchor="end">${fmtShort(v)}</text>`;
  }
  dates.forEach((d, i) => { if (i % 5 === 0 || i === dates.length - 1) svg += `<text x="${x(d)}" y="${H - 8}" text-anchor="middle">${d.slice(8, 10)}.${d.slice(5, 7)}</text>`; });
  svg += `</g>`;
  offers.forEach((o) => {
    const pts = o.history.map((h) => `${x(h.date).toFixed(1)},${y(+h.price).toFixed(1)}`).join(" ");
    svg += `<polyline fill="none" stroke="${seriesColor(o.marketplace.slug)}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" points="${pts}"/>`;
  });
  svg += `<line id="xh" y1="${T}" y2="${H - B}" stroke="#9aa0ab" stroke-width="1" stroke-dasharray="3 3" visibility="hidden"/><g id="xh-dots"></g>`;
  svg += `<rect x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}" fill="transparent" id="hit"/></svg><div class="tooltip" id="tt"></div>`;
  box.innerHTML = svg;

  const svgEl = $("svg", box), tt = $("#tt"), xh = $("#xh"), dots = $("#xh-dots");
  const byDate = offers.map((o) => Object.fromEntries(o.history.map((h) => [h.date, +h.price])));
  $("#hit").addEventListener("mousemove", (e) => {
    const r = svgEl.getBoundingClientRect();
    const sx = ((e.clientX - r.left) / r.width) * W;
    const i = Math.round(((sx - L) / (W - L - R)) * (dates.length - 1));
    const d = dates[Math.max(0, Math.min(dates.length - 1, i))];
    const xx = x(d);
    xh.setAttribute("x1", xx); xh.setAttribute("x2", xx); xh.setAttribute("visibility", "visible");
    const rows = offers.map((o, k) => ({ o, v: byDate[k][d] })).filter((r) => r.v != null).sort((a, b) => a.v - b.v);
    dots.innerHTML = rows.map((r) => `<circle cx="${xx}" cy="${y(r.v)}" r="4.5" fill="${seriesColor(r.o.marketplace.slug)}" stroke="#fff" stroke-width="2"/>`).join("");
    tt.innerHTML = `<div class="tt-h">${d.slice(8, 10)}.${d.slice(5, 7)}.${d.slice(0, 4)}</div>` + rows.map((r) =>
      `<div class="tt-r"><span><i class="dot" style="background:${seriesColor(r.o.marketplace.slug)}"></i>${esc(r.o.marketplace.name)}</span><b>${fmt(r.v)}</b></div>`).join("");
    tt.style.display = "block";
    const px = (xx / W) * r.width;
    tt.style.left = (px > r.width - 200 ? px - 190 : px + 14) + "px";
    tt.style.top = "10px";
  });
  $("#hit").addEventListener("mouseleave", () => { tt.style.display = "none"; xh.setAttribute("visibility", "hidden"); dots.innerHTML = ""; });
}

/* =================== NARX INDEKSI =================== */
async function initIndex() {
  const sel = $("#idx-category");
  CATEGORIES.forEach((c) => sel.insertAdjacentHTML("beforeend", `<option value="${c.slug}">${c.icon} ${esc(c.name)}</option>`));
  sel.onchange = () => render(sel.value);
  render("");

  async function render(cat) {
    const d = await api("index/" + (cat ? `?category=${cat}` : ""));
    $("#idx-meta").textContent = ` · ${d.compared_products.toLocaleString("ru-RU")} ta mahsulot solishtirildi`;
    $("#idx-method").textContent = d.method;
    $("#idx-cards").innerHTML = d.overall.map((r) => {
      const delta = r.index == null ? null : +(r.index - 100).toFixed(1);
      return `<div class="idx-card">
        <div class="rank">${r.rank ? "#" + r.rank : "—"} · ${marketLogo(MARKETS[r.slug], 20)} ${esc(r.marketplace)}</div>
        <div class="val">${r.index ?? "—"}</div>
        <div class="delta ${delta < 0 ? "cheap" : delta > 0 ? "exp" : ""}">${delta == null ? "ma'lumot yo'q" : delta < 0 ? `▼ ${Math.abs(delta)}% arzon` : delta > 0 ? `▲ ${delta}% qimmat` : "o'rtacha"}</div>
        <div class="meta">${r.products} ta narx · ${r.cheapest_share}% holatda eng arzon</div></div>`;
    }).join("");
    drawIndexBars(d.overall.filter((r) => r.index != null));
    drawHeat(d.by_category);
  }
}

function drawIndexBars(rows) {
  // diverging bar: 100 (bozor o'rtachasi) dan chapga — arzon, o'ngga — qimmat
  const W = 1000, rowH = 40, L = 150, R = 70, T = 24, H = T + rows.length * rowH + 10;
  const maxDev = Math.max(5, ...rows.map((r) => Math.abs(r.index - 100))) * 1.15;
  const cx = L + (W - L - R) / 2, half = (W - L - R) / 2;
  const xv = (v) => cx + ((v - 100) / maxDev) * half;
  let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Marketplace narx indeksi"><g class="axis">`;
  [-1, -0.5, 0, 0.5, 1].forEach((f) => {
    const v = 100 + f * maxDev, xx = xv(v);
    svg += `<line class="grid-line" x1="${xx}" x2="${xx}" y1="${T - 6}" y2="${H - 10}"/><text x="${xx}" y="${T - 10}" text-anchor="middle">${v.toFixed(1)}</text>`;
  });
  svg += `</g><line x1="${cx}" x2="${cx}" y1="${T - 6}" y2="${H - 10}" stroke="#9aa0ab" stroke-width="1.5"/>`;
  rows.forEach((r, i) => {
    const yy = T + i * rowH + 8, h = rowH - 18, x1 = xv(r.index);
    const cheap = r.index < 100, w = Math.max(2, Math.abs(x1 - cx));
    const x0 = cheap ? x1 : cx;
    const color = cheap ? "var(--div-cheap)" : "var(--div-exp)";
    // 4px yumaloq uchi faqat ma'lumot tomonida (bazaviy chiziq tomoni tekis)
    const rr = Math.min(4, w / 2);
    const path = cheap
      ? `M${cx},${yy} H${x0 + rr} Q${x0},${yy} ${x0},${yy + rr} V${yy + h - rr} Q${x0},${yy + h} ${x0 + rr},${yy + h} H${cx} Z`
      : `M${cx},${yy} H${x0 + w - rr} Q${x0 + w},${yy} ${x0 + w},${yy + rr} V${yy + h - rr} Q${x0 + w},${yy + h} ${x0 + w - rr},${yy + h} H${cx} Z`;
    svg += `<text x="${L - 12}" y="${yy + h / 2 + 5}" text-anchor="end" font-size="14" fill="var(--text)">${esc(r.marketplace)}</text>
      <path d="${path}" fill="${color}"><title>${esc(r.marketplace)}: indeks ${r.index}</title></path>
      <text x="${cheap ? x0 - 8 : x0 + w + 8}" y="${yy + h / 2 + 5}" text-anchor="${cheap ? "end" : "start"}" font-size="13" font-weight="700" fill="var(--text)">${r.index}</text>`;
  });
  svg += `</svg>`;
  $("#idx-chart").innerHTML = svg;
}

function heatColor(v, maxDev) {
  // diverging: ko'k (arzon) — kulrang (100) — qizil (qimmat)
  const t = Math.max(-1, Math.min(1, (v - 100) / maxDev));
  const mid = [239, 239, 239], cheap = [37, 125, 224], exp = [236, 70, 71];
  const to = t < 0 ? cheap : exp, a = Math.abs(t);
  const c = mid.map((m, i) => Math.round(m + (to[i] - m) * a));
  const textDark = a < 0.55;
  return `background:rgb(${c});color:${textDark ? "#191919" : "#fff"}`;
}

function drawHeat(rows) {
  const slugs = Object.keys(MARKETS);
  const vals = rows.flatMap((r) => Object.values(r.values).filter((v) => v != null));
  const maxDev = Math.max(4, ...vals.map((v) => Math.abs(v - 100)));
  $("#heat").innerHTML = `<thead><tr><th>Kategoriya</th>${slugs.map((s) => `<th>${esc(MARKETS[s].name)}</th>`).join("")}</tr></thead><tbody>` +
    rows.map((r) => `<tr><td class="cat">${r.icon} ${esc(r.category)}</td>${slugs.map((s) => {
      const v = r.values[s];
      return v == null ? `<td class="na">—</td>` :
        `<td class="${r.cheapest === s ? "best" : ""}" style="${heatColor(v, maxDev)}" title="${esc(r.category)} · ${esc(MARKETS[s].name)}: ${v} (${v < 100 ? (100 - v).toFixed(1) + "% arzon" : (v - 100).toFixed(1) + "% qimmat"})">${v}</td>`;
    }).join("")}</tr>`).join("") + `</tbody>`;
}

/* =================== SOLISHTIRISH =================== */
async function initCompare() {
  const root = $("#cmp-root");
  $("#cmp-clear").onclick = () => { Compare.set([]); initCompare(); };
  const ids = Compare.get();
  if (!ids.length) { root.innerHTML = `<div class="empty">Solishtirish ro'yxati bo'sh. Katalogdagi ⚖ tugmasi bilan mahsulot qo'shing.<br><br><a class="btn" href="/">Katalogga o'tish</a></div>`; return; }
  const items = await api("compare/?ids=" + ids.join(","));
  const slugs = Object.keys(MARKETS);
  const priceOf = (p, s) => { const o = p.offers.find((o) => o.marketplace.slug === s && o.in_stock); return o ? +o.price : null; };
  let html = `<table class="cmp-table"><thead><tr><th></th>${items.map((p) => `<th><div class="p-head">${p.image ? `<img src="${esc(p.image)}" style="width:80px">` : p.category.icon}</div>
    <a class="p-name" href="/product/${p.id}/">${esc(p.name)}</a><br><button class="remove" data-rm="${p.id}">✕ olib tashlash</button></th>`).join("")}</tr></thead><tbody>`;
  html += `<tr><td>Kategoriya</td>${items.map((p) => `<td>${esc(p.category.name)}</td>`).join("")}</tr>`;
  html += `<tr><td>Eng arzon</td>${items.map((p) => `<td><b>${fmt(p.min_price)}</b><br><small>${esc((p.cheapest || {}).marketplace || "")}</small></td>`).join("")}</tr>`;
  html += `<tr><td>Tejash</td>${items.map((p) => `<td class="cheap"><b>−${p.savings_percent}%</b></td>`).join("")}</tr>`;
  slugs.forEach((s) => {
    html += `<tr><td><div class="m-name">${marketLogo(MARKETS[s])}${esc(MARKETS[s].name)}</div></td>${items.map((p) => {
      const v = priceOf(p, s);
      return `<td class="${v != null && v === +p.min_price ? "min" : ""}">${v == null ? "—" : fmt(v)}</td>`;
    }).join("")}</tr>`;
  });
  root.innerHTML = html + `</tbody></table>`;
  root.onclick = (e) => { const b = e.target.closest("[data-rm]"); if (b) { Compare.toggle(+b.dataset.rm); initCompare(); } };
}

boot();
