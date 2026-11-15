"""Build the dataset (v28 schema, extended in v29) from the frozen v27 file, the v29 additions and the work/*.json evidence.

Nothing is typed in by hand per row: every v28 cell is derived by a rule in this file from
  * the frozen v27 CSV, or
  * an evidence file produced by scripts 01-07 (each records its source and date).

Outputs (out/):
  design_systems_v28.csv            all 323 rows, new schema
  design_systems_v28_core.csv       rows with verification_tier == core
  changelog_v27_to_v28.csv          one line per changed or newly created cell: row, column, old, new, source, change_type
  column_map_v27_to_v28.csv         what happened to each of the 100 v27 columns

Controlled vocabulary for categorical cells: yes / no / partial / not_checked / unknown, plus the
column-specific values listed in docs/data_dictionary.md. An empty cell means "not applicable"
(e.g. npm fields of a system without an npm package), never "no".
"""
import csv, json, os, re, urllib.parse, collections
from common import *
from component_notes_en import NOTES_EN, COMPONENT_RULE
from additions_v29 import ADDITIONS, INDUSTRY_EXISTING
from additions_v30 import ADDITIONS_V30, INDUSTRY_EXISTING_V30, ADD_NOTES_V30
INDUSTRY_EXISTING = dict(INDUSTRY_EXISTING, **INDUSTRY_EXISTING_V30)

D = CHECK_DATE
rows27 = read_v27()
ORG_ROWS = collections.Counter(r['organisation'] for r in rows27)
facts = repo_facts()
LIC = load_json('licenses.json')
GH = load_json('github.json')
REACH = load_json('reachability.json')
DOCS = load_json('docs.json')
CAD = load_json('release_cadence.json')
CARBON = load_json('carbon_count.json')
SCAN = load_json('homepage_scan.json')
AUTO = load_json('auto_counts.json')
DL = load_json('npm_downloads.json')
WD = load_json('wikidata_category.json')
CREV = load_json('category_reviewed.json')
import csv as _csv
PREV_REPO = {x['slug']: x['source_repo_url'] for x in _csv.DictReader(open(os.path.join(BASE, 'out_v30_frozen', 'design_systems_v30.csv'), encoding='utf-8'))}
CLS = load_json('changelog_scope.json')
LCONF = load_json('license_conflicts.json')
RM = load_json('release_metrics.json')
CVAL = load_json('component_validity.json')
MC32 = load_json('manual_counts_v32.json')
NME = load_json('npm_mapping_evidence.json')
from duplicates_review import DUPLICATE_OF
REVIEW_DAY = '2026-11-15'


def ai_wording(t):
    """Every item-by-item review in this dataset was made by an AI assistant (Claude); no text may suggest a human reviewer."""
    t = re.sub(r'\b(reviewed|counted|checked|read|assigned) by hand\b', r'\1 item by item (AI-assisted)', t)
    t = re.sub(r'\bby hand\b', 'item by item (AI-assisted)', t)
    t = re.sub(r'\bmanual review\b', 'AI-assisted review', t)
    t = re.sub(r'\breviewed manually\b', 'reviewed item by item (AI-assisted)', t)
    t = re.sub(r'\bmanually\b', 'item by item (AI-assisted)', t)
    return t.replace('(AI-assisted) (AI-assisted)', '(AI-assisted)')
from component_audit import REVISED as AUDIT_REVISED, WITHDRAWN as MANUAL_WITHDRAWN
AUDIT_LISTS = load_json('component_audit_lists.json')
# manual counts whose counted items are saved: audit lists, the v32 random sample, and the Carbon decision script
LIST_SAVED = {'@carbon/react': 'scripts/04_carbon_manual_count.py'}
from npm_mapping_review import CORRECTED, REJECTED, OK_NOTES

# v31: rows whose scope decision was revised after reading the repository (reason goes to row_notes)
SCOPE_OVERRIDE = {
 'diia': 'backend package of protobuf and TypeScript type definitions for server-driven UI (README: "shared node.js design system protobuf components"); '
         'it contains no UI component implementation and no public documentation site of a Diia design system was found',
}
# v31: documented component pages on the system's own site, counted by hand for the two case studies of the thesis
SITE_PAGES = {
 'gov-uk-design-system': (37, 'https://design-system.service.gov.uk/components/',
    'pages listed under Components, read 2026-11-15; govuk-frontend 6.6.0 was current. The package has 39 component folders: hint and label have no page of their own, and the page "Text input" is the folder input.'),
 'carbon-design-system': (42, 'https://carbondesignsystem.com/components/overview/components/',
    'entries of the Components navigation without the Overview entry, read 2026-11-15 (page last updated 2026-08-18); @carbon/react 1.120.0 was current on npm. '
    'The website repository (carbon-design-system/carbon-website, src/pages/components) has 43 component folders, the figure used earlier: the folder overflow-menu is not listed in the navigation. '
    'The overview page shows 41 tiles (one UI shell tile for three pages, plus a Multiselect tile that links into Dropdown).'),
}
ADD_INDUSTRY = {re.sub(r'[^a-z0-9]+', '-', n.lower()).strip('-'): ind for _, n, _, _, _, ind in ADDITIONS}
OPEN_LICENSES = re.compile(r'^(MIT|ISC|0BSD|Apache-2\.0|BSD-[23]-Clause|MPL-2\.0|(A|L)?GPL-[23]\.[01](\+|-only|-or-later)?|EUPL-1\.[12]|EPL-[12]\.0|Unlicense|CC0-1\.0|etalab-2\.0)$')
TARBALL_VER = {p: v for p, v, _ in load_json('tarball_index.json')}

