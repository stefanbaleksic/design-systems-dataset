"""v32: apply the manual category review, with an automatic identity check for every reviewed entity.

A reviewed entity is accepted only if at least one link between the row and the entity can be shown:
  website   the entity's official website (P856) has the same registrable domain as the row URL
  name      the organisation value of the row equals the English label or an alias of the entity
  alias     the search name recorded in category_review.SEARCH_NAME equals the label or an alias
            (the search name itself follows from the row URL or the organisation value)
Entities that fail all three are dropped and reported. The category is the reviewer's decision; where the automatic class mapping
of scripts/18_wikidata_category.py gives a different category, the case is reported.
Output: work/category_reviewed.json keyed by slug.
"""
import csv, json, re, importlib, collections
from common import *

W = importlib.import_module('18_wikidata_category')
from category_review import REVIEW, SEARCH_NAME


def main():
    rows = {r['slug']: r for r in csv.DictReader(open(os.path.join(BASE, 'out_v31_frozen', 'design_systems_v31.csv'), encoding='utf-8'))}
    ids = sorted({q for q, _ in REVIEW.values()})
    ents = {}
    for i in range(0, len(ids), 25):
        ents.update(W.api({'action': 'wbgetentities', 'ids': '|'.join(ids[i:i + 25]), 'props': 'claims|labels|aliases|descriptions', 'languages': 'en'}).get('entities', {}))
    p31 = sorted({c['mainsnak']['datavalue']['value']['id'] for e in ents.values() for c in e.get('claims', {}).get('P31', []) if c.get('mainsnak', {}).get('datavalue')})
    labs = {}
    for i in range(0, len(p31), 40):
        labs.update({k: (v.get('labels', {}).get('en') or {}).get('value', '') for k, v in W.api({'action': 'wbgetentities', 'ids': '|'.join(p31[i:i + 40]), 'props': 'labels', 'languages': 'en'}).get('entities', {}).items()})
    out, dropped, differ = {}, [], []
    # names are compared without legal-form suffixes (Ltd., Inc., plc, GmbH, AG, N.V., .com)
    norm = lambda x: re.sub(r'[^a-z0-9]+', '', re.sub(r'(,?\s+(ltd|inc|plc|gmbh|ag|nv|n\.v|llc|limited|corporation|corp)\.?$)|(\.com$)', '', x.strip().lower()))
    for slug, (q, cat) in REVIEW.items():
        r, e = rows[slug], ents.get(q, {})
        label = (e.get('labels', {}).get('en') or {}).get('value', '')
        names = {norm(label)} | {norm(a['value']) for a in e.get('aliases', {}).get('en', [])}
        sites = [c['mainsnak']['datavalue']['value'] for c in e.get('claims', {}).get('P856', []) if c.get('mainsnak', {}).get('datavalue')]
        classes = [labs.get(c['mainsnak']['datavalue']['value']['id'], '') for c in e.get('claims', {}).get('P31', []) if c.get('mainsnak', {}).get('datavalue')]
        org = re.sub(r'\s*\(.*?\)\s*', ' ', r['organisation']).strip()
        link = ('website' if r['url'] and any(W.regdom(s) == W.regdom(r['url']) for s in sites) and W.regdom(r['url']) not in ('github.io', 'github.com', 'gitlab.com', 'netlify.app', 'now.sh')
                else 'name' if norm(org) in names else 'alias' if slug in SEARCH_NAME and norm(SEARCH_NAME[slug]) in names else '')
        if not link or not label:
            dropped.append((slug, q, label, org))
            continue
        auto, _ = W.classify([c for c in classes if c])
        if auto and auto != cat and not (auto == 'company' and cat == 'open_source_project'):
            differ.append((slug, q, label, cat, auto, classes[:4]))
        out[slug] = {'entity': q, 'entity_label': label, 'description': (e.get('descriptions', {}).get('en') or {}).get('value', ''), 'classes': [c for c in classes if c][:6],
                     'category': cat, 'identity_link': link, 'search_name': SEARCH_NAME.get(slug, ''), 'review_date': '2026-11-15'}
    save_json(out, 'category_reviewed.json')
    print('reviewed', len(REVIEW), 'accepted', len(out), collections.Counter(v['identity_link'] for v in out.values()), collections.Counter(v['category'] for v in out.values()))
    print('dropped (no identity link):', dropped)
    print('reviewer category differs from class mapping:', differ)


if __name__ == '__main__':
    main()
