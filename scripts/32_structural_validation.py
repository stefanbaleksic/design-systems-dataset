"""v33: structural validation of every record (Priority 1 of the thesis release).

Each check runs over all rows and reports the number of violations and the first exceptions.
A check that fails is listed with its exceptions; nothing is reported as passed unless it ran.
Output: out/structural_validation_report.md, work/structural_validation.json ; exit code 1 if any check fails.
"""
import csv, json, os, re, sys, collections
from datetime import date, timedelta
from common import *
from duplicates_review import DUPLICATE_OF, DISTINCT

rows = list(csv.DictReader(open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), encoding='utf-8')))
cols = list(rows[0])
D = date.fromisoformat(CHECK_DATE)
res = []


def check(group, name, bad, note=''):
    bad = list(bad)
    res.append({'group': group, 'check': name, 'violations': len(bad), 'exceptions': [str(b)[:160] for b in bad[:8]], 'note': note})


def isdate(v):
    try:
        date.fromisoformat(v)
        return True
    except ValueError:
        return False


INT = ['organisation_rows', 'npm_versions_total', 'release_count_used', 'npm_downloads_last_month', 'component_count_package', 'component_count_auto_raw',
       'component_count_site_pages', 'color_count', 'css_custom_property_count']
NUM = ['release_gap_median_days', 'release_same_day_share']
DATES = ['repo_last_commit_date', 'npm_first_publish', 'npm_last_publish', 'release_window_start', 'checked_on', 'review_date']
URLS = ['url', 'source_repo_url', 'license_evidence_url', 'figma_search_url']
YN = {'yes', 'no'}
ALLOWED = {
 'in_scope': YN, 'scope': {'original_323', 'banking_extension', 'automotive_extension', 'out_of_scope'}, 'batch': {'original', 'banking_extension', 'automotive_extension'},
 'verification_tier': {'core', 'catalog'}, 'license_status': {'confirmed', 'conflict', 'unclassified', 'no_license_file', 'no_public_code'},
 'license_conflict': {'yes', 'no', 'not_checked'}, 'open_source': {'yes', 'no', 'not_checked'},
 'npm_mapping_verified': {'manual_ok', 'manual_corrected', 'manual_rejected', ''}, 'npm_mapping_evidence': {'repository_manifest', 'registry_repository', 'registry_record_only', ''},
 'release_gap_eligible': {'yes', 'no', ''}, 'release_automation_signal': {'signal_detected', 'no_signal_found', 'unknown'}, 'release_status': {'active', 'stale', 'unknown'},
 'component_count_method': {'manual', 'auto_uncalibrated', 'none'},
 'component_count_validity': {'manual', 'manual_superseded_package', 'low_confidence', 'invalid', 'not_measured'},
 'component_count_review': {'ai_assisted_list_saved', 'ai_assisted_no_list', ''}, 'component_count_confidence': {'high', 'medium', 'low', ''},
 'docs_changelog': {'yes', 'not_found', 'not_checked'}, 'changelog_scope': {'root', 'main_package', 'other', 'none', 'not_checked'},
 'eligible_component_count': YN, 'eligible_release_cadence': YN, 'eligible_license_analysis': YN, 'review_method': {'ai_assisted', 'none'},
 'category': {'public_sector', 'public_sector_local', 'international_org', 'education', 'company', 'nonprofit', 'open_source_project', 'unknown'},
}
REQUIRED = ['slug', 'organisation', 'design_system', 'url', 'category', 'category_basis', 'in_scope', 'scope', 'batch', 'verification_tier', 'license_status',
            'license_conflict', 'open_source', 'reachability', 'component_count_method', 'component_count_validity', 'release_automation_signal', 'release_status',
            'docs_changelog', 'changelog_scope', 'eligible_component_count', 'eligible_release_cadence', 'eligible_license_analysis', 'checked_on', 'review_method']

