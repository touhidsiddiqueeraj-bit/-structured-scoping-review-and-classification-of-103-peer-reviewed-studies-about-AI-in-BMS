#!/usr/bin/env python3
"""Generate publication-grade 300-dpi PNG and LZW-compressed TIFF figures (Fig1..Fig4)
strictly within PLOS ONE pixel bounds (width <= 2250 px, height <= 2625 px at 300 dpi).
"""
import json
from pathlib import Path
import os

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
from PIL import Image

BASE = Path("/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/multidb")
PKG = Path("/home/touhid/Downloads/PLOS_ONE_submission_package (1)/PLOS_ONE_submission_package")
FIGS_DIR = PKG / "02_Manuscript" / "LaTeX_source" / "figs"
TIFF_DIR = PKG / "04_Figures"

FIGS_DIR.mkdir(parents=True, exist_ok=True)
TIFF_DIR.mkdir(parents=True, exist_ok=True)

prisma = json.loads((BASE / "prisma_counts.json").read_text())
elig = json.loads((BASE / "eligible_corpus_multidb.json").read_text())
recall = json.loads((BASE / "recall_audit_multidb.json").read_text())
adj = json.loads((BASE / "papers_adjudicated.json").read_text())
t2a = json.loads((BASE / "tier2a_stats.json").read_text())
t2b = json.loads((BASE / "tier2b_stats.json").read_text())

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.0,
    "axes.titlesize": 10.0,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.0,
    "xtick.labelsize": 8.2,
    "ytick.labelsize": 8.2,
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.8,
    "figure.dpi": 300,
    "savefig.dpi": 300,
})


def save_png_and_tiff(fig, png_name: str, tiff_name: str):
    png_path = FIGS_DIR / png_name
    tiff_path = TIFF_DIR / tiff_name
    fig.savefig(png_path, dpi=300, bbox_inches="tight", pad_inches=0.08, facecolor="white", edgecolor="none")
    plt.close(fig)
    with Image.open(png_path) as im:
        rgb = im.convert("RGB")
        # Guarantee strict PLOS ONE TIFF width <= 2250 px if margin slightly exceeded
        w, h = rgb.size
        if w > 2250 or h > 2625:
            scale = min(2240 / w, 2600 / h)
            rgb = rgb.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
            rgb.save(png_path, dpi=(300, 300))
        rgb.save(tiff_path, format="TIFF", compression="tiff_lzw", dpi=(300, 300))
    print(f"Saved {png_path.name} -> {tiff_path.name} ({rgb.size[0]}x{rgb.size[1]})")


