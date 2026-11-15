"""Section D: confirm or reject every GitHub repository candidate attached to a row.

Candidates = v27 `github_primary` plus every entry of v27 `github_links_found`
(the latter were harvested from homepage HTML, including footers and third-party embeds).

A candidate is CONFIRMED as the system's source repository only with at least one verifiable link:
  url_is_repo            the row's URL is the repository itself
  pages_host             the row's URL is <owner>.github.io and the path starts with the repo name (or repo is <owner>.github.io)
  npm_repository_field   the `repository` field of the row's npm package (registry, latest) points to this repo
  readme_links_homepage  the repository README or root package.json (read at the pinned HEAD commit) contains the row's homepage host
  homepage_links_repo_and_name_match   the homepage HTML links to the repo (v27 scan) AND the repo name contains a
                                       distinctive token of the system name or homepage host
  readme_names_system_and_name_match   the repo name contains such a token AND the README names the system

Everything else is REJECTED with a reason:
  not_a_repository_path        e.g. orgs/x, users/x, user-attachments/assets, gist ids
  not_readable_anonymously     git ls-remote fails without credentials (private, renamed or deleted)
  no_reference_to_system       readable, but none of the four links above holds
  related_repo_same_owner      readable and same owner as the confirmed repo, but a different repository (starter kit, docs site, fonts ...)

If several candidates are confirmed, the v27 primary wins, then npm_repository_field, then the others;
the remaining confirmed ones are listed as related_repo_same_owner or additional_confirmed.

Output: work/github.json keyed by slug.
"""
import json, os, re, collections, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from common import *
from npm_mapping_review import REPO_REJECTED, REPO_CONFIRMED

GENERIC_HOSTS = {'github.com', 'www.github.com', 'npmjs.com', 'www.npmjs.com', 'gitlab.com'}
NDIR = os.path.join(WORK, 'npm_latest')


def npm_latest(pkg):
    os.makedirs(NDIR, exist_ok=True)
    cp = os.path.join(NDIR, pkg.replace('/', '__') + '.json')
    if os.path.exists(cp):
        return json.load(open(cp))
    st, txt = http_get('https://registry.npmjs.org/' + urllib.parse.quote(pkg, safe='@') + '/latest', max_bytes=5_000_000)
    d = json.loads(txt) if st == 200 else {'_error': st}
    json.dump(d, open(cp, 'w'))
    return d


def npm_repo(pkg):
    d = npm_latest(pkg)
    rep = d.get('repository')
    url = rep.get('url', '') if isinstance(rep, dict) else (rep or '')
    m = re.search(r'gitlab\.com[/:]([A-Za-z0-9_./-]+?)(?:\.git)?$', url)
    if m:
        return 'gitlab:' + m.group(1)
    m = re.search(r'github\.com[/:]([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:[/#].*)?$', url)
    return (m.group(1) + '/' + m.group(2)) if m else ''


def host_of(url):
    h = urllib.parse.urlparse(url if '://' in url else 'https://' + url).netloc.lower()
    return h[4:] if h.startswith('www.') else h


GENERIC_TOKENS = {'design', 'system', 'systems', 'designsystem', 'style', 'guide', 'styleguide', 'guidelines', 'pattern', 'patterns',
                  'library', 'components', 'component', 'digital', 'brand', 'docs', 'github', 'framework', 'frontend', 'react',
                  'service', 'manual', 'government', 'city', 'state', 'public', 'open', 'source', 'core', 'kit', 'toolkit', 'web', 'www'}


def name_tokens(system_name, host):
    """Distinctive tokens (>= 4 chars, not generic) from the system name and the homepage host labels."""
    words = re.findall(r'[a-z0-9]+', (system_name or '').lower())
    labels = [l for l in host.split('.')[:-1]] if host and host not in GENERIC_HOSTS else []
    toks = {w for w in words + labels if len(w) >= 4 and w not in GENERIC_TOKENS}
    return toks


def readme_and_pkg(repo, facts):
    f = facts[repo]
    t = tree(repo) or []
    texts = []
    for p in t:
        if '/' not in p and (re.match(r'readme(\.[a-z]+)?$', p, re.I) or p == 'package.json'):
            st, txt = raw_fetch(repo, f['head_sha'], p)
            if st == 200:
                texts.append((p, txt))
    return texts


