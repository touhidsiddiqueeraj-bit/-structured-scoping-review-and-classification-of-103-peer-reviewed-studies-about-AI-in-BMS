#!/usr/bin/env python3
"""Format all 100 Tier-2b sampled papers and fetched evidence into tier2b_review_sheet_v3.txt."""
import json, re
from pathlib import Path

BASE = Path('/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/multidb')
SAMPLE = json.loads((BASE / 'tier2b_sample_100.json').read_text())
EVID = BASE / 'tier2b_evidence'

def safe_name(doi):
    return re.sub(r'[^a-zA-Z0-9._-]', '_', doi)

lines = []
for i, r in enumerate(SAMPLE, 1):
    d = r['doi']
    ev_p = EVID / f'{safe_name(d)}.json'
    ev = json.loads(ev_p.read_text()) if ev_p.exists() else {}
    ab = (ev.get('abstract') or r.get('abs') or '').strip()
    ft = (ev.get('fulltext') or '').strip()
    src = ev.get('fulltext_source') or ''
    if ft:
        acc = f'FULLTEXT ({src})'
    elif len(ab) > 50:
        acc = 'ABSTRACT'
    else:
        acc = 'TITLE-ONLY'
    lines.append(f'=== [{i:03d}] {d} | {r["year"]} | {r["assigned_func"]} | {",".join(r["databases"])} | {acc} ===')
    lines.append(f'Title: {r["title"]} | Journal: {r["journal"]}')
    if ab:
        lines.append(f'Abs: {ab}')
    if ft:
        # Extract informative excerpts around methods/dataset/split/validation/results
        m_kw = re.findall(r'.{0,160}(?:split|fold|holdout|cross-cell|leave-one|train|test|dataset|nasa|calce|mit|severson|vehicle|fleet|online|experiment|hardware|baseline).{0,160}', ft, re.I)
        lines.append(f'FT_Excerpts ({len(ft)} chars): ' + ' || '.join(m_kw[:8])[:1800])
    lines.append('')

out = BASE / 'tier2b_review_sheet_v3.txt'
out.write_text('\n'.join(lines))
print(f'Wrote {len(lines)} lines to {out}')