COLUMNS = [
 'slug', 'organisation', 'organisation_rows', 'design_system', 'url', 'category', 'category_basis', 'industry', 'source_list', 'batch', 'in_scope', 'scope', 'duplicate_of', 'verification_tier',
 'reachability', 'reachability_evidence',
 'homepage_mentions_docs', 'homepage_mentions_figma', 'homepage_mentions_storybook', 'homepage_mentions_changelog',
 'homepage_mentions_design_tokens', 'homepage_mentions_dark_mode', 'homepage_mentions_accessibility', 'homepage_mentions_ai', 'llms_txt',
 'source_repo_url', 'source_repo_basis', 'github_candidates_rejected', 'repo_last_commit_date',
 'license', 'license_source', 'license_status', 'license_npm_declared', 'license_repo_file', 'license_conflict', 'license_conflict_detail', 'open_source', 'license_evidence_url',
 'npm_package', 'npm_mapping_verified', 'npm_mapping_evidence', 'npm_latest_version', 'npm_first_publish', 'npm_last_publish', 'npm_versions_total',
 'release_count_used', 'release_gap_median_days', 'release_gap_eligible', 'release_same_day_share', 'release_window_start', 'release_automation_signal', 'release_status',
 'npm_downloads_last_month', 'npm_peer_dependencies',
 'component_count_package', 'component_count_method', 'component_count_validity', 'component_count_review', 'component_count_confidence', 'component_count_auto_raw', 'component_count_note',
 'component_count_site_pages', 'component_count_site_pages_source',
 'color_count', 'css_custom_property_count', 'token_count_method', 'token_count_confidence',
 'font_family_detected', 'font_license_class', 'font_license_basis',
 'figma_search_status', 'figma_search_url',
 'docs_changelog', 'changelog_scope', 'docs_storybook', 'docs_component_docs', 'docs_accessibility', 'docs_figma_link', 'docs_evidence_urls',
 'eligible_component_count', 'eligible_release_cadence', 'eligible_license_analysis',
 'checked_on', 'review_date', 'review_method', 'evidence_refetched', 'row_notes',
]

SRC = {  # source statement written into the changelog for each v28 column
 'slug': 'derived from design_system name (v27); Serbian or empty slugs replaced',
 'organisation': 'v27', 'design_system': 'v27; non-English annotations translated; empty name filled from the repository README',
 'url': 'v27', 'category': 'host name of url; v27 label; Wikidata (scripts/18_wikidata_category.py, 2026-11-14)', 'category_basis': 'rule in 08_build_v28.py (domain patterns)',
 'source_list': 'v27 source_page; rows added in v29 / v30 are marked bank_search_added / automotive_search_added',
 'industry': 'review of the organisation (bank / other financial institution / automotive), 2026-11-14; scripts/additions_v29.py, additions_v30.py',
 'open_source': 'derived from license and license_status (list of open licences in 08_build_v28.py)', 'in_scope': 'v27 in_scope', 'verification_tier': 'rule: in_scope=yes AND not a duplicate listing AND (confirmed public repo OR npm package) AND license_status=confirmed AND npm mapping not rejected',
 'reachability': f'HTTP probes + DNS (dns.google), {D}; scripts/06_reachability.py', 'reachability_evidence': f'scripts/06_reachability.py, {D}',
 'llms_txt': f'scripts/16_homepage_scan.py: fetch of <origin>/llms.txt, {D}',
 'source_repo_url': f'scripts/05_github_candidates.py ({D}): git ls-remote + README/package.json at pinned commit + npm repository field',
 'source_repo_basis': 'scripts/05_github_candidates.py', 'github_candidates_rejected': 'scripts/05_github_candidates.py',
 'repo_last_commit_date': f'git log of the default branch HEAD, anonymous clone, {D}',
 'license': f'npm registry latest ({D}) or repository licence file at pinned commit; scripts/02_licenses.py',
 'license_source': 'scripts/02_licenses.py', 'license_status': 'scripts/02_licenses.py', 'license_evidence_url': 'scripts/02_licenses.py',
 'npm_package': 'v27', 'npm_latest_version': f'registry.npmjs.org/<pkg>/latest, {D}',
 'npm_first_publish': f'registry.npmjs.org time map, {D}', 'npm_last_publish': f'registry.npmjs.org time map, {D}',
 'npm_versions_total': f'registry.npmjs.org time map, {D}', 'npm_stable_releases_last_24m': f'registry.npmjs.org time map, {D}; scripts/03_release_cadence.py',
 'release_gap_median_days': f'registry.npmjs.org time map, {D}; stable versions, last 24 months; scripts/03_release_cadence.py',
 'npm_downloads_last_month': 'api.npmjs.org/downloads/point/last-month, period 2026-10-15..2026-11-13 (scripts/03_release_cadence.py)',
 'npm_peer_dependencies': f'registry.npmjs.org/<pkg>/latest peerDependencies, {D}',
 'component_count': 'published npm tarball of the version named in component_count_note; manual rule, or scripts/17_auto_component_count.py',
 'component_count_method': 'rule in 08_build_v28.py', 'component_count_confidence': 'v27 confidence labels translated; rule in 08_build_v28.py',
 'component_count_note': 'v27 method notes translated to English',
 'color_count': 'npm tarball CSS (regex) or manual validation recorded in v27', 'css_custom_property_count': 'npm tarball CSS (regex)',
 'token_count_method': 'v27 token_method / _v2 / _v3 merged', 'token_count_confidence': 'v27 validation_status',
 'font_family_detected': 'v27 font_primary_v2 (first non-generic font-family in package CSS)',
 'font_license_class': 'v27 font_license_v3 else v2, mapped to a controlled vocabulary', 'font_license_basis': 'rule in 08_build_v28.py',
 'figma_search_status': f'web search restricted to figma.com, {D}; publisher not confirmed', 'figma_search_url': f'web search, {D}',
 'docs_evidence_urls': f'scripts/07_docs_evidence.py, repository tree at pinned commit, {D}',
 'duplicate_of': 'scripts/duplicates_review.py',
 'checked_on': 'date of the automated collection', 'review_date': 'date of the later AI-assisted review that touched the row', 'review_method': 'derived',
 'evidence_refetched': 'derived from the review files', 'npm_mapping_evidence': f'scripts/29_npm_mapping_evidence.py, registry record and repository manifests at pinned commit',
 'component_count_review': 'derived from the count records', 'eligible_component_count': 'rule (see data dictionary)', 'eligible_release_cadence': 'rule (see data dictionary)',
 'eligible_license_analysis': 'rule (see data dictionary)', 'row_notes': 'compiled from v27 notes and the evidence files',
}
SRC.update({
 'scope': 'derived from in_scope and batch', 'batch': 'which collection round added the row (v27 file, v29 bank search, v30 automotive search)', 'organisation_rows': 'count of rows with the same organisation value',
 'changelog_scope': f'scripts/21_changelog_scope.py, repository tree and file content at pinned commit, {D}',
 'license_npm_declared': f'registry.npmjs.org/<pkg>/<version> license field, {D}', 'license_repo_file': f'licence file in the repository root at pinned commit, classified by scripts/02_licenses.py, {D}',
 'license_conflict': 'scripts/22_license_conflicts.py', 'license_conflict_detail': 'scripts/22_license_conflicts.py',
 'npm_mapping_verified': 'scripts/npm_mapping_review.py (manual review of registry records, 2026-11-15)',
 'release_count_used': f'registry.npmjs.org time map, {D}; stable versions in the last 730 days; scripts/23_release_metrics.py',
 'release_gap_eligible': 'rule: release_count_used >= 10', 'release_same_day_share': 'scripts/23_release_metrics.py', 'release_window_start': 'scripts/23_release_metrics.py',
 'release_automation_signal': f'repository tree at pinned commit and npm publisher of the latest version, {D}; scripts/23_release_metrics.py',
 'release_status': 'rule: last stable release within 365 days of checked_on; scripts/23_release_metrics.py',
 'component_count_package': 'published npm tarball of the version named in component_count_note; manual rule, or scripts/17_auto_component_count.py',
 'component_count_validity': 'scripts/24_component_validity.py', 'component_count_auto_raw': 'scripts/17_auto_component_count.py',
 'component_count_site_pages': 'pages counted by hand on the system site, 2026-11-15', 'component_count_site_pages_source': 'system site, 2026-11-15',
})
for c in COLUMNS:
    if c.startswith('homepage_mentions_'):
        SRC[c] = f'scripts/16_homepage_scan.py: documented keyword patterns on the static homepage HTML, {D}'
    if c.startswith('docs_') and c != 'docs_evidence_urls':
        SRC[c] = f'scripts/07_docs_evidence.py, repository tree at pinned commit, {D}'

