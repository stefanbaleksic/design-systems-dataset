"""v32: manual review of the organisation type (2026-11-15). See REVIEW at the end of the file for the decisions.

SEARCH_NAME: the name searched in Wikidata where the dataset value is a product name, an abbreviation or a team name.
Each alias follows from the host of the row URL or from the name itself (for example helios.hashicorp.design -> HashiCorp).
"""
SEARCH_NAME = {
 'mozaic-design-system': 'Adeo', 'altinn-design-system': 'Altinn', 'altinn-components': 'Altinn', 'ant-design': 'Ant Group', 'artsy-palette': 'Artsy',
 'cloudscape-design-system': 'Amazon Web Services', 'amplify-ui': 'Amazon Web Services', 'ui': 'BriteCore', 'arc': 'BT Group', 'vanilla-framework': 'Canonical',
 'quantum': 'Catho', 'zen': 'censhare', 'decentraland-ui': 'Decentraland', 'e-trade': 'E-Trade', 'elastic-ui-framework': 'Elastic NV', 'frontier': 'FamilySearch',
 'foundation': 'ZURB', 'edison-design-system': 'General Electric', 'primer': 'GitHub', 'asphalt': 'Gojek', 'halstack-design-system': 'DXC Technology',
 'hashicorp': 'HashiCorp', 'grommet': 'Hewlett Packard Enterprise', 'lion': 'ING Group', 'instructure-ui': 'Instructure', 'pharos': 'JSTOR', 'kontur': 'SKB Kontur',
 'basis-design-system': 'Latitude Financial Services', 'duet': 'LähiTapiola', 'lens': 'Loom', 'group-paradigm': 'VK', 'marvel-styleguide': 'Marvel App',
 'liquid': 'Merck Group', 'cnvs': 'Mesosphere', 'mongodb-design-system': 'MongoDB Inc.', 'mesh-design-system': 'nib Health Funds', 'tractie': 'Nederlandse Spoorwegen',
 'blueprint': 'Palantir Technologies', 'patternfly': 'Red Hat', 'bolt-design-system': 'Pegasystems', 'priceline-priceline-one': 'Priceline.com', 'priceline-priceline-one-2': 'Priceline.com',
 'quicken-loans-spark-design-system': 'Rocket Mortgage', 'radix-ui': 'WorkOS', 'cedar': 'Recreational Equipment, Inc.', 'rei-cedar': 'Recreational Equipment, Inc.',
 'rendition': 'Balena', 'fiori': 'SAP', 'sap-openui': 'SAP', 'scania-digital-design-system': 'Scania', 'braid-design-system': 'Seek Limited', 'seek-style-guide': 'Seek Limited',
 'evergreen': 'Segment', 'semi-design': 'ByteDance', 'siemens-ix': 'Siemens', 'sky-toolkit': 'Sky Group', 'stacks': 'Stack Overflow', 'starbucks-style-guide': 'Starbucks',
 'teambition-clarity-design': 'Teambition', 'uspto-ui-design-library': 'United States Patent and Trademark Office', 'usa-jobs-design-system': 'USAJobs',
 'volvo': 'Volvo Cars', 'momentum-design-system': 'Webex', 'wise-design-system': 'Wise', 'designsystemet': 'Norwegian Digitalisation Agency', 'hedwig-design-system': 'Posten Bring',
 'eos-design-system-eos-ds': 'SUSE', 'audi-ui-2': 'Audi', 'aon-design-system': 'Aon', 'nasa-web-design-system': 'NASA', 'astro': 'United States Space Force',
 'nucleus-design-system': 'British Gas', 'comet': 'Discovery Education', 'swarm-design-system': 'Meetup', 'feelix': 'MYOB', 'gestalt': 'Pinterest', 'thumbprint': 'Thumbtack',
 'thumbtack-thumbprint': 'Thumbtack', 'gravity': 'Buildit', 'kolibri-public-ui': 'Informationstechnikzentrum Bund', 'transport-for-west-midlands': 'Transport for West Midlands',
 'power-home-remodeling-playbook': 'Power Home Remodeling', 'welcome-ui': 'Welcome to the Jungle', 'rambler': 'Rambler', 'pulse': 'Heartbeat', 'bold-design-system': 'Federal University of Santa Catarina',
 'wonderbly-design-system': 'Wonderbly', 'infor-design-system': 'Infor', 'lexicon': 'Liferay', 'mixpanel-ds': 'Mixpanel', 'radius': 'NationBuilder', 'chameleon': 'Pusher',
 'finastra-design-system': 'Finastra', 'foyer-design-system': 'Foyer', 'brighte-spark-design-system': 'Brighte', 'semantic-ui': 'Semantic UI', 'chakra-ui': 'Chakra UI',
 'mantine': 'Mantine', 'react95': 'React95', 'vue-design-system': 'Vue Design System', 'reshaped': 'Reshaped', 'boundless': 'Enigma Technologies', 'drylus': 'Drawbotics',
 'overdrive': 'AutoGuru', 'bloom': 'Appear Here', 'nord-design-system': 'Nordhealth', 'nordhealth': 'Nordhealth', 'gold-design-system': 'Digital Transformation Agency',
}

