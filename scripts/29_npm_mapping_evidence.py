"""v33: machine-checkable evidence for each npm package mapping, beside the AI-assisted review of the registry record.

For every row with an npm package:
  registry_repository   the repository field of the registry record of the version read
  registry_matches_repo yes if that field names the row's confirmed source repository
  manifest_path         path of a package.json in the confirmed repository (pinned commit) whose "name" equals the package
Evidence class (column npm_mapping_evidence):
  repository_manifest   a package.json with this name exists in the confirmed repository (strongest: the repository publishes the package)
  registry_repository   the registry record points to the confirmed repository, but no manifest with this name was found in the tree
  registry_record_only  neither could be shown (no confirmed repository, or the record names another or no repository); the mapping
                        then rests on the reading of the registry record alone (description, scope, publisher)
Output: work/npm_mapping_evidence.json keyed by row key.
"""
import json, os, re, collections
from concurrent.futures import ThreadPoolExecutor
from common import *


def norm_repo(u):
    m = re.search(r'github\.com[/:]([^/]+/[^/#?]+?)(?:\.git)?(?:[#?/].*)?$', u or '')
    if m:
        return m.group(1).lower()
    m = re.search(r'gitlab\.com[/:](.+?)(?:\.git)?$', u or '')
    return 'gitlab:' + m.group(1).lower() if m else ''


def one(args):
    key, pkg, repo, sha = args
    lp = os.path.join(WORK, 'npm_latest', pkg.replace('/', '__') + '.json')
    meta = json.load(open(lp)) if os.path.exists(lp) else {}
    r = meta.get('repository') or {}
    reg = (r.get('url', '') if isinstance(r, dict) else str(r))
    directory = r.get('directory', '') if isinstance(r, dict) else ''
    rec = {'package': pkg, 'version': meta.get('version', ''), 'registry_repository': reg, 'registry_directory': directory,
           'registry_matches_repo': 'yes' if repo and norm_repo(reg) == repo.lower() else 'no', 'manifest_path': ''}
    if repo and sha:
        t = [p for p in (tree(repo) or []) if p.endswith('package.json') and 'node_modules' not in p]
        last = pkg.split('/')[-1].lower()
        cands = ([directory.strip('/') + '/package.json'] if directory else []) + ['package.json']
        cands += sorted((p for p in t if p not in cands), key=lambda p: (last not in p.lower(), p.count('/'), len(p)))
        for p in [c for c in cands if c in t][:60]:
            st, txt = raw_fetch(repo, sha, p)
            try:
                if st == 200 and json.loads(txt).get('name') == pkg:
                    rec['manifest_path'] = p
                    rec['manifest_url'] = blob_url(repo, sha, p)
                    break
            except Exception:
                pass
    rec['evidence'] = 'repository_manifest' if rec['manifest_path'] else 'registry_repository' if rec['registry_matches_repo'] == 'yes' else 'registry_record_only'
    return key, rec


def main():
    gh, facts = load_json('github.json'), repo_facts()
    todo = []
    for r in read_v27():
        key, pkg = r['slug'] or ('row_' + r['url']), r['npm_package'].strip()
        if pkg:
            repo = gh[key]['github_repo']
            todo.append((key, pkg, repo, facts.get(repo, {}).get('head_sha', '') if repo else ''))
    with ThreadPoolExecutor(8) as ex:
        res = dict(ex.map(one, todo))
    save_json(res, 'npm_mapping_evidence.json')
    print(len(res), collections.Counter(v['evidence'] for v in res.values()))
    for k in ('gov-uk-design-system', 'carbon-design-system'):
        print(k, res[k])
    print('record only:', sorted(v['package'] for v in res.values() if v['evidence'] == 'registry_record_only'))


if __name__ == '__main__':
    main()
