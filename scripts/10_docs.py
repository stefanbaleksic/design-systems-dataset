"""Section G: supporting documents generated from the data, so every number in them comes from the files.

Outputs (out/):
  column_map_v27_to_v28.csv   fate of each of the 100 v27 columns
  data_dictionary.md / .csv   column, type, meaning, allowed values, source, method, coverage (all rows / core rows)
  README.md                   datasheet: purpose, sample, collection, verification tiers, limitations, licence
"""
import csv, json, os, collections, hashlib
from common import *

D = CHECK_DATE
rows = list(csv.DictReader(open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), encoding='utf-8')))
AUTO = load_json('auto_counts.json')
CAL = AUTO['calibration']
from additions_v29 import ADDITIONS, REJECTED
from additions_v30 import ADDITIONS_V30, REJECTED_V30
cols = list(rows[0].keys())
core = [r for r in rows if r['verification_tier'] == 'core']
v27 = read_frozen_v27()
UNINFORMATIVE = {'', 'not_checked', 'unknown', 'none'}
YN = 'yes / no / not_checked'
YNC = 'yes / not_checked'
RM = load_json('release_metrics.json')

# column: (type, meaning, allowed values, source, method)
DD = {
 'slug': ('string', 'Stable row identifier for citation; unique.', 'lowercase letters, digits, hyphens', 'derived', 'Slugified design_system name, prefixed with the organisation where names collide.'),
 'organisation': ('string', 'Organisation that publishes the design system.', 'free text', 'source list / homepage', 'As listed in the source list; not normalised.'),
 'organisation_rows': ('integer', 'Number of rows in the dataset with the same organisation value. More than 1 means the organisation appears with several systems, libraries or implementations.', '>= 1', 'derived', 'The unit of a row is one documented system or library entry, not one organisation; rows were not deduplicated to organisations.'),
 'duplicate_of': ('string', 'Slug of the primary record when this row lists the same system a second time.', 'slug; empty for primary records', 'scripts/duplicates_review.py (AI-assisted, 2026-11-15)', 'Set only with a checkable link: same URL, same site host, same repository, or same name under the same organisation. Different implementations of one system are not duplicates. Duplicate listings are kept in the catalogue and excluded from core and from every eligible subset.'),
 'design_system': ('string', 'Public name of the design system.', 'free text', 'source list / homepage / repository README', 'As listed; annotations in parentheses are editorial.'),
 'url': ('url', 'Main public URL recorded for the system (documentation site, homepage or repository).', 'URL', 'source list', 'Not re-resolved; see reachability.'),
 'category': ('categorical', 'Type of the publishing organisation.', 'public_sector / public_sector_local / international_org / education / company / nonprofit / open_source_project / unknown', 'host name of url; v27 label; Wikidata', 'Assigned from the host name where a government, intergovernmental or education domain is present; else from the Wikidata entity of the organisation (scripts/18_wikidata_category.py); else the v27 label is kept only for the classes listed; else unknown. open_source_project = the publisher is a software project, not an organisation.'),
 'category_basis': ('categorical', 'What the category value rests on.', 'government_domain / intergovernmental_domain / education_domain / wikidata_website_match / wikidata_reviewed / wikidata_name_match / organisation_name_review / not_verified', 'rule; Wikidata; manual review', 'wikidata_website_match = a Wikidata entity whose official website (P856) has the same registrable domain as url; its instance-of classes (P31) give the category. wikidata_reviewed = entity chosen by hand from the search candidates on 2026-11-15 (scripts/category_review.py), accepted only when its website, its label or alias, or a recorded search alias ties it to the row (scripts/28_category_apply.py); the category is the reviewer reading of the entity. wikidata_name_match = first search hit with an equal label, not reviewed; a namesake is possible. organisation_name_review = label assigned in v27 from the organisation name, without machine-checkable evidence. The entity id is in row_notes.'),
 'source_list': ('categorical', 'How the row entered the dataset.', 'designsystems_directory / web_search_added / bank_search_added / automotive_search_added', 'v27 source_page; scripts/additions_v29.py; scripts/additions_v30.py', 'designsystems_directory = listed on https://designsystems.directory/sites/ on 2026-11-14; web_search_added = added from targeted web searches on 2026-11-14; bank_search_added = added in v29 from a targeted search for banks and financial institutions, each candidate checked by scripts/13_probe_candidates.py; automotive_search_added = added in v30 from a targeted search for car manufacturers and automotive suppliers, checked the same way.'),
 'industry': ('categorical', 'Marks banks, other financial institutions and automotive companies; other industries were not classified.', 'banking / financial_services_other / automotive / not_checked', 'review of the organisation, 2026-11-14', 'banking = commercial, retail or central bank or banking group; financial_services_other = payment network, exchange, regulator, fintech or banking-software vendor; automotive = vehicle manufacturer, its brand or research subsidiary, or automotive supplier. not_checked does not mean "not a bank".'),
 'in_scope': ('categorical', 'Whether the entry is a design system in the sense of the dataset: a published set of UI components, styles or tokens with documentation. Brand guides, writing guides, platform guidelines and backend type packages are not.', 'yes / no', 'manual review in v27; one row revised in v31', 'Reason for exclusion is in row_notes.'),
 'batch': ('categorical', 'Collection round that added the row.', 'original / banking_extension / automotive_extension', 'row origin', 'original = the 323 rows of the v27 file; banking_extension = rows added in v29; automotive_extension = rows added in v30. Unlike scope, this ignores in_scope.'),
 'scope': ('categorical', 'Analysis set the row belongs to. Use scope = original_323 for the base set of the thesis.', 'original_323 / banking_extension / automotive_extension / out_of_scope', 'derived from in_scope and batch', 'out_of_scope = in_scope is no, whatever the batch. The other three values are the in-scope rows of each collection round. The label original_323 names the round (323 rows were collected); the number of its rows that are in scope is given in the datasheet.'),
 'verification_tier': ('categorical', 'core = identity verified (main release); catalog = listed with metadata only. Core does NOT mean that every field of the row was validated: each measure has its own validity column.', 'core / catalog', 'rule', 'core if in_scope = yes AND duplicate_of is empty AND (source_repo_url is set OR npm_package is set) AND license_status = confirmed AND npm_mapping_verified is not manual_rejected. A licence conflict or a rejected npm mapping moves the row to catalog.'),
 'reachability': ('categorical', 'Whether the recorded URL answered on the check date. Says nothing about the quality of the system.', 'reachable / blocked_or_error / dead_confirmed / not_checked', f'three HTTP probes and a DNS lookup, {D}', 'reachable = any probe returned HTTP 2xx; dead_confirmed = no 2xx and the host does not resolve (NXDOMAIN); blocked_or_error = no 2xx but the host resolves (403, 404, 429, 5xx, TLS or network error).'),
 'reachability_evidence': ('string', 'Probe results and DNS result behind reachability.', 'free text', f'scripts/06_reachability.py, {D}', ''),
 'license': ('string', 'Licence of the source code as given by the source named in license_source. Under a conflict this is one of the conflicting statements, not a resolved licence.', 'SPDX identifier; UNLICENSED (npm keyword for proprietary); LicenseRef-* for custom proprietary terms; empty when not confirmed', 'npm registry or repository licence file', 'npm `license` of the latest version when it is an identifier; otherwise the root licence file of the confirmed repository (or of the published tarball), classified by its text. For US-government style files the project licence (CC0-1.0) is reported and third-party parts are ignored. This is the licence of the listed system, not of this dataset.'),
 'license_source': ('categorical', 'Where the licence value was read.', 'npm_registry / repo_license_file / none', 'scripts/02_licenses.py', ''),
 'license_status': ('categorical', 'Result of the licence check.', 'confirmed / conflict / unclassified / no_license_file / no_public_code', 'scripts/02_licenses.py, scripts/22_license_conflicts.py', 'conflict = two independent statements (npm field, repository file, file in the tarball) name different licences; see license_conflict_detail. unclassified = a licence pointer exists but its text could not be read or matched; no_license_file = public repository without a root licence file; no_public_code = no npm package and no confirmed public repository.'),
 'license_npm_declared': ('string', 'The licence field of the npm package version that was read, verbatim.', 'free text as published; empty when there is no package', f'registry.npmjs.org/<package>/<version>, {D}', 'May be a pointer such as "SEE LICENSE IN ..." rather than an identifier.'),
 'license_repo_file': ('string', 'Licence identified from the text of the licence file in the root of the confirmed repository.', 'SPDX identifier; empty when no file was read or its text was not recognised', f'repository at pinned commit, {D}', 'Describes the repository at the commit read; the npm field describes the published version. The two can differ in time and in artefact.'),
 'license_conflict': ('categorical', 'Whether the independent licence statements of the row disagree.', 'yes / no / not_checked', 'scripts/22_license_conflicts.py', 'yes = at least two of (npm field, repository licence file, licence file in the npm tarball) name different licences; no = at least two were read and agree; not_checked = fewer than two could be read. A conflict is a fact about published metadata, not a legal finding; it was not resolved.'),
 'license_conflict_detail': ('string', 'Each conflicting licence value with the source it was read from.', 'free text with URLs; empty unless license_conflict = yes', 'scripts/22_license_conflicts.py', ''),
 'open_source': ('categorical', 'Whether the licence is an open-source licence.', 'yes / no / not_checked', 'derived from license', 'yes = MIT, ISC, 0BSD, Apache-2.0, BSD-2/3-Clause, MPL-2.0, EPL, (A/L)GPL, EUPL, Unlicense, CC0-1.0 or etalab-2.0; no = confirmed but proprietary, non-commercial or with a Commons Clause; not_checked = licence not confirmed. Under a licence conflict the value is yes only when every conflicting statement is on the list.'),
 'license_evidence_url': ('url', 'URL of the registry record (exact version) or the licence file (pinned to a commit) that was read.', 'URL', 'scripts/02_licenses.py', 'Registry URLs name the version, not the moving latest tag.'),
 'source_repo_url': ('url', 'Public source repository confirmed as belonging to the system.', 'URL (GitHub or GitLab)', 'git ls-remote, repository README/package.json, npm repository field', 'A candidate is confirmed only with a verifiable link (see source_repo_basis). Readability was tested anonymously.'),
 'source_repo_basis': ('categorical (multi, joined by +)', 'Evidence that links the repository to the system.', 'url_is_repo / pages_host / npm_repository_field / readme_links_homepage / homepage_links_repo_and_name_match / readme_names_system_and_name_match', 'scripts/05_github_candidates.py', ''),
 'github_candidates_rejected': ('string', 'Repository candidates from v27 that were not confirmed, each with a reason.', '"owner/repo [reason]; ..." with reason in not_a_repository_path / not_readable_anonymously / no_reference_to_system / related_repo_same_owner / third_party_or_superseded_repo', 'scripts/05_github_candidates.py', 'Candidates came from links found in homepage HTML (including footers and third-party embeds) and from earlier manual research.'),
 'repo_last_commit_date': ('date', 'Date of the HEAD commit of the default branch of source_repo_url.', 'YYYY-MM-DD', f'anonymous git clone, {D}', ''),
 'npm_package': ('string', 'npm package used for the package-based measures.', 'npm package name; not_checked when the mapping was rejected in review; empty when no package is known', 'v27 / registry search', 'One package per system; multi-package systems are represented by one main component, style or token package, so package measures describe that package, not the whole system. See npm_mapping_verified.'),
 'npm_mapping_verified': ('categorical', 'Result of the manual review of the link between the row and its npm package.', 'manual_ok / manual_corrected / manual_rejected; empty when no package', 'scripts/npm_mapping_review.py, 2026-11-15', 'Every package was reviewed by reading its registry record (description, repository, publisher, activity, sibling packages): manual_ok = belongs to the system and is a main package; manual_corrected = replaced by the current main package (reason in row_notes); manual_rejected = not a stable package of this system, npm fields withdrawn and the row moved to catalog. A manual count made on a replaced package is kept and labelled with that package in component_count_note.'),
 'npm_mapping_evidence': ('categorical', 'What machine-checkable evidence ties the package to the system.', 'repository_manifest / registry_repository / registry_record_only; empty when no package', 'scripts/29_npm_mapping_evidence.py', 'repository_manifest = a package.json with this name exists in the confirmed repository at the pinned commit; registry_repository = the registry record names the confirmed repository but no manifest was found; registry_record_only = the mapping rests on the reading of the registry record alone. Package-based measures are eligible for analysis only with the first two.'),
 'npm_latest_version': ('string', 'Version tagged latest.', 'semver', f'registry.npmjs.org/<package>/latest, {D}', ''),
 'npm_first_publish': ('date', 'Publish date of the first version.', 'YYYY-MM-DD', f'registry time map, {D}', ''),
 'npm_last_publish': ('date', 'Publish date of the most recent version of any kind.', 'YYYY-MM-DD', f'registry time map, {D}', ''),
 'npm_versions_total': ('integer', 'Number of published versions of any kind.', '>= 1', f'registry time map, {D}', 'Includes prereleases (rc, beta, canary, nightly).'),
 'release_count_used': ('integer', 'n of the release measure: number of stable versions published in the 730 days up to checked_on. Called npm_stable_releases_last_24m up to v30.', '>= 0', f'registry time map, {D}', 'Stable = the version string matches ^\\d+\\.\\d+\\.\\d+$; versions with any suffix (rc, beta, alpha, next, canary) are not counted. The same rule for every package. Several releases on one day count separately.'),
 'release_gap_median_days': ('number', 'Median number of days between consecutive stable releases in the 730 days up to checked_on. Use only where release_gap_eligible = yes.', '>= 0; empty when fewer than 2 stable releases in the period', f'registry time map, {D}', 'Median of the release_count_used - 1 gaps between consecutive publish timestamps of stable versions (x.y.z only). Releases on the same day give gaps near 0, so automatically published packages have very small medians: read with release_automation and release_same_day_share.'),
 'release_gap_eligible': ('categorical', 'Whether the release median meets the operational inclusion rule of the dataset.', 'yes / no; empty when no package', 'rule', 'yes if release_count_used >= 10, otherwise no. This is an inclusion rule, not a demonstrated statistical reliability threshold; out/release_threshold_sensitivity.csv repeats the summary under n >= 5, 10 and 20. Called release_gap_reliable in v31-v32.'),
 'release_same_day_share': ('number', 'Share of the counted stable releases that were published on a day with at least one other stable release.', '0-1; empty when no release in the window', 'registry time map', 'High values indicate batch or continuous publishing.'),
 'release_window_start': ('date', 'First day of the period actually observed for the release measures.', 'ISO date', 'registry time map', 'The later of (checked_on - 729 days) and the first stable publish; later than the former for packages younger than 24 months.'),
 'release_automation_signal': ('categorical', 'Whether a sign of automated publishing was detected.', 'signal_detected / no_signal_found / unknown', f'repository tree at pinned commit and npm publisher of the latest version, {D}', 'signal_detected = at least one of: .changeset directory, semantic-release or release-please configuration, .autorc, a release or publish workflow, latest version published by CI with provenance or by a bot-named account; the signals are listed in row_notes. Release frequency alone is not a signal. no_signal_found = repository and publisher were read and show none; not proof of manual publishing. unknown = nothing to read. Called release_automation (value auto_published) in v31-v32.'),
 'release_status': ('categorical', 'Whether the package is still being released.', 'active / stale / unknown', 'registry time map', 'active = the last stable release is at most 365 days before checked_on; stale = older; unknown = no package or no stable release.'),
 'eligible_component_count': ('categorical', 'Row belongs to the component-count analysis subset.', 'yes / no', 'rule', 'yes = in_scope yes AND duplicate_of empty AND npm_mapping_verified manual_ok or manual_corrected AND npm_mapping_evidence repository_manifest or registry_repository AND component_count_validity manual AND component_count_confidence medium or high AND component_count_package >= 1. The unit is component families of one npm package, not documentation pages and not the whole system.'),
 'eligible_release_cadence': ('categorical', 'Row belongs to the release-cadence analysis subset.', 'yes / no', 'rule', 'yes = in_scope yes AND duplicate_of empty AND the npm mapping conditions above AND release_gap_eligible yes AND release_gap_median_days present.'),
 'eligible_license_analysis': ('categorical', 'Row belongs to the licence analysis subset.', 'yes / no', 'rule', 'yes = in_scope yes AND duplicate_of empty AND license_status confirmed. Rows with license_conflict yes are excluded and reported separately.'),
 'npm_downloads_last_month': ('integer', 'npm downloads in the 30 days 2026-10-15 .. 2026-11-13.', '>= 0', 'api.npmjs.org/downloads/point/last-month', 'Includes CI and mirror traffic; an adoption signal, not a user count.'),
 'npm_peer_dependencies': ('string', 'peerDependencies of the latest version (comma-separated), as a hint of the target framework.', 'package names; none', f'registry.npmjs.org/<package>/latest, {D}', ''),
 'component_count_package': ('integer', 'Number of UI components counted in the npm package. Unit: component families of one package, not pages of the documentation. Called component_count up to v30.', '>= 0; empty when not counted or when the automatic result was withdrawn', 'published npm tarball', "manual: standalone public UI components, a family counts once, utilities/helpers/providers/icons excluded; the unit (exports, folders, CSS partials) is stated in component_count_note. auto_uncalibrated: scripts/17_auto_component_count.py - component-like exports of the type entry with family collapse. Only manual values may enter aggregates (component_count_validity = manual)." + f" The automatic rule was tuned on {CAL['n_pairs']} packages (median ratio auto/manual {CAL['median_ratio']}, range {CAL['min']}-{CAL['max']}) and tested on 12 randomly drawn packages it had not seen (see README); no correction factor is applied."),
 'component_count_method': ('categorical', 'How component_count_package was obtained.', 'manual / auto_uncalibrated / none', 'rule', 'auto_uncalibrated was labelled auto_calibrated up to v30; the method was compared with manual counts but never calibrated.'),
 'component_count_validity': ('categorical', 'Whether the package count may be used.', 'manual / manual_superseded_package / low_confidence / invalid / not_measured', 'scripts/24_component_validity.py; evidence audit (out/component_count_audit.csv)', 'manual = counted item by item (AI-assisted) by the stated rule. manual_superseded_package = counted on a package that was later replaced in the mapping review; not eligible. low_confidence = automatic count, never aggregated. invalid = the value does not measure the UI components of the system (wrong kind of exports, wrong package, undercount found in the audit, unit not components); removed from component_count_package, reason in component_count_note. not_measured = no count.'),
 'component_count_review': ('categorical', 'Whether the items behind a manual count can be checked again.', 'ai_assisted_list_saved / ai_assisted_no_list; empty when there is no manual count', 'derived', 'ai_assisted_list_saved = the counted names or folders are stored (out/component_count_audit.csv, scripts/27_manual_counts_v32.py, scripts/04_carbon_manual_count.py); ai_assisted_no_list = only the rule in component_count_note was recorded. Both were counted by an AI assistant.'),
 'component_count_confidence': ('categorical', 'Confidence in component_count.', 'high / medium / low; empty when not counted', 'reviewer judgement recorded in v27', 'high = unambiguous unit and rule; medium = rule applied to an export or folder list with documented exceptions; low = CSS/SCSS partials, schemas or automatic count.'),
 'component_count_auto_raw': ('integer', 'Raw result of the automatic counter, kept for traceability. Not an analytical value.', '> 0; empty when the counter did not run or found nothing', 'scripts/17_auto_component_count.py', 'Present also where a manual count exists or where the result was withdrawn as invalid.'),
 'component_count_note': ('string', 'Counting unit, what was merged and excluded, and the package version counted.', 'free text', 'v27 notes translated', ''),
 'component_count_site_pages': ('integer', 'Number of documented component pages on the site of the system, counted by hand. This is the unit used in the thesis.', '> 0; empty when not counted', 'system site, 2026-11-15', 'Counted only for the two case studies (GOV.UK Design System, Carbon Design System). Not comparable with component_count_package.'),
 'component_count_site_pages_source': ('string', 'URL of the page that was counted, with the date, the package version current on that day and the counting rule.', 'free text with URL', 'system site', ''),
 'color_count': ('integer', 'Number of distinct colour values (literals) found in the package CSS, or a manually validated count for the rows named in row_notes.', '>= 1; empty when not measured', 'npm tarball', 'Regex over .css files unless token_count_method = manual_validated. Not a count of design tokens.'),
 'css_custom_property_count': ('integer', 'Number of distinct CSS custom property names declared in the package CSS.', '>= 0; empty when not measured', 'npm tarball', 'Regex over .css files; JS/TS theme objects are not counted.'),
 'token_count_method': ('categorical', 'How color_count and css_custom_property_count were obtained.', 'package_css_regex / companion_package_css_regex / manual_validated / no_css_in_package / none', 'v27 token_method columns merged', 'companion_package = tokens live in a separate package named in row_notes.'),
 'token_count_confidence': ('categorical', 'Confidence in the token counts.', 'high / medium / low; empty when not measured', 'v27 validation_status', 'Regex counts are low by definition.'),
 'font_family_detected': ('string', 'First non-generic font-family literal found in the package CSS. It can be a fallback or monospace family, not necessarily the brand typeface.', 'font family name; empty when none found', 'npm tarball', 'Regex; unvalidated except where font_license_basis says otherwise.'),
 'font_license_class': ('categorical', 'Licence class of font_family_detected.', 'open / proprietary / restricted / unknown / not_checked', 'known licences of named fonts; web search; repository documentation', 'unknown = a custom or unconfirmed font; not_checked = no font detected.'),
 'font_license_basis': ('categorical', 'Basis of font_license_class.', 'font_name_lookup / web_search / repo_doc / none', 'rule', ''),
 'figma_search_status': ('categorical', 'Result of a web search restricted to figma.com for a Community kit of the system. The publisher of the file was NOT confirmed: figma.com blocks automated reading.', 'search_official_profile_found / search_name_match / search_ambiguous / search_no_match / not_checked', f'web search, {D}', 'search_official_profile_found = the results included a profile page named after the organisation; search_name_match = a file title matches the system name; search_no_match does not mean that no kit exists. Only systems with an npm package were searched.'),
 'figma_search_url': ('url', 'The profile or file URL the status refers to.', 'URL', f'web search, {D}', ''),
 'docs_changelog': ('categorical', 'A changelog file of the system itself exists in the repository.', 'yes / not_found / not_checked', f'repository tree and file content at pinned commit, {D}', 'yes only for a changelog file in the repository root or directly in the main package, whose content has version numbers or dated entries (see changelog_scope). not_found = the repository was read and no such file is at the accepted places; the system may still publish release notes elsewhere (website, GitHub Releases). not_checked = no confirmed repository.'),
 'changelog_scope': ('categorical', 'Where the changelog evidence sits.', 'root / main_package / other / none / not_checked', 'scripts/21_changelog_scope.py', 'root = repository root; main_package = the directory whose package.json name is npm_package (or a directory confirmed by review); other = only a changelog-like file elsewhere was found (another package, the documentation app, a pointer file, a releases page), which does not count and is given as changelog_other in docs_evidence_urls; none = nothing changelog-like in the tree.'),
 'docs_storybook': ('categorical', 'A Storybook configuration (.storybook/) or at least three story files exist in the repository.', YNC, f'repository tree at pinned commit, {D}', 'Presence only.'),
 'docs_component_docs': ('categorical', 'A components/ or patterns/ directory with at least five documentation files (md, mdx, njk ...) exists in the repository.', YNC, f'repository tree at pinned commit, {D}', 'Presence only.'),
 'docs_accessibility': ('categorical', 'A documentation file with "accessibility" or "a11y" in its path exists in the repository.', YNC, f'repository tree at pinned commit, {D}', 'Presence only.'),
 'docs_figma_link': ('categorical', 'The repository README links to figma.com.', YNC, f'README at pinned commit, {D}', 'Presence only.'),
 'docs_evidence_urls': ('string', 'Evidence permalink for every docs_* = yes, as "column=url ; column=url".', 'free text', 'scripts/07_docs_evidence.py', ''),
 'llms_txt': ('categorical', 'An llms.txt file is served at the site root and is not an HTML page.', YN, f'scripts/16_homepage_scan.py, {D}', 'no = homepage fetched, llms.txt absent or an HTML page; not_checked when the homepage was not fetched.'),
 'checked_on': ('date', 'Date of the automated collection (the observation date of the measures).', 'ISO date', 'scripts', 'All registry, repository and homepage measures describe the state of the sources on this date; the release window ends at 23:59:59 UTC of this date and downloads cover the fixed 30 days before it. Later reviews are recorded in review_date and do not move this date.'),
 'review_date': ('date', 'Date of a later review or correction that touched the row.', 'ISO date; empty when the row was not reviewed after collection', 'review files', 'All reviews of this release were made on 2026-11-15.'),
 'review_method': ('categorical', 'How the later review was made.', 'ai_assisted / none', 'review files', 'ai_assisted = item-by-item review by an AI assistant (Claude) working in this project; no human review of individual records is recorded. Not an independent validation.'),
 'evidence_refetched': ('string', 'Evidence that was fetched again on the review date (rather than taken from the collection-date files).', 'free text; empty when the review used only stored evidence', 'derived', 'For corrected npm packages the registry record, time map and tarball were fetched on the review date, but the release window still ends on checked_on and downloads keep the fixed period, so no measurement window was moved. Wikidata entities and the two site page counts were read on the review date.'),
 'row_notes': ('string', 'Scope reasons, licence mismatches, token details and other row-level remarks.', 'free text (English)', 'compiled', ''),
}
HP = {'docs': 'documentation (documentation, docs, getting started)', 'figma': 'Figma', 'storybook': 'Storybook',
      'changelog': 'a changelog (changelog, release notes, what\'s new, /releases)', 'design_tokens': 'design tokens', 'dark_mode': 'dark mode (dark mode, dark theme, color-scheme, data-theme)',
      'accessibility': 'accessibility (accessib*, WCAG, a11y)', 'ai': 'AI (AI, LLM, MCP, copilot, llms.txt)'}
