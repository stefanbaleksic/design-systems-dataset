"""Section A: licence of the source code, with an explicit source and status per row.

Sources, in order of precedence:
  1. npm registry `license` field of the latest version (fetched 2026-11-14, cached in npm_meta.json)
     - used when it is an SPDX-style identifier
  2. root-level licence file of the confirmed public repository, read from
     raw.githubusercontent.com pinned to the HEAD commit, classified by its text

license_source : npm_registry | repo_license_file | none
license_status : confirmed | unclassified | no_license_file | no_public_code

`confirmed` means an SPDX identifier (or the npm keyword UNLICENSED, i.e. explicitly proprietary)
was obtained from one of the two sources. Nothing is inferred from the homepage.

Output: work/licenses.json (keyed by slug) and a printed recount.
"""
import json, os, re, collections
from common import *

LICENSE_FILE_RE = re.compile(r'^(LICEN[CS]E|COPYING|UNLICENSE)([._-][A-Za-z0-9._-]*)?$', re.I)

# (spdx, regex) - first match wins; order matters (more specific first)
RULES = [
    ('LicenseRef-Commons-Clause', r'Commons Clause.{0,3} License Condition'),
    ('LicenseRef-Proprietary', r'is proprietary to|proprietary and confidential'),
    ('LicenseRef-Esri-MLA', r'Esri Master License Agreement'),
    ('LicenseRef-Proprietary', r'limited, non-exclusive, revocable license'),
    ('CC-BY-NC-4.0', r'Attribution-NonCommercial 4\.0 International'),
    ('AGPL-3.0', r'GNU AFFERO GENERAL PUBLIC LICENSE\s+Version 3'),
    ('LGPL-3.0', r'GNU LESSER GENERAL PUBLIC LICENSE\s+Version 3'),
    ('LGPL-2.1', r'GNU LESSER GENERAL PUBLIC LICENSE\s+Version 2\.1'),
    ('GPL-3.0', r'GNU GENERAL PUBLIC LICENSE\s+Version 3'),
    ('GPL-2.0', r'GNU GENERAL PUBLIC LICENSE\s+Version 2'),
    ('Apache-2.0', r'Apache License\s*,?\s+Version 2\.0'),
    ('MPL-2.0', r'Mozilla Public License,?\s+(Version|v\.?)\s*2\.0'),
    ('EUPL-1.2', r'EUROPEAN UNION PUBLIC LICEN[CS]E v\. ?1\.2|EUPL[ -]1\.2'),
    ('CC0-1.0', r'CC0 1\.0 Universal|Creative Commons Zero'),
    ('CC-BY-4.0', r'Creative Commons Attribution 4\.0|Attribution 4\.0 International'),
    ('OGL-UK-3.0', r'Open Government Licen[cs]e v?3'),
    ('OFL-1.1', r'SIL OPEN FONT LICENSE Version 1\.1'),
    ('Unlicense', r'This is free and unencumbered software released into the public domain'),
    ('ISC', r'Permission to use, copy, modify,? and/or distribute this software for any\s+purpose with or without fee'),
    ('BSD-3-Clause', r'Redistribution and use in source and binary forms[\s\S]{0,1500}Neither the name'),
    ('BSD-2-Clause', r'Redistribution and use in source and binary forms'),
    ('MIT', r'Permission is hereby granted, free of charge, to any person obtaining\s+a copy'),
]
SPDX_OK = re.compile(r'^(LicenseRef-[A-Za-z-]+|CC-BY-NC-4\.0|MIT|ISC|Apache-2\.0|BSD-[23]-Clause|MPL-2\.0|(A|L)?GPL-[23]\.[01](\+|-only|-or-later)?|CC0-1\.0|CC-BY-4\.0|EUPL-1\.[12]|EPL-[12]\.0|OGL-UK-3\.0|etalab-2\.0|Unlicense|0BSD)$')


def classify(text):
    t = re.sub(r'[ \t]+', ' ', text)
    hits = [name for name, pat in RULES if re.search(pat, t, re.I)]
    if not hits:
        return '', []
    # US-government style file: the project itself is CC0, listed third-party parts keep their own licences
    if re.search(r'parts of this project are not in the public domain', t, re.I) and 'CC0-1.0' in hits:
        return 'CC0-1.0', hits
    return hits[0], hits


def tarball_license(pkg):
    """Classify the licence file shipped inside the published npm tarball of the latest version (downloaded on demand)."""
    import tarfile, urllib.request
    meta_p = os.path.join(WORK, 'npm_latest', pkg.replace('/', '__') + '.json')
    if not os.path.exists(meta_p):
        return '', '', ''
    meta = json.load(open(meta_p))
    turl = (meta.get('dist') or {}).get('tarball', '')
    if not turl:
        return '', '', ''
    os.makedirs(os.path.join(WORK, 'tarballs'), exist_ok=True)
    fn = os.path.join(WORK, 'tarballs', pkg.replace('@', '').replace('/', '__') + '-' + meta['version'] + '.tgz')
    if not os.path.exists(fn):
        try:
            urllib.request.urlretrieve(turl, fn)
        except Exception:
            return '', '', ''
    try:
        with tarfile.open(fn) as tf:
            for m in tf.getmembers():
                base = m.name.split('/')
                if len(base) == 2 and LICENSE_FILE_RE.match(base[1]):
                    spdx, _ = classify(tf.extractfile(m).read(60000).decode('utf-8', 'ignore'))
                    if spdx:
                        return spdx, m.name, turl
    except Exception:
        pass
    return '', '', ''