# ==============================================================================
# FIG 1: Multi-Database Two-Tier PRISMA-ScR Flowchart
# ==============================================================================
def make_fig1_prisma():
    fig, ax = plt.subplots(figsize=(7.35, 7.65), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    def box(x, y, w, h, text, fc="#F8FAFC", ec="#1E3A5F", lw=1.15, fs=6.4, bold_first=True, align="center"):
        patch = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.3,rounding_size=0.9",
            facecolor=fc, edgecolor=ec, linewidth=lw
        )
        ax.add_patch(patch)
        lines = text.split("\n")
        if bold_first and len(lines) > 1:
            line_h = h / (len(lines) + 0.65)
            top_y = y + h - line_h * 0.82
            for idx, ln in enumerate(lines):
                weight = "bold" if idx == 0 else "normal"
                color = "#0F172A" if idx == 0 else "#1E293B"
                fsize = fs + 0.25 if idx == 0 else fs - 0.15
                tx = x + w / 2 if align == "center" else x + 1.5
                ax.text(tx, top_y - idx * line_h, ln, ha=align, va="center",
                        fontsize=fsize, fontweight=weight, color=color)
        else:
            ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                    fontsize=fs, fontweight="bold" if bold_first else "normal", color="#0F172A")

    def arrow(x1, y1, x2, y2, color="#334155"):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.28",
                            color=color, lw=1.1, shrinkA=0, shrinkB=0)
        )

    ax.text(50, 98.1, "Multi-Database PRISMA-ScR Selection Flowchart (2019–2026)",
            ha="center", va="center", fontsize=10.0, fontweight="bold", color="#0F172A")

    raw = prisma["raw_by_db"]
    total_raw = prisma["total_raw"]
    id_text = (
        f"Identification across four databases (n = {total_raw:,})\n"
        f"OpenAlex (n = {raw['OpenAlex']:,})  |  Crossref (n = {raw['Crossref']:,})\n"
        f"DOAJ (n = {raw['DOAJ']:,})  |  Europe PMC (n = {raw['EuropePMC']:,})"
    )
    box(1.5, 84.8, 52.5, 10.2, id_text, fc="#E8F1F8", ec="#1D4ED8", fs=6.65)

    rem_text = (
        f"Removed pre-screening (n = {total_raw - prisma['unique_screened']:,}):\n"
        f"• Missing DOI ({prisma['removed_missing_doi']}) or title <20 chars ({prisma['removed_short_title']})\n"
        f"• Cross- & within-DB duplicates (n = {prisma['duplicates_removed_total']:,})"
    )
    box(57.5, 84.8, 41.0, 10.2, rem_text, fc="#FFF7ED", ec="#C2410C", fs=6.15, align="left")
    arrow(54.4, 89.9, 57.1, 89.9)

    box(1.5, 72.3, 52.5, 8.4,
        f"Unique records screened by rule (n = {prisma['unique_screened']:,})\n"
        f"Deduplicated from n = {prisma['valid_pre_dedupe']:,} valid DOI records",
        fc="#F1F5F9", ec="#334155", fs=6.65)
    arrow(27.7, 84.4, 27.7, 81.1)

    box(57.5, 72.3, 41.0, 8.4,
        f"Excluded at title gate (n = {prisma['excluded_title_gate']:,}):\n"
        f"Lacked battery + ML/algorithm term pair\n"
        f"(tagging_terms.json applied uniformly)",
        fc="#FEF2F2", ec="#B91C1C", fs=6.15, align="left")
    arrow(54.4, 76.5, 57.1, 76.5)

    box(1.5, 59.6, 52.5, 8.4,
        f"Title-relevant records (n = {prisma['retained_after_title_gate']:,})\n"
        f"Screened by venue & type (journal articles only)",
        fc="#F1F5F9", ec="#334155", fs=6.65)
    arrow(27.7, 71.9, 27.7, 68.4)

    box(57.5, 59.6, 41.0, 8.4,
        f"Excluded non-journal items (n = {prisma['excluded_venue_or_type']:,}):\n"
        f"Proceedings, preprints, book chapters,\n"
        f"monographs, and unreviewed items",
        fc="#FEF2F2", ec="#B91C1C", fs=6.15, align="left")
    arrow(54.4, 63.8, 57.1, 63.8)

    box(1.5, 44.0, 52.5, 10.8,
        f"Journal articles in BMS screen (n = {prisma['retained_after_venue_screen']:,})\n"
        f"Automated BMS-boundary & ML exclusion\n"
        f"(removes grid PE, DFT/materials, pure EKF)",
        fc="#F1F5F9", ec="#334155", fs=6.65)
    arrow(27.7, 59.2, 27.7, 55.2)

    sc = prisma["excluded_scope_breakdown"]
    box(57.5, 42.6, 41.0, 13.4,
        f"Excluded out-of-scope / non-ML (n = {prisma['excluded_scope']:,}):\n"
        f"• Grid PE / converters (n = {sc['scope screening: grid_infra_pe']})\n"
        f"• Classical non-ML only (n = {sc['scope screening: pure_classical_non_ml']})\n"
        f"• Materials / electrochem (n = {sc['scope screening: materials_chem']})\n"
        f"• Grid stor. ({sc['scope screening: grid_or_other_storage']}), non-Li ({sc['scope screening: non_li_battery']}), errata ({sc['scope screening: erratum/correction/editorial']})",
        fc="#FEF2F2", ec="#B91C1C", fs=6.05, align="left")
    arrow(54.4, 49.4, 57.1, 49.4)

    by_db = elig["by_db_any"]
    t1_text = (
        f"TIER 1: Multi-Database Eligible Scoping Corpus (n = {elig['n']:,} studies, 2019–2026)\n"
        f"Coverage: OpenAlex {by_db['OpenAlex']:,} | Crossref {by_db['Crossref']:,} | "
        f"DOAJ {by_db['DOAJ']:,} | Europe PMC {by_db['EuropePMC']:,}\n"
        f"Organic capture: {elig['n_tier2_organic']}/103 Tier-2a studies; benchmark recall: {recall['new_recall_pct']}% ({recall['new_tier1_elig_hits_unique']}/{recall['in_scope_2020plus_unique']})"
    )
    box(1.5, 27.8, 97.0, 11.2, t1_text, fc="#DCFCE7", ec="#15803D", lw=1.45, fs=6.7)
    arrow(27.7, 43.6, 27.7, 39.4)

    arrow(25.5, 27.4, 25.5, 23.2)
    arrow(74.5, 27.4, 74.5, 23.2)

    t2a_text = (
        f"TIER 2a: Adjudicated Core Audit (n = {t2a['n_total']})\n"
        f"• {t2a['n_primary']} primary + {t2a['n_reviews']} reviews ({t2a['n_method_coded_reviews']} + {t2a['n_syntheses_coded_by_method']})\n"
        f"• 6-field coding & IRR (κ = 0.92–1.00)\n"
        f"• Strong validation: {t2a['strong_count']}/{t2a['n_primary']} ({t2a['strong_pct']}%)\n"
        f"• Online / real-vehicle: {t2a['online_count']}/{t2a['n_primary']} ({t2a['online_pct']}%)"
    )
    box(1.5, 1.8, 46.5, 20.8, t2a_text, fc="#EFF6FF", ec="#1E40AF", lw=1.3, fs=6.25, align="left")

    t2b_text = (
        f"TIER 2b: Stratified Replication (n = {t2b['sample_size']})\n"
        f"• Stratified across 4 DBs × 8 BMS functions\n"
        f"• {t2b['evidence_bearing']} evidence-bearing ({t2b['paywalled_title_only']} paywalled)\n"
        f"• Precision: {t2b['in_scope_among_ev']}/{t2b['evidence_bearing']} ({t2b['mechanical_precision_pct']}%; {t2b['in_scope_primaries_ev']} prim.)\n"
        f"• Strong: {t2b['strong_among_det_prim']} det. | {t2b['strong_among_all_ev_prim']} all\n"
        f"  (Fisher vs Tier 2a p = {t2b['fisher_vs_tier2a_strong_det_p']})"
    )
    box(52.0, 1.8, 46.5, 20.8, t2b_text, fc="#F5F3FF", ec="#6D28D9", lw=1.3, fs=6.15, align="left")

    save_png_and_tiff(fig, "fig1_prisma.png", "Fig1.tif")