SLUG_FIX = {'diia-javni-ui-sistem-nije-potvren': 'diia',
            'un-web-guidelines-brand-i-stil-nije-komponentni-sistem': 'un-web-guidelines',
            '': 'new-zealand-government-design-system'}
NAME_FIX = {'Diia (javni UI sistem nije potvrđen)': 'Diia (public UI system not confirmed)',
            'UN Web Guidelines (brand i stil; nije komponentni sistem)': 'UN Web Guidelines (brand and style; not a component system)',
            '': 'New Zealand Government Design System (Alpha)'}

GOV_LABELS = {'gov', 'gouv', 'govt', 'gob', 'gc', 'nhs', 'mil', 'admin', 'bund', 'overheid', 'gv'}
IGO_SUFFIX = ('un.org', 'undp.org', 'unicef.org', 'ilo.org', 'unhcr.org', 'who.int', 'wfp.org', 'worldbank.org', 'europa.eu')
V27_CAT = {'public_sector': 'public_sector', 'city_government': 'public_sector_local', 'international_org': 'international_org',
           'large_tech_or_company': 'company', 'nonprofit': 'nonprofit', 'education': 'education', 'bank_or_financial': 'company', 'automotive_company': 'company'}
FIGMA = {'zvanično': 'search_official_profile_found', 'verovatno': 'search_name_match', 'nejasno': 'search_ambiguous',
         'nema': 'search_no_match', 'nije proveravano': 'not_checked'}
CONF = {'visok': 'high', 'srednji': 'medium', 'nizak': 'low'}
FONT = {'open_license_OFL': 'open', 'open_license_UFL': 'open', 'open_license_OFL_GPL': 'open', 'open_license_OFL_fontsource': 'open',
        'proprietary_vendor': 'proprietary', 'paid_commercial_colophon': 'proprietary', 'paid_or_proprietary': 'unknown',
        'paid_commercial_unconfirmed': 'unknown', 'custom_unverified': 'unknown', 'open_license_OFL_unconfirmed': 'unknown',
        'custom_open_unverified': 'unknown', 'custom_government': 'unknown', 'restricted_government_use_unconfirmed': 'unknown',
        'noise_or_no_font_declared': 'not_checked', '': 'not_checked'}
SCOPE_EN = {'platform_guidelines_not_system': 'platform guidelines, not a design system', 'corporate_identity_guide': 'corporate identity guide',
            'brand_handbook_not_ds': 'brand handbook, not a design system', 'guidelines_not_code_system': 'guidelines without a code system',
            'legacy_material_2': 'legacy Material 2 site', 'content_style_guide_not_ds': 'content style guide, not a design system',
            'fluent_marketing_page': 'Fluent marketing page', 'writing_guide_not_ds': 'writing guide, not a design system',
            'github_repo_not_site': 'entry is a repository, not a documentation site', 'legacy_alta_docs': 'legacy Alta documentation',
            'platform_ui_wearable': 'platform UI guidance for wearables', 'style_guide_not_ds': 'style guide, not a design system',
            'brand_guide_not_ds': 'brand guide, not a design system', 'internal_wiki_no_public_code': 'internal wiki, no public code',
            'http_404': 'URL returned 404 at collection time', 'ok': ''}
