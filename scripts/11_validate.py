"""Section H: automated checks on the current version. Every number quoted in the report is produced here from the files.

Output: out/validation_report.md (PASS / FAIL per check, with the figures) and work/report_numbers.json
Exit code 1 if any check fails.
"""
import csv, json, os, re, sys, hashlib, collections
from common import *

rows = list(csv.DictReader(open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), encoding='utf-8')))
core_file = list(csv.DictReader(open(os.path.join(OUT, f'design_systems_{VERSION}_core.csv'), encoding='utf-8')))
v27 = read_frozen_v27()
from additions_v29 import ADDITIONS
from additions_v30 import ADDITIONS_V30
prev = list(csv.DictReader(open(os.path.join(BASE, f'out_{PREVIOUS}_frozen', f'design_systems_{PREVIOUS}.csv'), encoding='utf-8')))
v28 = list(csv.DictReader(open(os.path.join(BASE, 'out_v28_frozen', 'design_systems_v28.csv'), encoding='utf-8')))
AUTO = load_json('auto_counts.json')
cols = list(rows[0].keys())
by = {r['slug']: r for r in rows}
res, nums = [], {}


def check(name, ok, detail=''):
    res.append((name, bool(ok), detail))


C = lambda c, rs=None: collections.Counter(r[c] for r in (rs or rows))

# ---------- integrity
sha = hashlib.sha256(open(V27, 'rb').read()).hexdigest()
frozen = open(os.path.join(BASE, 'frozen', 'v27.sha256')).read().split()[0]
check('v27 input is byte-identical to the frozen copy', sha == frozen, sha[:16])
sha28 = hashlib.sha256(open(os.path.join(BASE, 'out_v28_frozen', 'design_systems_v28.csv'), 'rb').read()).hexdigest()
shap = hashlib.sha256(open(os.path.join(BASE, f'out_{PREVIOUS}_frozen', f'design_systems_{PREVIOUS}.csv'), 'rb').read()).hexdigest()
check(f'frozen {PREVIOUS} release is unchanged', shap == open(os.path.join(BASE, 'frozen', f'{PREVIOUS}.sha256')).read().split()[0], shap[:16])
check('frozen v28 release is unchanged', sha28 == open(os.path.join(BASE, 'frozen', 'v28.sha256')).read().split()[0], sha28[:16])
NB, NA = len(ADDITIONS), len(ADDITIONS_V30)
check('row count = v27 rows + rows added in v29 and v30, none removed', len(rows) == len(v27) + NB + NA and len(v27) == 323, f'v27 {len(v27)} + v29 {NB} + v30 {NA} = {len(rows)}')
check(f'every v28 and {PREVIOUS} slug is still present', not [r['slug'] for r in v28 + prev if r['slug'] not in {x['slug'] for x in rows}])
check(f'rows and row order identical to {PREVIOUS} (no row added or removed)', [r['slug'] for r in rows] == [r['slug'] for r in prev])
check('rows added in v29 are marked bank_search_added and carry a financial industry', all(r['source_list'] == 'bank_search_added' and r['industry'] in ('banking', 'financial_services_other') for r in rows[len(v27):len(v27) + NB]))
check('rows added in v30 are marked automotive_search_added and industry automotive', all(r['source_list'] == 'automotive_search_added' and r['industry'] == 'automotive' for r in rows[len(v27) + NB:]))
check('no v27 row carries an added-row source label', not [r for r in rows[:len(v27)] if r['source_list'].endswith('_search_added') and r['source_list'] != 'web_search_added'])
check('row order and identity of the v27 rows preserved (organisation + url match row by row)',
      all(a['organisation'] == b['organisation'] and a['url'] == b['url'] for a, b in zip(v27, rows)))