# ==============================================================================
# FIG 2: Adjudicated Tier-2a Heatmap (86 Primary Studies)
# ==============================================================================
def make_fig2_heatmap():
    GROUP = {
        "Shallow ML": "Classical ML",
        "Deep learning": "Deep learning",
        "Physics-informed": "Physics-informed /\nhybrid",
        "Hybrid physics+ML": "Physics-informed /\nhybrid",
        "Filter-based hybrid": "Physics-informed /\nhybrid",
        "Meta-heuristic-optimized DL": "Optimization-\naugmented",
        "Optimization-augmented control": "Optimization-\naugmented",
        "Bayesian optimization": "Optimization-\naugmented",
        "Reinforcement learning": "RL / control\nlearning",
        "Transfer learning": "Transfer /\nadaptation",
        "Graph neural network": "Deep learning",
        "Foundation model / LLM": "Foundation\nmodels / LLM",
        "Review / perspective": "Review / perspective",
    }
    prim = [r for r in adj if r["method"] != "Review / perspective" and r["valid"] != "review synthesis"]
    rows = [
        "Health estimation (SOH)",
        "Cross-cutting",
        "Prognostics (RUL)",
        "State estimation (SOC)",
        "Charging control",
        "Fault & safety",
        "Thermal management",
        "Cell balancing & ECM",
    ]
    cols = [
        "Classical ML",
        "Physics-informed /\nhybrid",
        "Deep learning",
        "Optimization-\naugmented",
        "Transfer /\nadaptation",
        "Foundation\nmodels / LLM",
        "RL / control\nlearning",
    ]
    mat = np.zeros((len(rows), len(cols)), dtype=int)
    for r in prim:
        ri = rows.index(r["area"])
        ci = cols.index(GROUP[r["method"]])
        mat[ri, ci] += 1

    fig, ax = plt.subplots(figsize=(7.2, 4.15), dpi=300)
    cmap = plt.cm.YlGnBu
    im = ax.imshow(mat, cmap=cmap, aspect="auto", vmin=0, vmax=max(9, mat.max() + 1))

    col_sums = mat.sum(axis=0)
    col_labels = [f"{c.replace('-\n', '-').replace(chr(10), ' ')} (n={cs})" for c, cs in zip(cols, col_sums)]
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(col_labels, fontsize=7.6, fontweight="bold", rotation=26, ha="right", rotation_mode="anchor")
    row_labels = [f"{r} (n={mat[i].sum()})" for i, r in enumerate(rows)]
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(row_labels, fontsize=8.0, fontweight="bold")

    for i in range(len(rows)):
        for j in range(len(cols)):
            v = mat[i, j]
            if v > 0:
                tc = "white" if v >= 5 else "#0F172A"
                ax.text(j, i, str(v), ha="center", va="center", color=tc, fontsize=8.8, fontweight="bold")
            else:
                ax.text(j, i, "0", ha="center", va="center", color="#94A3B8", fontsize=7.8)

    ax.set_xticks(np.arange(-0.5, len(cols), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(rows), 1), minor=True)
    ax.grid(which="minor", color="#CBD5E1", linestyle="-", linewidth=0.7)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.set_ylim(len(rows) - 0.5, -0.5)

    ax.set_title(f"Adjudicated Tier-2a Primary Studies by BMS Function and Method Family (n = {len(prim)})",
                 pad=10, fontsize=9.8, fontweight="bold")

    cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cbar.set_label("Study count", fontsize=8.0)
    cbar.ax.tick_params(labelsize=7.6)

    fig.tight_layout()
    save_png_and_tiff(fig, "fig2_function_method_map.png", "Fig2.tif")