# ---------- identity and duplicates
slugs = [r['slug'] for r in rows]
check('identity', 'slug is unique', [s for s, n in collections.Counter(slugs).items() if n > 1])
check('identity', 'slug matches ^[a-z0-9-]+$', [s for s in slugs if not re.fullmatch(r'[a-z0-9-]+', s)])
sig = collections.Counter(tuple(r[c] for c in cols if c != 'slug') for r in rows)
check('identity', 'no two rows are identical apart from the slug', [n for n in sig.values() if n > 1])
by = {r['slug']: r for r in rows}
check('identity', 'every duplicate_of names an existing primary row that is not itself a duplicate',
      [r['slug'] for r in rows if r['duplicate_of'] and (r['duplicate_of'] not in by or by[r['duplicate_of']]['duplicate_of'])])
norm_url = lambda u: re.sub(r'^https?://(www\.)?', '', u.lower()).rstrip('/')
groups = collections.defaultdict(set)
for r in rows:
    for key in (('url', norm_url(r['url'])), ('repo', r['source_repo_url'].lower().rstrip('/')), ('npm', r['npm_package'] if r['npm_package'] not in ('', 'not_checked') else ''),
                ('name', r['organisation'].lower() + '|' + re.sub(r'[^a-z0-9]', '', r['design_system'].lower()))):
        if key[1]:
            groups[key].add(r['slug'])
known = {frozenset(p) for p in DISTINCT}
unresolved = []
for key, g in groups.items():
    if len(g) < 2:
        continue
    roots = {by[s]['duplicate_of'] or s for s in g}
    if len(roots) > 1 and frozenset(g) not in known:
        unresolved.append((key[0], sorted(g)))
check('identity', 'every group of rows sharing URL, repository, package or organisation+name is resolved (marked duplicate or recorded as distinct)', unresolved)

# ---------- required, types, values, ranges
check('fields', 'required fields are filled (url may be empty only for an out-of-scope row whose notes say no documentation site was found)',
      [(r['slug'], c) for r in rows for c in REQUIRED if r[c] == '' and not (c == 'url' and r['in_scope'] == 'no' and 'no public documentation site' in r['row_notes'])])
check('fields', 'integer fields parse as non-negative integers', [(r['slug'], c, r[c]) for r in rows for c in INT if r[c] != '' and not re.fullmatch(r'\d+', r[c])])
check('fields', 'numeric fields parse as non-negative numbers', [(r['slug'], c, r[c]) for r in rows for c in NUM if r[c] != '' and not re.fullmatch(r'\d+(\.\d+)?', r[c])])
check('fields', 'date fields are ISO dates', [(r['slug'], c, r[c]) for r in rows for c in DATES if r[c] != '' and not isdate(r[c])])
check('fields', 'URL fields start with http(s)://', [(r['slug'], c) for r in rows for c in URLS if r[c] and not r[c].startswith(('http://', 'https://'))])
check('fields', 'categorical fields hold only allowed values', [(r['slug'], c, r[c]) for r in rows for c, a in ALLOWED.items() if r[c] not in a])
f = lambda r, c: float(r[c]) if r[c] != '' else None
check('ranges', 'release_same_day_share is within 0-1', [r['slug'] for r in rows if r['release_same_day_share'] != '' and not 0 <= f(r, 'release_same_day_share') <= 1])
check('ranges', 'release_gap_median_days is within 0-730', [r['slug'] for r in rows if r['release_gap_median_days'] != '' and not 0 <= f(r, 'release_gap_median_days') <= 730])
check('ranges', 'release_count_used does not exceed npm_versions_total', [r['slug'] for r in rows if r['release_count_used'] != '' and int(r['release_count_used']) > int(r['npm_versions_total'] or 0)])
check('ranges', 'component_count_package is within 0-500', [r['slug'] for r in rows if r['component_count_package'] != '' and int(r['component_count_package']) > 500])
check('ranges', 'site page counts exist only for the two case studies', [r['slug'] for r in rows if r['component_count_site_pages'] and r['slug'] not in ('gov-uk-design-system', 'carbon-design-system')])

# ---------- consistency
check('consistency', 'scope = out_of_scope exactly when in_scope = no', [r['slug'] for r in rows if (r['scope'] == 'out_of_scope') != (r['in_scope'] == 'no')])
check('consistency', 'in-scope rows carry the scope of their batch', [r['slug'] for r in rows if r['in_scope'] == 'yes' and r['scope'].replace('original_323', 'original') != r['batch']])
check('consistency', 'core rows are in scope, not duplicates, licence confirmed, mapping not rejected', [r['slug'] for r in rows if r['verification_tier'] == 'core' and not (
      r['in_scope'] == 'yes' and r['duplicate_of'] == '' and r['license_status'] == 'confirmed' and r['npm_mapping_verified'] != 'manual_rejected')])
