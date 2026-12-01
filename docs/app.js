const esc = (s) => String(s ?? "")
  .replace(/&/g, "&amp;")
  .replace(/</g, "&lt;")
  .replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;");

let DATA = null;
let activeDataset = "2a";
let checkedIds = new Set();

async function init() {
  const res = await fetch("data.json");
  DATA = await res.json();
  renderHero();
  renderKpis();
  renderPrisma();
  renderDbBars();
  renderYearChart();
  setupTrendTabs();
  renderHeatmap();
  renderTier2aStats();
  renderAdjTable();
  renderComparisonTable();
  setupExplorer();
  renderStandards();
  renderChecklist();
  setupLightbox();
}

function renderHero() {
  document.getElementById("paper-title").textContent = DATA.meta.title;
  document.getElementById("affiliation").textContent = `${DATA.meta.affiliation} • Retrieval cutoff: ${DATA.meta.cutoff}`;
  document.getElementById("repo-link").href = DATA.meta.repo_url;
  const ab = document.getElementById("authors-block");
  ab.innerHTML = DATA.meta.authors.map((a) => `
    <span class="author-item">
      <strong>${esc(a.name)}</strong>${a.role === "Corresponding Author" ? "*" : ""}
      <a class="orcid-tag" href="https://orcid.org/${esc(a.orcid)}" target="_blank" rel="noopener">ORCID ${esc(a.orcid)}</a>
    </span>
  `).join("");
}

function renderKpis() {
  const p = DATA.prisma;
  const t1 = DATA.tier1;
  const rec = DATA.recall;
  const t2a = DATA.tier2a_stats;
  const t2b = DATA.tier2b_stats;
  const growth = (t1.by_year["2026"] / t1.by_year["2019"]).toFixed(1);
  const kpis = [
    { val: p.total_raw.toLocaleString(), lbl: "Raw Records Retrieved", sub: "OpenAlex 19,789 | Crossref 15,000 | DOAJ 3,178 | EPMC 1,020", cls: "" },
    { val: p.unique_screened.toLocaleString(), lbl: "Unique Records Screened", sub: `${p.duplicates_removed_total.toLocaleString()} duplicates & ${p.removed_missing_doi + p.removed_short_title} invalid removed`, cls: "" },
    { val: t1.n.toLocaleString(), lbl: "Tier-1 Eligible Studies", sub: `${growth}× growth (2019–2026*) • 66.1% single-DB exclusive`, cls: "emerald" },
    { val: `${rec.new_recall_pct}%`, lbl: "Benchmark Recall (4 DBs)", sub: `Up from ${rec.old_recall_pct}% • 103/103 (100%) Tier-2a seed capture`, cls: "emerald" },
    { val: `${t2a.strong_pct}%`, lbl: "Tier-2a Strong Isolation", sub: `42/86 primaries • 18.6% weak splits • 9.3% online/vehicle`, cls: "amber" },
    { val: `${t2b.mechanical_precision_pct}%`, lbl: "Tier-2b Precision (n=100)", sub: `47/62 evidence-bearing • Strong: ${t2b.strong_among_det_prim} det. (p=${t2b.fisher_vs_tier2a_strong_det_p})`, cls: "amber" },
  ];
  document.getElementById("kpi-grid").innerHTML = kpis.map((k) => `
    <div class="kpi-card ${k.cls}">
      <div class="kpi-val">${esc(k.val)}</div>
      <div class="kpi-lbl">${esc(k.lbl)}</div>
      <div class="kpi-sub">${esc(k.sub)}</div>
    </div>
  `).join("");
}

