#!/usr/bin/env python3
"""Deterministic multi-database deduplication, screening, tagging, and recall audit."""
import csv, html, json, re
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path('/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/multidb')
RAW = BASE / 'raw'
ORIG = Path('/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/orig_repo/corpus')

TT = json.loads((ORIG / 'tagging_terms.json').read_text())
PF = json.loads((ORIG / 'papers_final.json').read_text())

EXCLUDE_VENUES = [
    'ECS Meeting Abstracts', 'SSRN', 'Journal of Physics: Conference Series',
    'IET Conference Proceedings', 'IFAC-PapersOnLine', 'Procedia',
    'ECS Transactions', 'MRS Advances', 'Conference', 'Abstracts',
    'Proceedings', 'Symposium', 'Workshop', 'Preprint',
    'Journal of Mechanical Engineering',
    'Electric and Hybrid Vehicle Technology International', 'Franklin Open',
    'arXiv', 'medRxiv', 'bioRxiv', 'TechRxiv', 'Research Square', 'engrXiv', 'ChemRxiv',
    'Global Journal of Medical', 'Journal of Medical',
]

BMS_PROTECT = re.compile(
    r'(state of charge|state-of-charge|\bsoc\b|state of health|state-of-health|\bsoh\b|'
    r'remaining useful life|\brul\b|battery management|\bbms\b|thermal runaway|'
    r'cell balancing|state of power|\bsop\b|state of energy|\bsoe\b)', re.I
)

SCOPE_EXCL = [
    ('erratum_meta', re.compile(
        r'\b(corrigendum|erratum|author correction|publisher.?s note|retraction|retracted|'
        r'editorial|comment on|reply to|alzheimer|dementia|neuropsycholog\w*|cognitive\s+battery|screening\s+battery)\b', re.I)),
    ('materials_chem', re.compile(
        r'\b(electrolytes?|cathode materials?|anode materials?|cathodes?|anodes?|crystal structure|molecular dynamics|'
        r'density functional|\bdft\b|first-principles|bandgap|intercalation|binder|separator|'
        r'nanoparticle\w*|graphene|mxene|perovskite|catalyst|photocatal\w*|supercapacitor\w*|ultracapacitor\w*|'
        r'lithium[- ]ion capacitor\w*|hydrogel|aqueous zinc|zinc-ion|zinc[- ]silver|metal-air|solid-state electrolyte\w*|'
        r'leaching|hydrometallurg\w*|recycling|regeneration of spent|biowaste|life.?cycle assessment|lifecycle assessment|'
        r'supply chain|capacitive performance|carbon electrode\w*|decarbonizing|ice vehicle)\b', re.I)),
    ('grid_infra_pe', re.compile(
        r'\b(charging stations?|charging infrastructure|charging demand|charging load|charging network|'
        r'charging pile\w*|charging queue\w*|charging session\w*|charging spot\w*|charging scheduling|'
        r'ev clusters?|microgrid\w*|photovoltaic|solar-powered|solar[–-]wind|wind[- ]driven|wind power|'
        r'pv[- ]battery|compressed air energy storage|electricity market\w*|electricity arbitrage|day-ahead|'
        r'unit commitment|vehicle-to-grid|\bv2g\b|grid frequency|power grid|distribution network|power system|'
        r'dc-dc converter\w*|cllc|bidirectional converter|inverter\w*|wireless power|wireless charging|'
        r'routing|mobile energy storage|cyber.?attack|intrusion detection|transit bus|'
        r'smart furniture|regenerative braking|power electronics state of health|'
        r'energy management (?:strategy|in (?:autonomous )?(?:hybrid )?electric vehicle\w*))\b', re.I)),
    ('non_li_battery', re.compile(
        r'\b(vanadium redox|redox flow|lead-acid|lead acid|nickel-metal hydride|nimh|'
        r'zinc-air|sodium-sulfur|aluminum-ion|magnesium-ion|fuel cell\w*|vrla)\b', re.I)),
]

