#!/usr/bin/env python3
"""Rebuild Cover_Letter.docx, S1_Checklist_PRISMA_ScR.docx/.pdf,
S2_Appendix_Robustness_Material.docx/.pdf, and 00_README_Submission_Guide.docx
from verified multi-database JSON/CSV artifacts and exact query files.
"""
import csv
import json
import subprocess
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

BASE = Path("/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/multidb")
ORIG = Path("/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/orig_repo/corpus")
PKG = Path("/home/touhid/Downloads/PLOS_ONE_submission_package (1)/PLOS_ONE_submission_package")

prisma = json.loads((BASE / "prisma_counts.json").read_text())
elig = json.loads((BASE / "eligible_corpus_multidb.json").read_text())
recall = json.loads((BASE / "recall_audit_multidb.json").read_text())
t2a = json.loads((BASE / "tier2a_stats.json").read_text())
t2b = json.loads((BASE / "tier2b_stats.json").read_text())
adj_log = json.loads((BASE / "adjudication_log.json").read_text())
queries = [q.strip() for q in (ORIG / "queries.txt").read_text().splitlines() if q.strip()]
tag_terms = json.loads((ORIG / "tagging_terms.json").read_text())
t2b_rows = list(csv.DictReader((BASE / "tier2b_coded.csv").open()))

TITLE = (
    "Validation practice in machine-learning battery management research: "
    "a multi-database scoping review of 9,609 eligible studies with "
    "in-depth classification and stratified replication audit"
)


def init_doc(font_name="Calibri", size=10.5):
    doc = docx.Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.8)
        sec.bottom_margin = Inches(0.8)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
    style = doc.styles["Normal"]
    style.font.name = font_name
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    style.paragraph_format.space_after = Pt(5)
    style.paragraph_format.line_spacing = 1.15
    return doc


def add_h1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(11)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(13)
    r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)
    return p


def add_h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(0x1E, 0x40, 0xAF)
    return p


def add_para(doc, text="", bold_prefix=None, italic=False, size=None, space_after=5):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        if size:
            rb.font.size = Pt(size)
    if text:
        r = p.add_run(text)
        r.italic = italic
        if size:
            r.font.size = Pt(size)
    return p


def add_bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
    p.add_run(text)
    return p


def style_table(doc, headers, rows, col_widths=None, font_size=9.0):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    for ci, h in enumerate(headers):
        cell = tbl.rows[0].cells[ci]
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="1E3A5F"/>')
        cell._tc.get_or_add_tcPr().append(shading)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(font_size)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = tbl.rows[ri + 1].cells[ci]
            if ri % 2 == 1:
                shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>')
                cell._tc.get_or_add_tcPr().append(shading)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(str(val))
            r.font.size = Pt(font_size)
    if col_widths:
        for row in tbl.rows:
            for ci, w in enumerate(col_widths):
                row.cells[ci].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)
    return tbl


