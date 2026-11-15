# Design Systems Dataset - v33 (thesis release)

**v33 is the frozen release used in the master's thesis.** Later releases get new numbers and never overwrite it
(`frozen/v33.sha256`, `SHA256SUMS`). Sources were collected on **2026-11-14**; AI-assisted reviews and corrections were made on **2026-11-15**
(column `review_date`). Not yet published on Zenodo or Kaggle.

## Purpose

A catalogue of publicly documented design systems with verifiable metadata - source repository, licence, npm release cadence,
component inventory and documentation signals - built for research on design systems as software artefacts. Every value names its
source; an unconfirmed value is `not_checked`, never `no`. It is a convenience sample, not a census and not a ranking.

## Files

| File | Content |
|---|---|
| `design_systems_v33.csv` / `.json` | 345 records, 87 fields |
| `design_systems_v33_core.csv` / `.json` | the 145 records of the verified core |
| `thesis_subsets.csv` / `.json` | the analytical subsets below, with rules, counts and member lists |
| `data_dictionary.md` / `.csv` | every field: type, unit, allowed values, source, method, coverage, missing-value meaning |
| `structural_validation_report.md` | 47 structural checks over every record |
| `validation_report.md`, `check_report_v33.md` | content checks against the evidence files |
| `component_count_audit.csv` | targeted audit of 15 component-count records, with counted names |
| `release_threshold_sensitivity.csv` | release results under n >= 5, 10 and 20 |
| `thesis_values_govuk_carbon.md` / `.csv` | values of the two case studies |
| `thesis_methodology_summary.md` | short methodology and limitations text for the thesis |
| `changelog_v32_to_v33.csv`, `changelog_v27_to_v33.csv` | every changed cell |
| `scripts/` | collection, build and validation scripts (see `REFRESH.md`) |

SHA-256 of `design_systems_v33.csv`: `056a02c52054934cd02de48e06a7f3aef5400b7bb16523ae7e3679c35857c372` - of the frozen v27 input: `9c991cd5bf7a74c5a1064cecee8c61c5d51a124d4da1ba7136bc53a156f54741`

## Analytical subsets (cite the subset and its n)

There is no single "verified dataset" filter. Each analysis combines scope with the validity requirements of its own measure.

| Subset | n | original_323 | banking ext. | automotive ext. | out of scope | Rule |
|---|---|---|---|---|---|---|
| `full_catalog` | 345 | 307 | 15 | 7 | 16 | every record |
| `in_scope` | 329 | 307 | 15 | 7 | 0 | in_scope = yes |
| `in_scope_primary` | 314 | 292 | 15 | 7 | 0 | in_scope = yes AND duplicate_of is empty (each system counted once) |
| `original_323_in_scope_primary` | 292 | 292 | 0 | 0 | 0 | scope = original_323 AND duplicate_of is empty (base set without the targeted extensions) |
| `verified_core` | 145 | 129 | 13 | 3 | 0 | verification_tier = core (identity, scope, code location and licence verified; not every measure) |
| `eligible_component_count` | 37 | 35 | 2 | 0 | 0 | eligible_component_count = yes: in scope, not a duplicate, npm mapping reviewed with repository or registry evidence, component_count_validity = manual, confidence medium or high, count >= 1. Unit: component families of one npm package |
| `eligible_component_count_list_saved` | 17 | 15 | 2 | 0 | 0 | eligible_component_count = yes AND component_count_review = ai_assisted_list_saved (the counted names can be checked again) |
| `eligible_release_cadence` | 78 | 68 | 9 | 1 | 0 | eligible_release_cadence = yes: in scope, not a duplicate, npm mapping reviewed with repository or registry evidence, release_count_used >= 10 (operational inclusion rule), median present |
| `eligible_license_analysis` | 146 | 130 | 13 | 3 | 0 | eligible_license_analysis = yes: in scope, not a duplicate, license_status = confirmed (conflicts excluded) |
| `license_conflicts` | 6 | 6 | 0 | 0 | 0 | in scope, not a duplicate, license_conflict = yes (reported separately, not resolved) |
| `site_page_counts` | 2 | 2 | 0 | 0 | 0 | component_count_site_pages present (documentation pages; a different unit from package counts) |
| `case_studies` | 2 | 2 | 0 | 0 | 0 | the two thesis case studies |

- `scope`: original_323 = in-scope rows of the original collection round (323 rows were collected, 16 of all rows are out of scope);
  banking_extension and automotive_extension were searched for on purpose and must not be pooled with the base set when describing the population.
- **Core** means the record is verified (in scope, not a duplicate listing, code location identified, licence confirmed and not in conflict, npm
  mapping not rejected). It does **not** mean every measure of the row is valid; each measure has its own validity or eligibility field.
- **Duplicates.** 15 rows list a system that another row already lists (same URL, site host, repository, or name under one organisation; `duplicate_of`).
  They stay in the catalogue and are excluded from core and every eligible subset. Different implementations of one system are kept as separate rows
  (`organisation_rows` > 1 shows where an organisation has several).