# ==============================================================================
# FIG 3: Multi-DB Tier 1 Growth (Left) + Tier 2a Method Composition (Right)
# ==============================================================================
def make_fig3_evolution():
    years = ["2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026"]
    t1_vals = [elig["by_year"][y] for y in years]
    xlabels = [y if y != "2026" else "2026*" for y in years]

    mgy = t2a["method_group_by_year"]
    cats = [
        ("Classical ML", "#1F77B4"),
        ("Deep learning", "#FF7F0E"),
        ("Physics-informed / hybrid", "#2CA02C"),
        ("Optimization-augmented learning", "#9467BD"),
        ("Transfer / domain adaptation", "#17BECF"),
        ("Reinforcement / control learning", "#D62728"),
        ("Foundation models / LLM", "#E377C2"),
        ("Review / perspective", "#7F7F7F"),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.35, 3.8), dpi=300, gridspec_kw={"width_ratios": [1.0, 1.05]})

    x = np.arange(len(years))
    bars = ax1.bar(x, t1_vals, width=0.64, color="#2563EB", edgecolor="#1E3A8A", linewidth=0.7, alpha=0.88)
    for bar, v in zip(bars, t1_vals):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 55, f"{v:,}",
                 ha="center", va="bottom", fontsize=7.0, fontweight="bold", color="#0F172A")
    ax1.set_xticks(x)
    ax1.set_xticklabels(xlabels, fontsize=7.5)
    ax1.set_ylabel("Eligible studies (count)", fontsize=8.5, fontweight="bold")
    ax1.set_ylim(0, max(t1_vals) * 1.16)
    ax1.set_title(f"A. Tier-1 Multi-DB Output (n = {elig['n']:,})", fontsize=9.3, fontweight="bold")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    growth_19_26 = elig["by_year"]["2026"] / elig["by_year"]["2019"]
    ax1.text(0.03, 0.94, f"{growth_19_26:.1f}× growth (2019–2026*)\nZero 2024 retrieval hole\n*Cutoff 28 Nov 2026",
             transform=ax1.transAxes, ha="left", va="top", fontsize=6.9,
             bbox=dict(boxstyle="round,pad=0.3", fc="#EFF6FF", ec="#93C5FD", lw=0.7))

    bottom = np.zeros(len(years))
    for cname, color in cats:
        vals = np.array([mgy.get(y, {}).get(cname, 0) for y in years])
        ax2.bar(x, vals, bottom=bottom, width=0.64, label=cname, color=color, edgecolor="white", linewidth=0.5)
        bottom += vals

    for xi, tot in zip(x, bottom.astype(int)):
        ax2.text(xi, tot + 0.45, str(tot), ha="center", va="bottom", fontsize=7.4, fontweight="bold", color="#0F172A")

    ax2.set_xticks(x)
    ax2.set_xticklabels(xlabels, fontsize=7.5)
    ax2.set_ylabel("Tier-2a studies (count)", fontsize=8.5, fontweight="bold")
    ax2.set_ylim(0, max(bottom) * 1.15)
    ax2.set_title(f"B. Tier-2a Method Mix (n = {t2a['n_total']})", fontsize=9.3, fontweight="bold")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    # Clean shared multi-column legend below Panel B (no occlusion of any bar)
    handles, labels = ax2.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.52, -0.02),
               ncol=4, fontsize=6.6, frameon=True, facecolor="#F8FAFC", edgecolor="#CBD5E1",
               columnspacing=0.9, handletextpad=0.4)

    fig.tight_layout(rect=[0, 0.12, 1, 1], w_pad=1.6)
    save_png_and_tiff(fig, "fig3_method_evolution.png", "Fig3.tif")


