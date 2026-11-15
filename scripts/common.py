"""Shared helpers for the build scripts."""
import csv, json, os, re, urllib.request, urllib.error, hashlib

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V27 = os.path.join(BASE, 'frozen', 'design_systems_dataset_v27.csv')
WORK = os.path.join(BASE, 'work')
OUT = os.path.join(BASE, 'out')
TREES = os.path.join(WORK, 'trees')
RAW_CACHE = os.path.join(WORK, 'raw_cache')
CHECK_DATE = '2026-11-14'
UA = {'User-Agent': 'design-systems-dataset/28 (research; contact via repository)'}


VERSION = 'v33'
PREVIOUS = 'v32'
_GENERIC = {'design', 'system', 'systems', 'designsystem', 'style', 'guide', 'styleguide', 'guidelines', 'pattern', 'patterns', 'library',
            'components', 'component', 'digital', 'brand', 'docs', 'github', 'framework', 'frontend', 'react', 'service', 'manual',
            'government', 'city', 'state', 'public', 'open', 'source', 'core', 'toolkit', 'bank', 'group', 'team', 'labs', 'design-system'}


def read_frozen_v27():
    return list(csv.DictReader(open(V27, encoding='utf-8')))


def read_v27():
    """Base rows for the build: the frozen v27 rows, the rows added in v29, and the v29 enrichments.

    Rows added in v29 use the v27 column layout with empty cells, so every later script treats them alike.
    Enrichments (applied only where the v27 cell is empty or to extend a candidate list):
      work/npm_discovered.json   npm package found for a row that had none (scripts/14_discover_npm.py)
      work/homepage_scan.json    repository links found on the homepage, appended to the candidate list
    """
    import re
    from additions_v29 import ADDITIONS
    from additions_v30 import ADDITIONS_V30
    rows = read_frozen_v27()
    cols = list(rows[0].keys())
    for r in rows:
        r['_origin'] = 'v27'
    batches = [(a, 'bank_search 2026-11-14', 'v29_added') for a in ADDITIONS] + [(a, 'automotive_search 2026-11-14', 'v30_added') for a in ADDITIONS_V30]
    for (org, name, url, pkg, repo, industry), source_page, origin in batches:
        r = {c: '' for c in cols}
        slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
        r.update(organisation=org, design_system=name, url=url, npm_package=pkg, github_primary=repo, slug=slug,
                 source_page=source_page, retrieved=CHECK_DATE, in_scope='yes', last_checked=CHECK_DATE,
                 category_heuristic='bank_or_financial' if origin == 'v29_added' else 'automotive_company',
                 figma_community_status='nije proveravano', _origin=origin, _industry=industry)
        rows.append(r)
    slugs = [r['slug'] for r in rows]
    assert len(set(slugs)) == len(slugs), [s for s in slugs if slugs.count(s) > 1]
    disc = os.path.join(WORK, 'npm_discovered.json')
    if os.path.exists(disc):
        d = json.load(open(disc, encoding='utf-8'))
        for r in rows:
            k = r['slug'] or ('row_' + r['url'])
            if not r['npm_package'] and k in d and d[k].get('accepted'):
                r['npm_package'] = d[k]['package']
                r['_npm_basis'] = d[k]['basis']
    from npm_mapping_review import CORRECTED, REJECTED, INHERITED_REVIEWED
    for r in rows:
        r['_npm_review'] = 'manual_ok' if (r.get('_npm_basis') or INHERITED_REVIEWED) and r['npm_package'].strip() else ('unverified' if r['npm_package'].strip() else '')
        if r['slug'] in CORRECTED:
            r['_npm_replaced'], r['npm_package'], r['_npm_review'] = r['npm_package'], CORRECTED[r['slug']][0], 'manual_corrected'
        elif r['slug'] in REJECTED:
            r['_npm_replaced'], r['npm_package'], r['_npm_review'] = r['npm_package'], '', 'manual_rejected'
    scan = os.path.join(WORK, 'homepage_scan.json')
    if os.path.exists(scan):
        sc = json.load(open(scan, encoding='utf-8'))
        for r in rows:
            k = r['slug'] or ('row_' + r['url'])
            v = sc.get(k, {})
            have = [x.strip() for x in r['github_links_found'].split(',') if x.strip()]
            # a link found on the homepage becomes a candidate only if its owner or name shares a distinctive
            # word with the organisation, the system name or the host; unrelated links (frameworks, polyfills) are ignored
            words = re.findall(r'[a-z0-9]+', (r['design_system'] + ' ' + r['organisation']).lower())
            host = re.sub(r'^www\.', '', re.sub(r'^https?://', '', r['url']).split('/')[0].lower())
            words += host.split('.')[:-1]
            toks = {w for w in words if len(w) >= 4 and w not in _GENERIC}
            for c in v.get('github_links', []):
                flat = re.sub(r'[^a-z0-9]', '', c.lower())
                if any(t in flat for t in toks) and c.lower() not in [h.lower() for h in have]:
                    have.append(c)
            r['github_links_found'] = ','.join(have)
    return rows


