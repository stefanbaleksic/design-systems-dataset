"""v33: records that list a system a second time (AI-assisted review, 2026-11-15).

Rows are never deleted. A row is marked as a duplicate listing only when a checkable link shows that it is the same system as
another row: the same URL, the same site host, the same repository, or the same name under the same organisation.
The row that carries the package data is the primary record; the other one names it in `duplicate_of`.
Different implementations of one system (for example a CSS package and a React port, or two generations with their own
packages) are NOT duplicates and stay unmarked.
"""
DUPLICATE_OF = {  # secondary slug -> (primary slug, basis)
 'arbetsformedlingen-design-system': ('arbetsformedlingen-digi-designsystem-se-af', 'same_url'),
 'calcite': ('esri-calcite', 'same_url'),
 'pluralsight-design-system': ('pluralsight-design-system-ps-design-system-core', 'same_url'),
 'cedar': ('rei-cedar', 'same_url'),
 'lightning-design-system': ('salesforce-lightning-design-system', 'same_url'),
 'circuitui': ('sumup-circuit-ui', 'same_url'),
 'thumbprint': ('thumbtack-thumbprint', 'same_url'),
 'clarity-design-system': ('clarity-vmware', 'same_url'),
 'new-york-state-design-system': ('nys-design-system-nysds-components', 'same_site_host_and_repository'),
 'scania-digital-design-system': ('tegel', 'same_site_host'),
 'patternfly-design-system': ('patternfly', 'same_site_host'),
 'jetbrains-web-ui': ('jetbrains-ring-ui', 'url_is_the_documentation_of_the_primary_repository'),
 'priceline-priceline-one': ('priceline-priceline-one-2', 'same_name_and_organisation'),
 'skyscanner-backpack-2': ('skyscanner-backpack', 'same_name_and_organisation'),
 'brainly-style-guide': ('brainly-style-guide-2', 'same_name_and_organisation'),
}
# pairs that were looked at and are NOT duplicates
DISTINCT = {
 ('nhs-uk-frontend-nhsuk-frontend', 'nhs-uk-frontend-react-components'): 'two implementations with their own packages (Nunjucks/CSS and a React port)',
 ('b-c-design-system-react-components', 'b-c-web-components-bcgov-design-system-web-components'): 'two implementations with their own repositories',
 ('alfa-feather-arui-feather', 'core-components'): 'two generations with their own packages',
 ('audi-ui', 'audi-ui-2'): 'a brand guideline page (out of scope) and a component library',
 ('braid-design-system', 'seek-style-guide'): 'two generations with their own packages',
 ('nord-design-system', 'nordhealth'): 'probably the same system (different URLs of one organisation), but no checkable link was established; left unmarked',
 ('lost-my-name-design-system', 'wonderbly-design-system'): 'possibly the same system after a company rename; no checkable link was established; left unmarked',
 ('portinari-ui', 'portinari-ui-portinari-style'): 'a site and a theme package; relation not established',
}