TRUE_ML_EXT = re.compile(
    r'\b(machine learning|machine-learning|deep learning|neural\w*|long short[- ]term memory|gated recurrent|'
    r'reinforcement learning|transfer learning|federated learning|ensemble|meta-learning|active learning|'
    r'self-supervised|unsupervised|supervised|data[- ]driven|data driven|artificial intelligence|\bai\b|intelligent|'
    r'bayesian|gaussian process\w*|\bgpr\b|\blstm\b|\bbilstm\b|\bgru\b|transformer\w*|random forest\w*|'
    r'support vector|\bsvm\b|\bsvr\b|xgboost|lightgbm|catboost|decision tree\w*|k-nearest|\bknn\b|'
    r'autoencoder\w*|convolutional|\bcnn\b|recurrent|\brnn\b|graph neural|\bgnn\b|\bgcn\b|deeponet|'
    r'physics[- ]informed|\bpinn\b|surrogate|digital twin\w*|large language|\bllm\b|foundation model\w*|gpt|'
    r'explainab\w*|\bxai\b|interpretab\w*|extreme learning|\belm\b|radial basis|\brbf\b|multilayer perceptron|\bmlp\b|'
    r'attention|temporal convolutional|\btcn\b|deep\s+\w+|swarm|meta[- ]?heuristic|genetic algorithm|'
    r'particle swarm|fuzzy|neuro-fuzzy|anfis|q-learning|deep-rl|principal component|\bpca\b|local outlier|'
    r'curvilinear|manhattan distance|box-cox|multi-objective|regression|classification|clustering)\b', re.I
)
PURE_CLASSICAL = re.compile(
    r'\b(kalman filter\w*|\bekf\b|\bukf\b|\baekf\b|\bdekf\b|sliding mode observer\w*|\bsmo\b|luenberger|lyapunov|'
    r'h-infinity|h\s*infinity|recursive least squares|\brls\b|particle filter\w*|fractional[- ]order|matlab\s*-\s*simulink|'
    r'dynamic programming|pseudo[- ]3d|pseudo[- ]two[- ]dimensional|\bp2d\b)\b', re.I
)

TAG_RULES = {
    'State estimation (SOC)': re.compile(
        r'\b(state[- ]of[- ]charge|\bsoc\b|state[- ]of[- ]energy|\bsoe\b|state[- ]of[- ]power|\bsop\b|internal state)\b', re.I),
    'Health estimation (SOH)': re.compile(
        r'\b(state[- ]of[- ]health|\bsoh\b|health\s+(?:estimat\w*|prognos\w*|assess\w*|diagnos\w*|predict\w*)|'
        r'capacity\s+(?:estimat\w*|fade)|degradation\s+(?:estimat\w*|diagnos\w*|predict\w*|mode\w*)|'
        r'age?ing|state[- ]of[- ]function)\b', re.I),
    'Prognostics (RUL)': re.compile(
        r'\b(remaining useful life|\brul\b|cycle[- ]life|lifetime\s+predict\w*|life\s+predict\w*|'
        r'battery\s+life\b|prognos\w*|end[- ]of[- ]life|knee\s+point)\b', re.I),
    'Charging control': re.compile(
        r'\b(fast[- ]charg\w*|charg(?:ing|e)\s+(?:strateg\w*|protocol\w*|control\w*|optimi[sz]\w*|enhanc\w*|method\w*|profile\w*)|'
        r'optimi[sz]\w*\s+charging|multistage\s+charging)\b', re.I),
    'Thermal management': re.compile(
        r'\b(thermal\s+management|\bbtms\b|cooling|temperature\s+(?:estimat\w*|predict\w*|sens\w*)|'
        r'internal\s+temperature|heat\s+generation|thermal\s+(?:model\w*|behaviou?r))\b', re.I),
    'Fault & safety': re.compile(
        r'\b(fault\w*|thermal\s+runaway|anomal\w*|short[- ]circuit|internal\s+short|defect\w*|plating|safety|hazard\w*|failure)\b', re.I),
    'Cell balancing & ECM': re.compile(
        r'\b(cell\s+balancing|equaliz\w*|equivalent\s+circuit|\becm\b|inconsistency|parameter\s+identif\w*|balance\s+optimi[sz]\w*)\b', re.I),
}

