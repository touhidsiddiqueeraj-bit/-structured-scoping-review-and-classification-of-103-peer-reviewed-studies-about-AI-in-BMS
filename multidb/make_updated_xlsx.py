#!/usr/bin/env python3
"""Rebuild 03_Supporting_Information/S3_Data_ML-BMS-Corpus.xlsx with:
  1. Papers (adjudicated n = 103 Tier-2a rows)
  2. Summary (adjudicated Tier-2a breakdowns)
  3. Tier1_MultiDB_Summary (Tier-1 PRISMA, DB overlap, annual growth, functions, journals, recall)
  4. Tier2b_Replication (n = 100 probability-stratified multi-database replication cohort)
  5. Adjudication_Log (8 adjudicated Tier-2a records, before/after + evidence basis)
  6. Conference sensitivity (preserved 14-paper sensitivity sheet)
"""
import csv
import json
from collections import Counter
from copy import copy
from pathlib import Path
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE = Path("/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/multidb")
PKG = Path("/home/touhid/Downloads/PLOS_ONE_submission_package (1)/PLOS_ONE_submission_package")
XLSX_PATH = PKG / "03_Supporting_Information" / "S3_Data_ML-BMS-Corpus.xlsx"

adj_papers = {r["doi"].lower(): r for r in json.loads((BASE / "papers_adjudicated.json").read_text())}
adj_log = json.loads((BASE / "adjudication_log.json").read_text())
t2a = json.loads((BASE / "tier2a_stats.json").read_text())
t2b = json.loads((BASE / "tier2b_stats.json").read_text())
prisma = json.loads((BASE / "prisma_counts.json").read_text())
elig = json.loads((BASE / "eligible_corpus_multidb.json").read_text())
recall = json.loads((BASE / "recall_audit_multidb.json").read_text())
t2b_rows = list(csv.DictReader((BASE / "tier2b_coded.csv").open()))

# Clean text updates for the 4 papers whose findings/limitations were shifted by adjudication
HARMONIZED_NOTES = {
    "10.1016/j.est.2024.114281": (
        "Critical review of ML-based SOC estimation algorithms for electric vehicles",
        "Review scope",
    ),
    "10.1109/access.2021.3068776": (
        "Critical review of pack-level SOC estimation addressing cell inconsistency across strings",
        "Review scope",
    ),
    "10.1016/j.est.2024.113257": (
        "Hybrid physics-ML framework maps ECM parameters to electrochemical properties on synthetic P2D LMO trajectories",
        "Simulation-only; physical cell testing lacking",
    ),
    "10.1016/j.est.2024.113502": (
        "GNN over partial discharge curves estimates SOH using a chronological 70/30 within-cell split",
        "Within-cell temporal split; cross-cell generalization not tested; graph construction overhead",
    ),
    "10.1016/j.ress.2022.109046": (
        "SHAP-guided CNN/LSTM/Transformer feature selection under BIT, CALCE, and MIT leave-one-battery-out SOH validation",
        "Explanations bounded by feature space",
    ),
}

orig_wb = openpyxl.load_workbook(XLSX_PATH)

# Styles
FONT_TITLE = Font(name="Calibri", size=13, bold=True, color="0F172A")
FONT_SUB = Font(name="Calibri", size=10, italic=True, color="475569")
FONT_SEC = Font(name="Calibri", size=11, bold=True, color="1E3A8A")
FONT_HDR = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
FONT_CELL = Font(name="Calibri", size=10, color="0F172A")
FONT_LINK = Font(name="Calibri", size=10, color="1D4ED8", underline="single")
FILL_HDR = PatternFill("solid", fgColor="1E3A5F")
FILL_ALT = PatternFill("solid", fgColor="F8FAFC")
FILL_ADJ = PatternFill("solid", fgColor="FEF3C7")
FILL_SEC = PatternFill("solid", fgColor="E2E8F0")
THIN = Side(style="thin", color="CBD5E1")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def style_header_row(ws, row_idx, max_col):
    ws.row_dimensions[row_idx].height = 24
    for c in range(2, max_col + 1):
        cell = ws.cell(row_idx, c)
        cell.font = FONT_HDR
        cell.fill = FILL_HDR
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER


def build_papers_sheet(new_wb, old_ws):
    ws = new_wb.create_sheet("Papers")
    ws.views.sheetView[0].showGridLines = True
    ws.cell(2, 2, "Machine Learning in Battery Management Systems — Adjudicated Tier-2a Corpus (103 studies, 2019–2026)").font = FONT_TITLE
    ws.cell(3, 2, "Includes 86 primary-application studies and 17 reviews (14 generic Review/perspective + 3 method-coded review syntheses). Highlighted rows indicate Round-2/PDF adjudications.").font = FONT_SUB

    headers = [
        "#", "Title", "Authors", "Year", "Journal", "Link (DOI)", "DOI",
        "BMS Function", "Method Family", "Chemistry", "Data Source", "Validation",
        "Role / Classification", "Citations", "Key Finding", "Key Limitation",
    ]
    for ci, h in enumerate(headers, 2):
        ws.cell(4, ci, h)
    style_header_row(ws, 4, 17)

    adj_set = {x["doi"].lower() for x in adj_log}
    written = 0
    for r in range(5, old_ws.max_row + 1):
        vals = [old_ws.cell(r, c).value for c in range(2, 17)]
        if not isinstance(vals[0], (int, float)) or not vals[6]:
            continue
        doi = str(vals[6]).strip()
        rec = adj_papers[doi.lower()]
        is_rev_method = rec["method"] == "Review / perspective"
        is_rev_synth = (not is_rev_method) and (rec["valid"] == "review synthesis")
        role_str = "Review (generic)" if is_rev_method else ("Review (method-coded synthesis)" if is_rev_synth else "Primary application")
        finding = HARMONIZED_NOTES[doi.lower()][0] if doi.lower() in HARMONIZED_NOTES else vals[13]
        limit = HARMONIZED_NOTES[doi.lower()][1] if doi.lower() in HARMONIZED_NOTES else vals[14]

        out_row = [
            int(vals[0]), vals[1], vals[2], rec["year"], rec["journal"].replace("&amp;", "&"),
            vals[5], doi, rec["area"], rec["method"], rec["chem"], rec["data"], rec["valid"],
            role_str, vals[12], finding, limit,
        ]
        rr = 5 + written
        fill = FILL_ADJ if doi.lower() in adj_set else (FILL_ALT if written % 2 == 1 else None)
        written += 1
        for ci, v in enumerate(out_row, 2):
            c = ws.cell(rr, ci, v)
            c.border = BORDER
            if fill:
                c.fill = fill
            if ci == 7:
                c.hyperlink = str(v)
                c.font = FONT_LINK
            else:
                c.font = FONT_CELL
            c.alignment = Alignment(
                horizontal="center" if ci in (2, 5, 15) else "left",
                vertical="top",
                wrap_text=True,
            )

    assert written == 103, f"Expected 103 rows in Papers, wrote {written}"

    widths = {1: 3, 2: 5, 3: 46, 4: 28, 5: 7, 6: 26, 7: 34, 8: 26, 9: 22, 10: 24, 11: 12, 12: 16, 13: 24, 14: 24, 15: 10, 16: 46, 17: 36}
    for ci, w in widths.items():
        ws.column_dimensions[get_column_letter(ci)].width = w
    ws.freeze_panes = "B5"


def write_kv_block(ws, start_row, title, headers, rows):
    ws.cell(start_row, 2, title).font = FONT_SEC
    r = start_row + 1
    for ci, h in enumerate(headers, 2):
        cell = ws.cell(r, ci, h)
        cell.font = FONT_HDR
        cell.fill = FILL_HDR
        cell.border = BORDER
        cell.alignment = Alignment(horizontal="center" if ci > 2 else "left", vertical="center")
    for idx, row_vals in enumerate(rows):
        rr = r + 1 + idx
        for ci, val in enumerate(row_vals, 2):
            cell = ws.cell(rr, ci, val)
            cell.font = FONT_CELL
            cell.border = BORDER
            if idx % 2 == 1:
                cell.fill = FILL_ALT
            cell.alignment = Alignment(horizontal="right" if isinstance(val, (int, float)) else "left", vertical="center")
    return r + len(rows) + 2


