"""v31, item 2: a changelog counts only if it is the changelog of the system itself.

Accepted (docs_changelog = yes):
  root          a changelog file in the root directory of the confirmed repository
  main_package  a changelog file directly inside the directory whose package.json "name" equals the row's npm_package
A file is a changelog file when its base name is CHANGELOG / CHANGES / HISTORY / RELEASE-NOTES / RELEASENOTES / RELEASES
(optional language or version qualifier) with a text extension (.md .mdx .markdown .txt .rst .yml) or none, AND its content
(read at the pinned commit) contains at least one version number x.y.z or at least three ISO dates. A root file that only
points elsewhere ("see GitHub releases") therefore does not qualify. Scripts (changelog.js, changelog.sh), icon,
CLI, MCP, Figma-plugin or other side-package changelogs do not qualify.

Not accepted (docs_changelog = not_found, changelog_scope = other): a changelog-like file elsewhere in the repository
(another package, the documentation app, a releases page). Its address is kept as changelog_other for inspection.
not_found means "not found at the accepted locations of the repository"; it does not mean the system has no changelog.
Rows without a confirmed readable repository stay not_checked.

Output: work/changelog_scope.json keyed by row key.
"""
import json, re, collections
from common import *

NAME = re.compile(r'^(CHANGELOG|CHANGES|HISTORY|RELEASE[-_ ]?NOTES|RELEASES)([._-](v?\d+|[a-z]{2}(-[A-Za-z]{2})?))*(\.(md|mdx|markdown|txt|rst|ya?ml))?$', re.I)
LOOSE = re.compile(r'(^|/)(CHANGELOG|CHANGES|HISTORY|RELEASE[-_ ]?NOTES|WHATS?-NEW)[^/]*$|(^|/)release[-_]?notes/[^/]+\.mdx?$', re.I)
SKIP = re.compile(r'(^|/)(node_modules|vendor|dist|build|__tests__|tests?|fixtures|\.github|e2e|__snapshots__)/', re.I)
VERSION_RE = re.compile(r'\b\d+\.\d+\.\d+\b')
DATE_RE = re.compile(r'\b20\d\d-\d\d-\d\d\b')
# Main package directory where the package.json name differs from the row's npm_package or the row has no npm_package.
# Each entry was confirmed by reading <dir>/package.json at the pinned commit on 2026-11-14.
MANUAL_MAIN = {
 'porsche-design-system/porsche-design-system': ('packages/components', '@porsche-design-system/components is the private source package from which components-js is built'),
 'radix-ui/themes': ('packages/radix-ui-themes', '@radix-ui/themes is the only published package of the repository'),
 'StackExchange/Stacks': ('packages/stacks-classic', '@stackoverflow/stacks, the CSS and pattern library of the system'),
 'agriculturegovau/agds-next': ('packages/react', '@ag.ds-next/react, the component package of the system'),
 'wonderflow-bv/wanda': ('packages/react-components', "@wonderflow/react-components, 'UI components from Wonderflow's Wanda design system'"),
}
# release notes kept outside the repository tree, read by hand on the date given; recorded as "other" (not a file at an accepted location)
RELEASE_PAGES = {'carbon-design-system/carbon': 'https://github.com/carbon-design-system/carbon/releases'}


def has_versions(repo, sha, path):
    st, txt = raw_fetch(repo, sha, path)
    return st == 200 and (bool(VERSION_RE.search(txt)) or len(set(DATE_RE.findall(txt))) >= 3)


def one(key, repo, sha, pkg):
    t = [p for p in (tree(repo) or []) if not SKIP.search(p)]
    files = [p for p in t if NAME.match(p.rsplit('/', 1)[-1])]
    rec = {'repo': repo, 'npm_package': pkg, 'main_package_dir': ''}
    for p in sorted((p for p in files if '/' not in p), key=lambda p: (len(p), p)):
        if has_versions(repo, sha, p):
            rec.update(status='yes', scope='root', url=blob_url(repo, sha, p))
            return rec
    if repo in MANUAL_MAIN:
        d, why = MANUAL_MAIN[repo]
        rec.update(main_package_dir=d, main_package_basis='manual: ' + why)
        for p in sorted((p for p in files if p.rsplit('/', 1)[0] == d), key=len):
            if has_versions(repo, sha, p):
                rec.update(status='yes', scope='main_package', url=blob_url(repo, sha, p))
                return rec
    elif pkg:
        tset = set(t)
        dirs = sorted({p.rsplit('/', 1)[0] for p in files if '/' in p and p.rsplit('/', 1)[0] + '/package.json' in tset})
        last = pkg.split('/')[-1].lower()
        dirs.sort(key=lambda d: (d.rsplit('/', 1)[-1].lower() != last, last not in d.lower(), d.count('/'), d))
        for d in dirs[:80]:
            st, txt = raw_fetch(repo, sha, d + '/package.json')
            try:
                name = json.loads(txt).get('name') if st == 200 else None
            except Exception:
                name = None
            if name == pkg:
                rec.update(main_package_dir=d, main_package_basis='package.json name equals npm_package')
                for p in sorted(p for p in files if p.rsplit('/', 1)[0] == d):
                    if has_versions(repo, sha, p):
                        rec.update(status='yes', scope='main_package', url=blob_url(repo, sha, p))
                        return rec
                break
    other = sorted((p for p in t if LOOSE.search(p)), key=lambda p: (p.count('/'), len(p)))
    if repo in RELEASE_PAGES:
        rec.update(status='not_found', scope='other', url='', other=RELEASE_PAGES[repo], other_kind='releases page of the repository, read 2026-11-14')
    elif other:
        rec.update(status='not_found', scope='other', url='', other=blob_url(repo, sha, other[0]), other_kind='changelog-like file outside the root and the main package')
    else:
        rec.update(status='not_found', scope='none', url='')
    return rec


def main():
    gh, facts = load_json('github.json'), repo_facts()
    rows = {(r['slug'] or ('row_' + r['url'])): r for r in read_v27()}
    res = {}
    for key, g in gh.items():
        repo = g['github_repo']
        if repo and facts.get(repo, {}).get('status') == 'ok':
            res[key] = one(key, repo, facts[repo]['head_sha'], rows[key]['npm_package'].strip())
        else:
            res[key] = {'status': 'not_checked', 'scope': 'not_checked', 'url': ''}
    save_json(res, 'changelog_scope.json')
    print(collections.Counter((v['status'], v['scope']) for v in res.values()))
    old = load_json('docs.json')
    for k, v in res.items():
        was = 'docs_changelog' in old.get(k, {})
        if was and v['status'] != 'yes':
            print('  yes ->', v['status'], k, '|', v['scope'], '|', v.get('other', '')[-70:])
        if not was and v['status'] == 'yes':
            print('  NEW yes', k, v['url'][-60:])
        if was and v['status'] == 'yes' and v['url'] != old[k]['docs_changelog']:
            print('  replaced', k, old[k]['docs_changelog'].split('/', 7)[-1][-45:], '->', v['scope'], v['url'].split('/', 7)[-1])


if __name__ == '__main__':
    main()
