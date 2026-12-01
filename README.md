# Validation practice in machine-learning battery management research: a multi-database scoping review of 9,609 eligible studies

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
3. **Adjudicated Tier-2a audit (`n = 103`: `86` primaries + `17` reviews; two-round $\kappa = 0.92$–$1.00$):** Only **`8/86` (`9.3%`)** primary studies validate online/on real vehicles; **`16/86` (`18.6%`)** use within-cell or unsupervised $k$-fold splits that risk trajectory leakage; **`38/86` (`44.2%`)** rely on private lab cells; **`23/86` (`26.7%`)** cluster on three public benchmarks (Severson-MATR `13`, NASA `5`, CALCE `5`); and Physics-informed/hybrid shows no detectable validation stringency advantage (`36.4%` vs `53.1%` strong protocols, Fisher $p = 0.22$; 80% power MDE $\ge 33$ pp).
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