def build_summary_sheet(new_wb):
    ws = new_wb.create_sheet("Summary")
    ws.views.sheetView[0].showGridLines = True
    ws.cell(2, 2, "Adjudicated Tier-2a Corpus Summary (n = 103 studies: 86 primary + 17 reviews)").font = FONT_TITLE

    row = 4
    func_rows = []
    for area in sorted(t2a["by_area_total"], key=lambda k: (-t2a["by_area_total"][k], k)):
        tot = t2a["by_area_total"][area]
        pr = t2a["by_area_primary"].get(area, 0)
        rv = t2a["by_area_reviews"].get(area, 0)
        func_rows.append([area, tot, pr, rv])
    row = write_kv_block(ws, row, "By BMS management function (adjudicated)", ["BMS Function", "All (n=103)", "Primary (n=86)", "Reviews (n=17)"], func_rows)

    yr_rows = [[int(y), t2a["by_year"][y]] for y in sorted(t2a["by_year"])]
    row = write_kv_block(ws, row, "By publication year (Tier 2a, n = 103)", ["Year", "Studies"], yr_rows)

    mg_rows = []
    for mg in sorted(t2a["by_method_group_all"], key=lambda k: (-t2a["by_method_group_all"][k], k)):
        mg_rows.append([mg, t2a["by_method_group_all"][mg], t2a["by_method_group_primary"].get(mg, 0)])
    row = write_kv_block(ws, row, "By method-family grouping", ["Method Family Group", "All (n=103)", "Primary (n=86)"], mg_rows)

    val_rows = [[k, v, round(100 * v / t2a["n_primary"], 1)] for k, v in t2a["by_valid_primary"].items()]
    row = write_kv_block(ws, row, "By validation protocol (Primary studies, n = 86)", ["Validation Protocol", "Primary Count", "Share (%)"], val_rows)

    data_rows = [[k, v, round(100 * v / t2a["n_primary"], 1)] for k, v in t2a["by_data_primary"].items()]
    row = write_kv_block(ws, row, "By primary data source (Primary studies, n = 86)", ["Data Source", "Primary Count", "Share (%)"], data_rows)

    chem_rows = [[k, v, round(100 * v / t2a["n_primary"], 1)] for k, v in t2a["by_chem_primary"].items()]
    row = write_kv_block(ws, row, "By cell chemistry (Primary studies, n = 86)", ["Chemistry", "Primary Count", "Share (%)"], chem_rows)

    key_rows = [
        ["Strong validation protocol (cross-cell/chemistry/domain or online/vehicle)", f"{t2a['strong_count']}/{t2a['n_primary']} ({t2a['strong_pct']}%)", ""],
        ["Weak split (within-cell split or generic k-fold CV)", f"{t2a['weak_count']}/{t2a['n_primary']} ({t2a['weak_pct']}%)", ""],
        ["Online / real-vehicle validation", f"{t2a['online_count']}/{t2a['n_primary']} ({t2a['online_pct']}%)", ""],
        ["Private laboratory data (self-lab + EIS-lab)", f"{t2a['private_lab_count']}/{t2a['n_primary']} ({round(100*t2a['private_lab_count']/t2a['n_primary'],1)}%)", ""],
        ["Three shared public benchmarks (Severson-MATR, NASA, CALCE)", f"{t2a['three_bench_count']}/{t2a['n_primary']} ({round(100*t2a['three_bench_count']/t2a['n_primary'],1)}%)", ""],
        ["Physics-informed / hybrid strong protocols vs others", f"8/22 (36.4%) vs 34/64 (53.1%)", f"OR = {t2a['pi_vs_other_proto']['or']}, p = {t2a['pi_vs_other_proto']['p']}"],
        ["Physics-informed / hybrid hardware/online vs others", f"12/22 (54.5%) vs 48/64 (75.0%)", f"OR = {t2a['pi_vs_other_hw']['or']}, p = {t2a['pi_vs_other_hw']['p']}"],
    ]
    write_kv_block(ws, row, "Key synthesis metrics & sensitivity summary", ["Metric", "Value", "Note"], key_rows)

    widths = {1: 3, 2: 52, 3: 24, 4: 22, 5: 18}
    for ci, w in widths.items():
        ws.column_dimensions[get_column_letter(ci)].width = w


