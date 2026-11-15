"""v29: reproducible automatic component count for every npm package, with a measured agreement against the manual counts.

Why: manual counting does not scale and cannot be repeated monthly. This script applies one mechanical rule to the
published tarball of the latest version, and reports how far it is from the 47 manual counts, so that the
automatic values can be used with a known error instead of an unknown one.

Rule
  1. Take the package's type entry (package.json `types` / `typings`, else the .d.ts next to `main`/`module`, else index.d.ts).
  2. Collect the names it exports, following relative `export * from` / `export { .. } from` re-exports (depth <= 6).
     `export type` / `export interface` / `export enum` and names re-exported with `type` are ignored.
  3. Keep names that look like components: start with a capital letter, are not ALL_CAPS, and do not end in a
     non-component suffix (Props, Type, Context, Provider, Options, Config, Event, Icon, ...) or start with a
     non-component prefix (Icon*, Svg*, Logo*, Use*, With*, Base*, Unstable* ...).
  4. If at least 60% of the names share a leading word (a library prefix such as Cdr, Digi, Bpk), strip it.
     Collapse families: sorted by length, a name that starts with an already kept name is merged into it
     (Tabs + TabsList + TabsTrigger -> 1; Button + ButtonGroup -> 1).
  The result is `auto_count`. Packages without type declarations get no automatic count.

Calibration: for packages that also have a manual count, ratio = auto_count / manual_count. The script prints and
stores the median ratio, the interquartile range and the share of packages within +/-25%.

Output: work/auto_counts.json
"""
import json, os, re, tarfile, statistics, urllib.request, collections
from concurrent.futures import ThreadPoolExecutor
from common import *

TB = os.path.join(WORK, 'tarballs')
SUFFIX = re.compile(r'(Props|Prop|Type|Types|Event|Events|Context|Options|Option(?=s$)|Config|Configuration|Provider|Enum|State|Ref|Handle|Params|Args|'
                    r'Variant|Variants|Size|Sizes|Token|Tokens|Icon|Icons|Theme|Themes|Styles?|Consumer|Hook|Helper|Helpers|Utils?|Constants?|'
                    r'Schema|Model|Service|Controller|Manager|Factory|Mixin|Directive|Module|Element|Attributes|Definition|Interface|Api|API|Class(es|Names?)?|Keys?|Map|Names?|Values?|Mode|Kind|Status|Position|Placement|Alignment|Direction|Orientation|Color|Colors|Intent|Scale|Breakpoints?)$')
PREFIX = re.compile(r'^(Icon|Svg|Logo|Illustration|Pictogram|Flag|Use|With|Create|Get|Set|Is|Has|Default|Abstract|Base|Internal|Unstable|Experimental|Legacy|Deprecated)[A-Z]')


def tarball(pkg):
    meta_p = os.path.join(WORK, 'npm_latest', pkg.replace('/', '__') + '.json')
    if not os.path.exists(meta_p):
        return None, None
    meta = json.load(open(meta_p))
    url = (meta.get('dist') or {}).get('tarball')
    size = (meta.get('dist') or {}).get('unpackedSize') or 0
    if not url or size > 400_000_000:
        return None, meta.get('version')
    os.makedirs(TB, exist_ok=True)
    fn = os.path.join(TB, pkg.replace('@', '').replace('/', '__') + '-' + meta['version'] + '.tgz')
    if not os.path.exists(fn):
        try:
            urllib.request.urlretrieve(url, fn)
        except Exception:
            return None, meta['version']
    return fn, meta['version']


def norm(p):
    out = []
    for seg in p.split('/'):
        if seg in ('', '.'):
            continue
        if seg == '..':
            if out:
                out.pop()
        else:
            out.append(seg)
    return '/'.join(out)


def resolve(files, base_dir, spec):
    spec = re.sub(r'\.(js|mjs|cjs)$', '', spec)
    for cand in (spec + '.d.ts', spec + '.d.mts', spec + '.d.cts', spec + '/index.d.ts', spec + '/index.d.mts', spec + '.ts'):
        p = norm(base_dir + '/' + cand)
        if p in files:
            return p
    return None


def exports_of(files, path, depth=0, seen=None):
    seen = seen if seen is not None else set()
    if path in seen or depth > 6:
        return set()
    seen.add(path)
    txt = files[path]
    base = path.rsplit('/', 1)[0] if '/' in path else ''
    names = set()
    txt = re.sub(r'/\*[\s\S]*?\*/', '', txt)
    for m in re.finditer(r'export\s+(type\s+)?\*\s*(?:as\s+(\w+)\s+)?from\s+[\'"](\.[^\'"]*)[\'"]', txt):
        if m.group(1):
            continue
        if m.group(2):
            names.add(m.group(2))
            continue
        tgt = resolve(files, base, m.group(3))
        if tgt:
            names |= exports_of(files, tgt, depth + 1, seen)
    for m in re.finditer(r'export\s+(type\s+)?\{([^}]*)\}(?:\s*from\s*[\'"]([^\'"]*)[\'"])?', txt):
        if m.group(1):
            continue
        for item in m.group(2).split(','):
            item = item.strip()
            if not item or item.startswith('type '):
                continue
            nm = item.split(' as ')[-1].strip()
            if nm == 'default':
                continue
            names.add(nm)
    for m in re.finditer(r'export\s+(?:declare\s+)?(?:abstract\s+)?(const|function|class|let|var)\s+([A-Za-z_$][\w$]*)', txt):
        names.add(m.group(2))
    return names


