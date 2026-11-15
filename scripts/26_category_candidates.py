"""v32: candidate Wikidata entities for rows whose organisation type is unknown or rests only on a name match.

For each such row the script searches Wikidata for the organisation (or for the search name given in category_review.SEARCH_NAME,
used where the dataset names a product or an abbreviation) and stores the first candidates with label, description,
instance-of classes and official website. A reviewer then picks the matching entity in scripts/category_review.py.
Output: work/category_candidates.json
"""
import csv, json, re, importlib
from concurrent.futures import ThreadPoolExecutor
from common import *

W = importlib.import_module('18_wikidata_category')
from category_review import SEARCH_NAME


def one(r):
    name = SEARCH_NAME.get(r['slug']) or re.sub(r'\s*\(.*?\)\s*', ' ', r['organisation']).strip()
    hits = W.api({'action': 'wbsearchentities', 'search': name, 'language': 'en', 'limit': 6, 'type': 'item'}).get('search', [])
    ids = [h['id'] for h in hits]
    out = []
    if ids:
        ents = W.api({'action': 'wbgetentities', 'ids': '|'.join(ids), 'props': 'claims|labels|descriptions', 'languages': 'en'}).get('entities', {})
        allp31 = sorted({c['mainsnak']['datavalue']['value']['id'] for q in ids for c in ents.get(q, {}).get('claims', {}).get('P31', []) if c.get('mainsnak', {}).get('datavalue')})
        labs = {}
        for i in range(0, len(allp31), 40):
            cl = W.api({'action': 'wbgetentities', 'ids': '|'.join(allp31[i:i + 40]), 'props': 'labels', 'languages': 'en'}).get('entities', {})
            labs.update({k: (v.get('labels', {}).get('en') or {}).get('value', '') for k, v in cl.items()})
        for q in ids:
            e = ents.get(q, {})
            cs = e.get('claims', {})
            out.append({'id': q, 'label': (e.get('labels', {}).get('en') or {}).get('value', ''), 'description': (e.get('descriptions', {}).get('en') or {}).get('value', ''),
                        'classes': [labs.get(c['mainsnak']['datavalue']['value']['id'], '') for c in cs.get('P31', []) if c.get('mainsnak', {}).get('datavalue')][:8],
                        'websites': [c['mainsnak']['datavalue']['value'] for c in cs.get('P856', []) if c.get('mainsnak', {}).get('datavalue')][:3]})
    return r['slug'], {'search': name, 'organisation': r['organisation'], 'url': r['url'], 'candidates': out}


def main():
    rows = list(csv.DictReader(open(os.path.join(BASE, 'out_v31_frozen', 'design_systems_v31.csv'), encoding='utf-8')))
    todo = [r for r in rows if r['category'] == 'unknown' or r['category_basis'] in ('wikidata_name_match', 'organisation_name_review')]
    with ThreadPoolExecutor(2) as ex:
        res = dict(ex.map(one, todo))
    save_json(res, 'category_candidates.json')
    print('rows', len(todo), 'with candidates', sum(1 for v in res.values() if v['candidates']))


if __name__ == '__main__':
    main()
