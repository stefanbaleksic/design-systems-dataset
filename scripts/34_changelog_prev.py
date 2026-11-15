"""Cell-level changelog from the previous published version to the current one (v32 -> v33).

Output: out/changelog_v32_to_v33.csv with one line per changed cell of a row that exists in both versions,
plus one '*' summary line per column that is new in this version and one per renamed column.
Columns are named as in the current version. Renamed columns are compared through the old name.
"""
import csv, os
from common import *

VALUE_RENAMED = {'release_automation_signal': {'auto_published': 'signal_detected'}}
RENAMED = {'release_gap_eligible': 'release_gap_reliable', 'release_automation_signal': 'release_automation'}
prev_rows = list(csv.DictReader(open(os.path.join(OUT, f'design_systems_{PREVIOUS}.csv'), encoding='utf-8')))
cur_rows = list(csv.DictReader(open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), encoding='utf-8')))
prev = {r['slug']: r for r in prev_rows}
cur_cols = list(cur_rows[0].keys())
prev_cols = set(prev_rows[0].keys())
out = []
for c in cur_cols:
    old_name = RENAMED.get(c, c)
    if old_name not in prev_cols:
        out.append({'slug': '*', 'column': c, 'old_value': '', 'new_value': '', 'change_type': 'new_column',
                    'source': f'added in {VERSION}; see data_dictionary.md'})
for r in cur_rows:
    p = prev.get(r['slug'])
    if p is None:
        out.append({'slug': r['slug'], 'column': '*', 'old_value': '', 'new_value': '', 'change_type': 'new_row',
                    'source': f'row added in {VERSION}'})
        continue
    for c in cur_cols:
        old_name = RENAMED.get(c, c)
        if old_name not in prev_cols:
            continue
        old_v = VALUE_RENAMED.get(c, {}).get(p[old_name], p[old_name])
        if old_v != r[c] or p[old_name] != r[c]:
            kind = 'value_changed' if old_v != r[c] else 'value_renamed'
            out.append({'slug': r['slug'], 'column': c, 'old_value': p[old_name], 'new_value': r[c], 'change_type': kind,
                        'source': 'review files and build scripts of ' + VERSION})
for old_slug in prev:
    if old_slug not in {r['slug'] for r in cur_rows}:
        out.append({'slug': old_slug, 'column': '*', 'old_value': '', 'new_value': '', 'change_type': 'removed_row', 'source': f'row removed in {VERSION}'})
path = os.path.join(OUT, f'changelog_{PREVIOUS}_to_{VERSION}.csv')
with open(path, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['slug', 'column', 'old_value', 'new_value', 'change_type', 'source'])
    w.writeheader(); w.writerows(out)
import collections
print('written', path, len(out), dict(collections.Counter(x['change_type'] for x in out)))
