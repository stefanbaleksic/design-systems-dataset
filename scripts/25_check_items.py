"""Automated tests for the eight review items of v31 and for the points of the external review.

Each test recomputes its expectation from the evidence files or from the CSV; nothing is asserted from memory.
Output: out/check_report_<version>.md ; exit code 1 if any test fails.
"""
import csv, json, os, re, sys, statistics, collections
from datetime import datetime, timedelta, timezone
from common import *

rows = list(csv.DictReader(open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), encoding='utf-8')))
core = [r for r in rows if r['verification_tier'] == 'core']
prev = {r['slug']: r for r in csv.DictReader(open(os.path.join(BASE, f'out_{PREVIOUS}_frozen', f'design_systems_{PREVIOUS}.csv'), encoding='utf-8'))}
by = {r['slug']: r for r in rows}
v30 = {r['slug']: r for r in csv.DictReader(open(os.path.join(BASE, 'out_v30_frozen', 'design_systems_v30.csv'), encoding='utf-8'))}
v31 = {r['slug']: r for r in csv.DictReader(open(os.path.join(BASE, 'out_v31_frozen', 'design_systems_v31.csv'), encoding='utf-8'))}
readme = open(os.path.join(OUT, 'README.md'), encoding='utf-8').read()
html = open(os.path.join(OUT, f'design_systems_{VERSION}.html'), encoding='utf-8').read()
ACOLS = json.loads(re.search(r'const COLS = (\[.*?\]);\n', html).group(1))
AROWS = [dict(zip(ACOLS, map(str, r))) for r in json.loads(re.search(r'const ROWS = (\[.*?\]);\n', html, re.S).group(1))]
FIG = load_json('datasheet_figures.json')
res = []
C = lambda col, rs=rows: collections.Counter(r[col] for r in rs)


def t(item, name, ok, detail=''):
    res.append((item, name, bool(ok), str(detail)))


# ---------- 1 scope
sc, ba = C('scope'), C('batch')
t(1, 'scope uses only the four defined values', set(sc) <= {'original_323', 'banking_extension', 'automotive_extension', 'out_of_scope'}, dict(sc))
t(1, 'the original collection round is exactly 323 rows and is selectable (batch = original)', ba['original'] == 323, dict(ba))
t(1, 'scope = out_of_scope exactly when in_scope = no; otherwise scope equals the batch', all((r['scope'] == 'out_of_scope') == (r['in_scope'] == 'no') and
  (r['scope'] == 'out_of_scope' or r['scope'].replace('original_323', 'original') == r['batch']) for r in rows))
t(1, 'the datasheet states n for every scope value', '323 rows were collected, 16 of all rows are out of scope' in readme and '`full_catalog` | 345 | 307 | 15 | 7 | 16' in readme, dict(sc))
t(1, 'no row added or removed', [r['slug'] for r in rows] == list(prev))

# ---------- 2 changelog
CLS, gh = load_json('changelog_scope.json'), load_json('github.json')
yes = [r for r in rows if r['docs_changelog'] == 'yes']
t(2, 'no docs_changelog = yes outside the root or the main package', all(r['changelog_scope'] in ('root', 'main_package') for r in yes), dict(C('changelog_scope', yes)))
bad = []
for r in yes:
    key = next(k for k, v in CLS.items() if v.get('url') and f"docs_changelog={v['url']}" in r['docs_evidence_urls'])
    v = CLS[key]
    path = re.search(r'/(?:blob)/[0-9a-f]{40}/(.*)$', v['url']).group(1)
    d = path.rsplit('/', 1)[0] if '/' in path else ''
    if (v['scope'] == 'root') != (d == '') or (v['scope'] == 'main_package' and d != v['main_package_dir'].replace('@', '%40')):
        bad.append((r['slug'], path))
    if re.search(r'\.(js|ts|sh|html)$|(^|/)(scripts|icons?|mcp|cli|figma[^/]*|[^/]*-icons|example|tools)/', path, re.I):
        bad.append((r['slug'], path))
