#!/usr/bin/env python3
"""Fast batch OA full-text + abstract fetcher via Europe PMC, BioC PMC, and direct OA URLs (no Unpaywall)."""
import html, json, re, requests, pymupdf
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = Path('/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/multidb')
EVID_DIR = BASE / 'tier2b_evidence'
PDF_DIR = BASE / 'tier2b_pdfs'
SAMPLE = json.loads((BASE / 'tier2b_sample_100.json').read_text())
ELIG = {r['doi']: r for r in json.loads((BASE / 'eligible_corpus_multidb.json').read_text())['records']}
S7_DOIS = [
    '10.1016/j.est.2024.113502', '10.1016/j.est.2024.113257',
    '10.1016/j.apenergy.2024.124713', '10.1016/j.energy.2021.120205',
    '10.1038/s41467-020-15235-7', '10.1016/j.ress.2022.109046',
    '10.1109/access.2021.3068776', '10.1016/j.est.2023.106931',
    '10.1016/j.est.2023.107575', '10.1016/j.jpowsour.2024.235609',
]

HEADERS = {'User-Agent': 'Mozilla/5.0 (compatible; ML-BMS-Review/2.0)'}

def safe_name(doi):
    return re.sub(r'[^a-zA-Z0-9._-]', '_', doi)

def clean_xml(txt):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', txt))).strip()

all_dois = list(dict.fromkeys([r['doi'] for r in SAMPLE] + S7_DOIS))
ev_map = {}
for d in all_dois:
    p = EVID_DIR / f'{safe_name(d)}.json'
    ev_map[d] = json.loads(p.read_text()) if p.exists() else {'doi': d, 'abstract': ELIG.get(d, {}).get('abs', ''), 'fulltext_source': None, 'fulltext': ''}

# 1. Batch query Europe PMC (25 DOIs per query)
pmcids = {}
for i in range(0, len(all_dois), 25):
    chunk = all_dois[i:i+25]
    q = ' OR '.join(f'DOI:{d}' for d in chunk)
    try:
        r = requests.get('https://www.ebi.ac.uk/europepmc/webservices/rest/search',
                         params={'query': q, 'format': 'json', 'resultType': 'core', 'pageSize': 50}, timeout=15)
        if r.ok:
            for it in r.json().get('resultList', {}).get('result', []):
                d = (it.get('doi') or '').lower().strip()
                if d in ev_map:
                    if len(ev_map[d].get('abstract', '')) < 50 and it.get('abstractText'):
                        ev_map[d]['abstract'] = clean_xml(it['abstractText'])
                    if it.get('pmcid'):
                        pmcids[d] = it['pmcid']
    except Exception as e:
        print('EPMC batch err:', e)
print('Europe PMC PMCIDs found:', len(pmcids), pmcids)

# 2. Fetch full texts from BioC PMC / Europe PMC XML
for d, pmcid in pmcids.items():
    if ev_map[d].get('fulltext'): continue
    try:
        rb = requests.get(f'https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_json/{pmcid}/unicode', timeout=15)
        if rb.ok and rb.text.strip().startswith('['):
            bd = rb.json()
            txt = ' '.join(p.get('text', '') for doc in bd for d2 in doc.get('documents', []) for p in d2.get('passages', [])).strip()
            if len(txt) > 500:
                ev_map[d]['fulltext_source'] = f'BioC_PMC:{pmcid}'
                ev_map[d]['fulltext'] = txt
                continue
    except Exception:
        pass
    try:
        rx = requests.get(f'https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML', timeout=15)
        if rx.ok and '<body' in rx.text:
            ev_map[d]['fulltext_source'] = f'EuropePMC:{pmcid}'
            ev_map[d]['fulltext'] = clean_xml(rx.text)
    except Exception:
        pass

# 3. Direct non-blocked OA URLs from OpenAlex oa_url
SKIP = ('mdpi.com', 'sciencedirect.com', 'onlinelibrary.wiley.com', 'ieeexplore.ieee.org', 'academic.oup.com', 'pubs.acs.org', 'iopscience.iop.org', 'doi.org/', 'ssrn.com', 'figshare.com')
url_tasks = []
for d in all_dois:
    if ev_map[d].get('fulltext'): continue
    oa = ELIG.get(d, {}).get('oa_url', '') or ''
    if not oa or any(s in oa.lower() for s in SKIP): continue
    url_tasks.append((d, oa))

print('Direct PDF URLs to try:', len(url_tasks))
def try_pdf(d, url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=10, allow_redirects=True)
        ct = (r.headers.get('content-type') or '').lower()
        if r.status_code == 200 and ('pdf' in ct or r.content[:4] == b'%PDF') and len(r.content) < 25_000_000:
            doc = pymupdf.open(stream=r.content, filetype='pdf')
            txt = re.sub(r'\s+', ' ', '\n'.join(p.get_text() for p in doc)).strip()
            if len(txt) > 500:
                (PDF_DIR / f'{safe_name(d)}.pdf').write_bytes(r.content)
                return d, f'PDF:{url}', txt
    except Exception:
        pass
    return d, None, ''

with ThreadPoolExecutor(max_workers=6) as ex:
    for d, src, txt in ex.map(lambda args: try_pdf(*args), url_tasks):
        if txt:
            ev_map[d]['fulltext_source'] = src
            ev_map[d]['fulltext'] = txt

for d, obj in ev_map.items():
    (EVID_DIR / f'{safe_name(d)}.json').write_text(json.dumps(obj))

t2b_set = {r['doi'] for r in SAMPLE}
print('Tier-2b abstracts (>50 chars):', sum(1 for d in t2b_set if len(ev_map[d].get('abstract',''))>50), '/ 100')
print('Tier-2b fulltexts:', sum(1 for d in t2b_set if ev_map[d].get('fulltext')), '/ 100')
print('S7 fulltexts:', {d: (ev_map[d].get('fulltext_source'), len(ev_map[d].get('fulltext','')), len(ev_map[d].get('abstract',''))) for d in S7_DOIS})
