#!/usr/bin/env python3
"""Supplementary statistics for the thesis, dataset v33 (reproducible, fixed seed).

Complements scripts/33_stats_v33.py. That script computes medians, p-values and
the bootstrap interval for the Spearman coefficient. This script adds:

  Part A  "Table 7" of the thesis: test statistics (U, H, rho), p-values,
          Holm correction over the five release-cadence tests, effect sizes
          (rank-biserial r, epsilon squared, odds ratio) and 95 % intervals.
  Part B  the exploratory prediction model: Firth logistic regression with
          permutation tests, ridge logistic regression and random forest as
          sensitivity checks, a majority-class baseline, repeated stratified
          5x5 cross-validation, AUC with bootstrap interval, F1, confusion
          matrix and expected calibration error (ECE, 10 bins).

Input : out/design_systems_v33.csv (public file of release v33)
Output: out/stats_v33_supplement/ (CSV, JSON) and a text report on stdout.

Run from the repository root:
    python3 scripts/35_table7_exploratory_v33.py

The seed is fixed in advance (SEED = 42) and was not tuned. Every random
component draws from its own stream derived from that seed, so the order of
the parts does not change the numbers. Requirements: requirements-35.txt.
"""
import argparse
import json
import pathlib
import platform
import warnings

import numpy as np
import pandas as pd
import scipy
import sklearn
from scipy import stats
from scipy.stats import contingency
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold

warnings.filterwarnings('ignore')

SEED = 42
B_MAIN = 10000      # bootstrap resamples (medians, effect sizes, AUC)
B_RHO = 5000        # bootstrap resamples for Spearman rho (same as 33_stats_v33.py)
B_PERM = 9999       # permutations per predictor group
PERMISSIVE = {'MIT', 'Apache-2.0', 'ISC', 'BSD-3-Clause', 'CC0-1.0'}

ROOT = pathlib.Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument('--csv', default=str(ROOT / 'out' / 'design_systems_v33.csv'))
ap.add_argument('--out', default=str(ROOT / 'out' / 'stats_v33_supplement'))
args = ap.parse_args()
OUT = pathlib.Path(args.out)
OUT.mkdir(parents=True, exist_ok=True)


def stream(k):
    """Independent random stream number k, derived from the fixed seed."""
    return np.random.default_rng([SEED, k])


def pct(x):
    lo, hi = np.nanpercentile(np.asarray(x, float), [2.5, 97.5])
    return float(lo), float(hi)


def holm(pvals):
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * p[i])
        adj[i] = min(run, 1.0)
    return adj


def rank_biserial(a, b):
    """r = 2U/(n1*n2) - 1, U of the first group (negative: first group has smaller values)."""
    u = stats.mannwhitneyu(a, b, alternative='two-sided').statistic
    return 2 * u / (len(a) * len(b)) - 1


# ------------------------------------------------------------------ data
df = pd.read_csv(args.csv, dtype=str, keep_default_na=False)
num = lambda s: pd.to_numeric(s.replace('', np.nan), errors='coerce')
df['gap'] = num(df.release_gap_median_days)
df['nrel'] = num(df.release_count_used)
df['comp'] = num(df.component_count_package)
df['dl'] = num(df.npm_downloads_last_month)

POP = ((df.in_scope == 'yes') & (df.duplicate_of == '') & df.gap.notna()
       & df.npm_mapping_verified.isin(['manual_ok', 'manual_corrected'])
       & df.npm_mapping_evidence.isin(['repository_manifest', 'registry_repository']))
pop = df[POP].copy()
pop10 = pop[pop.nrel >= 10].copy()
assert set(pop10.slug) == set(df[df.eligible_release_cadence == 'yes'].slug), 'population mismatch'
assert len(df) == 345 and len(pop10) == 78, (len(df), len(pop10))

R = {'seed': SEED, 'bootstrap_main': B_MAIN, 'bootstrap_rho': B_RHO, 'permutations': B_PERM,
     'versions': {'python': platform.python_version(), 'numpy': np.__version__, 'pandas': pd.__version__,
                  'scipy': scipy.__version__, 'scikit-learn': sklearn.__version__},
     'n_records': len(df), 'n_cadence_subset': len(pop10)}
