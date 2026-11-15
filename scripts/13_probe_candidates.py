"""Task 2 (v29): mechanical check of candidate bank / financial-services design systems before any row is added.

For each candidate: HTTP probe of the URL (status + <title>), npm registry lookup, anonymous git ls-remote of the repository.
A candidate is eligible for the dataset only if at least one of these is positive; guessed URLs that do not
answer are dropped and listed in work/bank_candidates_checked.json as rejected.

Usage: python3 scripts/13_probe_candidates.py [banks|cars]
"""
import json, re, subprocess, os, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from common import *

BROWSER = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36', 'Accept': 'text/html,*/*;q=0.8', 'Accept-Language': 'en'}

# organisation | system | url | npm package | repository | industry
CANDIDATES = [
 ('DNB', 'Eufemia', 'https://eufemia.dnb.no/', '@dnb/eufemia', 'dnbexperience/eufemia', 'banking'),
 ('SEB', 'Green Design System', 'https://sebgroup.github.io/green/', '@sebgroup/green-core', 'seb-oss/green', 'banking'),
 ('J.P. Morgan', 'Salt Design System', 'https://www.saltdesignsystem.com/', '@salt-ds/core', 'jpmorganchase/salt-ds', 'banking'),
 ('Swedbank Pay', 'Swedbank Pay Design Guide', 'https://design.swedbankpay.com/', '@swedbankpay/design-guide', 'SwedbankPay/design.swedbankpay.com', 'banking'),
 ('Bank of Canada', 'Bank of Canada Design System', 'https://design.bankofcanada.ca/', '', '', 'banking'),
 ('Virgin Money', 'Virgin Money Design', 'https://design.virginmoney.com/', '', '', 'banking'),
 ('T-Bank (Tinkoff)', 'Taiga UI', 'https://taiga-ui.dev/', '@taiga-ui/core', 'taiga-family/taiga-ui', 'banking'),
 ('Sber', 'Plasma', 'https://plasma.sberdevices.ru/', '@salutejs/plasma-ui', 'salute-developers/plasma', 'banking'),
 ('Alfa-Bank', 'Core Components', 'https://core-ds.github.io/core-components/', '@alfalab/core-components', 'core-ds/core-components', 'banking'),
 ('Raiffeisenbank', 'Vienna UI', 'https://github.com/Raiffeisen-DGTL/ViennaUI', 'vienna-ui', 'Raiffeisen-DGTL/ViennaUI', 'banking'),
 ('VTB', 'Admiral Design System', 'https://admiralds.github.io/react-ui/', '@admiral-ds/react-ui', 'AdmiralDS/react-ui', 'banking'),
 ('Revolut', 'Revolut UI Kit', 'https://www.npmjs.com/package/@revolut/ui-kit', '@revolut/ui-kit', '', 'banking'),
 ('Societe Generale', 'SG Bootstrap', 'https://sgwt.github.io/sg-bootstrap/', '@sg-bootstrap/core', 'societe-generale/sg-bootstrap', 'banking'),
 ('Lansforsakringar', 'LFUI', 'https://lf-digitala-kanaler.github.io/lfui-components/', 'lfui-components', 'LF-Digitala-Kanaler/lfui-components', 'banking'),
 ('Bancolombia', 'Sistema de Diseno Bancolombia', 'https://github.com/bancolombia/design-system', '@bancolombia/design-system-web', 'bancolombia/design-system', 'banking'),
 ('Visa', 'Visa Product Design System', 'https://design.visa.com/', '@visa/nova-react', 'visa/visa-product-design-system', 'financial_services_other'),
 ('Coinbase', 'Coinbase Design System', 'https://cds.coinbase.com/', '@coinbase/cds-web', 'coinbase/cds', 'financial_services_other'),
 # guessed or second-hand URLs: kept only if they answer
 ('Citizens', 'Citizens Design System', 'https://design.citizensbank.com/', '', '', 'banking'),
 ('UniCredit', 'Bricks', 'https://bricks.unicredit.eu/', '', '', 'banking'),
 ('Banc Sabadell', 'Galatea', 'https://galatea.bancsabadell.com/', '', '', 'banking'),
 ('Rabobank', 'Rabobank Design System', 'https://rabobank.design/', '', '', 'banking'),
 ('Lloyds Banking Group', 'Constellation', 'https://constellation.lloydsbankinggroup.com/', '', '', 'banking'),
 ('Danske Bank', 'Danske Bank Design System', 'https://design.danskebank.com/', '', '', 'banking'),
 ('Scotiabank', 'Canvas', 'https://canvas.scotiabank.com/', '', '', 'banking'),
 ('TD', 'Emerald', 'https://emerald.td.com/', '', '', 'banking'),
 ('Desjardins', 'Desjardins Design System', 'https://dsd.desjardins.com/', '', '', 'banking'),
 ('Standard Bank', 'Standard Bank Design System', 'https://design.standardbank.co.za/', '', '', 'banking'),
 ('OP Financial Group', 'OP Design System', 'https://design.op.fi/', '', '', 'banking'),
 ('Nordea', 'Nordea Design System', 'https://design.nordea.com/', '', '', 'banking'),
 ('BBVA', 'BBVA Design System', 'https://design.bbva.com/', '', '', 'banking'),
 ('ABN AMRO', 'ABN AMRO Design System', 'https://design.abnamro.com/', '', '', 'banking'),
 ('Commonwealth Bank', 'CommBank Design System', 'https://design.commbank.com.au/', '', '', 'banking'),
 ('NatWest', 'NatWest Design System', 'https://design.natwest.com/', '', '', 'banking'),
 ('Barclays', 'Barclays Design System', 'https://design.barclays.com/', '', '', 'banking'),
 ('Nubank', 'NuDS', 'https://nubank.design/', '', '', 'banking'),
 ('Monzo', 'Monzo Design System', 'https://monzo.design/', '', '', 'banking'),
 ('Capital One', 'Gravity', 'https://design.capitalone.com/', '', '', 'banking'),
 ('U.S. Bank', 'Shield', 'https://design.usbank.com/', '', '', 'banking'),
 ('Erste Group', 'George Design System', 'https://gds.george-labs.com/', '', '', 'banking'),
 ('Nationwide Building Society', 'Nationwide Design System', 'https://design.nationwide.co.uk/', '', '', 'banking'),
 ('Bank of England', 'Bank of England Design System', 'https://design.bankofengland.co.uk/', '', '', 'banking'),
 ('Mastercard', 'Mastercard Design System', 'https://design.mastercard.com/', '', '', 'financial_services_other'),
 ('American Express', 'American Express DLS', 'https://www.npmjs.com/package/@americanexpress/dls', '@americanexpress/dls', 'americanexpress/dls', 'financial_services_other'),
 ('Klarna', 'Klarna Design System', 'https://design.klarna.com/', '', '', 'banking'),
 ('Starling Bank', 'Starling Design System', 'https://design.starlingbank.com/', '', '', 'banking'),
 ('BNP Paribas', 'BNP Paribas Design System', 'https://design.bnpparibas.com/', '', '', 'banking'),
 ('Credit Agricole', 'Credit Agricole Design System', 'https://design.credit-agricole.com/', '', '', 'banking'),
 ('KBC', 'KBC Design System', 'https://design.kbc.com/', '', '', 'banking'),
 ('Triodos Bank', 'Triodos Design System', 'https://design.triodos.com/', '', '', 'banking'),
 ('Itau', 'Itau Design System', 'https://design.itau.com.br/', '', '', 'banking'),
]


CARS = [
 ('Porsche', 'Porsche Design System', 'https://designsystem.porsche.com/', '@porsche-design-system/components-js', 'porsche-design-system/porsche-design-system', 'automotive'),
 ('Audi', 'Audi UI React', 'https://react.ui.audi/', '@audi/audi-ui-react', '', 'automotive'),
 ('BMW Group', 'Density Design System', 'https://density.bmwgroup.com/', '@bmw-ds/components', '', 'automotive'),
 ('Mercedes-Benz', 'Mercedes-Benz Design System', 'https://designsystem.mercedes-benz.com/', '@mercedes-benz/design-system', 'mercedes-benz/design-system', 'automotive'),
 ('Mercedes-Benz.io', 'Workbench', 'https://workbench.mercedes-benz.com/', '@workbench/core', '', 'automotive'),
 ('Volkswagen', 'Volkswagen Group UI', 'https://groupui.vwapps.io/', '@group-ui/group-ui-react', '', 'automotive'),
 ('Volkswagen', 'OneHub Components', 'https://www.npmjs.com/package/@volkswagen-onehub/components-core', '@volkswagen-onehub/components-core', '', 'automotive'),
 ('Skoda Auto', 'Skoda Flow', 'https://skodaflow.com/', '@skodaflow/web-library', '', 'automotive'),
 ('SEAT / CUPRA', 'SEAT CUPRA Design System', 'https://www.npmjs.com/package/@cupra/ui-kit', '@cupra/ui-kit', 'seatcode/ds-ui', 'automotive'),
 ('Volvo Cars', 'Volvo Cars Design System (CSS)', 'https://developer.volvocars.com/design-system/web/', '@volvo-cars/css', 'volvo-cars/design-system-web', 'automotive'),
 ('Volvo Group', 'Volvo Group Design System', 'https://designsystem.volvogroup.com/', '', '', 'automotive'),
 ('Toyota Research Institute', 'Lakefront', 'https://toyota-research-institute.github.io/lakefront/', '@toyota-research-institute/lakefront', 'ToyotaResearchInstitute/lakefront', 'automotive'),
 ('Michelin', 'Michelin Design System', 'https://designsystem.michelin.com/', '@michelin/theme', '', 'automotive'),
 ('Polestar', 'Polestar UI', 'https://www.npmjs.com/package/@polestar/component-warehouse-react', '@polestar/component-warehouse-react', '', 'automotive'),
 ('Renault Group', 'Renault Design System', 'https://design.renault.com/', '', '', 'automotive'),
 ('Ford', 'Ford Design System', 'https://design.ford.com/', '', '', 'automotive'),
 ('General Motors', 'GM Design System', 'https://design.gm.com/', '', '', 'automotive'),
 ('Toyota', 'Toyota Design System', 'https://design.toyota.com/', '', '', 'automotive'),
 ('Honda', 'Honda Design System', 'https://design.honda.com/', '', '', 'automotive'),
 ('Nissan', 'Nissan Design System', 'https://design.nissan.com/', '', '', 'automotive'),
 ('Hyundai', 'Hyundai Design System', 'https://design.hyundai.com/', '', '', 'automotive'),
 ('Kia', 'Kia Design System', 'https://design.kia.com/', '', '', 'automotive'),
 ('Tesla', 'Tesla Design System', 'https://design.tesla.com/', '', '', 'automotive'),
 ('Stellantis', 'Stellantis Design System', 'https://design.stellantis.com/', '', '', 'automotive'),
 ('Jaguar Land Rover', 'JLR Design System', 'https://design.jaguarlandrover.com/', '', '', 'automotive'),
 ('Mazda', 'Mazda Design System', 'https://design.mazda.com/', '', '', 'automotive'),
 ('Subaru', 'Subaru Design System', 'https://design.subaru.com/', '', '', 'automotive'),
 ('MAN Truck & Bus', 'MAN Design System', 'https://designsystem.man/', '', '', 'automotive'),
 ('Daimler Truck', 'Daimler Truck Design System', 'https://designsystem.daimlertruck.com/', '', '', 'automotive'),
 ('Rivian', 'Rivian Design System', 'https://design.rivian.com/', '', '', 'automotive'),
 ('Bosch', 'Bosch Design System', 'https://design.bosch.com/', '', '', 'automotive'),
 ('Continental', 'Continental Design System', 'https://design.continental.com/', '', '', 'automotive'),
 ('Opel', 'Opel Design System', 'https://design.opel.com/', '', '', 'automotive'),
 ('Peugeot', 'Peugeot Design System', 'https://design.peugeot.com/', '', '', 'automotive'),
 ('BYD', 'BYD Design System', 'https://design.byd.com/', '', '', 'automotive'),
 ('Lucid', 'Lucid Design System', 'https://design.lucidmotors.com/', '', '', 'automotive'),
 ('Ferrari', 'Ferrari Design System', 'https://design.ferrari.com/', '', '', 'automotive'),
 ('Harley-Davidson', 'Harley-Davidson Design System', 'https://design.harley-davidson.com/', '', '', 'automotive'),
]


def probe(url):
    import urllib.request, urllib.error
    try:
        req = urllib.request.Request(url, headers=BROWSER)
        with urllib.request.urlopen(req, timeout=25) as resp:
            body = resp.read(300000).decode('utf-8', 'ignore')
            m = re.search(r'<title[^>]*>(.*?)</title>', body, re.I | re.S)
            return str(resp.status), (m.group(1).strip()[:120] if m else ''), resp.geturl()
    except urllib.error.HTTPError as e:
        return str(e.code), '', url
    except Exception as e:
        return 'ERR:' + type(e).__name__, '', url


def npm(pkg):
    if not pkg:
        return ''
    st, txt = http_get('https://registry.npmjs.org/' + urllib.parse.quote(pkg, safe='@') + '/latest', max_bytes=3_000_000)
    if st != 200:
        return f'missing({st})'
    d = json.loads(txt)
    rep = d.get('repository')
    return f"{d.get('version')} | license={d.get('license')} | repo={(rep or {}).get('url', '') if isinstance(rep, dict) else rep} | home={d.get('homepage', '')}"


def git(repo):
    if not repo:
        return ''
    p = subprocess.run(['git', 'ls-remote', '--symref', f'https://github.com/{repo}.git', 'HEAD'], capture_output=True, text=True, timeout=60,
                       env=dict(os.environ, GIT_TERMINAL_PROMPT='0'))
    return 'readable' if p.returncode == 0 and 'ref:' in p.stdout else 'not_readable'


def one(c):
    org, name, url, pkg, repo, ind = c
    st, title, final = probe(url)
    return {'organisation': org, 'design_system': name, 'url': url, 'npm_package': pkg, 'repo': repo, 'industry': ind,
            'http': st, 'title': title, 'final_url': final, 'npm': npm(pkg), 'git': git(repo), 'check_date': CHECK_DATE}


def main():
    import sys
    batch = sys.argv[1] if len(sys.argv) > 1 else 'banks'
    cands = {'banks': CANDIDATES, 'cars': CARS}[batch]
    with ThreadPoolExecutor(10) as ex:
        res = list(ex.map(one, cands))
    save_json(res, {'banks': 'bank_candidates_checked.json', 'cars': 'car_candidates_checked.json'}[batch])
    for r in res:
        print(f"{r['http']:>14} | {r['organisation'][:22]:22} | {r['url'][:48]:48} | npm: {r['npm'][:70]} | git: {r['git']} | {r['title'][:50]}")


if __name__ == '__main__':
    main()
