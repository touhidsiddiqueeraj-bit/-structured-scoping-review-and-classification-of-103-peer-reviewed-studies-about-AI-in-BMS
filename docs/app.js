const VIEWS = {
  growth: {
    renderVisual() {
      const data = [
        ["2019", 232], ["2020", 382], ["2021", 571], ["2022", 860],
        ["2023", 1107], ["2024", 1538], ["2025", 2185], ["2026*", 2734],
      ];
      const max = 2734;
      const w = 520, h = 230, padL = 24, padB = 28, padT = 24, bw = 42, gap = 18;
      const bars = data.map(([yr, v], i) => {
        const bh = Math.round(((h - padB - padT) * v) / max);
        const x = padL + i * (bw + gap);
        const y = h - padB - bh;
        return `
          <g>
            <rect x="${x}" y="${y}" width="${bw}" height="${bh}" rx="6" fill="#2563EB" opacity="0.9"></rect>
            <text x="${x + bw / 2}" y="${y - 6}" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A">${v.toLocaleString()}</text>
            <text x="${x + bw / 2}" y="${h - 8}" text-anchor="middle" font-size="11" fill="#475569">${yr}</text>
          </g>
        `;
      }).join("");
      return `<svg viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="Annual publications 2019 to 2026"><line x1="${padL - 8}" y1="${h - padB}" x2="${w - 8}" y2="${h - padB}" stroke="#cbd5e1" />${bars}</svg>`;
    },
    title: "Nearly 12× expansion in 8 years",
    body: "Peer-reviewed ML battery papers surged from 232 in 2019 to 2,734 in 2026 (through 28 Nov). Uncapped multi-database search eliminated the artificial 2024 gap seen in single-database checks.",
    pill: "11.8× growth (2019–2026*) • 51.2% open access",
  },
  tasks: {
    renderVisual() {
      const items = [
        ["Battery Health (SOH)", 30.7, ""],
        ["State of Charge (SOC)", 18.7, ""],
        ["Remaining Useful Life (RUL)", 14.3, ""],
        ["Fault & Safety Diagnostics", 8.5, "amber"],
        ["Thermal Management", 4.9, "amber"],
        ["Fast Charging & Balancing", 5.2, "emerald"],
      ];
      return `<div class="hbars">${items.map(([lbl, pct, cls]) => `
        <div>
          <div class="hbar-top"><span>${lbl}</span><span>${pct}%</span></div>
          <div class="hbar-track"><div class="hbar-fill ${cls}" style="width:${pct * 2.5}%"></div></div>
        </div>
      `).join("")}</div>`;
    },
    title: "Most AI research focuses on single-cell health & charge",
    body: "More than half of all 9,609 studies estimate state of charge, health, or remaining life. Meanwhile, real-world pack and fleet management appear in fewer than 3% of paper titles.",
    pill: "58.4% SOC/SOH/RUL estimation • 1.7% fleet titles",
  },
  testing: {
    renderVisual() {
      const items = [
        ["Strong Cell / Domain Holdout", 48.8, "emerald"],
        ["Hardware or Simulation Only (No Split)", 32.6, "amber"],
        ["Weak / Leaky Same-Cell Splits", 18.6, "red"],
        ["Online / Real-Vehicle Tested", 9.3, ""],
        ["Private Lab Cells (Unshared Data)", 44.2, "amber"],
      ];
      return `<div class="hbars">${items.map(([lbl, pct, cls]) => `
        <div>
          <div class="hbar-top"><span>${lbl}</span><span>${pct}%</span></div>
          <div class="hbar-track"><div class="hbar-fill ${cls}" style="width:${pct * 1.6}%"></div></div>
        </div>
      `).join("")}</div>`;
    },
    title: "Accuracy grows faster than real-world testing",
    body: "Across 86 in-depth primary studies, fewer than 1 in 10 validate on vehicles, nearly 1 in 5 split data from the same cell, and physics-informed models showed no detectable rigor advantage over pure data-driven peers.",
    pill: "48.8% strong (41.7% in 100-study replication check)",
  },
  databases: {
    renderVisual() {
      const items = [
        ["OpenAlex (8,096 eligible)", 84.3, ""],
        ["Crossref (3,078 eligible)", 32.0, "emerald"],
        ["DOAJ (2,158 eligible)", 22.5, "amber"],
        ["Europe PMC (291 eligible)", 3.0, ""],
      ];
      return `<div class="hbars">${items.map(([lbl, pct, cls]) => `
        <div>
          <div class="hbar-top"><span>${lbl}</span><span>${pct}%</span></div>
          <div class="hbar-track"><div class="hbar-fill ${cls}" style="width:${pct}%"></div></div>
        </div>
      `).join("")}</div>`;
    },
    title: "Why one database is never enough",
    body: "Searching four complementary databases pushed benchmark capture from 16.6% to 80.0% and organically recovered all 103 core benchmark studies. Fully 66.1% of papers live in only a single index.",
    pill: "80.0% benchmark recall • 103/103 seed recovery",
  },
};

function renderTrend(key) {
  const v = VIEWS[key];
  document.getElementById("trend-chart").innerHTML = v.renderVisual();
  document.getElementById("trend-story").innerHTML = `
    <h3>${v.title}</h3>
    <p>${v.body}</p>
    <span class="story-pill">${v.pill}</span>
  `;
}

document.querySelectorAll(".trend-tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".trend-tab").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    renderTrend(btn.dataset.view);
  });
});

renderTrend("growth");

// Lightbox for figures
const lb = document.getElementById("lightbox");
const lbImg = document.getElementById("lb-img");
const lbCap = document.getElementById("lb-cap");
const closeLb = () => { lb.hidden = true; };

document.querySelectorAll(".fig-frame").forEach((card) => {
  card.addEventListener("click", () => {
    lbImg.src = card.dataset.src;
    lbImg.alt = card.dataset.title;
    lbCap.textContent = card.dataset.title;
    lb.hidden = false;
  });
});

document.getElementById("lb-close").addEventListener("click", closeLb);
document.querySelector(".lightbox-backdrop").addEventListener("click", closeLb);
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeLb(); });