## Three units that must not be mixed

- `component_count_package`: component families of **one npm package** (manual counts only are eligible; median 45, n = 37 rows;
  filter: eligible_component_count yes). Within the verified core, manual counts have median 42 (n = 49 rows; filter: tier core, component_count_validity manual).
- `component_count_site_pages`: documented component **pages on the system's website**, only for GOV.UK and Carbon.
- Whole-system coverage: not measured. Systems that ship components in several packages (for example Amplify UI connected components,
  Zendesk Garden v9) are under-represented by any single-package count.

## Rules of the measures

- **Release cadence.** Stable versions only (`^\d+\.\d+\.\d+$`; rc, beta, alpha, next, canary ignored), the 730 days up to 2026-11-14 23:59:59 UTC.
  Several releases on one day count separately (`release_same_day_share`); packages younger than 24 months have a shorter window (`release_window_start`).
  `release_gap_eligible` (n >= 10) is an **operational inclusion rule**, not a proof of statistical reliability. Median of the medians over the
  eligible subset: 8.6 days (n = 78 rows; filter: eligible_release_cadence yes). Within the verified core and the same rule: 8.8 days (n = 87 rows; filter: tier core, release_gap_eligible yes). Sensitivity on one fixed population:

| Rule | Included | Median of medians (days) | IQR | With automation signal | Median with / without signal | Window < 24 months |
|---|---|---|---|---|---|---|
| n >= 5 | 83 of 88 | 8.9 | 4.9-14.9 | 68 | 8.6 / 13.1 | 5 |
| n >= 10 | 78 of 88 | 8.6 | 4.9-14.2 | 66 | 8.3 / 11.0 | 5 |
| n >= 20 | 66 of 88 | 7.6 | 4.2-13.1 | 59 | 7.9 / 7.0 | 5 |

  The central value moves by 1.3 days across the three rules, and the
  interquartile range stays similar. Rows with an automation signal have shorter median gaps at n >= 5 and n >= 10, but the order reverses at
  n >= 20. The association is therefore not stable across thresholds, and this release makes no claim about automation and cadence.
- **Automation** is a detected signal (`release_automation_signal`): tooling files, a release workflow, or a CI/bot publisher. Release frequency alone is
  never treated as a signal. `no_signal_found` is not proof of manual publishing.
- **Stale**: last stable release more than 365 days before `checked_on` (39 rows).
- **Changelog**: only a changelog file in the repository root or the main package counts; `not_found` does not mean "no release notes".
- **Licence**: the npm field (published version) and the repository licence file (commit read) are compared; 7 rows have a conflict,
  which is reported (`license_conflict_detail`), not resolved.

## Provenance: collection, review and AI assistance

- **Measurement date**: `checked_on` is 2026-11-14 for all 345 rows and is the cut-off of every release window (23:59:59 UTC). Scripts read the npm
  registry, repositories (anonymous git, files pinned to a commit), published tarballs, homepages and Wikidata. Registry evidence URLs name the exact
  version; repository links carry the commit hash; downloads cover one fixed 30-day period.
