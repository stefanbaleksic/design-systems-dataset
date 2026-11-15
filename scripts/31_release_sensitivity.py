"""v33: sensitivity of the release-gap results to the minimum number of stable releases.

n >= 10 is an operational inclusion rule of this dataset, not a demonstrated statistical reliability threshold.
This script recomputes the summary under n >= 5, 10 and 20 on one fixed population, so a reader can see whether the
interpretation depends on the rule. All thresholds are reported; none is chosen by its result.

Population (the same for every threshold): in_scope = yes, not a duplicate listing, npm mapping reviewed and supported by
repository or registry evidence, release_gap_median_days present (at least 2 stable releases in the 730-day window).
Output: out/release_threshold_sensitivity.csv
"""
import csv, os, statistics
from datetime import date, timedelta
from common import *


def main():
    rows = list(csv.DictReader(open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), encoding='utf-8')))
    pop = [r for r in rows if r['in_scope'] == 'yes' and r['duplicate_of'] == '' and r['npm_mapping_verified'] in ('manual_ok', 'manual_corrected')
           and r['npm_mapping_evidence'] in ('repository_manifest', 'registry_repository') and r['release_gap_median_days'] != '']
    out = []
    for k in (5, 10, 20):
        s = [r for r in pop if int(r['release_count_used']) >= k]
        v = sorted(float(r['release_gap_median_days']) for r in s)
        q = statistics.quantiles(v, n=4) if len(v) >= 4 else [None, None, None]
        auto = [r for r in s if r['release_automation_signal'] == 'signal_detected']
        va = [float(r['release_gap_median_days']) for r in auto]
        vn = [float(r['release_gap_median_days']) for r in s if r['release_automation_signal'] != 'signal_detected']
        full_start = date.fromisoformat(CHECK_DATE) - timedelta(days=729)
        short = sum(1 for r in s if date.fromisoformat(r['release_window_start']) > full_start)
        out.append({'min_releases': k, 'population': len(pop), 'n_included': len(s), 'median_of_medians_days': round(statistics.median(v), 1),
                    'q1_days': round(q[0], 1), 'q3_days': round(q[2], 1), 'min_days': v[0], 'max_days': v[-1],
                    'n_with_automation_signal': len(auto), 'median_with_signal_days': round(statistics.median(va), 1) if va else '',
                    'median_without_signal_days': round(statistics.median(vn), 1) if vn else '', 'n_window_shorter_than_24m': short,
                    'govuk_included': any(r['slug'] == 'gov-uk-design-system' for r in s), 'carbon_included': any(r['slug'] == 'carbon-design-system' for r in s)})
    with open(os.path.join(OUT, 'release_threshold_sensitivity.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    save_json(out, 'release_sensitivity.json')
    for o in out:
        print(o)


if __name__ == '__main__':
    main()