def main():
    rows = read_v27()
    facts = repo_facts()
    gh = load_json('github.json')
    out = {}
    for r in rows:
        slug = r['slug'] or ('row_' + r['url'])
        rec = {'npm_declared': '', 'repo_file_license': '', 'repo_license_file': '', 'license': '',
               'license_source': 'none', 'license_status': '', 'license_evidence_url': '', 'note': ''}
        pkg = r['npm_package'].strip()
        repo = gh[slug]['github_repo']  # confirmed in 05_github_candidates.py, not the raw v27 value
        f = facts.get(repo, {})
        repo_ok = f.get('status') == 'ok'
        if pkg:
            mp = os.path.join(WORK, 'npm_latest', pkg.replace('/', '__') + '.json')
            lic = json.load(open(mp)).get('license') if os.path.exists(mp) else None
            if isinstance(lic, dict):
                lic = lic.get('type')
            if lic:
                rec['npm_declared'] = str(lic)
        # repository licence file (root level only)
        if repo_ok:
            cands = [p for p in tree(repo) if '/' not in p and LICENSE_FILE_RE.match(p)]
            cands.sort(key=lambda p: (not p.upper().startswith('LICEN'), len(p)))
            for p in cands:
                st, txt = raw_fetch(repo, f['head_sha'], p)
                if st != 200:
                    continue
                spdx, hits = classify(txt)
                if not rec['repo_license_file']:
                    rec['repo_license_file'] = p
                    rec['repo_file_license'] = spdx
                    rec['repo_file_all_matches'] = hits
                    rec['repo_file_head'] = txt[:300]
                if spdx:
                    rec['repo_license_file'] = p
                    rec['repo_file_license'] = spdx
                    rec['repo_file_all_matches'] = hits
                    break
        # decide
        npm_l = rec['npm_declared']
        if npm_l and (SPDX_OK.match(npm_l) or npm_l == 'UNLICENSED'):
            rec.update(license=npm_l, license_source='npm_registry', license_status='confirmed',
                       license_evidence_url=f'https://registry.npmjs.org/{pkg}/latest')
            if rec['repo_file_license'] and rec['repo_file_license'].split('-')[0] != npm_l.split('-')[0]:
                rec['note'] = f"npm declares {npm_l}; repository file {rec['repo_license_file']} classified as {rec['repo_file_license']}"
        elif rec['repo_file_license']:
            rec.update(license=rec['repo_file_license'], license_source='repo_license_file', license_status='confirmed',
                       license_evidence_url=blob_url(repo, f['head_sha'], rec['repo_license_file']))
            if npm_l:
                rec['note'] = f'npm field is "{npm_l}" (a pointer, not an identifier); classified from the repository file'
        elif rec['repo_license_file']:
            rec.update(license='', license_source='repo_license_file', license_status='unclassified',
                       license_evidence_url=blob_url(repo, f['head_sha'], rec['repo_license_file']))
        elif npm_l and tarball_license(pkg)[0]:
            spdx, member, turl = tarball_license(pkg)
            rec.update(license=spdx, license_source='npm_registry', license_status='confirmed',
                       license_evidence_url=turl,
                       note=f'npm field is "{npm_l}"; classified from {member} inside the published tarball')
        elif npm_l:
            rec.update(license='', license_source='npm_registry', license_status='unclassified',
                       license_evidence_url=f'https://registry.npmjs.org/{pkg}/latest',
                       note=f'npm field is "{npm_l}"; the referenced file is not in the published tarball and no repository licence file was readable')
        elif repo_ok:
            rec.update(license_source='none', license_status='no_license_file',
                       license_evidence_url=tree_url(repo, f['head_sha'], ''),
                       note='repository root has no LICENSE/LICENCE/COPYING file')
        else:
            rec.update(license_source='none', license_status='no_public_code')
            if r['github_primary'].strip():
                rec['note'] = 'v27 listed a repository that could not be confirmed as public (see repo_candidates_rejected)'
        out[slug] = rec
    save_json(out, 'licenses.json')
    c = collections.Counter((v['license_source'], v['license_status']) for v in out.values())
    print('source x status:')
    for k, n in sorted(c.items()):
        print('  ', k, n)
    print('licence values:', collections.Counter(v['license'] or '-' for v in out.values()).most_common())
    print('notes:')
    for s, v in out.items():
        if v['note'] and v['license_status'] != 'no_public_code':
            print('  ', s, '|', v['license_status'], '|', v['license'], '|', v['note'])
    print('unclassified:')
    for s, v in out.items():
        if v['license_status'] == 'unclassified':
            print('  ', s, v['license_evidence_url'], repr(v.get('repo_file_head', '')[:200]))


if __name__ == '__main__':
    main()