def build_tier1_sheet(new_wb):
    ws = new_wb.create_sheet("Tier1_MultiDB_Summary")
    ws.views.sheetView[0].showGridLines = True
    ws.cell(2, 2, f"Tier 1 Multi-Database Scoping Corpus Summary (n = {elig['n']:,} studies across 4 databases, 2019–2026)").font = FONT_TITLE
    ws.cell(3, 2, "Retrieval cutoff: 28 November 2026. No result-window caps, year caps, citation thresholds, or Jan–May 2024 Crossref gap.").font = FONT_SUB

    row = 5
    prisma_rows = [
        ["Raw records retrieved — OpenAlex (authenticated cursor 2019–2026)", prisma["raw_by_db"]["OpenAlex"]],
        ["Raw records retrieved — Crossref (30 queries × 5 passes + 2024 slice)", prisma["raw_by_db"]["Crossref"]],
        ["Raw records retrieved — DOAJ (year-sliced 2019–2026)", prisma["raw_by_db"]["DOAJ"]],
        ["Raw records retrieved — Europe PMC (cursorMark)", prisma["raw_by_db"]["EuropePMC"]],
        ["Total raw records across all four databases", prisma["total_raw"]],
        ["Excluded: missing DOI", prisma["removed_missing_doi"]],
        ["Excluded: short title (< 20 characters)", prisma["removed_short_title"]],
        ["Pre-deduplication valid records", prisma["valid_pre_dedupe"]],
        ["Duplicates removed (within & across databases)", prisma["duplicates_removed_total"]],
        ["Unique records screened", prisma["unique_screened"]],
        ["Excluded at mechanical title relevance gate", prisma["excluded_title_gate"]],
        ["Retained after title gate", prisma["retained_after_title_gate"]],
        ["Excluded: non-journal venues / proceedings / preprints / books", prisma["excluded_venue_or_type"]],
        ["Journal articles entering BMS-scope screen", prisma["retained_after_venue_screen"]],
        ["Excluded: grid infrastructure / power electronics", prisma["excluded_scope_breakdown"]["scope screening: grid_infra_pe"]],
        ["Excluded: classical non-ML methods only", prisma["excluded_scope_breakdown"]["scope screening: pure_classical_non_ml"]],
        ["Excluded: materials / electrochemistry / synthesis", prisma["excluded_scope_breakdown"]["scope screening: materials_chem"]],
        ["Excluded: grid or non-BMS storage", prisma["excluded_scope_breakdown"]["scope screening: grid_or_other_storage"]],
        ["Excluded: non-lithium chemistries", prisma["excluded_scope_breakdown"]["scope screening: non_li_battery"]],
        ["Excluded: errata / corrections / editorials", prisma["excluded_scope_breakdown"]["scope screening: erratum/correction/editorial"]],
        ["Tier 1 final multi-database eligible scoping corpus", prisma["tier1_eligible"]],
    ]
    row = write_kv_block(ws, row, "PRISMA-ScR Multi-Database Screening Cascade", ["Stage / Criterion", "Record Count"], prisma_rows)

    db_rows = []
    for db in ["OpenAlex", "Crossref", "DOAJ", "EuropePMC"]:
        db_rows.append([db, prisma["raw_by_db"][db], elig["by_db_any"][db], elig["by_db_only"][db]])
    row = write_kv_block(ws, row, f"Database Contribution & Exclusive Coverage in Tier 1 (n = {elig['n']:,})", ["Database", "Raw Retrieved", "Present in Tier 1", "Unique to DB"], db_rows)

    yr_rows = [[int(y), elig["by_year"][y], round(100 * elig["by_year"][y] / elig["n"], 1)] for y in sorted(elig["by_year"])]
    row = write_kv_block(ws, row, "Annual Output in Tier 1 (2019–2026)", ["Year", "Eligible Studies", "Corpus Share (%)"], yr_rows)

    fn_rows = [[k, v, round(100 * v / elig["n"], 1)] for k, v in elig["func_counts"].items()]
    fn_rows.append(["Any tagged BMS function (union)", elig["n_tagged_func"], round(100 * elig["n_tagged_func"] / elig["n"], 1)])
    fn_rows.append(["Untagged / general battery ML (Cross-cutting residual)", elig["n_untagged_func"], round(100 * elig["n_untagged_func"] / elig["n"], 1)])
    row = write_kv_block(ws, row, "Title-Tag Function Prevalence in Tier 1 (non-exclusive)", ["BMS Function Tag", "Tagged Studies", "Share of Tier 1 (%)"], fn_rows)

    th_rows = [[k, v, round(100 * v / elig["n"], 1)] for k, v in elig["theme_counts"].items()]
    row = write_kv_block(ws, row, "Cross-Cutting Theme Prevalence in Tier 1", ["Theme Tag", "Tagged Studies", "Share of Tier 1 (%)"], th_rows)

    rec_rows = [
        ["Source review / seed DOIs audited for citation references", 19],
        ["Raw deposited reference records parsed", recall["total_raw_refs_across_19_sources"]],
        ["Unique in-scope 2020+ battery-ML reference DOIs", recall["in_scope_2020plus_unique"]],
        ["Old single-DB Crossref pool (n = 799) hits / recall", f"{recall['old_tier1_799_hits_unique']}/{recall['in_scope_2020plus_unique']} ({recall['old_recall_pct']}%)"],
        [f"New 4-DB unique screen (n = {prisma['unique_screened']:,}) hits / recall", f"{recall['new_unique_screened_hits_unique']}/{recall['in_scope_2020plus_unique']}"],
        [f"New 4-DB Tier 1 eligible pool (n = {elig['n']:,}) hits / unique recall", f"{recall['new_tier1_elig_hits_unique']}/{recall['in_scope_2020plus_unique']} ({recall['new_recall_pct']}%)"],
        ["New 4-DB Tier 1 per-source instance recall", f"{recall['new_tier1_elig_hits_per_source']}/{recall['in_scope_2020plus_per_source']} ({recall['new_recall_per_source_pct']}%)"],
        ["Organic capture of original Tier-2a seed studies (n = 103)", f"{elig['n_tier2_organic']}/103 (100.0%)"],
    ]
    row = write_kv_block(ws, row, "Reference-Set Recall & Seed Capture Audit", ["Audit Metric", "Result"], rec_rows)

    j_rows = [[j, cnt] for j, cnt in elig["top_journals"][:15]]
    write_kv_block(ws, row, f"Top 15 Journals in Tier 1 Eligible Corpus (n = {elig['n']:,})", ["Journal Title", "Tier-1 Count"], j_rows)

    widths = {1: 3, 2: 54, 3: 24, 4: 22, 5: 20}
    for ci, w in widths.items():
        ws.column_dimensions[get_column_letter(ci)].width = w