def count(pkg):
    fn, ver = tarball(pkg)
    rec = {'package': pkg, 'version': ver}
    if not fn:
        rec['status'] = 'no_tarball'
        return pkg, rec
    files = {}
    try:
        with tarfile.open(fn) as tf:
            pj = None
            for m in tf:
                if not m.isfile():
                    continue
                name = m.name.split('/', 1)[1] if '/' in m.name else m.name
                if name == 'package.json':
                    pj = json.loads(tf.extractfile(m).read().decode('utf-8', 'ignore'))
                elif re.search(r'\.d\.(ts|mts|cts)$', name) and 'node_modules/' not in name and m.size < 3_000_000:
                    files[name] = tf.extractfile(m).read().decode('utf-8', 'ignore')
    except Exception as e:
        rec['status'] = 'tarball_error'
        return pkg, rec
    if not files or pj is None:
        rec['status'] = 'no_type_declarations'
        return pkg, rec
    entry = None
    cands = []
    exp = pj.get('exports')
    if isinstance(exp, dict):
        root = exp.get('.', exp)
        stack = [root]
        while stack:
            x = stack.pop()
            if isinstance(x, str) and re.search(r'\.d\.(ts|mts|cts)$', x):
                cands.append(x)
            elif isinstance(x, dict):
                stack.extend(x.get(k) for k in ('types', 'import', 'require', 'default') if k in x)
    cands += [pj.get('types'), pj.get('typings')]
    for k in ('module', 'main'):
        if pj.get(k):
            cands.append(re.sub(r'\.(js|mjs|cjs)$', '.d.ts', pj[k]))
    cands += ['index.d.ts', 'dist/index.d.ts', 'lib/index.d.ts', 'es/index.d.ts', 'dist/types/index.d.ts', 'types/index.d.ts']
    for c in cands:
        if c and norm(c) in files:
            entry = norm(c)
            break
    if not entry:
        rec['status'] = 'no_type_entry'
        return pkg, rec
    names = exports_of(files, entry)
    comp = sorted(n for n in names if re.match(r'^[A-Z][A-Za-z0-9]+$', n) and not n.isupper() and not SUFFIX.search(n) and not PREFIX.match(n))
    # a library prefix shared by most names (Cdr*, Digi*, Bpk*) would block the family collapse; strip it first
    pref = collections.Counter(m.group(0) for n in comp for m in [re.match(r'[A-Z][a-z0-9]+', n)] if m and len(n) > len(m.group(0)))
    lib_prefix = ''
    if comp and pref:
        top, cnt = pref.most_common(1)[0]
        if cnt >= 0.6 * len(comp) and len(comp) >= 8:
            lib_prefix = top
    stripped = sorted({n[len(lib_prefix):] if lib_prefix and n.startswith(lib_prefix) and len(n) > len(lib_prefix) else n for n in comp})
    kept = []
    for n in sorted(stripped, key=lambda x: (len(x), x)):
        if any(n.startswith(k) and len(k) >= 3 for k in kept):
            continue
        kept.append(n)
    rec['library_prefix'] = lib_prefix
    rec.update(status='ok', entry=entry, n_exports=len(names), n_component_like=len(comp), auto_count=len(kept), families=sorted(kept)[:400],
               export_names=sorted(names)[:1500])
    return pkg, rec


def main():
    rows = read_v27()
    pkgs = sorted({r['npm_package'].strip() for r in rows if r['npm_package'].strip()})
    with ThreadPoolExecutor(6) as ex:
        res = dict(ex.map(count, pkgs))
    # calibration against the manual counts already in the dataset (v28)
    import csv
    manual = {r['npm_package']: int(r['component_count']) for r in csv.DictReader(open(os.path.join(BASE, 'out_v28_frozen', 'design_systems_v28.csv'), encoding='utf-8'))
              if r['component_count_method'] == 'manual' and r['component_count'] not in ('', '0')}
    pairs = [(p, res[p]['auto_count'], m) for p, m in manual.items() if res.get(p, {}).get('status') == 'ok' and res[p]['auto_count'] > 0]
    ratios = sorted(a / m for _, a, m in pairs)
    q = statistics.quantiles(ratios, n=4) if len(ratios) >= 4 else [None] * 3
    cal = {'n_pairs': len(pairs), 'median_ratio': round(statistics.median(ratios), 2), 'q1': round(q[0], 2), 'q3': round(q[2], 2),
           'min': round(ratios[0], 2), 'max': round(ratios[-1], 2),
           'share_within_25pct': round(sum(1 for x in ratios if 0.75 <= x <= 1.25) / len(ratios), 2),
           'share_within_50pct': round(sum(1 for x in ratios if 0.5 <= x <= 1.5) / len(ratios), 2),
           'pairs': [{'package': p, 'auto': a, 'manual': m, 'ratio': round(a / m, 2)} for p, a, m in sorted(pairs, key=lambda t: t[1] / t[2])]}
    save_json({'counts': res, 'calibration': cal, 'check_date': CHECK_DATE}, 'auto_counts.json')
    print(collections.Counter(v['status'] for v in res.values()))
    print('calibration:', {k: v for k, v in cal.items() if k != 'pairs'})
    for p in cal['pairs']:
        print(f"  {p['package'][:46]:46} auto {p['auto']:>4}  manual {p['manual']:>4}  ratio {p['ratio']}")


if __name__ == '__main__':
    main()
