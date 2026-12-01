#!/usr/bin/env python3
"""Build adjudicated Tier-2a stats, sensitivity/power analyses, and Tier-2b multi-database
stratified replication audit stats. Saves deterministic CSV/JSON outputs."""
import csv, json, random, re
from collections import Counter, defaultdict
from pathlib import Path
from math import sqrt
from scipy.stats import fisher_exact

BASE = Path('/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/multidb')
ORIG = Path('/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/orig_repo/corpus')
EVID = BASE / 'tier2b_evidence'

def safe(d):
    return re.sub(r'[^a-zA-Z0-9._-]', '_', d)

# ==============================================================================
# PART A: Tier-2a Adjudication (n = 103)
# ==============================================================================
pf = json.loads((ORIG / 'papers_final.json').read_text())
ADJ_MAP = {
    '10.1016/j.est.2024.113502': ('valid: cross-cell -> within-cell (70/30 temporal split verified in accepted PDF)', {'valid': 'within-cell split'}),
    '10.1016/j.est.2024.113257': ('method/chem/data/valid: synthetic P2D simulation on graphite/LMO verified in Round-2 full text', {'method': 'Hybrid physics+ML', 'chem': 'LMO', 'data': 'simulation', 'valid': 'simulation'}),
    '10.1016/j.apenergy.2024.124713': ('chem/data/valid: Severson-MATR LFP/A123 per-batch train-4/test-1 split verified in Round-2 full text', {'chem': 'LFP', 'data': 'Severson-MATR', 'valid': 'cross-cell holdout'}),
    '10.1016/j.energy.2021.120205': ('chem/data: Severson-MATR LFP/A123 cohort verified in Round-2 evidence', {'chem': 'LFP', 'data': 'Severson-MATR'}),
    '10.1038/s41467-020-15235-7': ('chem: commercial LCO/graphite cells verified in PMC7136228 full text', {'chem': 'LCO'}),
    '10.1016/j.ress.2022.109046': ('area/method/chem/data/valid: BIT/CALCE/MIT leave-one-battery-out with CNN/LSTM/Transformer verified in abstract + released code', {'area': 'Health estimation (SOH)', 'method': 'Deep learning', 'chem': 'mixed', 'data': 'mixed', 'valid': 'cross-cell holdout'}),
    '10.1109/access.2021.3068776': ('method/chem/data/valid: pack-SOC review article verified in full text', {'method': 'Review / perspective', 'chem': 'various', 'data': 'review', 'valid': 'review synthesis'}),
    '10.1016/j.est.2024.114281': ('method/chem/data/valid: SOC review article verified from title and Section 4 citation', {'method': 'Review / perspective', 'chem': 'various', 'data': 'review', 'valid': 'review synthesis'}),
}

adj = json.loads(json.dumps(pf))
adj_log = []
for r in adj:
    d = r['doi'].lower()
    if d in ADJ_MAP:
        reason, patches = ADJ_MAP[d]
        before = {k: r[k] for k in patches}
        r.update(patches)
        adj_log.append({'doi': d, 'before': before, 'after': patches, 'reason': reason})

(BASE / 'papers_adjudicated.json').write_text(json.dumps(adj, indent=1))
(BASE / 'adjudication_log.json').write_text(json.dumps(adj_log, indent=1))

GROUP = {
    'Shallow ML': 'Classical ML',
    'Deep learning': 'Deep learning',
    'Physics-informed': 'Physics-informed / hybrid',
    'Hybrid physics+ML': 'Physics-informed / hybrid',
    'Filter-based hybrid': 'Physics-informed / hybrid',
    'Meta-heuristic-optimized DL': 'Optimization-augmented learning',
    'Optimization-augmented control': 'Optimization-augmented learning',
    'Bayesian optimization': 'Optimization-augmented learning',
    'Reinforcement learning': 'Reinforcement / control learning',
    'Transfer learning': 'Transfer / domain adaptation',
    'Graph neural network': 'Deep learning',
    'Foundation model / LLM': 'Foundation models / LLM',
    'Review / perspective': 'Review / perspective',
}

PROTO = ('cross-cell holdout', 'cross-chemistry holdout', 'cross-domain holdout', 'online/real-vehicle')
ENV = PROTO + ('experimental hardware',)

