#!/usr/bin/env python3
"""Draw a seed-pinned probability-stratified Tier-2b sample (n = 100) from the
multi-database Tier-1 eligible corpus across all eight BMS functional strata.
"""
import json, random
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path('/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/multidb')
ORIG = Path('/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/orig_repo/corpus')

elig = json.loads((BASE / 'eligible_corpus_multidb.json').read_text())
recs = elig['records']
pf_dois = {r['doi'].lower() for r in json.loads((ORIG / 'papers_final.json').read_text())}

PRIORITY = [
    'Cell balancing & ECM', 'Charging control', 'Thermal management',
    'Fault & safety', 'Prognostics (RUL)', 'State estimation (SOC)',
    'Health estimation (SOH)'
]

# Assign mutually exclusive primary stratum for stratified sampling (excluding Tier-2a 103 core so Tier-2b is independent)
pool_by_func = defaultdict(list)
for r in recs:
    if r['doi'].lower() in pf_dois:
        continue
    assigned = next((f for f in PRIORITY if f in r['func_tags']), 'Cross-cutting')
    r_copy = dict(r)
    r_copy['assigned_func'] = assigned
    pool_by_func[assigned].append(r_copy)

total_pool = sum(len(v) for v in pool_by_func.values())
# Proportional allocation with floor=3 for smallest technical strata, summing cleanly to 100
alloc = {}
for k, v in sorted(pool_by_func.items()):
    alloc[k] = max(3, round(100 * len(v) / total_pool))
while sum(alloc.values()) > 100:
    largest = max(alloc, key=lambda k: alloc[k])
    alloc[largest] -= 1
while sum(alloc.values()) < 100:
    largest = max(alloc, key=lambda k: alloc[k])
    alloc[largest] += 1

rng = random.Random(20261128)
sample = []
for k in sorted(pool_by_func):
    cand = sorted(pool_by_func[k], key=lambda x: x['doi'])
    chosen = rng.sample(cand, alloc[k])
    sample.extend(chosen)

sample.sort(key=lambda x: (x['assigned_func'], x['doi']))
(BASE / 'tier2b_sample_100.json').write_text(json.dumps(sample, indent=1))

print(f"Sampled {len(sample)} independent Tier-2b papers from {total_pool} non-Tier2a eligible studies:")
print("  By stratum:", dict(sorted(alloc.items())))
print("  By DB coverage:", {db: sum(1 for x in sample if db in x['databases']) for db in ('OpenAlex', 'Crossref', 'DOAJ', 'EuropePMC')})
PY_DONE = True
