#!/usr/bin/env python3
"""Assemble clean publish_repo for GitHub main + generate docs/ GitHub Pages website."""
import csv
import json
import shutil
import zipfile
from pathlib import Path

SRC = Path("/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/multidb")
ORIG = Path("/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/orig_repo")
PKG = Path("/home/touhid/Downloads/PLOS_ONE_submission_package (1)/PLOS_ONE_submission_package")
OUT = Path("/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/publish_repo")

GROUP = {
    "Shallow ML": "Classical ML",
    "Deep learning": "Deep learning",
    "Physics-informed": "Physics-informed / hybrid",
    "Hybrid physics+ML": "Physics-informed / hybrid",
    "Filter-based hybrid": "Physics-informed / hybrid",
    "Meta-heuristic-optimized DL": "Optimization-augmented learning",
    "Optimization-augmented control": "Optimization-augmented learning",
    "Bayesian optimization": "Optimization-augmented learning",
    "Reinforcement learning": "Reinforcement / control learning",
    "Transfer learning": "Transfer / domain adaptation",
    "Graph neural network": "Deep learning",
    "Foundation model / LLM": "Foundation models / LLM",
    "Review / perspective": "Review / perspective",
}
STRONG_PROTO = {"cross-cell holdout", "cross-chemistry holdout", "cross-domain holdout", "online/real-vehicle"}
WEAK_PROTO = {"within-cell split", "cross-validation"}


def build_repo_tree():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    # .gitignore
    (OUT / ".gitignore").write_text(
        "__pycache__/\n*.pyc\n*.tmp\n*.aux\n*.log\n*.out\nraw/\n.DS_Store\n10.1016/\n"
    )

    # 1. Submission package mirror (excluding LaTeX temp build artifacts)
    pkg_dst = OUT / "PLOS_ONE_submission_package"
    for p in PKG.rglob("*"):
        if not p.is_file():
            continue
        if p.suffix in (".aux", ".log", ".out"):
            continue
        rel = p.relative_to(PKG)
        dst = pkg_dst / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)

    # 2. multidb scripts and verified outputs
    mdb_dst = OUT / "multidb"
    mdb_dst.mkdir(parents=True)
    multidb_files = [
        "fetch_all.py", "resolve_recall_titles.py", "build_tier1_multidb.py",
        "make_tier2b_sample.py", "fetch_fast_oa.py", "make_review_sheet_v3.py",
        "build_tier2_all_stats.py", "make_plos_figures.py", "make_updated_xlsx.py",
        "build_submission_docs.py", "build_website_and_repo.py",
        "prisma_counts.json", "recall_audit_multidb.json",
        "tier2a_stats.json", "tier2b_stats.json", "adjudication_log.json",
        "papers_adjudicated.json", "tier2b_coded.csv", "tier2b_sample_100.json",
        "screening_log_multidb.csv", "eligible_corpus_multidb.json",
    ]
    for fn in multidb_files:
        shutil.copy2(SRC / fn, mdb_dst / fn)
    if (SRC / "web").exists():
        shutil.copytree(SRC / "web", mdb_dst / "web")

    # 3. rules/
    rules_dst = OUT / "rules"
    rules_dst.mkdir(parents=True)
    shutil.copy2(ORIG / "corpus" / "queries.txt", rules_dst / "queries.txt")
    shutil.copy2(ORIG / "corpus" / "tagging_terms.json", rules_dst / "tagging_terms.json")
    with zipfile.ZipFile(PKG / "03_Supporting_Information" / "S4_File_MultiDB_Pipeline_and_Logs.zip") as zf:
        (rules_dst / "codebook.md").write_bytes(zf.read("rules/codebook.md"))

    # 4. reliability/ & legacy boundary provenance
    rel_dst = OUT / "reliability"
    shutil.copytree(ORIG / "corpus" / "reliability", rel_dst)
    for extra in ["coding_protocol.md", "conference_sensitivity.csv", "inter_rater_reliability.py", "sensitivity_label_noise.py"]:
        shutil.copy2(ORIG / "corpus" / extra, rel_dst / extra)


