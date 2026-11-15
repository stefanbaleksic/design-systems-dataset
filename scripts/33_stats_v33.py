#!/usr/bin/env python3
"""Statistics and figures for the thesis, dataset v33.

Reads out/design_systems_v33.csv and writes out/stats_v33/ (JSON, CSV, PNG).
Fixed seed, bootstrap with 10,000 resamples. Run from the repository root:
    python3 scripts/33_stats_v33.py
"""
import json
import pathlib

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, NullFormatter
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'out' / 'stats_v33'
FIG = OUT / 'figures'
FIG.mkdir(parents=True, exist_ok=True)
SEED, B = 20261115, 10000
rng = np.random.default_rng(SEED)

df = pd.read_csv(ROOT / 'out' / 'design_systems_v33.csv', dtype=str, keep_default_na=False)
num = lambda s: pd.to_numeric(s.replace('', np.nan), errors='coerce')
df['gap'] = num(df.release_gap_median_days)
df['nrel'] = num(df.release_count_used)
df['comp'] = num(df.component_count_package)
df['dl'] = num(df.npm_downloads_last_month)

# ---- Population for release cadence (explicit rule; v33 sensitivity file population is not reproducible)
POP = (
    (df.in_scope == 'yes') & (df.duplicate_of == '') & df.gap.notna()
    & df.npm_mapping_verified.isin(['manual_ok', 'manual_corrected'])
    & df.npm_mapping_evidence.isin(['repository_manifest', 'registry_repository'])
)
pop = df[POP].copy()
pop10 = pop[pop.nrel >= 10]
# Self-check: the population at threshold 10 is exactly the v33 cadence subset (eligible_release_cadence = yes)
assert set(pop10.slug) == set(df[df.eligible_release_cadence == 'yes'].slug), 'population mismatch'
assert len(pop10) == 78

def boot_ci(x, fn=np.median):
    x = np.asarray(x, float)
    bs = np.array([fn(rng.choice(x, len(x))) for _ in range(B)])
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))

def holm(pvals):
    p = np.asarray(pvals, float); order = np.argsort(p); m = len(p)
    adj = np.empty(m); run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * p[i]); adj[i] = min(run, 1.0)
    return adj.tolist()

R = {'seed': SEED, 'bootstrap_resamples': B}

# ---- 1. Headline cadence (n = 78)
g = pop10.gap.values
R['cadence'] = dict(
    n=len(g), median=float(np.median(g)), ci95=boot_ci(g),
    q25=float(np.percentile(g, 25)), q75=float(np.percentile(g, 75)),
    min=float(g.min()), max=float(g.max()), skew=float(pd.Series(g).skew()),
)
R['case_studies'] = {}
for slug in ['gov-uk-design-system', 'carbon-design-system']:
    row = pop10[pop10.slug == slug].iloc[0]
    R['case_studies'][slug] = dict(gap=float(row.gap), n_releases=int(row.nrel),
                                   pct_rank_share_slower=float((g > row.gap).mean()),
                                   slower_count=int((g > row.gap).sum()))

# ---- 2. Threshold sensitivity over the same population (CI from bootstrap)
sens = []
for th in [5, 10, 20]:
    p_ = pop[pop.nrel >= th]
    sens.append(dict(threshold=th, n=len(p_), median=float(p_.gap.median()),
                     ci95_lo=boot_ci(p_.gap.values)[0], ci95_hi=boot_ci(p_.gap.values)[1]))
    sens[-1]['slugs'] = ';'.join(sorted(p_.slug))
R['sensitivity'] = [{k: v for k, v in s_.items() if k != 'slugs'} for s_ in sens]
pd.DataFrame([{'threshold': s_['threshold'], 'slug': sl} for s_ in sens for sl in s_['slugs'].split(';')]).to_csv(
    OUT / 'release_threshold_population_v33.csv', index=False)
pd.DataFrame([{k: v for k, v in s_.items() if k != 'slugs'} for s_ in sens]).to_csv(
    OUT / 'release_threshold_sensitivity_v33.csv', index=False)

# ---- 3. Automation signal: Mann-Whitney per threshold (same population)
auto = []
for th in [5, 10, 20]:
    p_ = pop[pop.nrel >= th]
    s_ = p_[p_.release_automation_signal == 'signal_detected'].gap
    n_ = p_[p_.release_automation_signal == 'no_signal_found'].gap
    mw = stats.mannwhitneyu(s_, n_, alternative='two-sided')
    auto.append(dict(threshold=th, n_signal=len(s_), n_no_signal=len(n_),
                     median_signal=float(s_.median()), median_no_signal=float(n_.median()),
                     p=float(mw.pvalue)))
