#!/bin/sh
# Rebuild the current version from the frozen v27 file and the cached evidence, in dependency order.
set -e
cd "$(dirname "$0")/.."
# 13_probe_candidates.py, 16_homepage_scan.py, 06_reachability.py and 18_wikidata_category.py query live services; run them first on a refresh day.
python3 scripts/01_repo_facts.py
python3 scripts/05_github_candidates.py
python3 scripts/14_discover_npm.py
python3 scripts/05_github_candidates.py   # again: npm metadata of newly found packages names further repositories
python3 scripts/02_licenses.py
python3 scripts/03_release_cadence.py carbon-components carbon-components-react @carbon/styles @carbon/web-components
python3 scripts/04_carbon_manual_count.py
python3 scripts/17_auto_component_count.py
python3 scripts/07_docs_evidence.py
python3 scripts/21_changelog_scope.py     # changelog only in the root or the main package
python3 scripts/22_license_conflicts.py   # npm field vs repository file vs tarball file
python3 scripts/23_release_metrics.py     # n, reliability, automation signals, stale
python3 scripts/27_manual_counts_v32.py    # hand counts of the random out-of-sample packages
python3 scripts/24_component_validity.py  # which automatic counts are invalid
python3 scripts/28_category_apply.py      # reviewed organisation types, with identity check (reads Wikidata)
python3 scripts/29_npm_mapping_evidence.py  # npm mapping evidence class per package
python3 scripts/30_component_audit.py      # evidence audit of 15 component counts: revised, withdrawn, kept
python3 scripts/31_release_sensitivity.py  # release median at n >= 5, 10, 20
python3 scripts/08_build_v28.py
python3 scripts/33_thesis_subsets.py
python3 scripts/15_diff_versions.py
python3 scripts/34_changelog_prev.py       # cell-level changelog v32 -> v33
python3 scripts/09_thesis_values.py
python3 scripts/10_docs.py
python3 scripts/12_build_artifact.py
python3 scripts/11_validate.py
python3 scripts/32_structural_validation.py  # 47 structural checks over every record
python3 scripts/25_check_items.py         # tests per review item; datasheet figures vs interface
python3 scripts/20_package_release.py   # freeze + assemble release/ (uploads nothing)
