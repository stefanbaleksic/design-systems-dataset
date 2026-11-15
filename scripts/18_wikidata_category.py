"""v30: organisation type from a public source (Wikidata) for rows whose category could not be set from the domain.

For each organisation name:
  1. wbsearchentities (English) -> up to 5 candidate entities
  2. wbgetentities -> instance of (P31), official website (P856), labels of the P31 classes
  3. the entity is accepted only if
       wikidata_website_match  one of its official websites has the same registrable domain as the row URL, or
       wikidata_name_match     it is the first search hit, its English label equals the organisation name
                               (case-insensitive) and its classes map to exactly one category
  4. the labels of the P31 classes are mapped to a category by keyword (see CLASS_RULES)

Nothing is assigned when no entity qualifies or when the classes point to different categories.
Output: work/wikidata_category.json keyed by row key (entity id, classes, basis, category).
"""
import json, re, urllib.parse, collections, time
from concurrent.futures import ThreadPoolExecutor
from common import *

API = 'https://www.wikidata.org/w/api.php'
CLASS_RULES = [
 ('international_org', r'international organi[sz]ation|intergovernmental|united nations|specialized agency|supranational'),
 ('public_sector_local', r'\b(city|municipality|county|borough|town|local government|city council|commune)\b'),
 ('public_sector', r'government|ministry|public (body|agency|authority|institution|service)|state agency|federal agency|central bank|regulatory|department of|executive agency|statutory|national (health|agency)|sovereign state|country|u\.s\. state|province|parliament'),
 ('education', r'universit|college|school|educational institution|research institute'),
 ('nonprofit', r'nonprofit|non-profit|charit|foundation|non-governmental|\bngo\b|voluntary association|standards organi[sz]ation|open-source community'),
 ('company', r'compan|business|enterprise|corporation|\bbank\b|airline|manufacturer|retailer|publisher|brand|startup|start-up|conglomerate|\bfirm\b|provider|operator|newspaper|broadcaster|subsidiary|bookmaker|insurer|marketplace|online service|website|social network|search engine|financial institution|fintech|agency \(business\)|consultancy|studio|chain|holding|group|label|magazine|news|platform|service on internet|app|product|software house'),
 ('open_source_project', r'free software|open-source software|software framework|web framework|javascript library|software library|css framework|free and open-source|^software$'),
]
STRONG_ORG = re.compile(r'compan|business|enterprise|corporation|\bbank\b|manufacturer|retailer|publisher|conglomerate|\bfirm\b|subsidiary|insurer|financial institution|airline|broadcaster|newspaper|startup', re.I)
# reviewed 2026-11-14: Toyota Research Institute is a company subsidiary, not an educational body; namesakes: Priceline = Australian pharmacy chain, Seek = a mobile app
DENY = {'lakefront', 'priceline-priceline-one', 'priceline-priceline-one-2', 'braid-design-system', 'seek-style-guide'}
SECOND_LEVEL = {'co', 'com', 'gov', 'org', 'ac', 'net', 'edu', 'govt', 'gouv'}


def regdom(url):
    h = urllib.parse.urlparse(url if '://' in url else 'https://' + url).netloc.lower().split(':')[0]
    parts = h.split('.')
    if len(parts) >= 3 and parts[-2] in SECOND_LEVEL and len(parts[-1]) == 2:
        return '.'.join(parts[-3:])
    return '.'.join(parts[-2:])


def api(params):
    params = dict(params, format='json')
    import hashlib
    cdir = os.path.join(WORK, 'wikidata_cache')
    os.makedirs(cdir, exist_ok=True)
    cp = os.path.join(cdir, hashlib.sha1(json.dumps(params, sort_keys=True).encode()).hexdigest() + '.json')
    if os.path.exists(cp):
        return json.load(open(cp))
    for attempt in range(4):
        st, txt = http_get(API + '?' + urllib.parse.urlencode(params), timeout=40, max_bytes=5_000_000)
        if st == 200:
            try:
                d = json.loads(txt)
                if 'error' not in d:
                    json.dump(d, open(cp, 'w'))
                    return d
            except Exception:
                pass
        time.sleep(1.5 * (attempt + 1))
    return {}