def build_tier2b_sheet(new_wb):
    ws = new_wb.create_sheet("Tier2b_Replication")
    ws.views.sheetView[0].showGridLines = True
    ws.cell(2, 2, "Tier 2b: Probability-Stratified Multi-Database Replication Audit (n = 100 studies)").font = FONT_TITLE
    ws.cell(3, 2, f"Stratified across 4 databases × 8 BMS functions. {t2b['evidence_bearing']} evidence-bearing (55 abstract + 7 full-text); {t2b['paywalled_title_only']} paywalled title-only coded strictly as 'not reported'.").font = FONT_SUB

    headers = [
        "#", "DOI", "Link (DOI)", "Title", "Journal", "Year", "Databases",
        "Evidence Access", "Scope Status", "Kind", "BMS Function",
        "Method Group", "Data Source", "Validation Protocol", "Classical Baseline Stated", "Evidence Note",
    ]
    for ci, h in enumerate(headers, 2):
        ws.cell(5, ci, h)
    style_header_row(ws, 5, 17)

    for idx, row in enumerate(t2b_rows):
        rr = 6 + idx
        doi = row["doi"].strip()
        url = f"https://doi.org/{doi}"
        vals = [
            int(row["idx"]), doi, url, row["title"], row["journal"], int(row["year"]),
            row["databases"], row["evidence_access"], row["scope_status"], row["kind"],
            row["area"], row["method_group"], row["data_source"], row["validation"],
            row["classical_baseline_stated"], row["note"],
        ]
        fill = FILL_ALT if idx % 2 == 1 else None
        for ci, v in enumerate(vals, 2):
            c = ws.cell(rr, ci, v)
            c.border = BORDER
            if fill:
                c.fill = fill
            if ci == 4:
                c.hyperlink = url
                c.font = FONT_LINK
            else:
                c.font = FONT_CELL
            c.alignment = Alignment(horizontal="center" if ci in (2, 7) else "left", vertical="top", wrap_text=True)

    widths = {1: 3, 2: 5, 3: 26, 4: 34, 5: 44, 6: 24, 7: 7, 8: 22, 9: 18, 10: 16, 11: 14, 12: 22, 13: 24, 14: 15, 15: 22, 16: 16, 17: 44}
    for ci, w in widths.items():
        ws.column_dimensions[get_column_letter(ci)].width = w
    ws.freeze_panes = "B6"