function renderPrisma() {
  const p = DATA.prisma;
  const sc = p.excluded_scope_breakdown;
  const steps = [
    {
      title: "Identification across 4 databases",
      num: `n = ${p.total_raw.toLocaleString()}`,
      sub: `OpenAlex (${p.raw_by_db.OpenAlex.toLocaleString()}), Crossref (${p.raw_by_db.Crossref.toLocaleString()}), DOAJ (${p.raw_by_db.DOAJ.toLocaleString()}), Europe PMC (${p.raw_by_db.EuropePMC.toLocaleString()})`,
      excl: `Removed pre-screen: ${p.removed_missing_doi} missing DOI, ${p.removed_short_title} short titles (<20 chars), ${p.duplicates_removed_total.toLocaleString()} duplicates`
    },
    {
      title: "Unique records screened uniformly",
      num: `n = ${p.unique_screened.toLocaleString()}`,
      sub: `Deduplicated across all four indices from ${p.valid_pre_dedupe.toLocaleString()} valid DOI records`,
      excl: `Excluded at Stage 1 title gate (lacked battery + ML term pair): n = ${p.excluded_title_gate.toLocaleString()}`
    },
    {
      title: "Title-relevant candidates retained",
      num: `n = ${p.retained_after_title_gate.toLocaleString()}`,
      sub: "Passed through Stage 2 venue and publication-type filter",
      excl: `Excluded at Stage 2 non-journal filter (proceedings, preprints, chapters): n = ${p.excluded_venue_or_type.toLocaleString()}`
    },
    {
      title: "Peer-reviewed journal articles in BMS screen",
      num: `n = ${p.retained_after_venue_screen.toLocaleString()}`,
      sub: "Deterministic Stage 3 BMS-boundary & classical non-ML screening",
      excl: `Excluded out-of-scope / non-ML (n = ${p.excluded_scope.toLocaleString()}): Materials/chem (${sc["scope screening: materials_chem"]}), Grid PE (${sc["scope screening: grid_infra_pe"]}), Pure classical non-ML (${sc["scope screening: pure_classical_non_ml"]}), Grid storage (${sc["scope screening: grid_or_other_storage"]}), Non-Li (${sc["scope screening: non_li_battery"]}), Errata (${sc["scope screening: erratum/correction/editorial"]})`
    },
    {
      title: "Tier 1 Multi-Database Eligible Scoping Corpus",
      num: `n = ${p.tier1_eligible.toLocaleString()}`,
      sub: `Feeds Adjudicated Tier 2a (n = 103: 86 prim. + 17 rev.) and Stratified Tier 2b (n = 100)`,
      final: true
    }
  ];
  document.getElementById("prisma-cascade").innerHTML = steps.map((s) => `
    <div class="cascade-step ${s.final ? "final" : ""}">
      <div class="cascade-top"><span>${esc(s.title)}</span><span class="cascade-num">${esc(s.num)}</span></div>
      <div class="cascade-sub">${esc(s.sub)}</div>
      ${s.excl ? `<div class="cascade-excl">${esc(s.excl)}</div>` : ""}
    </div>
  `).join("");
}

function renderDbBars() {
  const t1 = DATA.tier1;
  const dbs = [
    { key: "OpenAlex", name: "OpenAlex (authenticated cursor=*)" },
    { key: "Crossref", name: "Crossref (30 queries × 5 passes incl. 2024)" },
    { key: "DOAJ", name: "DOAJ (year-sliced 2019–2026)" },
    { key: "EuropePMC", name: "Europe PMC (cursorMark XML/core)" },
  ];
  document.getElementById("db-bars").innerHTML = dbs.map((d) => {
    const anyC = t1.by_db_any[d.key];
    const onlyC = t1.by_db_only[d.key];
    const overlapC = anyC - onlyC;
    const anyPct = ((100 * anyC) / t1.n).toFixed(1);
    const onlyPct = ((100 * onlyC) / t1.n).toFixed(1);
    const ovPct = ((100 * overlapC) / t1.n).toFixed(1);
    return `
      <div>
        <div class="bar-item-head">
          <span>${esc(d.name)}</span>
          <span>${anyC.toLocaleString()} (${anyPct}%) &bull; ${onlyC.toLocaleString()} exclusive (${onlyPct}%)</span>
        </div>
        <div class="bar-track" title="Solid cobalt: DB-exclusive | Teal: multi-DB overlap">
          <div class="bar-fill blue" style="width:${onlyPct}%"></div>
          <div class="bar-fill teal" style="width:${ovPct}%"></div>
        </div>
      </div>
    `;
  }).join("");
  document.getElementById("db-note").innerHTML = `<strong>Single-database exclusivity:</strong> ${t1.single_db_only.toLocaleString()} of ${t1.n.toLocaleString()} eligible studies (<strong>${((100 * t1.single_db_only) / t1.n).toFixed(1)}%</strong>) are indexed by only one of the four databases — proving no single-database query captures the literature.`;
}