# ==============================================================================
# 1. Cover Letter
# ==============================================================================
def make_cover_letter():
    doc = init_doc(size=10.5)
    add_para(doc, "28 November 2026", space_after=2)
    add_para(doc, "The Editors\nPLOS ONE", space_after=8)
    add_para(doc, TITLE, bold_prefix="Re: Resubmission of a Research Article (previously PONE-D-26-59489) – ", space_after=8)
    add_para(doc, "Dear Editors,", space_after=6)

    add_para(
        doc,
        f"We thank the editorial team for the careful initial assessment of our previous submission (PONE-D-26-59489) and the clear guidance pointing to PLOS ONE’s systematic and scoping review standards (#loc-systematic-reviews-and-meta-analyses). In response, we have completely overhauled the literature search, data synthesis, statistical reporting, and package documentation, and submit our revised manuscript, “{TITLE},” as a Research Article. All authors have read and approved the revised version, which is original and not under consideration elsewhere."
    )
    add_para(doc, "Specifically, this revision resolves every concern raised in the editorial decision in four concrete ways:")

    add_bullet(
        doc,
        "Replaced the capped single-database Crossref pass (799 records) with an uncapped, programmatic search executed on 28 November 2026 across four independent scholarly databases — OpenAlex (19,789 raw records via authenticated cursor=* pagination across the full 2019–2026 corpus), Crossref (15,000 raw records, including a dedicated 2024 pass eliminating the prior January–May 2024 gap), DOAJ (3,178 raw records), and Europe PMC (1,020 raw records) — totaling 38,987 raw records and 26,334 unique records screened uniformly to yield 9,609 peer-reviewed Tier-1 eligible studies (2019–2026). Against 560 unique 2020+ in-scope benchmark references, Tier-1 recall rose from 16.6% to 80.0% (448/560 unique DOIs; 506/623 = 81.2% per-source instances), capturing all 103 Tier-2a seed studies organically (100%).",
        bold_prefix="1. Multi-database systematic retrieval (9,609 eligible studies): "
    )
    add_bullet(
        doc,
        "Tested directly whether conclusions drawn from the adjudicated Tier-2a core (n = 103: 86 primary-application papers + 17 reviews; two-round reliability kappa = 0.92–1.00) hold across the broader four-database population using a new probability-stratified random sample of 100 Tier-1 studies (Tier 2b) stratified across all 4 databases and 8 BMS functions. Among 62 evidence-bearing studies (55 abstracts + 7 open-access full texts), mechanical screening precision is 75.8% (47/62), and determinable primaries replicate both weak trajectory-leaking split prevalence (20.8% vs 18.6% in Tier 2a, Fisher's exact p = 0.775) and scarce strong/online testing (41.7% strong vs 48.8%, p = 0.645; 5.0% online vs 9.3%, p = 0.501), while quantifying widespread paywall/abstract reporting opacity (38% title-only; 16 of 40 in-scope primaries omitting split isolation).",
        bold_prefix="2. Stratified multi-database replication cohort (Tier 2b, n = 100) and adjudication: "
    )
    add_bullet(
        doc,
        "Added formal Research Questions (RQ1–RQ4) and Population–Concept–Context (PCC) criteria (Section 1.3); promoted the PRISMA-ScR flowchart to Fig 1 (placed in Section 2; heatmap renumbered to Fig 2, evolution to Fig 3, benchmark saturation to Fig 4); added exact power bounds (>=33 percentage-point MDE at 80% power) and 95% confidence intervals alongside label-noise sensitivity bounds; and added all verbatim search queries, endpoints, pagination logic, and screening regexes in S2 Appendix (section S8) and S4 File.",
        bold_prefix="3. Full PLOS ONE guideline compliance and transparency: "
    )
    add_bullet(
        doc,
        "Rather than relying on an external preliminary repository link, all underlying data and executable artifacts are provided directly within the submission as S1 Checklist, S2 Appendix (sections S1–S9), S3 Data (6-sheet workbook including Tier1_MultiDB_Summary, Tier2b_Replication, and Adjudication_Log), and S4 File (the full 26,334-row screening log, 9,609 Tier-1 corpus, term lists, Codebook v1.1, and Python scripts), mirrored on GitHub.",
        bold_prefix="4. Complete self-contained evidentiary record (S1–S4): "
    )

    add_para(
        doc,
        "In accordance with PLOS policy on artificial-intelligence tools, writing-assistance tools were used solely for grammar and readability editing, an AI assistant (coder D) supported an exploratory post-freeze validation re-code in the preliminary draft, and for this multi-database revision all eight Round-2 Tier-2a adjudications and all 100 Tier-2b replication records were verified directly by the authors against retrieved abstracts, PMC BioC XML/full-text PDFs, and released code repositories (Methods, Section 2.4). The study received no funding, and the authors declare no competing interests. Consistent with PLOS’s Research4Life Group A waiver policy, the corresponding author is based at Leading University, Sylhet, Bangladesh, and the work is unfunded."
    )
    add_para(doc, "Thank you for reconsidering our revised manuscript. We look forward to the reviewers’ comments.")
    add_para(doc, "Yours sincerely,\nHussain Touhid Siddiquee\nCorresponding author, on behalf of all authors\nDepartment of Electrical and Electronic Engineering, Leading University, Sylhet, Bangladesh\nE-mail: touhidsiddiqueeraj@gmail.com | Telephone: +880 1930 317225 | ORCID: 0009-0002-8804-6195", space_after=2)

    out = PKG / "01_Cover_Letter" / "Cover_Letter.docx"
    doc.save(out)
    print(f"Saved {out}")