# second search round for rows whose first search returned nothing usable
SEARCH_NAME.update({
 'audi-ui-2': 'Audi AG', 'lens': 'Loom, Inc.', 'feelix': 'MYOB (company)', 'gestalt': 'Pinterest', 'siemens-ix': 'Siemens', 'gel': 'Westpac', 'orbit': 'Kiwi.com',
 'pie': 'Just Eat Takeaway.com', 'finastra-design-system': 'Finastra', 'frontier': 'FamilySearch', 'comet': 'Discovery Education', 'momentum-design-system': 'Webex',
 'aon-design-system': 'Aon plc', 'wordpress-com-design-handbook': 'Automattic', 'skin': 'eBay', 'foundation-design-system': 'Envato', 'pandaui': 'sipgate',
 'nova': 'Elia Group', 'evergreen': 'Twilio Segment', 'foundation': 'ZURB', 'chameleon': 'Pusher', 'swarm-design-system': 'Meetup', 'priceline-priceline-one': 'Priceline',
 'priceline-priceline-one-2': 'Priceline', 'infor-design-system': 'Infor', 'quantum': 'Catho', 'kontur': 'Kontur', 'welcome-ui': 'Welcome to the Jungle',
 'basis-design-system': 'Latitude Financial Services', 'marvel-styleguide': 'Marvel', 'cnvs': 'D2iQ', 'kolibri-public-ui': 'ITZBund', 'wanda-design-system': 'Wonderflow',
 'brighte-spark-design-system': 'Brighte', 'uai-design-system': 'Take Blip', 'zen': 'censhare', 'boundless': 'Enigma Technologies', 'stacks': 'Stack Exchange',
 'pharos': 'Ithaka Harbors', 'design-system-vitamin': 'Decathlon', 'decentraland-ui': 'Decentraland Foundation', 'nordhealth': 'Nordhealth', 'drylus': 'Drawbotics',
 'gravity': 'Buildit', 'overdrive': 'AutoGuru', 'ui': 'BriteCore', 'nasa-web-design-system': 'NASA', 'gold-design-system': 'Design System AU',
})

