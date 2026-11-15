"""v29: find the npm package of systems that had none in v27 ("what else is open source").

Candidate packages come from
  * npm registry search (https://registry.npmjs.org/-/v1/search) for "<system> <organisation>" and "<organisation> design system"
  * package names mentioned on the homepage (npmjs.com/package links, install commands) - from 16_homepage_scan.py

A candidate is accepted only if all three hold:
  1. LINK - at least one verifiable link to the row:
       homepage_host               the package `homepage` host equals the host of the row URL (generic hosts excluded)
       repository                  the package `repository` is the row's confirmed repository (work/github.json)
       repository_same_owner       ... or a repository of the same owner
       scope_is_organisation       the npm scope equals the organisation name
       homepage_mentions_package   the row's homepage names the package (npm link or install command)
  2. RELEVANCE - the package name or description contains a distinctive word of the system name, or wording such as
       "design system", "component library", "UI components"
  3. MAIN PACKAGE - the local name is the system name, or a typical main-package name (core, components, react, ui ...);
       icons, tokens, hooks, lint configs, fonts, CLIs, codemods and similar are skipped
If several packages qualify: system-name match first, then exact repository match, then published in the last 24 months,
then most downloads. A package already assigned to another row is not assigned again.

Nothing is accepted from name similarity alone. Output: work/npm_discovered.json (accepted and rejected, with basis).
"""
import json, os, re, urllib.parse, collections
from concurrent.futures import ThreadPoolExecutor
from common import *

GENERIC_HOSTS = {'github.com', 'npmjs.com', 'gitlab.com', 'netlify.app', 'vercel.app', 'now.sh', 'herokuapp.com', 'zeroheight.com', 'invisionapp.com', 'atlassian.net', 'wordpress.com', 'medium.com', 'notion.site', 'webflow.io', 'pages.dev'}
NOT_MAIN = re.compile(r'(^|[-/_.])(icons?|tokens?|eslint|stylelint|prettier|config|configs|utils?|helpers?|fonts?|cli|codemods?|themes?|types|tests?|testing|docs|assets|illustrations?|logos?|flags?|emails?|svg|images?|sketch|figma|mcp|plugin|scripts?|schematics|migrate|generator|starter|template|example|demo|playground|storybook|postcss|tailwind|babel|webpack|vite|jest|lint)([-/_.]|$)', re.I)
GENERIC_TOKENS = {'design', 'system', 'systems', 'style', 'guide', 'styleguide', 'guidelines', 'pattern', 'patterns', 'library', 'components',
                  'component', 'digital', 'brand', 'web', 'react', 'core', 'kit', 'toolkit', 'the', 'and', 'for', 'language', 'framework', 'platform'}


def norm(s):
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())


def host_of(url):
    h = urllib.parse.urlparse(url if '://' in url else 'https://' + url).netloc.lower()
    return h[4:] if h.startswith('www.') else h


def is_generic(host):
    return not host or host in GENERIC_HOSTS or any(host.endswith('.' + g) for g in GENERIC_HOSTS) or host.endswith('.github.io')


def search(q):
    st, txt = http_get('https://registry.npmjs.org/-/v1/search?size=20&text=' + urllib.parse.quote(q), timeout=40, max_bytes=3_000_000)
    if st != 200:
        return []
    try:
        return json.loads(txt)['objects']
    except Exception:
        return []


def latest(pkg):
    st, txt = http_get('https://registry.npmjs.org/' + urllib.parse.quote(pkg, safe='@') + '/latest', max_bytes=3_000_000)
    if st != 200:
        return None
    d = json.loads(txt)
    rep = d.get('repository')
    rurl = rep.get('url', '') if isinstance(rep, dict) else (rep or '')
    return {'name': d.get('name', pkg), 'description': d.get('description') or '', 'homepage': d.get('homepage') or '', 'repository': rurl}


def repo_id(url):
    m = re.search(r'github\.com[/:]([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:[/#].*)?$', url or '')
    return (m.group(1) + '/' + m.group(2)).lower() if m else ''


PREFERRED = re.compile(r'^(core|components?|react|vue|angular|svelte|ui|web-components|wc|css|styles?|elements|design-system|ds)$'
                       r'|(^|[-_.])(components?|react|ui|core|web-components|elements|css)$|design-system', re.I)
PHRASES = ('design system', 'design-system', 'component library', 'ui components', 'ui kit', 'ui-kit', 'style guide', 'styleguide',
           'web components', 'react components', 'vue components', 'angular components', 'ui library', 'component kit', 'pattern library')
