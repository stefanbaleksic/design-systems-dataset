"""v31, item 3: compare every independent licence statement of a row and flag disagreement.

Sources compared (each read on the collection date):
  npm       the "license" field of the latest version in the npm registry, when it is an SPDX identifier
  repo      the licence file in the root of the confirmed repository, classified from its text (scripts/02_licenses.py)
  tarball   the licence file shipped in the published npm tarball, classified the same way (only where the tarball is cached)

license_conflict
  yes          at least two sources give different identifiers (after removing -only / -or-later suffixes)
  no           at least two sources were available and all agree
  not_checked  fewer than two sources could be read, so nothing could be compared
A conflict is a fact about the published metadata, not a legal opinion; which licence applies was not determined.

Output: work/license_conflicts.json keyed by row key.
"""
import json, os, re, tarfile, collections, importlib
from common import *

L2 = importlib.import_module('02_licenses')


def norm(x):
    return re.sub(r'-(only|or-later)$|\+$', '', x.strip())


def tarball_file_license(pkg):
    meta_p = os.path.join(WORK, 'npm_latest', pkg.replace('/', '__') + '.json')
    if not os.path.exists(meta_p):
        return '', ''
    meta = json.load(open(meta_p))
    fn = os.path.join(WORK, 'tarballs', pkg.replace('@', '').replace('/', '__') + '-' + meta['version'] + '.tgz')
    if not os.path.exists(fn):
        return '', ''
    try:
        with tarfile.open(fn) as tf:
            for m in tf.getmembers():
                parts = m.name.split('/')
                if len(parts) == 2 and L2.LICENSE_FILE_RE.match(parts[1]):
                    spdx, _ = L2.classify(tf.extractfile(m).read(60000).decode('utf-8', 'ignore'))
                    if spdx:
                        return spdx, f"{(meta.get('dist') or {}).get('tarball', '')}#{m.name}"
    except Exception:
        pass
    return '', ''


def main():
    LIC, gh, facts = load_json('licenses.json'), load_json('github.json'), repo_facts()
    rows = {(r['slug'] or ('row_' + r['url'])): r for r in read_v27()}
    out = {}
    for key, L in LIC.items():
        pkg = rows[key]['npm_package'].strip()
        src = []
        npm_l = L.get('npm_declared', '')
        if npm_l and L2.SPDX_OK.match(npm_l):
            src.append(('npm', norm(npm_l), f'https://registry.npmjs.org/{pkg}/latest'))
        if L.get('repo_file_license'):
            repo = gh[key]['github_repo']
            src.append(('repo', norm(L['repo_file_license']), blob_url(repo, facts[repo]['head_sha'], L['repo_license_file'])))
        if pkg:
            t, turl = tarball_file_license(pkg)
            if t:
                src.append(('tarball', norm(t), turl))
        vals = {v for _, v, _ in src}
        if len(src) < 2:
            out[key] = {'conflict': 'not_checked', 'detail': '', 'sources': [s[0] for s in src]}
        elif len(vals) == 1:
            out[key] = {'conflict': 'no', 'detail': '', 'sources': [s[0] for s in src]}
        else:
            detail = ' vs '.join(f'{v} ({name}: {url})' for name, v, url in src)
            out[key] = {'conflict': 'yes', 'detail': detail, 'sources': [s[0] for s in src], 'values': sorted(vals)}
    save_json(out, 'license_conflicts.json')
    print(collections.Counter(v['conflict'] for v in out.values()))
    print('pairs compared:', collections.Counter('+'.join(v['sources']) for v in out.values() if v['conflict'] != 'not_checked'))
    for k, v in out.items():
        if v['conflict'] == 'yes':
            print('  CONFLICT', k, '|', v['detail'][:230])


if __name__ == '__main__':
    main()