function renderYearChart() {
  const byY = DATA.tier1.by_year;
  const years = Object.keys(byY).sort();
  const vals = years.map((y) => byY[y]);
  const maxV = Math.max(...vals);
  const w = 540, h = 235, padL = 42, padB = 30, padT = 26, bw = 42, gap = 18;
  const bars = years.map((y, idx) => {
    const v = byY[y];
    const bh = Math.round(((h - padB - padT) * v) / maxV);
    const x = padL + idx * (bw + gap);
    const yPos = h - padB - bh;
    const lbl = y === "2026" ? "2026*" : y;
    return `
      <g>
        <rect x="${x}" y="${yPos}" width="${bw}" height="${bh}" rx="4" fill="#2563EB" opacity="0.9">
          <title>${lbl}: ${v.toLocaleString()} eligible studies</title>
        </rect>
        <text x="${x + bw / 2}" y="${yPos - 6}" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A">${v.toLocaleString()}</text>
        <text x="${x + bw / 2}" y="${h - 10}" text-anchor="middle" font-size="11" fill="#475569">${lbl}</text>
      </g>
    `;
  }).join("");
  document.getElementById("year-chart").innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="Tier 1 annual publications 2019 to 2026">
      <line x1="${padL - 6}" y1="${h - padB}" x2="${w - 10}" y2="${h - padB}" stroke="#94A3B8" stroke-width="1" />
      ${bars}
    </svg>
  `;
}

function setupTrendTabs() {
  const btns = document.querySelectorAll("[data-trend-tab]");
  const renderTab = (tab) => {
    const t1 = DATA.tier1;
    const body = document.getElementById("trend-tab-body");
    if (tab === "functions") {
      const entries = Object.entries(t1.func_counts).sort((a, b) => b[1] - a[1]);
      body.innerHTML = `<div class="bar-list">${entries.map(([k, v]) => {
        const pct = ((100 * v) / t1.n).toFixed(1);
        return `<div><div class="bar-item-head"><span>${esc(k)}</span><span>${v.toLocaleString()} (${pct}%)</span></div><div class="bar-track"><div class="bar-fill blue" style="width:${pct}%"></div></div></div>`;
      }).join("")}</div><div class="mini-note">Non-exclusive title tagging attaches &ge;1 BMS function to <strong>${t1.n_tagged_func.toLocaleString()} (73.0%)</strong> records; the SOC/SOH/RUL estimation union spans <strong>${t1.n_est_union.toLocaleString()} (58.4%)</strong>. Only <strong>${t1.n_fleet_title} (1.7%)</strong> titles target fleets and <strong>${t1.n_pack_title} (2.4%)</strong> target packs.</div>`;
    } else if (tab === "themes") {
      const entries = Object.entries(t1.theme_counts).sort((a, b) => b[1] - a[1]);
      body.innerHTML = `<div class="bar-list">${entries.map(([k, v]) => {
        const pct = ((100 * v) / t1.n).toFixed(1);
        return `<div><div class="bar-item-head"><span>${esc(k)}</span><span>${v.toLocaleString()} (${pct}%)</span></div><div class="bar-track"><div class="bar-fill emerald" style="width:${Math.min(100, Number(pct) * 7)}%"></div></div></div>`;
      }).join("")}</div><div class="mini-note">Open-access metadata covers <strong>${t1.n_oa.toLocaleString()} (51.2%)</strong> records; indexed abstracts are present for <strong>${t1.n_with_abstract.toLocaleString()} (61.6%)</strong>.</div>`;
    } else {
      body.innerHTML = `<table class="data-table"><thead><tr><th>#</th><th>Journal</th><th>Tier-1 Papers</th></tr></thead><tbody>${t1.top_journals.map(([j, c], idx) => `<tr><td>${idx + 1}</td><td>${esc(j)}</td><td><strong>${c.toLocaleString()}</strong></td></tr>`).join("")}</tbody></table>`;
    }
  };
  btns.forEach((b) => {
    b.addEventListener("click", () => {
      btns.forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      renderTab(b.dataset.trendTab);
    });
  });
  renderTab("functions");
}

