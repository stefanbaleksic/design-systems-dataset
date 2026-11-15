# Structural validation - v33

345 records, 87 fields. 47 checks executed by `scripts/32_structural_validation.py`: 47 passed, 0 failed.

| Group | Check | Violations | Exceptions |
|---|---|---|---|
| identity | slug is unique | 0 |  |
| identity | slug matches ^[a-z0-9-]+$ | 0 |  |
| identity | no two rows are identical apart from the slug | 0 |  |
| identity | every duplicate_of names an existing primary row that is not itself a duplicate | 0 |  |
| identity | every group of rows sharing URL, repository, package or organisation+name is resolved (marked duplicate or recorded as distinct) | 0 |  |
| fields | required fields are filled (url may be empty only for an out-of-scope row whose notes say no documentation site was found) | 0 |  |
| fields | integer fields parse as non-negative integers | 0 |  |
| fields | numeric fields parse as non-negative numbers | 0 |  |
| fields | date fields are ISO dates | 0 |  |
| fields | URL fields start with http(s):// | 0 |  |
| fields | categorical fields hold only allowed values | 0 |  |
| ranges | release_same_day_share is within 0-1 | 0 |  |
| ranges | release_gap_median_days is within 0-730 | 0 |  |
| ranges | release_count_used does not exceed npm_versions_total | 0 |  |
| ranges | component_count_package is within 0-500 | 0 |  |
| ranges | site page counts exist only for the two case studies | 0 |  |
| consistency | scope = out_of_scope exactly when in_scope = no | 0 |  |
| consistency | in-scope rows carry the scope of their batch | 0 |  |
| consistency | core rows are in scope, not duplicates, licence confirmed, mapping not rejected | 0 |  |
| consistency | license_status = conflict exactly when license_conflict = yes | 0 |  |
| consistency | open_source is not_checked unless the licence is confirmed or in conflict | 0 |  |
| consistency | a licence identifier is present only with a confirmed or conflicting statement | 0 |  |
| consistency | npm_mapping_verified and npm_mapping_evidence are empty exactly when there is no package | 0 |  |
| consistency | no npm mapping is left unverified | 0 |  |
| consistency | release_gap_eligible = yes exactly when release_count_used >= 10 | 0 |  |
| consistency | release_automation_signal = signal_detected only with a recorded signal | 0 |  |
| consistency | release frequency is never recorded as an automation signal | 0 |  |
| consistency | component_count_method and component_count_validity agree | 0 |  |
| analytical | invalid component counts have no value in component_count_package | 0 |  |
| analytical | automatic counts never enter the eligible component subset | 0 |  |
| analytical | eligible component counts: manual, medium/high confidence, >= 1, mapping evidenced | 0 |  |
| analytical | rejected package mappings keep no dependent values | 0 |  |
| analytical | out-of-scope rows are in no eligible subset | 0 |  |
| analytical | duplicate listings are in no eligible subset | 0 |  |
| analytical | eligible release rows have n >= 10 and a median | 0 |  |
| analytical | licence-analysis rows have a confirmed, non-conflicting licence | 0 |  |
| evidence | no evidence link uses the moving /latest tag of a registry | 0 |  |
| evidence | repository file links are pinned to a 40-character commit | 0 |  |
| evidence | no evidence link contains raw brackets | 0 |  |
| dates | npm_first_publish <= npm_last_publish <= checked_on | 0 |  |
| dates | repo_last_commit_date <= checked_on | 0 |  |
| dates | release_window_start lies within the 730 days before checked_on | 0 |  |
| dates | release_window_start is not before the first publish | 0 |  |
| dates | checked_on is the single collection date for every row | 0 |  |
| dates | review_date is set exactly for reviewed rows and is not before checked_on | 0 |  |
| dates | every re-fetch named in evidence_refetched is dated on the review date | 0 |  |
| provenance | no note says a review was made "by hand", "manually" or by a human | 0 |  |

## Recorded as distinct, not duplicates

- nhs-uk-frontend-nhsuk-frontend / nhs-uk-frontend-react-components: two implementations with their own packages (Nunjucks/CSS and a React port)
- b-c-design-system-react-components / b-c-web-components-bcgov-design-system-web-components: two implementations with their own repositories
- alfa-feather-arui-feather / core-components: two generations with their own packages
- audi-ui / audi-ui-2: a brand guideline page (out of scope) and a component library
- braid-design-system / seek-style-guide: two generations with their own packages
- nord-design-system / nordhealth: probably the same system (different URLs of one organisation), but no checkable link was established; left unmarked
- lost-my-name-design-system / wonderbly-design-system: possibly the same system after a company rename; no checkable link was established; left unmarked
- portinari-ui / portinari-ui-portinari-style: a site and a theme package; relation not established

## Marked as duplicate listings (kept in the catalogue, excluded from every eligible subset)

- `arbetsformedlingen-design-system` -> `arbetsformedlingen-digi-designsystem-se-af` (same_url)
- `calcite` -> `esri-calcite` (same_url)
- `pluralsight-design-system` -> `pluralsight-design-system-ps-design-system-core` (same_url)
- `cedar` -> `rei-cedar` (same_url)
- `lightning-design-system` -> `salesforce-lightning-design-system` (same_url)
- `circuitui` -> `sumup-circuit-ui` (same_url)
- `thumbprint` -> `thumbtack-thumbprint` (same_url)
- `clarity-design-system` -> `clarity-vmware` (same_url)
- `new-york-state-design-system` -> `nys-design-system-nysds-components` (same_site_host_and_repository)
- `scania-digital-design-system` -> `tegel` (same_site_host)
- `patternfly-design-system` -> `patternfly` (same_site_host)
- `jetbrains-web-ui` -> `jetbrains-ring-ui` (url_is_the_documentation_of_the_primary_repository)
- `priceline-priceline-one` -> `priceline-priceline-one-2` (same_name_and_organisation)
- `skyscanner-backpack-2` -> `skyscanner-backpack` (same_name_and_organisation)
- `brainly-style-guide` -> `brainly-style-guide-2` (same_name_and_organisation)