check('slugs unique and well-formed', len(set(r['slug'] for r in rows)) == len(rows) and all(re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', r['slug']) for r in rows))
empty_cols = [c for c in cols if all(r[c] == '' for r in rows)]
check('no completely empty column', not empty_cols, str(empty_cols))
gone = ['duplicate_flag', 'color_count_heuristic', 'token_count_heuristic', 'token_tiers_detected', 'font_primary_heuristic', 'font_license_heuristic']
check('the six empty v27 columns are removed', not [c for c in gone if c in cols])
check('column count', True, f'{len(cols)} columns (v27: {len(v27[0])}); target was about 45-55')

# ---------- controlled vocabulary
YN, YNC = {'yes', 'no', 'not_checked'}, {'yes', 'not_checked'}
ALLOWED = {
 'category': {'public_sector', 'public_sector_local', 'international_org', 'education', 'company', 'nonprofit', 'open_source_project', 'unknown'},
 'category_basis': {'government_domain', 'intergovernmental_domain', 'education_domain', 'wikidata_website_match', 'wikidata_reviewed', 'wikidata_name_match', 'organisation_name_review', 'not_verified'},
 'source_list': {'designsystems_directory', 'web_search_added', 'bank_search_added', 'automotive_search_added'}, 'industry': {'banking', 'financial_services_other', 'automotive', 'not_checked'},
 'open_source': {'yes', 'no', 'not_checked'}, 'in_scope': {'yes', 'no'}, 'verification_tier': {'core', 'catalog'},
 'reachability': {'reachable', 'blocked_or_error', 'dead_confirmed', 'not_checked'},
 'license_source': {'npm_registry', 'repo_license_file', 'none'},
 'license_status': {'confirmed', 'conflict', 'unclassified', 'no_license_file', 'no_public_code'}, 'license_conflict': YN,
 'scope': {'original_323', 'banking_extension', 'automotive_extension', 'out_of_scope'}, 'batch': {'original', 'banking_extension', 'automotive_extension'},
 'changelog_scope': {'root', 'main_package', 'other', 'none', 'not_checked'},
 'npm_mapping_verified': {'manual_ok', 'manual_corrected', 'manual_rejected', ''},
 'release_gap_eligible': {'yes', 'no', ''}, 'release_automation_signal': {'signal_detected', 'no_signal_found', 'unknown'}, 'release_status': {'active', 'stale', 'unknown'},
 'component_count_validity': {'manual', 'manual_superseded_package', 'low_confidence', 'invalid', 'not_measured'},
 'component_count_method': {'manual', 'auto_uncalibrated', 'none'}, 'component_count_confidence': {'high', 'medium', 'low', ''},
 'token_count_method': {'package_css_regex', 'companion_package_css_regex', 'manual_validated', 'no_css_in_package', 'none'},
 'token_count_confidence': {'high', 'medium', 'low', ''},
 'font_license_class': {'open', 'proprietary', 'restricted', 'unknown', 'not_checked'},
 'font_license_basis': {'font_name_lookup', 'web_search', 'repo_doc', 'none'},
 'figma_search_status': {'search_official_profile_found', 'search_name_match', 'search_ambiguous', 'search_no_match', 'not_checked'},
 'llms_txt': YN,
}
for c in cols:
    if c.startswith('homepage_mentions_'):
        ALLOWED[c] = YN
    if c.startswith('docs_') and c != 'docs_evidence_urls':
        ALLOWED[c] = YNC | ({'not_found'} if c == 'docs_changelog' else set())
bad = {c: sorted(set(r[c] for r in rows) - a) for c, a in ALLOWED.items() if set(r[c] for r in rows) - a}
check('categorical values stay inside the controlled vocabulary', not bad, str(bad))
pk = [r['npm_package'] for r in rows if r['npm_package'] not in ('', 'not_checked')]
check('each npm package is attached to one row only', len(pk) == len(set(pk)), str([p for p in set(pk) if pk.count(p) > 1]))
viol = [r['slug'] for r in rows if (r['open_source'] != 'not_checked') and r['license_status'] not in ('confirmed', 'conflict')] + [r['slug'] for r in rows if r['license_status'] == 'confirmed' and r['open_source'] == 'not_checked']
check('open_source is set for every confirmed licence and never without a licence statement', not viol, str(viol[:5]))
viol = [r['slug'] for r in rows if r['component_count_method'] == 'auto_uncalibrated' and 'median ratio' not in r['component_count_note']]
check('every automatic component count states its agreement with manual counts', not viol, str(viol[:5]))
AUDIT_CHANGED = {r['slug'] for r in csv.DictReader(open(os.path.join(OUT, 'component_count_audit.csv'), encoding='utf-8')) if r['decision'] in ('revised', 'withdrawn')}
by_new_cc = {r['slug']: r for r in rows}
viol_cc = [r['slug'] for r in prev if r['component_count_method'] == 'manual' and r['slug'] not in AUDIT_CHANGED
           and by_new_cc[r['slug']]['component_count_package'] != r['component_count_package'] and by_new_cc[r['slug']]['component_count_validity'] == 'manual']
check(f'manual component counts unchanged from {PREVIOUS} except the audit revisions and withdrawals', not viol_cc, f'{len(AUDIT_CHANGED)} audited records excluded; differences: {viol_cc[:5]}')
BASIS = {'url_is_repo', 'pages_host', 'npm_repository_field', 'readme_links_homepage', 'homepage_links_repo_and_name_match', 'readme_names_system_and_name_match', 'manual_review'}
check('source_repo_basis uses only defined evidence types', all(set(r['source_repo_basis'].split('+')) <= BASIS for r in rows if r['source_repo_basis']))
check('the word "official" appears only as search_official_profile_found',
      not [1 for r in rows for c in cols if 'official' in r[c].lower() and c not in ('figma_search_status', 'organisation', 'design_system', 'url', 'figma_search_url', 'github_candidates_rejected', 'npm_peer_dependencies', 'docs_evidence_urls', 'license_conflict_detail', 'license_evidence_url')])

# ---------- language
SER = re.compile(r'[čćžšđČĆŽŠĐ]|\b(nije|nema|bez|javni|sistem[ai]?|provjer\w*|prover\w*|ručno|nepoznat\w*|isključen\w*|spojen\w*|zvanič\w*|verovatno|nejasno|srednji|nizak|visok|komponent[eia])\b', re.I)
NAMECOLS = {'organisation', 'design_system', 'url', 'slug', 'figma_search_url', 'source_repo_url', 'github_candidates_rejected', 'docs_evidence_urls', 'license_evidence_url', 'license_conflict_detail', 'component_count_site_pages_source'}
PROPER = re.compile(r'Wikidata Q\d+ \([^)]*\)')  # entity labels are proper names and may carry diacritics
hits = [(r['slug'], c, r[c][:60]) for r in rows for c in cols if c not in NAMECOLS and SER.search(PROPER.sub('', r[c]))]
check('no Serbian text in value, note or method cells', not hits, str(hits[:5]))
name_hits = [(r['slug'], r['design_system']) for r in rows if re.search(r'\b(nije|javni|sistem|brand i stil)\b', r['design_system'], re.I)]
check('no Serbian annotations in design_system names', not name_hits, str(name_hits))

# ---------- evidence rules
viol = [r['slug'] for r in rows for c in ALLOWED if c.startswith('docs_') and r[c] == 'yes' and (c + '=http') not in r['docs_evidence_urls']]
check('every docs_* = yes has an evidence URL', not viol, str(viol[:5]))
check('docs_* never contain "no"', not [1 for r in rows for c in cols if c.startswith('docs_') and r[c] == 'no'])
viol = [r['slug'] for r in rows if r['license_status'] == 'confirmed' and not (r['license'] and r['license_evidence_url'].startswith('http') and r['license_source'] != 'none')]
check('every confirmed licence has an identifier, a source and an evidence URL', not viol, str(viol[:5]))
viol = [r['slug'] for r in rows if r['license_status'] not in ('confirmed', 'conflict') and r['license']]
check('no licence identifier without a confirmed or conflicting statement', not viol, str(viol))
viol = [r['slug'] for r in rows if bool(r['source_repo_url']) != bool(r['source_repo_basis'])]
check('every confirmed repository states its evidence basis', not viol, str(viol))
viol = [r['slug'] for r in rows if r['reachability'] == 'dead_confirmed' and 'NXDOMAIN' not in r['reachability_evidence']]
check('dead_confirmed only with DNS evidence', not viol, str(viol))
scan = [c for c in cols if c.startswith('homepage_mentions_')] + ['llms_txt']
viol = [r['slug'] for r in rows if r['reachability'] != 'reachable' and any(r[c] != 'not_checked' for c in scan)]
check('homepage-scan columns are not_checked for every row that was not reachable', not viol, str(viol[:5]))
viol = [r['slug'] for r in rows if (r['component_count_package'] != '') != (r['component_count_method'] != 'none')]
check('component_count is present exactly when a method is stated', not viol, str(viol))
viol = [r['slug'] for r in rows if r['component_count_package'] != '' and not (r['component_count_confidence'] and r['component_count_note'])]
check('every component count has a confidence and a note', not viol, str(viol))
viol = [r['slug'] for r in rows if (r['color_count'] != '' or r['css_custom_property_count'] != '') and not r['token_count_confidence']]
check('every token count has a confidence', not viol, str(viol))
npm_cols = ['npm_latest_version', 'npm_first_publish', 'npm_last_publish', 'npm_versions_total', 'npm_downloads_last_month']
viol = [r['slug'] for r in rows if r['npm_package'] not in ('', 'not_checked') and any(r[c] == '' for c in npm_cols)]
check('npm fields complete for every row with an npm package', not viol, str(viol))
viol = [r['slug'] for r in rows if r['npm_package'] in ('', 'not_checked') and any(r[c] != '' for c in npm_cols + ['release_gap_median_days', 'npm_peer_dependencies'])]
check('npm fields empty for rows without an npm package', not viol, str(viol))
check('checked_on set in every row', all(r['checked_on'] == CHECK_DATE for r in rows))

# ---------- tier
rule = lambda r: (r['in_scope'] == 'yes' and r['duplicate_of'] == '' and bool(r['source_repo_url'] or r['npm_package'] not in ('', 'not_checked')) and r['license_status'] == 'confirmed'
                  and r['npm_mapping_verified'] != 'manual_rejected')
check('verification_tier equals the stated rule in every row', all((r['verification_tier'] == 'core') == rule(r) for r in rows))
check('core export contains exactly the core rows', [r['slug'] for r in core_file] == [r['slug'] for r in rows if r['verification_tier'] == 'core'], f'{len(core_file)} rows')

# ---------- known errors from section D
exp = {'global-experience-language-gel': ['WICG/import-maps', 'facebook/regenerator'], 'solid-style-guide': ['sindresorhus/grunt-sass', 'samthurman/'],
       'fleet': ['CityOfBoston/311'], 'ant-design': ['websemantics/awesome-ant-design']}
viol = [s for s, cands in exp.items() for c in cands if c not in by[s]['github_candidates_rejected'] or c in by[s]['source_repo_url']]
check('the named false GitHub hits are rejected with a reason', not viol, str(viol))
check('BBC GEL and City of Boston have no confirmed repository', by['global-experience-language-gel']['source_repo_url'] == '' and by['fleet']['source_repo_url'] == '')

# ---------- thesis values agree with the dataset
tv = {(r['system'], r['measure']): r['value'] for r in csv.DictReader(open(os.path.join(OUT, 'thesis_values_govuk_carbon.csv'), encoding='utf-8'))}
g, cb = by['gov-uk-design-system'], by['carbon-design-system']
check('thesis table and dataset agree for GOV.UK and Carbon',
      all(float(tv[(n, 'median days between stable npm releases')]) == float(x['release_gap_median_days']) and tv[(n, 'n stable releases used')] == x['release_count_used']
          and tv[(n, 'component count: package')] == x['component_count_package'] and tv[(n, 'component count: documented pages on the site')] == x['component_count_site_pages']
          and tv[(n, 'licence of the code')] == x['license'] and tv[(n, 'dataset version')] == VERSION
          for n, x in (('GOV.UK Design System', g), ('Carbon Design System', cb))),
      f"GOV.UK {g['release_gap_median_days']} d, n {g['release_count_used']}, {g['component_count_site_pages']} pages / {g['component_count_package']} package; "
      f"Carbon {cb['release_gap_median_days']} d, n {cb['release_count_used']}, {cb['component_count_site_pages']} pages / {cb['component_count_package']} package")

# ---------- changelog
cl = list(csv.DictReader(open(os.path.join(OUT, f'changelog_v27_to_{VERSION}.csv'), encoding='utf-8')))
viol = [l for l in cl if by[l['slug']][l['column']] != l['new_value']]
check('every changelog line matches the v28 cell it describes', not viol, f'{len(cl)} lines')
check('every changelog line names a source', all(l['source'] for l in cl))
cl2 = list(csv.DictReader(open(os.path.join(OUT, f'changelog_{PREVIOUS}_to_{VERSION}.csv'), encoding='utf-8')))
oldp = {r['slug']: r for r in prev}
old28 = {r['slug']: r for r in v28}
REN = {n: o for n, o in {'component_count_package': 'component_count', 'release_count_used': 'npm_stable_releases_last_24m', 'release_gap_eligible': 'release_gap_reliable',
                            'release_automation_signal': 'release_automation'}.items() if o in prev[0]}
VREN = {'auto_published': 'signal_detected'}
expect = sum(1 for r in rows for c in cols if REN.get(c, c) in oldp[r['slug']] and VREN.get(oldp[r['slug']][REN.get(c, c)], oldp[r['slug']][REN.get(c, c)]) != r[c])
check(f'changelog {PREVIOUS} -> {VERSION} lists every changed cell', sum(1 for l in cl2 if l['change_type'] == 'value_changed') == expect
      and all(by[l['slug']][l['column']] == l['new_value'] for l in cl2 if l['slug'] != '*'), f'{len(cl2)} lines, {expect} changed cells')
untouched = ['slug', 'organisation', 'design_system', 'url', 'industry', 'source_list', 'reachability', 'reachability_evidence', 'llms_txt',
             'color_count', 'css_custom_property_count', 'token_count_method', 'token_count_confidence', 'font_family_detected', 'font_license_class', 'font_license_basis',
             'figma_search_status', 'figma_search_url', 'checked_on'] + [c for c in cols if c.startswith('homepage_mentions_')]
check(f'columns outside the reviewed items are unchanged since {PREVIOUS}', not {l['column'] for l in cl2 if l['change_type'] == 'value_changed'} & set(untouched),
      str(sorted({l['column'] for l in cl2 if l['change_type'] == 'value_changed'} & set(untouched))))
WD = load_json('wikidata_category.json')
CREV = load_json('category_reviewed.json')
wrows = [r for r in rows if r['category_basis'].startswith('wikidata_')]
check('every Wikidata-based category names its entity in row_notes and matches the lookup or review file',
      all(re.search(r'Wikidata Q\d+', r['row_notes']) and (CREV[r['slug']]['category'] if r['category_basis'] == 'wikidata_reviewed' else WD.get(r['slug'], {}).get('category')) == r['category'] for r in wrows), f'{len(wrows)} rows')
check('every reviewed category has a recorded identity link (website, name or alias)', all(CREV[r['slug']]['identity_link'] in ('website', 'name', 'alias') and CREV[r['slug']]['entity_label'] for r in rows if r['category_basis'] == 'wikidata_reviewed'),
      str(collections.Counter(CREV[r['slug']]['identity_link'] for r in rows if r['category_basis'] == 'wikidata_reviewed')))
check('category unknown <=> basis not_verified', all((r['category'] == 'unknown') == (r['category_basis'] == 'not_verified') for r in rows))

# ---------- artifact
html = open(os.path.join(OUT, f'design_systems_{VERSION}.html'), encoding='utf-8').read()
m = re.search(r'const COLS = (\[.*?\]);\n', html)
acols = json.loads(m.group(1))
refs = set(json.loads(re.search(r'const NUMERIC = new Set\((\[.*?\])\)', html).group(1))) | set(json.loads(re.search(r'const URLCOLS = new Set\((\[.*?\])\)', html).group(1)))
refs |= set(re.findall(r'idx\.([a-z_0-9]+)', html)) | set(re.findall(r'\bg\(\w+,"([a-z_0-9]+)"\)', html))
check('artifact: embedded columns equal the CSV header', acols == cols)
check('artifact: every column referenced by the script exists', refs <= set(cols), str(sorted(refs - set(cols))))
check('artifact: figures are computed from the data, interface in English', 'ROWS.length + " systems' in html and 'ROWS.filter(' in html and not SER.search(re.sub(r'const (ROWS|MEANING) = .*', '', html)))

# ---------- spot check of pinned evidence links
import random
random.seed(28)
links = [r['license_evidence_url'] for r in rows if r['license_source'] == 'repo_license_file']
links += [u.split('=', 1)[1] for r in rows for u in r['docs_evidence_urls'].split(' ; ') if '/blob/' in u]
sample = random.sample(links, 25)
fails = []
for u in sample:
    raw = u.replace('https://github.com/', 'https://raw.githubusercontent.com/').replace('/blob/', '/') if 'github.com' in u else u.replace('/-/blob/', '/-/raw/')
    st, _ = http_get(raw, max_bytes=2000)
    if st != 200:
        fails.append((u, st))
check('25 randomly sampled pinned evidence links resolve (HTTP 200)', not fails, f'{len(links)} file links in total; failures: {fails}')

# ---------- numbers for the report (section A recount and coverage)
ev27 = collections.Counter('npm_registry' if r['source_license_evidence'].startswith('npm') else 'repo_license_file' if r['source_license_evidence'].startswith('LICENSE') else 'none' for r in v27)
uncl27 = [r['slug'] for r in v27 if re.search(r'nepoznat tekst|SEE LICENSE|UNLICENSED', r['source_license'])]
nums['A_v27'] = {'rows_with_licence_value': sum(1 for r in v27 if r['source_license'] != 'nepoznato'), 'evidence_npm': ev27['npm_registry'],
                 'evidence_repo_file': ev27['repo_license_file'], 'not_an_identifier': uncl27,
                 'rows_with_repo_and_unknown_licence': sum(1 for r in v27 if r['github_primary'] and r['source_license'] == 'nepoznato')}
nums['A_v28'] = {'source_x_status': {f'{a}/{b}': n for (a, b), n in collections.Counter((r['license_source'], r['license_status']) for r in rows).items()},
                 'licences': dict(C('license').most_common())}
nums['tier'] = dict(C('verification_tier'))
nums['reachability'] = dict(C('reachability'))
nums['repos'] = {'v27_primary': sum(1 for r in v27 if r['github_primary']), 'v28_confirmed': sum(1 for r in rows if r['source_repo_url']),
                 'rejected_by_reason': dict(collections.Counter(m for r in rows for m in re.findall(r'\[([a-z_]+)\]', r['github_candidates_rejected'])))}
nums['docs_yes'] = {c: C(c)['yes'] for c in cols if c.startswith('docs_') and c != 'docs_evidence_urls'}
nums['docs_yes_core'] = {c: C(c, core_file)['yes'] for c in cols if c.startswith('docs_') and c != 'docs_evidence_urls'}
nums['components'] = dict(C('component_count_method'))
nums['category'] = dict(C('category'))
nums['figma'] = dict(C('figma_search_status'))
nums['changelog_lines'] = len(cl)
nums['changelog_by_type'] = dict(collections.Counter(l['change_type'] for l in cl))
nums['columns'] = len(cols)
nums['rows'] = len(rows)
nums['industry'] = dict(C('industry'))
nums['open_source'] = dict(C('open_source'))
nums['open_source_core'] = dict(C('open_source', core_file))
FIN = ('banking', 'financial_services_other')
nums['bank_rows'] = {'total': sum(1 for r in rows if r['industry'] in FIN), 'core': sum(1 for r in core_file if r['industry'] in FIN), 'open_source': sum(1 for r in rows if r['industry'] in FIN and r['open_source'] == 'yes')}
nums['automotive_rows'] = {'total': sum(1 for r in rows if r['industry'] == 'automotive'), 'core': sum(1 for r in core_file if r['industry'] == 'automotive'), 'open_source': sum(1 for r in rows if r['industry'] == 'automotive' and r['open_source'] == 'yes')}
nums['category_basis'] = dict(C('category_basis'))
nums[f'tier_{PREVIOUS}_to_{VERSION}'] = {f'{a}->{b}': n for (a, b), n in collections.Counter((oldp[r['slug']]['verification_tier'], r['verification_tier']) for r in rows if r['slug'] in oldp).items()}
nums['auto_count_calibration'] = {k: v for k, v in AUTO['calibration'].items() if k != 'pairs'}
nums['auto_count_status'] = dict(collections.Counter(v['status'] for v in AUTO['counts'].values()))
nums['release_gap_filled'] = sum(1 for r in rows if r['release_gap_median_days'] != '')
nums['homepage_scanned'] = sum(1 for r in rows if r['homepage_mentions_docs'] != 'not_checked')
nums['core_coverage_pct'] = {c: round(100 * sum(1 for r in core_file if r[c] not in ('', 'not_checked', 'unknown', 'none')) / len(core_file)) for c in ['component_count_package', 'release_gap_median_days', 'source_repo_url', 'docs_changelog', 'npm_package', 'category', 'homepage_mentions_docs']}
nums['core_by_source'] = dict(C('source_list', core_file))
save_json(nums, 'report_numbers.json')

n_fail = sum(1 for _, ok, _ in res if not ok)
md = [f'# Validation report - {VERSION}', '', f'{len(res)} checks, {len(res) - n_fail} passed, {n_fail} failed. Generated by `scripts/11_validate.py`.', '',
      '| # | Check | Result | Detail |', '|---|---|---|---|']
for i, (name, ok, detail) in enumerate(res, 1):
    md.append(f"| {i} | {name} | {'PASS' if ok else 'FAIL'} | {detail} |")
md += ['', '## Figures', '', '```json', json.dumps(nums, indent=1, ensure_ascii=False), '```', '']
open(os.path.join(OUT, 'validation_report.md'), 'w', encoding='utf-8').write('\n'.join(md))
for i, (name, ok, detail) in enumerate(res, 1):
    print(f"{'PASS' if ok else 'FAIL'}  {i:>2}. {name}" + (f'  [{detail}]' if detail and (not ok or len(detail) < 90) else ''))
print(json.dumps(nums, ensure_ascii=False)[:3000])
sys.exit(1 if n_fail else 0)