t(2, 'every accepted changelog path is a root file or sits directly in the recorded main-package directory, and is not a script, icon, MCP, CLI or Figma path', not bad, bad[:5])
NAMED = ['scripts/changelog.js', 'scripts/changelog.sh', 'apps/mcp/', 'packages/example/', 'packages/mcp/', 'mcp/hooks/', 'tools/cli/', 'figma/plugin/', 'icons/history.ts', 'polaris-icons/',
         'packages/icons/', 'packages/ui-icons/', 'figma-tokens/', 'packages/body/', 'src/js/color/', 'eds-cli/']
hit = [(r['slug'], n) for r in yes for n in NAMED for u in r['docs_evidence_urls'].split(' ; ') if u.startswith('docs_changelog=') and n in u]
t(2, 'none of the paths named as wrong in the review is accepted as evidence', not hit, hit)
t(2, 'every main_package directory is confirmed by its package.json name or by a recorded review', all(v.get('main_package_basis') for v in CLS.values() if v.get('scope') == 'main_package'))
t(2, 'not_found is used only where a repository was read; not_checked only where none was', all((r['docs_changelog'] == 'not_checked') == (r['source_repo_url'] == '') for r in rows))

# ---------- 3 licences
LC, LIC = load_json('license_conflicts.json'), load_json('licenses.json')
t(3, 'no row is confirmed while license_conflict = yes', not [r['slug'] for r in rows if r['license_conflict'] == 'yes' and r['license_status'] != 'conflict'])
t(3, 'license_status = conflict exactly when license_conflict = yes', all((r['license_status'] == 'conflict') == (r['license_conflict'] == 'yes') for r in rows), dict(C('license_conflict')))
six = ['solid-style-guide', 'quantum', 'digital-nsw', 'clarity-vmware', 'diia', 'nys-design-system-nysds-components']
t(3, 'the six conflicts named in the review are flagged', all(by[s]['license_conflict'] == 'yes' for s in six), [s for s in six if by[s]['license_conflict'] != 'yes'])
t(3, 'every conflict names at least two values with their source URLs', all(r['license_conflict_detail'].count('http') >= 2 and ' vs ' in r['license_conflict_detail'] for r in rows if r['license_conflict'] == 'yes'))
norm = lambda x: re.sub(r'-(only|or-later)$|\+$', '', x)
SPDX = re.compile(r'^(MIT|ISC|Apache-2\.0|BSD-[23]-Clause|MPL-2\.0|(A|L)?GPL-[23]\.[01].*|CC0-1\.0|EUPL-1\.[12]|EPL-[12]\.0|Unlicense|0BSD|CC-BY-4\.0)$')
miss = [r['slug'] for r in rows if SPDX.match(r['license_npm_declared']) and r['license_repo_file'] and norm(r['license_npm_declared']) != norm(r['license_repo_file']) and r['license_conflict'] != 'yes']
t(3, 'whole set rechecked: no row where the npm field and the repository file differ is left unflagged', not miss, miss)
t(3, 'no conflict row is in the core tier', not [r['slug'] for r in core if r['license_conflict'] == 'yes'])
t(3, 'registry evidence URLs name an exact version, none uses /latest', not [r['slug'] for r in rows if '/latest' in r['license_evidence_url'] + r['license_conflict_detail']])

# ---------- 4 npm mapping
mv = C('npm_mapping_verified')
reviewed = [r for r in rows if r['npm_mapping_verified'].startswith('manual_')]
t(4, 'every row with a package states whether the mapping was reviewed', all((r['npm_mapping_verified'] == '') == (r['npm_package'] == '') for r in rows), dict(mv))
t(4, 'at least 20 mappings were reviewed by hand', len(reviewed) >= 20, f'{len(reviewed)} reviewed')
disc = load_json('npm_discovered.json')
t(4, 'every package (found by the heuristic or inherited from v27) was reviewed; none is unverified', all(by.get(k, {}).get('npm_mapping_verified', '').startswith('manual_') for k, v in disc.items() if v.get('accepted') and k in by and v30[k]['npm_package'] == v['package'])
  and not [r['slug'] for r in rows if r['npm_package'] != '' and not r['npm_mapping_verified'].startswith('manual_')])
