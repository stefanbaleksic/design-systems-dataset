# Methodology and limitations summary - Design Systems Dataset v33

Release: v33 (thesis release). Measurement cut-off: 2026-11-14 23:59:59 UTC (`checked_on` for all 345 rows).
AI-assisted review and corrections: 2026-11-15. Every review in this release was made by an AI assistant working under the
author's direction; no human reviewer checked individual records, and no independent replication has been done.

## 1. Population and sample

- Recommended wording for the thesis: "a catalogue of 345 records, of which 314 are in the research scope after excluding duplicate listings" (`in_scope_primary` = 314).
- 345 rows. 323 rows form the original collection round (`scope = original_323`; 307 in scope, 16 out of scope).
  15 banking and 7 automotive extension rows were searched for on purpose (`banking_extension`, `automotive_extension`).
- The sample is a convenience sample of publicly documented design systems found through directories, web searches and
  named candidate lists. It is not a census of design systems and not a ranking.
- 15 rows duplicate a system already listed (`duplicate_of`). They are kept, marked, and excluded from core and eligible subsets.
- Analytical subsets are defined in `thesis_subsets.csv` (rules, n, member lists). Always report the subset and its n.
  The verified core (n = 145) requires an in-scope, non-duplicate row with a code location, a confirmed licence without
  conflict and a non-rejected npm mapping. Core does not mean that every measure of a row is valid.

## 2. Measures and their rules

| Measure | Rule | Eligible subset (n) |
|---|---|---|
| Release cadence (median days between stable npm releases) | stable versions only (x.y.z); 730 days up to the cut-off; n >= 10 stable releases (operational inclusion rule) | `eligible_release_cadence` (78) |
| Component count, package unit | manual counts only (automatic counts are low confidence and never aggregated); mapping reviewed; count >= 1 | `eligible_component_count` (37) |
| Component count, site-page unit | documented component pages on the website; only GOV.UK and Carbon | 2 case studies |
| Licence | npm field and repository licence file compared; conflicts reported, not resolved | `eligible_license_analysis` (146); conflicts (7 rows) reported separately |
| Release automation | detected signal only (tooling files, release workflow, CI/bot publisher); release frequency is not a signal | not a subset; `release_automation_signal` |

- Release sensitivity: the median of medians across the eligible rows is 8.9 days (n >= 5), 8.6 days (n >= 10) and
  7.6 days (n >= 20), on one fixed population of 88 packages. The dataset uses n >= 10; all three thresholds are reported in
  `release_threshold_sensitivity.csv`. The central value moves by about 1.3 days across them.
  Packages included at each threshold: n >= 5: 83 of 88; n >= 10: 78 of 88; n >= 20: 66 of 88.
  Cadence is described as the median of the gaps between consecutive stable npm releases.
- Automation and cadence: rows with a detected signal have shorter median gaps at n >= 5 and n >= 10 (8.6 vs 13.1 and 8.3 vs 11.0 days),
  but the order reverses at n >= 20 (7.9 vs 7.0 days). The association is not stable across thresholds, so no claim about automation and cadence is made.

## 3. Evidence and provenance

- Registry data (npm record, time map, tarball, downloads for a fixed 30-day period), repositories read at pinned commits,
  homepages and Wikidata entities. Evidence URLs name the exact version or commit.
- npm mapping evidence: 112 packages are published from the confirmed repository (manifest found), 6 are tied by the registry
  record to the repository, 25 rest on the registry record alone. Only the first two classes enter package-based eligible subsets.
- Category: 161 rows have a reviewed Wikidata entity with an identity link; 3 rows rest on an unreviewed name match;
  7 rows keep a label from v27; 49 rows are `unknown`.
- 238 rows carry an AI-assisted review note dated 2026-11-15; 168 rows carry a note of evidence fetched again on that date.

## 4. Validation executed

| Check | Result |
|---|---|
| Structural validation (`scripts/32_structural_validation.py`) | 47 checks, 0 failed |
| Content validation (`scripts/11_validate.py`) | 52 checks, 52 passed |
| Item checks (`scripts/25_check_items.py`, `check_report_v33.md`) | 54 checks, 54 passed |
| Component-count audit (`component_count_audit.csv`) | 15 records chosen on purpose: 3 revised, 4 withdrawn, 8 kept |
| Automatic counter, out of sample (12 packages) | median ratio automatic/manual 1.05, range 0.96-1.49; only manual counts are used in the dataset |

These checks verify internal consistency and agreement with the evidence files. They do not verify that the evidence is correct
in the world, and they were written and run by the same author with AI assistance. They are not independent validation.

## 5. Limitations and the thesis claims they restrict

1. Single measurement date (2026-11-14). No trend, change over time or growth claim can be made.
2. Convenience sample with targeted extensions. Claims must be limited to the sample and named subsets; no claim about the
   population of design systems.
3. All reviews are AI-assisted and unreplicated. Claims must not describe the data as human-validated or independently validated.
   20 eligible component counts have no saved item list and cannot be re-checked item by item.
4. One npm package represents a system. Systems that spread components over several packages are under-counted; no whole-system
   coverage claim is possible.
5. Component counts measure component families of one package, not quality, adoption or completeness. Site-page counts exist for two systems only.
6. Release cadence measures publication regularity of stable npm releases over 24 months. The n >= 10 rule is operational,
   not a statistical guarantee. Release automation is a detected signal and cannot separate scheduled human releases from continuous publishing.
7. Licence conflicts are reported, not resolved. Licence claims concern the stated licence of a listed system, not its legal status in use.
8. npm downloads are not users. Documentation signals (changelog, Storybook, accessibility mentions) indicate presence, not quality.
9. Missing values are not random. Package measures exist only for systems with public code. Missing values must not be treated as zero.
10. Category is an organisation type with varying evidence; 49 rows are unknown and some rows rest on name matches.

## 6. How to describe the release accurately

"The Design Systems Dataset v33 is a convenience sample of 345 publicly documented design systems, measured on 14 November 2026.
Repository, licence, npm release cadence and component-count fields were collected from public registries, repositories and
websites, and were reviewed with AI assistance on 15 November 2026. Analyses use named subsets (for example
eligible_release_cadence, n = 78) and report medians with their n. Automatic component counts are not used in aggregates.
The dataset has not been independently validated, has a single measurement date and does not represent all design systems."

Do not describe the release as fully validated, publication-ready, peer-reviewed, human-reviewed or representative.
Monthly updates and independent participant reviews are planned for later releases and are not part of v33.
