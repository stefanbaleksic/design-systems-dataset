"""Collect verifiable facts about every GitHub repository named in the dataset.

For each owner/repo (confirmed primaries and unverified candidates alike):
  * default branch and HEAD commit via `git ls-remote --symref` (anonymous)
  * full file tree via a blobless, depth-1, no-checkout clone + `git ls-tree`
  * HEAD commit date

No GitHub API and no credentials are used. Output:
  work/repo_facts.json           one record per repository
  work/trees/<owner>__<repo>.txt file listing of the default branch

Usage: python3 scripts/01_repo_facts.py
"""
import csv, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, 'frozen', 'design_systems_dataset_v27.csv')
WORK = os.path.join(BASE, 'work')
TREES = os.path.join(WORK, 'trees')
CLONES = os.path.join(WORK, 'clones')
OUT = os.path.join(WORK, 'repo_facts.json')
ENV = dict(os.environ, GIT_TERMINAL_PROMPT='0')
CHECK_DATE = '2026-11-14'


def run(cmd, timeout=180, cwd=None):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd, env=ENV)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, '', 'timeout'


def facts(repo):
    rec = {'repo': repo, 'check_date': CHECK_DATE}
    if repo.startswith('gitlab:'):
        url = 'https://gitlab.com/' + repo[7:] + '.git'
    elif not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo):
        rec['status'] = 'not_a_repo_path'
        return rec
    else:
        url = f'https://github.com/{repo}.git'
    rc, out, err = run(['git', 'ls-remote', '--symref', url, 'HEAD'], timeout=60)
    if rc != 0 or 'ref: ' not in out:
        rec['status'] = 'not_readable'
        rec['error'] = (err or out).strip()[:200]
        return rec
    m = re.search(r'ref: refs/heads/(\S+)\s+HEAD', out)
    rec['default_branch'] = m.group(1)
    rec['head_sha'] = out.strip().split('\n')[-1].split('\t')[0]
    safe = repo.replace(':', '__').replace('/', '__')
    dst = os.path.join(CLONES, safe)
    tree_file = os.path.join(TREES, safe + '.txt')
    if not os.path.exists(tree_file):
        if os.path.exists(dst):
            subprocess.run(['rm', '-rf', dst])
        rc, out, err = run(['git', 'clone', '--filter=blob:none', '--no-checkout', '--depth', '1', url, dst], timeout=300)
        if rc != 0:
            rec['status'] = 'clone_failed'
            rec['error'] = err.strip()[-200:]
            return rec
        rc, out, err = run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'], cwd=dst, timeout=120)
        if rc != 0:
            rec['status'] = 'tree_failed'
            rec['error'] = err.strip()[-200:]
            return rec
        with open(tree_file, 'w', encoding='utf-8') as f:
            f.write(out)
        rc, out2, _ = run(['git', 'log', '-1', '--format=%cI'], cwd=dst)
        with open(tree_file + '.date', 'w') as f:
            f.write(out2.strip())
        subprocess.run(['rm', '-rf', dst])
    rec['n_files'] = sum(1 for _ in open(tree_file, encoding='utf-8'))
    rec['head_commit_date'] = open(tree_file + '.date').read().strip()[:10] if os.path.exists(tree_file + '.date') else ''
    rec['status'] = 'ok'
    return rec


def main():
    os.makedirs(TREES, exist_ok=True)
    os.makedirs(CLONES, exist_ok=True)
    rows = list(csv.DictReader(open(SRC, encoding='utf-8')))
    repos = set()
    for r in rows:
        if r['github_primary'].strip():
            repos.add(r['github_primary'].strip())
        for c in r['github_links_found'].split(','):
            if c.strip():
                repos.add(c.strip())
    # repositories discovered later (npm `repository` pointers, GitLab) are kept in work/extra_repos.txt
    extra_file = os.path.join(WORK, 'extra_repos.txt')
    known_extra = set(open(extra_file).read().split()) if os.path.exists(extra_file) else set()
    known_extra.update(sys.argv[1:])
    open(extra_file, 'w').write('\n'.join(sorted(known_extra)) + '\n')
    repos.update(known_extra)
    repos = sorted(repos)
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(facts, repos))
    json.dump({r['repo']: r for r in res}, open(OUT, 'w'), indent=1)
    from collections import Counter
    print(len(res), Counter(r['status'] for r in res))
    for r in res:
        if r['status'] != 'ok':
            print(' ', r['repo'], r['status'], r.get('error', '')[:100])


if __name__ == '__main__':
    main()
