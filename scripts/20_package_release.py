"""Freeze the current version and assemble the release folders. Nothing is uploaded anywhere.

  out_<version>_frozen/        frozen copy of out/ (+ SHA-256 in frozen/<version>.sha256)
  release/repository/          tree for the Git repository and for the Zenodo upload (data, docs, scripts, input, evidence)
  release/kaggle/              flat data files + dataset-metadata.json for `kaggle datasets create`
  release/design-systems-dataset-<version>.zip          archive of release/repository (the file to upload to Zenodo)
  release/design-systems-dataset-<version>-kaggle.zip   archive of release/kaggle

Author metadata that only the author can supply (ORCID, affiliation, Kaggle user name, DOI) is left as a clearly marked placeholder.
"""
import csv, json, os, shutil, hashlib, zipfile
from common import *

AUTHOR_FAMILY, AUTHOR_GIVEN = 'Aleksić', 'Stefan'
TITLE = 'Design Systems Dataset'
RELEASE_DATE = '2026-11-15'  # date of this release; measurements are as of CHECK_DATE
SUMMARY = ('A catalogue of publicly documented design systems with verifiable metadata: source repository, licence, npm release cadence, '
           'component counts, documentation signals and reachability. Every value names its source and collection date; '
           'unconfirmed values are recorded as not_checked.')
KEYWORDS = ['design systems', 'user interface', 'component libraries', 'open source', 'software licences', 'release cadence', 'npm', 'front-end engineering']
REL = os.path.join(BASE, 'release')
DATA_FILES = [f'design_systems_{VERSION}.csv', f'design_systems_{VERSION}_core.csv', 'data_dictionary.csv', 'data_dictionary.md',
              f'changelog_{PREVIOUS}_to_{VERSION}.csv', f'changelog_v27_to_{VERSION}.csv', 'column_map_v27_to_v28.csv',
              'thesis_values_govuk_carbon.csv', 'thesis_values_govuk_carbon.md', 'thesis_methodology_summary.md',
              'thesis_subsets.csv', 'thesis_subsets.json', 'release_threshold_sensitivity.csv', 'structural_validation_report.md',
              'component_count_audit.csv', 'design_systems_%s.json' % VERSION, 'design_systems_%s_core.json' % VERSION,
              'validation_report.md', f'check_report_{VERSION}.md']
EVIDENCE = ['repo_facts.json', 'github.json', 'licenses.json', 'release_cadence.json', 'npm_downloads.json', 'npm_discovered.json', 'homepage_scan.json',
            'reachability.json', 'docs.json', 'auto_counts.json', 'carbon_count.json', 'wikidata_category.json', 'bank_candidates_checked.json',
            'car_candidates_checked.json', 'tarball_index.json', 'extra_repos.txt', 'report_numbers.json',
            'changelog_scope.json', 'license_conflicts.json', 'release_metrics.json', 'component_validity.json', 'datasheet_figures.json',
            'manual_counts_v32.json', 'oos_sample.json', 'category_candidates.json', 'category_reviewed.json',
            'release_sensitivity.json', 'structural_validation.json', 'component_audit_lists.json', 'npm_mapping_evidence.json']


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(text)


def zipdir(src, dst):
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(src):
            for f in sorted(files):
                p = os.path.join(root, f)
                z.write(p, os.path.join(os.path.basename(dst)[:-4], os.path.relpath(p, src)))


