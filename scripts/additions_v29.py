"""Rows added in v29 (task: banks and financial institutions with a publicly available design system).

Every entry passed scripts/13_probe_candidates.py on 2026-11-14: its URL answered with HTTP 200 and a matching
page title, or its npm package exists in the registry. Candidates that failed (guessed URLs that do not resolve,
a design-team blog, a security-placeholder package) are listed in REJECTED with the reason and are not rows.

Fields: organisation, design_system, url, npm_package, repository candidate, industry, in_scope
"""
ADDITIONS = [
 ('DNB', 'Eufemia', 'https://eufemia.dnb.no/', '@dnb/eufemia', 'dnbexperience/eufemia', 'banking'),
 ('SEB', 'Green Design System', 'https://seb.io/', '@sebgroup/green-core', 'seb-oss/green', 'banking'),
 ('J.P. Morgan', 'Salt Design System', 'https://www.saltdesignsystem.com/', '@salt-ds/core', 'jpmorganchase/salt-ds', 'banking'),
 ('Swedbank Pay', 'Swedbank Pay Design Guide', 'https://design.swedbankpay.com/', '@swedbankpay/design-guide', 'SwedbankPay/design.swedbankpay.com', 'banking'),
 ('Bank of Canada', 'Bank of Canada Design System', 'https://design.bankofcanada.ca/', '', '', 'banking'),
 ('T-Bank (Tinkoff)', 'Taiga UI', 'https://taiga-ui.dev/', '@taiga-ui/core', 'taiga-family/taiga-ui', 'banking'),
 ('Sber', 'Plasma', 'https://plasma.sberdevices.ru/', '@salutejs/plasma-ui', 'salute-developers/plasma', 'banking'),
 ('Alfa-Bank', 'Core Components', 'https://core-ds.github.io/core-components/', '@alfalab/core-components', 'core-ds/core-components', 'banking'),
 ('Raiffeisenbank', 'Vienna UI', 'https://github.com/Raiffeisen-DGTL/ViennaUI', 'vienna-ui', 'Raiffeisen-DGTL/ViennaUI', 'banking'),
 ('VTB', 'Admiral Design System', 'https://admiralds.github.io/react-ui/', '@admiral-ds/react-ui', 'AdmiralDS/react-ui', 'banking'),
 ('Revolut', 'Revolut UI Kit', 'https://www.npmjs.com/package/@revolut/ui-kit', '@revolut/ui-kit', '', 'banking'),
 ('Danske Bank', 'Sapphire Design System', 'https://www.npmjs.com/package/@danske/sapphire-react', '@danske/sapphire-react', '', 'banking'),
 ('Banc Sabadell', 'Galatea', 'https://galatea.bancsabadell.com/', '', '', 'banking'),
 ('Visa', 'Visa Product Design System', 'https://design.visa.com/', '@visa/nova-react', 'visa/nova-react', 'financial_services_other'),
 ('Coinbase', 'Coinbase Design System', 'https://cds.coinbase.com/', '@coinbase/cds-web', 'coinbase/cds', 'financial_services_other'),
]

REJECTED = [
 ('Virgin Money', 'https://design.virginmoney.com/', 'design-team site (Team, Principles, Stories); no component documentation'),
 ('Nubank', 'https://nubank.design/', 'blog archive "Building Nubank"; the design system itself is not published'),
 ('Goldman Sachs', '@gs-ux-uitoolkit-react/core', 'npm name is a security placeholder (0.0.1-security); the system stays a catalog row via design.gs.com'),
 ('Societe Generale', 'https://sgwt.github.io/sg-bootstrap/', 'URL 404, package and repository not found'),
 ('Lansforsakringar', 'lfui-components', 'URL 404, package and repository not found'),
 ('Bancolombia', 'bancolombia/design-system', 'repository not readable, package not found'),
 ('American Express', '@americanexpress/dls', 'package and repository not found'),
 ('Citizens; UniCredit; Rabobank; Lloyds; Scotiabank; TD; Desjardins; Standard Bank; OP; Nordea; BBVA; ABN AMRO; Commonwealth Bank; NatWest; Barclays; Monzo; Capital One; U.S. Bank; Erste; Nationwide; Bank of England; Mastercard; Klarna; Starling; BNP Paribas; Credit Agricole; KBC; Triodos; Itau',
  'guessed design.<bank> host names', 'no public design-system site found: the guessed hosts do not resolve; these banks describe their systems only in articles and case studies'),
]

# Existing rows whose organisation is a bank or another financial institution (review of the organisation, 2026-11-14)
INDUSTRY_EXISTING = {
 'flame-design-system': 'banking', 'goldman-sachs-design-system': 'banking', 'lion': 'banking', 'basis-design-system': 'financial_services_other',
 'monzo-tone-of-voice': 'banking', 'sparebank-1-designsystem': 'banking', 'gel': 'banking', 'wise-design-system': 'financial_services_other',
 'alfa-feather-arui-feather': 'banking', 'the-loop-design-system': 'banking', 'nedbank-design-system': 'banking',
 'backbase-design-system': 'financial_services_other', 'morningstar-design-system': 'financial_services_other',
 'cfpb-design-manual': 'financial_services_other', 'ant-design': 'financial_services_other', 'finastra-design-system': 'financial_services_other',
}