R['automation'] = auto
pd.DataFrame(auto).to_csv(OUT / 'automation_by_threshold_v33.csv', index=False)

# ---- 4. Components vs cadence (pairs), Spearman with bootstrap CI
ec = df[df.eligible_component_count == 'yes']
pairs = ec[['comp', 'gap']].dropna()
rho, p_rho = stats.spearmanr(pairs.comp, pairs.gap)
bs = []
for _ in range(5000):
    i = rng.integers(0, len(pairs), len(pairs))
    bs.append(stats.spearmanr(pairs.comp.values[i], pairs.gap.values[i])[0])
R['spearman_comp_gap'] = dict(rho=float(rho), p=float(p_rho), n=len(pairs),
                              ci95=[float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))])
R['components'] = dict(n=len(ec), median=float(ec.comp.median()), ci95=boot_ci(ec.comp.values),
                       q25=float(ec.comp.quantile(.25)), q75=float(ec.comp.quantile(.75)))

# ---- 5. Category groups: Kruskal-Wallis (cadence), Fisher (licence confirmed)
grp = lambda c: 'javni sektor' if c == 'public_sector' else 'kompanija' if c == 'company' else 'ostalo'
pop10 = pop10.assign(cg=pop10.category.map(grp))
gs = {k: v.gap.values for k, v in pop10.groupby('cg')}
R['kruskal_cadence'] = dict(p=float(stats.kruskal(*gs.values()).pvalue),
                            groups={k: dict(n=len(v), median=float(np.median(v))) for k, v in gs.items()})
ins = df[(df.in_scope == 'yes') & (df.duplicate_of == '')].assign(cg=lambda d: d.category.map(grp))
ins = ins[ins.cg != 'ostalo']
tab = pd.crosstab(ins.cg, ins.license_status.eq('confirmed'))
R['fisher_licence'] = dict(p=float(stats.fisher_exact(tab.values)[1]), table=tab.to_dict())

# ---- 6. Extension: documentation signals (core only, avoids tier confound), changelog/storybook vs cadence
core = df[df.verification_tier == 'core']
docs_cols = ['docs_changelog', 'docs_storybook', 'docs_component_docs', 'docs_accessibility', 'docs_figma_link']
NEG = lambda col: 'not_found' if col == 'docs_changelog' else 'no'  # changelog negative is 'not_found'
R['docs_core'] = {c: dict(yes=int((core[c] == 'yes').sum()), no=int((core[c] == NEG(c)).sum()),
                          not_checked=int((core[c] == 'not_checked').sum()), n=len(core)) for c in docs_cols}
mw_docs = []
for c in ['docs_changelog']:  # only changelog has a negative value in the cadence subset; others are not_checked
    a = pop10[pop10[c] == 'yes'].gap; b = pop10[pop10[c] == NEG(c)].gap
    if len(a) > 1 and len(b) > 1:  # Mann-Whitney on changelog presence within the cadence subset
        mw_docs.append(dict(signal=c, n_yes=len(a), n_no=len(b), median_yes=float(a.median()),
                            median_no=float(b.median()), p=float(stats.mannwhitneyu(a, b).pvalue)))
for m_, adj in zip(mw_docs, holm([m_['p'] for m_ in mw_docs])):
    m_['p_holm'] = adj
R['docs_vs_cadence'] = mw_docs

# ---- 7. Extension: downloads (skewed) and cadence
d_ = df[df.dl.notna()].dl
R['downloads'] = dict(n=int(len(d_)), median=float(d_.median()), q25=float(d_.quantile(.25)),
                      q75=float(d_.quantile(.75)), skew=float(d_.skew()))
pd_ = pop10[pop10.dl.notna()]
rho_dl, p_dl = stats.spearmanr(pd_.dl, pd_.gap)
R['spearman_downloads_gap'] = dict(rho=float(rho_dl), p=float(p_dl), n=len(pd_))

# ---- 8. Extension: age (first publish year), release status, reachability
years = pd.to_datetime(df.npm_first_publish.replace('', np.nan), errors='coerce').dt.year.dropna().astype(int)
R['first_publish_years'] = {str(k): int(v) for k, v in years.value_counts().sort_index().items()}
R['release_status'] = df.assign(cg=df.category.map(grp))[df.in_scope == 'yes'].groupby(['cg', 'release_status']).size().unstack(fill_value=0).to_dict()
R['reachability_by_tier'] = pd.crosstab(df.verification_tier, df.reachability).to_dict()