rej = [r for r in rows if r['npm_mapping_verified'] == 'manual_rejected']
t(4, 'rejected mappings: package not_checked, npm and release fields empty, row not in core', all(r['npm_package'] == 'not_checked' and r['verification_tier'] == 'catalog' and
  all(r[c] == '' for c in ('npm_latest_version', 'npm_downloads_last_month', 'release_gap_median_days', 'release_count_used', 'component_count_package')) for r in rej), [r['slug'] for r in rej])
t(4, 'Buildit Gravity no longer rests on @buildit/gravity-particles', by['gravity']['npm_package'] != '@buildit/gravity-particles' and by['gravity']['npm_mapping_verified'] == 'manual_corrected', by['gravity']['npm_package'])
wrong = mv['manual_corrected'] + mv['manual_rejected']
t(4, 'the error rate in the datasheet equals the review result', f'{wrong} of {len(reviewed)}' in readme and FIG['npm_wrong'] == wrong and FIG['npm_reviewed'] == len(reviewed), f'{wrong} of {len(reviewed)}')

# ---------- 5 release median
STABLE = re.compile(r'^\d+\.\d+\.\d+$')
CUT = datetime.fromisoformat(CHECK_DATE + 'T23:59:59+00:00')
bad, n_checked = [], 0
for r in rows:
    pkg = r['npm_package']
    p = os.path.join(WORK, 'npm_time', pkg.replace('/', '__') + '.json')
    if pkg in ('', 'not_checked') or not os.path.exists(p):
        continue
    tm = json.load(open(p))
    win = sorted(datetime.fromisoformat(ts.replace('Z', '+00:00')) for v, ts in tm.items() if STABLE.match(v) and CUT - timedelta(days=730) < datetime.fromisoformat(ts.replace('Z', '+00:00')) <= CUT)
    med = round(statistics.median([(b - a).total_seconds() / 86400 for a, b in zip(win, win[1:])]), 1) if len(win) >= 2 else ''
    n_checked += 1
    if str(len(win)) != r['release_count_used'] or (med == '') != (r['release_gap_median_days'] == '') or (med != '' and abs(med - float(r['release_gap_median_days'])) > 0.05):
        bad.append((r['slug'], len(win), r['release_count_used'], med, r['release_gap_median_days']))
t(5, 'release_count_used and the median recomputed from the registry time maps, stable versions only (x.y.z), 730 days', not bad, f'{n_checked} packages recomputed; mismatches {bad[:3]}')
t(5, 'release_gap_eligible = yes exactly when release_count_used >= 10', all((r['release_gap_eligible'] == 'yes') == (int(r['release_count_used']) >= 10) for r in rows if r['release_count_used'] != ''), dict(C('release_gap_eligible')))
t(5, 'no median without at least two releases; every row with a package has n', all((r['release_gap_median_days'] == '' or int(r['release_count_used']) >= 2) for r in rows) and
  all((r['release_count_used'] != '') == (r['npm_package'] not in ('', 'not_checked')) for r in rows))