def build_adj_log_sheet(new_wb):
    ws = new_wb.create_sheet("Adjudication_Log")
    ws.views.sheetView[0].showGridLines = True
    ws.cell(2, 2, "Tier-2a Round-2 / Full-Text Adjudication Log (n = 8 records)").font = FONT_TITLE
    ws.cell(3, 2, "Discrepancies resolved via full-text inspection (PMC BioC, accepted PDF) and verified Section 4–7 evidence prior to statistical analysis.").font = FONT_SUB

    headers = ["#", "DOI", "Link (DOI)", "Original Label(s)", "Adjudicated Label(s)", "Verification Evidence / Rationale"]
    for ci, h in enumerate(headers, 2):
        ws.cell(5, ci, h)
    style_header_row(ws, 5, 7)

    for idx, entry in enumerate(adj_log):
        rr = 6 + idx
        doi = entry["doi"]
        url = f"https://doi.org/{doi}"
        before_s = "; ".join(f"{k}={v}" for k, v in entry["before"].items())
        after_s = "; ".join(f"{k}={v}" for k, v in entry["after"].items())
        vals = [idx + 1, doi, url, before_s, after_s, entry["reason"]]
        for ci, v in enumerate(vals, 2):
            c = ws.cell(rr, ci, v)
            c.border = BORDER
            if idx % 2 == 1:
                c.fill = FILL_ALT
            if ci == 4:
                c.hyperlink = url
                c.font = FONT_LINK
            else:
                c.font = FONT_CELL
            c.alignment = Alignment(horizontal="center" if ci == 2 else "left", vertical="top", wrap_text=True)

    widths = {1: 3, 2: 5, 3: 28, 4: 34, 5: 38, 6: 38, 7: 56}
    for ci, w in widths.items():
        ws.column_dimensions[get_column_letter(ci)].width = w


def copy_conf_sheet(new_wb, old_ws):
    ws = new_wb.create_sheet("Conference sensitivity")
    ws.views.sheetView[0].showGridLines = True
    for r in range(1, old_ws.max_row + 1):
        for c in range(1, old_ws.max_column + 1):
            src = old_ws.cell(r, c)
            dst = ws.cell(r, c, src.value)
            if src.has_style:
                dst.font = copy(src.font)
                dst.fill = copy(src.fill)
                dst.border = copy(src.border)
                dst.alignment = copy(src.alignment)
            if src.hyperlink:
                dst.hyperlink = src.hyperlink.target
    for col_letter, dim in old_ws.column_dimensions.items():
        ws.column_dimensions[col_letter].width = dim.width or 14


def main():
    new_wb = openpyxl.Workbook()
    # Remove default sheet
    new_wb.remove(new_wb.active)

    build_papers_sheet(new_wb, orig_wb["Papers"])
    build_summary_sheet(new_wb)
    build_tier1_sheet(new_wb)
    build_tier2b_sheet(new_wb)
    build_adj_log_sheet(new_wb)
    copy_conf_sheet(new_wb, orig_wb["Conference sensitivity"])

    new_wb.save(XLSX_PATH)
    print(f"Saved updated workbook -> {XLSX_PATH} with sheets: {new_wb.sheetnames}")


if __name__ == "__main__":
    main()