def classify(labels):
    cats = []
    for lab in labels:
        for cat, pat in CLASS_RULES:
            if re.search(pat, lab, re.I):
                cats.append(cat)
                break
    cats = [c for c in cats if c != 'open_source_project'] or cats  # an organisation class outranks "software"
    s = set(cats)
    if s == {'public_sector', 'public_sector_local'}:
        s = {'public_sector_local'}
    return (s.pop(), cats) if len(s) == 1 else ('', cats)


def one(r):
    key = r['slug'] or ('row_' + r['url'])
    org = re.sub(r'\s*\(.*?\)\s*', ' ', r['organisation']).strip()
    rec = {'organisation': org}
    hits = api({'action': 'wbsearchentities', 'search': org, 'language': 'en', 'limit': 5, 'type': 'item'}).get('search', [])
    if not hits:
        rec['status'] = 'no_entity_found'
        return key, rec
    ids = [h['id'] for h in hits]
    ents = api({'action': 'wbgetentities', 'ids': '|'.join(ids), 'props': 'claims|labels', 'languages': 'en'}).get('entities', {})
    row_dom = regdom(r['url']) if r['url'] else ''
    chosen = None
    for i, q in enumerate(ids):
        e = ents.get(q, {})
        claims = e.get('claims', {})
        sites = [c['mainsnak']['datavalue']['value'] for c in claims.get('P856', []) if c.get('mainsnak', {}).get('datavalue')]
        p31 = [c['mainsnak']['datavalue']['value']['id'] for c in claims.get('P31', []) if c.get('mainsnak', {}).get('datavalue')]
        label = (e.get('labels', {}).get('en') or {}).get('value', '')
        if row_dom and any(regdom(s) == row_dom for s in sites) and row_dom not in ('github.io', 'github.com', 'npmjs.com', 'netlify.app', 'vercel.app', 'now.sh', 'zeroheight.com'):
            chosen = (q, 'wikidata_website_match', p31, label)
            break
        if i == 0 and label.lower() == org.lower() and p31:
            chosen = chosen or (q, 'wikidata_name_match', p31, label)
    if not chosen:
        rec['status'] = 'no_entity_qualified'
        return key, rec
    q, basis, p31, label = chosen
    labels = []
    for attempt in range(4):
        cl = api({'action': 'wbgetentities', 'ids': '|'.join(p31[:12]), 'props': 'labels', 'languages': 'en'}).get('entities', {})
        labels = [(cl.get(c, {}).get('labels', {}).get('en') or {}).get('value', '') for c in p31[:12]]
        if all(labels):
            break
        time.sleep(2 * (attempt + 1))
    cat, cats = classify([l for l in labels if l])
    # a name-only match must rest on an organisation class, not on a product, app or software class of a namesake
    if basis == 'wikidata_name_match' and not (cat in ('public_sector', 'public_sector_local', 'education', 'nonprofit', 'international_org')
                                               or (cat == 'company' and any(STRONG_ORG.search(l) for l in labels))):
        cat = ''
    if key in DENY:
        cat = ''
    rec.update(entity=q, entity_label=label, basis=basis, classes=labels, category=cat,
               status='classified' if cat else ('no_class' if not p31 else 'classes_ambiguous_or_unmapped_or_denied'), check_date=CHECK_DATE)
    return key, rec


def main():
    rows = read_v27()
    import csv
    prev = {r['slug']: r for r in csv.DictReader(open(os.path.join(BASE, 'out_v29_frozen', 'design_systems_v29.csv'), encoding='utf-8'))}
    todo = [r for r in rows if prev.get(r['slug'], {}).get('category', 'unknown') == 'unknown']
    with ThreadPoolExecutor(2) as ex:
        res = dict(ex.map(one, todo))
    save_json(res, 'wikidata_category.json')
    print('rows looked up', len(todo), collections.Counter(v['status'] for v in res.values()))
    ok = {k: v for k, v in res.items() if v['status'] == 'classified'}
    print(collections.Counter((v['category'], v['basis']) for v in ok.values()))
    for k, v in list(ok.items())[:400]:
        print(f"  {k[:30]:30} {v['organisation'][:22]:22} -> {v['category']:20} {v['basis'][9:]:14} {v['entity']:10} {'; '.join(v['classes'])[:70]}")
    print('unmapped:', [(v['organisation'], v['classes']) for v in res.values() if v['status'].startswith('classes_')][:40])


if __name__ == '__main__':
    main()