TOKEN_SPECIAL = {
 'chakra-ui': dict(color=136, vars='', method='manual_validated', conf='high',
                   note='tokens: 136 colour values counted by hand in tokens/colors.js; the regex count was 138 (+2%).'),
 'grommet': dict(color=31, vars='', method='manual_validated', conf='medium',
                 note='tokens: 31 distinct colours in themes/base.js only; a regex over all bundled themes gives 106.'),
 'microsoft-fluent-2': dict(color=706, vars='', method='manual_validated', conf='medium',
                            note='tokens: about 706 colours in @fluentui/tokens (642 global + 64 brand), 72 alias entries; regex count 767 (+8%).'),
 'carbon-design-system': dict(color=166, vars=1120, method='companion_package_css_regex', conf='low',
                              note='tokens: counted in the companion package @carbon/styles; 1120 custom properties in total, about 125 of them semantic colour names (partial validation).'),
 'designsystemet': dict(color=218, vars=309, method='companion_package_css_regex', conf='low',
                        note='tokens: counted in the companion package @digdir/designsystemet-theme; 146 --ds-color-* custom properties verified by hand (218 is the number of distinct colour literals).'),
}


ADD_NOTES = {
 'revolut-ui-kit': 'npm: the package describes itself as a public shim of an internal package; no public repository or documentation site was found.',
 'sapphire-design-system': 'url: no public documentation site was found; the row points to the npm package page.',
 'vienna-ui': 'url: the repository is the public entry point; no separate documentation site was recorded.',
 'visa-product-design-system': 'industry: payment network, not a bank.',
 'coinbase-design-system': 'industry: crypto exchange, not a bank.',
}


def host_of(url):
    h = urllib.parse.urlparse(url).netloc.lower()
    return h[4:] if h.startswith('www.') else h


def category(r):
    host = host_of(r['url'])
    labels = host.split('.')
    v27 = r['category_heuristic']
    if any(host == s or host.endswith('.' + s) for s in IGO_SUFFIX) or host.endswith('.int'):
        return 'international_org', 'intergovernmental_domain'
    if any(l in GOV_LABELS for l in labels[1:]) or (labels and labels[-1] in ('gov', 'mil')):
        return ('public_sector_local' if v27 == 'city_government' else 'public_sector'), 'government_domain'
    if labels and (labels[-1] == 'edu' or (len(labels) > 2 and labels[-2] in ('ac', 'edu'))):
        return 'education', 'education_domain'
    if v27 in V27_CAT:
        return V27_CAT[v27], 'organisation_name_review'
    return 'unknown', 'not_verified'


def scan_merge(r, a_cols, b_cols):
    vals = []
    if r['http_status_2026_11_14'] == '200':
        vals += [r[c] for c in a_cols if r[c] in ('yes', 'no')]
    if r['homepage_scan_status'] == '200':
        vals += [r[c] for c in b_cols if r[c] in ('yes', 'no')]
    if 'yes' in vals:
        return 'yes'
    return 'no' if vals else 'not_checked'


def num(v):
    if v is None or v == '':
        return ''
    f = float(v)
    return int(f) if f == int(f) else f


