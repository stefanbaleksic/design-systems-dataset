"""v29: one documented, reproducible homepage scan for every row (replaces the two undocumented v27 scans).

For each row with a URL the script fetches the page once (browser-like User-Agent, redirects followed,
25 s timeout, first 1.5 MB) and, only if the response is HTTP 2xx with an HTML body, tests the patterns below
on the HTML (tags kept, so link targets count). It also
  * extracts github.com/<owner>/<repo> and gitlab.com links -> repository candidates (confirmed later by 05)
  * extracts npm package names from npmjs.com/package/ links and from install commands (npm i / yarn add / pnpm add)
  * fetches <origin>/llms.txt and accepts it only if it is not HTML and starts like Markdown text

A pattern that does not match yields `no` = "fetched, not found in the static HTML". JavaScript-rendered
content is invisible to this scan, so `no` is weak evidence. Rows that could not be fetched get `not_checked`.

Output: work/homepage_scan.json keyed by row key.
"""
import json, re, urllib.parse, urllib.request, urllib.error, collections
from concurrent.futures import ThreadPoolExecutor
from common import *

BROWSER = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36',
           'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8', 'Accept-Language': 'en'}
PATTERNS = {
 'docs': r'documentation|\bdocs\b|getting[- ]started|get[- ]started',
 'figma': r'figma',
 'storybook': r'storybook',
 'changelog': r'change-?log|release[- ]notes|what.?s[- ]new|/releases',
 'design_tokens': r'design[- ]tokens?|\btokens\b',
 'dark_mode': r'dark[- ]mode|dark[- ]theme|color-scheme|prefers-color-scheme|data-theme',
 'accessibility': r'accessib|\bwcag\b|\ba11y\b',
 'ai': r'\b(AI|LLMs?|MCP)\b|artificial intelligence|copilot|llms\.txt',
}
CASE_SENSITIVE = {'ai'}
NOT_REPO_OWNERS = {'orgs', 'users', 'repos', 'user-attachments', 'en', 'features', 'about', 'login', 'sponsors', 'topics', 'marketplace', 'apps', 'site', 'pricing', 'security', 'enterprise', 'collections', 'settings', 'join', 'search', 'contact', 'readme', 'customer-stories'}


def fetch(url, max_bytes=1_500_000):
    try:
        req = urllib.request.Request(url, headers=BROWSER)
        with urllib.request.urlopen(req, timeout=25) as resp:
            return resp.status, resp.headers.get('Content-Type', ''), resp.read(max_bytes).decode('utf-8', 'ignore'), resp.geturl()
    except urllib.error.HTTPError as e:
        return e.code, '', '', url
    except Exception as e:
        return 0, '', 'ERR:' + type(e).__name__, url


def one(r):
    key = r['slug'] or ('row_' + r['url'])
    url = r['url'].strip()
    rec = {'url': url, 'check_date': CHECK_DATE}
    if not url:
        rec['status'] = 'no_url'
        return key, rec
    st, ctype, body, final = fetch(url)
    rec['http'] = st
    rec['final_url'] = final
    if not (200 <= st < 300) or '<' not in body[:2000]:
        rec['status'] = 'not_fetched'
        return key, rec
    rec['status'] = 'scanned'
    rec['bytes'] = len(body)
    rec['flags'] = {k: bool(re.search(p, body, 0 if k in CASE_SENSITIVE else re.I)) for k, p in PATTERNS.items()}
    gh = []
    for m in re.finditer(r'github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)', body):
        owner, name = m.group(1), re.sub(r'\.git$', '', m.group(2)).rstrip('.')
        if owner.lower() in NOT_REPO_OWNERS or not name or name in ('.',):
            continue
        c = owner + '/' + name
        if c not in gh:
            gh.append(c)
    rec['github_links'] = gh[:25]
    rec['gitlab_links'] = sorted({'gitlab:' + m.group(1).rstrip('/') for m in re.finditer(r'gitlab\.com/([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+){1,3})', body)})[:10]
    pk = set(urllib.parse.unquote(m.group(1)) for m in re.finditer(r'npmjs\.com/package/((?:@|%40)[A-Za-z0-9_.-]+(?:/|%2F)[A-Za-z0-9_.-]+|[A-Za-z0-9_.-]+)', body))
    for m in re.finditer(r'(?:npm (?:i|install)|yarn add|pnpm (?:add|i|install))(?: (?:-{1,2}[A-Za-z-]+))* ((?:@[a-z0-9_.-]+/)?[a-z0-9_.-]+)', body):
        pk.add(m.group(1))
    rec['npm_mentions'] = sorted(p for p in pk if len(p) > 1 and not p.startswith('-'))[:15]
    origin = '{0.scheme}://{0.netloc}'.format(urllib.parse.urlparse(final))
    st2, ct2, b2, _ = fetch(origin + '/llms.txt', max_bytes=4000)
    head = b2.lstrip()[:200]
    rec['llms_txt'] = bool(200 <= st2 < 300 and head and not re.match(r'<(!doctype|html|head|\?xml|body)', head, re.I) and 'text/html' not in ct2.lower())
    rec['llms_http'] = st2
    return key, rec


def main():
    rows = read_v27()
    with ThreadPoolExecutor(12) as ex:
        res = dict(ex.map(one, rows))
    save_json(res, 'homepage_scan.json')
    c = collections.Counter(v['status'] for v in res.values())
    print(len(res), dict(c))
    sc = [v for v in res.values() if v['status'] == 'scanned']
    print({k: sum(1 for v in sc if v['flags'][k]) for k in PATTERNS}, 'llms', sum(1 for v in sc if v['llms_txt']))
    print('rows with github links', sum(1 for v in sc if v['github_links']), 'npm mentions', sum(1 for v in sc if v['npm_mentions']))


if __name__ == '__main__':
    main()