check('consistency', 'license_status = conflict exactly when license_conflict = yes', [r['slug'] for r in rows if (r['license_status'] == 'conflict') != (r['license_conflict'] == 'yes')])
check('consistency', 'open_source is not_checked unless the licence is confirmed or in conflict', [r['slug'] for r in rows if r['open_source'] != 'not_checked' and r['license_status'] not in ('confirmed', 'conflict')])
check('consistency', 'a licence identifier is present only with a confirmed or conflicting statement', [r['slug'] for r in rows if r['license'] and r['license_status'] not in ('confirmed', 'conflict')])
check('consistency', 'npm_mapping_verified and npm_mapping_evidence are empty exactly when there is no package',
      [r['slug'] for r in rows if (r['npm_package'] == '') != (r['npm_mapping_verified'] == '') or ((r['npm_package'] in ('', 'not_checked')) != (r['npm_mapping_evidence'] == ''))])
check('consistency', 'no npm mapping is left unverified', [r['slug'] for r in rows if r['npm_package'] not in ('', 'not_checked') and not r['npm_mapping_verified'].startswith('manual_')])
check('consistency', 'release_gap_eligible = yes exactly when release_count_used >= 10', [r['slug'] for r in rows if r['release_count_used'] != '' and (r['release_gap_eligible'] == 'yes') != (int(r['release_count_used']) >= 10)])
check('consistency', 'release_automation_signal = signal_detected only with a recorded signal', [r['slug'] for r in rows if r['release_automation_signal'] == 'signal_detected' and 'release automation signals:' not in r['row_notes']])
check('consistency', 'release frequency is never recorded as an automation signal', [r['slug'] for r in rows if re.search(r'release automation signals:[^.]*stable releases in', r['row_notes'])])
check('consistency', 'component_count_method and component_count_validity agree', [r['slug'] for r in rows if not {
      'manual': r['component_count_validity'] in ('manual', 'manual_superseded_package'), 'auto_uncalibrated': r['component_count_validity'] == 'low_confidence',
      'none': r['component_count_validity'] in ('invalid', 'not_measured')}[r['component_count_method']]])

# ---------- analytical leakage
check('analytical', 'invalid component counts have no value in component_count_package', [r['slug'] for r in rows if r['component_count_validity'] == 'invalid' and r['component_count_package'] != ''])
check('analytical', 'automatic counts never enter the eligible component subset', [r['slug'] for r in rows if r['eligible_component_count'] == 'yes' and r['component_count_method'] != 'manual'])
check('analytical', 'eligible component counts: manual, medium/high confidence, >= 1, mapping evidenced', [r['slug'] for r in rows if r['eligible_component_count'] == 'yes' and not (
      r['component_count_validity'] == 'manual' and r['component_count_confidence'] in ('medium', 'high') and int(r['component_count_package']) >= 1
      and r['npm_mapping_evidence'] in ('repository_manifest', 'registry_repository'))])
dep = ['npm_latest_version', 'npm_first_publish', 'npm_last_publish', 'npm_versions_total', 'release_count_used', 'release_gap_median_days', 'release_gap_eligible',
       'release_same_day_share', 'release_window_start', 'npm_downloads_last_month', 'npm_peer_dependencies', 'component_count_package', 'component_count_auto_raw']
check('analytical', 'rejected package mappings keep no dependent values', [(r['slug'], c) for r in rows if r['npm_mapping_verified'] == 'manual_rejected' for c in dep if r[c] != ''])
check('analytical', 'out-of-scope rows are in no eligible subset', [r['slug'] for r in rows if r['in_scope'] == 'no' and 'yes' in (r['eligible_component_count'], r['eligible_release_cadence'], r['eligible_license_analysis'])])
check('analytical', 'duplicate listings are in no eligible subset', [r['slug'] for r in rows if r['duplicate_of'] and 'yes' in (r['eligible_component_count'], r['eligible_release_cadence'], r['eligible_license_analysis'])])
check('analytical', 'eligible release rows have n >= 10 and a median', [r['slug'] for r in rows if r['eligible_release_cadence'] == 'yes' and not (r['release_gap_eligible'] == 'yes' and r['release_gap_median_days'] != '')])
check('analytical', 'licence-analysis rows have a confirmed, non-conflicting licence', [r['slug'] for r in rows if r['eligible_license_analysis'] == 'yes' and not (r['license_status'] == 'confirmed' and r['license_conflict'] != 'yes')])

