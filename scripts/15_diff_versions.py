"""Cell-level changelog against the previous frozen release (PREVIOUS in common.py).

Output: out/changelog_<previous>_to_<version>.csv  (slug, column, old_value, new_value, change_type)
  row_added      the row did not exist in the previous release (one line per non-empty cell)
  column_added   the column did not exist in v28 (one line per row where the value is informative)
  value_changed  same row and column, different value
The source of every v29 value is given per column in data_dictionary.md and per cell in changelog_v27_to_v29.csv.
"""
import csv, os, collections
from common import *

old = {r['slug']: r for r in csv.DictReader(open(os.path.join(BASE, f'out_{PREVIOUS}_frozen', f'design_systems_{PREVIOUS}.csv'), encoding='utf-8'))}
new = list(csv.DictReader(open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), encoding='utf-8')))
ocols = list(next(iter(old.values())).keys())
# columns renamed between versions: new name -> old name (values are compared across the rename)
RENAMED = {'component_count_package': 'component_count', 'release_count_used': 'npm_stable_releases_last_24m',
           'release_gap_eligible': 'release_gap_reliable', 'release_automation_signal': 'release_automation'}
VALUE_RENAMED = {'release_automation_signal': {'auto_published': 'signal_detected'}}  # old value -> new value, not a change of fact
RENAMED = {n: o for n, o in RENAMED.items() if o in ocols}
lines, c = [], collections.Counter()
for r in new:
    o = old.get(r['slug'])
    for col, v in r.items():
        if o is None:
            if v != '':
                lines.append([r['slug'], col, '', v, 'row_added'])
        elif col in RENAMED:
            if VALUE_RENAMED.get(col, {}).get(str(o[RENAMED[col]]), str(o[RENAMED[col]])) != v:
                lines.append([r['slug'], col, o[RENAMED[col]], v, 'value_changed'])
        elif col not in ocols:
            if v not in ('', 'not_checked'):
                lines.append([r['slug'], col, '', v, 'column_added'])
        elif o[col] != v:
            lines.append([r['slug'], col, o[col], v, 'value_changed'])
lines = [['*', n, o, n, 'column_renamed'] for n, o in RENAMED.items()] + lines
for l in lines:
    c[l[4]] += 1
with open(os.path.join(OUT, f'changelog_{PREVIOUS}_to_{VERSION}.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['slug', 'column', 'old_value', 'new_value', 'change_type'])
    w.writerows(lines)
missing = [s for s in old if s not in {r['slug'] for r in new}]
print('lines', len(lines), dict(c), f'| {PREVIOUS} rows missing in {VERSION}:', missing)
print('changed cells by column:', collections.Counter(l[1] for l in lines if l[4] == 'value_changed').most_common(40))
tier = collections.Counter((old[r['slug']]['verification_tier'], r['verification_tier']) for r in new if r['slug'] in old)
print(f'tier transitions ({PREVIOUS} -> {VERSION}):', dict(tier))
