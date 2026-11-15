"""v31, items 5 and 6: how much weight the release-gap median can carry, and whether the package is still being released.

Rule for release counting (the same for every package):
  only stable versions count, i.e. version strings matching ^\\d+\\.\\d+\\.\\d+$ ; anything with a suffix
  (-rc, -beta, -alpha, -next, -canary, nightly builds ...) is ignored.
  Window: the 730 days up to the collection cut-off (CHECK_DATE 23:59:59 UTC).
  Several releases on one day are separate releases; their gaps (close to 0 days) enter the median.

Per package (from the cached npm `time` map, work/npm_time/):
  release_count_used     number of stable versions in the window (the median is taken over release_count_used - 1 gaps)
  release_gap_eligible   yes if release_count_used >= 10, else no
  release_window_start   first day of the period actually observed: the later of (cut-off - 730 days) and the first stable publish
  same_day_share         share of stable releases in the window published on a day that has another stable release
  release_status         active = last stable release within 365 days of the cut-off; stale = older; unknown = no stable release / no package
Per row:
  release_automation     signal_detected   a release-automation signal was found (listed in `signals`)
                         no_signal_found  the repository tree and the npm publisher were read and show none of the signals
                         unknown          no confirmed repository tree and no publisher information to read
  Signals: .changeset/ directory; semantic-release configuration (.releaserc*, release.config.*); release-please configuration;
  .autorc; a workflow file under .github/workflows whose name contains "release" or "publish"; the latest version published
  by GitHub Actions / a trusted publisher (npm provenance) or by an account whose name marks it as a bot or CI account.
  Release frequency is NOT a signal: a high release count alone does not show how a package is published.
  no_signal_found is not proof of manual publishing: a pipeline can live outside the repository.

Output: work/release_metrics.json  {'packages': {...}, 'rows': {...}}
"""
import json, os, re, collections, importlib
from datetime import datetime, timedelta, timezone
from common import *

C3 = importlib.import_module('03_release_cadence')
CUT, STABLE = C3.CUT, C3.STABLE
MIN_N, STALE_DAYS, WINDOW_DAYS = 10, 365, 730
BOT = re.compile(r'(^|[-_.])(bot|ci|cd|automation|deploy|release|publish(er)?|svc|service|actions?)($|[-_.])|github actions', re.I)


def pkg_metrics(pkg):
    cp = os.path.join(WORK, 'npm_time', pkg.replace('/', '__') + '.json')
    if not os.path.exists(cp):
        return None
    t = json.load(open(cp))
    stable = sorted(datetime.fromisoformat(ts.replace('Z', '+00:00')) for v, ts in t.items() if STABLE.match(v))
    stable = [d for d in stable if d <= CUT]
    win = [d for d in stable if d > CUT - timedelta(days=WINDOW_DAYS)]
    days = collections.Counter(d.date() for d in win)
    rec = {'release_count_used': len(win), 'release_gap_eligible': 'yes' if len(win) >= MIN_N else 'no',
           'release_window_start': max((CUT - timedelta(days=WINDOW_DAYS)).date() + timedelta(days=1), stable[0].date()).isoformat() if stable else '',
           'same_day_share': round(sum(n for n in days.values() if n > 1) / len(win), 2) if win else None,
           'last_stable_publish': stable[-1].date().isoformat() if stable else '',
           'release_status': ('active' if (CUT - stable[-1]).days <= STALE_DAYS else 'stale') if stable else 'unknown'}
    return rec


def automation(repo, pkg, pm):
    signals, readable = [], False
    t = tree(repo) if repo else None
    if t:
        readable = True
        if any(p.startswith('.changeset/') for p in t):
            signals.append('changesets')
        if any(re.fullmatch(r'(\.releaserc(\.[a-z]+)?|release\.config\.[cm]?[jt]s)', p) for p in t):
            signals.append('semantic-release config')
        if any(re.fullmatch(r'(\.?release-please[-.][\w.-]+\.json|\.release-please-manifest\.json)', p) for p in t):
            signals.append('release-please config')
        if '.autorc' in t:
            signals.append('auto (.autorc)')
        wf = [p for p in t if re.fullmatch(r'\.github/workflows/[^/]*(release|publish)[^/]*\.ya?ml', p, re.I)]
        if wf:
            signals.append('workflow ' + wf[0])
    if pkg:
        lp = os.path.join(WORK, 'npm_latest', pkg.replace('/', '__') + '.json')
        if os.path.exists(lp):
            readable = True
            meta = json.load(open(lp))
            u = meta.get('_npmUser') or {}
            if u.get('trustedPublisher') or (meta.get('dist') or {}).get('attestations'):
                signals.append(f"version {meta.get('version')} published by CI with provenance")
            elif BOT.search(u.get('name', '')):
                signals.append(f"version {meta.get('version')} published by account {u.get('name')}")

    return ('signal_detected' if signals else 'no_signal_found' if readable else 'unknown'), signals


def main():
    gh = load_json('github.json')
    pk, rw = {}, {}
    for r in read_v27():
        key = r['slug'] or ('row_' + r['url'])
        pkg = r['npm_package'].strip()
        pm = pkg_metrics(pkg) if pkg else None
        if pm:
            pk[pkg] = pm
        a, sig = automation(gh[key]['github_repo'], pkg, pm)
        rw[key] = {'release_automation_signal': a, 'signals': sig}
    save_json({'rule': {'stable_regex': STABLE.pattern, 'window_days': WINDOW_DAYS, 'min_n_reliable': MIN_N, 'stale_days': STALE_DAYS, 'cut_off': CUT.isoformat()},
               'packages': pk, 'rows': rw}, 'release_metrics.json')
    print('packages', len(pk), collections.Counter(v['release_gap_eligible'] for v in pk.values()), collections.Counter(v['release_status'] for v in pk.values()))
    print('automation', collections.Counter(v['release_automation_signal'] for v in rw.values()))
    for p in ('govuk-frontend', '@carbon/react', '@cloudscape-design/components', '@buildit/gravity-particles'):
        print(p, pk.get(p), [v for k, v in rw.items() if False])
    print({k: v for k, v in rw.items() if k in ('cloudscape-design-system', 'gov-uk-design-system', 'carbon-design-system', 'gravity')})


if __name__ == '__main__':
    main()