THEME_RULES = {
    'Physics-informed': re.compile(r'\b(physics[- ]informed|physics[- ]constrained|physics[- ]guided|multiphysics|electrochemical model|kalman|observer)\b', re.I),
    'Transfer learning': re.compile(r'\b(transfer learning|domain adaptation|domain[- ]adversarial|cross[- ]chemistry|cross[- ]domain|few[- ]shot)\b', re.I),
    'Digital twins': re.compile(r'\b(digital twin)\b', re.I),
    'Foundation models': re.compile(r'\b(large language model|\bllm\b|foundation model|gpt)\b', re.I),
    'Graph networks': re.compile(r'\b(graph neural|graph convolutional|\bgcn\b|\bgnn\b)\b', re.I),
    'Interpretability': re.compile(r'\b(interpretab\w*|explainab\w*|\bxai\b|shap|uncertainty)\b', re.I),
    'Cloud & fleet': re.compile(r'\b(cloud|fleet|real[- ]world|vehicle[- ]cloud|field data|online)\b', re.I),
    'Second life': re.compile(r'\b(second[- ]life|retired|repurpos\w*)\b', re.I),
    'Reviews': re.compile(r'\b(review|survey|overview|perspective|state[- ]of[- ]the[- ]art)\b', re.I),
}

FLEET_PAT = re.compile(r'\b(fleet|cloud|real[- ]world\s+(?:electric\s+vehicle|ev|driving|vehicle)|vehicle[- ]cloud|on[- ]?board|in[- ]?vehicle|real[- ]vehicle)\b', re.I)
PACK_PAT = re.compile(r'\b(battery\s+pack|pack[- ]level|module[- ]level|series[- ]connected|parallel[- ]connected|cell[- ]to[- ]cell)\b', re.I)

def clean_doi(d):
    if not d: return ''
    d = str(d).strip().lower()
    for p in ('https://doi.org/', 'http://doi.org/', 'doi:'):
        if d.startswith(p): d = d[len(p):]
    return d.strip()

def clean_title(t):
    if not t: return ''
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', str(t)))).strip()

def norm_title(t):
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', ' ', t.lower())).strip()

def reconstruct_abs(inv):
    if not inv or not isinstance(inv, dict): return ''
    words = [(i, w) for w, idxs in inv.items() for i in idxs]
    words.sort()
    return ' '.join(w for _, w in words)

def title_gate(t):
    tl = ' ' + t.lower() + ' '
    return any(x in tl for x in TT['battery_terms']) and any(x in tl for x in TT['ml_terms'])

def venue_reason(e):
    j = e['journal']
    if not j or len(j) <= 3:
        return 'venue screening: missing or invalid journal name'
    for x in EXCLUDE_VENUES:
        if x.lower() in j.lower():
            return f'venue screening: {x}'
    if 'journal' not in e['src_types']:
        return f'document type: non-journal ({",".join(sorted(e["src_types"])) or "unknown"})'
    return None

def scope_excl(t, abs_txt=''):
    if SCOPE_EXCL[0][1].search(t):
        return 'scope screening: erratum/correction/editorial'
    if PURE_CLASSICAL.search(t) and not TRUE_ML_EXT.search(t + ' ' + abs_txt):
        return 'scope screening: pure_classical_non_ml'
    if not BMS_PROTECT.search(t):
        for label, pat in SCOPE_EXCL[1:]:
            if pat.search(t):
                return f'scope screening: {label}'
    else:
        if re.search(r'\b(supercapacitor\w*|ultracapacitor\w*|lithium[- ]ion capacitor\w*|vanadium redox|redox flow|charging stations?|charging scheduling|microgrid\w*|v2g|vehicle-to-grid|power electronics state of health|compressed air energy storage|pv[- ]battery|solar[–-]wind|wind[- ]driven)\b', t, re.I):
            return 'scope screening: grid_or_other_storage'
    return None