# ==============================================================================
# FIG 4: Shared Benchmark Saturation in Adjudicated Tier 2a (n = 23 / 103)
# ==============================================================================
def make_fig4_saturation():
    years = sorted(set(r["year"] for r in adj))
    matr = [sum(1 for r in adj if r["year"] == y and r["data"] == "Severson-MATR") for y in years]
    nasa = [sum(1 for r in adj if r["year"] == y and r["data"] == "NASA") for y in years]
    calce = [sum(1 for r in adj if r["year"] == y and r["data"] == "CALCE") for y in years]
    totals = [sum(1 for r in adj if r["year"] == y) for y in years]
    bench_tot = [m + n + c for m, n, c in zip(matr, nasa, calce)]

    x = np.arange(len(years))
    fig, ax = plt.subplots(figsize=(6.6, 3.65), dpi=300)

    ax.bar(x, totals, width=0.68, color="#E2E8F0", edgecolor="#94A3B8", linewidth=0.8, label="All Tier-2a studies (total = 103)", zorder=1)
    w = 0.46
    ax.bar(x, matr, width=w, color="#1D4ED8", edgecolor="white", linewidth=0.6, label=f"Severson-MATR (n = {sum(matr)})", zorder=3)
    ax.bar(x, nasa, width=w, bottom=matr, color="#D97706", edgecolor="white", linewidth=0.6, label=f"NASA (n = {sum(nasa)})", zorder=3)
    ax.bar(x, calce, width=w, bottom=np.array(matr) + np.array(nasa), color="#059669", edgecolor="white", linewidth=0.6, label=f"CALCE (n = {sum(calce)})", zorder=3)

    for xi, tot, bt in zip(x, totals, bench_tot):
        pct = 100.0 * bt / tot if tot else 0.0
        ax.text(xi, tot + 0.5, f"{bt}/{tot}\n({pct:.0f}%)", ha="center", va="bottom",
                fontsize=7.3, fontweight="bold", color="#0F172A")

    ax.set_xticks(x)
    ax.set_xticklabels([str(y) if y != 2026 else "2026*" for y in years], fontsize=8.4)
    ax.set_ylabel("Adjudicated Tier-2a studies (count)", fontsize=8.8, fontweight="bold")
    ax.set_ylim(0, max(totals) * 1.24)
    ax.set_title("Concentration on Three Shared Public Benchmarks Across Tier 2a (23/86 primary; 23/103 total)",
                 fontsize=9.2, fontweight="bold", pad=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.4, zorder=0)
    ax.legend(loc="upper left", fontsize=7.6, frameon=True, facecolor="white", framealpha=0.95)

    fig.tight_layout()
    save_png_and_tiff(fig, "fig4_dataset_saturation.png", "Fig4.tif")


if __name__ == "__main__":
    make_fig1_prisma()
    make_fig2_heatmap()
    make_fig3_evolution()
    make_fig4_saturation()