# ==============================================================================
# 2. S1 Checklist (PRISMA-ScR)
# ==============================================================================
def make_s1_checklist():
    doc = init_doc(size=9.5)
    add_h1(doc, "S1 Checklist. Completed PRISMA Extension for Scoping Reviews (PRISMA-ScR) checklist")
    add_para(doc, TITLE, bold_prefix="Manuscript: ", size=9.5, space_after=2)
    add_para(doc, "Research Article (scoping review)", bold_prefix="Article type: ", size=9.5, space_after=2)
    add_para(
        doc,
        "Section numbers, figures (Fig 1–4), tables (Table 1–9), and PDF page numbers (p. 1–44) correspond to the compiled 44-page revised Manuscript.pdf. Supporting Information files S1 Checklist, S2 Appendix (sections S1–S9), S3 Data, and S4 File are bundled with this submission. Checklist items follow Tricco et al., Ann Intern Med. 2018;169(7):467–473.",
        italic=True, size=9.0, space_after=6
    )

    rows = [
        ["1", "Title", "Identify the report as a scoping review.", "Title (p. 1): “…a multi-database scoping review of 9,609 eligible studies with in-depth classification and stratified replication audit”."],
        ["2", "Structured summary", "Provide a structured summary of background, objectives, sources, charting/methods, results, limitations, and conclusions.", "Abstract (p. 1; 276 words): PCC scope, non-registration status, 4 databases (2019–2026), Tier-1 (9,609), Tier-2a (103), Tier-2b (100) findings, power/paywall limitations, and safety-standards conclusions."],
        ["3", "Rationale", "Describe the rationale for the review in the context of what is already known.", "Section 1.1–1.2 (p. 2–3): BMS inference stakes and absence of multi-database validation-protocol audits across prior surveys."],
        ["4", "Objectives", "Provide an explicit statement of the questions and objectives (PCC framework).", "Section 1.3 (p. 3–4): Formal Population–Concept–Context eligibility definition and four numbered Research Questions (RQ1–RQ4)."],
        ["5", "Protocol and registration", "Indicate whether a review protocol exists, whether it is registered, and where to access it.", "Abstract (p. 1) & Section 2 opening paragraph (p. 5): states no review protocol was pre-registered; complete search strings, screening rules, Codebook v1.1, and pipeline archived in S2 Appendix (S8), S3 Data, and S4 File."],
        ["6", "Eligibility criteria", "Specify characteristics of the sources of evidence used as eligibility criteria and rationale.", "Section 1.3 (PCC, p. 3–4) and Section 2.2 (p. 6–8): 2019–2026 journal articles, title battery+ML gate, Stage 2 journal-only filter, Stage 3 BMS/ML scope rules."],
        ["7", "Information sources", "Describe all information sources in the search and the date last searched.", "Section 2.1 (p. 5–6): OpenAlex, Crossref, DOAJ, and Europe PMC; last searched 28 November 2026; benchmark recall audit against 19 review/seed sources in S2 Appendix (S4)."],
        ["8", "Search", "Present the full electronic search strategy for at least one database, including limits.", "Section 2.1 (p. 5–6) and S2 Appendix, section S8: verbatim search strings, API endpoints, pagination logic, 30 Crossref queries, and exact exclusion regexes released in S4 File."],
        ["9", "Selection of sources of evidence", "State the process for selecting sources of evidence across screening and charting tiers.", "Section 2.2 & Fig 1 (p. 6–8): 38,987 raw -> 38,515 valid -> 26,334 unique -> 11,623 title-gated -> 11,005 journal -> 9,609 Tier-1 eligible; Tier 2a (103) + stratified Tier 2b (100); 26,334-row log in S4 File."],
        ["10", "Data charting process", "Describe methods of charting data, calibration, and independent/duplicate processes.", "Section 2.3 (p. 9–10): 6-field coding, two-round 30-paper IRR (kappa = 0.92–1.00), Codebook v1.1, 8 Round-2 full-text adjudications (S3 Data Adjudication_Log), and author verification of 100 Tier-2b records (S2 Appendix S7, S9)."],
        ["11", "Data items", "List and define all variables for which data were charted and simplifications made.", "Section 2.3 (p. 9–10): management function, method family, chemistry, data source, validation protocol (strong/weak/env definitions), baseline disclosure, and not-reported rule under Codebook v1.1."],
        ["12", "Critical appraisal of individual sources", "If done, present rationale and methods; if not done, explain.", "Consistent with scoping-review methodology, no formal risk-of-bias weighting was performed; instead, split-isolation protocol rigor, dataset concentration, and baseline reporting are charted directly as primary evidence characteristics (Section 3.3–3.4; S2 Appendix S7, S9)."],
        ["13", "Synthesis of results", "Describe methods of handling and summarizing the charted data.", "Section 2.2–2.3 (p. 6–10) and Section 3 (p. 11–19): programmatic multi-database bibliometrics, Fisher exact tests w/ 95% CIs, MDE power (S3), Monte Carlo label-noise bounds (S2), stratified Tier-2b replication, and function-level qualitative critique (Sections 4–8)."],
        ["14", "Selection of sources of evidence (results)", "Give numbers of sources screened, assessed, and included, with exclusion reasons and flow diagram.", "Fig 1 (PRISMA-ScR flowchart, p. 8) & Section 2.2 (p. 6–8): itemizes all counts from 38,987 raw to 9,609 Tier 1 (incl. Stage 3 breakdowns: 456 grid PE, 319 non-ML, 460 materials, 74 storage, 73 non-Li, 14 errata) and Tier 2a/2b."],
        ["15", "Characteristics of sources of evidence", "For each source of evidence, present characteristics and citations.", "Sections 3.1–3.2, Fig 2–3, Tables 1–3 & 5 (p. 11–17, 23); complete per-paper tables in S3 Data (Papers, Tier1_MultiDB_Summary, Tier2b_Replication)."],
        ["16", "Critical appraisal within sources", "Present data on critical appraisal within sources, if done.", "See Item 12: design-level validation protocol distributions are synthesized in Sections 3.3–3.4, Table 1, Table 4, and S3 Data."],
        ["17", "Results of individual sources", "For each included source, present the relevant charted data.", "Sections 4–8 (p. 18–27), Table 5 (p. 23), S3 Data (all 103 Tier-2a rows & 100 Tier-2b rows with DOIs), and S2 Appendix (sections S6, S7, S9)."],
        ["18", "Synthesis of results", "Summarize the charting results in relation to the review questions and objectives.", "Section 3.1–3.4 (p. 11–19; Fig 2–4, Tables 1–4), Section 9.1 (safety-standards mapping, Table 7, p. 28–30), and Section 9.2 (prior reviews, Table 8, p. 29–31)."],
        ["19", "Summary of evidence", "Summarize main results, link to review questions, and consider relevance to key groups.", "Section 9 (p. 28–32): six structural gaps, standards mapping (Table 7), seven research directions (Section 9.3), and 12-item BMS-ML-RC checklist (Table 9, p. 32)."],
        ["20", "Limitations", "Discuss the limitations of the scoping review process.", "Section 2.3 (p. 9–10) and Section 3.4 (p. 17–19): paywall title-only opacity (38/100 in Tier 2b), non-pre-registered protocol, design-only split coding without full code execution audit, and Tier-2a MDE power (>=33 pp)."],
        ["21", "Conclusions (optional)", "Provide a general interpretation of results and implications.", "Section 10 (p. 32–33): synthesis of multi-database evidence, validation gaps, standards implications, and separation of reasoning agents from safety envelopes."],
        ["22", "Funding (optional)", "Describe sources of funding and role of funders.", "Funding statement (p. 43): the authors received no specific funding for this work."],
    ]
    style_table(doc, ["#", "Item", "PRISMA-ScR Requirement", "Location in Revised Manuscript"], rows, col_widths=[0.4, 1.3, 2.2, 3.0], font_size=8.5)
    add_para(doc, "All 20 essential PRISMA-ScR items and both optional items (21–22) are completed and verified against the revised 44-page manuscript.", size=9.0)

    out_docx = PKG / "03_Supporting_Information" / "S1_Checklist_PRISMA_ScR.docx"
    doc.save(out_docx)
    print(f"Saved {out_docx}")
    return out_docx