function renderHeatmap() {
  const hm = DATA.heatmap;
  const maxVal = Math.max(...hm.rows.flatMap((r) => r.counts));
  const head = `<tr><th>BMS Function (Primary)</th>${hm.methods.map((m) => `<th>${esc(m.replace(" learning", "").replace(" / domain adaptation", ""))}</th>`).join("")}<th>Total</th></tr>`;
  const rows = hm.rows.map((r) => `
    <tr>
      <td class="area-cell">${esc(r.area)}</td>
      ${r.counts.map((c, ci) => {
        const alpha = c === 0 ? 0.04 : 0.14 + 0.72 * (c / maxVal);
        const fg = alpha > 0.55 ? "#FFFFFF" : "#0F172A";
        const bg = `rgba(37, 99, 235, ${alpha.toFixed(2)})`;
        const mg = hm.methods[ci];
        return `<td><button class="hm-cell-btn" style="background:${bg};color:${fg}" data-area="${esc(r.area)}" data-mg="${esc(mg)}" title="Click to filter Tier-2a Explorer">${c}</button></td>`;
      }).join("")}
      <td><strong>${r.total}</strong></td>
    </tr>
  `).join("");
  document.getElementById("heatmap-wrap").innerHTML = `<table class="hm-table"><thead>${head}</thead><tbody>${rows}</tbody></table>`;
  document.querySelectorAll(".hm-cell-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (Number(btn.textContent) === 0) return;
      switchToExplorerFiltered(btn.dataset.area, btn.dataset.mg);
    });
  });
}

function renderTier2aStats() {
  const s = DATA.tier2a_stats;
  const rigor = [
    { lbl: "Strong isolation (cross-cell/chem/domain, online)", cnt: s.strong_count, tot: s.n_primary, cls: "emerald" },
    { lbl: "Weak trajectory-leaking splits (within-cell / k-fold)", cnt: s.weak_count, tot: s.n_primary, cls: "red" },
    { lbl: "Experimental hardware / simulation without split isolation", cnt: s.n_primary - s.strong_count - s.weak_count, tot: s.n_primary, cls: "amber" },
    { lbl: "Online or real-vehicle/fleet validation", cnt: s.online_count, tot: s.n_primary, cls: "blue" },
    { lbl: "Private laboratory data (self-lab + EIS)", cnt: s.private_lab_count, tot: s.n_primary, cls: "slate" },
    { lbl: "Concentrated on 3 public benchmarks (MATR, NASA, CALCE)", cnt: s.three_bench_count, tot: s.n_primary, cls: "amber" },
  ];
  document.getElementById("rigor-bars").innerHTML = rigor.map((x) => {
    const pct = ((100 * x.cnt) / x.tot).toFixed(1);
    return `<div><div class="bar-item-head"><span>${esc(x.lbl)}</span><span>${x.cnt}/${x.tot} (${pct}%)</span></div><div class="bar-track"><div class="bar-fill ${x.cls}" style="width:${pct}%"></div></div></div>`;
  }).join("");

  const pi = s.pi_vs_other_proto;
  const sym = s.sensitivity_symmetric;
  const s2w = s.sensitivity_strong_to_weak;
  document.getElementById("sensitivity-list").innerHTML = `
    <li><strong>Physics-informed vs. peers (protocol-only):</strong> ${pi.pi_strong}/${pi.pi_total} (<strong>36.4%</strong>) vs. ${pi.other_strong}/${pi.other_total} (<strong>53.1%</strong>), Fisher's exact <code>OR = 0.50</code>, 95% CI [0.16, 1.51], <code>p = ${pi.p}</code>.</li>
    <li><strong>Statistical power MDE (80% power, &alpha;=0.05):</strong> Sample size n=22 vs 64 can detect only large gaps (&ge;+33 or &le;&minus;34 percentage points); non-significance does not establish equivalence.</li>
    <li><strong>Two-round IRR (&kappa;):</strong> Raised from Round-1 validation <code>&kappa; = 0.48</code> to Round-2 <code>&kappa; = 0.92–1.00</code> under Codebook v1.1.</li>
    <li><strong>Monte Carlo label-noise bounds (4,000 draws):</strong> Symmetric flipping bounds Tier-2a strong share at <strong>${sym.share_95pct[0]}%–${sym.share_95pct[1]}%</strong> (${sym.count_95pct[0]}–${sym.count_95pct[1]} studies); directional strong-to-weak fallback lowers it to <strong>${s2w.share_95pct[0]}%–${s2w.share_95pct[1]}%</strong> (${s2w.count_95pct[0]}–${s2w.count_95pct[1]} studies).</li>
  `;
}