def build_row(r):
    key = r['slug'] or ('row_' + r['url'])
    n, old, kind = {}, {}, {}

    def put(col, new, oldv='', k='recomputed'):
        n[col] = '' if new is None else new
        old[col] = oldv
        kind[col] = k

    put('slug', SLUG_FIX.get(r['slug'], r['slug']), r['slug'], 'corrected')
    put('organisation', r['organisation'], r['organisation'])
    put('design_system', NAME_FIX.get(r['design_system'], r['design_system']), r['design_system'], 'corrected')
    put('url', r['url'], r['url'])
    cat, basis = category(r)
    if r['slug'] == 'bank-of-canada-design-system':
        cat, basis = 'public_sector', 'organisation_name_review'  # central bank
    wd = WD.get(key, {})
    wd_note = ''
    if cat == 'unknown' and wd.get('status') == 'classified':
        cat, basis = wd['category'], wd['basis']
        wd_note = f"category: Wikidata {wd['entity']} ({wd['entity_label']}; instance of: {', '.join(c for c in wd['classes'] if c)[:120]})."

    rv = CREV.get(SLUG_FIX.get(r['slug'], r['slug']))
    if rv and (cat == 'unknown' or basis in ('wikidata_name_match', 'organisation_name_review')):
        cat, basis = rv['category'], 'wikidata_reviewed'
        how = {'website': 'its website (P856) matches the row URL', 'name': 'label or alias equals the organisation name',
               'alias': f"label or alias equals {rv['search_name']}, the organisation behind the row"}[rv['identity_link']]
        wd_note = (f"category: Wikidata {rv['entity']} ({rv['entity_label']}: {rv['description'][:90]}), reviewed by hand on {rv['review_date']}; identity: {how}.")
    put('category', cat, r['category_heuristic'], 'reclassified')
    put('category_basis', basis, '', 'new_column')
    industry = r.get('_industry') or INDUSTRY_EXISTING.get(r['slug'])
    put('industry', industry or 'not_checked', '', 'new_column')
    put('source_list', 'designsystems_directory' if 'designsystems.directory' in r['source_page'] else
        'bank_search_added' if r['source_page'].startswith('bank_search') else
        'automotive_search_added' if r['source_page'].startswith('automotive_search') else 'web_search_added', r['source_page'], 'vocabulary')
    slug_new = SLUG_FIX.get(r['slug'], r['slug'])
    in_scope = 'no' if (r['in_scope'] == 'no' or slug_new in SCOPE_OVERRIDE) else 'yes'
    put('in_scope', in_scope, r['in_scope'], 'vocabulary')
    put('scope', 'out_of_scope' if in_scope == 'no' else {'v27': 'original_323', 'v29_added': 'banking_extension', 'v30_added': 'automotive_extension'}[r['_origin']], '', 'new_column')
    put('organisation_rows', ORG_ROWS[r['organisation']], '', 'new_column')
    put('duplicate_of', DUPLICATE_OF.get(slug_new, ('', ''))[0], '', 'new_column')
    put('batch', {'v27': 'original', 'v29_added': 'banking_extension', 'v30_added': 'automotive_extension'}[r['_origin']], '', 'new_column')

    re_ = dict(REACH[key])
    sc = SCAN.get(key, {})
    scanned = sc.get('status') == 'scanned'
    if scanned and re_['reachability'] != 'reachable':
        re_['reachability'] = 'reachable'
        re_['evidence'] = f"HTTP {sc.get('http')} during the homepage scan on {D}; earlier probes: " + re_['evidence']
    put('reachability', re_['reachability'], f"{r['http_status_2026_11_14']}|{r['homepage_scan_status']}", 'new_evidence')
    put('reachability_evidence', re_['evidence'], '', 'new_column')
    reachable = re_['reachability'] == 'reachable'

    pairs = {
        'homepage_mentions_docs': ([], ['docs_link_on_homepage']),
        'homepage_mentions_figma': (['kw_figma'], ['ui_kit_figma_link_homepage']),
        'homepage_mentions_storybook': (['kw_storybook'], ['storybook_on_homepage']),
        'homepage_mentions_changelog': (['kw_changelog'], []),
        'homepage_mentions_design_tokens': (['kw_design_tokens'], []),
        'homepage_mentions_dark_mode': (['kw_dark_mode'], ['dark_mode_on_homepage']),
        'homepage_mentions_accessibility': (['kw_accessibility_statement', 'kw_wcag'], ['accessibility_mention_homepage']),
        'homepage_mentions_ai': ([], ['ai_mention_homepage']),
    }
    for col, (a, b) in pairs.items():
        flag = col.replace('homepage_mentions_', '')
        v = ('yes' if sc['flags'][flag] else 'no') if scanned else 'not_checked'
        put(col, v, '|'.join(f'{c}={r[c]}' for c in a + b), 'rescanned')
    l27 = r['llms_txt']
    llms = ('yes' if sc.get('llms_txt') else 'no') if scanned else 'not_checked'
    put('llms_txt', llms, l27, 'rescanned')

    g = GH[key]
    repo = g['github_repo']
    put('source_repo_url', repo_web(repo) if repo else '', r['github_primary'], 'verified')
    put('source_repo_basis', g['github_repo_basis'] if repo else '', '', 'new_column')
    rej = '; '.join(f"{repo_web(c) if c.startswith('gitlab:') else c} [{why}]" for c, why in g['rejected'])
    put('github_candidates_rejected', rej, r['github_links_found'], 'verified')
    put('repo_last_commit_date', g['head_commit_date'] if repo else '', r['github_last_commit'], 'recomputed')

    L = LIC[key]
    put('license', L['license'], r['source_license'], 'verified')
    put('license_source', L['license_source'], '', 'new_column')
    pkg = r['npm_package'].strip()
    latest = {}
    if pkg:
        p = os.path.join(WORK, 'npm_latest', pkg.replace('/', '__') + '.json')
        latest = json.load(open(p)) if os.path.exists(p) else {}

    def pin(u):  # registry URLs name the exact version that was read, not the moving "latest" tag
        return u.replace(f'/{pkg}/latest', f"/{pkg}/{latest['version']}") if pkg and latest.get('version') else u

    lc = LCONF[key]
    lstatus = 'conflict' if lc['conflict'] == 'yes' else L['license_status']
    put('license_status', lstatus, '', 'new_column')
    put('license_npm_declared', L.get('npm_declared', ''), '', 'new_column')
    put('license_repo_file', L.get('repo_file_license', ''), '', 'new_column')
    put('license_conflict', lc['conflict'], '', 'new_column')
    put('license_conflict_detail', pin(lc['detail']), '', 'new_column')
    osrc = 'not_checked'
    if lstatus == 'confirmed':
        osrc = 'yes' if OPEN_LICENSES.match(L['license']) else 'no'
    elif lstatus == 'conflict' and all(OPEN_LICENSES.match(v) for v in lc['values']):
        osrc = 'yes'  # every conflicting statement is an open-source licence
    put('open_source', osrc, '', 'new_column')
    put('license_evidence_url', pin(L['license_evidence_url']), r['source_license_evidence'], 'verified')

    review = r.get('_npm_review', '')
    put('npm_package', pkg if review != 'manual_rejected' else 'not_checked', r['npm_package'])
    put('npm_mapping_verified', review, '', 'new_column')
    put('npm_mapping_evidence', NME[key]['evidence'] if pkg and key in NME else '', '', 'new_column')
    cad = CAD.get(pkg) if pkg else None
    pm = RM['packages'].get(pkg) if pkg else None
    put('npm_latest_version', latest.get('version', '') if pkg else '', r['npm_latest'])
    put('npm_first_publish', cad['first_publish'] if cad else '', r['first_publish'])
    put('npm_last_publish', cad['last_publish'] if cad else '', r['last_publish'])
    put('npm_versions_total', cad['n_all'] if cad else '', r['npm_versions'])
    assert not (cad and pm) or cad['n_stable_last24m'] == pm['release_count_used'], pkg
    put('release_count_used', pm['release_count_used'] if pm else '', r['versions_last_12m'], 'redefined')
    put('release_gap_median_days', num(cad['median_stable_last24m']) if cad else '', r['median_gap_days'], 'redefined')
    put('release_gap_eligible', (pm['release_gap_eligible'] if n['release_gap_median_days'] != '' else 'no') if pm else '', '', 'new_column')
    put('release_same_day_share', pm['same_day_share'] if pm and pm['same_day_share'] is not None else '', '', 'new_column')
    put('release_window_start', pm['release_window_start'] if pm else '', '', 'new_column')
    ra = RM['rows'][key]
    put('release_automation_signal', ra['release_automation_signal'], '', 'new_column')
    put('release_status', pm['release_status'] if pm else 'unknown', '', 'new_column')
    put('npm_downloads_last_month', DL.get(pkg, {}).get('downloads', '') if pkg else '', r['npm_downloads_last_month'])
    peers = ','.join(sorted((latest.get('peerDependencies') or {}).keys())) if pkg else ''
    put('npm_peer_dependencies', (peers or 'none') if pkg else '', r['frontend_hint_npm_peerdeps'])

    # ---- component count: one value, labelled by method; manual and automatic values are never mixed unlabelled
    old_cc = f"manual_v2={r['manual_component_count_v2']}|manual_v1={r['components_manual_count']}|auto_v2={r['components_auto_v2']}|auto_v1={r['components_auto_estimate']}"
    # a manual count made on a package that was later replaced in review stays, labelled with the package it was made on
    cpkg = r['_npm_replaced'] if r.get('_npm_replaced') in NOTES_EN else pkg
    superseded = f' Counted on the superseded package {cpkg}; the current package {pkg} was not recounted.' if cpkg != pkg else ''
    ver = TARBALL_VER.get(cpkg, '')
    cc, meth, conf, note = '', 'none', '', ''
    if pkg == '@carbon/react':
        cc, meth, conf = CARBON['count'], 'manual', 'medium'
        note = NOTES_EN[pkg] + f" Counted on version {CARBON['version']}."
    elif r['manual_component_count_v2'] != '':
        cc, meth, conf = int(r['manual_component_count_v2']), 'manual', CONF[r['manual_count_confidence']]
        note = NOTES_EN[cpkg] + f' Counted on version {ver}.' + superseded
    elif r['components_manual_count'] != '':
        cc, meth, conf = int(r['components_manual_count']), 'manual', 'medium'
        note = NOTES_EN[cpkg] + f' Counted on version {ver}.' + superseded
    elif pkg in MC32['packages']:
        m = MC32['packages'][pkg]
        cc, meth, conf = m['manual'], 'manual', 'medium'
        note = (f"Export names of the type entry reviewed by hand on 2026-11-15 (scripts/27_manual_counts_v32.py lists every counted name): sub-parts and variants merged into their component; "
                f"providers, hooks, utilities, enums and icons excluded. Counted on version {m['version']}. The automatic counter gives {m['auto']} for the same version.")
    elif pkg and AUTO['counts'].get(pkg, {}).get('status') == 'ok' and AUTO['counts'][pkg]['auto_count'] > 0:
        a, cal = AUTO['counts'][pkg], AUTO['calibration']
        cc, meth, conf = a['auto_count'], 'auto_uncalibrated', 'low'
        note = (f"Automatic count (scripts/17_auto_component_count.py) on version {a['version']}: component-like exports of the type entry "
                f"{a['entry']}, families collapsed" + (f", library prefix {a['library_prefix']} stripped" if a.get('library_prefix') else '') + '. '
                f"Agreement with manual counts on {cal['n_pairs']} packages: median ratio auto/manual {cal['median_ratio']} "
                f"(interquartile range {cal['q1']}-{cal['q3']}, range {cal['min']}-{cal['max']}); the comparison was not used to correct the count. Exclude from aggregates.")
    elif pkg in NOTES_EN:
        note = NOTES_EN[pkg]
    elif pkg and pkg in AUTO['counts']:
        note = 'Not counted: ' + {'no_type_declarations': 'the package ships no type declarations', 'no_type_entry': 'no type entry file found in the package',
                                  'no_tarball': 'tarball not available'}.get(AUTO['counts'][pkg]['status'], 'automatic count returned zero') + '.'
    cv = CVAL.get(pkg) if pkg else None
    raw = cv['auto_raw'] if cv and cv['auto_raw'] > 0 else ''
    validity = 'manual' if meth == 'manual' else 'not_measured'
    if meth == 'auto_uncalibrated':
        validity = cv['validity']
        if validity == 'invalid':
            note = (f"Automatic count {cc} on version {AUTO['counts'][pkg]['version']} withdrawn as invalid ({cv['reason']}). "
                    'The raw result is kept in component_count_auto_raw for traceability only.')
            cc, meth, conf = '', 'none', ''
    elif meth == 'none' and cv and cv['auto_raw'] == 0:
        note = (note + ' ' if note else '') + 'The automatic counter ran and found no component-like export (measurement failed, not a count of zero).'
    review = r.get('_npm_review', '')
    if slug_new in AUDIT_REVISED:
        apkg, aver, anames, aunit, aexcl, aamb = AUDIT_REVISED[slug_new]
        assert apkg == pkg, (slug_new, apkg, pkg)
        old_val = cc
        cc, meth, conf, validity = len(anames.split()), 'manual', 'medium', 'manual'
        note = (f"Revised in the evidence audit of {REVIEW_DAY} (AI-assisted; was {old_val if old_val != '' else 'none'}). Unit: {aunit}. Merged or excluded: {aexcl}. "
                f"Counted on version {aver}; the counted names are listed in out/component_count_audit.csv. {aamb}")
    if meth == 'manual' and slug_new in MANUAL_WITHDRAWN:
        note = f"Manual count {cc} withdrawn in the evidence audit of {REVIEW_DAY}: {MANUAL_WITHDRAWN[slug_new]}. " + note
        raw, cc, meth, conf, validity = (raw or ''), '', 'none', '', 'invalid'
    elif meth == 'manual' and cpkg != pkg:
        validity = 'manual_superseded_package'
    creview = ''
    if validity in ('manual', 'manual_superseded_package'):
        creview = 'ai_assisted_list_saved' if (pkg in MC32['packages'] or cpkg in LIST_SAVED or slug_new in AUDIT_LISTS) else 'ai_assisted_no_list'
    put('component_count_package', cc, old_cc, 'merged')
    put('component_count_method', meth, r['components_auto_v2_status'] or r['components_manual_status'], 'merged')
    put('component_count_validity', validity, '', 'new_column')
    put('component_count_review', creview, '', 'new_column')
    put('component_count_confidence', conf, r['manual_count_confidence'], 'vocabulary')
    put('component_count_auto_raw', raw, '', 'new_column')
    put('component_count_note', ai_wording(note), r['manual_component_method_v2'], 'translated')
    sp = SITE_PAGES.get(slug_new)
    put('component_count_site_pages', sp[0] if sp else '', '', 'new_column')
    put('component_count_site_pages_source', f'{sp[1]} ({sp[2]})' if sp else '', '', 'new_column')

    # ---- tokens
    old_tok = f"css_colors={r['color_count_css']}|css_vars={r['css_var_count']}|validated={r['validated_color_primitive']}|companion={r['token_companion_css_colors']}"
    tnote = ''
    sp = TOKEN_SPECIAL.get(r['slug'])
    if sp:
        color, cvars, tmeth, tconf, tnote = sp['color'], sp['vars'], sp['method'], sp['conf'], sp['note']
    elif r['token_method_v2']:
        c1, v1 = int(r['color_count_css'] or 0), int(r['css_var_count'] or 0)
        if c1 or v1:
            color, cvars, tmeth, tconf = c1, v1, 'package_css_regex', 'low'
            if r['token_companion_css_colors']:
                tnote = f"tokens: the companion package {r['token_companion_package']} has {r['token_companion_css_colors']} distinct colour literals (regex)."
        else:
            color, cvars, tmeth, tconf = '', '', 'no_css_in_package', ''
    else:
        color, cvars, tmeth, tconf = '', '', 'none', ''
    put('color_count', color, old_tok, 'merged')
    put('css_custom_property_count', cvars, old_tok, 'merged')
    put('token_count_method', tmeth, r['token_method_v3'] or r['token_method_v2'] or r['token_method'], 'merged')
    put('token_count_confidence', tconf, r['validation_status'], 'merged')

    # ---- fonts
    fam = r['font_primary_v2']
    f27 = r['font_license_v3'] or r['font_license_v2']
    fclass = FONT.get(f27, 'unknown') if fam else 'not_checked'
    fbasis = 'none'
    fnote = ''
    if fam:
        fbasis = 'web_search' if f27 in ('paid_commercial_colophon', 'open_license_OFL_fontsource') else 'font_name_lookup'
    if r['slug'] == 'gov-uk-design-system' and fam:
        fclass, fbasis = 'restricted', 'repo_doc'
        fnote = ('font: GDS Transport must be used on service.gov.uk and an alternative typeface elsewhere '
                 '(https://github.com/alphagov/govuk-design-system/blob/5f31aa7e06a2d9324e6fd4289eeaf815c4a00d46/src/styles/typeface/index.md).')
    put('font_family_detected', fam, r['font_primary_v2'])
    put('font_license_class', fclass, f27, 'vocabulary')
    put('font_license_basis', fbasis, r['font_evidence'], 'new_column')

    fs = FIGMA[r['figma_community_status']]
    put('figma_search_status', fs, r['figma_community_status'], 'vocabulary')
    put('figma_search_url', r['figma_community_url'] if fs not in ('search_no_match', 'not_checked') else '', r['figma_community_url'])

    d = DOCS.get(key, {})
    oldmap = {'docs_changelog': 'docs_changelog', 'docs_storybook': 'docs_live_examples_or_storybook', 'docs_component_docs': 'docs_components_documented',
              'docs_accessibility': 'docs_accessibility_guidance', 'docs_figma_link': 'docs_figma_on_homepage'}
    ev = []
    cl = CLS[key]
    for col, oc in oldmap.items():
        if col == 'docs_changelog':
            put(col, cl['status'], r[oc], 'new_evidence')
            if cl['status'] == 'yes':
                ev.append(f"docs_changelog={cl['url']}")
            elif cl.get('other'):
                ev.append(f"changelog_other={cl['other']}")
            put('changelog_scope', cl['scope'], '', 'new_column')
            continue
        put(col, 'yes' if col in d else 'not_checked', r[oc], 'new_evidence')
        if col in d:
            ev.append(f'{col}={d[col]}')
    put('docs_evidence_urls', ' ; '.join(ev), r['docs_check_note'], 'new_evidence')

    put('checked_on', D, r['last_checked'])
    # eligibility for the thesis analyses: scope AND the validity of the measure concerned (not one blanket filter)
    primary = n['duplicate_of'] == ''
    mapped = primary and n['npm_mapping_verified'] in ('manual_ok', 'manual_corrected') and n['npm_mapping_evidence'] in ('repository_manifest', 'registry_repository')
    put('eligible_component_count', 'yes' if in_scope == 'yes' and mapped and n['component_count_validity'] == 'manual' and n['component_count_confidence'] in ('medium', 'high')
        and int(n['component_count_package']) >= 1 else 'no', '', 'new_column')
    put('eligible_release_cadence', 'yes' if in_scope == 'yes' and mapped and n['release_gap_eligible'] == 'yes' and n['release_gap_median_days'] != '' else 'no', '', 'new_column')
    put('eligible_license_analysis', 'yes' if in_scope == 'yes' and primary and n['license_status'] == 'confirmed' else 'no', '', 'new_column')
    # what was reviewed or fetched again after the collection date
    refetched = []
    if review == 'manual_corrected':
        refetched.append(f'npm registry record, time map and tarball of {pkg} ({REVIEW_DAY}; release measures still end at the cut-off {D})')
    if n['source_repo_basis'] == 'manual_review' or (review == 'manual_corrected' and (n['source_repo_url'] != PREV_REPO.get(slug_new, n['source_repo_url']))):
        refetched.append(f'repository tree ({REVIEW_DAY})')
    if n['category_basis'] == 'wikidata_reviewed':
        refetched.append(f'Wikidata entity ({REVIEW_DAY})')
    if n['component_count_site_pages'] != '':
        refetched.append(f'component pages of the site ({REVIEW_DAY})')
    if slug_new in DUPLICATE_OF:
        notes_dup = f"duplicate listing of {DUPLICATE_OF[slug_new][0]} ({DUPLICATE_OF[slug_new][1]}); AI-assisted review {REVIEW_DAY}."
    reviewed_row = bool(review or slug_new in DUPLICATE_OF or n['category_basis'] == 'wikidata_reviewed' or slug_new in SCOPE_OVERRIDE or n['component_count_site_pages'] != ''
                        or n['component_count_review'] == 'ai_assisted_list_saved' or slug_new in MANUAL_WITHDRAWN or slug_new in AUDIT_REVISED)
    put('review_date', REVIEW_DAY if reviewed_row else '', '', 'new_column')
    put('review_method', 'ai_assisted' if reviewed_row else 'none', '', 'new_column')
    put('evidence_refetched', '; '.join(refetched), '', 'new_column')
    notes = [notes_dup] if slug_new in DUPLICATE_OF else []
    if slug_new in SCOPE_OVERRIDE:
        notes.append('scope: excluded in v31 - ' + SCOPE_OVERRIDE[slug_new] + '.')
    elif r['in_scope'] == 'no':
        notes.append('scope: excluded - ' + (SCOPE_EN.get(r['exclude_reason'], r['exclude_reason']) or 'see v27') + '.')
    elif r['exclude_reason'] and SCOPE_EN.get(r['exclude_reason'], r['exclude_reason']):
        notes.append('scope note: ' + SCOPE_EN.get(r['exclude_reason'], r['exclude_reason']) + '.')
    if r['in_scope'] == 'yes_stale_release':
        notes.append('scope note: flagged in v27 as having a stale last release.')
    if re_['reachability'] == 'dead_confirmed':
        notes.append('url: the host of the recorded URL no longer resolves; the system itself may live elsewhere.')
    if L['note']:
        notes.append('licence: ' + L['note'] + '.')
    if r['github_primary'] and repo and re.sub(r'^https://gitlab\.com/', 'gitlab:', r['github_primary']).lower() != repo.lower():
        notes.append(f"repository: v27 listed {r['github_primary']}; replaced by the repository named in the npm package metadata.")
    if wd_note:
        notes.append(wd_note)
    if r['slug'] in ADD_NOTES_V30:
        notes.append(ADD_NOTES_V30[r['slug']])
    if review == 'manual_corrected':
        notes.append(f"npm: {r['_npm_replaced']} ({'found by scripts/14_discover_npm.py' if r.get('_npm_basis') else 'from the v27 file'}) replaced by {pkg} after manual review on 2026-11-15: {CORRECTED[r['slug']][1]}.")
        if r['token_method_v2'] or r['font_primary_v2']:
            notes.append(f"tokens and font: measured on the superseded package {r['_npm_replaced']}.")
    elif review == 'manual_rejected':
        notes.append(f"npm: {r['_npm_replaced']} (found by scripts/14_discover_npm.py) rejected after manual review on 2026-11-15: {REJECTED[r['slug']]}. npm fields withdrawn.")
    elif review == 'manual_ok' and not r.get('_npm_basis') and r['slug'] in OK_NOTES:
        notes.append(f"npm: mapping reviewed on 2026-11-15 ({OK_NOTES[r['slug']]}).")
    elif r.get('_npm_basis'):
        notes.append(f"npm: package identified in v29 by scripts/14_discover_npm.py (link: {r['_npm_basis']}); reviewed manually on 2026-11-15"
                     + (f" ({OK_NOTES[r['slug']]})." if r['slug'] in OK_NOTES else '.'))
    if ra['signals']:
        notes.append('release automation signals: ' + '; '.join(ra['signals']) + '.')
    if cl.get('other'):
        notes.append('changelog: ' + cl['other_kind'] + ' (see changelog_other in docs_evidence_urls).')
    if r['slug'] in ADD_NOTES:
        notes.append(ADD_NOTES[r['slug']])
    if tnote:
        notes.append(tnote)
    if fnote:
        notes.append(fnote)
    if r['design_system'] == '' and n['design_system']:
        notes.append('name: taken from the title of the repository README.')
    put('row_notes', ai_wording(' '.join(notes)), r['unverified_items'], 'translated')
    return key, n, old, kind