# Extra candidate names for rows where the registry search does not surface the package. They are candidates only:
# each must still pass the link + relevance + main-package tests below.
SEEDS = {'sparebank-1-designsystem': ['@sb1/ffe-core-react', '@sb1/ffe-core'], 'gel': ['@westpac/ui'], 'wise-design-system': ['@transferwise/components'],
         'lion': ['@lion/ui'], 'polaris': ['@shopify/polaris'], 'primer': ['@primer/react'], 'evergreen': ['evergreen-ui'],
         'forma-36': ['@contentful/f36-components'], 'atlassian-design-system': ['@atlaskit/primitives'], 'spectrum': ['@adobe/react-spectrum'],
         'material-design': ['@material/web'], 'garden': ['@zendeskgarden/react-components'], 'goldman-sachs-design-system': ['@gs-ux-uitoolkit-react/core'], 'volvo': ['@volvo-cars/css']}
RECENT = '2024-11-14'
# Manual review of the automatic picks (2026-11-14). 'deny' removes the pick; 'use:<package>' replaces it with another
# candidate. Each decision has a reason; the result is stored with review=... in work/npm_discovered.json.
REVIEW = {
 'atlassian-design-system': ('deny', 'multi-package system without a single main package'),
 'barista': ('deny', 'the picked package belongs to Strato, a different and newer system'),
 'calcite': ('deny', 'same system as row esri-calcite; the picked package is not Calcite'),
 'clarity-design-system': ('deny', 'same system as row clarity-vmware'),
 'fiori': ('deny', 'the picked package is CAP tooling, not the design system'),
 'geist': ('deny', 'the package "geist" is the typeface, not the component library'),
 'lightning-design-system': ('deny', 'same system as row salesforce-lightning-design-system'),
 'new-york-state-design-system': ('deny', 'same system as row nys-design-system-nysds-components'),
 'nord-design-system': ('deny', 'same system as row nordhealth'),
 'origami': ('deny', 'the picked package is a build tool; Origami has no single main package'),
 'patternfly-design-system': ('deny', 'same system as row patternfly; the picked package is the legacy v3 bundle'),
 'pluralsight-design-system': ('deny', 'same system as row pluralsight-design-system-ps-design-system-core'),
 'sage': ('deny', 'Pine is a different system of the same owner'),
 'servicenow-design-system': ('deny', 'link between the package and the documented system not established'),
 'thumbprint': ('deny', 'same system as row thumbtack-thumbprint'),
 'wise-design-system': ('deny', 'ownership of the @wise scope not established; Wise publishes under @transferwise, whose repository is not public'),
 'momentum-design-system': ('use:@momentum-ui/core', 'the picked package belongs to Webex widgets'),
 'kickstartds': ('use:@kickstartds/core', 'the picked package is the command-line tool'),
 'forma-36': ('use:@contentful/f36-components', 'the components package is the documented entry point'),
 'reshaped': ('use:reshaped', 'the unscoped package is the published library'),
}


