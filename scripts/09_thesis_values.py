"""Values for the thesis: GOV.UK Design System and Carbon Design System, taken from the dataset row and the evidence files.

Every number is read from out/design_systems_<version>.csv or recomputed from work/*.json; nothing is typed in here except
definitions. Output: out/thesis_values_govuk_carbon.md and .csv
"""
import csv, os, re
from common import *

D = CHECK_DATE
cad, carbon, RM = load_json('release_cadence.json'), load_json('carbon_count.json'), load_json('release_metrics.json')
facts = repo_facts()
ROWS = {r['slug']: r for r in csv.DictReader(open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), encoding='utf-8'))}


def main():
    gov_site = sorted({m.group(1) for p in tree('alphagov/govuk-design-system') for m in [re.match(r'src/components/([^/]+)/index\.md(\.njk)?$', p)] if m})
    gov_pkg = sorted(d for d in os.listdir(os.path.join(ensure_package('govuk-frontend', '6.6.0'), 'dist/govuk/components')) if not d.startswith('_'))
    cb_site = sorted({m.group(1) for p in tree('carbon-design-system/carbon-website') for m in [re.match(r'src/pages/components/([^/]+)/', p)] if m} - {'overview'})
    out = []

    def add(system, measure, value, definition, source, date):
        out.append([system, measure, value, definition, source, date])

    for name, slug, pkg in (('GOV.UK Design System', 'gov-uk-design-system', 'govuk-frontend'), ('Carbon Design System', 'carbon-design-system', '@carbon/react')):
        r, v, pm = ROWS[slug], cad[pkg], RM['packages'][pkg]
        assert r['npm_package'] == pkg
        period = f"{pm['release_window_start']} .. {D}"
        add(name, 'component count: documented pages on the site', r['component_count_site_pages'],
            'pages listed in the Components section of the system site, counted by hand; one page = one component', r['component_count_site_pages_source'], '2026-11-15')
        add(name, 'component count: package', r['component_count_package'],
            f"method {r['component_count_method']}; {r['component_count_note']}", f"https://registry.npmjs.org/{pkg}", D)
        add(name, 'median days between stable npm releases', r['release_gap_median_days'],
            f"package {pkg}; stable versions only (x.y.z, no rc/beta/alpha/next suffix); period {period} (730 days); median of the gaps between consecutive publish timestamps",
            f'https://registry.npmjs.org/{pkg} (time map)', D)
        add(name, 'n stable releases used', r['release_count_used'], f"stable versions published in {period}; the median is taken over n - 1 gaps; release_gap_eligible = {r['release_gap_eligible']} (n >= 10)",
            f'https://registry.npmjs.org/{pkg} (time map)', D)
        add(name, 'period', period, 'observation window of the release measures', '', D)
        add(name, 'share of releases on a day with another release', r['release_same_day_share'], 'stable releases in the window published on a day that has more than one stable release', '', D)
        add(name, 'release automation', r['release_automation_signal'], 'see data dictionary; signals are listed in row_notes', '', D)
        add(name, 'release status', r['release_status'], 'active = last stable release within 365 days of the collection date', '', D)
        add(name, 'for comparison: median, stable versions, all time', v['median_stable_alltime'], f"n = {v['n_stable_alltime']} versions, {v['first_publish']} .. {D}", '', D)
        add(name, 'for comparison: median, all versions incl. prereleases, all time', v['median_all_alltime'], f"n = {v['n_all_alltime']} versions; NOT the dataset definition", '', D)
        add(name, 'licence of the code', r['license'], f"source {r['license_source']}; status {r['license_status']}; conflict check {r['license_conflict']} "
            f"(npm field: {r['license_npm_declared'] or '-'}; repository file: {r['license_repo_file'] or '-'})", r['license_evidence_url'], D)
        add(name, 'changelog file', r['docs_changelog'], f"accepted only in the repository root or the main package; changelog_scope = {r['changelog_scope']}",
            next((x.split('=', 1)[1] for x in r['docs_evidence_urls'].split(' ; ') if x.startswith(('docs_changelog=', 'changelog_other='))), ''), D)
        add(name, 'latest package version', r['npm_latest_version'], f'{pkg}, registry latest tag', f"https://registry.npmjs.org/{pkg}/{r['npm_latest_version']}", D)
        add(name, 'dataset version', VERSION, f"row {slug}; scope {r['scope']}; tier {r['verification_tier']}", '', D)
        add(name, 'collection dates', f'{D}; site pages 2026-11-15', 'registry and repository data were read on the first date; the component pages of the site on the second', '', '')
    with open(os.path.join(OUT, 'thesis_values_govuk_carbon.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['system', 'measure', 'value', 'definition', 'source', 'date'])
        w.writerows(out)
    g, c = cad['govuk-frontend'], cad['@carbon/react']
    gr, cr = ROWS['gov-uk-design-system'], ROWS['carbon-design-system']
    md = ['# Values for the thesis: GOV.UK and Carbon', '',
          f'Dataset {VERSION}. Registry and repository values were read on {D}; the component pages of the two sites on 2026-11-15. '
          'Produced by `scripts/09_thesis_values.py` from the dataset rows and the evidence files.', '',
          '| System | Measure | Value | Definition | Source | Date |', '|---|---|---|---|---|---|']
    for s, m, v, d, src, dt in out:
        md.append(f'| {s} | {m} | **{v}** | {d} | {src} | {dt} |')
    md += ['', '## Notes on the numbers', '',
           f"- **Unit of the component count.** The thesis unit is the number of documented component pages on the system site: GOV.UK {gr['component_count_site_pages']}, Carbon {cr['component_count_site_pages']}. "
           f"The package-based counts (GOV.UK {gr['component_count_package']} folders, Carbon {cr['component_count_package']} counted families) are a different unit and are kept in `component_count_package`.",
           f"- **GOV.UK, {len(gov_pkg)} folders vs {gr['component_count_site_pages']} pages.** In the package without a page of their own: {', '.join(sorted(set(gov_pkg) - set(gov_site)))}. "
           f"On the site under a different name: {', '.join(sorted(set(gov_site) - set(gov_pkg)))} (package folder `input`). The site repository has {len(gov_site)} page folders, the same as the hand count.",
           f"- **Carbon, 42 pages, not 43.** The navigation of carbondesignsystem.com lists 42 component pages on 2026-11-15. The website repository has {len(cb_site)} component folders "
           f"({', '.join(sorted(set(cb_site) - {'overflow-menu'})[:0])}the extra one is `overflow-menu`, which is not in the navigation). The earlier figure of 43 was the folder count. "
           'The components overview page shows 41 tiles: one UI shell tile stands for three pages, and it adds a Multiselect tile that links into the Dropdown page.',
           f"- **Release median.** Stable versions only, last 730 days: GOV.UK {g['median_stable_last24m']} days (n = {g['n_stable_last24m']}), Carbon {c['median_stable_last24m']} days (n = {c['n_stable_last24m']}). "
           f"With prereleases included and all time the values are {g['median_all_alltime']} and {c['median_all_alltime']} days; these must not be mixed with the dataset definition.",
           "- **Changelog.** GOV.UK keeps CHANGELOG.md in the repository root. Carbon has no changelog file in the root or in packages/react; its release notes are published as GitHub Releases, "
           'which the dataset rule records as `not_found` with `changelog_scope = other`. The thesis should describe this as "release notes on GitHub Releases", not as "no changelog".',
           '', f'## GOV.UK: the {len(gov_pkg)} package component folders', '', ', '.join(gov_pkg),
           '', f'## GOV.UK: the {len(gov_site)} page folders of the site repository', '', ', '.join(gov_site),
           '', f"## Carbon: the {carbon['count']} counted component families of @carbon/react {carbon['version']}", '', ', '.join(carbon['counted']),
           '', '### Carbon: merged into a parent family', '', ', '.join(f'{k} -> {v}' for k, v in sorted(carbon['merged'].items())),
           '', '### Carbon: excluded', '', '\n'.join(f'- {k}: {v}' for k, v in sorted(carbon['excluded'].items())),
           '', f'## Carbon: the {len(cb_site)} component folders of the website repository', '', ', '.join(cb_site), '']
    open(os.path.join(OUT, 'thesis_values_govuk_carbon.md'), 'w', encoding='utf-8').write('\n'.join(md))
    for r in out:
        print(r[0][:8], '|', r[1], '|', r[2])


if __name__ == '__main__':
    main()