# ==============================================================================
# 3. S2 Appendix (S1–S9)
# ==============================================================================
def make_s2_appendix():
    doc = init_doc(size=10.0)
    add_h1(doc, "S2 Appendix. Robustness Material, Verbatim Search Strategies, and Replication Audit")
    add_para(doc, TITLE, bold_prefix="Manuscript: ", italic=False, space_after=3)
    add_para(
        doc,
        "This supplement consolidates all robustness analyses, full-text adjudications, verbatim four-database search strings, screening exclusion rules, and the probability-stratified Tier-2b replication audit supporting the revised manuscript (Sections 2.1–2.4, Sections 3.1–3.4, Figs 1–4, and Tables 1–9). Every count is deterministically reproducible from Supporting Information files S3 Data (S3_Data_ML-BMS-Corpus.xlsx) and S4 File (S4_File_MultiDB_Pipeline_and_Logs.zip), mirrored on GitHub.",
        italic=True, space_after=6
    )

    # S1
    add_h2(doc, "S1. Interpretation rules for every quantitative claim")
    add_para(doc, "Five explicit rules govern how quantitative statements in the manuscript are scoped:")
    add_bullet(doc, "Measurements coded across full texts (method family, chemistry, validation split architecture, primary data source) describe the adjudicated Tier-2a core (n = 103: 86 primary-application papers + 17 reviews) and are verified for population generalization via Tier 2b (Rule 5).", bold_prefix="Rule 1 (Tier-2a-scoped analytical claims): ")
    add_bullet(doc, f"Tier-1 bibliometrics (n = {elig['n']:,} journal articles, 2019–2026) represent the uncapped four-database screening yield (OpenAlex, Crossref, DOAJ, Europe PMC; {prisma['unique_screened']:,} unique DOIs screened uniformly). Function shares use non-exclusive title tagging (73.0% tagged with >=1 function; 98.8% match across 80 adjudicated Tier-2a core-area studies) and are never summed across multi-label functions.", bold_prefix="Rule 2 (Tier-1 multi-database population claims): ")
    add_bullet(doc, f"Claims of earliest appearance (e.g., 2026 LLM estimators in Tier 2a) explicitly incorporate Tier-1 capture of 2025 journal LLM prior art (10.1109/tec.2025.3548400) and bounded ~{recall['new_recall_pct']}% benchmark recall (S4).", bold_prefix="Rule 3 (Recall-bounded precedence claims): ")
    add_bullet(doc, "The physics-informed versus other method-family contrast (36.4% vs 53.1% strong protocols, Fisher's exact p = 0.22; hardware/online 54.5% vs 75.0%, p = 0.105) is underpowered for small/moderate gaps (MDE >= 33 percentage points at 80% power, S3) and is reported strictly as no detectable difference.", bold_prefix="Rule 4 (Non-significance is not equivalence): ")
    add_bullet(doc, f"Tier 2b (n = 100) uses stratified probability sampling across all 4 databases and 8 BMS functions to benchmark both Stage 1–3 mechanical screening precision ({t2b['mechanical_precision_pct']}%) and external prevalence of validation gaps across the {elig['n']:,}-study pool.", bold_prefix="Rule 5 (Stratified replication check): ")

    # S2
    add_h2(doc, "S2. Label-noise sensitivity envelope (adjudicated n = 86 primary studies)")
    sym = t2a["sensitivity_symmetric"]
    s2w = t2a["sensitivity_strong_to_weak"]
    add_para(
        doc,
        f"To propagate uncertainty observed in blind Round-1 two-coder re-coding (n = 30 stratified sample; validation kappa = 0.48, strong/non-strong kappa = 0.52; lifted to kappa = 0.92 and 0.83 under Codebook v1.1 Round 2) across the adjudicated 86 primary Tier-2a studies, 4,000 seeded Monte Carlo draws (seed = 7) perturbed binary strong-protocol indicators (observed baseline: {t2a['strong_count']}/{t2a['n_primary']} = {t2a['strong_pct']}%)."
    )
    add_bullet(doc, f"Flip rate drawn from N(0.3167, 0.02^2), truncated at 0. Strong-protocol count spans {sym['count_95pct'][0]}–{sym['count_95pct'][1]} of 86 ({sym['share_95pct'][0]}%–{sym['share_95pct'][1]}%; median {sym['median_count']}, {sym['median_share_pct']}%), with the physics-informed Fisher test remaining non-significant (p >= 0.05) in {sym['non_sig_pct']}% of draws.", bold_prefix="Symmetric scenario: ")
    add_bullet(doc, f"Strong labels demoted at observed strong-to-weak recode rate N(16/26 = 0.6154, 0.02^2). Strong-protocol count spans {s2w['count_95pct'][0]}–{s2w['count_95pct'][1]} of 86 ({s2w['share_95pct'][0]}%–{s2w['share_95pct'][1]}%; median {s2w['median_count']}, {s2w['median_share_pct']}%), with non-significance preserved in {s2w['non_sig_pct']}% of draws.", bold_prefix="Directional worst-case abstract fallback bound: ")

    # S3
    add_h2(doc, "S3. Minimum-detectable-effect (MDE) and 95% CI power analysis")
    add_para(
        doc,
        "Comparing adjudicated Physics-informed / hybrid primary studies (n1 = 22) against all other primary families (n2 = 64): under strict protocol-only isolation, strong share is 8/22 (36.4%) vs 34/64 (53.1%) (Fisher's exact OR = 0.504, 95% CI [0.161, 1.512], p = 0.220); including experimental hardware demonstration, 12/22 (54.5%) vs 48/64 (75.0%) (OR = 0.400, 95% CI [0.130, 1.260], p = 0.105). Exact two-sided Fisher power evaluation (alpha = 0.05, baseline p0 = 0.531) yields 80.3% power only when true p1 >= 0.86 (+33 percentage points) or p1 <= 0.19 (-34 percentage points); true moderate differences remain statistically indistinguishable at n = 86."
    )

    # S4
    add_h2(doc, "S4. Multi-database reference-set recall audit")
    add_para(
        doc,
        f"Across the {recall['total_raw_refs_across_19_sources']:,} deposited references extracted from the 19 review and seed source DOIs, {recall['in_scope_2020plus_unique']} unique DOIs ({recall['in_scope_2020plus_per_source']} per-source citation instances) met 2020+ battery-ML title criteria. Our initial capped Crossref retrieval (799 eligible) captured {recall['old_tier1_799_hits_unique']}/{recall['in_scope_2020plus_unique']} ({recall['old_recall_pct']}%). In this four-database overhaul, Tier 1 (n = {elig['n']:,}) captures {recall['new_tier1_elig_hits_unique']}/{recall['in_scope_2020plus_unique']} unique references ({recall['new_recall_pct']}%; {recall['new_tier1_elig_hits_per_source']}/{recall['in_scope_2020plus_per_source']} = {recall['new_recall_per_source_pct']}% per-source instances) and organically retrieves 103/103 Tier-2a seed studies (100%, including 10.1109/tec.2025.3548400). The uncaptured ~{100.0 - recall['new_recall_pct']:.1f}% represent conference proceedings, arXiv/preprints, or electrochemistry/material studies excluded intentionally at Stage 2–3."
    )

    # S5
    add_h2(doc, "S5. Abstract-level baseline and legacy probes")
    add_para(
        doc,
        f"S5.1 Legacy pool probe context: In the initial single-database study, an 18-paper abstract probe found 0/18 reporting isolation protocols; that small exploratory probe is superseded here by the probability-stratified 100-study multi-database Tier-2b audit (section S9). S5.2 Baseline-comparison screen: Only 4 of 38 abstract-screenable Tier-2a primary studies (10.5%) reported a direct classical-model baseline on identical data; similarly, only 11/40 [27.5%] of evidence-bearing Tier-2b primaries stated a classical baseline (leaving >70% without any reported baseline)."
    )

    # S6
    add_h2(doc, "S6. Descriptive conference-venue sensitivity set (n = 14)")
    add_para(
        doc,
        f"Because Stage 2 retains peer-reviewed journal articles exclusively (excluding {prisma['excluded_venue_or_type']:,} non-journal records in the multi-database screen), our 14-paper Crossref-verified IEEE/ACC/ECC/VPPC proceedings probe remains archived in S3 Data sheet 'Conference sensitivity' (14 papers, 2019–2025), confirming no evidence that excluding conference abstracts biases validation rates upward."
    )

    # S7
    add_h2(doc, "S7. Tier-2a validation audit, Round-2 adjudications, and boundary nuances")
    add_para(
        doc,
        "Following Coder-D exploratory re-coding and author verification against accepted-manuscript PDFs, Europe PMC BioC XML full texts, and public code repositories, all eight confirmed discrepancies were formally adjudicated before computing final statistics (archived in S3 Data sheet 'Adjudication_Log'). Table S1 details every adjudicated change."
    )
    adj_rows = []
    for entry in adj_log:
        b = "; ".join(f"{k}={v}" for k, v in entry["before"].items())
        a = "; ".join(f"{k}={v}" for k, v in entry["after"].items())
        adj_rows.append([entry["doi"], b, a, entry["reason"]])
    style_table(doc, ["DOI", "Original Value(s)", "Adjudicated Value(s)", "Verification Evidence"], adj_rows, col_widths=[1.6, 1.4, 1.4, 2.5], font_size=8.0)

    add_para(
        doc,
        "Three Codebook v1.1 boundary nuances are preserved transparently without altering the 86-primary split schema: (1) 10.1016/j.est.2023.106931 (cell balancing) and 10.1016/j.est.2023.107575 (curvilinear Manhattan distance fault diagnosis) employ analytical statistical/voltage thresholds rather than supervised ML architectures (logged as non-ML under v1.1); and (2) 10.1016/j.jpowsour.2024.235609 (containerized BESS SOC) sits on stationary prototype cell-string measurements rather than road-vehicle telemetry."
    )

    # S8 (NEW - Full verbatim search strategies)
    add_h2(doc, "S8. Verbatim four-database search strategies, pagination, and screening rules (new)")
    add_para(
        doc,
        f"Executed 28 November 2026 across 2019–2026 without per-query top-20 caps or January–May 2024 blind spots ({prisma['total_raw']:,} raw records -> {prisma['unique_screened']:,} unique DOIs -> {prisma['tier1_eligible']:,} Tier-1 eligible):"
    )
    add_bullet(
        doc,
        f"Endpoint: https://api.openalex.org/works | Authenticated cursor=* pagination (per-page=200, OPENALEX_API_KEY env var) over the full 2019–2026 journal corpus using filter=title_and_abstract.search:(\"lithium-ion\" OR \"li-ion\" OR \"battery management\" OR \"state of charge\" OR \"state-of-charge\" OR \"state of health\" OR \"state-of-health\" OR \"remaining useful life\" OR \"battery cycle life\" OR \"cycle life\" OR \"battery lifetime\" OR \"battery life\" OR \"battery degradation\" OR \"thermal runaway\" OR \"thermal management\" OR \"battery fault\" OR \"cell balancing\" OR \"fast charging\" OR \"lithium plating\" OR \"battery pack\") AND (\"machine learning\" OR \"deep learning\" OR \"neural network\" OR \"physics-informed\" OR \"gaussian process\" OR \"transfer learning\" OR \"reinforcement learning\" OR \"bayesian optimization\" OR \"digital twin\" OR \"support vector\" OR \"random forest\" OR \"large language model\" OR \"foundation model\" OR \"graph neural\" OR \"transformer\" OR \"lstm\" OR \"gru\" OR \"data-driven\" OR \"autoencoder\" OR \"explainable\" OR \"interpretable\" OR \"semi-supervised\" OR \"few-shot\" OR \"self-supervised\" OR \"federated learning\" OR \"xgboost\" OR \"lightgbm\" OR \"ensemble learning\"),publication_year:2019-2026,type:article. Yield: {prisma['raw_by_db']['OpenAlex']:,} raw records (99 cursor pages); {elig['by_db_any']['OpenAlex']:,} in Tier 1 ({elig['by_db_only']['OpenAlex']:,} OpenAlex-only).",
        bold_prefix="OpenAlex: "
    )
    add_bullet(
        doc,
        f"Endpoint: https://api.crossref.org/works | Five passes × 30 verbatim domain queries (rows=100, type:journal-article): (1) 2020–2026 citation-sorted; (2) 2020–2022; (3) 2023; (4) dedicated 2024-01-01..2024-12-31 slice; (5) 2025–2026 relevance-sorted. Yield: {prisma['raw_by_db']['Crossref']:,} rows; {elig['by_db_any']['Crossref']:,} in Tier 1 ({elig['by_db_only']['Crossref']:,} Crossref-only).",
        bold_prefix="Crossref: "
    )
    add_bullet(
        doc,
        f"Endpoint: https://doaj.org/api/search/articles/ | Year-sliced 2019..2026 exhaustive pagination (pageSize=50) across open-access battery and BMS ML title terms, avoiding per-query window caps. Yield: {prisma['raw_by_db']['DOAJ']:,} raw records; {elig['by_db_any']['DOAJ']:,} in Tier 1 ({elig['by_db_only']['DOAJ']:,} DOAJ-only).",
        bold_prefix="DOAJ: "
    )
    add_bullet(
        doc,
        f"Endpoint: https://www.ebi.ac.uk/europepmc/webservices/rest/search | Exhaustive cursorMark pagination (resultType=core, pageSize=250, PUB_YEAR:[2019 TO 2026]) for biomedical/open-access PMC full-text records. Yield: {prisma['raw_by_db']['EuropePMC']:,} raw records; {elig['by_db_any']['EuropePMC']:,} in Tier 1 ({elig['by_db_only']['EuropePMC']:,} Europe PMC-only).",
        bold_prefix="Europe PMC: "
    )

    add_para(doc, "Verbatim 30 Crossref query strings (from rules/queries.txt in S4 File):", bold_prefix="", size=9.5, space_after=2)
    q_rows = [[str(i + 1), q] for i, q in enumerate(queries)]
    style_table(doc, ["#", "Verbatim Query String"], q_rows, col_widths=[0.45, 6.45], font_size=8.0)

    add_para(doc, "Deterministic Stage 1–3 Screening & Tagging Terms (from rules/tagging_terms.json & build_tier1_multidb.py in S4 File):", space_after=3)
    add_para(doc, f"Stage 1 Title Battery Terms ({len(tag_terms['battery_terms'])}): " + ", ".join(tag_terms["battery_terms"]), size=8.5, space_after=2)
    add_para(doc, f"Stage 1 Title ML/Algorithm Terms ({len(tag_terms['ml_terms'])}): " + ", ".join(tag_terms["ml_terms"]), size=8.5, space_after=2)
    sc = prisma["excluded_scope_breakdown"]
    add_para(
        doc,
        f"Stage 2–3 Deterministic Exclusions: Non-journal venues/proceedings/preprints/chapters (n = {prisma['excluded_venue_or_type']:,}); BMS-boundary & non-ML exclusions (n = {prisma['excluded_scope']:,}): grid infrastructure / power electronics ({sc['scope screening: grid_infra_pe']}), pure classical non-ML without learning keywords ({sc['scope screening: pure_classical_non_ml']}), materials / DFT / cathode synthesis ({sc['scope screening: materials_chem']}), stationary grid or non-BMS storage ({sc['scope screening: grid_or_other_storage']}), non-Li chemistries such as lead-acid / redox-flow / Na-ion ({sc['scope screening: non_li_battery']}), and errata/corrections/editorials ({sc['scope screening: erratum/correction/editorial']}).",
        size=8.5, space_after=5
    )

    # S9 (NEW - Tier 2b Replication Audit)
    add_h2(doc, "S9. Probability-stratified multi-database replication audit (Tier 2b, n = 100) (new)")
    add_para(
        doc,
        f"To evaluate whether Tier-1 mechanical precision and Tier-2a validation gaps hold across the {elig['n']:,}-study multi-database corpus without citation-ranking bias, we drew a seed-pinned probability-stratified sample (n = 100) balanced across all four databases (OpenAlex 83, Crossref 36, DOAJ 20, Europe PMC 3; non-exclusive) and all eight BMS functional strata. Full per-paper metadata and evidence notes are provided in S3 Data sheet 'Tier2b_Replication' and S4 File (tier2b_coded.csv)."
    )
    add_bullet(doc, f"{t2b['evidence_bearing']} evidence-bearing records (55 indexed abstracts + 7 retrieved full texts: PMC BioC PMC9679679 [10.1016/j.dib.2022.108698], PMC11548227 [10.3390/s24216800], and PMC7952569 [10.1038/s41598-021-84729-1], plus open-access PDFs for 10.55041/ijsmt.v2i4.243, 10.3934/energy.2023043, 10.1080/15472450.2021.2010053, and 10.28926/briliant.v9i4.1955); {t2b['paywalled_title_only']} paywalled records lacking indexed abstracts were strictly coded 'not reported' per Codebook v1.1.", bold_prefix="Evidence visibility: ")
    add_bullet(doc, f"{t2b['in_scope_among_ev']}/{t2b['evidence_bearing']} ({t2b['mechanical_precision_pct']}%) confirmed in-scope BMS-ML works ({t2b['in_scope_primaries_ev']} primary studies, {t2b['in_scope_reviews_ev']} reviews). Fifteen boundary false positives occurred: EV driver charging-session clustering (10.3390/s24216800), cell-stack web-tension control (10.1002/ente.202200679), smartphone RC thermal physics without ML (10.1007/s44291-026-00270-3), grid V2G dispatch/auctions (10.1016/j.est.2024.112151), HVIL maintenance flow diagrams (10.1109/mie.2026.3655510), broad autonomous-driving AI review (10.1142/s2737599426300023), e-bike swapping-station GIS/queuing (10.1155/2022/8351412), YOLO exterior EV flame video (10.3390/fire8020066), model-based CAN charging warning without ML (10.3390/wevj12010014), lead-acid acoustic SOH (10.1016/j.egyr.2022.10.242), non-ML capacity formulas (10.3390/en16073244), PMSM electric-motor RUL (10.1049/iet-epa.2018.5732), SA-PSO + Improved EKF without ML (10.1038/s41598-021-84729-1), sodium-ion SOC (10.1038/s41598-026-65033-2), and EV driver range-anxiety survey boosting (10.1080/15472450.2021.2010053).", bold_prefix="Mechanical screening precision: ")
    nr_pct = round(100.0 * t2b['protocol_not_reported_primaries'] / t2b['in_scope_primaries_ev'], 1)
    add_bullet(doc, f"Among {t2b['in_scope_primaries_ev']} in-scope evidence-bearing primaries, {t2b['protocol_not_reported_primaries']} ({nr_pct}%) omitted split isolation in public abstracts ('not reported'). Among the {t2b['protocol_determinable_primaries']} determinable primaries, strong protocols account for {t2b['strong_among_det_prim']} [{t2b['strong_among_all_ev_prim']} all evidence-bearing; Fisher vs Tier 2a p = {t2b['fisher_vs_tier2a_strong_det_p']}], weak within-cell/k-fold splits {t2b['weak_among_det_prim']} [{t2b['weak_among_ev_prim']} all; p = {t2b['fisher_vs_tier2a_weak_det_p']}], online/real-vehicle validation {t2b['online_among_ev_prim']} (p = {t2b['fisher_vs_tier2a_online_p']}), real-vehicle data {t2b['real_veh_data_ev_prim']} (p = 0.754), private lab data {t2b['private_lab_ev_prim']}, shared three benchmarks {t2b['three_bench_ev_prim']}, and classical baseline disclosure {t2b['baseline_yes_ev_prim']}.", bold_prefix="Replicated protocol & baseline deficits: ")

    out_docx = PKG / "03_Supporting_Information" / "S2_Appendix_Robustness_Material.docx"
    doc.save(out_docx)
    print(f"Saved {out_docx}")
    return out_docx