def one(args):
    r, gh, scan, taken = args
    key = r['slug'] or ('row_' + r['url'])
    host = host_of(r['url']) if r['url'] else ''
    org_n = norm(r['organisation'])
    sys_tokens = {w for w in re.findall(r'[a-z0-9]+', r['design_system'].lower()) if len(w) >= 4 and w not in GENERIC_TOKENS and norm(w) != org_n}
    sys_n = norm(r['design_system'])
    conf_repo = (gh.get(key, {}).get('github_repo') or '').lower()
    mentions = set(scan.get(key, {}).get('npm_mentions', []))
    cands = {}
    for q in (f"{r['design_system']} {r['organisation']}", f"{r['organisation']} design system"):
        for o in search(q):
            p = o['package']
            cands[p['name']] = {'name': p['name'], 'description': p.get('description') or '', 'homepage': (p.get('links') or {}).get('homepage') or '',
                                'repository': (p.get('links') or {}).get('repository') or '', 'downloads': (o.get('downloads') or {}).get('monthly', 0),
                                'date': (p.get('date') or '')[:10]}
    for name in sorted(mentions | set(SEEDS.get(key, []))):
        if name not in cands:
            d = latest(name)
            if d:
                d['downloads'], d['date'] = 0, ''
                for o in search(name)[:5]:
                    if o['package']['name'] == name:
                        d['downloads'] = (o.get('downloads') or {}).get('monthly', 0)
                        d['date'] = (o['package'].get('date') or '')[:10]
                cands[d['name']] = d
    accepted, why_not = [], collections.Counter()
    for c in cands.values():
        local = c['name'].split('/')[-1].lower()
        text = (local + ' ' + c['description']).lower()
        basis = []
        chost = host_of(c['homepage']) if c['homepage'] else ''
        if host and not is_generic(host) and chost == host:
            basis.append('homepage_host')
        rid = repo_id(c['repository']) or repo_id(c['homepage'])
        if conf_repo and rid == conf_repo:
            basis.append('repository')
        elif conf_repo and rid and rid.split('/')[0] == conf_repo.split('/')[0]:
            basis.append('repository_same_owner')
        scope = norm(c['name'].split('/')[0]) if c['name'].startswith('@') else ''
        if scope and len(scope) >= 3 and scope in (org_n, norm(r['organisation'].split('(')[0])):
            basis.append('scope_is_organisation')
        if c['name'] in mentions:
            basis.append('homepage_mentions_package')
        if not basis:
            continue
        relevant = any(t in text for t in sys_tokens) or any(ph in text for ph in PHRASES)
        token_name = norm(local) in ({norm(t) for t in sys_tokens} | {sys_n}) or (len(norm(local)) >= 2 and sys_n.endswith(norm(local)) and 'homepage_host' in basis)
        main_name = token_name or bool(PREFERRED.search(local)) or any(t in local for t in sys_tokens)
        if NOT_MAIN.search(local) or 'hooks' in local:
            why_not['not_a_component_package'] += 1
        elif not relevant:
            why_not['no_system_name_or_design_system_wording'] += 1
        elif not main_name:
            why_not['no_main_package_name'] += 1
        elif c['name'] in taken:
            why_not['package_already_assigned_to_' + taken[c['name']]] += 1
        else:
            accepted.append(dict(c, basis='+'.join(basis), _rank=(not token_name, 'repository' not in basis, c['date'] < RECENT, -c['downloads'])))
    if not accepted:
        return key, {'accepted': False, 'n_candidates': len(cands), 'why_not': dict(why_not)}
    accepted.sort(key=lambda c: c['_rank'])
    best = accepted[0]
    return key, {'accepted': True, 'package': best['name'], 'basis': best['basis'], 'downloads_monthly': best['downloads'], 'last_publish': best['date'],
                 'description': best['description'][:160], 'alternatives': [a['name'] for a in accepted[1:8]], 'check_date': CHECK_DATE}


def main():
    rows = read_frozen_v27()
    from additions_v29 import ADDITIONS
    gh = load_json('github.json')
    scan = load_json('homepage_scan.json')
    todo = [r for r in rows if not r['npm_package'].strip() and r['in_scope'] != 'no' and r['design_system']]
    taken = {r['npm_package'].strip(): r['slug'] for r in rows if r['npm_package'].strip()}
    from additions_v30 import ADDITIONS_V30
    taken.update({pkg: 'a row added in v29 or v30' for _, _, _, pkg, _, _ in ADDITIONS + ADDITIONS_V30 if pkg})
    with ThreadPoolExecutor(6) as ex:
        res = dict(ex.map(one, [(r, gh, scan, taken) for r in todo]))
    # one package per row: if two rows claim the same package, the first row (file order) keeps it
    seen = {}
    for r in todo:
        k = r['slug'] or ('row_' + r['url'])
        v = res[k]
        if v['accepted']:
            if v['package'] in seen:
                res[k] = {'accepted': False, 'why_not': {'package_already_assigned_to_' + seen[v['package']]: 1}, 'n_candidates': 0}
            else:
                seen[v['package']] = k
    for k, (action, reason) in REVIEW.items():
        if k not in res:
            continue
        if action == 'deny':
            res[k] = {'accepted': False, 'review': 'denied: ' + reason, 'auto_pick': res[k].get('package', '')}
        else:
            pkg = action.split(':', 1)[1]
            assert latest(pkg) is not None, pkg
            assert pkg not in taken and pkg not in seen, pkg
            res[k] = dict(res[k], accepted=True, auto_pick=res[k].get('package', ''), package=pkg, review='replaced: ' + reason,
                          basis=(res[k].get('basis') or 'manual_review'), check_date=CHECK_DATE)
            seen[pkg] = k
    save_json(res, 'npm_discovered.json')
    acc = {k: v for k, v in res.items() if v['accepted']}
    print('rows searched', len(todo), 'accepted', len(acc))
    print(collections.Counter(v['basis'] for v in acc.values()))
    for k, v in sorted(acc.items()):
        print(f"  {k[:38]:38} -> {v['package'][:44]:44} [{v['basis']}] {v['downloads_monthly']:>9}  alt: {', '.join(v['alternatives'][:3])}")


if __name__ == '__main__':
    main()