# ---------- evidence links
urls = [(r['slug'], c, u) for r in rows for c in cols for u in re.findall(r'https?://[^\s;]+', r[c])]
check('evidence', 'no evidence link uses the moving /latest tag of a registry', [x for x in urls if re.search(r'registry\.npmjs\.org/.+/latest\b', x[2])])
check('evidence', 'repository file links are pinned to a 40-character commit', [x for x in urls if re.search(r'github\.com/[^/]+/[^/]+/(blob|tree)/', x[2]) and not re.search(r'/(blob|tree)/[0-9a-f]{40}/', x[2])])
check('evidence', 'no evidence link contains raw brackets', [x for x in urls if re.search(r'[\[\]]', x[2])])

# ---------- dates and windows
check('dates', 'npm_first_publish <= npm_last_publish <= checked_on', [r['slug'] for r in rows if r['npm_first_publish'] and not (r['npm_first_publish'] <= r['npm_last_publish'] <= r['checked_on'])])
check('dates', 'repo_last_commit_date <= checked_on', [r['slug'] for r in rows if r['repo_last_commit_date'] and r['repo_last_commit_date'] > r['checked_on']])
check('dates', 'release_window_start lies within the 730 days before checked_on', [r['slug'] for r in rows if r['release_window_start'] and not (str(D - timedelta(days=729)) <= r['release_window_start'] <= r['checked_on'])])
check('dates', 'release_window_start is not before the first publish', [r['slug'] for r in rows if r['release_window_start'] and r['release_window_start'] < r['npm_first_publish']])
check('dates', 'checked_on is the single collection date for every row', [r['slug'] for r in rows if r['checked_on'] != CHECK_DATE])
check('dates', 'review_date is set exactly for reviewed rows and is not before checked_on', [r['slug'] for r in rows if (r['review_method'] == 'ai_assisted') != bool(r['review_date']) or (r['review_date'] and r['review_date'] < r['checked_on'])])
check('dates', 'every re-fetch named in evidence_refetched is dated on the review date', [r['slug'] for r in rows if r['evidence_refetched'] and set(re.findall(r'\d{4}-\d\d-\d\d', r['evidence_refetched'].split('still end')[0])) - {r['review_date']}])

# ---------- provenance wording
check('provenance', 'no note says a review was made "by hand", "manually" or by a human', [(r['slug'], c) for r in rows for c in ('row_notes', 'component_count_note')
      if re.search(r'\b(by hand|manually|manual review|human review|independent(ly)? (review|validat))', r[c], re.I)])

fails = [x for x in res if x['violations']]
save_json(res, 'structural_validation.json')
md = [f'# Structural validation - {VERSION}', '', f'{len(rows)} records, {len(cols)} fields. {len(res)} checks executed by `scripts/32_structural_validation.py`: '
      f'{len(res) - len(fails)} passed, {len(fails)} failed.', '', '| Group | Check | Violations | Exceptions |', '|---|---|---|---|']
for x in res:
    md.append(f"| {x['group']} | {x['check']} | {x['violations']} | {'; '.join(x['exceptions'])[:300]} |")
md += ['', '## Recorded as distinct, not duplicates', ''] + [f'- {a} / {b}: {why}' for (a, b), why in DISTINCT.items()]
md += ['', '## Marked as duplicate listings (kept in the catalogue, excluded from every eligible subset)', ''] + [f'- `{s}` -> `{p}` ({b})' for s, (p, b) in DUPLICATE_OF.items()]
open(os.path.join(OUT, 'structural_validation_report.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
for x in res:
    print(('FAIL' if x['violations'] else 'PASS'), f"[{x['group']}] {x['check']}", (x['exceptions'][:3] if x['violations'] else ''))
print(len(res), 'checks,', len(fails), 'failed')
sys.exit(1 if fails else 0)