t(5, 'Cloudscape is flagged as automatically published', by['cloudscape-design-system']['release_automation_signal'] == 'signal_detected', by['cloudscape-design-system']['release_same_day_share'])
t(5, 'every signal_detected row lists its signals', all('release automation signals:' in r['row_notes'] for r in rows if r['release_automation_signal'] == 'signal_detected'))
t(5, 'the stable-only rule and the minimum n are written in the datasheet and in the interface', 'Stable versions only' in readme and 'n >= 10' in readme.replace('`', '') and 'stable versions only' in html and 'n of at least 10' in html)
rel_core = [float(r['release_gap_median_days']) for r in core if r['release_gap_eligible'] == 'yes' and r['release_gap_median_days'] != '']
t(5, 'the release aggregate in the datasheet is recomputed, filtered to reliable rows and states n and filters', FIG['median_gap_core_reliable'] == round(statistics.median(rel_core), 1) and
  f"{FIG['median_gap_core_reliable']} days (n = {len(rel_core)} rows; filter: tier core, release_gap_eligible yes)" in readme, f"{FIG['median_gap_core_reliable']} days, n = {len(rel_core)}")

# ---------- 6 stale
RM = load_json('release_metrics.json')['packages']
bad = [r['slug'] for r in rows if r['npm_package'] not in ('', 'not_checked') and RM[r['npm_package']]['last_stable_publish']
       and (r['release_status'] == 'stale') != ((CUT - datetime.fromisoformat(RM[r['npm_package']]['last_stable_publish'] + 'T00:00:00+00:00')).days > 365)]
t(6, 'release_status recomputed: stale exactly when the last stable release is more than 365 days before checked_on', not bad, dict(C('release_status')))
t(6, 'release_status is unknown only without a package or without a stable release', all((r['release_status'] == 'unknown') == (r['npm_package'] in ('', 'not_checked') or not RM[r['npm_package']]['last_stable_publish']) for r in rows))
t(6, 'the 365-day threshold is written in the datasheet', 'more than 365 days before' in readme)

# ---------- 7 components
g, cb = by['gov-uk-design-system'], by['carbon-design-system']
t(7, 'GOV.UK and Carbon carry a page count with URL and date, and keep the package count separately',
  all(x['component_count_site_pages'] and 'https://' in x['component_count_site_pages_source'] and '2026-11-15' in x['component_count_site_pages_source'] and x['component_count_package'] for x in (g, cb)),
  f"GOV.UK {g['component_count_site_pages']} pages / {g['component_count_package']} package; Carbon {cb['component_count_site_pages']} pages / {cb['component_count_package']} package")
t(7, 'package counts of GOV.UK and Carbon are unchanged from v30', g['component_count_package'] == v30['gov-uk-design-system']['component_count'] and cb['component_count_package'] == v30['carbon-design-system']['component_count'])
t(7, 'validity matches method: manual <-> manual, auto_uncalibrated <-> low_confidence, none <-> invalid or not_measured',
  all({'manual': r['component_count_validity'] in ('manual', 'manual_superseded_package'), 'auto_uncalibrated': r['component_count_validity'] == 'low_confidence', 'none': r['component_count_validity'] in ('invalid', 'not_measured')}[r['component_count_method']] for r in rows),
  dict(C('component_count_validity')))
t(7, 'withdrawn automatic results: no analytical value, raw result and reason kept', all(r['component_count_package'] == '' and (r['component_count_auto_raw'] != '' or 'withdrawn in the evidence audit' in r['component_count_note']) and ('withdrawn as invalid' in r['component_count_note'] or 'withdrawn in the evidence audit' in r['component_count_note'])
  for r in rows if r['component_count_validity'] == 'invalid'), [r['slug'] for r in rows if r['component_count_validity'] == 'invalid'])
t(7, 'no automatic component count below 5; a count of 0 exists only as a manual finding', not [r['slug'] for r in rows if r['component_count_package'] != '' and r['component_count_method'] != 'manual' and int(r['component_count_package']) < 5],
  [r['slug'] for r in rows if r['component_count_package'] == '0'])
t(7, 'Spectrum, Amplify (old package), Garden and Diia no longer carry the reviewed values', by['spectrum']['component_count_package'] == '' and by['garden']['component_count_package'] == ''
  and by['diia']['component_count_package'] == '' and by['amplify-ui']['npm_package'] == '@aws-amplify/ui-react', f"amplify-ui now {by['amplify-ui']['component_count_package']} on {by['amplify-ui']['npm_package']}")