def main():
    rows = list(csv.DictReader(open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), encoding='utf-8')))
    core = [r for r in rows if r['verification_tier'] == 'core']
    dic = list(csv.DictReader(open(os.path.join(OUT, 'data_dictionary.csv'), encoding='utf-8')))
    num = VERSION.lstrip('v')

    # ---- freeze
    shutil.rmtree(os.path.join(OUT, 'scripts'), ignore_errors=True)
    shutil.copytree(os.path.join(BASE, 'scripts'), os.path.join(OUT, 'scripts'), ignore=shutil.ignore_patterns('__pycache__'))
    fr = os.path.join(BASE, f'out_{VERSION}_frozen')
    shutil.rmtree(fr, ignore_errors=True)
    shutil.copytree(OUT, fr)
    sha = hashlib.sha256(open(os.path.join(fr, f'design_systems_{VERSION}.csv'), 'rb').read()).hexdigest()
    w(os.path.join(BASE, 'frozen', f'{VERSION}.sha256'), f'{sha}  design_systems_{VERSION}.csv\n')

    # ---- repository / Zenodo tree
    shutil.rmtree(REL, ignore_errors=True)
    repo = os.path.join(REL, 'repository')
    for f in DATA_FILES:
        os.makedirs(os.path.join(repo, 'out'), exist_ok=True)
        shutil.copy(os.path.join(OUT, f), os.path.join(repo, 'out', f))
    shutil.copy(os.path.join(OUT, 'README.md'), os.path.join(repo, 'out', 'README.md'))
    shutil.copy(os.path.join(OUT, f'design_systems_{VERSION}.html'), os.path.join(repo, 'out', f'design_systems_{VERSION}.html'))
    shutil.copytree(os.path.join(BASE, 'scripts'), os.path.join(repo, 'scripts'), ignore=shutil.ignore_patterns('__pycache__'))
    os.makedirs(os.path.join(repo, 'frozen'))
    for f in sorted(os.listdir(os.path.join(BASE, 'frozen'))):
        shutil.copy(os.path.join(BASE, 'frozen', f), os.path.join(repo, 'frozen', f))
    for v in ('v28', 'v29', 'v30', 'v31', 'v32'):  # earlier releases that the scripts compare against
        os.makedirs(os.path.join(repo, f'out_{v}_frozen'))
        shutil.copy(os.path.join(BASE, f'out_{v}_frozen', f'design_systems_{v}.csv'), os.path.join(repo, f'out_{v}_frozen', f'design_systems_{v}.csv'))
    os.makedirs(os.path.join(repo, 'work'))
    for f in EVIDENCE:
        shutil.copy(os.path.join(WORK, f), os.path.join(repo, 'work', f))

    w(os.path.join(repo, 'README.md'), f"""# {TITLE}

{SUMMARY}

**Version {VERSION}**, sources read on {CHECK_DATE}: {len(rows)} design systems, {len(core)} of them in the verified core tier, {len(rows[0])} columns.

| Start here | |
|---|---|
| [`out/README.md`](out/README.md) | datasheet: purpose, sample, method, limitations |
| [`out/design_systems_{VERSION}_core.csv`](out/design_systems_{VERSION}_core.csv) | verified core tier, the file to analyse |
| [`out/design_systems_{VERSION}.csv`](out/design_systems_{VERSION}.csv) | all rows (core + catalogue) |
| [`out/data_dictionary.md`](out/data_dictionary.md) | every column: meaning, allowed values, source, coverage |
| [`out/validation_report.md`](out/validation_report.md), [`out/check_report_{VERSION}.md`](out/check_report_{VERSION}.md) | automated checks on this version |
| [`out/thesis_values_govuk_carbon.md`](out/thesis_values_govuk_carbon.md) | values for the two case studies |
| [`REFRESH.md`](REFRESH.md) | how to rebuild and how to run the monthly refresh |

## Layout

- `out/` current release; `out_v28_frozen/` to `out_v31_frozen/` earlier releases used for comparison
- `frozen/` the original v27 input file and the SHA-256 of every release
- `scripts/` numbered build scripts; `sh scripts/run_all.sh` rebuilds `out/` and ends with the checks
- `work/` evidence collected on {CHECK_DATE} (JSON); bulky caches (repository trees, npm tarballs) are not stored and are fetched again when needed

## Citation and licence

See [`CITATION.cff`](CITATION.cff). Data: CC BY 4.0. Scripts: MIT. See [`LICENSE.md`](LICENSE.md).
The dataset holds facts and metadata only; the licence of each listed system is given in the `license` column and does not extend to this dataset.
""")
    w(os.path.join(repo, 'LICENSE.md'), f"""# Licence

Proposed by the build script; **to be confirmed by the author before publication**.

- **Data and documentation** (`out/`, `frozen/`, `work/`, `*.md`): Creative Commons Attribution 4.0 International (CC BY 4.0),
  https://creativecommons.org/licenses/by/4.0/legalcode
- **Scripts** (`scripts/`): MIT License.

Copyright (c) 2026 {AUTHOR_GIVEN} {AUTHOR_FAMILY}

MIT License: Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files
(the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish,
distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the
following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY
CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE
OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
""")
    w(os.path.join(repo, 'CITATION.cff'), f"""cff-version: 1.2.0
message: "If you use this dataset, please cite it as below."
type: dataset
title: "{TITLE}"
version: "{VERSION}"
date-released: "{RELEASE_DATE}"
authors:
  - family-names: "{AUTHOR_FAMILY}"
    given-names: "{AUTHOR_GIVEN}"
    # orcid: "https://orcid.org/0000-0000-0000-0000"   # TODO author: add ORCID
    # affiliation: ""                                   # TODO author: add affiliation
abstract: "{SUMMARY}"
keywords:
{chr(10).join('  - "' + k + '"' for k in KEYWORDS)}
license: CC-BY-4.0
# doi: ""   # TODO author: add the Zenodo DOI after the first publication
""")
    w(os.path.join(repo, '.zenodo.json'), json.dumps({
        'title': f'{TITLE} ({VERSION})', 'upload_type': 'dataset', 'version': VERSION, 'publication_date': RELEASE_DATE, 'language': 'eng',
        'description': f'<p>{SUMMARY}</p><p>Version {VERSION}, sources read on {CHECK_DATE}: {len(rows)} design systems, {len(core)} in the verified core tier, '
                       f'{len(rows[0])} columns. The archive contains the data files, a data dictionary, a datasheet with method and limitations, '
                       'a per-cell changelog, the validation report and the scripts that rebuild everything from the frozen input.</p>'
                       '<p>The sample is a convenience sample of publicly listed systems, not a census. Choose an analytical subset from thesis_subsets.csv and report its n; the core tier is not a validity filter for every measure.</p>',
        'creators': [{'name': f'{AUTHOR_FAMILY}, {AUTHOR_GIVEN}'}],
        'keywords': KEYWORDS, 'license': 'cc-by-4.0', 'access_right': 'open',
        'notes': 'Core means the record is verified, not every measure: use component counts only where component_count_validity = manual and release medians only where release_gap_eligible = yes. Single collection date. Assembled with an AI assistant (Claude) under the author\'s direction; manual counts and reviews were not independently replicated.',
    }, ensure_ascii=False, indent=2) + '\n')
    w(os.path.join(repo, '.gitignore'), '__pycache__/\nwork/clones/\nwork/trees/\nwork/tarballs/\nwork/packages/\nwork/raw_cache/\nwork/npm_latest/\nwork/npm_time/\nwork/wikidata_cache/\nwork/log_*\nwork/*.log\nrelease/\n')
    w(os.path.join(repo, 'REFRESH.md'), f"""# Rebuild and monthly refresh

Requirements: Python 3.10+, `git`, network access to github.com, gitlab.com, raw.githubusercontent.com, registry.npmjs.org, api.npmjs.org,
www.wikidata.org and dns.google. No API keys are used.

## Rebuild the current version from stored evidence

    sh scripts/run_all.sh

The bulky caches (`work/trees`, `work/tarballs`, `work/npm_latest`, `work/npm_time`, `work/raw_cache`) are not stored in the repository;
the scripts fetch them again. Repository contents may have moved on since {CHECK_DATE}, so a rebuild on a later day is a refresh, not a replay.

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
""")

    # ---- Kaggle
    kg = os.path.join(REL, 'kaggle')
    os.makedirs(kg)
    for f in DATA_FILES:
        shutil.copy(os.path.join(OUT, f), os.path.join(kg, f))
    shutil.copy(os.path.join(OUT, 'README.md'), os.path.join(kg, 'README.md'))
    fields = [{'name': d['column'], 'description': d['meaning'], 'type': 'integer' if d['type'] == 'integer' else 'number' if d['type'] in ('number', 'decimal', 'float') else 'string'} for d in dic]
    meta = {'title': TITLE, 'id': 'KAGGLE_USERNAME/design-systems-dataset', 'subtitle': f'{len(rows)} public design systems: licence, repository, releases, components',
            'description': open(os.path.join(OUT, 'README.md'), encoding='utf-8').read(),
            'licenses': [{'name': 'CC-BY-4.0'}], 'keywords': ['design', 'software', 'programming', 'web sites', 'internet'],
            'resources': [{'path': f'design_systems_{VERSION}_core.csv', 'description': f'Verified core tier ({len(core)} rows). Use this file for analysis.', 'schema': {'fields': fields}},
                          {'path': f'design_systems_{VERSION}.csv', 'description': f'All rows ({len(rows)}): core and catalogue.', 'schema': {'fields': fields}},
                          {'path': 'data_dictionary.csv', 'description': 'Every column: type, meaning, allowed values, source, method, coverage.'},
                          {'path': f'changelog_{PREVIOUS}_to_{VERSION}.csv', 'description': f'Every cell that differs from {PREVIOUS}.'},
                          {'path': f'changelog_v27_to_{VERSION}.csv', 'description': 'Every cell against the original input, with the source of the new value.'}]}
    assert len(meta['subtitle']) <= 80 and 6 <= len(meta['title']) <= 50
    w(os.path.join(kg, 'dataset-metadata.json'), json.dumps(meta, ensure_ascii=False, indent=2) + '\n')

    lines = []
    for root_, _, files_ in os.walk(repo):
        for fn in sorted(files_):
            full = os.path.join(root_, fn)
            if fn == 'SHA256SUMS':
                continue
            lines.append(f"{hashlib.sha256(open(full, 'rb').read()).hexdigest()}  {os.path.relpath(full, repo)}")
    w(os.path.join(repo, 'SHA256SUMS'), '\n'.join(sorted(lines, key=lambda l: l.split('  ')[1])) + '\n')
    zipdir(repo, os.path.join(REL, f'design-systems-dataset-{VERSION}.zip'))
    zipdir(kg, os.path.join(REL, f'design-systems-dataset-{VERSION}-kaggle.zip'))
    for f in sorted(os.listdir(REL)):
        p = os.path.join(REL, f)
        print(f, os.path.getsize(p) if os.path.isfile(p) else sum(len(x[2]) for x in os.walk(p)), 'bytes' if os.path.isfile(p) else 'files')
    print('frozen', VERSION, sha[:16])


if __name__ == '__main__':
    main()
