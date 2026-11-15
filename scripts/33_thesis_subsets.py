"""v33: the analytical subsets of the thesis release, with their rules, counts and member lists, plus JSON exports.

Each analysis uses its own subset: scope eligibility combined with the validity requirements of the measure analysed.
There is no single "verified dataset" filter for every metric.
Output: out/thesis_subsets.csv, out/thesis_subsets.json, out/design_systems_<v>.json, out/design_systems_<v>_core.json
"""
import csv, json, os, collections
from common import *

INT = {'organisation_rows', 'npm_versions_total', 'release_count_used', 'npm_downloads_last_month', 'component_count_package', 'component_count_auto_raw',
       'component_count_site_pages', 'color_count', 'css_custom_property_count'}
NUM = {'release_gap_median_days', 'release_same_day_share'}
SUBSETS = [
 ('full_catalog', 'every record', lambda r: True),
 ('in_scope', 'in_scope = yes', lambda r: r['in_scope'] == 'yes'),
 ('in_scope_primary', 'in_scope = yes AND duplicate_of is empty (each system counted once)', lambda r: r['in_scope'] == 'yes' and r['duplicate_of'] == ''),
 ('original_323_in_scope_primary', 'scope = original_323 AND duplicate_of is empty (base set without the targeted extensions)', lambda r: r['scope'] == 'original_323' and r['duplicate_of'] == ''),
 ('verified_core', 'verification_tier = core (identity, scope, code location and licence verified; not every measure)', lambda r: r['verification_tier'] == 'core'),
 ('eligible_component_count', 'eligible_component_count = yes: in scope, not a duplicate, npm mapping reviewed with repository or registry evidence, component_count_validity = manual, '
                              'confidence medium or high, count >= 1. Unit: component families of one npm package', lambda r: r['eligible_component_count'] == 'yes'),
 ('eligible_component_count_list_saved', 'eligible_component_count = yes AND component_count_review = ai_assisted_list_saved (the counted names can be checked again)',
  lambda r: r['eligible_component_count'] == 'yes' and r['component_count_review'] == 'ai_assisted_list_saved'),
 ('eligible_release_cadence', 'eligible_release_cadence = yes: in scope, not a duplicate, npm mapping reviewed with repository or registry evidence, release_count_used >= 10 '
                              '(operational inclusion rule), median present', lambda r: r['eligible_release_cadence'] == 'yes'),
 ('eligible_license_analysis', 'eligible_license_analysis = yes: in scope, not a duplicate, license_status = confirmed (conflicts excluded)', lambda r: r['eligible_license_analysis'] == 'yes'),
 ('license_conflicts', 'in scope, not a duplicate, license_conflict = yes (reported separately, not resolved)', lambda r: r['in_scope'] == 'yes' and r['duplicate_of'] == '' and r['license_conflict'] == 'yes'),
 ('site_page_counts', 'component_count_site_pages present (documentation pages; a different unit from package counts)', lambda r: r['component_count_site_pages'] != ''),
 ('case_studies', 'the two thesis case studies', lambda r: r['slug'] in ('gov-uk-design-system', 'carbon-design-system')),
]


def typed(r):
    o = {}
    for k, v in r.items():
        o[k] = (int(v) if k in INT else float(v) if k in NUM else v) if v != '' else None
    return o


def main():
    rows = list(csv.DictReader(open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), encoding='utf-8')))
    out, members = [], {}
    for name, rule, fn in SUBSETS:
        s = [r for r in rows if fn(r)]
        sc = collections.Counter(r['scope'] for r in s)
        out.append({'subset': name, 'rule': rule, 'n': len(s), 'n_core': sum(1 for r in s if r['verification_tier'] == 'core'), 'n_original_323': sc['original_323'],
                    'n_banking_extension': sc['banking_extension'], 'n_automotive_extension': sc['automotive_extension'], 'n_out_of_scope': sc['out_of_scope']})
        members[name] = [r['slug'] for r in s]
    with open(os.path.join(OUT, 'thesis_subsets.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    json.dump({'version': VERSION, 'collection_date': CHECK_DATE, 'subsets': out, 'members': members}, open(os.path.join(OUT, 'thesis_subsets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    meta = {'dataset': 'Design Systems Dataset', 'version': VERSION, 'collection_date': CHECK_DATE, 'records': len(rows), 'fields': len(rows[0]),
            'data_dictionary': 'data_dictionary.csv', 'license': 'CC-BY-4.0'}
    json.dump({'metadata': meta, 'records': [typed(r) for r in rows]}, open(os.path.join(OUT, f'design_systems_{VERSION}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'metadata': dict(meta, subset='verified_core'), 'records': [typed(r) for r in rows if r['verification_tier'] == 'core']},
              open(os.path.join(OUT, f'design_systems_{VERSION}_core.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for o in out:
        print(f"{o['subset']:38} n={o['n']:>4}  core={o['n_core']:>4}  orig={o['n_original_323']:>4}  bank={o['n_banking_extension']:>3}  auto={o['n_automotive_extension']:>3}  out={o['n_out_of_scope']}")


if __name__ == '__main__':
    main()