def main():
    os.makedirs(OUT, exist_ok=True)
    built = [build_row(r) for r in rows27]
    # verification tier (needs the finished row)
    for key, n, old, kind in built:
        core = (n['in_scope'] == 'yes' and n['duplicate_of'] == '' and bool(n['source_repo_url'] or n['npm_package'] not in ('', 'not_checked')) and n['license_status'] == 'confirmed'
                and n['npm_mapping_verified'] != 'manual_rejected')
        n['verification_tier'] = 'core' if core else 'catalog'
        old['verification_tier'] = ''
        kind['verification_tier'] = 'new_column'
    slugs = [n['slug'] for _, n, _, _ in built]
    assert len(set(slugs)) == len(slugs), 'duplicate slug'
    with open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for _, n, _, _ in built:
            w.writerow({c: n[c] for c in COLUMNS})
    with open(os.path.join(OUT, f'design_systems_{VERSION}_core.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for _, n, _, _ in built:
            if n['verification_tier'] == 'core':
                w.writerow({c: n[c] for c in COLUMNS})
    nlog = 0
    with open(os.path.join(OUT, f'changelog_v27_to_{VERSION}.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['slug', 'slug_v27', 'column', 'old_value_v27', 'new_value', 'source', 'change_type'])
        for (key, n, old, kind), r in zip(built, rows27):
            for c in COLUMNS:
                if str(n[c]) != str(old[c]):
                    w.writerow([n['slug'], r['slug'] if r.get('_origin') == 'v27' else '', c, old[c], n[c], SRC.get(c, ''), kind[c] if r.get('_origin') == 'v27' else 'row_' + r['_origin']])
                    nlog += 1
    json.dump({'cols': COLUMNS, 'rows': [[n[c] for c in COLUMNS] for _, n, _, _ in built]},
              open(os.path.join(WORK, f'{VERSION}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    core = [n for _, n, _, _ in built if n['verification_tier'] == 'core']
    print('rows', len(built), 'columns', len(COLUMNS), 'core', len(core), 'changelog lines', nlog)
    print('core rows out of scope:', [n['slug'] for n in core if n['in_scope'] == 'no'])
    print('category', collections.Counter((n['category'], n['category_basis']) for _, n, _, _ in built))


if __name__ == '__main__':
    main()