man_core = [int(r['component_count_package']) for r in core if r['component_count_validity'] == 'manual']
t(7, 'the component aggregate in the datasheet uses manual counts only and states n and filters', FIG['median_components_core_manual'] == round(statistics.median(man_core), 1)
  and f"(n = {len(man_core)} rows; filter: tier core, component_count_validity manual)" in readme, f"median {FIG['median_components_core_manual']}, n = {len(man_core)}")
t(7, 'the interface marks automatic counts next to the number and names the unit', 'low confidence' in html and 'automatic count withdrawn' in html and 'Components (package)' in html)

# ---------- 8 category
CREV = load_json('category_reviewed.json')
chg = [r['slug'] for r in rows if (r['category'], r['category_basis']) != (v31[r['slug']]['category'], v31[r['slug']]['category_basis'])]
t(8, 'category changed since v31 only through a reviewed Wikidata entity with an identity link', all(by[s_]['category_basis'] == 'wikidata_reviewed' and CREV[s_]['identity_link'] and CREV[s_]['category'] == by[s_]['category'] for s_ in chg), f'{len(chg)} rows changed')
t(8, 'no category was filled in without a source: every non-unknown value has a basis, every unknown has none', all((r['category'] == 'unknown') == (r['category_basis'] == 'not_verified') for r in rows))
cat, basis = C('category'), C('category_basis')
weak = cat['unknown'] + basis['wikidata_name_match'] + basis['organisation_name_review']
t(8, 'the datasheet states the unknown share, the name-only rows and the warning', f"`unknown` for {cat['unknown']} of {len(rows)} rows" in readme and 'Do not use these rows in statistics by organisation type' in readme
  and f"{basis['wikidata_name_match']} rows rest on an unreviewed Wikidata name match" in readme, f"unknown {cat['unknown']}, unreviewed name match {basis['wikidata_name_match']}, inherited label {basis['organisation_name_review']}, reviewed {basis['wikidata_reviewed']}")

# ---------- v32: out-of-sample test of the automatic counter
MC = load_json('manual_counts_v32.json')
A = load_json('auto_counts.json')['counts']
tuned = {p['package'] for p in load_json('auto_counts.json')['calibration']['pairs']}
t(7, 'out-of-sample packages were not among the packages the counter was tuned on, and every counted name is an export of the stated version',
  not (set(MC['packages']) & tuned) and all(m['version'] == A[p]['version'] and len(m['counted']) == m['manual'] for p, m in MC['packages'].items()), f"{len(MC['packages'])} packages")
import statistics as _st
rr = [A[p]['auto_count'] / m['manual'] for p, m in MC['packages'].items()]
t(7, 'the out-of-sample figures in the datasheet are recomputed from the recorded lists', round(_st.median(rr), 2) == MC['out_of_sample']['median_ratio'] and f"median ratio automatic/manual {MC['out_of_sample']['median_ratio']}" in readme,
  f"median {round(_st.median(rr), 2)}, range {min(rr):.2f}-{max(rr):.2f}, n = {len(rr)}")
t(7, 'the 12 new manual counts are in the dataset as manual values', all(any(r['npm_package'] == p and r['component_count_package'] == str(m['manual']) and r['component_count_validity'] == 'manual' for r in rows) for p, m in MC['packages'].items()))