def build_data_json(docs_dir: Path):
    prisma = json.loads((SRC / "prisma_counts.json").read_text())
    elig = json.loads((SRC / "eligible_corpus_multidb.json").read_text())
    recall = json.loads((SRC / "recall_audit_multidb.json").read_text())
    t2a = json.loads((SRC / "tier2a_stats.json").read_text())
    t2b = json.loads((SRC / "tier2b_stats.json").read_text())
    adj_log = json.loads((SRC / "adjudication_log.json").read_text())
    adj = json.loads((SRC / "papers_adjudicated.json").read_text())
    t2b_rows = list(csv.DictReader((SRC / "tier2b_coded.csv").open()))

    tier2a_items = []
    for i, r in enumerate(adj, 1):
        mg = GROUP[r["method"]]
        is_rev = (r["method"] == "Review / perspective") or (r["valid"] == "review synthesis")
        v_tier = "review" if is_rev else ("strong" if r["valid"] in STRONG_PROTO else ("weak" if r["valid"] in WEAK_PROTO else "env"))
        tier2a_items.append({
            "idx": i,
            "doi": r["doi"],
            "title": r["title_cr"],
            "journal": r["journal"].replace("&amp;", "&"),
            "year": r["year"],
            "authors": r["authors"],
            "cites": r["cites"],
            "area": r["area"],
            "method": r["method"],
            "method_group": mg,
            "chem": r["chem"],
            "data": r["data"],
            "valid": r["valid"],
            "valid_tier": v_tier,
            "role": "Review" if is_rev else "Primary",
            "finding": r["finding"],
            "limit": r["limit"],
        })

    # Function x Method matrix for n=86 primaries
    areas_order = [
        "Health estimation (SOH)", "Cross-cutting", "Prognostics (RUL)",
        "State estimation (SOC)", "Charging control", "Fault & safety",
        "Thermal management", "Cell balancing & ECM"
    ]
    methods_order = [
        "Classical ML", "Physics-informed / hybrid", "Deep learning",
        "Optimization-augmented learning", "Transfer / domain adaptation",
        "Foundation models / LLM", "Reinforcement / control learning"
    ]
    heatmap = []
    for ar in areas_order:
        row_cells = []
        for mg in methods_order:
            cnt = sum(1 for x in tier2a_items if x["role"] == "Primary" and x["area"] == ar and x["method_group"] == mg)
            row_cells.append(cnt)
        heatmap.append({"area": ar, "total": sum(row_cells), "counts": row_cells})

    tier2b_items = []
    for r in t2b_rows:
        vl = r["validation"]
        v_tier = (
            "unreported" if vl == "not reported"
            else ("review" if r["kind"] == "review"
                  else ("strong" if vl in STRONG_PROTO else ("weak" if vl in WEAK_PROTO else "env")))
        )
        tier2b_items.append({
            "idx": int(r["idx"]),
            "doi": r["doi"],
            "title": r["title"],
            "journal": r["journal"],
            "year": int(r["year"]) if str(r["year"]).isdigit() else r["year"],
            "databases": r["databases"].split(";"),
            "evidence_access": r["evidence_access"],
            "scope_status": r["scope_status"],
            "kind": r["kind"],
            "area": r["area"],
            "method_group": r["method_group"],
            "data_source": r["data_source"],
            "validation": vl,
            "valid_tier": v_tier,
            "baseline": r["classical_baseline_stated"],
            "note": r["note"],
        })

    comparison_rows = [
        {"metric": "Mechanical screening precision", "t2a": "103/103 organic", "t2b": "47/62 evidence-bearing (75.8%)", "p": "—"},
        {"metric": "Paywall / abstract opacity", "t2a": "Full-text / Round-2 audited", "t2b": "38/100 title-only; 16/40 (40.0%) split not reported", "p": "—"},
        {"metric": "Strong protocols (determinable denom.)", "t2a": "42/86 (48.8%)", "t2b": "10/24 (41.7%) [10/40 = 25.0% all ev.]", "p": "0.645 (det.)"},
        {"metric": "Weak leaking splits (determinable)", "t2a": "16/86 (18.6%)", "t2b": "5/24 (20.8%) [5/40 = 12.5% all ev.]", "p": "0.775 (det.)"},
        {"metric": "Online / real-vehicle validation", "t2a": "8/86 (9.3%)", "t2b": "2/40 (5.0%)", "p": "0.501"},
        {"metric": "Real-vehicle / fleet data source", "t2a": "10/86 (11.6%)", "t2b": "3/40 (7.5%)", "p": "0.754"},
        {"metric": "Private lab data (self-lab + EIS)", "t2a": "38/86 (44.2%)", "t2b": "15/40 (37.5%)", "p": "—"},
        {"metric": "Three shared public benchmarks", "t2a": "23/86 (26.7%)", "t2b": "7/40 (17.5%)", "p": "—"},
        {"metric": "Classical baseline stated", "t2a": "4/38 screenable (10.5%)", "t2b": "11/40 (27.5%)", "p": "—"},
    ]

    checklist_items = [
        (1, "Dataset identity", "Exact name and version of every dataset (e.g., Severson-MATR, NASA, CALCE); download source"),
        (2, "Cell population", "Number of cells, chemistry, manufacturer, format, and batch for every training and test set"),
        (3, "Sensor and sampling context", "Measured channels, sampling rate, sensor class, temperature conditions"),
        (4, "Split protocol", "Split type (within-cell / cross-cell / cross-chemistry / cross-domain) and isolation argument"),
        (5, "Out-of-distribution evaluation", "At least one protocol where test conditions differ from training"),
        (6, "Baselines", "At least one classical baseline alongside the proposed architecture, on identical data"),
        (7, "Randomness control", "Seeds or repeated-run statistics for every stochastic result"),
        (8, "Uncertainty", "Calibrated intervals or error bars for headline claims, not point estimates alone"),
        (9, "Compute budget", "Training compute and inference latency/memory on the target platform"),
        (10, "Failure analysis", "At least one documented failure mode and its distribution"),
        (11, "Validation environment", "Simulation, laboratory cycling, hardware prototype, or online/fleet"),
        (12, "Artifact availability", "Data and code deposit (DOI-backed) or an explicit stated exemption"),
    ]

    standards_map = [
        {"fn": "SOC estimation", "std": "ISO 26262:2018 (overcharge/overdischarge hazard); ISO/PAS 8800:2024 (AI data & insufficiency assurance); UN GTR 20 / GB 38031-2025", "status": "3/11 strong isolation; 0 real-vehicle; 10/11 private lab (9 own-cell, 1 EIS), 1 simulation"},
        {"fn": "SOH / RUL prognosis", "std": "UN GTR 20 / GB 38031-2025 capacity/fade margins; cross-chemistry & duty robustness (ISO 26262, ISO 21448)", "status": "22/33 strong (15/20 SOH, 7/13 RUL); 4 real-vehicle; 17/33 rest on MATR/NASA/CALCE; 10 private lab"},
        {"fn": "Fault detection", "std": "GB 38031-2025 no-fire/no-explosion (2-h window); GTR 20 Amd 1 (>=5-min warning); ISO/PAS 8800 coverage arguments", "status": "2/7 online fleet (4/7 strong overall); detection-latency & false-alarm distributions rarely reported"},
        {"fn": "Charging control", "std": "Overcharge, over-temperature & plating hard limits under GB 38031-2020/2025 inside protection envelopes", "status": "0/8 strong protocol; 4 lab hardware, 1 sim+hardware spot-check, 3 simulation-only, 0 online"},
        {"fn": "Thermal management", "std": "GB 38031-2025 thermal diffusion, bottom-impact & fast-charge gradient containment verified on hardware", "status": "0/7 strong protocol; 2 lab hardware, 3 k-fold CV, 1 sim+spot-check, 1 simulation; 0 closed-loop HIL"},
    ]

    payload = {
        "meta": {
            "title": "Validation practice in machine-learning battery management research: a multi-database scoping review of 9,609 eligible studies with in-depth classification and stratified replication audit",
            "authors": [
                {"name": "Hussain Touhid Siddiquee", "role": "Corresponding Author", "orcid": "0009-0002-8804-6195"},
                {"name": "Syeda Salsabil Islam", "role": "Co-author", "orcid": "0009-0000-2658-273X"},
                {"name": "Jasimul Islam Chowdhury", "role": "Co-author", "orcid": "0009-0002-1678-9993"},
            ],
            "affiliation": "Department of Electrical and Electronic Engineering, Leading University, Sylhet 3112, Bangladesh",
            "cutoff": "28 November 2026",
            "repo_url": "https://github.com/touhidsiddiqueeraj-bit/-structured-scoping-review-and-classification-of-103-peer-reviewed-studies-about-AI-in-BMS",
        },
        "prisma": prisma,
        "recall": recall,
        "tier1": {
            "n": elig["n"],
            "n_tier2_organic": elig["n_tier2_organic"],
            "by_year": elig["by_year"],
            "by_db_any": elig["by_db_any"],
            "by_db_only": elig["by_db_only"],
            "single_db_only": sum(elig["by_db_only"].values()),
            "func_counts": elig["func_counts"],
            "theme_counts": elig["theme_counts"],
            "n_tagged_func": elig["n_tagged_func"],
            "n_untagged_func": elig["n_untagged_func"],
            "n_est_union": elig["n_est_union"],
            "n_fleet_title": elig["n_fleet_title"],
            "n_pack_title": elig["n_pack_title"],
            "n_oa": elig["n_oa"],
            "n_with_abstract": elig["n_with_abstract"],
            "top_journals": elig["top_journals"][:15],
        },
        "tier2a_stats": t2a,
        "tier2b_stats": t2b,
        "heatmap": {"areas": areas_order, "methods": methods_order, "rows": heatmap},
        "comparison": comparison_rows,
        "adjudication_log": adj_log,
        "tier2a_items": tier2a_items,
        "tier2b_items": tier2b_items,
        "checklist": [{"id": i, "item": k, "desc": d} for i, k, d in checklist_items],
        "standards": standards_map,
    }
    (docs_dir / "data.json").write_text(json.dumps(payload, separators=(",", ":")))