def load_all():
    recs = []
    raw_by_db = Counter()
    for f in sorted((RAW / 'openalex').glob('*.json')):
        for w in json.loads(f.read_text()).get('results', []):
            raw_by_db['OpenAlex'] += 1
            loc = (w.get('primary_location') or {}).get('source') or {}
            recs.append({
                'src': 'OpenAlex', 'doi': clean_doi(w.get('doi')), 'title': clean_title(w.get('title')),
                'year': w.get('publication_year'), 'journal': clean_title(loc.get('display_name') or ''),
                'src_type': loc.get('type') or '', 'cites': w.get('cited_by_count') or 0,
                'is_oa': bool((w.get('open_access') or {}).get('is_oa')),
                'oa_url': (w.get('open_access') or {}).get('oa_url') or '',
                'abs': reconstruct_abs(w.get('abstract_inverted_index'))
            })
    for f in sorted((RAW / 'crossref').glob('*.json')):
        for it in json.loads(f.read_text()).get('message', {}).get('items', []):
            raw_by_db['Crossref'] += 1
            yr = None
            for dp in (it.get('issued', {}).get('date-parts') or [[None]]):
                if dp and dp[0]: yr = dp[0]; break
            recs.append({
                'src': 'Crossref', 'doi': clean_doi(it.get('DOI')),
                'title': clean_title((it.get('title') or [''])[0]),
                'year': yr, 'journal': clean_title((it.get('container-title') or [''])[0]),
                'src_type': 'journal' if it.get('type') == 'journal-article' else (it.get('type') or ''),
                'cites': it.get('is-referenced-by-count') or 0, 'is_oa': False, 'oa_url': '',
                'abs': clean_title(it.get('abstract') or '')
            })
    for f in sorted((RAW / 'doaj_sliced').glob('*.json')):
        for res in json.loads(f.read_text()).get('results', []):
            raw_by_db['DOAJ'] += 1
            bj = res.get('bibjson', {})
            doi = next((clean_doi(i.get('id')) for i in bj.get('identifier', []) if i.get('type') == 'doi'), '')
            try: yr = int(bj.get('year'))
            except: yr = None
            recs.append({
                'src': 'DOAJ', 'doi': doi, 'title': clean_title(bj.get('title') or ''), 'year': yr,
                'journal': clean_title((bj.get('journal') or {}).get('title') or ''), 'src_type': 'journal',
                'cites': 0, 'is_oa': True, 'oa_url': '',
                'abs': clean_title(bj.get('abstract') or '')
            })
    for f in sorted((RAW / 'epmc').glob('*.json')):
        for it in json.loads(f.read_text()).get('resultList', {}).get('result', []):
            raw_by_db['EuropePMC'] += 1
            try: yr = int(it.get('pubYear'))
            except: yr = None
            ptypes = (it.get('pubTypeList') or {}).get('pubType', [])
            is_pre = it.get('source') == 'PPR' or any('preprint' in p.lower() for p in ptypes)
            jr = ((it.get('journalInfo') or {}).get('journal') or {}).get('title') or ''
            recs.append({
                'src': 'EuropePMC', 'doi': clean_doi(it.get('doi')), 'title': clean_title(it.get('title') or ''),
                'year': yr, 'journal': clean_title(jr),
                'src_type': 'preprint' if is_pre else 'journal',
                'cites': it.get('citedByCount') or 0, 'is_oa': it.get('isOpenAccess') == 'Y', 'oa_url': '',
                'abs': clean_title(it.get('abstractText') or '')
            })
    return recs, raw_by_db