# ==============================================================================
# 4. 00_README_Submission_Guide.docx
# ==============================================================================
def make_readme():
    doc = init_doc(size=10.0)
    add_h1(doc, "PLOS ONE Resubmission Package Guide – ML–BMS Scoping Review")
    add_para(
        doc,
        f"Updated 28 November 2026 in response to editorial decision PONE-D-26-59489. Manuscript title: “{TITLE}”.",
        italic=True, space_after=6
    )

    add_h2(doc, "Package contents and upload mapping")
    t0_rows = [
        ["01_Cover_Letter/Cover_Letter.docx", "Cover Letter (addresses prior single-database rejection PONE-D-26-59489, multi-database expansion, and Tier-2b replication)"],
        ["02_Manuscript/Manuscript.pdf", "Manuscript (44-page double-spaced LaTeX PDF with continuous line numbers, 4 embedded figures, 9 tables, 111 Vancouver references)"],
        ["02_Manuscript/LaTeX_source/ (Manuscript.tex + figs/)", "LaTeX source files & 300-dpi PNGs (upload if editorial form requests TeX source or keep for revision/production)"],
        ["03_Supporting_Information/S1_Checklist_PRISMA_ScR.docx (.pdf)", "Supporting Information file S1 (PRISMA-ScR 22-item checklist mapped to exact updated pages & sections)"],
        ["03_Supporting_Information/S2_Appendix_Robustness_Material.docx (.pdf)", "Supporting Information file S2 (S1–S9 incl. verbatim 4-database queries in S8 & Tier-2b audit in S9)"],
        ["03_Supporting_Information/S3_Data_ML-BMS-Corpus.xlsx", "Supporting Information file S3 (6-sheet workbook: Papers, Summary, Tier1_MultiDB_Summary, Tier2b_Replication, Adjudication_Log, Conference sensitivity)"],
        ["03_Supporting_Information/S4_File_MultiDB_Pipeline_and_Logs.zip", "Supporting Information file S4 (complete scripts, 26,334-row screening_log_multidb.csv, 9,609 corpus JSON, Codebook v1.1, queries.txt, tagging_terms.json)"],
        ["04_Figures/Fig1.tif … Fig4.tif (300 dpi LZW TIFF)", "Production figure files: Fig1 (PRISMA), Fig2 (Heatmap), Fig3 (Trend & Method Mix), Fig4 (Benchmark Saturation)"],
        ["05_Optional/Suggested_Reviewers.docx", "Optional suggested reviewers"],
    ]
    style_table(doc, ["File in Package", "Upload Role in PLOS Editorial Manager"], t0_rows, col_widths=[2.7, 4.2], font_size=8.8)

    add_h2(doc, "Key submission form fields (paste-ready)")
    t1_rows = [
        ["Title (verify spelling carefully!)", TITLE],
        ["Article type", "Research Article (Scoping Review)"],
        ["Corresponding author", "Hussain Touhid Siddiquee, touhidsiddiqueeraj@gmail.com, +880 1930 317225, ORCID 0009-0002-8804-6195"],
        ["Co-authors", "Syeda Salsabil Islam (ORCID 0009-0000-2658-273X); Jasimul Islam Chowdhury (ORCID 0009-0002-1678-9993)"],
        ["Affiliation", "Department of Electrical and Electronic Engineering, Leading University, Ragibnagar, Kamal Bazar, South Surma, Sylhet 3112, Bangladesh"],
        ["Keywords", "machine learning; battery management system; lithium-ion battery; state of charge; state of health; remaining useful life"],
        ["Funding statement", "The authors received no specific funding for this work."],
        ["Competing interests", "The authors have declared that no competing interests exist."],
        ["Data availability statement", "All data underlying the findings reported in this manuscript are provided directly without restriction in Supporting Information files S1 Checklist, S2 Appendix, S3 Data (S3_Data_ML-BMS-Corpus.xlsx), and S4 File (S4_File_MultiDB_Pipeline_and_Logs.zip), including the 26,334-row deduplicated screening log, 9,609-record Tier-1 multi-database corpus, 103 adjudicated Tier-2a studies, 100-study Tier-2b replication audit, verbatim database queries, and analysis scripts (mirrored on GitHub)."],
        ["AI use disclosure", "Writing-assistance tools were used for grammar and readability; an AI research assistant (coder D) performed an exploratory validation re-code in the preliminary draft (S2 Appendix S7); all eight Tier-2a Round-2 adjudications and all 100 Tier-2b records were verified directly by the authors against retrieved abstracts, PMC BioC XML/full-text PDFs, and released code repositories (Methods Section 2.4)."],
        ["Statistics", "44-page A4 PDF: 276-word abstract, ~10,850 main-body words prior to Acknowledgments (~10,278 rendered PDF words), 4 figures (Fig 1 PRISMA), 9 tables, 111 Vancouver-ordered references."],
    ]
    style_table(doc, ["Form Field", "Value"], t1_rows, col_widths=[2.0, 4.9], font_size=8.8)

    add_h2(doc, "Summary of revisions addressing rejection PONE-D-26-59489")
    add_bullet(doc, "Expanded from 1 capped database (Crossref, 799 eligible, Jan–May 2024 gap) to 4 uncapped databases (OpenAlex 19,789 via authenticated cursor=* + Crossref 15,000 + DOAJ 3,178 + Europe PMC 1,020 -> 26,334 unique -> 9,609 eligible), raising benchmark recall from 16.6% to 80.0% and capturing 103/103 Tier-2a seeds organically.")
    add_bullet(doc, "Promoted PRISMA-ScR flowchart to Fig 1 in Section 2; renumbered function-method heatmap (86 adjudicated primaries) to Fig 2, evolution to Fig 3, and benchmark saturation to Fig 4.")
    add_bullet(doc, "Added explicit PCC eligibility criteria, numbered Research Questions (RQ1–RQ4), protocol non-registration disclosures in Abstract and Methods, and full verbatim search strategies/terms in S2 Appendix (S8) and S4 File.")
    add_bullet(doc, "Applied 8 verified Round-2/PDF adjudications across Tier 2a (86 primary + 17 reviews; Table 1–3 & 5–9) and conducted a new 100-study probability-stratified multi-database replication audit (Tier 2b, Section 3.4, Table 4, S2 Appendix S9).")
    add_bullet(doc, "Note on submission portal title: ensure the portal title reads 'with in-depth' / matches the updated title above rather than the prior 'within-depth' paste typo.")

    out = PKG / "00_README_Submission_Guide.docx"
    doc.save(out)
    print(f"Saved {out}")


def convert_to_pdf(docx_path: Path):
    import os
    env = dict(os.environ, HOME="/tmp")
    cmd = ["libreoffice", "-env:UserInstallation=file:///tmp/lo_profile", "--headless", "--convert-to", "pdf", "--outdir", str(docx_path.parent), str(docx_path)]
    subprocess.run(cmd, env=env, capture_output=True, text=True, check=True)
    pdf_path = docx_path.with_suffix(".pdf")
    print(f"Converted {docx_path.name} -> {pdf_path.name} ({pdf_path.stat().st_size/1024:.1f} KB)")


if __name__ == "__main__":
    make_cover_letter()
    s1 = make_s1_checklist()
    s2 = make_s2_appendix()
    make_readme()
    convert_to_pdf(s1)
    convert_to_pdf(s2)