- **Review (2026-11-15)**: 238 rows were touched by an **AI-assisted** review (Claude, an AI assistant, working under the author's direction):
  npm mapping review of all 145 packages, organisation types from Wikidata, duplicate listings, component counts and the evidence audit.
  168 rows have a non-empty `evidence_refetched` note recording what was fetched again on the review date. The re-fetches did not move the
  measurement cut-off: release measures still end on 2026-11-14.
- **No human review of individual records is recorded**, and no second reviewer repeated any count or decision. Values named `manual_*` mean
  item-by-item review by the AI assistant. Repeated checks by the same assistant are not independent validation.
- Independent participant reviews and monthly refreshes are **planned** for later releases; none is part of this release.

## Validation actually executed

- `scripts/32_structural_validation.py`: 47 checks over all 345 records (identifiers, duplicates, required fields, types, allowed values, ranges,
  consistency of scope/tier/licence/mapping/validity, leakage of invalid or automatic values into eligible subsets, pinned evidence, dates); 0 failed.
- `scripts/11_validate.py` and `scripts/25_check_items.py`: content checks against the evidence files (results in their reports).
- **npm mapping evidence**: 112 packages are published from the confirmed repository (manifest found), 6 are tied by the registry record
  to the repository, 25 rest on the registry record alone and are excluded from package-based eligible subsets.
- **Component-count audit** (15 records, chosen on purpose, not a representative sample): 3 revised, 4 withdrawn, 8 kept.

| Record | Package and version | v32 | v33 | Decision |
|---|---|---|---|---|
| `amplify-ui` | @aws-amplify/ui-react 6.15.7 | 45 | 47 | revised |
| `sumup-circuit-ui` | @sumup-oss/circuit-ui 12.6.0 | 77 | 48 | revised |
| `wikimedia-codex` | @wikimedia/codex 2.8.0 | 36 | 34 | revised |
| `monday-vibe` | @vibe/core 4.5.39 | 11 | - | withdrawn |
| `altinn-components` | @altinn/altinn-components 0.79.2 | 89 | - | withdrawn |
| `power-home-remodeling-playbook` | playbook-ui 18.3.0 | 102 | - | withdrawn |
| `pluralsight-design-system-ps-design-system-core` | @pluralsight/ps-design-system-core 10.0.4 | 0 | - | withdrawn |
| `gov-uk-design-system` | govuk-frontend 6.6.0 | 39 | 39 | kept |
| `carbon-design-system` | @carbon/react 1.120.0 | 51 | 51 | kept |
| `mantine` | @mantine/core 9.8.0 | 120 | 120 | kept |
| `auth0-styleguide-react-components` | @auth0/styleguide-react-components 1.0.4 | 6 | 6 | kept |
| `ray` | @wework/ray-core 1.16.9 | 15 | 15 | kept |
| `vanilla-framework` | vanilla-framework 4.61.0 | 57 | 57 | kept |
| `garden` | not_checked  | (none) | (none) | kept |
| `diia` | @diia-inhouse/design-system 5.32.4 | (none) | (none) | kept |

## Missing values

`not_checked` = not checked or not completed; `not_found` = checked at the accepted places and not found; `unknown` = nothing could be read;
`no_signal_found` = read, no sign found; `invalid` = measured but known not to measure the intended thing; empty = not applicable, or no value
for the reason in the neighbouring status field; `0` = a real zero (counts of releases). Missing values are not missing at random: package
measures exist only for systems with public code. Never replace a missing value by zero.

| Field | Core tier, informative (n = 145) | Catalogue tier, informative (n = 200) | What a missing value means |
|---|---|---|---|
| `source_repo_url` | 127 of 145 (88%) | 14 of 200 (7%) | no repository could be confirmed (not: the system has none) |
| `license` | 145 of 145 (100%) | 12 of 200 (6%) | not confirmed; see license_status for the reason |
| `npm_package` | 128 of 145 (88%) | 15 of 200 (8%) | no package known, or mapping rejected (`not_checked`) |
| `release_gap_median_days` | 99 of 145 (68%) | 9 of 200 (4%) | no package, or fewer than 2 stable releases in the window |
| `component_count_package` | 78 of 145 (54%) | 7 of 200 (4%) | not counted, or automatic result withdrawn (see component_count_validity) |
| `component_count_site_pages` | 2 of 145 (1%) | 0 of 200 (0%) | counted only for the two case studies |
| `docs_changelog` | 127 of 145 (88%) | 14 of 200 (7%) | `not_checked` = no repository; `not_found` is informative and counted here |
| `category` | 120 of 145 (83%) | 176 of 200 (88%) | `unknown` = organisation type not established |
| `homepage_mentions_docs` | 120 of 145 (83%) | 144 of 200 (72%) | `not_checked` = homepage could not be fetched |

## Category

`category` is `unknown` for 49 of 345 rows. 3 rows rest on an unreviewed Wikidata name match and
7 on a label kept from v27. Do not use these rows in statistics by organisation type without checking them. Reviewed entities
(`wikidata_reviewed`, 161 rows) describe the organisation behind the system, not the system.

## How to read the indicators

Mentions of accessibility are not accessibility; a documentation file is not documentation quality; npm downloads are not users or adopting
organisations; CSS custom properties and colour regex counts are not semantic design tokens; a detected font name is not evidence that the
font is distributed; a Figma search result is not a verified official kit; reachability on one day says nothing about the system.

## Known limitations

- One collection date; no trend can be measured.
- Convenience sample; the extensions were searched for on purpose.
- All reviews are AI-assisted and unreplicated; 20 eligible component counts have no saved item list.
- One npm package represents a system; multi-package systems are simplified.
- Page counts exist for two systems only.
- The automatic component counter was tested out of sample on 12 packages only (median ratio automatic/manual 1.05, range 0.96-1.49, n = 12 packages); its values never enter aggregates.
- Licence conflicts are reported, not resolved. `release_automation_signal` cannot separate human-timed CI releases from continuous publishing.
- No data from non-public systems is included; nothing from the author's employer or its internal systems is part of this dataset.

## Licence and citation

Dataset (data and documentation): **CC BY 4.0**. Scripts: MIT. The `license` field gives the licence of each listed system; it does not extend to
this dataset, and the dataset licence does not extend to the systems. The dataset holds facts and metadata only, no code, CSS, tokens or text of the systems.

Cite as: Aleksić, S. (2026). *Design Systems Dataset* (v33) [Data set]. Sources collected 2026-11-14. Always name the subset and its n
(for example "eligible_release_cadence, n = 78"). DOI to be added on publication (see `CITATION.cff`).

## Reproduction

`sh scripts/run_all.sh` rebuilds everything from the frozen v27 file, the stored evidence (`work/`) and the review files, and ends with the checks.
Requirements: Python 3.10+, git, network access to the npm registry, GitHub/GitLab raw files and Wikidata for the steps that fetch. Scripts that query
live services (homepage scan, reachability, Wikidata) give results that depend on the day they run. See `REFRESH.md`.