T7 = []

# ================================================================== PART A
# A1. median of the release gap, bootstrap interval
g = pop10.gap.values
rng = stream(1)
ci = pct([np.median(rng.choice(g, len(g))) for _ in range(B_MAIN)])
T7.append(dict(test='Bootstrap median, release gap (days)', n='78', statistic=f'median={np.median(g):.2f}',
               p='', p_holm='', effect='', ci95=f'{ci[0]:.2f} to {ci[1]:.2f}'))
R['median_gap'] = dict(n=len(g), median=float(np.median(g)), ci95=ci)

# A2-A3. Mann-Whitney: automation signal, changelog. Interval of r: bootstrap within groups (group sizes kept)
def mw_row(label, a, b, k):
    a = np.asarray(a, float); b = np.asarray(b, float)
    mw = stats.mannwhitneyu(a, b, alternative='two-sided')
    r = rank_biserial(a, b)
    rg = stream(k)
    ci_ = pct([rank_biserial(rg.choice(a, len(a)), rg.choice(b, len(b))) for _ in range(B_MAIN)])
    return dict(label=label, n1=len(a), n2=len(b), median1=float(np.median(a)), median2=float(np.median(b)),
                U=float(mw.statistic), p=float(mw.pvalue), r=float(r), ci95=ci_)

auto = mw_row('automation signal (signal / no signal)',
              pop10[pop10.release_automation_signal == 'signal_detected'].gap,
              pop10[pop10.release_automation_signal == 'no_signal_found'].gap, 2)
chlog = mw_row('changelog (found / not found)',
               pop10[pop10.docs_changelog == 'yes'].gap,
               pop10[pop10.docs_changelog == 'not_found'].gap, 3)

# A4. Kruskal-Wallis by organisation type; epsilon squared = H/(n-1); interval: bootstrap of rows
grp = lambda c: 'public sector' if c == 'public_sector' else 'company' if c == 'company' else 'other'
pop10['cg'] = pop10.category.map(grp)
gs = {k: v.gap.values for k, v in pop10.groupby('cg')}
kw = stats.kruskal(*gs.values())
n = len(pop10)
eps2 = kw.statistic / (n - 1)
lab = pop10.cg.values; gv = pop10.gap.values; rng = stream(4); be = []
for _ in range(B_MAIN):
    i = rng.integers(0, n, n)
    parts = [gv[i][lab[i] == u] for u in np.unique(lab[i])]
    if len(parts) < 2:
        continue
    try:
        be.append(stats.kruskal(*parts).statistic / (n - 1))
    except ValueError:
        continue
kwr = dict(groups={k: dict(n=len(v), median=float(np.median(v))) for k, v in gs.items()},
           H=float(kw.statistic), p=float(kw.pvalue), eps2=float(eps2), ci95=pct(be))

# A5-A6. Spearman: components vs gap (n = 29), downloads vs gap (n = 78); interval: bootstrap of pairs
def sp_row(label, x, y, k):
    x = np.asarray(x, float); y = np.asarray(y, float)
    rho, p = stats.spearmanr(x, y)
    rg = stream(k); bs = []
    for _ in range(B_RHO):
        i = rg.integers(0, len(x), len(x))
        bs.append(stats.spearmanr(x[i], y[i])[0])
    return dict(label=label, n=len(x), rho=float(rho), p=float(p), ci95=pct(bs))

ec = df[df.eligible_component_count == 'yes']
pairs = ec[['comp', 'gap', 'nrel']].dropna(subset=['comp', 'gap'])
sp_comp = sp_row('components vs release gap', pairs.comp, pairs.gap, 5)
pd_ = pop10[pop10.dl.notna()]
sp_dl = sp_row('downloads vs release gap', pd_.dl, pd_.gap, 6)
p10 = pairs[pairs.nrel >= 10]
rho10, pv10 = stats.spearmanr(p10.comp, p10.gap)