prim = [r for r in adj if r['method'] != 'Review / perspective' and r['valid'] != 'review synthesis']
revs = [r for r in adj if r['method'] == 'Review / perspective' or r['valid'] == 'review synthesis']
pi = [r for r in prim if GROUP[r['method']] == 'Physics-informed / hybrid']
other = [r for r in prim if r not in pi]

a = sum(1 for r in pi if r['valid'] in PROTO); c = sum(1 for r in other if r['valid'] in PROTO)
a2 = sum(1 for r in pi if r['valid'] in ENV); c2 = sum(1 for r in other if r['valid'] in ENV)
or_proto, p_proto = fisher_exact([[a, len(pi)-a], [c, len(other)-c]])
or_hw, p_hw = fisher_exact([[a2, len(pi)-a2], [c2, len(other)-c2]])

# Method group by year (all 103, matching Fig 3 stacked area)
mgy = defaultdict(lambda: defaultdict(int))
ay = defaultdict(lambda: defaultdict(int))
for r in adj:
    mgy[str(r['year'])][GROUP[r['method']]] += 1
    ay[r['area']][str(r['year'])] += 1

# Label noise Monte Carlo sensitivity on adjudicated n=86 primary papers
# Round-1 observed error rates from orig_repo sensitivity_label_noise.py: 0.367, 0.267 (mean 0.317)
gold_csv = list(csv.DictReader(open('/home/touhid/.gemini/antigravity/brain/ffd629a1-cc1d-42b1-90d7-6798f8bfbec2/scratch/orig_repo/corpus/reliability/coder_B_30.csv')))
# Use the exact observed coder-vs-label rates documented in S2 Appendix S2 (mean=0.3167 symmetric, 0.6154 strong-to-weak)
buckets = [1 if r['valid'] in PROTO else 0 for r in prim]
in_pi = [r in pi for r in prim]

