"""v33: write the audit table of component counts and check every revised list against the stored export names.

Output: out/component_count_audit.csv (one row per audited record) and work/component_audit_lists.json.
The checks below fail loudly when a counted name is not an export of the stated version, or a list has duplicates.
"""
import csv, json, os, re, tarfile
from common import *
from component_audit import REVISED, WITHDRAWN, KEPT

PREFIX = {'@wikimedia/codex': 'Cdx'}


def folders(pkg, ver, pat):
    fn = os.path.join(WORK, 'tarballs', pkg.replace('@', '').replace('/', '__') + '-' + ver + '.tgz')
    with tarfile.open(fn) as t:
        return sorted({m.group(1) for x in t.getnames() for m in [re.match(pat, x)] if m})


def main():
    A = load_json('auto_counts.json')['counts']
    v32 = {r['slug']: r for r in csv.DictReader(open(os.path.join(BASE, 'out_v32_frozen', 'design_systems_v32.csv'), encoding='utf-8'))}
    lists, out = {}, []
    for slug, (pkg, ver, names, unit, excl, amb) in REVISED.items():
        names = names.split()
        assert len(names) == len(set(names)), slug
        assert A[pkg]['version'] == ver, (slug, A[pkg]['version'])
        missing = [n for n in names if PREFIX.get(pkg, '') + n not in set(A[pkg]['export_names'])]
        assert not missing, (slug, missing)
        lists[slug] = {'package': pkg, 'version': ver, 'counted': names}
        out.append([slug, pkg, ver, unit, v32[slug]['component_count_package'] or '(none)', len(names), 'revised', ' '.join(names), excl,
                    f'export names stored in work/auto_counts.json for {pkg} {ver}', amb])
    for slug, why in WITHDRAWN.items():
        r = v32[slug]
        out.append([slug, r['npm_package'], r['npm_latest_version'], '', r['component_count_package'], '', 'withdrawn', '', '', 'component_count_note of the record', why])
    extra = {'auth0-styleguide-react-components': ('@auth0/styleguide-react-components', '1.0.4', r'^package/lib/([^/]+)/', {'SidebarItem', 'SidebarSubitem'}),
             'ray': ('@wework/ray-core', '1.16.9', r'^package/src/components/([^/]+)/', set()),
             'gov-uk-design-system': ('govuk-frontend', '6.6.0', r'^package/dist/govuk/components/([^/_][^/]*)/', set())}
    for slug, (unit, ev, amb) in KEPT.items():
        r = v32[slug]
        listed = ''
        if slug in extra:
            pkg, ver, pat, merged = extra[slug]
            f = [x for x in folders(pkg, ver, pat) if x not in merged]
            assert str(len(f)) == r['component_count_package'], (slug, len(f), r['component_count_package'])
            listed = ' '.join(f)
            lists[slug] = {'package': pkg, 'version': ver, 'counted': f}
        out.append([slug, r['npm_package'], r['npm_latest_version'], unit, r['component_count_package'] or '(none)', r['component_count_package'] or '(none)', 'kept', listed, '', ev, amb])
    save_json(lists, 'component_audit_lists.json')
    with open(os.path.join(OUT, 'component_count_audit.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['slug', 'package', 'version', 'counting_unit', 'value_v32', 'value_v33', 'decision', 'counted_items', 'merged_or_excluded', 'evidence', 'ambiguity_or_reason'])
        w.writerows(out)
    print(len(out), 'audited:', {d: sum(1 for x in out if x[6] == d) for d in ('revised', 'withdrawn', 'kept')})
    for x in out:
        print(f'  {x[0][:40]:40} {x[4]:>7} -> {str(x[5]):>7}  {x[6]}')


if __name__ == '__main__':
    main()