for k, what in HP.items():
    DD['homepage_mentions_' + k] = ('categorical', f'The static HTML of the homepage mentions {what}.', YN, f'scripts/16_homepage_scan.py, {D}',
                                   'One documented regular expression per column (PATTERNS in the script), applied to the HTML of the recorded URL. no = the page was fetched (HTTP 2xx) and the pattern did not match the static HTML; JavaScript-rendered content is not seen, so no is weak evidence. not_checked = page not fetched. Replaces the two undocumented scans of v27.')

# v27 column -> (action, v28 column(s), note)
MAP = {
 'organisation': ('kept', 'organisation', ''), 'design_system': ('kept', 'design_system', 'two Serbian annotations translated, one empty name filled'),
 'url': ('kept', 'url', ''), 'http_status_2026_11_14': ('merged', 'reachability; reachability_evidence', 'first HTTP probe'),
 'github_links_found': ('split', 'source_repo_url; github_candidates_rejected', 'every candidate confirmed or rejected with a reason'),
 'github_primary': ('verified', 'source_repo_url; source_repo_basis', 'kept only when confirmed public and linked to the system'),
 'npm_package': ('kept', 'npm_package', ''), 'npm_latest': ('recomputed', 'npm_latest_version', 'was filled for 61 of 70 packages'),
 'npm_versions': ('recomputed', 'npm_versions_total', ''), 'first_publish': ('recomputed', 'npm_first_publish', ''),
 'last_publish': ('recomputed', 'npm_last_publish', 'was filled for 31 of 70 packages'),
 'days_since_last_publish': ('dropped', '', 'derivable from npm_last_publish and checked_on'),
 'versions_last_12m': ('redefined', 'release_count_used', 'stable versions, 24 months'),
 'median_gap_days': ('redefined', 'release_gap_median_days', 'v27: all versions, all time; v28: stable versions, last 24 months'),
 'source_page': ('recoded', 'source_list', 'two controlled values'), 'retrieved': ('merged', 'checked_on', 'same date in every row'),
 'lang': ('dropped', '', 'HTML lang attribute; low analytic value, kept in v27'),
 'category_heuristic': ('renamed', 'category; category_basis', '196 unverified labels and 51 "open_source" labels became unknown unless a domain rule applies'),
 'exclude_reason': ('merged', 'row_notes', 'translated scope reason'), 'in_scope': ('recoded', 'in_scope', 'yes_stale_release became yes plus a note'),
 'duplicate_flag': ('dropped', '', 'empty in v27'), 'license_npm': ('merged', 'license', 'older copy of npm_license'),
 'year_started_npm': ('dropped', '', 'derivable from npm_first_publish'),
 'kw_figma': ('merged', 'homepage_mentions_figma', ''), 'kw_storybook': ('merged', 'homepage_mentions_storybook', ''),
 'kw_accessibility_statement': ('merged', 'homepage_mentions_accessibility', ''), 'kw_wcag': ('merged', 'homepage_mentions_accessibility', ''),
 'kw_changelog': ('merged', 'homepage_mentions_changelog', ''), 'kw_dark_mode': ('merged', 'homepage_mentions_dark_mode', ''),
 'kw_design_tokens': ('merged', 'homepage_mentions_design_tokens', ''), 'kw_github_link': ('dropped', '', 'superseded by source_repo_url'),
 'components_proxy_npm_dirs': ('dropped', '', 'directory-name heuristic superseded by component_count'),
 'components_proxy_npm_version': ('dropped', '', 'version is stated in component_count_note'), 'components_proxy_note': ('dropped', '', ''),
 'figma_library_public': ('dropped', '', 'constant "not_verified" in v27'), 'frontend_hint_homepage': ('dropped', '', 'homepage technology heuristic, unvalidated'),
 'frontend_hint_npm_peerdeps': ('recomputed', 'npm_peer_dependencies', 'now for all 70 packages'),
 'components_auto_estimate': ('dropped', '', 'first automatic count, superseded by components_auto_v2'),
 'components_auto_status': ('dropped', '', ''), 'github_last_commit': ('recomputed', 'repo_last_commit_date', ''),
 'github_read_status': ('merged', 'source_repo_url; github_candidates_rejected', ''),
 'components_manual_count': ('merged', 'component_count_package', 'used when no later manual count exists'), 'components_rule': ('moved', 'data dictionary', 'rule text is in the dictionary'),
 'components_auto_v2': ('merged', 'component_count_package', 'used only when no manual count exists; labelled auto_uncalibrated'),
 'components_auto_v2_status': ('merged', 'component_count_method', ''), 'components_manual_status': ('merged', 'component_count_method', ''),
 'color_count_heuristic': ('dropped', '', 'empty in v27'), 'token_count_heuristic': ('dropped', '', 'empty in v27'),
 'token_tiers_detected': ('dropped', '', 'empty in v27'), 'font_primary_heuristic': ('dropped', '', 'empty in v27'),
 'font_license_heuristic': ('dropped', '', 'empty in v27'), 'token_method': ('merged', 'token_count_method', ''),
 'color_count_css': ('merged', 'color_count', ''), 'css_var_count': ('merged', 'css_custom_property_count', ''),
 'token_method_v2': ('merged', 'token_count_method', ''), 'font_primary_v2': ('renamed', 'font_family_detected', ''),
 'font_license_v2': ('merged', 'font_license_class', 'used when v3 is empty'), 'font_evidence': ('dropped', '', 'counts of font files in the tarball; kept in v27'),
 'token_companion_package': ('merged', 'row_notes; token_count_method', ''), 'token_companion_css_colors': ('merged', 'color_count; row_notes', ''),
 'token_companion_css_vars': ('merged', 'css_custom_property_count', ''), 'token_js_theme_colors': ('merged', 'row_notes', 'regex count quoted next to the validated value'),
 'token_js_theme_dims': ('dropped', '', 'dimension literal count for 4 rows, unvalidated'), 'token_method_v3': ('merged', 'token_count_method', ''),
 'validated_color_primitive': ('merged', 'color_count', ''), 'validated_color_semantic': ('merged', 'row_notes', ''),
 'validated_method': ('merged', 'row_notes', ''), 'validation_status': ('merged', 'token_count_confidence; row_notes', ''),
 'ui_kit_figma_link_homepage': ('merged', 'homepage_mentions_figma', ''),
 'ui_kit_sketch_link_homepage': ('dropped', '', '2 of 238 rows were yes; kept in v27'),
 'storybook_on_homepage': ('merged', 'homepage_mentions_storybook', ''), 'docs_link_on_homepage': ('renamed', 'homepage_mentions_docs', ''),
 'dark_mode_on_homepage': ('merged', 'homepage_mentions_dark_mode', ''), 'ai_mention_homepage': ('renamed', 'homepage_mentions_ai', ''),
 'llms_txt': ('recoded', 'llms_txt', 'yes_verified -> yes; no_html_false_positive -> no'),
 'accessibility_mention_homepage': ('merged', 'homepage_mentions_accessibility', ''),
 'homepage_scan_status': ('merged', 'reachability; reachability_evidence', 'second HTTP probe'),
 'font_license_v3': ('merged', 'font_license_class', 'preferred over v2'), 'manual_component_count_v2': ('merged', 'component_count_package', 'preferred value'),
 'manual_component_method_v2': ('translated', 'component_count_note', ''), 'manual_count_confidence': ('recoded', 'component_count_confidence', 'visok/srednji/nizak -> high/medium/low'),
 'npm_license': ('merged', 'license; license_source', ''), 'npm_downloads_last_month': ('kept', 'npm_downloads_last_month', ''),
 'last_checked': ('renamed', 'checked_on', ''), 'slug': ('kept', 'slug', 'three slugs corrected'),
 'source_license': ('merged', 'license; license_status', ''), 'source_license_evidence': ('replaced', 'license_evidence_url', 'free text replaced by a URL'),
 'collection_method': ('moved', 'data dictionary / README', 'per-column sources are documented once'), 'unverified_items': ('replaced', 'verification_tier; *_status columns; row_notes', ''),
 'figma_community_status': ('recoded', 'figma_search_status', '"zvanicno" is now search_official_profile_found'),
 'figma_community_url': ('renamed', 'figma_search_url', ''), 'figma_check_date': ('merged', 'checked_on', ''), 'figma_check_method': ('moved', 'data dictionary', ''),
 'docs_components_documented': ('replaced', 'docs_component_docs', 'homepage summary replaced by repository evidence'),
 'docs_changelog': ('replaced', 'docs_changelog', 'homepage summary replaced by repository evidence'),
 'docs_live_examples_or_storybook': ('replaced', 'docs_storybook', 'homepage summary replaced by repository evidence'),
 'docs_accessibility_guidance': ('replaced', 'docs_accessibility', 'homepage summary replaced by repository evidence'),
 'docs_figma_on_homepage': ('replaced', 'docs_figma_link', 'now the README, not the homepage'),
 'docs_check_date': ('merged', 'checked_on', ''), 'docs_check_note': ('replaced', 'docs_evidence_urls', ''),
}