function renderAdjTable() {
  const rows = DATA.adjudication_log.map((a) => `
    <tr>
      <td><a class="doi-link" href="https://doi.org/${esc(a.doi)}" target="_blank" rel="noopener">${esc(a.doi)}</a></td>
      <td>${esc(Object.entries(a.before).map(([k, v]) => `${k}=${v}`).join("; "))}</td>
      <td><strong>${esc(Object.entries(a.after).map(([k, v]) => `${k}=${v}`).join("; "))}</strong></td>
      <td>${esc(a.reason)}</td>
    </tr>
  `).join("");
  document.getElementById("adj-table-wrap").innerHTML = `<table class="data-table"><thead><tr><th>DOI</th><th>Original Coding</th><th>Adjudicated Coding</th><th>Verification Evidence</th></tr></thead><tbody>${rows}</tbody></table>`;
}

function renderComparisonTable() {
  const rows = DATA.comparison.map((c) => `
    <tr>
      <td><strong>${esc(c.metric)}</strong></td>
      <td>${esc(c.t2a)}</td>
      <td>${esc(c.t2b)}</td>
      <td><code>${esc(c.p)}</code></td>
    </tr>
  `).join("");
  document.getElementById("comparison-table").innerHTML = `
    <thead><tr><th>Audit Metric</th><th>Adjudicated Tier 2a (n = 86 prim.)</th><th>Stratified Tier 2b (n = 40 in-scope prim. from 62 w/ evidence)</th><th>Fisher p-value</th></tr></thead>
    <tbody>${rows}</tbody>
  `;
}

function setupExplorer() {
  const b2a = document.getElementById("btn-ds-2a");
  const b2b = document.getElementById("btn-ds-2b");
  b2a.addEventListener("click", () => {
    activeDataset = "2a";
    b2a.classList.add("active");
    b2b.classList.remove("active");
    renderExplorerControls();
    renderExplorerRows();
  });
  b2b.addEventListener("click", () => {
    activeDataset = "2b";
    b2b.classList.add("active");
    b2a.classList.remove("active");
    renderExplorerControls();
    renderExplorerRows();
  });
  renderExplorerControls();
  renderExplorerRows();
}

function switchToExplorerFiltered(area, methodGroup) {
  activeDataset = "2a";
  document.getElementById("btn-ds-2a").classList.add("active");
  document.getElementById("btn-ds-2b").classList.remove("active");
  renderExplorerControls(area, methodGroup);
  renderExplorerRows();
  document.getElementById("explorer").scrollIntoView({ behavior: "smooth" });
}