def main():
    recs, raw_by_db = load_all()
    total_raw = sum(raw_by_db.values())

    # Pre-screening completeness / year filter
    invalid_missing_doi = 0
    invalid_bad_year = 0
    invalid_short_title = 0
    valid = []
    for r in recs:
        if not r['doi']:
            invalid_missing_doi += 1; continue
        if not r['year'] or not (2019 <= int(r['year']) <= 2026):
            invalid_bad_year += 1; continue
        if len(r['title']) < 20:
            invalid_short_title += 1; continue
        valid.append(r)

    # Deduplication by DOI then normalized title
    by_doi = {}
    for r in valid:
        d = r['doi']
        e = by_doi.setdefault(d, {
            'doi': d, 'title': r['title'], 'year': int(r['year']), 'journal': r['journal'],
            'cites': r['cites'], 'abs': r['abs'], 'srcs': set(), 'src_types': set(),
            'is_oa': False, 'oa_url': ''
        })
        e['srcs'].add(r['src'])
        if r['src_type']: e['src_types'].add(r['src_type'])
        e['cites'] = max(e['cites'], r['cites'])
        if len(r['abs']) > len(e['abs']): e['abs'] = r['abs']
        if not e['journal'] and r['journal']: e['journal'] = r['journal']
        if r['is_oa']: e['is_oa'] = True
        if r['oa_url'] and not e['oa_url']: e['oa_url'] = r['oa_url']

    by_nt = {}
    title_dupes = 0
    for d, e in sorted(by_doi.items(), key=lambda kv: -kv[1]['cites']):
        nt = norm_title(e['title'])
        if nt not in by_nt:
            by_nt[nt] = e
        else:
            title_dupes += 1
            by_nt[nt]['srcs'].update(e['srcs'])
            by_nt[nt]['src_types'].update(e['src_types'])
            if e['is_oa']: by_nt[nt]['is_oa'] = True
            if e['oa_url'] and not by_nt[nt]['oa_url']: by_nt[nt]['oa_url'] = e['oa_url']

    unique = list(by_nt.values())
    dupes_removed = len(valid) - len(unique)

    # Screening funnel
    pf_dois = {r['doi'].lower() for r in PF}
    log_rows = []
    gated = []
    venue_ok_list = []
    eligible = []
    excl_counts = Counter()

    for e in unique:
        t = e['title']
        tl = ' ' + t.lower() + ' '
        has_b = any(x in tl for x in TT['battery_terms'])
        has_m = any(x in tl for x in TT['ml_terms'])
        func_tags = [k for k, pat in TAG_RULES.items() if pat.search(t)]
        theme_tags = [k for k, pat in THEME_RULES.items() if pat.search(t)]
        all_tags = ';'.join(func_tags + theme_tags)

        if not (has_b and has_m):
            miss = 'battery term' if not has_b else 'ML term'
            excl_counts['title_gate'] += 1
            log_rows.append({
                'doi': e['doi'], 'title': t, 'journal': e['journal'], 'year': e['year'],
                'cites': e['cites'], 'databases': ';'.join(sorted(e['srcs'])),
                'function_tags': all_tags, 'status': 'excluded',
                'reason_or_note': f'title gate: no {miss} in title'
            })
            continue
        gated.append(e)

        vr = venue_reason(e)
        if vr:
            excl_counts['venue_or_type'] += 1
            log_rows.append({
                'doi': e['doi'], 'title': t, 'journal': e['journal'], 'year': e['year'],
                'cites': e['cites'], 'databases': ';'.join(sorted(e['srcs'])),
                'function_tags': all_tags, 'status': 'excluded', 'reason_or_note': vr
            })
            continue
        venue_ok_list.append(e)

        sr = scope_excl(t, e['abs'])
        if sr:
            excl_counts['scope_excl'] += 1
            excl_counts[sr] += 1
            log_rows.append({
                'doi': e['doi'], 'title': t, 'journal': e['journal'], 'year': e['year'],
                'cites': e['cites'], 'databases': ';'.join(sorted(e['srcs'])),
                'function_tags': all_tags, 'status': 'excluded', 'reason_or_note': sr
            })
            continue

        e['func_tags'] = func_tags
        e['theme_tags'] = theme_tags
        e['all_tags'] = all_tags
        eligible.append(e)
        status = 'Tier2-core (103)' if e['doi'] in pf_dois else 'Tier1-eligible'
        log_rows.append({
            'doi': e['doi'], 'title': t, 'journal': e['journal'], 'year': e['year'],
            'cites': e['cites'], 'databases': ';'.join(sorted(e['srcs'])),
            'function_tags': all_tags, 'status': status, 'reason_or_note': ''
        })

    # Write screening log
    with (BASE / 'screening_log_multidb.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['doi', 'title', 'journal', 'year', 'cites',
                                          'databases', 'function_tags', 'status', 'reason_or_note'])
        w.writeheader()
        w.writerows(sorted(log_rows, key=lambda r: (r['status'], -int(r['year']), -int(r['cites']))))

    # Compute Tier-1 bibliometrics
    by_year = dict(sorted(Counter(e['year'] for e in eligible).items()))
    by_db_any = {db: sum(1 for e in eligible if db in e['srcs']) for db in ['OpenAlex', 'Crossref', 'DOAJ', 'EuropePMC']}
    by_db_only = {db: sum(1 for e in eligible if e['srcs'] == {db}) for db in ['OpenAlex', 'Crossref', 'DOAJ', 'EuropePMC']}
    db_combos = {'+'.join(sorted(k)): v for k, v in Counter(tuple(sorted(e['srcs'])) for e in eligible).most_common()}

    func_counts = Counter()
    theme_counts = Counter()
    for e in eligible:
        func_counts.update(e['func_tags'])
        theme_counts.update(e['theme_tags'])

    n_tagged_func = sum(1 for e in eligible if e['func_tags'])
    n_est_union = sum(1 for e in eligible if any(t in e['func_tags'] for t in ('State estimation (SOC)', 'Health estimation (SOH)', 'Prognostics (RUL)')))
    n_fleet = sum(1 for e in eligible if FLEET_PAT.search(e['title']))
    n_pack = sum(1 for e in eligible if PACK_PAT.search(e['title']))
    top_journals = Counter(e['journal'] for e in eligible).most_common(20)
    n_oa = sum(1 for e in eligible if e['is_oa'])

    # Function tagger accuracy against adjudicated Tier-2a core
    adj_path = BASE / 'papers_adjudicated.json'
    t2_src = json.loads(adj_path.read_text()) if adj_path.exists() else PF
    core_pf = [r for r in t2_src if r['area'] != 'Cross-cutting']
    tag_acc = sum(1 for r in core_pf if TAG_RULES[r['area']].search(r['title_cr']))

    # Save eligible_corpus_multidb.json
    elig_serializable = []
    for e in sorted(eligible, key=lambda x: (x['year'], -x['cites'])):
        elig_serializable.append({
            'doi': e['doi'], 'title': e['title'], 'journal': e['journal'], 'year': e['year'],
            'cites': e['cites'], 'databases': sorted(e['srcs']),
            'func_tags': e['func_tags'], 'theme_tags': e['theme_tags'],
            'is_oa': e['is_oa'], 'oa_url': e['oa_url'], 'abs': e['abs']
        })

    elig_summary = {
        'n': len(eligible),
        'n_tier2_organic': sum(1 for r in PF if r['doi'].lower() in {e['doi'] for e in eligible}),
        'by_year': {str(k): v for k, v in by_year.items()},
        'by_db_any': by_db_any,
        'by_db_only': by_db_only,
        'db_combos': db_combos,
        'func_counts': dict(func_counts.most_common()),
        'theme_counts': dict(theme_counts.most_common()),
        'n_tagged_func': n_tagged_func,
        'n_untagged_func': len(eligible) - n_tagged_func,
        'n_est_union': n_est_union,
        'n_fleet_title': n_fleet,
        'n_pack_title': n_pack,
        'n_oa': n_oa,
        'n_with_abstract': sum(1 for e in eligible if len(e['abs']) > 50),
        'top_journals': top_journals,
        'tier2_tagger_any_match': f'{tag_acc}/{len(core_pf)} ({100*tag_acc/len(core_pf):.1f}%)',
        'records': elig_serializable,
    }
    (BASE / 'eligible_corpus_multidb.json').write_text(json.dumps(elig_summary, indent=1))

    # Recall audit using recall_refs.json + recall_doi_meta.json
    recall_refs = json.loads((BASE / 'recall_refs.json').read_text())
    recall_meta = json.loads((BASE / 'recall_doi_meta.json').read_text())
    elig_dois = {e['doi'] for e in eligible}
    uniq_dois = {e['doi'] for e in unique}
    old_elig_dois = {r['doi'].lower() for r in json.loads((ORIG / 'eligible_corpus.json').read_text())['records']}

    in_scope_refs = []
    for src_doi, info in recall_refs.items():
        for ref in info['reference']:
            rd = clean_doi(ref.get('DOI'))
            if not rd:
                continue
            rt = clean_title(ref.get('article-title') or '')
            ry_str = str(ref.get('year') or '')
            m_yr = re.search(r'((?:19|20)\d\d)', ry_str)
            ry = int(m_yr.group(1)) if m_yr else None
            if (not rt or ry is None) and rd in recall_meta:
                if not rt: rt = clean_title(recall_meta[rd].get('title') or '')
                if ry is None: ry = recall_meta[rd].get('year')
            if ry and ry >= 2020 and rt and title_gate(rt) and not scope_excl(rt):
                in_scope_refs.append((src_doi, rd, ry, rt))

    uniq_ref_map = {rd: (ry, rt) for _, rd, ry, rt in in_scope_refs}
    recall_out = {
        'total_raw_refs_across_19_sources': sum(len(v['reference']) for v in recall_refs.values()),
        'in_scope_2020plus_per_source': len(in_scope_refs),
        'in_scope_2020plus_unique': len(uniq_ref_map),
        'old_tier1_799_hits_unique': sum(1 for rd in uniq_ref_map if rd in old_elig_dois),
        'new_unique_screened_hits_unique': sum(1 for rd in uniq_ref_map if rd in uniq_dois),
        'new_tier1_elig_hits_unique': sum(1 for rd in uniq_ref_map if rd in elig_dois),
        'new_tier1_elig_hits_per_source': sum(1 for _, rd, _, _ in in_scope_refs if rd in elig_dois),
    }
    recall_out['old_recall_pct'] = round(100 * recall_out['old_tier1_799_hits_unique'] / len(uniq_ref_map), 1)
    recall_out['new_recall_pct'] = round(100 * recall_out['new_tier1_elig_hits_unique'] / len(uniq_ref_map), 1)
    recall_out['new_recall_per_source_pct'] = round(100 * recall_out['new_tier1_elig_hits_per_source'] / len(in_scope_refs), 1)
    (BASE / 'recall_audit_multidb.json').write_text(json.dumps(recall_out, indent=1))

    prisma = {
        'raw_by_db': dict(raw_by_db),
        'total_raw': total_raw,
        'removed_missing_doi': invalid_missing_doi,
        'removed_outside_2019_2026': invalid_bad_year,
        'removed_short_title': invalid_short_title,
        'valid_pre_dedupe': len(valid),
        'duplicates_removed_total': dupes_removed,
        'unique_screened': len(unique),
        'excluded_title_gate': excl_counts['title_gate'],
        'retained_after_title_gate': len(gated),
        'excluded_venue_or_type': excl_counts['venue_or_type'],
        'retained_after_venue_screen': len(venue_ok_list),
        'excluded_scope': excl_counts['scope_excl'],
        'excluded_scope_breakdown': {k: v for k, v in excl_counts.items() if k.startswith('scope screening:')},
        'tier1_eligible': len(eligible),
    }
    (BASE / 'prisma_counts.json').write_text(json.dumps(prisma, indent=1))

    print('=== PRISMA FUNNEL ===')
    print(json.dumps(prisma, indent=1))
    print('=== TIER 1 SUMMARY ===')
    print({k: v for k, v in elig_summary.items() if k != 'records'})
    print('=== RECALL AUDIT ===')
    print(json.dumps(recall_out, indent=1))

if __name__ == '__main__':
    main()