def copy_site_assets(docs_dir: Path):
    (docs_dir / ".nojekyll").write_text("")
    for wf in ["index.html", "styles.css", "app.js"]:
        shutil.copy2(SRC / "web" / wf, docs_dir / wf)
    figs_dst = docs_dir / "figs"
    figs_dst.mkdir(parents=True, exist_ok=True)
    for p in (PKG / "02_Manuscript" / "LaTeX_source" / "figs").glob("*.png"):
        shutil.copy2(p, figs_dst / p.name)

    dl_dst = docs_dir / "downloads"
    dl_dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PKG / "02_Manuscript" / "Manuscript.pdf", dl_dst / "Manuscript.pdf")
    for fn in [
        "S1_Checklist_PRISMA_ScR.pdf",
        "S2_Appendix_Robustness_Material.pdf",
        "S3_Data_ML-BMS-Corpus.xlsx",
        "S4_File_MultiDB_Pipeline_and_Logs.zip",
    ]:
        shutil.copy2(PKG / "03_Supporting_Information" / fn, dl_dst / fn)


def write_readme():
    readme = """# Validation practice in machine-learning battery management research: a multi-database scoping review of 9,609 eligible studies

[![Interactive Results Portal](https://img.shields.io/badge/GitHub%20Pages-Interactive%20Results%20Portal-2563EB?style=for-the-badge)](https://touhidsiddiqueeraj-bit.github.io/-structured-scoping-review-and-classification-of-103-peer-reviewed-studies-about-AI-in-BMS/)
[![Manuscript PDF](https://img.shields.io/badge/Manuscript-PLOS%20ONE%20(44%20pp.)-059669?style=for-the-badge)](PLOS_ONE_submission_package/02_Manuscript/Manuscript.pdf)
[![S3 Data](https://img.shields.io/badge/Data-S3_Data_ML--BMS--Corpus.xlsx-D97706?style=for-the-badge)](PLOS_ONE_submission_package/03_Supporting_Information/S3_Data_ML-BMS-Corpus.xlsx)

> **Hussain Touhid Siddiquee\*, Syeda Salsabil Islam, Jasimul Islam Chowdhury**  
> *Department of Electrical and Electronic Engineering, Leading University, Sylhet 3112, Bangladesh*  
> Retrieval cutoff: **28 November 2026** | Interactive dashboard: **[GitHub Pages Results Explorer](https://touhidsiddiqueeraj-bit.github.io/-structured-scoping-review-and-classification-of-103-peer-reviewed-studies-about-AI-in-BMS/)**

---

## Key Headline Findings

1. **Four-database uncapped Tier-1 corpus (`n = 9,609` eligible studies, 2019–2026):** Programmatic retrieval across **OpenAlex (`19,789` via authenticated `cursor=*`)**, **Crossref (`15,000` including a dedicated 2024 slice)**, **DOAJ (`3,178`)**, and **Europe PMC (`1,020`)** yielded **`38,987` raw records** → **`26,334` unique records screened** → **`9,609` peer-reviewed Tier-1 eligible journal studies** (**11.8×** expansion from 2019 [`232`] to 2026\* [`2,734`], with zero 2024 retrieval discontinuity).
2. **80.0% benchmark recall & 100% seed capture:** Against 560 unique 2020+ in-scope benchmark DOIs parsed from 19 seed/review sources, Tier-1 capture rose from `16.6%` (`93/560` in our preliminary single-DB pass) to **`80.0%` (`448/560` unique; `506/623 = 81.2%` per-source instances)**, recovering **103/103 (`100%`)** of the adjudicated Tier-2a cohort organically.
3. **Adjudicated Tier-2a audit (`n = 103`: `86` primaries + `17` reviews; two-round $\\kappa = 0.92$–$1.00$):** Only **`8/86` (`9.3%`)** primary studies validate online/on real vehicles; **`16/86` (`18.6%`)** use within-cell or unsupervised $k$-fold splits that risk trajectory leakage; **`38/86` (`44.2%`)** rely on private lab cells; **`23/86` (`26.7%`)** cluster on three public benchmarks (Severson-MATR `13`, NASA `5`, CALCE `5`); and Physics-informed/hybrid shows no detectable validation stringency advantage (`36.4%` vs `53.1%` strong protocols, Fisher $p = 0.22$; 80% power MDE $\\ge 33$ pp).
4. **Probability-stratified Tier-2b replication (`n = 100` across 4 DBs × 8 BMS functions):** Confirmed **`75.8%` (`47/62`)** mechanical screening precision across `62` evidence-bearing records (`55` abstracts + `7` OA full texts; `38` paywalled title-only), replicated scarce strong/online testing (**`10/24 = 41.7%` strong**, $p = 0.645$; **`5/24 = 20.8%` weak**, $p = 0.775$; **`2/40 = 5.0%` online**, $p = 0.501$), and quantified widespread split-reporting omission (**`16/40 = 40.0%` `not reported`**).

---

## Repository Structure

| Path | Description |
|---|---|
| [`docs/`](docs/) | **GitHub Pages static site** (interactive PRISMA cascade, charts, Tier-2a/2b searchable explorer, BMS-ML-RC scorer, PDF/XLSX/ZIP downloads) |
| [`PLOS_ONE_submission_package/`](PLOS_ONE_submission_package/) | Submission-ready PLOS ONE package: `Manuscript.pdf`, `LaTeX_source/Manuscript.tex`, `S1_Checklist`, `S2_Appendix`, `S3_Data`, `S4_File`, `Fig1..4.tif`, `Cover_Letter.docx` |
| [`multidb/`](multidb/) | Full four-database retrieval, screening, statistical audit, figure generation, and document-build Python pipeline (`26,334`-row `screening_log_multidb.csv`, `9,609`-record `eligible_corpus_multidb.json`, `tier2b_coded.csv`) |
| [`rules/`](rules/) | Verbatim query strings (`queries.txt`), title-gate & function tagging terms (`tagging_terms.json`), and Coding Codebook v1.1 (`codebook.md`) |
| [`reliability/`](reliability/) | Two-round 30-paper inter-coder reliability sheets (`coder_A/B/C`), dispute logs, sensitivity Monte Carlo script, and conference-venue sensitivity table |

---

## Reproducing the Pipeline

```bash
export OPENALEX_API_KEY="your_openalex_api_key"
python3 multidb/fetch_all.py
python3 multidb/build_tier1_multidb.py
python3 multidb/build_tier2_all_stats.py
python3 multidb/make_plos_figures.py
python3 multidb/make_updated_xlsx.py
python3 multidb/build_submission_docs.py
python3 multidb/build_website_and_repo.py
```
"""
    (OUT / "README.md").write_text(readme)


if __name__ == "__main__":
    build_repo_tree()
    docs_dir = OUT / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    copy_site_assets(docs_dir)
    build_data_json(docs_dir)
    write_readme()
    print(f"Populated clean repository and docs assets in {OUT}")