function renderExplorerControls(presetArea = "", presetMg = "") {
  const ctrl = document.getElementById("explorer-controls");
  if (activeDataset === "2a") {
    const areas = [...new Set(DATA.tier2a_items.map((x) => x.area))].sort();
    const mgs = [...new Set(DATA.tier2a_items.map((x) => x.method_group))].sort();
    const vtiers = [["strong", "Strong Isolation"], ["weak", "Weak Split (Leak Risk)"], ["env", "Hardware / Sim Env."], ["review", "Review"]];
    ctrl.innerHTML = `
      <input id="f-q" class="filter-input" type="search" placeholder="Search title, DOI, authors, journal..." />
      <select id="f-area" class="filter-select"><option value="">All BMS Functions</option>${areas.map((a) => `<option ${a === presetArea ? "selected" : ""} value="${esc(a)}">${esc(a)}</option>`).join("")}</select>
      <select id="f-mg" class="filter-select"><option value="">All Method Groups</option>${mgs.map((m) => `<option ${m === presetMg ? "selected" : ""} value="${esc(m)}">${esc(m)}</option>`).join("")}</select>
      <select id="f-vt" class="filter-select"><option value="">All Validation Tiers</option>${vtiers.map(([k, l]) => `<option value="${k}">${l}</option>`).join("")}</select>
      <button id="f-reset" class="btn btn-outline btn-sm">Clear Filters</button>
    `;
  } else {
    const scopes = ["in-scope", "out-of-scope", "unverified-title-only"];
    const evs = ["full-text", "abstract-only", "title-only (paywalled)"];
    const areas = [...new Set(DATA.tier2b_items.map((x) => x.area))].sort();
    ctrl.innerHTML = `
      <input id="f-q" class="filter-input" type="search" placeholder="Search title, DOI, journal, note..." />
      <select id="f-scope" class="filter-select"><option value="">All Scope Status</option>${scopes.map((s) => `<option value="${s}">${s}</option>`).join("")}</select>
      <select id="f-ev" class="filter-select"><option value="">All Evidence Access</option>${evs.map((e) => `<option value="${e}">${e}</option>`).join("")}</select>
      <select id="f-area" class="filter-select"><option value="">All BMS Strata</option>${areas.map((a) => `<option value="${esc(a)}">${esc(a)}</option>`).join("")}</select>
      <button id="f-reset" class="btn btn-outline btn-sm">Clear Filters</button>
    `;
  }
  ctrl.querySelectorAll("input, select").forEach((el) => el.addEventListener("input", renderExplorerRows));
  document.getElementById("f-reset").addEventListener("click", () => {
    renderExplorerControls();
    renderExplorerRows();
  });
}

function badgeForTier(tier, label) {
  const cls = {
    strong: "badge-strong",
    weak: "badge-weak",
    env: "badge-env",
    unreported: "badge-unreported",
    review: "badge-review",
  }[tier] || "badge-unreported";
  return `<span class="badge ${cls}">${esc(label)}</span>`;
}

function renderExplorerRows() {
  const q = (document.getElementById("f-q")?.value || "").trim().toLowerCase();
  const wrap = document.getElementById("explorer-table-wrap");
  if (activeDataset === "2a") {
    const area = document.getElementById("f-area").value;
    const mg = document.getElementById("f-mg").value;
    const vt = document.getElementById("f-vt").value;
    const filtered = DATA.tier2a_items.filter((r) => {
      if (area && r.area !== area) return false;
      if (mg && r.method_group !== mg) return false;
      if (vt && r.valid_tier !== vt) return false;
      if (q && ![r.title, r.doi, r.journal, r.authors, r.finding, r.data].some((s) => String(s).toLowerCase().includes(q))) return false;
      return true;
    });
    document.getElementById("explorer-count").textContent = `Showing ${filtered.length} of ${DATA.tier2a_items.length} Tier-2a studies`;
    wrap.innerHTML = `
      <table class="data-table">
        <thead><tr><th>#</th><th>Year</th><th>Study &amp; DOI</th><th>Function</th><th>Method Group</th><th>Data &amp; Chem</th><th>Validation</th><th>Finding</th></tr></thead>
        <tbody>${filtered.map((r) => `
          <tr>
            <td>${r.idx}</td>
            <td>${r.year}</td>
            <td><strong>${esc(r.title)}</strong><br><span style="color:#475569">${esc(r.journal)} &bull; ${r.cites} cites</span><br><a class="doi-link" href="https://doi.org/${esc(r.doi)}" target="_blank" rel="noopener">${esc(r.doi)}</a></td>
            <td>${esc(r.area)}</td>
            <td>${esc(r.method_group)}</td>
            <td>${esc(r.data)}<br><span style="color:#64748b">${esc(r.chem)}</span></td>
            <td>${badgeForTier(r.valid_tier, r.valid)}</td>
            <td>${esc(r.finding)}</td>
          </tr>
        `).join("")}</tbody>
      </table>
    `;
  } else {
    const sc = document.getElementById("f-scope").value;
    const ev = document.getElementById("f-ev").value;
    const area = document.getElementById("f-area").value;
    const filtered = DATA.tier2b_items.filter((r) => {
      if (sc && r.scope_status !== sc) return false;
      if (ev && r.evidence_access !== ev) return false;
      if (area && r.area !== area) return false;
      if (q && ![r.title, r.doi, r.journal, r.note, r.databases.join(" ")].some((s) => String(s).toLowerCase().includes(q))) return false;
      return true;
    });
    document.getElementById("explorer-count").textContent = `Showing ${filtered.length} of ${DATA.tier2b_items.length} Tier-2b studies`;
    wrap.innerHTML = `
      <table class="data-table">
        <thead><tr><th>#</th><th>Year</th><th>Study &amp; DBs</th><th>Evidence &amp; Scope</th><th>Stratum</th><th>Validation</th><th>Baseline</th><th>Note</th></tr></thead>
        <tbody>${filtered.map((r) => `
          <tr>
            <td>${r.idx}</td>
            <td>${esc(r.year)}</td>
            <td><strong>${esc(r.title)}</strong><br><span style="color:#475569">${esc(r.journal)} &bull; [${esc(r.databases.join(", "))}]</span><br><a class="doi-link" href="https://doi.org/${esc(r.doi)}" target="_blank" rel="noopener">${esc(r.doi)}</a></td>
            <td>${esc(r.evidence_access)}<br><strong>${esc(r.scope_status)}</strong></td>
            <td>${esc(r.area)}</td>
            <td>${badgeForTier(r.valid_tier, r.validation)}</td>
            <td>${esc(r.baseline)}</td>
            <td>${esc(r.note)}</td>
          </tr>
        `).join("")}</tbody>
      </table>
    `;
  }
}