def coverage(rs, c):
    return 100.0 * sum(1 for r in rs if r[c] not in UNINFORMATIVE) / len(rs)


def main():
    v27cols = list(v27[0].keys())
    missing = [c for c in v27cols if c not in MAP]
    assert not missing, f'v27 columns without a mapping: {missing}'
    assert not [c for c in cols if c not in DD], [c for c in cols if c not in DD]
    with open(os.path.join(OUT, 'column_map_v27_to_v28.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['v27_column', 'action', 'v28_column', 'note', 'v27_filled_rows'])
        for c in v27cols:
            a, n, note = MAP[c]
            w.writerow([c, a, n, note, sum(1 for r in v27 if r[c] != '')])
    new_cols = [c for c in cols if not any(c in MAP[o][1].replace(' ', '').split(';') for o in v27cols)]
    with open(os.path.join(OUT, 'data_dictionary.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['column', 'type', 'meaning', 'allowed_values', 'source', 'method', 'coverage_all_pct', 'coverage_core_pct'])
        for c in cols:
            w.writerow([c, *DD[c], f'{coverage(rows, c):.1f}', f'{coverage(core, c):.1f}'])
    md = [f'# Data dictionary - design systems dataset {VERSION}', '',
          f'{len(rows)} rows, {len(cols)} columns; {len(core)} rows in the core tier. Checks dated {D}.', '',
          'Coverage = share of rows whose value is informative, i.e. not empty and not `not_checked`, `unknown` or `none`. '
          'An empty cell means "not applicable" (for example npm fields of a system without an npm package); it never means "no".', '',
          '| # | Column | Type | Meaning | Allowed values | Source | Method | Coverage all | Coverage core |', '|---|---|---|---|---|---|---|---|---|']
    for i, c in enumerate(cols, 1):
        t, m, a, s, me = DD[c]
        md.append(f'| {i} | `{c}` | {t} | {m} | {a} | {s} | {me} | {coverage(rows, c):.0f}% | {coverage(core, c):.0f}% |')
    md += ['', '## Component counting rule', '', 'Standalone public UI component exported from the package main entry; a family (e.g. Dropdown + DropdownItem) counts once; '
           'sub-parts, events, types, constants, hooks, controllers, mixins, utility functions, providers and icons are excluded. '
           'For packages without type declarations the unit is a component folder or a CSS/SCSS partial, as stated in `component_count_note`.', '']
    open(os.path.join(OUT, 'data_dictionary.md'), 'w', encoding='utf-8').write('\n'.join(md))

    cnt = lambda rs, c: collections.Counter(r[c] for r in rs)
    src = cnt(rows, 'source_list')
    tier = cnt(rows, 'verification_tier')
    reach = cnt(rows, 'reachability')
    lic = cnt(rows, 'license_status')
    ind = cnt(rows, 'industry')
    osrc = cnt(rows, 'open_source')
    sha27 = hashlib.sha256(open(V27, 'rb').read()).hexdigest()
    sha = hashlib.sha256(open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), 'rb').read()).hexdigest()
    n_repo = sum(1 for r in rows if r['source_repo_url'])
    n_npm = sum(1 for r in rows if r['npm_package'])
    n_manual = sum(1 for r in rows if r['component_count_method'] == 'manual')
    n_auto = sum(1 for r in rows if r['component_count_method'] == 'auto_uncalibrated')
    disc = load_json('npm_discovered.json')
    n_disc = sum(1 for v in disc.values() if v['accepted'])
    n_denied = sum(1 for v in disc.values() if str(v.get('review', '')).startswith('denied'))
    wd = cnt(rows, 'category_basis')
    auto_core = sum(1 for r in rows if r['industry'] == 'automotive' and r['verification_tier'] == 'core')
    rejected30_md = '\n'.join(f'- {a}: {c} ({b})' for a, b, c in REJECTED_V30)
    bank_core = sum(1 for r in rows if r['industry'] in ('banking', 'financial_services_other') and r['verification_tier'] == 'core')
    rejected_md = '\n'.join(f'- {a}: {c} ({b})' for a, b, c in REJECTED)

    # ---- v31 figures (all derived here)
    prev = {r['slug']: r for r in csv.DictReader(open(os.path.join(BASE, f'out_{PREVIOUS}_frozen', f'design_systems_{PREVIOUS}.csv'), encoding='utf-8'))}
    scope, batch = cnt(rows, 'scope'), cnt(rows, 'batch')
    scope_core = cnt(core, 'scope')
    cl_lost = sorted(r['slug'] for r in rows if prev.get(r['slug'], {}).get('docs_changelog') == 'yes' and r['docs_changelog'] != 'yes')
    cl_repl = sorted(r['slug'] for r in rows if prev.get(r['slug'], {}).get('docs_changelog') == 'yes' and r['docs_changelog'] == 'yes'
                     and [x for x in prev[r['slug']]['docs_evidence_urls'].split(' ; ') if x.startswith('docs_changelog=')] != [x for x in r['docs_evidence_urls'].split(' ; ') if x.startswith('docs_changelog=')])
    cls = cnt(rows, 'changelog_scope')
    conf = [r for r in rows if r['license_conflict'] == 'yes']
    lconf = cnt(rows, 'license_conflict')
    mv = cnt(rows, 'npm_mapping_verified')
    reviewed = mv['manual_ok'] + mv['manual_corrected'] + mv['manual_rejected']
    wrong = mv['manual_corrected'] + mv['manual_rejected']
    pk = [r for r in rows if r['release_count_used'] != '']
    rel = cnt(pk, 'release_gap_eligible')
    med_rows = [r for r in rows if r['release_gap_median_days'] != '']
    med_ok = [r for r in med_rows if r['release_gap_eligible'] == 'yes']
    rstat, rauto = cnt(rows, 'release_status'), cnt(rows, 'release_automation_signal')
    rstat_core = cnt(core, 'release_status')
    val, val_core = cnt(rows, 'component_count_validity'), cnt(core, 'component_count_validity')
    invalid = [r for r in rows if r['component_count_validity'] == 'invalid']
    cat = cnt(rows, 'category')
    cat_core = cnt(core, 'category')
    OOS = load_json('manual_counts_v32.json')['out_of_sample']
    from npm_mapping_review import CORRECTED
    n_heur = sum(1 for v in disc.values() if v['accepted'])
    n_inh = sum(1 for r in rows if r['npm_package'] != '') - n_heur
    corr2 = sorted(r['slug'] for r in rows if r['npm_mapping_verified'] == 'manual_corrected' and prev[r['slug']]['npm_mapping_verified'] == 'unverified')
    cat_prev, basis_prev = cnt(prev.values(), 'category'), cnt(prev.values(), 'category_basis')
    n_cat_todo = sum(1 for r in prev.values() if r['category'] == 'unknown' or r['category_basis'] in ('wikidata_name_match', 'organisation_name_review'))
    tier_moves = sorted(r['slug'] for r in rows if prev.get(r['slug'], {}).get('verification_tier') == 'core' and r['verification_tier'] == 'catalog')
    multi_org = sorted({r['organisation'] for r in rows if int(r['organisation_rows']) > 1})
    catalog = [r for r in rows if r['verification_tier'] == 'catalog']

    def med(vals):
        import statistics
        return round(statistics.median(vals), 1) if vals else ''

    def cov_table(fields):
        out = [f'| Field | Core tier, informative (n = {len(core)}) | Catalogue tier, informative (n = {len(catalog)}) | What a missing value means |', '|---|---|---|---|']
        for c, meaning in fields:
            out.append(f"| `{c}` | {sum(1 for r in core if r[c] not in UNINFORMATIVE)} of {len(core)} ({coverage(core, c):.0f}%) | "
                       f"{sum(1 for r in catalog if r[c] not in UNINFORMATIVE)} of {len(catalog)} ({coverage(catalog, c):.0f}%) | {meaning} |")
        return '\n'.join(out)
    cov_md = cov_table([
        ('source_repo_url', 'no repository could be confirmed (not: the system has none)'),
        ('license', 'not confirmed; see license_status for the reason'),
        ('npm_package', 'no package known, or mapping rejected (`not_checked`)'),
        ('release_gap_median_days', 'no package, or fewer than 2 stable releases in the window'),
        ('component_count_package', 'not counted, or automatic result withdrawn (see component_count_validity)'),
        ('component_count_site_pages', 'counted only for the two case studies'),
        ('docs_changelog', '`not_checked` = no repository; `not_found` is informative and counted here'),
        ('category', '`unknown` = organisation type not established'),
        ('homepage_mentions_docs', '`not_checked` = homepage could not be fetched'),
    ])
    conf_md = '\n'.join(f"- `{r['slug']}`: {r['license_conflict_detail']}" for r in conf)
    def _inv_reason(note):
        if 'withdrawn as invalid (' in note:
            return note.split('withdrawn as invalid (')[1].split(')')[0]
        return note.split('.')[0]
    invalid_md = '\n'.join(f"- `{r['slug']}` (raw {r['component_count_auto_raw'] or '-'}): {_inv_reason(r['component_count_note'])}" for r in invalid)
    reliable_core = [float(r['release_gap_median_days']) for r in core if r['release_gap_eligible'] == 'yes' and r['release_gap_median_days'] != '']
    manual_core = [int(r['component_count_package']) for r in core if r['component_count_validity'] == 'manual']
    nm_unknown = wd['wikidata_name_match'] + wd['organisation_name_review'] + cat['unknown']
    FIG = {'rows': len(rows), 'core': len(core), 'columns': len(cols), 'scope': dict(scope), 'batch': dict(batch), 'changelog_yes': cnt(rows, 'docs_changelog')['yes'],
           'license_conflict_yes': lconf['yes'], 'npm_reviewed': reviewed, 'npm_wrong': wrong, 'release_reliable_yes': rel['yes'], 'release_stale': rstat['stale'],
           'component_manual': val['manual'], 'component_low_confidence': val['low_confidence'], 'component_invalid': val['invalid'], 'category_unknown': cat['unknown'],
           'category_name_match': wd['wikidata_name_match'], 'median_gap_core_reliable': med(reliable_core), 'median_components_core_manual': med(manual_core), 'n_gap_core_reliable': len(reliable_core),
           'median_components_core_manual': med(manual_core), 'n_components_core_manual': len(manual_core)}
    save_json(FIG, 'datasheet_figures.json')

    SUB = {x['subset']: x for x in json.load(open(os.path.join(OUT, 'thesis_subsets.json'), encoding='utf-8'))['subsets']}
    SENS = load_json('release_sensitivity.json')
    STRUCT = load_json('structural_validation.json')
    AUD = list(csv.DictReader(open(os.path.join(OUT, 'component_count_audit.csv'), encoding='utf-8')))
    aud_c = collections.Counter(x['decision'] for x in AUD)
    elig_c = [int(r['component_count_package']) for r in rows if r['eligible_component_count'] == 'yes']
    elig_r = [float(r['release_gap_median_days']) for r in rows if r['eligible_release_cadence'] == 'yes']
    mev = cnt([r for r in rows if r['npm_package'] not in ('', 'not_checked')], 'npm_mapping_evidence')
    dups = sum(1 for r in rows if r['duplicate_of'])
    rv = cnt(rows, 'review_method')
    refetch = sum(1 for r in rows if r['evidence_refetched'])
    FIG.update({'eligible_component_count': len(elig_c), 'median_components_eligible': med(elig_c), 'eligible_release_cadence': len(elig_r),
                'median_gap_eligible': med(elig_r), 'duplicates': dups, 'structural_checks': len(STRUCT), 'structural_failed': sum(1 for x in STRUCT if x['violations'])})
    save_json(FIG, 'datasheet_figures.json')
    sub_md = '\n'.join(f"| `{x['subset']}` | {x['n']} | {x['n_original_323']} | {x['n_banking_extension']} | {x['n_automotive_extension']} | {x['n_out_of_scope']} | {x['rule']} |" for x in SUB.values())
    sens_md = '\n'.join(f"| n >= {x['min_releases']} | {x['n_included']} of {x['population']} | {x['median_of_medians_days']} | {x['q1_days']}-{x['q3_days']} | {x['n_with_automation_signal']} | {x['median_with_signal_days']} / {x['median_without_signal_days']} | {x['n_window_shorter_than_24m']} |" for x in SENS)
    aud_md = '\n'.join(f"| `{x['slug']}` | {x['package']} {x['version']} | {x['value_v32']} | {x['value_v33'] or '-'} | {x['decision']} |" for x in AUD)
    readme = f"""# Design Systems Dataset - {VERSION} (thesis release)

**{VERSION} is the frozen release used in the master's thesis.** Later releases get new numbers and never overwrite it
(`frozen/{VERSION}.sha256`, `SHA256SUMS`). Sources were collected on **{D}**; AI-assisted reviews and corrections were made on **2026-11-15**
(column `review_date`). Not yet published on Zenodo or Kaggle.

## Purpose

A catalogue of publicly documented design systems with verifiable metadata - source repository, licence, npm release cadence,
component inventory and documentation signals - built for research on design systems as software artefacts. Every value names its
source; an unconfirmed value is `not_checked`, never `no`. It is a convenience sample, not a census and not a ranking.

## Files

| File | Content |
|---|---|
| `design_systems_{VERSION}.csv` / `.json` | {len(rows)} records, {len(cols)} fields |
| `design_systems_{VERSION}_core.csv` / `.json` | the {len(core)} records of the verified core |
| `thesis_subsets.csv` / `.json` | the analytical subsets below, with rules, counts and member lists |
| `data_dictionary.md` / `.csv` | every field: type, unit, allowed values, source, method, coverage, missing-value meaning |
| `structural_validation_report.md` | {len(STRUCT)} structural checks over every record |
| `validation_report.md`, `check_report_{VERSION}.md` | content checks against the evidence files |
| `component_count_audit.csv` | targeted audit of {len(AUD)} component-count records, with counted names |
| `release_threshold_sensitivity.csv` | release results under n >= 5, 10 and 20 |
| `thesis_values_govuk_carbon.md` / `.csv` | values of the two case studies |
| `thesis_methodology_summary.md` | short methodology and limitations text for the thesis |
| `changelog_{PREVIOUS}_to_{VERSION}.csv`, `changelog_v27_to_{VERSION}.csv` | every changed cell |
| `scripts/` | collection, build and validation scripts (see `REFRESH.md`) |

SHA-256 of `design_systems_{VERSION}.csv`: `{sha}` - of the frozen v27 input: `{sha27}`

## Analytical subsets (cite the subset and its n)

There is no single "verified dataset" filter. Each analysis combines scope with the validity requirements of its own measure.

| Subset | n | original_323 | banking ext. | automotive ext. | out of scope | Rule |
|---|---|---|---|---|---|---|
{sub_md}

- `scope`: original_323 = in-scope rows of the original collection round (323 rows were collected, {scope['out_of_scope']} of all rows are out of scope);
  banking_extension and automotive_extension were searched for on purpose and must not be pooled with the base set when describing the population.
- **Core** means the record is verified (in scope, not a duplicate listing, code location identified, licence confirmed and not in conflict, npm
  mapping not rejected). It does **not** mean every measure of the row is valid; each measure has its own validity or eligibility field.
- **Duplicates.** {dups} rows list a system that another row already lists (same URL, site host, repository, or name under one organisation; `duplicate_of`).
  They stay in the catalogue and are excluded from core and every eligible subset. Different implementations of one system are kept as separate rows
  (`organisation_rows` > 1 shows where an organisation has several).

## Three units that must not be mixed

- `component_count_package`: component families of **one npm package** (manual counts only are eligible; median {med(elig_c)}, n = {len(elig_c)} rows;
  filter: eligible_component_count yes). Within the verified core, manual counts have median {med(manual_core)} (n = {len(manual_core)} rows; filter: tier core, component_count_validity manual).
- `component_count_site_pages`: documented component **pages on the system's website**, only for GOV.UK and Carbon.
- Whole-system coverage: not measured. Systems that ship components in several packages (for example Amplify UI connected components,
  Zendesk Garden v9) are under-represented by any single-package count.

## Rules of the measures

- **Release cadence.** Stable versions only (`^\\d+\\.\\d+\\.\\d+$`; rc, beta, alpha, next, canary ignored), the 730 days up to {D} 23:59:59 UTC.
  Several releases on one day count separately (`release_same_day_share`); packages younger than 24 months have a shorter window (`release_window_start`).
  `release_gap_eligible` (n >= 10) is an **operational inclusion rule**, not a proof of statistical reliability. Median of the medians over the
  eligible subset: {med(elig_r)} days (n = {len(elig_r)} rows; filter: eligible_release_cadence yes). Within the verified core and the same rule: {FIG['median_gap_core_reliable']} days (n = {FIG['n_gap_core_reliable']} rows; filter: tier core, release_gap_eligible yes). Sensitivity on one fixed population:

| Rule | Included | Median of medians (days) | IQR | With automation signal | Median with / without signal | Window < 24 months |
|---|---|---|---|---|---|---|
{sens_md}

  The central value moves by {abs(SENS[0]['median_of_medians_days']-SENS[2]['median_of_medians_days']):.1f} days across the three rules, and the
  interquartile range stays similar. Rows with an automation signal have shorter median gaps at n >= 5 and n >= 10, but the order reverses at
  n >= 20. The association is therefore not stable across thresholds, and this release makes no claim about automation and cadence.
- **Automation** is a detected signal (`release_automation_signal`): tooling files, a release workflow, or a CI/bot publisher. Release frequency alone is
  never treated as a signal. `no_signal_found` is not proof of manual publishing.
- **Stale**: last stable release more than 365 days before `checked_on` ({rstat['stale']} rows).
- **Changelog**: only a changelog file in the repository root or the main package counts; `not_found` does not mean "no release notes".
- **Licence**: the npm field (published version) and the repository licence file (commit read) are compared; {lconf['yes']} rows have a conflict,
  which is reported (`license_conflict_detail`), not resolved.

## Provenance: collection, review and AI assistance

- **Measurement date**: `checked_on` is {D} for all {len(rows)} rows and is the cut-off of every release window (23:59:59 UTC). Scripts read the npm
  registry, repositories (anonymous git, files pinned to a commit), published tarballs, homepages and Wikidata. Registry evidence URLs name the exact
  version; repository links carry the commit hash; downloads cover one fixed 30-day period.
- **Review (2026-11-15)**: {rv['ai_assisted']} rows were touched by an **AI-assisted** review (Claude, an AI assistant, working under the author's direction):
  npm mapping review of all {reviewed} packages, organisation types from Wikidata, duplicate listings, component counts and the evidence audit.
  {refetch} rows have a non-empty `evidence_refetched` note recording what was fetched again on the review date. The re-fetches did not move the
  measurement cut-off: release measures still end on {D}.
- **No human review of individual records is recorded**, and no second reviewer repeated any count or decision. Values named `manual_*` mean
  item-by-item review by the AI assistant. Repeated checks by the same assistant are not independent validation.
- Independent participant reviews and monthly refreshes are **planned** for later releases; none is part of this release.

## Validation actually executed

- `scripts/32_structural_validation.py`: {len(STRUCT)} checks over all {len(rows)} records (identifiers, duplicates, required fields, types, allowed values, ranges,
  consistency of scope/tier/licence/mapping/validity, leakage of invalid or automatic values into eligible subsets, pinned evidence, dates); {FIG['structural_failed']} failed.
- `scripts/11_validate.py` and `scripts/25_check_items.py`: content checks against the evidence files (results in their reports).
- **npm mapping evidence**: {mev['repository_manifest']} packages are published from the confirmed repository (manifest found), {mev['registry_repository']} are tied by the registry record
  to the repository, {mev['registry_record_only']} rest on the registry record alone and are excluded from package-based eligible subsets.
- **Component-count audit** ({len(AUD)} records, chosen on purpose, not a representative sample): {aud_c['revised']} revised, {aud_c['withdrawn']} withdrawn, {aud_c['kept']} kept.

| Record | Package and version | v32 | v33 | Decision |
|---|---|---|---|---|
{aud_md}

## Missing values

`not_checked` = not checked or not completed; `not_found` = checked at the accepted places and not found; `unknown` = nothing could be read;
`no_signal_found` = read, no sign found; `invalid` = measured but known not to measure the intended thing; empty = not applicable, or no value
for the reason in the neighbouring status field; `0` = a real zero (counts of releases). Missing values are not missing at random: package
measures exist only for systems with public code. Never replace a missing value by zero.

{cov_md}

## Category

`category` is `unknown` for {cat['unknown']} of {len(rows)} rows. {wd['wikidata_name_match']} rows rest on an unreviewed Wikidata name match and
{wd['organisation_name_review']} on a label kept from v27. Do not use these rows in statistics by organisation type without checking them. Reviewed entities
(`wikidata_reviewed`, {wd['wikidata_reviewed']} rows) describe the organisation behind the system, not the system.

## How to read the indicators

Mentions of accessibility are not accessibility; a documentation file is not documentation quality; npm downloads are not users or adopting
organisations; CSS custom properties and colour regex counts are not semantic design tokens; a detected font name is not evidence that the
font is distributed; a Figma search result is not a verified official kit; reachability on one day says nothing about the system.

## Known limitations

- One collection date; no trend can be measured.
- Convenience sample; the extensions were searched for on purpose.
- All reviews are AI-assisted and unreplicated; {sum(1 for r in rows if r['eligible_component_count'] == 'yes' and r['component_count_review'] == 'ai_assisted_no_list')} eligible component counts have no saved item list.
- One npm package represents a system; multi-package systems are simplified.
- Page counts exist for two systems only.
- The automatic component counter was tested out of sample on 12 packages only (median ratio automatic/manual {OOS['median_ratio']}, range {OOS['min']}-{OOS['max']}, n = {OOS['n_pairs']} packages); its values never enter aggregates.
- Licence conflicts are reported, not resolved. `release_automation_signal` cannot separate human-timed CI releases from continuous publishing.
- No data from non-public systems is included; nothing from the author's employer or its internal systems is part of this dataset.

## Licence and citation

Dataset (data and documentation): **CC BY 4.0**. Scripts: MIT. The `license` field gives the licence of each listed system; it does not extend to
this dataset, and the dataset licence does not extend to the systems. The dataset holds facts and metadata only, no code, CSS, tokens or text of the systems.

Cite as: Aleksić, S. ({D[:4]}). *Design Systems Dataset* ({VERSION}) [Data set]. Sources collected {D}. Always name the subset and its n
(for example "eligible_release_cadence, n = {len(elig_r)}"). DOI to be added on publication (see `CITATION.cff`).

## Reproduction

`sh scripts/run_all.sh` rebuilds everything from the frozen v27 file, the stored evidence (`work/`) and the review files, and ends with the checks.
Requirements: Python 3.10+, git, network access to the npm registry, GitHub/GitLab raw files and Wikidata for the steps that fetch. Scripts that query
live services (homepage scan, reachability, Wikidata) give results that depend on the day they run. See `REFRESH.md`.
"""
    open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(readme)
    print('dictionary columns', len(cols), '| v27 columns mapped', len(v27cols), '| v28 columns with no v27 antecedent:', new_cols)
    print(collections.Counter(a for a, _, _ in MAP.values()))


if __name__ == '__main__':
    main()
