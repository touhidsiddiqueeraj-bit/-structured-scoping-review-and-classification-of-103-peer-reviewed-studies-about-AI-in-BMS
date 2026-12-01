#!/usr/bin/env python3
"""Resolve missing article titles for 2020+ DOI references in recall_refs.json via Crossref."""
import json, re, time, requests
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = Path('/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/multidb')
RECALL_FILE = BASE / 'recall_refs.json'
CACHE_FILE = BASE / 'recall_doi_meta.json'

refs = json.loads(RECALL_FILE.read_text())
cache = json.loads(CACHE_FILE.read_text()) if CACHE_FILE.exists() else {}

def clean_doi(d):
    if not d: return ''
    d = str(d).strip().lower()
    for p in ('https://doi.org/', 'http://doi.org/', 'doi:'):
        if d.startswith(p): d = d[len(p):]
    return d.strip()

need = set()
for src_doi, info in refs.items():
    for ref in info['reference']:
        rd = clean_doi(ref.get('DOI'))
        if not rd:
            continue
        ry_str = str(ref.get('year') or '')
        m_yr = re.search(r'((?:19|20)\d\d)', ry_str)
        ry = int(m_yr.group(1)) if m_yr else None
        # Fetch if year missing or >=2020 and no title
        if (ry is None or ry >= 2020) and not ref.get('article-title') and rd not in cache:
            need.add(rd)

print(f'Already cached: {len(cache)}, need to fetch from Crossref: {len(need)}', flush=True)

HEADERS = {'User-Agent': 'ML-BMS-ScopingReview/2.0 (mailto:touhidsiddiqueeraj@gmail.com)'}
def fetch_one(doi):
    for attempt in range(3):
        try:
            r = requests.get(f'https://api.crossref.org/works/{doi}', headers=HEADERS, timeout=20)
            if r.status_code == 200:
                m = r.json()['message']
                yr = None
                for dp in (m.get('issued', {}).get('date-parts') or [[None]]):
                    if dp and dp[0]: yr = dp[0]; break
                return doi, {'title': (m.get('title') or [''])[0], 'year': yr, 'type': m.get('type', '')}
            if r.status_code == 404:
                return doi, {'title': '', 'year': None, 'type': '404'}
            time.sleep(1.5 * (attempt + 1))
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return doi, {'title': '', 'year': None, 'type': 'err'}

if need:
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(fetch_one, d) for d in sorted(need)]
        done = 0
        for f in as_completed(futs):
            d, val = f.result()
            cache[d] = val
            done += 1
            if done % 100 == 0 or done == len(need):
                print(f'  resolved {done}/{len(need)}', flush=True)
    CACHE_FILE.write_text(json.dumps(cache))
print('Total cached DOIs:', len(cache))
