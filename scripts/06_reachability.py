"""Section E: reachability of each system URL, with evidence.

Inputs per row:
  v27 http_status_2026_11_14 and homepage_scan_status (two probes made earlier on 2026-11-14)
  a fresh GET re-probe made by this script (browser-like User-Agent, redirects followed, 25 s timeout)
  a DNS A-record lookup of the host through https://dns.google/resolve (only for rows without any HTTP 200)

reachability:
  reachable         at least one probe returned HTTP 2xx
  dead_confirmed    no probe returned 2xx AND the host does not resolve (DNS status 3 = NXDOMAIN)
  blocked_or_error  no probe returned 2xx, host resolves (403/404/429/5xx/TLS or network error); says nothing about the system
  not_checked       the row has no URL

Output: work/reachability.json keyed by slug (or row url).
"""
import json, re, ssl, urllib.parse, urllib.request, urllib.error, collections
from concurrent.futures import ThreadPoolExecutor
from common import *

BROWSER = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36',
           'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8', 'Accept-Language': 'en'}


def probe(url):
    try:
        req = urllib.request.Request(url, headers=BROWSER)
        with urllib.request.urlopen(req, timeout=25) as resp:
            return str(resp.status)
    except urllib.error.HTTPError as e:
        return str(e.code)
    except Exception as e:
        return 'ERR:' + type(e).__name__


def dns(host):
    st, txt = http_get('https://dns.google/resolve?name=' + urllib.parse.quote(host) + '&type=A', timeout=20)
    if st != 200:
        return 'lookup_failed'
    try:
        d = json.loads(txt)
    except Exception:
        return 'lookup_failed'
    return {0: 'resolves' if d.get('Answer') else 'no_a_record', 3: 'nxdomain'}.get(d.get('Status'), 'status_' + str(d.get('Status')))


def one(r):
    key = r['slug'] or ('row_' + r['url'])
    url = r['url'].strip()
    if not url:
        return key, {'reachability': 'not_checked', 'evidence': 'no URL recorded'}
    v27a, v27b = r['http_status_2026_11_14'].strip(), r['homepage_scan_status'].strip()
    re_status = probe(url)
    codes = [c for c in (v27a, v27b, re_status) if c]
    ok = any(re.fullmatch(r'2\d\d', c) for c in codes)
    rec = {'v27_http_status': v27a, 'v27_scan_status': v27b, 'reprobe_status': re_status}
    if ok:
        rec['reachability'] = 'reachable'
        rec['evidence'] = f'HTTP 2xx on {CHECK_DATE} (probes: {"/".join(codes)})'
    else:
        host = urllib.parse.urlparse(url).netloc
        d = dns(host)
        rec['dns'] = d
        if d == 'nxdomain':
            rec['reachability'] = 'dead_confirmed'
            rec['evidence'] = f'host {host} does not resolve (NXDOMAIN via dns.google, {CHECK_DATE}); probes: {"/".join(codes)}'
        else:
            rec['reachability'] = 'blocked_or_error'
            rec['evidence'] = f'no HTTP 2xx on {CHECK_DATE} (probes: {"/".join(codes)}); DNS: {d}'
    return key, rec


def main():
    rows = read_v27()
    with ThreadPoolExecutor(12) as ex:
        res = dict(ex.map(one, rows))
    save_json(res, 'reachability.json')
    print(collections.Counter(v['reachability'] for v in res.values()))
    print('reprobe:', collections.Counter(v.get('reprobe_status', '-') for v in res.values()).most_common(12))
    for k, v in res.items():
        if v['reachability'] == 'dead_confirmed':
            print('DEAD', k, v['evidence'])


if __name__ == '__main__':
    main()
