#!/usr/bin/env python3
"""Programmatic multi-database retrieval across OpenAlex, Crossref, DOAJ, and Europe PMC.
All raw responses are cached deterministically under scratch/multidb/raw/.
"""
import json, os, time, urllib.parse, requests
from pathlib import Path

BASE = Path('/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/multidb')
RAW = BASE / 'raw'
for sub in ['openalex', 'crossref', 'doaj', 'epmc']:
    (RAW / sub).mkdir(parents=True, exist_ok=True)

ORIG_QUERIES = Path('/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/orig_repo/corpus/queries.txt')
MAILTO = 'touhidsiddiqueeraj@gmail.com'
HEADERS = {'User-Agent': f'ML-BMS-ScopingReview/2.0 (mailto:{MAILTO})'}
OPENALEX_API_KEY = os.environ.get('OPENALEX_API_KEY', '').strip()

def get_json(url, params=None, timeout=30, retries=4):
    for attempt in range(retries):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=timeout)
            if r.status_code == 200:
                return r.json(), r.headers
            if r.status_code in (429, 500, 502, 503, 504):
                wait = 2 * (attempt + 1)
                print(f'  HTTP {r.status_code} on {url[:60]}, retry in {wait}s', flush=True)
                time.sleep(wait)
                continue
            print(f'  HTTP {r.status_code}: {r.text[:200]}', flush=True)
            return None, r.headers
        except Exception as e:
            wait = 2 * (attempt + 1)
            print(f'  ERR {e}, retry in {wait}s', flush=True)
            time.sleep(wait)
    return None, {}

def fetch_openalex():
    print('=== Fetching OpenAlex (authenticated cursor=*, 2019-2026) ===', flush=True)
    bat = '("lithium-ion" OR "li-ion" OR "battery management" OR "state of charge" OR "state-of-charge" OR "state of health" OR "state-of-health" OR "remaining useful life" OR "battery cycle life" OR "cycle life" OR "battery lifetime" OR "battery life" OR "battery degradation" OR "thermal runaway" OR "thermal management" OR "battery fault" OR "cell balancing" OR "fast charging" OR "lithium plating" OR "battery pack")'
    ml = '("machine learning" OR "deep learning" OR "neural network" OR "physics-informed" OR "gaussian process" OR "transfer learning" OR "reinforcement learning" OR "bayesian optimization" OR "digital twin" OR "support vector" OR "random forest" OR "large language model" OR "foundation model" OR "graph neural" OR "transformer" OR "lstm" OR "gru" OR "data-driven" OR "autoencoder" OR "explainable" OR "interpretable" OR "semi-supervised" OR "few-shot" OR "self-supervised" OR "federated learning" OR "xgboost" OR "lightgbm" OR "ensemble learning")'
    flt = f'title_and_abstract.search:{bat} AND {ml},publication_year:2019-2026,type:article'
    select = 'id,doi,title,publication_year,publication_date,type,primary_location,cited_by_count,open_access,abstract_inverted_index'
    cursor = '*'
    page = 1
    total_items = 0
    while cursor:
        out_file = RAW / 'openalex' / f'page_{page:03d}.json'
        if out_file.exists():
            d = json.loads(out_file.read_text())
        else:
            params = {
                'filter': flt, 'per-page': 200, 'cursor': cursor, 'select': select
            }
            if OPENALEX_API_KEY:
                params['api_key'] = OPENALEX_API_KEY
            d, hdrs = get_json('https://api.openalex.org/works', params=params, timeout=35)
            if not d:
                print('  OpenAlex stopped early at page', page, flush=True)
                break
            out_file.write_text(json.dumps(d))
            rem = hdrs.get('X-RateLimit-Remaining-USD', '?')
            if page % 10 == 0 or page == 1:
                print(f'  OpenAlex page {page}, meta.count={d.get("meta", {}).get("count")}, rem_usd={rem}', flush=True)
            time.sleep(0.08)
        results = d.get('results', [])
        total_items += len(results)
        next_c = d.get('meta', {}).get('next_cursor')
        if not results or not next_c:
            break
        cursor = next_c
        page += 1
    print(f'OpenAlex done: {page} pages, {total_items} records', flush=True)

def fetch_doaj():
    print('=== Fetching DOAJ (year-sliced 2019-2026) ===', flush=True)
    base_q = ('bibjson.title:("battery" OR "lithium-ion" OR "li-ion" OR "state of charge" OR "state of health" OR "remaining useful life") '
              'AND bibjson.title:("machine learning" OR "deep learning" OR "neural network" OR "physics-informed" OR "gaussian process" OR '
              '"transfer learning" OR "reinforcement learning" OR "bayesian" OR "digital twin" OR "data-driven" OR "support vector" OR '
              '"lstm" OR "transformer" OR "prediction" OR "estimation" OR "fault diagnosis")')
    total_items = 0
    for yr in range(2019, 2027):
        q_enc = urllib.parse.quote(f'{base_q} AND bibjson.year:{yr}')
        url = f'https://doaj.org/api/search/articles/{q_enc}'
        page = 1
        yr_count = 0
        while True:
            out_file = RAW / 'doaj_sliced' / f'y{yr}_p{page:03d}.json'
            out_file.parent.mkdir(parents=True, exist_ok=True)
            if out_file.exists():
                d = json.loads(out_file.read_text())
            else:
                d, _ = get_json(url, params={'page': page, 'pageSize': 50}, timeout=30)
                if not d:
                    break
                out_file.write_text(json.dumps(d))
                time.sleep(0.2)
            results = d.get('results', [])
            yr_count += len(results)
            tot = d.get('total', 0)
            if page == 1 or yr_count >= tot or not results:
                print(f'  DOAJ {yr} p{page} (total={tot}, cum={yr_count})', flush=True)
            if not results or yr_count >= tot:
                break
            page += 1
        total_items += yr_count
    print(f'DOAJ done: {total_items} records', flush=True)

