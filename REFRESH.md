# Rebuild and monthly refresh

Requirements: Python 3.10+, `git`, network access to github.com, gitlab.com, raw.githubusercontent.com, registry.npmjs.org, api.npmjs.org,
www.wikidata.org and dns.google. No API keys are used.

## Rebuild the current version from stored evidence

    sh scripts/run_all.sh

The bulky caches (`work/trees`, `work/tarballs`, `work/npm_latest`, `work/npm_time`, `work/raw_cache`) are not stored in the repository;
the scripts fetch them again. Repository contents may have moved on since 2026-11-14, so a rebuild on a later day is a refresh, not a replay.

## Monthly refresh (new measurement date)

1. In `scripts/common.py` set `CHECK_DATE` to today, `PREVIOUS` to the current version and `VERSION` to the next one.
2. Delete the caches named above and `work/wikidata_cache`.
3. Run the live probes: `python3 scripts/16_homepage_scan.py`, `python3 scripts/06_reachability.py`, `python3 scripts/18_wikidata_category.py`.
4. Run `sh scripts/run_all.sh`. If `05_github_candidates.py` prints "not collected", run `01_repo_facts.py` with those names and repeat.
5. Read `out/validation_report.md` and `out/check_report_<version>.md` (all checks must pass) and `out/changelog_<previous>_to_<version>.csv` (what changed since last month).
6. Run `python3 scripts/20_package_release.py` to freeze the version and assemble `release/`.
7. Commit on a branch and open a pull request. Publication on Zenodo and Kaggle is a manual step taken by the author.

Rows are never deleted. A value that can no longer be confirmed becomes `not_checked`, never `no`.
Checks in `11_validate.py` that name fixed dates or row counts must be updated together with the change that makes them outdated.