json.dump(R, open(OUT / 'stats_v33.json', 'w'), ensure_ascii=False, indent=1, default=float)

# ---- Figures
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#6a665d', 'axes.labelcolor': '#1b1a17',
                     'xtick.color': '#6a665d', 'ytick.color': '#6a665d'})
INK, MUTED, ACC, WARN, GREY, LIGHT = '#1b1a17', '#6a665d', '#17605b', '#b5651d', '#b8b2a4', '#e3f0ee'
def c(x): return f"{x:,.1f}".replace(',', 'X').replace('.', ',').replace('X', '.')
def save(fig, name): fig.savefig(FIG / name, dpi=200, bbox_inches='tight', facecolor='white'); plt.close(fig)

# Figure: sample flow
fig, ax = plt.subplots(figsize=(7.2, 5.4)); ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis('off')
from matplotlib.patches import FancyBboxPatch
def box(x, y, w, h, t, fc='white', bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.12', fc=fc, ec=ACC, lw=1.2))
    ax.text(x + w / 2, y + h / 2, t, ha='center', va='center', fontsize=9.5, color=INK, fontweight='bold' if bold else 'normal')
def arr(x1, y1, x2, y2): ax.annotate('', xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle='-|>', color=MUTED, lw=1))
n_all = len(df); n_scope = int((df.in_scope == 'yes').sum()); n_prim = int(((df.in_scope == 'yes') & (df.duplicate_of == '')).sum())
box(2.5, 8.6, 5, 1.0, f'Svi zapisi u datasetu v33\nn = {n_all}', bold=True); arr(5, 8.6, 5, 7.8)
box(2.5, 6.9, 5, 0.9, f'U obuhvatu istraživanja\nn = {n_scope}'); ax.text(8.0, 7.35, f'isključeno: {n_all - n_scope} izvan obuhvata', fontsize=8.5, color=MUTED, va='center'); arr(5, 6.9, 5, 6.1)
box(2.5, 5.3, 5, 0.8, f'Bez dupliranih unosa\nn = {n_prim}', bold=True); ax.text(8.0, 5.7, f'isključeno: {n_scope - n_prim} duplikata', fontsize=8.5, color=MUTED, va='center'); arr(5, 5.3, 5, 4.5)
box(0.3, 3.1, 4.2, 1.3, f'Verifikovano jezgro\nn = {int((df.verification_tier == "core").sum())}'); box(5.5, 3.1, 4.2, 1.3, 'Podskup za ritam izdanja\n(populacija iz odeljka 1.3.3)')
arr(5, 4.5, 2.4, 4.4); arr(5, 4.5, 7.6, 4.4)
box(0.3, 0.4, 4.2, 1.5, f'Ritam izdanja\nn = {len(pop10)}\n(najmanje 10 stabilnih izdanja)', fc=LIGHT)
box(5.5, 0.4, 4.2, 1.5, f'Broj komponenti (ručno)\nn = {len(ec)}\n(porodice u paketu)', fc=LIGHT)
arr(2.4, 3.1, 2.4, 1.9); arr(7.6, 3.1, 7.6, 1.9)
save(fig, 'F01_tok_izbora.png')

# Figure: cadence strip
fig, ax = plt.subplots(figsize=(7.2, 3.9))
y = rng.uniform(-0.18, 0.18, len(pop10)); gv = pop10.slug.eq('gov-uk-design-system').values; ca = pop10.slug.eq('carbon-design-system').values
ax.axvspan(R['cadence']['q25'], R['cadence']['q75'], color=LIGHT, zorder=0, label=f"IQR ({c(R['cadence']['q25'])}–{c(R['cadence']['q75'])} dana)")
ax.scatter(pop10.gap[~(gv | ca)], y[~(gv | ca)], s=22, color=GREY, edgecolor=MUTED, lw=0.4, zorder=2, label=f"Ostali sistemi (n = {len(pop10) - 2})")
ax.scatter(pop10.gap[gv], y[gv], s=60, color=ACC, zorder=3, label='GOV.UK')
ax.scatter(pop10.gap[ca], y[ca], s=60, color=WARN, zorder=3, label='IBM Carbon')
ax.axvline(R['cadence']['median'], color=INK, lw=1.2, ls='--', zorder=1)
lo, hi = R['cadence']['ci95']
ax.text(R['cadence']['median'] * 1.03, 0.62, f"medijana {c(R['cadence']['median'])} dana, 95% CI {c(lo)}–{c(hi)}", fontsize=8.5, color=INK, va='center')
ax.set_xscale('log'); ax.set_xticks([0.5, 1, 2, 5, 10, 20, 50]); ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: c(v))); ax.xaxis.set_minor_formatter(NullFormatter())
ax.set_yticks([]); ax.set_ylim(-0.4, 0.8); ax.set_xlabel('Medijana razmaka između stabilnih izdanja (dana, log skala)')
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.2), fontsize=8, frameon=False, ncol=2)
save(fig, 'F02_ritam_izdanja.png')