function renderStandards() {
  document.getElementById("standards-table-wrap").innerHTML = `
    <table class="data-table">
      <thead><tr><th>BMS Function</th><th>Safety Standard Demands</th><th>Tier-2a Subset Status</th></tr></thead>
      <tbody>${DATA.standards.map((s) => `
        <tr><td><strong>${esc(s.fn)}</strong></td><td>${esc(s.std)}</td><td>${esc(s.status)}</td></tr>
      `).join("")}</tbody>
    </table>
  `;
}

function renderChecklist() {
  const wrap = document.getElementById("checklist-items");
  const updateScore = () => {
    document.getElementById("checklist-score").textContent = `${checkedIds.size} / ${DATA.checklist.length} Complete`;
  };
  wrap.innerHTML = DATA.checklist.map((c) => `
    <label class="check-row">
      <input type="checkbox" data-cid="${c.id}" ${checkedIds.has(c.id) ? "checked" : ""} />
      <span><strong>${c.id}. ${esc(c.item)}:</strong> ${esc(c.desc)}</span>
    </label>
  `).join("");
  wrap.querySelectorAll("input[type='checkbox']").forEach((cb) => {
    cb.addEventListener("change", () => {
      const id = Number(cb.dataset.cid);
      if (cb.checked) checkedIds.add(id); else checkedIds.delete(id);
      updateScore();
    });
  });
  document.getElementById("copy-checklist").addEventListener("click", async () => {
    const md = ["# BMS-ML-RC Reporting Checklist", ...DATA.checklist.map((c) => `- [${checkedIds.has(c.id) ? "x" : " "}] **${c.id}. ${c.item}:** ${c.desc}`)].join("\n");
    try {
      await navigator.clipboard.writeText(md);
      document.getElementById("copy-status").textContent = "Copied Markdown!";
    } catch {
      document.getElementById("copy-status").textContent = "Clipboard unavailable here";
    }
    setTimeout(() => { document.getElementById("copy-status").textContent = ""; }, 2500);
  });
  document.getElementById("reset-checklist").addEventListener("click", () => {
    checkedIds.clear();
    renderChecklist();
  });
  updateScore();
}

function setupLightbox() {
  const lb = document.getElementById("lightbox");
  const lbImg = document.getElementById("lightbox-img");
  const lbCap = document.getElementById("lightbox-caption");
  const close = () => { lb.hidden = true; };
  document.querySelectorAll(".fig-thumb").forEach((img) => {
    img.addEventListener("click", () => {
      lbImg.src = img.src;
      lbImg.alt = img.alt;
      lbCap.textContent = img.dataset.caption || "";
      lb.hidden = false;
    });
  });
  document.getElementById("lightbox-close").addEventListener("click", close);
  document.querySelector(".lightbox-backdrop").addEventListener("click", close);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
}

init();