# REVIEW: slug -> (Wikidata entity, category). Decided by reading label, description, classes and website of the candidates
# (work/category_candidates.json) against the row. Rows not listed stay as they were: no candidate clearly was the organisation.
_C, _P, _PL, _N, _E, _O = 'company', 'public_sector', 'public_sector_local', 'nonprofit', 'education', 'open_source_project'
REVIEW = {
 'mozaic-design-system': ('Q2941497', _C), 'ant-design': ('Q21979415', _C), 'bloom': ('Q18352790', _C), 'artsy-palette': ('Q4796642', _C), 'cloudscape-design-system': ('Q456157', _C),
 'amplify-ui': ('Q456157', _C), 'flame-design-system': ('Q6496310', _C), 'skyline': ('Q92498647', _C), 'arc': ('Q593786', _C), 'nucleus-design-system': ('Q2925725', _C),
 'vanilla-framework': ('Q39064', _C), 'cf-ui': ('Q4778915', _C), 'kaizen': ('Q116927551', _C), 'e-trade': ('Q2607502', _C), 'elastic-ui-framework': ('Q22074922', _C), 'fluid': ('Q13416787', _C),
 'edison-design-system': ('Q54173', _C), 'predix-design-system': ('Q54173', _C), 'primer': ('Q28771536', _C), 'asphalt': ('Q20426955', _C), 'yoga': ('Q99622088', _C),
 'halstack-design-system': ('Q28782856', _C), 'hashicorp': ('Q21463167', _C), 'heroki-design': ('Q2350702', _C), 'grommet': ('Q19923099', _C), 'carbon-design-system': ('Q37156', _C),
 'lion': ('Q645708', _C), 'snacks': ('Q22909236', _C), 'instructure-ui': ('Q3019900', _C), 'pebble-design-system': ('Q30637889', _C), 'jetbrains-web-ui': ('Q1688472', _C),
 'jetbrains-ring-ui': ('Q1688472', _C), 'lexicon': ('Q56525286', _C), 'duet': ('Q11879982', _C), 'liquid': ('Q156959', _C), 'mixpanel-ds': ('Q25048114', _C), 'mongodb-design-system': ('Q4546965', _C),
 'fuse': ('Q1544413', _C), 'radius': ('Q17137639', _C), 'newskit': ('Q1105124', _C), 'mesh-design-system': ('Q7024171', _C), 'tractie': ('Q23076', _C), 'nulogy-design-system': ('Q7069013', _C),
 'blueprint': ('Q2047336', _C), 'bolt-design-system': ('Q7160600', _C), 'quicken-loans-spark-design-system': ('Q2123099', _C), 'rambler': ('Q1758666', _C), 'cedar': ('Q3414933', _C),
 'rei-cedar': ('Q3414933', _C), 'rendition': ('Q65926787', _C), 'lightning-design-system': ('Q941127', _C), 'salesforce-lightning-design-system': ('Q941127', _C), 'fiori': ('Q552581', _C),
 'fiori-fundamentals': ('Q552581', _C), 'sap-openui': ('Q552581', _C), 'scania-digital-design-system': ('Q219960', _C), 'braid-design-system': ('Q23680064', _C), 'seek-style-guide': ('Q23680064', _C),
 'sky-toolkit': ('Q918390', _C), 'skyscanner-backpack': ('Q1319169', _C), 'skyscanner-backpack-2': ('Q1319169', _C), 'starbucks-style-guide': ('Q37158', _C), 'studyportals-styleguide': ('Q16951546', _C),
 'thumbprint': ('Q7798846', _C), 'thumbtack-thumbprint': ('Q7798846', _C), 'portinari-ui': ('Q20823075', _C), 'portinari-ui-portinari-style': ('Q20823075', _C), 'paste': ('Q7858039', _C),
 'base-web': ('Q780442', _C), 'ustyle': ('Q7875959', _C), 'vimeo-design-system': ('Q156376', _C), 'clarity-design-system': ('Q11407', _C), 'clarity-vmware': ('Q11407', _C), 'volvo': ('Q215293', _C),
 'wise-design-system': ('Q7833987', _C), 'wonderbly-design-system': ('Q18712419', _C), 'microsoft-fluent-2': ('Q2283', _C), 'esri-calcite': ('Q1045778', _C), 'dropbox-scooter': ('Q15589464', _C),
 'hedwig-design-system': ('Q1815701', _C), 'power-home-remodeling-playbook': ('Q7236330', _C), 'brainly-style-guide-2': ('Q16971795', _C), 'eos-design-system-eos-ds': ('Q14594782', _C),
 'alfa-feather-arui-feather': ('Q1377835', _C), 'gestalt': ('Q96095585', _C), 'siemens-ix': ('Q81230', _C), 'gel': ('Q2031726', _C), 'orbit': ('Q14890229', _C), 'pie': ('Q1359435', _C),
 'finastra-design-system': ('Q1939341', _C), 'momentum-design-system': ('Q498944', _C), 'aon-design-system': ('Q739518', _C), 'wordpress-com-design-handbook': ('Q2872634', _C), 'skin': ('Q58024', _C),
 'pandaui': ('Q2289843', _C), 'nova': ('Q1131131', _C), 'priceline-priceline-one': ('Q7242653', _C), 'priceline-priceline-one-2': ('Q7242653', _C), 'basis-design-system': ('Q60749262', _C),
 'frontier': ('Q3066228', _N), 'pharos': ('Q6094538', _N),
 'cfpb-design-manual': ('Q1091543', _P), 'aurora-design-system': ('Q422404', _P), 'uspto-ui-design-library': ('Q1459541', _P), 'astro': ('Q55088961', _P), 'usa-jobs-design-system': ('Q7865747', _P),
 'designsystemet': ('Q82731642', _P), 'altinn-design-system': ('Q11957606', _P), 'altinn-components': ('Q11957606', _P), 'kolibri-public-ui': ('Q23786362', _P),
 'transport-for-west-midlands': ('Q7985947', _PL), 'bold-design-system': ('Q1851075', _E),
 'chakra-ui': ('Q133980005', _O), 'semantic-ui': ('Q96276859', _O),
}