# Figure: automation boxplot (threshold 10)
a10 = pop10
fig, ax = plt.subplots(figsize=(6.4, 3.9))
s_ = a10[a10.release_automation_signal == 'signal_detected'].gap.values; n_ = a10[a10.release_automation_signal == 'no_signal_found'].gap.values
bp = ax.boxplot([s_, n_], widths=0.45, showfliers=False, patch_artist=True, medianprops=dict(color=INK, lw=1.4))
for p_, col in zip(bp['boxes'], [LIGHT, '#f1ece0']): p_.set_facecolor(col); p_.set_edgecolor(MUTED)
for i, v in enumerate([s_, n_], 1): ax.scatter(np.full(len(v), i) + rng.uniform(-0.12, 0.12, len(v)), v, s=16, color=MUTED, alpha=0.6, zorder=3)
ax.set_yscale('log'); ax.set_yticks([1, 2, 5, 10, 20, 50]); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: c(v))); ax.yaxis.set_minor_formatter(NullFormatter())
ax.set_xticks([1, 2]); ax.set_xticklabels([f"Signal automatizacije\nn = {len(s_)} (medijana {c(np.median(s_))})", f"Bez signala\nn = {len(n_)} (medijana {c(np.median(n_))})"])
ax.set_ylabel('Medijana razmaka (dana, log)'); ax.set_ylim(0.5, 80)
p10 = [a for a in auto if a['threshold'] == 10][0]['p']
ax.text(0.02, 0.98, f"Prag: najmanje 10 stabilnih izdanja.\nRazlika nije značajna (p = {str(round(p10, 2)).replace('.', ',')}).", transform=ax.transAxes, ha='left', va='top', fontsize=8, color=MUTED)
save(fig, 'F03_automatizacija.png')

# Figure: sensitivity with bootstrap intervals
fig, ax = plt.subplots(figsize=(6.2, 3.4))
th = [s_['threshold'] for s_ in R['sensitivity']]; med = [s_['median'] for s_ in R['sensitivity']]
lo_ = [s_['ci95_lo'] for s_ in R['sensitivity']]; hi_ = [s_['ci95_hi'] for s_ in R['sensitivity']]
ns = [s_['n'] for s_ in R['sensitivity']]
ax.errorbar(th, med, yerr=[np.array(med) - np.array(lo_), np.array(hi_) - np.array(med)], fmt='o-', color=ACC, capsize=4, lw=1.4)
for t_, m_, n__ in zip(th, med, ns): ax.annotate(f"{c(m_)} dana\n(n = {n__})", (t_, m_), xytext=(10, 6), textcoords='offset points', fontsize=8.5)
ax.set_xticks(th); ax.set_xlabel('Najmanji broj stabilnih izdanja za uključivanje'); ax.set_ylabel('Medijana (dana)')
ax.set_xlim(2, 26); ax.set_ylim(4, 14)
ax.text(0.99, 0.02, 'Bootstrap 95% CI, populacija iz odeljka 1.3.3.', transform=ax.transAxes, ha='right', fontsize=7.5, color=MUTED)
save(fig, 'F04_osetljivost.png')

# Figure: components vs cadence
fig, ax = plt.subplots(figsize=(6.2, 3.8))
bb = pairs.join(ec[['slug']])
ax.scatter(bb.comp, bb.gap, s=30, color=GREY, edgecolor=MUTED, lw=0.4)
for s2, col, lab in [('gov-uk-design-system', ACC, 'GOV.UK'), ('carbon-design-system', WARN, 'Carbon')]:
    q = bb[bb.slug == s2]
    if len(q): ax.scatter(q.comp, q.gap, s=60, color=col, zorder=3); ax.annotate(lab, (q.comp.iloc[0], q.gap.iloc[0]), xytext=(6, 4), textcoords='offset points', fontsize=8.5)