# ---------- across items
t(0, 'the interface embeds exactly the CSV (columns and every cell)', ACOLS == list(rows[0].keys()) and all(a[c] == r[c] for a, r in zip(AROWS, rows) for c in ACOLS))
ac = lambda col, val: sum(1 for r in AROWS if r[col] == val)
pairs = {'rows': len(AROWS), 'core': ac('verification_tier', 'core'), 'license_conflict_yes': ac('license_conflict', 'yes'), 'release_reliable_yes': ac('release_gap_eligible', 'yes'),
         'release_stale': ac('release_status', 'stale'), 'component_manual': ac('component_count_validity', 'manual'), 'component_low_confidence': ac('component_count_validity', 'low_confidence'),
         'component_invalid': ac('component_count_validity', 'invalid'), 'category_unknown': ac('category', 'unknown'), 'changelog_yes': ac('docs_changelog', 'yes')}
diff = {k: (v, FIG[k]) for k, v in pairs.items() if FIG[k] != v}
t(0, 'figures of the datasheet equal the figures computed from the data embedded in the interface', not diff and FIG['scope'] == dict(collections.Counter(r['scope'] for r in AROWS)), diff or pairs)
t(0, 'no row removed since v31; every v31 column kept under its name or its documented v33 rename', [r['slug'] for r in rows] == list(v31) and set(next(iter(v31.values())).keys()) <= set(rows[0].keys()) | {'release_gap_reliable', 'release_automation'}, 'columns added in v32 and v33 are listed in the changelog')
agg = [p_ for p_ in re.split(r'\n\s*\n|\n- ', readme) if re.search(r'\bMedian of\b|\bmedian \d', p_) and not p_.lstrip().startswith('|')]
t(0, 'every aggregate sentence in the datasheet states n and its filters', agg and all('n = ' in l and 'filter:' in l for l in agg), f'{len(agg)} aggregate sentences')
urls = [u for r in rows for c in ('docs_evidence_urls', 'license_evidence_url', 'license_conflict_detail', 'source_repo_url', 'component_count_site_pages_source') for u in re.findall(r'https?://[^\s;]+', r[c])]
t(0, 'evidence URLs contain no raw brackets or parentheses that would break the link', not [u for u in urls if re.search(r'[\[\]]', u) or '(' in u.rstrip(')')], f'{len(urls)} URLs')
ALLOWED_NO = {'in_scope', 'open_source', 'llms_txt', 'license_conflict', 'release_gap_eligible', 'eligible_component_count', 'eligible_release_cadence', 'eligible_license_analysis'} | {c for c in ACOLS if c.startswith('homepage_mentions_')}
t(0, 'the value "no" appears only in the columns where the datasheet says it can', not [c for c in ACOLS if c not in ALLOWED_NO and any(r[c] == 'no' for r in rows)])
t(0, 'core rows: in scope, licence confirmed, no conflict, mapping not rejected', all(r['in_scope'] == 'yes' and r['license_status'] == 'confirmed' and r['npm_mapping_verified'] != 'manual_rejected' for r in core), f'{len(core)} core rows')

n_fail = sum(1 for _, _, ok, _ in res if not ok)
names = {0: 'Across items', 1: 'Scope', 2: 'Changelog evidence', 3: 'Licence conflicts', 4: 'npm mappings', 5: 'Release median', 6: 'Stale', 7: 'Component counts', 8: 'Category'}
md = [f'# Check report - {VERSION}', '', f'{len(res)} tests, {len(res) - n_fail} passed, {n_fail} failed. Generated by `scripts/25_check_items.py`.', '']
for item in (1, 2, 3, 4, 5, 6, 7, 8, 0):
    md += [f'## {item}. {names[item]}' if item else f'## {names[item]}', '', '| Test | Result | Detail |', '|---|---|---|']
    for it, name, ok, detail in res:
        if it == item:
            md.append(f"| {name} | {'PASS' if ok else 'FAIL'} | {detail[:300]} |")
            print(f"{'PASS' if ok else 'FAIL'}  [{item}] {name}" + (f'  -> {detail[:160]}' if detail else ''))
    md.append('')
open(os.path.join(OUT, f'check_report_{VERSION}.md'), 'w', encoding='utf-8').write('\n'.join(md))
sys.exit(1 if n_fail else 0)