# third round: rows whose label was inherited from the v27 file (category_basis = organisation_name_review)
SEARCH_NAME.update({
 'spectrum': 'Adobe', 'human-interface-guidelines': 'Apple Inc.', 'arbetsformedlingen-design-system': 'Swedish Public Employment Service', 'atlassian-design-system': 'Atlassian',
 'brand-estonia': 'Enterprise Estonia', 'material-2': 'Google', 'ibm-design-language': 'IBM', 'it-designers-italy': 'Agenzia per l\'Italia Digitale', 'fluent': 'Microsoft',
 'digital-agency-design-system-dads': 'Digital Agency', 'gov-br-design-system': 'Federal government of Brazil', 'poncho': 'Government of Argentina',
 'nl-design-system': 'Government of the Netherlands', 'rijkshuisstijl-central-government-visual-identity': 'Government of the Netherlands',
 'styleguide-der-bundesregierung': 'Federal Cabinet of Germany', 'kern-ux-designsystem': 'Federal Cabinet of Germany', 'designsystem-der-berliner-verwaltung': 'Senate of Berlin',
 'suomi-fi-design-system': 'Digital and Population Data Services Agency', 'united-states-city-of-chicago-chicago-design-system': 'Chicago', 'guia-de-estilos-y-plantillas': 'Córdoba',
 'utrecht-design-system-wip': 'Utrecht', 'diia': 'Ministry of Digital Transformation of Ukraine', 'unicef-design-system': 'UNICEF', 'hse-design-system-service-manual': 'Health Service Executive',
 'gov-cy-unified-design-system': 'Government of Cyprus', 'cod-design-system': 'Detroit', 'design-system-amsterdam': 'Amsterdam', 'city-of-toronto-web-design-system': 'Toronto',
 'red-cross-design-system': 'British Red Cross', 'dataviz-styleguide-unhcr': 'United Nations High Commissioner for Refugees', 'undataforum-tokens-undataforum-tokens': 'United Nations World Data Forum',
 'b-c-web-components-bcgov-design-system-web-components': 'Government of British Columbia', 'sistema-de-diseno-zaragoza-componentes': 'Zaragoza', 'basel-stadt-design-system': 'Basel-Stadt',
 'eufemia': 'DNB ASA', 'green-design-system': 'Skandinaviska Enskilda Banken', 'salt-design-system': 'JPMorgan Chase', 'swedbank-pay-design-guide': 'Swedbank', 'bank-of-canada-design-system': 'Bank of Canada',
 'taiga-ui': 'T-Bank', 'plasma': 'Sberbank', 'core-components': 'Alfa-Bank', 'vienna-ui': 'Raiffeisenbank Russia', 'admiral-design-system': 'VTB Bank', 'revolut-ui-kit': 'Revolut',
 'sapphire-design-system': 'Danske Bank', 'galatea': 'Banco Sabadell', 'visa-product-design-system': 'Visa Inc.', 'coinbase-design-system': 'Coinbase', 'porsche-design-system': 'Porsche',
 'skoda-flow': 'Škoda Auto', 'seat-cupra-ui-kit': 'SEAT, S.A.', 'volvo-experience-system': 'AB Volvo', 'lakefront': 'Toyota Research Institute', 'michelin-design-system': 'Michelin', 'renault-design-system': 'Renault',
})