ax.set_yscale('log'); ax.set_yticks([1, 2, 5, 10, 20, 50]); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: c(v))); ax.yaxis.set_minor_formatter(NullFormatter())
ax.set_xlabel('Broj komponenti (ručno brojano)'); ax.set_ylabel('Medijana razmaka (dana, log)')
sp = R['spearman_comp_gap']
ax.text(0.98, 0.97, f"Spearman ρ = {str(round(sp['rho'], 2)).replace('.', ',')}\nn = {sp['n']}, 95% CI {str(round(sp['ci95'][0], 2)).replace('.', ',')} do {str(round(sp['ci95'][1], 2)).replace('.', ',')}\np = {str(round(sp['p'], 2)).replace('.', ',')}", transform=ax.transAxes, ha='right', va='top', fontsize=8.5, color=INK)
save(fig, 'F05_komponente_ritam.png')

# Figure: components ranked
fig, ax = plt.subplots(figsize=(7.2, 4.2))
e = ec.assign(comp=ec.comp).sort_values('comp').reset_index(drop=True)
cols = [ACC if s2 == 'gov-uk-design-system' else WARN if s2 == 'carbon-design-system' else GREY for s2 in e.slug]
ax.scatter(range(len(e)), e.comp, c=cols, s=28, edgecolor=MUTED, lw=0.3, zorder=3)
ax.axhline(R['components']['median'], color=INK, lw=1, ls='--')
ax.text(len(e) - 1, R['components']['median'] - 7, f"medijana {c(R['components']['median'])}", fontsize=8.5, color=INK, ha='right')
for s2, lab, dx, dy in [('gov-uk-design-system', 'GOV.UK (39)', -10, -22), ('carbon-design-system', 'Carbon (51)', -6, 12)]:
    q = e.index[e.slug == s2]
    if len(q): i = q[0]; ax.annotate(lab, (i, e.comp[i]), xytext=(i + dx, e.comp[i] + dy), fontsize=8.5, color=INK, arrowprops=dict(arrowstyle='-', color=MUTED, lw=0.6))
ax.set_xlabel(f"Sistemi, poredani po broju komponenti (n = {len(e)})"); ax.set_ylabel('Broj komponenti (ručno brojano, paket)'); ax.set_xticks([])
save(fig, 'F06_komponente.png')

# Figure: licence by category
order = ['confirmed', 'conflict', 'no_public_code', 'no_license_file', 'unclassified']
labels = {'confirmed': 'potvrđena', 'conflict': 'sukob', 'no_public_code': 'nema javni kod', 'no_license_file': 'nema fajl licence', 'unclassified': 'nije klasifikovana'}
cols2 = {'confirmed': ACC, 'conflict': WARN, 'no_public_code': '#d9d4c7', 'no_license_file': '#9c9686', 'unclassified': '#6a665d'}
d2 = df[(df.in_scope == 'yes') & (df.duplicate_of == '')].assign(g=lambda d: d.category.map(grp))
tab2 = pd.crosstab(d2.g, d2.license_status).reindex(columns=order, fill_value=0).reindex(['javni sektor', 'kompanija', 'ostalo'])
fig, ax = plt.subplots(figsize=(7, 3.4)); left = np.zeros(len(tab2))
for col in order:
    ax.barh(tab2.index, tab2[col], left=left, color=cols2[col], label=labels[col], height=0.55)
    for i, (v, l) in enumerate(zip(tab2[col], left)):
        if v >= 5: ax.text(l + v / 2, i, str(v), ha='center', va='center', fontsize=8, color='white' if col in ('confirmed', 'unclassified', 'conflict') else INK)
    left += tab2[col].values
ax.set_xlabel(f"Broj zapisa u obuhvatu (bez duplikata, n = {int(tab2.values.sum())})"); ax.invert_yaxis()
ax.legend(fontsize=7.5, frameon=False, ncol=3, loc='upper center', bbox_to_anchor=(0.45, -0.28))
save(fig, 'F07_licence.png')

