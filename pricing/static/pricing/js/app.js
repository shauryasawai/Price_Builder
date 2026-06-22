/* Frido Pricing Builder — live calculator replicating the GT/MT calibration model.
   Formula chain (per product), mirroring the Excel:
     grossCost  = COGS * (1 + directLabour%)         [Total cost for Gross Profit]
     logistics  = weight(kg) * logisticsRate          [Forward Logistics]
     cm1        = grossCost + logistics               [Total cost for CM1]
     denom      = 1 - sellingInc% - travel% - employee% - office% - pgFinance% - ebitda%
     SP(ex-GST) = cm1 / denom                          [Estimated Selling Price]
     roundedSP  = MROUND(SP, roundTo)
     offer      = roundedSP * (1 + GST%)               [Offer Price incl. GST]
     discount₹  = MRP - offer ;  discount% = discount₹ / MRP
*/
(function () {
  "use strict";

  const PRODUCTS = JSON.parse(document.getElementById("products-data").textContent);
  const CATEGORIES = JSON.parse(document.getElementById("categories-data").textContent);
  const DEFAULTS = JSON.parse(document.getElementById("assumptions-data").textContent);

  const PCT_KEYS = ["direct_labour_pct", "selling_incentives_pct", "travelling_pct",
    "employee_pct", "office_pct", "pg_finance_pct", "ebitda_pct", "gst_pct"];
  const SP_POOL_KEYS = ["selling_incentives_pct", "travelling_pct", "employee_pct",
    "office_pct", "pg_finance_pct", "ebitda_pct"];

  const LS_ASSUMPTIONS = "fpb_assumptions_v2";
  const LS_OVERRIDES = "fpb_overrides_v2";   // {id: {weight, mrp, gst}}
  const LS_RATES = "fpb_rates_v1";           // {id: {ebitda_pct, logistics_rate, ...}} per-product rate pins
  const LS_SELECTION = "fpb_selection_v1";   // persisted selected product ids

  // Rate levers that can be pinned to a selection of products
  const RATE_KEYS = ["direct_labour_pct", "logistics_rate", "selling_incentives_pct",
    "travelling_pct", "employee_pct", "office_pct", "pg_finance_pct", "ebitda_pct", "round_to"];

  // ---- state ----
  let assumptions = loadAssumptions();
  let overrides = loadOverrides();
  let rateOverrides = loadRates();   // products pinned to specific rates
  const selected = new Set(loadSelection());   // selected product ids (persisted across reloads)

  function loadAssumptions() {
    try {
      const s = JSON.parse(localStorage.getItem(LS_ASSUMPTIONS));
      if (s && typeof s === "object") return Object.assign({}, DEFAULTS, s);
    } catch (e) {}
    return Object.assign({}, DEFAULTS);
  }
  function loadOverrides() {
    try {
      const s = JSON.parse(localStorage.getItem(LS_OVERRIDES));
      if (s && typeof s === "object") return s;
    } catch (e) {}
    return {};
  }
  function loadRates() {
    try {
      const s = JSON.parse(localStorage.getItem(LS_RATES));
      if (s && typeof s === "object") return s;
    } catch (e) {}
    return {};
  }
  function loadSelection() {
    try {
      const s = JSON.parse(localStorage.getItem(LS_SELECTION));
      if (Array.isArray(s)) return s.map(String);
    } catch (e) {}
    return [];
  }
  const saveAssumptions = () => localStorage.setItem(LS_ASSUMPTIONS, JSON.stringify(assumptions));
  const saveOverrides = () => localStorage.setItem(LS_OVERRIDES, JSON.stringify(overrides));
  const saveRates = () => localStorage.setItem(LS_RATES, JSON.stringify(rateOverrides));
  const saveSelection = () => localStorage.setItem(LS_SELECTION, JSON.stringify([...selected]));

  // Effective rate set for a product: its pinned overrides win over the global sliders.
  function effRates(id) {
    const ov = rateOverrides[id];
    return ov ? Object.assign({}, assumptions, ov) : assumptions;
  }

  // ---- helpers ----
  const fmt = (n) => isFinite(n) ? n.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : "—";
  // All on-screen values are rounded to at most 1 decimal (display only).
  const fmt2 = (n) => isFinite(n) ? n.toLocaleString("en-IN", { minimumFractionDigits: 0, maximumFractionDigits: 1 }) : "—";
  const fmt1 = (n) => isFinite(n) ? Math.round(n * 10) / 10 : 0;
  const pct = (n) => isFinite(n) ? (n * 100).toFixed(1) + "%" : "—";
  function mround(x, m) { if (!m || m <= 0) return x; return Math.round(x / m) * m; }

  // ---- core pricing calc ----
  function compute(product) {
    const a = effRates(product.id);
    const ov = overrides[product.id] || {};
    // Weight defaults to the product's Item Master weight; an edit overrides it.
    const weight = (ov.weight != null && ov.weight !== "")
      ? Number(ov.weight) : (Number(product.weight) || 0);
    const mrp = (ov.mrp != null && ov.mrp !== "") ? Number(ov.mrp) : (Number(product.mrp) || 0);
    // GST is per-product (mapped from Product Master); editable override is a % (e.g. 18).
    const gstRate = (ov.gst != null && ov.gst !== "")
      ? Number(ov.gst) / 100
      : (product.gst != null ? Number(product.gst) : (a.gst_pct || 0.18));

    const cogs = Number(product.cogs) || 0;
    const grossCost = cogs * (1 + a.direct_labour_pct);
    const logistics = weight * a.logistics_rate;
    const cm1 = grossCost + logistics;

    const pool = SP_POOL_KEYS.reduce((s, k) => s + (a[k] || 0), 0);
    const denom = 1 - pool;
    const sp = denom > 0 ? cm1 / denom : 0;
    const roundedSP = mround(sp, a.round_to);
    const offer = roundedSP * (1 + gstRate);

    const sellingInc = sp * a.selling_incentives_pct;
    const travel = sp * a.travelling_pct;
    const cm2 = cm1 + sellingInc + travel;
    const employee = sp * a.employee_pct;
    const office = sp * a.office_pct;
    const pgFin = sp * a.pg_finance_pct;
    const ebitdaCost = cm2 + employee + office + pgFin;   // Total cost for EBITDA
    const ebitdaValue = sp * a.ebitda_pct;

    const discountRs = mrp > 0 ? mrp - offer : 0;
    const discountPct = mrp > 0 ? discountRs / mrp : 0;

    return {
      cogs, weight, mrp, gstRate, grossCost, logistics, cm1, sellingInc, travel, cm2,
      employee, office, pgFin, ebitdaCost, ebitdaValue, sp, roundedSP, offer,
      discountRs, discountPct, denom, pool
    };
  }

  // ---- assumptions controls ----
  function ctlDisplayValue(key, type) {
    const raw = assumptions[key];
    if (type === "pct") return +(raw * 100).toFixed(2);
    return +raw;
  }
  function setAssumptionFromControl(key, type, displayVal) {
    let v = parseFloat(displayVal);
    if (isNaN(v)) v = 0;
    assumptions[key] = (type === "pct") ? v / 100 : v;
  }

  function initControls() {
    document.querySelectorAll(".control").forEach((ctl) => {
      const key = ctl.dataset.key;
      const type = ctl.dataset.type;
      const range = ctl.querySelector('input[type=range]');
      const num = ctl.querySelector('input.num');
      const val = ctlDisplayValue(key, type);
      range.value = val; num.value = val;

      const onInput = (src) => {
        const v = src.value;
        range.value = v; num.value = v;
        setAssumptionFromControl(key, type, v);
        saveAssumptions();
        render();
      };
      range.addEventListener("input", () => onInput(range));
      num.addEventListener("input", () => onInput(num));
    });
  }
  function refreshControls() {
    document.querySelectorAll(".control").forEach((ctl) => {
      const key = ctl.dataset.key, type = ctl.dataset.type;
      const val = ctlDisplayValue(key, type);
      ctl.querySelector('input[type=range]').value = val;
      ctl.querySelector('input.num').value = val;
    });
  }

  // ---- advanced section toggle (collapsed by default) ----
  function initAdvancedToggle() {
    const btn = document.getElementById("advToggle");
    const panel = document.getElementById("advPanel");
    if (!btn || !panel) return;
    btn.addEventListener("click", () => {
      const open = panel.classList.toggle("hidden") === false;
      btn.setAttribute("aria-expanded", String(open));
      btn.querySelector(".chev").textContent = open ? "▾" : "▸";
    });
  }

  // ---- filters ----
  const catSelect = document.getElementById("catSelect");
  const subSelect = document.getElementById("subSelect");
  const searchBox = document.getElementById("searchBox");

  function initFilters() {
    catSelect.innerHTML = '<option value="">All categories</option>' +
      Object.keys(CATEGORIES).map(c => `<option value="${esc(c)}">${esc(c)}</option>`).join("");
    rebuildSubcats();
    catSelect.addEventListener("change", () => { rebuildSubcats(); render(); });
    subSelect.addEventListener("change", render);
    searchBox.addEventListener("input", render);
  }
  function rebuildSubcats() {
    const cat = catSelect.value;
    let subs = [];
    if (cat && CATEGORIES[cat]) subs = CATEGORIES[cat];
    else { const set = new Set(); Object.values(CATEGORIES).forEach(a => a.forEach(s => set.add(s))); subs = [...set].sort(); }
    subSelect.innerHTML = '<option value="">All subcategories</option>' +
      subs.map(s => `<option value="${esc(s)}">${esc(s)}</option>`).join("");
  }
  function filtered() {
    const cat = catSelect.value, sub = subSelect.value;
    const q = searchBox.value.trim().toLowerCase();
    return PRODUCTS.filter(p =>
      (!cat || p.category === cat) &&
      (!sub || p.subcategory === sub) &&
      (!q || p.name.toLowerCase().includes(q))
    );
  }

  // ---- rendering ----
  const tbody = document.getElementById("tableBody");
  const rowCount = document.getElementById("rowCount");
  const denomPill = document.getElementById("denomPill");
  const denomWarn = document.getElementById("denomWarn");

  function render() {
    const pool = SP_POOL_KEYS.reduce((s, k) => s + (assumptions[k] || 0), 0);
    const denom = 1 - pool;
    if (denomPill) {
      denomPill.textContent = (denom * 100).toFixed(1) + "%";
      denomPill.style.color = denom > 0 ? "var(--accent2)" : "var(--danger)";
    }
    if (denomWarn) denomWarn.classList.toggle("hidden", denom > 0);

    const rows = filtered();
    // Selected products always float to the top (stable within each group).
    rows.sort((x, y) => (selected.has(String(y.id)) ? 1 : 0) - (selected.has(String(x.id)) ? 1 : 0));
    const frag = document.createDocumentFragment();
    const MAX = 400;
    rows.slice(0, MAX).forEach(p => {
      const r = compute(p);
      const ov = overrides[p.id] || {};
      const tr = document.createElement("tr");
      const discClass = r.mrp > 0 ? (r.discountRs >= 0 ? "disc-pos" : "disc-neg") : "";
      const vbadge = (p.variants > 1) ? ` <span class="vbadge" title="${p.variants} SKUs share this COGS">×${p.variants}</span>` : "";
      const wval = fmt1((ov.weight != null && ov.weight !== "") ? Number(ov.weight) : (Number(p.weight) || 0));
      const skuInfo = (p.example && p.example !== p.name) ? ` · e.g. ${esc(p.example)}` : "";
      const isSel = selected.has(String(p.id));
      const pinned = rateOverrides[p.id] ? ` <span class="pinbadge" title="Custom rates pinned to this product">★ rates</span>` : "";
      const ebPct = +((effRates(p.id).ebitda_pct || 0) * 100).toFixed(1);
      const gstNow = (ov.gst != null && ov.gst !== "") ? Number(ov.gst) : Math.round(r.gstRate * 100);
      const gstSel = (gstNow === 18) ? 18 : 5;   // only the two valid brackets
      if (isSel) tr.className = "selrow";
      tr.innerHTML =
        `<td class="sticky-left"><div class="prow">` +
        `<input type="checkbox" class="rowsel" data-id="${p.id}" ${isSel ? "checked" : ""} aria-label="Select ${esc(p.name)}">` +
        `<div class="pinfo"><div class="pname" title="${esc(p.subcategory)}">${esc(p.subcategory)}${vbadge}${pinned}</div>` +
        `<div class="pcat">${esc(p.category)} · ${p.variants} SKU${p.variants > 1 ? "s" : ""}</div></div></div></td>` +
        `<td>${fmt2(r.cogs)}</td>` +
        `<td><input class="cell-edit" type="number" min="0" step="0.1" data-id="${p.id}" data-f="weight" value="${wval}" placeholder="0"></td>` +
        `<td>${fmt2(r.logistics)}</td>` +
        `<td>${fmt2(r.cm1)}</td>` +
        `<td>${fmt2(r.cm2)}</td>` +
        `<td><input class="cell-edit" type="number" min="0" step="0.5" data-id="${p.id}" data-f="ebitda" value="${ebPct}"></td>` +
        `<td class="sp">${fmt2(r.sp)}</td>` +
        `<td>${fmt(r.roundedSP)}</td>` +
        `<td><select class="cell-edit cell-sel" data-id="${p.id}" data-f="gst"><option value="5"${gstSel === 5 ? " selected" : ""}>5</option><option value="18"${gstSel === 18 ? " selected" : ""}>18</option></select></td>` +
        `<td class="offer">₹${fmt(r.offer)}</td>` +
        `<td><input class="cell-edit" type="number" min="0" step="10" data-id="${p.id}" data-f="mrp" value="${(ov.mrp != null && ov.mrp !== "") ? ov.mrp : (p.mrp || "")}" placeholder="—"></td>` +
        `<td class="${discClass}">${r.mrp > 0 ? pct(r.discountPct) : "—"}</td>` +
        `<td><button class="detail-btn" data-id="${p.id}">⋯</button></td>`;
      frag.appendChild(tr);
    });
    tbody.innerHTML = "";
    tbody.appendChild(frag);

    rowCount.textContent = rows.length > MAX
      ? `Showing first ${MAX} of ${rows.length} products — narrow the filter to see the rest.`
      : `${rows.length} product${rows.length === 1 ? "" : "s"}.`;
    syncSelAll(rows);
    updateSelBar();
  }

  // edit + detail handlers (event delegation)
  tbody.addEventListener("input", (e) => {
    const el = e.target;
    if (!el.classList.contains("cell-edit")) return;
    const id = el.dataset.id, f = el.dataset.f;
    if (f === "ebitda") {
      // EBITDA edits pin a per-product rate (stored as a fraction)
      const v = el.value === "" ? null : parseFloat(el.value);
      if (v == null || isNaN(v)) {
        if (rateOverrides[id]) {
          delete rateOverrides[id].ebitda_pct;
          if (Object.keys(rateOverrides[id]).length === 0) delete rateOverrides[id];
        }
      } else {
        rateOverrides[id] = rateOverrides[id] || {};
        rateOverrides[id].ebitda_pct = v / 100;
      }
      saveRates();
    } else {
      overrides[id] = overrides[id] || {};
      const v = el.value === "" ? null : parseFloat(el.value);
      overrides[id][f] = isNaN(v) ? null : v;
      saveOverrides();
    }
    // update just this row's derived cells without full re-render (keep focus)
    updateRow(el.closest("tr"), id);
  });
  tbody.addEventListener("click", (e) => {
    const btn = e.target.closest(".detail-btn");
    if (btn) openDrawer(btn.dataset.id);
  });
  tbody.addEventListener("change", (e) => {
    const cb = e.target;
    if (!cb.classList.contains("rowsel")) return;
    const id = String(cb.dataset.id);
    if (cb.checked) selected.add(id); else selected.delete(id);
    saveSelection();
    render();   // re-sort so selected rows float to the top
  });

  // ---- selection + per-product rate pinning ----
  const selBar = document.getElementById("selBar");
  const selCount = document.getElementById("selCount");
  const selAll = document.getElementById("selAll");

  function updateSelBar() {
    const n = selected.size;
    if (selBar) selBar.classList.toggle("hidden", n === 0);
    if (selCount) selCount.textContent = n + " product" + (n > 1 ? "s" : "") + " selected";
  }
  function syncSelAll(rows) {
    if (!selAll) return;
    const all = rows.length > 0 && rows.every(p => selected.has(String(p.id)));
    selAll.checked = all;
    selAll.indeterminate = !all && rows.some(p => selected.has(String(p.id)));
  }
  function applyRatesToSelected() {
    if (!selected.size) return;
    const snap = {};
    RATE_KEYS.forEach(k => { snap[k] = assumptions[k]; });
    selected.forEach(id => { rateOverrides[id] = Object.assign({}, snap); });
    saveRates(); render();
  }
  function resetSelectedRates() {
    selected.forEach(id => { delete rateOverrides[id]; });
    saveRates(); render();
  }
  function clearSelection() { selected.clear(); saveSelection(); render(); updateSelBar(); }

  function initSelection() {
    if (selAll) selAll.addEventListener("change", () => {
      const ids = filtered().map(p => String(p.id));
      if (selAll.checked) ids.forEach(id => selected.add(id));
      else ids.forEach(id => selected.delete(id));
      saveSelection();
      render();
    });
    const ap = document.getElementById("applyRatesBtn");
    const rs = document.getElementById("resetRatesBtn");
    const cl = document.getElementById("clearSelBtn");
    if (ap) ap.addEventListener("click", applyRatesToSelected);
    if (rs) rs.addEventListener("click", resetSelectedRates);
    if (cl) cl.addEventListener("click", clearSelection);
  }

  function updateRow(tr, id) {
    const p = PRODUCTS.find(x => String(x.id) === String(id));
    if (!p || !tr) return;
    const r = compute(p);
    const tds = tr.children;
    tds[3].textContent = fmt2(r.logistics);
    tds[4].textContent = fmt2(r.cm1);
    tds[5].textContent = fmt2(r.cm2);
    // tds[6] = EBITDA input (left as typed)
    tds[7].textContent = fmt2(r.sp);
    tds[8].textContent = fmt(r.roundedSP);
    // tds[9] = GST input (left as-is); offer is tds[10]
    tds[10].textContent = "₹" + fmt(r.offer);
    const discTd = tds[12];
    discTd.className = r.mrp > 0 ? (r.discountRs >= 0 ? "disc-pos" : "disc-neg") : "";
    discTd.textContent = r.mrp > 0 ? pct(r.discountPct) : "—";
  }

  // ---- detail drawer ----
  const drawer = document.getElementById("drawer");
  const overlay = document.getElementById("overlay");
  let drawerProductId = null;
  function openDrawer(id) {
    const p = PRODUCTS.find(x => String(x.id) === String(id));
    if (!p) return;
    drawerProductId = id;
    const r = compute(p);
    const a = effRates(p.id);
    const pinned = !!rateOverrides[p.id];
    document.getElementById("drawerTitle").textContent = p.name;
    const row = (label, val, cls = "") => `<div class="wf-row ${cls}"><span>${label}</span><span class="v">${val}</span></div>`;
    document.getElementById("drawerBody").innerHTML =
      `<div class="wf-row sub"><span>${esc(p.category)} · ${esc(p.subcategory)}</span><span></span></div>` +
      (pinned ? `<div class="wf-row sub"><span>★ custom rates pinned to this product</span><span></span></div>` : "") +
      (p.variants > 1 ? `<div class="wf-row sub"><span>${p.variants} SKUs share this COGS</span><span></span></div>` : "") +
      (p.example ? `<div class="wf-row sub"><span>e.g. ${esc(p.example)}</span><span></span></div>` : "") +
      (p.matched_family
        ? `<div class="wf-row sub"><span>Weight from “${esc(p.matched_family)}”</span><span>${fmt2(r.weight)} kg</span></div>`
        : `<div class="wf-row sub"><span>Weight not auto-matched — editable in table</span><span>${fmt2(r.weight)} kg</span></div>`) +
      `<div class="wf-section">Cost build-up</div>` +
      row("COGS (col G)", "₹" + fmt2(r.cogs)) +
      row(`Direct Labour (${pct(a.direct_labour_pct)})`, "₹" + fmt2(r.grossCost - r.cogs)) +
      row("Total cost for Gross Profit", "₹" + fmt2(r.grossCost), "total") +
      row(`Forward Logistics (${fmt2(r.weight)}kg × ₹${a.logistics_rate})`, "₹" + fmt2(r.logistics)) +
      row("Total cost for CM1", "₹" + fmt2(r.cm1), "total") +
      `<div class="wf-section">Margin pool (% of SP)</div>` +
      row(`Selling Incentives (${pct(a.selling_incentives_pct)})`, "₹" + fmt2(r.sellingInc)) +
      row(`Travelling & Event (${pct(a.travelling_pct)})`, "₹" + fmt2(r.travel)) +
      row("Total cost for CM2", "₹" + fmt2(r.cm2), "total") +
      row(`Employee Cost (${pct(a.employee_pct)})`, "₹" + fmt2(r.employee)) +
      row(`Office Overheads (${pct(a.office_pct)})`, "₹" + fmt2(r.office)) +
      row(`PG / Finance (${pct(a.pg_finance_pct)})`, "₹" + fmt2(r.pgFin)) +
      row("Total Cost for EBITDA", "₹" + fmt2(r.ebitdaCost), "total") +
      row(`EBITDA value (${pct(a.ebitda_pct)})`, "₹" + fmt2(r.ebitdaValue)) +
      `<div class="wf-section">Pricing output</div>` +
      row("Estimated SP (ex-GST)", "₹" + fmt2(r.sp), "total") +
      row("Rounded SP", "₹" + fmt(r.roundedSP)) +
      row(`GST (${pct(r.gstRate)})`, "₹" + fmt2(r.offer - r.roundedSP)) +
      row("Offer Price (incl GST)", "₹" + fmt(r.offer), "total") +
      (r.mrp > 0 ? row("MRP", "₹" + fmt(r.mrp)) + row("Discount", "₹" + fmt2(r.discountRs) + " (" + pct(r.discountPct) + ")") : "");
    drawer.classList.remove("hidden");
    overlay.classList.remove("hidden");
  }
  function closeDrawer() { drawer.classList.add("hidden"); overlay.classList.add("hidden"); }
  document.getElementById("drawerClose").addEventListener("click", closeDrawer);
  overlay.addEventListener("click", closeDrawer);

  // Download the open product's breakdown as a PNG "slip" (rendered on a canvas).
  function downloadBreakdown() {
    const p = PRODUCTS.find(x => String(x.id) === String(drawerProductId));
    if (!p) return;
    const r = compute(p), a = effRates(p.id);
    const money = (v) => "₹" + (Number(v) || 0).toLocaleString("en-IN", { minimumFractionDigits: 0, maximumFractionDigits: 1 });
    const items = [{ t: "sub", label: `${p.category} · ${p.subcategory}` }];
    if (p.example) items.push({ t: "sub", label: `e.g. ${p.example}` });
    items.push({ t: "sub", label: `Weight: ${fmt1(r.weight)} kg${p.matched_family ? ` (from "${p.matched_family}")` : ""}` });
    items.push({ t: "sec", label: "Cost build-up" });
    items.push({ t: "row", label: "COGS", val: r.cogs });
    items.push({ t: "row", label: `Direct Labour (${pct(a.direct_labour_pct)})`, val: r.grossCost - r.cogs });
    items.push({ t: "tot", label: "Total cost for Gross Profit", val: r.grossCost });
    items.push({ t: "row", label: `Forward Logistics (${fmt1(r.weight)}kg × ₹${a.logistics_rate})`, val: r.logistics });
    items.push({ t: "tot", label: "Total cost for CM1", val: r.cm1 });
    items.push({ t: "sec", label: "Margin pool (% of SP)" });
    items.push({ t: "row", label: `Selling Incentives (${pct(a.selling_incentives_pct)})`, val: r.sellingInc });
    items.push({ t: "row", label: `Travelling & Event (${pct(a.travelling_pct)})`, val: r.travel });
    items.push({ t: "tot", label: "Total cost for CM2", val: r.cm2 });
    items.push({ t: "row", label: `Employee Cost (${pct(a.employee_pct)})`, val: r.employee });
    items.push({ t: "row", label: `Office Overheads (${pct(a.office_pct)})`, val: r.office });
    items.push({ t: "row", label: `PG / Finance (${pct(a.pg_finance_pct)})`, val: r.pgFin });
    items.push({ t: "tot", label: "Total Cost for EBITDA", val: r.ebitdaCost });
    items.push({ t: "row", label: `EBITDA value (${pct(a.ebitda_pct)})`, val: r.ebitdaValue });
    items.push({ t: "sec", label: "Pricing output" });
    items.push({ t: "tot", label: "Estimated SP (ex-GST)", val: r.sp, color: "#0f9d6b" });
    items.push({ t: "row", label: "Rounded SP", val: r.roundedSP });
    items.push({ t: "row", label: `GST (${pct(r.gstRate)})`, val: r.offer - r.roundedSP });
    items.push({ t: "tot", label: "Offer Price (incl GST)", val: r.offer, color: "#1551d6" });
    if (r.mrp > 0) {
      items.push({ t: "row", label: "MRP", val: r.mrp });
      items.push({ t: "row", label: `Discount (${pct(r.discountPct)})`, val: r.discountRs });
    }
    const W = 640, pad = 28, HEAD = 72, FOOT = 36, FONT = "'Segoe UI', Arial, sans-serif";
    let bodyH = 16;
    items.forEach(it => { bodyH += it.t === "sub" ? 22 : it.t === "sec" ? 34 : 30; });
    const H = HEAD + bodyH + FOOT, scale = 2;
    const cv = document.createElement("canvas");
    cv.width = W * scale; cv.height = H * scale;
    const ctx = cv.getContext("2d");
    ctx.scale(scale, scale);
    ctx.textBaseline = "middle";
    ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = "#102a4d"; ctx.fillRect(0, 0, W, HEAD);
    ctx.textAlign = "left"; ctx.fillStyle = "#ffffff";
    let fs = 22; ctx.font = `800 ${fs}px ${FONT}`;
    while (ctx.measureText(p.name).width > W - 2 * pad && fs > 12) { fs -= 1; ctx.font = `800 ${fs}px ${FONT}`; }
    ctx.fillText(p.name, pad, 30);
    ctx.font = `600 12px ${FONT}`; ctx.fillStyle = "#9db7e0";
    ctx.fillText("Frido Pricing Builder — price breakdown", pad, 52);
    let y = HEAD + 16;
    items.forEach(it => {
      if (it.t === "sub") {
        ctx.textAlign = "left"; ctx.font = `600 12.5px ${FONT}`; ctx.fillStyle = "#5b6b82";
        ctx.fillText(it.label, pad, y); y += 22;
      } else if (it.t === "sec") {
        y += 8; ctx.textAlign = "left"; ctx.font = `800 11px ${FONT}`; ctx.fillStyle = "#1e6bff";
        ctx.fillText(it.label.toUpperCase(), pad, y); y += 12;
        ctx.strokeStyle = "#d7e0ec"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(W - pad, y); ctx.stroke(); y += 14;
      } else {
        const tot = it.t === "tot";
        ctx.textAlign = "left"; ctx.font = `${tot ? 800 : 600} ${tot ? 15 : 14}px ${FONT}`;
        ctx.fillStyle = tot ? (it.color || "#10243f") : "#46586f";
        ctx.fillText(it.label, pad, y);
        ctx.textAlign = "right"; ctx.fillStyle = tot ? (it.color || "#10243f") : "#10243f";
        ctx.fillText(money(it.val), W - pad, y);
        y += 9; ctx.strokeStyle = "#eef2f7"; ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(W - pad, y); ctx.stroke(); y += 21;
      }
    });
    ctx.textAlign = "left"; ctx.font = `500 11px ${FONT}`; ctx.fillStyle = "#94a2bd";
    ctx.fillText("Generated " + new Date().toLocaleString("en-IN"), pad, H - 18);
    cv.toBlob((blob) => {
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = (p.name || "product").replace(/[^a-z0-9]+/gi, "_") + "_breakdown.png";
      link.click();
      URL.revokeObjectURL(url);
    }, "image/png");
  }
  const dlBtn = document.getElementById("drawerDownload");
  if (dlBtn) dlBtn.addEventListener("click", downloadBreakdown);

  // ---- reset + export ----
  document.getElementById("resetBtn").addEventListener("click", () => {
    assumptions = Object.assign({}, DEFAULTS);
    saveAssumptions(); refreshControls(); render();
  });
  document.getElementById("exportBtn").addEventListener("click", exportCSV);

  function exportCSV() {
    // Export only the selected products; if none are selected, export the current view.
    // Same 17 columns as before; the EBITDA % cell drives Est SP via a live Excel formula.
    const all = filtered();
    const rows = selected.size ? all.filter(p => selected.has(String(p.id))) : all;
    if (selected.size && rows.length === 0) { alert("No selected products in the current view."); return; }
    const head = ["Category", "Subcategory", "Product", "SKUs", "COGS", "Weight(kg)", "Fwd Logistics",
      "CM1 Cost", "CM2 Cost", "EBITDA %", "Est SP (ex-GST)", "Rounded SP", "GST %", "Offer (incl GST)", "MRP", "Discount Rs", "Discount %"];
    const lines = [head.join(",")];
    const num = (x) => +(+x || 0).toFixed(6);
    rows.forEach((p, i) => {
      const r = compute(p);
      const a = effRates(p.id);
      const R = i + 2;   // Excel row (row 1 = header)
      const ebPct = +((a.ebitda_pct || 0) * 100).toFixed(1);
      const pool = num((a.selling_incentives_pct || 0) + (a.travelling_pct || 0) + (a.employee_pct || 0) + (a.office_pct || 0) + (a.pg_finance_pct || 0));
      const sellTravel = num((a.selling_incentives_pct || 0) + (a.travelling_pct || 0));
      const round = num(a.round_to || 0);
      const cells = [
        p.category, p.subcategory, p.name, p.variants || 1,
        r.cogs.toFixed(2), r.weight, r.logistics.toFixed(2), r.cm1.toFixed(2),
        `=H${R}+K${R}*${sellTravel}`,                                  // CM2 (formula)
        ebPct + "%",                                                   // EBITDA % (editable driver)
        `=IF((1-${pool}-J${R})>0,H${R}/(1-${pool}-J${R}),0)`,          // Est SP  <- EBITDA formula
        round > 0 ? `=MROUND(K${R},${round})` : `=K${R}`,             // Rounded SP
        Math.round(r.gstRate * 100) + "%",                            // GST %
        `=L${R}*(1+M${R})`,                                           // Offer (incl GST)
        r.mrp || "",                                                  // MRP
        r.mrp > 0 ? `=IF(O${R}>0,O${R}-N${R},"")` : "",               // Discount Rs
        r.mrp > 0 ? `=IF(O${R}>0,P${R}/O${R},"")` : "",               // Discount %
      ];
      lines.push(cells.map(csvCell).join(","));
    });
    const blob = new Blob([lines.join("\n")], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url; link.download = "frido_pricing.csv"; link.click();
    URL.revokeObjectURL(url);
  }
  function csvCell(v) { const s = String(v); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }
  function esc(s) { return String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

  // ---- boot ----
  initControls();
  initAdvancedToggle();
  initFilters();
  initSelection();
  render();
})();
