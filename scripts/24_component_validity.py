"""v31, item 7 (and the external review of v30): is an automatic component count a count of the system's UI components?

The automatic counter (scripts/17_auto_component_count.py) counts component-like names exported by the type entry of one npm
package. It was compared with manual counts on 20 packages (in-sample; median ratio 1.12, range 0.56-2.18) but never corrected by
that comparison, so the method label is auto_uncalibrated (it was called auto_calibrated up to v30).

Each automatic result gets a validity class:
  low_confidence  plausible count of UI components of the package; kept in component_count_package, excluded from aggregates
  invalid         the number does not measure the UI components of the system; kept only in component_count_auto_raw
Automatic rules for invalid:
  too_few_exports             fewer than 5 component-like exports
  web_component_types_only    the tarball has a Stencil components.d.ts (components are declared there, not in the type entry)
  icons_in_exports            at least 20 % of the counted names look like icons
Reviewed cases (reason given; the package contents were read on 2026-11-15):
  see REVIEWED below
Manual counts are class `manual`. Rows without any count are `not_measured`.

Output: work/component_validity.json keyed by npm package.
"""
import json, os, re, tarfile, collections
from common import *

ICON = re.compile(r'(Icon|Line|Fill|Outline|Solid|Glyph)$|^(Icon|Arrows|Ic)[A-Z]')
REVIEWED = {
 '@diia-inhouse/design-system': 'not_ui_components: the package holds protobuf message and TypeScript type definitions for server-driven UI (proto/designSystem/atoms, molecules, organisms); it contains no UI implementation',
 'nhsuk-frontend': 'javascript_modules_only: the type entry exports the JavaScript classes of components that have behaviour, plus error and helper classes; components without JavaScript are not exported',
 'nsw-design-system': 'javascript_modules_only: the type entry exports only the components that ship JavaScript behaviour',
 '@sb1/ffe-core-react': 'one_package_of_many: typography components of one @sb1/ffe-* package; the system is published as many packages',
 '@adobe/react-spectrum': 'one_implementation: counts React Spectrum v3 only; Spectrum 2 ships in @react-spectrum/s2 and the design site documents a different set',
 '@michelin/theme': 'mixed_exports: Angular components, pipes and data types are exported together and cannot be separated by name',
}


def stencil(pkg, ver):
    fn = os.path.join(WORK, 'tarballs', pkg.replace('@', '').replace('/', '__') + '-' + ver + '.tgz')
    if not os.path.exists(fn):
        return False
    try:
        with tarfile.open(fn) as tf:
            for m in tf:
                if m.isfile() and m.name.endswith('/components.d.ts') and m.size < 6_000_000:
                    if 'HTMLStencilElement' in tf.extractfile(m).read().decode('utf-8', 'ignore'):
                        return True
    except Exception:
        pass
    return False


def main():
    A = load_json('auto_counts.json')['counts']
    out = {}
    for pkg, a in A.items():
        if a.get('status') != 'ok':
            continue
        fam = a.get('families', [])
        reason = ''
        if a['auto_count'] < 5:
            reason = 'too_few_exports: fewer than 5 component-like names in the type entry ' + a['entry']
        elif stencil(pkg, a['version']):
            reason = 'web_component_types_only: Stencil package; components are declared in components.d.ts, the type entry exports helper types'
        elif fam and sum(1 for n in fam if ICON.search(n)) / len(fam) >= 0.2:
            reason = f"icons_in_exports: {sum(1 for n in fam if ICON.search(n))} of {len(fam)} counted names look like icons"
        elif pkg in REVIEWED:
            reason = REVIEWED[pkg]
        out[pkg] = {'auto_raw': a['auto_count'], 'version': a['version'], 'validity': 'invalid' if reason else 'low_confidence', 'reason': reason,
                    'basis': 'reviewed' if reason and pkg in REVIEWED and reason == REVIEWED[pkg] else ('rule' if reason else '')}
    save_json(out, 'component_validity.json')
    print(collections.Counter(v['validity'] for v in out.values()))
    for p, v in out.items():
        if v['validity'] == 'invalid':
            print(f"  {p[:44]:44} raw {v['auto_raw']:>4}  {v['reason'][:110]}")


if __name__ == '__main__':
    main()