# A7. Holm over the five tests whose outcome is the release gap
names = ['automation', 'changelog', 'organisation type', 'components', 'downloads']
praw = [auto['p'], chlog['p'], kwr['p'], sp_comp['p'], sp_dl['p']]
padj = holm(praw)
padj10 = holm([auto['p'], chlog['p'], kwr['p'], pv10, sp_dl['p']])

# A8. Fisher exact test: confirmed licence by organisation type (public sector vs company)
ins = df[(df.in_scope == 'yes') & (df.duplicate_of == '')].assign(cg=lambda d: d.category.map(grp))
ins = ins[ins.cg != 'other']
tab = pd.crosstab(ins.cg, ins.license_status.eq('confirmed'))
t = np.array([[tab.loc['public sector', True], tab.loc['public sector', False]],
              [tab.loc['company', True], tab.loc['company', False]]])
fe = stats.fisher_exact(t)
orc = contingency.odds_ratio(t, kind='conditional')
oci = orc.confidence_interval(0.95)
fisher = dict(table=t.tolist(), n_public=int(t[0].sum()), n_company=int(t[1].sum()), p=float(fe[1]),
              or_sample=float(fe[0]), or_conditional=float(orc.statistic), ci95_exact=[float(oci.low), float(oci.high)])

f2 = lambda v: f'{v:.2f}'
T7 += [
    dict(test='Mann-Whitney, automation signal', n=f"{auto['n1']}/{auto['n2']}", statistic=f"U={auto['U']:g}",
         p=f"{auto['p']:.4f}", p_holm=f'{padj[0]:.3f}', effect=f"r={auto['r']:.4f}", ci95=f"{f2(auto['ci95'][0])} to {f2(auto['ci95'][1])}"),
    dict(test='Mann-Whitney, changelog', n=f"{chlog['n1']}/{chlog['n2']}", statistic=f"U={chlog['U']:g}",
         p=f"{chlog['p']:.4f}", p_holm=f'{padj[1]:.3f}', effect=f"r={chlog['r']:.4f}", ci95=f"{f2(chlog['ci95'][0])} to {f2(chlog['ci95'][1])}"),
    dict(test='Kruskal-Wallis, organisation type', n='/'.join(str(kwr['groups'][k]['n']) for k in ['public sector', 'company', 'other']),
         statistic=f"H={kwr['H']:.4f}", p=f"{kwr['p']:.4f}", p_holm=f'{padj[2]:.3f}', effect=f"eps2={kwr['eps2']:.4f}",
         ci95=f"{f2(kwr['ci95'][0])} to {f2(kwr['ci95'][1])}"),
    dict(test='Spearman, components vs gap', n=str(sp_comp['n']), statistic=f"rho={sp_comp['rho']:.4f}", p=f"{sp_comp['p']:.4f}",
         p_holm=f'{padj[3]:.3f}', effect='', ci95=f"{f2(sp_comp['ci95'][0])} to {f2(sp_comp['ci95'][1])}"),
    dict(test='Spearman, downloads vs gap', n=str(sp_dl['n']), statistic=f"rho={sp_dl['rho']:.4f}", p=f"{sp_dl['p']:.4f}",
         p_holm=f'{padj[4]:.3f}', effect='', ci95=f"{f2(sp_dl['ci95'][0])} to {f2(sp_dl['ci95'][1])}"),
    dict(test='Fisher exact, confirmed licence (public sector vs company)', n=f"{fisher['n_public']}/{fisher['n_company']}",
         statistic=f"OR={fisher['or_conditional']:.4f} (sample OR {fisher['or_sample']:.4f})", p=f"{fisher['p']:.4f}", p_holm='not in the family',
         effect='', ci95=f"{f2(fisher['ci95_exact'][0])} to {f2(fisher['ci95_exact'][1])} (exact, conditional)"),
    dict(test='Spearman, components vs gap, systems with >= 10 releases', n=str(len(p10)), statistic=f'rho={rho10:.4f}',
         p=f'{pv10:.4f}', p_holm=f'{padj10[3]:.3f}', effect='', ci95=''),
]
pd.DataFrame(T7).to_csv(OUT / 'table7_v33.csv', index=False)
R.update(automation=auto, changelog=chlog, kruskal=kwr, spearman_components=sp_comp, spearman_downloads=sp_dl,
         spearman_components_thr10=dict(n=len(p10), rho=float(rho10), p=float(pv10), p_holm=float(padj10[3])),
         holm=dict(zip(names, map(float, padj))), fisher=fisher)