def repo_facts():
    return json.load(open(os.path.join(WORK, 'repo_facts.json')))


def tree(repo):
    p = os.path.join(TREES, repo.replace(':', '__').replace('/', '__') + '.txt')
    if not os.path.exists(p):
        return None
    return [l.rstrip('\n') for l in open(p, encoding='utf-8')]


def http_get(url, timeout=30, max_bytes=400000):
    """Return (status, text). status 0 means a network-level error."""
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(max_bytes).decode('utf-8', 'ignore')
    except urllib.error.HTTPError as e:
        return e.code, ''
    except Exception as e:
        return 0, 'ERR ' + type(e).__name__ + ': ' + str(e)[:150]


def repo_web(repo):
    """Web URL of a repository id: 'owner/repo' (GitHub) or 'gitlab:group/.../project' (GitLab)."""
    if repo.startswith('gitlab:'):
        return 'https://gitlab.com/' + repo[7:]
    return 'https://github.com/' + repo


def raw_url(repo, sha, path):
    if repo.startswith('gitlab:'):
        return f'{repo_web(repo)}/-/raw/{sha}/{path}'
    return f'https://raw.githubusercontent.com/{repo}/{sha}/{path}'


def blob_url(repo, sha, path):
    """Human-facing permalink for the same file (pinned to the commit that was read)."""
    path = urllib.parse.quote(path, safe='/')  # brackets, parentheses and spaces would break the link
    if repo.startswith('gitlab:'):
        return f'{repo_web(repo)}/-/blob/{sha}/{path}'
    return f'https://github.com/{repo}/blob/{sha}/{path}'


def tree_url(repo, sha, path):
    path = urllib.parse.quote(path, safe='/')  # brackets, parentheses and spaces would break the link
    if repo.startswith('gitlab:'):
        return f'{repo_web(repo)}/-/tree/{sha}/{path}'
    return f'https://github.com/{repo}/tree/{sha}/{path}'


def raw_fetch(repo, sha, path, max_bytes=400000):
    """Fetch a file from raw.githubusercontent.com pinned to a commit, with an on-disk cache."""
    key = hashlib.sha1(f'{repo}@{sha}:{path}'.encode()).hexdigest()
    cp = os.path.join(RAW_CACHE, key)
    os.makedirs(RAW_CACHE, exist_ok=True)
    if os.path.exists(cp):
        return 200, open(cp, encoding='utf-8').read()
    st, txt = http_get(raw_url(repo, sha, urllib.request.quote(path)), max_bytes=max_bytes)
    if st == 200:
        open(cp, 'w', encoding='utf-8').write(txt)
    return st, txt


def save_json(obj, name):
    json.dump(obj, open(os.path.join(WORK, name), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def load_json(name):
    return json.load(open(os.path.join(WORK, name), encoding='utf-8'))


def ensure_package(name, version):
    """Return the unpacked directory of an npm package version, downloading the tarball from the registry if it is not cached."""
    import tarfile, io
    safe = name.replace('@', '').replace('/', '__') + '-' + version
    d = os.path.join(WORK, 'packages', safe)
    if not os.path.isdir(os.path.join(d, 'package')):
        os.makedirs(d, exist_ok=True)
        base = name.split('/')[-1]
        url = f'https://registry.npmjs.org/{name}/-/{base}-{version}.tgz'
        req = urllib.request.Request(url, headers=UA)
        data = urllib.request.urlopen(req, timeout=120).read()
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as t:
            t.extractall(d, filter='data')
    return os.path.join(d, 'package')
