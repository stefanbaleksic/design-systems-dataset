"""Section B (and the canonical release-cadence columns): median gap between npm releases.

Source: https://registry.npmjs.org/<package> -> `time` map (publish timestamp of every version).
Fetched live; the full `time` map is cached in work/npm_time/<package>.json so the numbers can be re-derived.

Definitions computed for every package:
  all      : every published version (including prerelease tags such as -rc, -beta, -canary, -next, nightly)
  stable   : versions matching ^\\d+\\.\\d+\\.\\d+$ only (no prerelease or build suffix)
Periods:
  alltime  : first publish .. cut-off
  last24m  : publishes with cut-off-730d < t <= cut-off
  last12m  : publishes with cut-off-365d < t <= cut-off
Cut-off  : 2026-11-14T23:59:59Z (CHECK_DATE)

median gap = median of the differences, in days, between consecutive publish timestamps
(sorted by time) inside the chosen set; needs at least 2 versions, otherwise empty.

Canonical dataset value: stable versions, last 24 months (enough releases for most packages,
recent enough to describe current practice). The other variants are kept in work/release_cadence.json.

Usage: python3 scripts/03_release_cadence.py [extra-package ...]
"""
import json, os, re, sys, statistics, urllib.parse
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from common import *

CUT = datetime(2026, 11, 14, 23, 59, 59, tzinfo=timezone.utc)
STABLE = re.compile(r'^\d+\.\d+\.\d+$')
TDIR = os.path.join(WORK, 'npm_time')


def fetch_time(pkg):
    os.makedirs(TDIR, exist_ok=True)
    cp = os.path.join(TDIR, pkg.replace('/', '__') + '.json')
    if os.path.exists(cp):
        return json.load(open(cp))
    st, txt = http_get('https://registry.npmjs.org/' + urllib.parse.quote(pkg, safe='@'), max_bytes=200_000_000, timeout=120)
    if st != 200:
        return None
    d = json.loads(txt)
    t = {k: v for k, v in d.get('time', {}).items() if k not in ('created', 'modified')}
    json.dump(t, open(cp, 'w'))
    return t


def med(times):
    times = sorted(times)
    if len(times) < 2:
        return None
    gaps = [(b - a).total_seconds() / 86400 for a, b in zip(times, times[1:])]
    return round(statistics.median(gaps), 1)


def cadence(pkg):
    t = fetch_time(pkg)
    if t is None:
        return pkg, None
    parsed = {v: datetime.fromisoformat(ts.replace('Z', '+00:00')) for v, ts in t.items()}
    parsed = {v: d for v, d in parsed.items() if d <= CUT}
    out = {'n_all': len(parsed), 'n_stable': sum(1 for v in parsed if STABLE.match(v))}
    for kind in ('all', 'stable'):
        sel = [d for v, d in parsed.items() if kind == 'all' or STABLE.match(v)]
        for pname, days in (('alltime', None), ('last24m', 730), ('last12m', 365)):
            s = [d for d in sel if days is None or d > CUT - timedelta(days=days)]
            out[f'median_{kind}_{pname}'] = med(s)
            out[f'n_{kind}_{pname}'] = len(s)
    if parsed:
        out['first_publish'] = min(parsed.values()).date().isoformat()
        out['last_publish'] = max(parsed.values()).date().isoformat()
        st = [d for v, d in parsed.items() if STABLE.match(v)]
        out['last_stable_publish'] = max(st).date().isoformat() if st else ''
    return pkg, out


def main():
    dataset_pkgs = {r['npm_package'].strip() for r in read_v27() if r['npm_package'].strip()}
    pkgs = sorted(dataset_pkgs | set(sys.argv[1:]))
    with ThreadPoolExecutor(6) as ex:
        res = dict(ex.map(cadence, pkgs))
    save_json(res, 'release_cadence.json')

    # Downloads are a snapshot of one fixed 30-day period, so that rows added or corrected later stay comparable:
    # stored values are kept, and only packages without a value are fetched, for the same period.
    from datetime import date
    end = date.fromisoformat(CHECK_DATE) - timedelta(days=1)
    period = f'{(end - timedelta(days=29)).isoformat()}:{end.isoformat()}'
    have = load_json('npm_downloads.json') if os.path.exists(os.path.join(WORK, 'npm_downloads.json')) else {}
    have = {p: v for p, v in have.items() if f"{v.get('start')}:{v.get('end')}" == period}

    def downloads(pkg):
        st, txt = http_get(f'https://api.npmjs.org/downloads/point/{period}/' + urllib.parse.quote(pkg, safe='@'))
        return pkg, (json.loads(txt) if st == 200 else {'error': st})
    with ThreadPoolExecutor(4) as ex:
        dl = dict(have, **dict(ex.map(downloads, [p for p in pkgs if p in dataset_pkgs and p not in have])))
    dl = {p: v for p, v in dl.items() if p in dataset_pkgs}
    save_json(dl, 'npm_downloads.json')
    print('downloads fetched', len(dl), 'failed', [p for p, v in dl.items() if 'downloads' not in v],
          'periods', sorted({(v.get('start'), v.get('end')) for v in dl.values() if 'start' in v}))
    print('packages', len(res), 'failed', [p for p, v in res.items() if v is None])
    for p in ['govuk-frontend', '@carbon/react'] + sys.argv[1:]:
        v = res[p]
        print('\n', p, 'versions all/stable:', v['n_all'], v['n_stable'], 'first', v['first_publish'], 'last', v['last_publish'])
        for k in ('all', 'stable'):
            print('  ', k, {pn: (v[f'median_{k}_{pn}'], v[f'n_{k}_{pn}']) for pn in ('alltime', 'last24m', 'last12m')})


if __name__ == '__main__':
    main()