# ================================================================== PART B
m = pop10.copy()
med = float(np.median(m.gap.values))
m['y'] = (m.gap > med).astype(int)
m['chg'] = (m.docs_changelog == 'yes').astype(int)
m['perm'] = m.license.isin(PERMISSIVE).astype(int)
org = lambda c: 'company' if c == 'company' else 'public' if c in ('public_sector', 'public_sector_local') else 'other'
m['org'] = m.category.map(org)
X = np.column_stack([m.chg, m.perm, (m.org == 'public').astype(int), (m.org == 'other').astype(int)]).astype(float)
y = m.y.values
desc = dict(n=len(m), median_gap=med, above=int(y.sum()), not_above=int((1 - y).sum()), changelog_found=int(m.chg.sum()),
            permissive_licence=int(m.perm.sum()), org=m.org.value_counts().to_dict())
R['model_descriptives'] = desc


def firth_fit(X, y, maxit=200, tol=1e-8):
    """Logistic regression with Firth's penalty (Firth, 1993). Returns coefficients and penalised log-likelihood."""
    Xd = np.column_stack([np.ones(len(X)), X])
    b = np.zeros(Xd.shape[1])
    for _ in range(maxit):
        p = 1 / (1 + np.exp(-Xd @ b)); W = p * (1 - p)
        inv = np.linalg.pinv(Xd.T @ (Xd * W[:, None]))
        Xw = Xd * np.sqrt(W)[:, None]
        h = np.einsum('ij,jk,ik->i', Xw, inv, Xw)
        step = inv @ (Xd.T @ (y - p + h * (0.5 - p)))
        mx = np.abs(step).max()
        if mx > 1:
            step = step / mx
        b = b + step
        if np.abs(step).max() < tol:
            break
    p = 1 / (1 + np.exp(-Xd @ b)); W = p * (1 - p)
    ll = np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)) + 0.5 * np.linalg.slogdet(Xd.T @ (Xd * W[:, None]))[1]
    return b, ll


class Firth:
    def fit(self, X, y):
        self.b, _ = firth_fit(X, y); return self
    def predict_proba(self, X):
        p = 1 / (1 + np.exp(-(np.column_stack([np.ones(len(X)), X]) @ self.b))); return np.column_stack([1 - p, p])


class Majority:
    """Baseline: predicts the share of class 1 in the training part for every case (class 1 when the share is >= 0.5)."""
    def fit(self, X, y):
        self.p = float(np.mean(y)); return self
    def predict_proba(self, X):
        p = np.full(len(X), self.p); return np.column_stack([1 - p, p])


def ece(y, p, bins=10):
    e = 0.0; edges = np.linspace(0, 1, bins + 1)
    for i in range(bins):
        msk = (p >= edges[i]) & (p <= edges[i + 1]) if i == 0 else (p > edges[i]) & (p <= edges[i + 1])
        if msk.sum():
            e += msk.mean() * abs(y[msk].mean() - p[msk].mean())
    return float(e)