# third round decisions (labels inherited from v27; the reviewed entity confirms or refines the label)
_I = 'international_org'
REVIEW.update({
 'spectrum': ('Q11463', _C), 'human-interface-guidelines': ('Q312', _C), 'arbetsformedlingen-design-system': ('Q3440237', _P), 'atlassian-design-system': ('Q757307', _C), 'material-2': ('Q95', _C),
 'ibm-design-language': ('Q37156', _C), 'fluent': ('Q2283', _C), 'digital-agency-design-system-dads': ('Q107291492', _P), 'gov-br-design-system': ('Q5440531', _P), 'poncho': ('Q8508468', _P),
 'nl-design-system': ('Q4310949', _P), 'rijkshuisstijl-central-government-visual-identity': ('Q4310949', _P), 'designsystem-der-berliner-verwaltung': ('Q540130', _P),
 'suomi-fi-design-system': ('Q56402627', _P), 'united-states-city-of-chicago-chicago-design-system': ('Q1297', _PL), 'guia-de-estilos-y-plantillas': ('Q44210', _PL), 'utrecht-design-system-wip': ('Q803', _PL),
 'diia': ('Q71327814', _P), 'unicef-design-system': ('Q740308', _I), 'hse-design-system-service-manual': ('Q5690681', _P), 'gov-cy-unified-design-system': ('Q19358292', _P),
 'b-c-web-components-bcgov-design-system-web-components': ('Q30295427', _P), 'sistema-de-diseno-zaragoza-componentes': ('Q10305', _PL), 'basel-stadt-design-system': ('Q12172', _P),
 'eufemia': ('Q80788', _C), 'green-design-system': ('Q975655', _C), 'salt-design-system': ('Q192314', _C), 'swedbank-pay-design-guide': ('Q1145493', _C), 'bank-of-canada-design-system': ('Q806703', _P),
 'taiga-ui': ('Q4457878', _C), 'plasma': ('Q205012', _C), 'core-components': ('Q1377835', _C), 'visa-product-design-system': ('Q328840', _C), 'coinbase-design-system': ('Q16972754', _C),
 'porsche-design-system': ('Q40993', _C), 'skoda-flow': ('Q29637', _C), 'volvo-experience-system': ('Q163810', _C), 'michelin-design-system': ('Q151107', _C), 'renault-design-system': ('Q6686', _C),
 'styleguide-der-bundesregierung': ('Q313827', _P), 'cod-design-system': ('Q12439', _PL), 'design-system-amsterdam': ('Q9899', _PL), 'city-of-toronto-web-design-system': ('Q172', _PL),
 'red-cross-design-system': ('Q4970966', _N), 'admiral-design-system': ('Q1549389', _C), 'revolut-ui-kit': ('Q22908307', _C), 'sapphire-design-system': ('Q1636974', _C), 'galatea': ('Q762330', _C),
 'seat-cupra-ui-kit': ('Q188217', _C),
})