def main():
    rows = read_v27()
    facts = repo_facts()
    pkgs = sorted({r['npm_package'].strip() for r in rows if r['npm_package'].strip()})
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(npm_latest, pkgs))
    out = {}
    for r in rows:
        slug = r['slug'] or ('row_' + r['url'])
        primary = r['github_primary'].strip()
        cands = []
        for c in [primary] + [x.strip() for x in r['github_links_found'].split(',')]:
            c = re.sub(r'^https://gitlab\.com/', 'gitlab:', c)
            if c and c not in cands:
                cands.append(c)
        pkg = r['npm_package'].strip()
        nrepo = npm_repo(pkg) if pkg else ''
        if nrepo and nrepo.lower() not in [c.lower() for c in cands]:
            cands.append(nrepo)  # authoritative pointer published by the package itself
        url = r['url'].strip()
        host = host_of(url) if url else ''
        confirmed, rejected = [], []
        for c in cands:
            f = facts.get(c)
            if f is None and (c.startswith('gitlab:') or re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', c)):
                f = {'status': 'not_collected'}
            if c.startswith('gitlab:'):
                if f['status'] != 'ok':
                    rejected.append((c, 'not_readable_anonymously' if f['status'] != 'not_collected' else 'not_collected'))
                    continue
                basis = []
                if repo_web(c).lower() in url.lower():
                    basis.append('url_is_repo')
                if nrepo and nrepo.lower() == c.lower():
                    basis.append('npm_repository_field')
                if basis:
                    confirmed.append((c, basis))
                else:
                    rejected.append((c, 'no_reference_to_system'))
                continue
            if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', c) or c.split('/')[0] in ('orgs', 'users', 'repos', 'user-attachments', 'en') \
                    or re.fullmatch(r'[0-9a-f]{20,}', c.split('/')[-1]):
                rejected.append((c, 'not_a_repository_path'))
                continue
            if f['status'] != 'ok':
                rejected.append((c, 'not_readable_anonymously' if f['status'] != 'not_collected' else 'not_collected'))
                continue
            owner, name = c.split('/')
            basis = []
            if re.search(r'github\.com/' + re.escape(c) + r'(/|$|#)', url, re.I):
                basis.append('url_is_repo')
            if host == owner.lower() + '.github.io':
                path = urllib.parse.urlparse(url).path.strip('/').split('/')[0].lower()
                if path == name.lower() or name.lower() == host:
                    basis.append('pages_host')
            if nrepo and nrepo.lower() == c.lower():
                basis.append('npm_repository_field')
            if host and host not in GENERIC_HOSTS and not host.endswith('.github.io'):
                for p, txt in readme_and_pkg(c, facts):
                    if host in txt.lower():
                        basis.append('readme_links_homepage')
                        break
            if not basis:
                toks = name_tokens(r['design_system'], host)
                nm = re.sub(r'[^a-z0-9]', '', name.lower())
                if any(tk in nm for tk in toks):
                    if c.lower() in [x.strip().lower() for x in r['github_links_found'].split(',')]:
                        basis.append('homepage_links_repo_and_name_match')
                    else:
                        sysname = re.sub(r'[^a-z0-9]+', ' ', r['design_system'].lower()).strip()
                        for p, txt in readme_and_pkg(c, facts):
                            if p != 'package.json' and len(sysname) >= 4 and sysname in re.sub(r'[^a-z0-9]+', ' ', txt[:6000].lower()):
                                basis.append('readme_names_system_and_name_match')
                                break
            if basis:
                confirmed.append((c, basis))
            else:
                rejected.append((c, 'no_reference_to_system'))
        if slug in REPO_CONFIRMED and facts.get(REPO_CONFIRMED[slug][0], {}).get('status') == 'ok' and not any(c == REPO_CONFIRMED[slug][0] for c, _ in confirmed):
            confirmed.append((REPO_CONFIRMED[slug][0], ['manual_review']))
        # candidates rejected after manual review (scripts/npm_mapping_review.py): repositories of another organisation's implementation
        for c, b in list(confirmed):
            why = REPO_REJECTED.get(slug, {}).get(c.lower()) or REPO_REJECTED.get(slug, {}).get('*')
            if why:
                confirmed.remove((c, b))
                rejected.append((c, 'manual_review_' + why))
        chosen = None
        if confirmed:
            def rank(item):
                c, b = item
                return ('npm_repository_field' not in b, c.lower() != primary.lower(), cands.index(c) if c in cands else len(cands))
            confirmed.sort(key=rank)
            chosen = confirmed[0]
            for c, b in confirmed[1:]:
                rejected.append((c, 'related_repo_same_owner' if c.split('/')[0].lower() == chosen[0].split('/')[0].lower() else 'third_party_or_superseded_repo'))
            # same-owner leftovers get the more specific reason
            rejected = [(c, 'related_repo_same_owner' if why == 'no_reference_to_system' and c.split('/')[0].lower() == chosen[0].split('/')[0].lower() else why) for c, why in rejected]
        out[slug] = {'v27_primary': primary, 'v27_links_found': r['github_links_found'], 'npm_repository': nrepo,
                     'github_repo': chosen[0] if chosen else '', 'github_repo_basis': '+'.join(chosen[1]) if chosen else '',
                     'rejected': rejected,
                     'head_sha': facts[chosen[0]]['head_sha'] if chosen else '',
                     'head_commit_date': facts[chosen[0]].get('head_commit_date', '') if chosen else ''}
    save_json(out, 'github.json')
    c = collections.Counter()
    for s, v in out.items():
        c['rows_with_confirmed_repo'] += bool(v['github_repo'])
        c['rows_v27_primary'] += bool(v['v27_primary'])
        c['primary_kept'] += bool(v['github_repo']) and v['github_repo'].lower() == re.sub(r'^https://gitlab\.com/', 'gitlab:', v['v27_primary']).lower()
        c['primary_replaced'] += bool(v['github_repo']) and bool(v['v27_primary']) and v['github_repo'].lower() != v['v27_primary'].lower()
        c['primary_lost'] += bool(v['v27_primary']) and not v['github_repo']
        for _, why in v['rejected']:
            c['rejected:' + why] += 1
    for k, n in sorted(c.items()):
        print(k, n)
    print('\nPRIMARY LOST OR REPLACED:')
    for s, v in out.items():
        if v['v27_primary'] and v['github_repo'].lower() != v['v27_primary'].lower():
            print(' ', s, '| v27:', v['v27_primary'], '| now:', v['github_repo'] or '-', v['github_repo_basis'], '| npm:', v['npm_repository'], '|', v['rejected'])
    need = sorted({c for v in out.values() for c, why in v['rejected'] if why == 'not_collected'})
    print('\nnot collected (rerun 01 with these):', ' '.join(need))


if __name__ == '__main__':
    main()