MODELS = {
    'baseline (majority class)': lambda: Majority(),
    'Firth logistic regression': lambda: Firth(),
    'ridge logistic regression (C=1)': lambda: LogisticRegression(penalty='l2', C=1.0, max_iter=1000),
    'random forest (500 trees)': lambda: RandomForestClassifier(n_estimators=500, random_state=SEED, n_jobs=1),
}
cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=5, random_state=SEED)
splits = list(cv.split(X, y))
rows = []
for j, (name, mk) in enumerate(MODELS.items()):
    P = np.zeros((5, len(y))); f1s = []; aucs = []; cm = np.zeros((2, 2), int)
    for k, (tr, te) in enumerate(splits):
        pr = mk().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
        P[k // 5, te] = pr
        pred = (pr >= 0.5).astype(int)
        f1s.append(f1_score(y[te], pred, zero_division=0))
        aucs.append(roc_auc_score(y[te], pr))
        cm += confusion_matrix(y[te], pred, labels=[0, 1])
    pm = P.mean(0)                       # one out-of-fold probability per system (mean of 5 repeats)
    is_base = name.startswith('baseline')
    if is_base:                          # constant prediction inside each fold: AUC is 0.5 by definition
        auc, lo, hi = 0.5, float('nan'), float('nan')
    else:
        auc = float(roc_auc_score(y, pm)); rg = stream(10 + j); bs = []
        for _ in range(B_MAIN):
            i = rg.integers(0, len(y), len(y))
            if y[i].min() == y[i].max():
                continue
            bs.append(roc_auc_score(y[i], pm[i]))
        lo, hi = pct(bs)
    rows.append(dict(model=name, auc=auc, auc_ci95_lo=lo, auc_ci95_hi=hi, auc_mean_of_folds=float(np.mean(aucs)),
                     f1_mean_of_folds=float(np.mean(f1s)), ece_10_bins=ece(y, pm),
                     tn=int(cm[0, 0]), fp=int(cm[0, 1]), fn=int(cm[1, 0]), tp=int(cm[1, 1])))
res = pd.DataFrame(rows)
res.to_csv(OUT / 'exploratory_model_v33.csv', index=False)
R['model'] = rows

# Permutation tests of predictor groups in the Firth model (statistic: penalised likelihood ratio, full vs reduced)
GROUPS = {'changelog': [0], 'licence class': [1], 'organisation type': [2, 3]}
def plr(Xm, cols):
    _, lf = firth_fit(Xm, y)
    _, lr = firth_fit(Xm[:, [c for c in range(Xm.shape[1]) if c not in cols]], y)
    return 2 * (lf - lr)
b_full, _ = firth_fit(X, y)
prow = []
for j, (gname, cols) in enumerate(GROUPS.items()):
    obs = plr(X, cols); rg = stream(20 + j); cnt = 0
    for _ in range(B_PERM):
        Xp = X.copy(); Xp[:, cols] = X[rg.permutation(len(y))][:, cols]
        if plr(Xp, cols) >= obs - 1e-12:
            cnt += 1
    prow.append(dict(group=gname, plr=float(obs), p_permutation=(cnt + 1) / (B_PERM + 1),
                     p_asymptotic_chi2=float(stats.chi2.sf(obs, len(cols)))))
pd.DataFrame(prow).to_csv(OUT / 'exploratory_permutation_v33.csv', index=False)
R['permutation'] = prow
R['firth_coefficients'] = dict(zip(['intercept', 'changelog', 'permissive licence', 'public sector', 'other'], map(float, b_full)))
json.dump(R, open(OUT / 'results_v33_supplement.json', 'w'), ensure_ascii=False, indent=1)

# ------------------------------------------------------------------ report
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30); pd.set_option('display.max_colwidth', 80)
print('35_table7_exploratory_v33.py | seed', SEED, '| versions', R['versions'])
print('records', len(df), '| release-cadence subset n =', len(pop10))
print('\n== PART A: Table 7 ==')
print(pd.DataFrame(T7).to_string(index=False))
print('\nmedians: automation', auto['median1'], auto['median2'], '| changelog', chlog['median1'], chlog['median2'], '| organisation', kwr['groups'])
print('Fisher table [[public confirmed, public not], [company confirmed, company not]] =', fisher['table'])
print('\n== PART B: exploratory model ==')
print('descriptives:', desc)
print(res.round(4).to_string(index=False))
print('\nFirth coefficients:', {k: round(v, 3) for k, v in R['firth_coefficients'].items()})
print(pd.DataFrame(prow).round(4).to_string(index=False))