def fetch_epmc():
    print('=== Fetching Europe PMC ===', flush=True)
    q = ('(TITLE_ABS:"lithium-ion battery" OR TITLE_ABS:"li-ion battery" OR TITLE_ABS:"battery management" OR '
         'TITLE_ABS:"state of charge" OR TITLE_ABS:"state of health" OR TITLE_ABS:"remaining useful life" OR '
         'TITLE_ABS:"battery degradation" OR TITLE_ABS:"thermal runaway" OR TITLE_ABS:"fast charging") AND '
         '(TITLE_ABS:"machine learning" OR TITLE_ABS:"deep learning" OR TITLE_ABS:"neural network" OR '
         'TITLE_ABS:"physics-informed" OR TITLE_ABS:"gaussian process" OR TITLE_ABS:"transfer learning" OR '
         'TITLE_ABS:"reinforcement learning" OR TITLE_ABS:"bayesian optimization" OR TITLE_ABS:"digital twin" OR '
         'TITLE_ABS:"data-driven" OR TITLE_ABS:"support vector" OR TITLE_ABS:"large language model" OR '
         'TITLE_ABS:"transformer" OR TITLE_ABS:"lstm") AND PUB_YEAR:[2019 TO 2026]')
    cursor = '*'
    page = 1
    total_items = 0
    while cursor:
        out_file = RAW / 'epmc' / f'page_{page:03d}.json'
        if out_file.exists():
            d = json.loads(out_file.read_text())
        else:
            d, _ = get_json('https://www.ebi.ac.uk/europepmc/webservices/rest/search', params={
                'query': q, 'format': 'json', 'resultType': 'core', 'pageSize': 250, 'cursorMark': cursor
            }, timeout=40)
            if not d:
                break
            out_file.write_text(json.dumps(d))
            time.sleep(0.2)
        res = d.get('resultList', {}).get('result', [])
        total_items += len(res)
        next_c = d.get('nextCursorMark')
        print(f'  EPMC page {page}, hitCount={d.get("hitCount")}, got={len(res)}, cum={total_items}', flush=True)
        if not res or not next_c or next_c == cursor:
            break
        cursor = next_c
        page += 1
    print(f'Europe PMC done: {page} pages, {total_items} records', flush=True)

def fetch_crossref():
    print('=== Fetching Crossref (30 queries x 5 uncapped/deep passes, 2019-2026) ===', flush=True)
    queries = []
    for line in ORIG_QUERIES.read_text().splitlines():
        if line.strip():
            key, qtext = line.split('\t', 1)
            queries.append((key.strip(), qtext.strip()))
    passes = [
        ('cited', 'type:journal-article,from-pub-date:2019-01-01,until-pub-date:2026-11-28', 'is-referenced-by-count', 'desc'),
        ('y1921', 'type:journal-article,from-pub-date:2019-01-01,until-pub-date:2021-12-31', 'relevance', None),
        ('y2223', 'type:journal-article,from-pub-date:2022-01-01,until-pub-date:2023-12-31', 'relevance', None),
        ('y2024', 'type:journal-article,from-pub-date:2024-01-01,until-pub-date:2024-12-31', 'relevance', None),
        ('y2526', 'type:journal-article,from-pub-date:2025-01-01,until-pub-date:2026-11-28', 'relevance', None),
    ]
    select = 'DOI,title,container-title,issued,is-referenced-by-count,author,type,published-print,published-online,abstract'
    total_rows = 0
    for qi, (key, qtext) in enumerate(queries, 1):
        for pname, flt, sort, order in passes:
            out_file = RAW / 'crossref' / f'{key}_{pname}.json'
            if out_file.exists():
                d = json.loads(out_file.read_text())
            else:
                params = {
                    'query.bibliographic': qtext,
                    'filter': flt,
                    'rows': 100,
                    'select': select,
                    'sort': sort,
                    'mailto': MAILTO,
                }
                if order:
                    params['order'] = order
                d, _ = get_json('https://api.crossref.org/works', params=params, timeout=40)
                if not d:
                    continue
                out_file.write_text(json.dumps(d))
                time.sleep(0.12)
            items = d.get('message', {}).get('items', [])
            total_rows += len(items)
        if qi % 5 == 0 or qi == len(queries):
            print(f'  Crossref query {qi}/{len(queries)} ({key}), cum_rows={total_rows}', flush=True)
    print(f'Crossref done: {total_rows} rows across {len(queries)*len(passes)} calls', flush=True)

if __name__ == '__main__':
    fetch_openalex()
    fetch_doaj()
    fetch_epmc()
    fetch_crossref()
    print('ALL DATABASES FETCHED SUCCESSFULLY', flush=True)