# Extension figures
fig, ax = plt.subplots(figsize=(7, 3.6))
labels_d = {'docs_changelog': 'Changelog', 'docs_storybook': 'Storybook', 'docs_component_docs': 'Dokumentacija komponenti', 'docs_accessibility': 'Pristupačnost', 'docs_figma_link': 'Figma veza'}
yes = [R['docs_core'][k]['yes'] for k in docs_cols]; no = [R['docs_core'][k]['no'] for k in docs_cols]; nc = [R['docs_core'][k]['not_checked'] for k in docs_cols]
yy = np.arange(len(docs_cols))
ax.barh(yy, yes, color=ACC, label='da (dokaz pronađen)', height=0.55)
ax.barh(yy, no, left=yes, color='#d9d4c7', label='ne (pregledano, nije pronađeno)', height=0.55)
ax.barh(yy, nc, left=np.array(yes) + np.array(no), color='white', edgecolor=GREY, hatch='///', label='nije provereno', height=0.55)
for i in range(len(docs_cols)):
    ax.text(yes[i] / 2, i, str(yes[i]), ha='center', va='center', color='white', fontsize=8)
ax.set_yticks(yy); ax.set_yticklabels([labels_d[k] for k in docs_cols]); ax.invert_yaxis()
ax.set_xlabel(f"Broj sistema iz jezgra (n = {R['docs_core'][docs_cols[0]]['n']})")
ax.legend(fontsize=7.5, frameon=False, ncol=3, loc='upper center', bbox_to_anchor=(0.4, -0.2))
save(fig, 'F08_dokumentacija_jezgro.png')

fig, ax = plt.subplots(figsize=(6.4, 3.4))
lg = np.log10(d_.values)
ax.hist(lg, bins=20, color=GREY, edgecolor=MUTED, lw=0.4)
ax.axvline(np.log10(R['downloads']['median']), color=ACC, lw=1.4, ls='--')
ticks = [10, 100, 1000, 10000, 100000, 1000000, 10000000]
ax.set_xticks(np.log10(ticks)); ax.set_xticklabels(['10', '100', '1 hilj.', '10 hilj.', '100 hilj.', '1 mil.', '10 mil.'], fontsize=8)
ax.set_xlabel(f"Preuzimanja u poslednjih 30 dana, log skala (n = {len(d_)})"); ax.set_ylabel('Broj sistema')
ax.text(0.98, 0.95, f"medijana {c(R['downloads']['median'] / 1000).replace(',0', '')} hilj.\nasimetrija {c(R['downloads']['skew'])}", transform=ax.transAxes, ha='right', va='top', fontsize=8.5, color=INK)
save(fig, 'F09_preuzimanja.png')

fig, ax = plt.subplots(figsize=(6.6, 3.4))
yrs = R['first_publish_years']
xs = sorted(int(k) for k in yrs); ys = [yrs[str(k)] for k in xs]
ax.bar(xs, ys, color=GREY, edgecolor=MUTED, lw=0.4)
ax.set_xlabel('Godina prvog objavljivanja paketa u npm registru'); ax.set_ylabel('Broj sistema')
ax.text(0.02, 0.95, f"n = {sum(ys)} sistema sa podatkom", transform=ax.transAxes, fontsize=8.5, color=MUTED, va='top')
save(fig, 'F10_starost_paketa.png')

fig, ax = plt.subplots(figsize=(7, 3.2))
rs = pd.DataFrame(R['release_status']).T  # index = group
cats = ['javni sektor', 'kompanija', 'ostalo']
rs = pd.DataFrame(R['release_status']).reindex(cats).fillna(0)
statuses = [c_ for c_ in ['active', 'stale', 'unknown'] if c_ in rs.columns]
colmap = {'active': ACC, 'stale': WARN, 'unknown': '#d9d4c7'}
left = np.zeros(len(rs))
for st in statuses:
    ax.barh(rs.index, rs[st], left=left, color=colmap[st], label={'active': 'aktivan (izdanje u 12 meseci)', 'stale': 'zastareo (preko 12 meseci)', 'unknown': 'nepoznato'}[st], height=0.55)
    left += rs[st].values
ax.set_xlabel('Broj zapisa u obuhvatu'); ax.invert_yaxis()
ax.legend(fontsize=7.5, frameon=False, ncol=3, loc='upper center', bbox_to_anchor=(0.45, -0.28))
save(fig, 'F11_status_izdanja.png')

json.dump(R, open(OUT / 'stats_v33.json', 'w'), ensure_ascii=False, indent=1, default=float)
print(json.dumps({k: R[k] for k in ['cadence', 'sensitivity', 'automation', 'spearman_comp_gap', 'kruskal_cadence', 'fisher_licence', 'docs_vs_cadence', 'spearman_downloads_gap']}, ensure_ascii=False, indent=1, default=float))