def run_mc(mean_rate, directional_weak=False, seed=7, N=4000):
    random.seed(seed)
    counts, shares, pvals = [], [], []
    for _ in range(N):
        fr = max(0.0, random.gauss(mean_rate, 0.02))
        s = list(buckets)
        for i in range(len(s)):
            if directional_weak:
                if s[i] == 1 and random.random() < fr:
                    s[i] = 0
            else:
                if random.random() < fr:
                    s[i] = 1 - s[i]
        counts.append(sum(s))
        shares.append(sum(s) / len(s))
        aa = sum(1 for i in range(len(s)) if s[i] and in_pi[i])
        bb = sum(in_pi) - aa
        cc = sum(1 for i in range(len(s)) if s[i] and not in_pi[i])
        dd = (len(prim) - sum(in_pi)) - cc
        pvals.append(fisher_exact([[aa, bb], [cc, dd]])[1])
    counts.sort(); shares.sort(); pvals.sort()
    return {
        'count_95pct': [counts[int(0.025*N)], counts[int(0.975*N)]],
        'share_95pct': [round(100*shares[int(0.025*N)], 1), round(100*shares[int(0.975*N)], 1)],
        'median_count': counts[N//2],
        'median_share_pct': round(100*shares[N//2], 1),
        'non_sig_pct': round(100*sum(1 for p in pvals if p >= 0.05)/N, 1),
    }

sens_sym = run_mc(0.3167, directional_weak=False)
sens_s2w = run_mc(16/26, directional_weak=True)

tier2a_stats = {
    'n_total': len(adj),
    'n_reviews': len(revs),
    'n_method_coded_reviews': sum(1 for r in adj if r['method'] == 'Review / perspective'),
    'n_syntheses_coded_by_method': sum(1 for r in adj if r['method'] != 'Review / perspective' and r['valid'] == 'review synthesis'),
    'n_primary': len(prim),
    'by_year': dict(sorted(Counter(r['year'] for r in adj).items())),
    'by_area_total': dict(sorted(Counter(r['area'] for r in adj).items())),
    'by_area_primary': dict(sorted(Counter(r['area'] for r in prim).items())),
    'by_area_reviews': dict(sorted(Counter(r['area'] for r in revs).items())),
    'by_method_group_primary': dict(Counter(GROUP[r['method']] for r in prim).most_common()),
    'by_method_group_all': dict(Counter(GROUP[r['method']] for r in adj).most_common()),
    'method_group_by_year': {y: dict(m) for y, m in sorted(mgy.items())},
    'area_by_year': {ar: dict(sorted(m.items())) for ar, m in sorted(ay.items())},
    'by_data_primary': dict(Counter(r['data'] for r in prim).most_common()),
    'by_valid_primary': dict(Counter(r['valid'] for r in prim).most_common()),
    'by_chem_primary': dict(Counter(r['chem'] for r in prim).most_common()),
    'strong_count': sum(buckets),
    'strong_pct': round(100 * sum(buckets) / len(prim), 1),
    'weak_count': sum(1 for r in prim if r['valid'] in ('within-cell split', 'cross-validation')),
    'weak_pct': round(100 * sum(1 for r in prim if r['valid'] in ('within-cell split', 'cross-validation')) / len(prim), 1),
    'online_count': sum(1 for r in prim if r['valid'] == 'online/real-vehicle'),
    'online_pct': round(100 * sum(1 for r in prim if r['valid'] == 'online/real-vehicle') / len(prim), 1),
    'fleet_data_count': sum(1 for r in prim if r['data'] == 'real-vehicle'),
    'private_lab_count': sum(1 for r in prim if r['data'] in ('self-lab', 'EIS-lab')),
    'three_bench_count': sum(1 for r in prim if r['data'] in ('Severson-MATR', 'NASA', 'CALCE')),
    'pi_vs_other_proto': {'pi_strong': a, 'pi_total': len(pi), 'other_strong': c, 'other_total': len(other), 'or': round(or_proto, 2), 'p': round(p_proto, 3)},
    'pi_vs_other_hw': {'pi_strong': a2, 'pi_total': len(pi), 'other_strong': c2, 'other_total': len(other), 'or': round(or_hw, 2), 'p': round(p_hw, 3)},
    'sensitivity_symmetric': sens_sym,
    'sensitivity_strong_to_weak': sens_s2w,
    'top_journals_all': Counter(r['journal'].replace('&amp;', '&') for r in adj).most_common(10),
}
(BASE / 'tier2a_stats.json').write_text(json.dumps(tier2a_stats, indent=1))

# ==============================================================================
# PART B: Tier-2b Stratified Replication Cohort (n = 100)
# ==============================================================================
SAMPLE = json.loads((BASE / 'tier2b_sample_100.json').read_text())

# Exact evidence-grounded coding for the 62 evidence-bearing DOIs from tier2b_review_sheet_v3.txt
# Format: doi -> (scope_status, kind, area, method_group, data, valid, baseline_classical, note)
CODED_62 = {
    '10.20965/jaciii.2020.p0855': ('in-scope', 'primary', 'Cell balancing & ECM', 'Deep learning', 'self-lab', 'experimental hardware', 'no', 'LSTM-RNN SOC + auxiliary equalization charging validated on 20-series Li-ion pack'),
    '10.16183/j.cnki.jsjtu.2022.347': ('in-scope', 'primary', 'Charging control', 'Classical ML', 'mixed', 'cross-domain holdout', 'no', 'SVQR SOH interval trained on deep discharge & evaluated across 3 charging-strategy datasets'),
    '10.3390/s24216800': ('out-of-scope', 'excluded-boundary', 'Charging control', 'Classical ML', 'real-vehicle', 'not reported', 'no', 'Full text PMC11548227: hierarchical clustering of EV driver charging-session habits/infrastructure'),
    '10.1002/ente.202200679': ('out-of-scope', 'excluded-boundary', 'Cross-cutting', 'Not ML (classical)', 'self-lab', 'experimental hardware', 'no', 'Boundary false positive: mechanical electrode/separator web-tension control during cell stacking'),
    '10.1007/s44291-026-00270-3': ('out-of-scope', 'excluded-boundary', 'Cross-cutting', 'Not ML (classical)', 'mixed', 'experimental hardware', 'yes', 'Boundary false positive: 2nd-order RC thermal physics model for smartphone runtime (no ML)'),
    '10.1016/j.dib.2022.108698': ('in-scope', 'primary', 'Cross-cutting', 'Classical ML', 'EIS-lab', 'within-cell split', 'no', 'Full text PMC9679679: cooperative ensemble regenerating synthetic EIS spectra from seed SOC subset'),
    '10.1016/j.est.2024.112151': ('out-of-scope', 'excluded-boundary', 'Cross-cutting', 'Review / perspective', 'review', 'review synthesis', 'n/a', 'Boundary false positive: grid EV dispatch, auctions, game-theory & V2G economic incentive survey'),
    '10.1109/access.2020.3007046': ('in-scope', 'primary', 'Health estimation (SOH)', 'Deep learning', 'NASA', 'experimental hardware', 'no', 'Quantized FNN/RNN/SVM/RF capacity SOH on NASA dataset + STM32 microcontroller deployment'),
    '10.1109/jstars.2021.3056174': ('in-scope', 'primary', 'Cross-cutting', 'Classical ML', 'real-vehicle', 'online/real-vehicle', 'yes', 'ML battery behavior model deployed in TerraSAR-X/TanDEM-X satellite telemetry vs physical models'),
    '10.1109/mie.2026.3655510': ('out-of-scope', 'excluded-boundary', 'Fault & safety', 'Not ML (classical)', 'real-vehicle', 'case study', 'no', 'Boundary false positive: threshold flow-diagram inspection for HVIL, PDU, and AC charger maintenance'),
    '10.1109/mim.2021.9436092': ('in-scope', 'review', 'Cross-cutting', 'Review / perspective', 'review', 'review synthesis', 'n/a', 'Overview of IoT-enabled EV BMS monitoring, smart-city cloud telemetry, and data-driven SOC'),
    '10.1109/tte.2023.3270870': ('in-scope', 'primary', 'Charging control', 'Reinforcement / control learning', 'self-lab', 'experimental hardware', 'yes', 'Closed-loop battery HIL testbed validated with RL charging controller vs conventional charging'),
    '10.1109/tte.2025.3615387': ('in-scope', 'primary', 'Cross-cutting', 'Reinforcement / control learning', 'self-lab', 'experimental hardware', 'yes', 'Safe SAC DRL energy management validated in BIL hardware across unseen drive cycles & SOC vs DP'),
    '10.1142/s2737599426300023': ('out-of-scope', 'excluded-boundary', 'Cross-cutting', 'Review / perspective', 'review', 'review synthesis', 'n/a', 'Boundary false positive: broad autonomous-driving & EV automotive AI market review'),
    '10.1155/2022/8351412': ('out-of-scope', 'excluded-boundary', 'Cross-cutting', 'Classical ML', 'not reported', 'not reported', 'no', 'Boundary false positive: GIS siting and Monte Carlo queuing for e-bike battery swapping stations'),
    '10.1155/2023/5513446': ('in-scope', 'primary', 'Cross-cutting', 'Classical ML', 'mixed', 'cross-domain holdout', 'no', '8 ML models trained on high-SOC electrochemical sim and extrapolated across low-OCV + lab data'),
    '10.3390/app15158164': ('in-scope', 'primary', 'Cross-cutting', 'Deep learning', 'mixed', 'cross-domain holdout', 'no', 'Unified modular ML/DL/AutoML framework evaluated across 5 SOC/RUL use cases & heterogeneous sets'),
    '10.3390/batteries12070238': ('in-scope', 'primary', 'Health estimation (SOH)', 'Transfer / domain adaptation', 'self-lab', 'not reported', 'no', 'Fine-tuned InceptionResNet-V2 on X-ray uCT slices classifying 18650 aging states (split unstated)'),
    '10.3390/en16073002': ('in-scope', 'primary', 'State estimation (SOC)', 'Deep learning', 'mixed', 'cross-domain holdout', 'no', 'Multi-task LSTM SOC+SOE trained on Panasonic dataset and cross-tested on LG + 4.93 ms timing'),
    '10.3390/fire8020066': ('out-of-scope', 'excluded-boundary', 'Fault & safety', 'Deep learning', 'not reported', 'not reported', 'no', 'Boundary false positive: exterior video camera YOLO flame/smoke segmentation for EV fires'),
    '10.55041/ijsmt.v2i4.243': ('in-scope', 'primary', 'Cross-cutting', 'Deep learning', 'mixed', 'within-cell split', 'yes', 'Full text PDF: CNN-LSTM SoC/SoH/RUL on NASA + Oxford using 70/30 within-group split vs Ah/EKF'),
    '10.61784/msme3016': ('in-scope', 'primary', 'Health estimation (SOH)', 'Physics-informed / hybrid', 'real-vehicle', 'not reported', 'yes', 'Physics-informed RNN+gradient boosting degradation on real EV data vs standalone physics'),
    '10.3390/en18236241': ('in-scope', 'primary', 'Fault & safety', 'Physics-informed / hybrid', 'mixed', 'not reported', 'no', 'PINN + Wiener process thermal-runaway risk prediction on open XJTU dataset (split unstated)'),
    '10.3390/wevj12010014': ('out-of-scope', 'excluded-boundary', 'Fault & safety', 'Not ML (classical)', 'real-vehicle', 'case study', 'yes', 'Boundary false positive: model-based CAN charging fault warning vs accident data (no ML)'),
    '10.1002/er.4784': ('in-scope', 'primary', 'Health estimation (SOH)', 'Physics-informed / hybrid', 'self-lab', 'not reported', 'no', 'Thevenin ohmic resistance + linear regression + Kalman filter across dynamic aging & temps'),
    '10.1016/j.egyr.2022.10.242': ('out-of-scope', 'excluded-boundary', 'Health estimation (SOH)', 'Classical ML', 'self-lab', 'not reported', 'no', 'Boundary false positive: non-lithium lead-acid battery acoustic SOH classification'),
    '10.1016/j.est.2026.125594': ('in-scope', 'primary', 'Health estimation (SOH)', 'Classical ML', 'EIS-lab', 'cross-cell holdout', 'no', 'Geometry-guided EIS compression with cell-independent evaluation across EIS datasets'),
    '10.1021/acs.energyfuels.6c02632': ('in-scope', 'primary', 'Health estimation (SOH)', 'Optimization-augmented learning', 'mixed', 'not reported', 'no', 'TTAO-optimized MSVR-BiLSTM SOH verified on NASA, CALCE, and Oxford partial charging curves'),
    '10.1109/tii.2026.3740291': ('in-scope', 'primary', 'Health estimation (SOH)', 'Physics-informed / hybrid', 'self-lab', 'not reported', 'no', 'Dual-path Arrhenius PINN SOH under standard & multistage fast charging (split unstated)'),
    '10.1109/tim.2025.3614887': ('in-scope', 'primary', 'Health estimation (SOH)', 'Deep learning', 'mixed', 'not reported', 'no', 'BiLSTM-FM-Res on partial charging power-curve area validated across 3 datasets (split unstated)'),
    '10.1109/tmech.2023.3348519': ('in-scope', 'primary', 'Health estimation (SOH)', 'Physics-informed / hybrid', 'self-lab', 'experimental hardware', 'yes', 'ECM-constrained RNN PINN validated via sim & spacecraft Li-ion cell tests vs white-box ECM'),
    '10.1109/tte.2025.3559538': ('in-scope', 'primary', 'Health estimation (SOH)', 'Deep learning', 'mixed', 'not reported', 'no', 'Wavelet CNN deformable Transformer SOH experimented on NASA and CALCE datasets (split unstated)'),
    '10.3390/batteries11050180': ('in-scope', 'primary', 'Health estimation (SOH)', 'Deep learning', 'NASA', 'not reported', 'no', 'Multi-encoder BHTP autoencoder with fine-tuning on NASA LCO under varied discharge profiles'),
    '10.3390/en16073244': ('out-of-scope', 'excluded-boundary', 'Health estimation (SOH)', 'Not ML (classical)', 'self-lab', 'experimental hardware', 'no', 'Boundary false positive: first-life capacity/empirical lifespan formulas on retired cells (no ML)'),
    '10.4271/14-15-02-0009': ('in-scope', 'review', 'Health estimation (SOH)', 'Review / perspective', 'review', 'review synthesis', 'n/a', 'Review of data-driven EV SOH methods, datasets, ECU limits, and functional-safety requirements'),
    '10.1002/ente.202301033': ('in-scope', 'primary', 'Prognostics (RUL)', 'Deep learning', 'NASA', 'not reported', 'no', 'EEMD + DBN-LSTM RUL validated across 4 NASA cells under varied training periods'),
    '10.1016/j.est.2024.113176': ('in-scope', 'primary', 'Prognostics (RUL)', 'Optimization-augmented learning', 'Severson-MATR', 'not reported', 'no', 'Coati-optimized CNN-XGBoost early RUL from first 100 cycles (MATR split unstated)'),
    '10.1016/j.geits.2025.100267': ('in-scope', 'primary', 'Prognostics (RUL)', 'Physics-informed / hybrid', 'NASA', 'within-cell split', 'yes', 'CEEMDAN + CNN-GRU-PF moving-window iterative updating on NASA B5 vs PF alone'),
    '10.1016/j.xcrp.2024.101928': ('in-scope', 'primary', 'Prognostics (RUL)', 'Deep learning', 'mixed', 'cross-chemistry holdout', 'no', 'Deep Transformer predicting 28 SOH/RUL descriptors across 6 cathode chemistries & LFP fast charge'),
    '10.1049/iet-epa.2018.5732': ('out-of-scope', 'excluded-boundary', 'Prognostics (RUL)', 'Classical ML', 'simulation', 'simulation', 'no', 'Boundary false positive: ANN/fuzzy digital twin for EV PMSM motor bearing/flux RUL'),
    '10.1109/access.2025.3554682': ('in-scope', 'primary', 'Prognostics (RUL)', 'Classical ML', 'not reported', 'case study', 'no', 'Real-time XGBoost vs Random Forest RUL estimation for dynamic swapping station pricing'),
    '10.1109/tim.2025.3628427': ('in-scope', 'primary', 'Prognostics (RUL)', 'Physics-informed / hybrid', 'mixed', 'not reported', 'yes', 'Dual-branch PINN+GRU EoD prognosis evaluated across 3 public benchmarks vs physics baselines'),
    '10.3390/electronics10243126': ('in-scope', 'review', 'Prognostics (RUL)', 'Review / perspective', 'review', 'review synthesis', 'n/a', 'Review classifying ML RUL methods plus comparative DNN complexity/accuracy check'),
    '10.3390/en15186599': ('in-scope', 'review', 'Prognostics (RUL)', 'Review / perspective', 'review', 'review synthesis', 'n/a', 'Review/perspective of ML PHM strategies and material modeling for solid-state batteries'),
    '10.37965/jdmd.2024.594': ('in-scope', 'primary', 'Health estimation (SOH)', 'Transfer / domain adaptation', 'mixed', 'cross-domain holdout', 'no', 'Transformer + MMD domain generalization across 40 cells from 5 public datasets (29 tasks)'),
    '10.3934/energy.2023043': ('in-scope', 'primary', 'Prognostics (RUL)', 'Deep learning', 'NASA', 'within-cell split', 'no', 'Full text PDF: CNN-BiGRU-TPE on NASA B0005/6/7 predicting from cycle 60/84/100 of same cell'),
    '10.1038/s41598-021-84729-1': ('out-of-scope', 'excluded-boundary', 'State estimation (SOC)', 'Not ML (classical)', 'self-lab', 'experimental hardware', 'yes', 'Full text PMC7952569: SA-PSO ECM ID + dual Improved EKF SOC (non-ML Kalman filter)'),
    '10.1038/s41598-026-65033-2': ('out-of-scope', 'excluded-boundary', 'State estimation (SOC)', 'Deep learning', 'self-lab', 'cross-cell holdout', 'no', 'Boundary false positive: TCN-BiLSTM-SE SOC for sodium-ion (non-lithium) batteries'),
    '10.1080/15472450.2021.2010053': ('out-of-scope', 'excluded-boundary', 'State estimation (SOC)', 'Classical ML', 'real-vehicle', 'not reported', 'no', 'Full text PDF: gradient boosting of EV driver charging/range-anxiety survey logs'),
    '10.1109/access.2019.2913078': ('in-scope', 'primary', 'State estimation (SOC)', 'Deep learning', 'self-lab', 'not reported', 'no', 'GRU-RNN with Nadam+AdaMax ensemble optimizer tested across 3 dynamic drive profiles'),
    '10.1109/tii.2026.3660847': ('in-scope', 'primary', 'State estimation (SOC)', 'Physics-informed / hybrid', 'self-lab', 'experimental hardware', 'yes', 'Power-integration SOE compensated by data-driven energy error + dropout validated experimentally'),
    '10.1149/1945-7111/aeb4ee': ('in-scope', 'primary', 'State estimation (SOC)', 'Physics-informed / hybrid', 'self-lab', 'cross-domain holdout', 'no', 'ESPM physics + Bayesian CNN-BiLSTM on A123 LFP under FUDS/DST/US06 across -10 to 40 C'),
    '10.13272/j.issn.1671-251x.2018060051': ('in-scope', 'primary', 'State estimation (SOC)', 'Optimization-augmented learning', 'self-lab', 'experimental hardware', 'no', 'DE-GWO optimized LSSVM SOC prediction for mine-used power battery'),
    '10.14419/ijet.v7i3.17.21909': ('in-scope', 'review', 'State estimation (SOC)', 'Review / perspective', 'review', 'review synthesis', 'n/a', 'Review of EV lithium-ion battery SOC estimation algorithms and error rates'),
    '10.19799/j.cnki.2095-4239.2020.0132': ('in-scope', 'primary', 'State estimation (SOC)', 'Classical ML', 'real-vehicle', 'online/real-vehicle', 'yes', 'National Big Data Alliance real EV telemetry stacking ensemble SOC vs XGBoost & linear baseline'),
    '10.26689/jera.v8i6.8570': ('in-scope', 'primary', 'State estimation (SOC)', 'Classical ML', 'NASA', 'not reported', 'yes', 'RF+GBR+LR ensemble SOC on NASA Battery Cycle data vs Coulomb counting & electrochemical models'),
    '10.28926/briliant.v9i4.1955': ('in-scope', 'primary', 'State estimation (SOC)', 'Deep learning', 'not reported', 'within-cell split', 'no', 'Full text PDF: normalized dataframe split into Train 19,428 / Val 6,856 / Test 12,565 rows'),
    '10.3390/machines10100912': ('in-scope', 'review', 'State estimation (SOC)', 'Review / perspective', 'review', 'review synthesis', 'n/a', 'Review of deep-learning EV SOC estimation pipelines, datasets, and architectures'),
    '10.64808/engineeringperspective.1999755': ('in-scope', 'primary', 'State estimation (SOC)', 'Deep learning', 'self-lab', 'not reported', 'no', 'AdSS-NARX-LSTM SOC tested across 5 dynamic drive cycles (US06, UDDS, LA92, HWFTa, HWFTb)'),
    '10.1016/j.ijft.2024.100897': ('in-scope', 'primary', 'Thermal management', 'Classical ML', 'simulation', 'simulation', 'no', 'CFD numerical simulation + ANN surrogate predicting step-like plenum air-cooled BTMS performance'),
    '10.3390/en17164132': ('in-scope', 'review', 'Thermal management', 'Review / perspective', 'review', 'review synthesis', 'n/a', 'Review of deep learning principles, frameworks, and challenges in EV BTMS'),
    '10.64289/iej.25.0309.2672263': ('in-scope', 'primary', 'Thermal management', 'Classical ML', 'self-lab', 'not reported', 'no', 'LR vs Decision Tree vs Random Forest LFP temperature prediction toward cloud safety analytics'),
}

rows_2b = []
for i, r in enumerate(SAMPLE, 1):
    d = r['doi']
    ev_p = EVID / f'{safe(d)}.json'
    ev = json.loads(ev_p.read_text()) if ev_p.exists() else {}
    ab = (ev.get('abstract') or r.get('abs') or '')
    has_ft = bool(ev.get('fulltext'))
    has_ab = len(ab) > 50
    access = 'full-text' if has_ft else ('abstract-only' if has_ab else 'title-only (paywalled)')
    if d in CODED_62:
        scope, kind, area, mg, data, valid, base, note = CODED_62[d]
    else:
        assert access == 'title-only (paywalled)', f"Un-coded evidence record: {d}"
        is_rev = bool(re.search(r'\b(review|survey|overview)\b', r['title'], re.I))
        scope = 'unverified-title-only'
        kind = 'review' if is_rev else 'primary'
        area = r['assigned_func']
        mg = 'Review / perspective' if is_rev else 'not reported (paywalled)'
        data = 'review' if is_rev else 'not reported'
        valid = 'review synthesis' if is_rev else 'not reported'
        base = 'n/a' if is_rev else 'not reported'
        note = 'Paywalled without abstract; coded not reported per Codebook v1.1'
    rows_2b.append({
        'idx': i, 'doi': d, 'title': r['title'], 'journal': r['journal'], 'year': r['year'],
        'databases': ';'.join(r['databases']), 'evidence_access': access,
        'scope_status': scope, 'kind': kind, 'area': area, 'method_group': mg,
        'data_source': data, 'validation': valid, 'classical_baseline_stated': base, 'note': note
    })

with (BASE / 'tier2b_coded.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows_2b[0].keys()))
    w.writeheader()
    w.writerows(rows_2b)

ev_bearing = [x for x in rows_2b if x['evidence_access'] != 'title-only (paywalled)']
in_scope_ev = [x for x in ev_bearing if x['scope_status'] == 'in-scope']
prim_ev = [x for x in in_scope_ev if x['kind'] == 'primary']
det_prim = [x for x in prim_ev if x['validation'] != 'not reported']

t2b_strong_all = sum(1 for x in prim_ev if x['validation'] in PROTO)
t2b_strong_det = sum(1 for x in det_prim if x['validation'] in PROTO)
t2b_weak_det = sum(1 for x in det_prim if x['validation'] in ('within-cell split', 'cross-validation'))
t2b_online = sum(1 for x in prim_ev if x['validation'] == 'online/real-vehicle')
t2b_real_veh = sum(1 for x in prim_ev if x['data_source'] == 'real-vehicle')
t2b_priv_lab = sum(1 for x in prim_ev if x['data_source'] in ('self-lab', 'EIS-lab'))
t2b_3bench = sum(1 for x in prim_ev if x['data_source'] in ('Severson-MATR', 'NASA', 'CALCE'))
t2b_base_yes = sum(1 for x in prim_ev if x['classical_baseline_stated'] == 'yes')

# Compare Tier 2b (determinable protocol) vs Tier 2a (adjudicated 86)
_, p_rep_strong = fisher_exact([[t2b_strong_det, len(det_prim)-t2b_strong_det], [tier2a_stats['strong_count'], len(prim)-tier2a_stats['strong_count']]])
_, p_rep_weak = fisher_exact([[t2b_weak_det, len(det_prim)-t2b_weak_det], [tier2a_stats['weak_count'], len(prim)-tier2a_stats['weak_count']]])
_, p_rep_online = fisher_exact([[t2b_online, len(prim_ev)-t2b_online], [tier2a_stats['online_count'], len(prim)-tier2a_stats['online_count']]])

tier2b_stats = {
    'sample_size': len(rows_2b),
    'evidence_bearing': len(ev_bearing),
    'paywalled_title_only': len(rows_2b) - len(ev_bearing),
    'in_scope_among_ev': len(in_scope_ev),
    'out_of_scope_boundary_among_ev': len(ev_bearing) - len(in_scope_ev),
    'mechanical_precision_pct': round(100 * len(in_scope_ev) / len(ev_bearing), 1),
    'in_scope_reviews_ev': sum(1 for x in in_scope_ev if x['kind'] == 'review'),
    'in_scope_primaries_ev': len(prim_ev),
    'protocol_determinable_primaries': len(det_prim),
    'protocol_not_reported_primaries': len(prim_ev) - len(det_prim),
    'valid_counts_in_scope_prim': dict(Counter(x['validation'] for x in prim_ev).most_common()),
    'data_counts_in_scope_prim': dict(Counter(x['data_source'] for x in prim_ev).most_common()),
    'strong_among_all_ev_prim': f'{t2b_strong_all}/{len(prim_ev)} ({100*t2b_strong_all/len(prim_ev):.1f}%)',
    'strong_among_det_prim': f'{t2b_strong_det}/{len(det_prim)} ({100*t2b_strong_det/len(det_prim):.1f}%)',
    'weak_among_ev_prim': f'{t2b_weak_det}/{len(prim_ev)} ({100*t2b_weak_det/len(prim_ev):.1f}%)',
    'weak_among_det_prim': f'{t2b_weak_det}/{len(det_prim)} ({100*t2b_weak_det/len(det_prim):.1f}%)',
    'online_among_ev_prim': f'{t2b_online}/{len(prim_ev)} ({100*t2b_online/len(prim_ev):.1f}%)',
    'real_veh_data_ev_prim': f'{t2b_real_veh}/{len(prim_ev)} ({100*t2b_real_veh/len(prim_ev):.1f}%)',
    'private_lab_ev_prim': f'{t2b_priv_lab}/{len(prim_ev)} ({100*t2b_priv_lab/len(prim_ev):.1f}%)',
    'three_bench_ev_prim': f'{t2b_3bench}/{len(prim_ev)} ({100*t2b_3bench/len(prim_ev):.1f}%)',
    'baseline_yes_ev_prim': f'{t2b_base_yes}/{len(prim_ev)} ({100*t2b_base_yes/len(prim_ev):.1f}%)',
    'fisher_vs_tier2a_strong_det_p': round(p_rep_strong, 3),
    'fisher_vs_tier2a_weak_det_p': round(p_rep_weak, 3),
    'fisher_vs_tier2a_online_p': round(p_rep_online, 3),
}
(BASE / 'tier2b_stats.json').write_text(json.dumps(tier2b_stats, indent=1))

print('=== TIER 2A ADJUDICATED ===')
print(json.dumps({k: v for k, v in tier2a_stats.items() if k not in ('method_group_by_year', 'area_by_year')}, indent=1))
print('=== TIER 2B REPLICATION ===')
print(json.dumps(tier2b_stats, indent=1))
