"""Run the homepage scan (16) and the reachability probe (06) only for rows that have no stored result yet.

Used when rows are added on the same collection date, so that values already recorded for existing rows do not change.
On a refresh day (new collection date) run 16 and 06 in full instead.
"""
import importlib
from concurrent.futures import ThreadPoolExecutor
from common import *

rows = read_v27()
for mod, fn in (('16_homepage_scan', 'homepage_scan.json'), ('06_reachability', 'reachability.json')):
    m = importlib.import_module(mod)
    have = load_json(fn)
    with ThreadPoolExecutor(8) as ex:
        res = dict(ex.map(m.one, rows[-40:]))  # additions are appended at the end of the row list
    new = {k: v for k, v in res.items() if k not in have}
    have.update(new)
    save_json(have, fn)
    print(fn, 'added', len(new), sorted(new))
