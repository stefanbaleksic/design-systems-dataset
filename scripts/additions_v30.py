"""Rows added in v30 (task: car manufacturers and automotive brands with a publicly available design system).

Every entry passed `scripts/13_probe_candidates.py cars` on 2026-11-14 (URL answered with a matching title, or the
npm package exists). Candidates that failed are listed in REJECTED_V30 with the reason and are not rows.

Fields: organisation, design_system, url, npm_package, repository candidate, industry
"""
ADDITIONS_V30 = [
 ('Porsche', 'Porsche Design System', 'https://designsystem.porsche.com/', '@porsche-design-system/components-js', 'porsche-design-system/porsche-design-system', 'automotive'),
 ('Skoda Auto', 'Skoda Flow', 'https://www.npmjs.com/package/@skodaflow/web-library', '@skodaflow/web-library', '', 'automotive'),
 ('SEAT / CUPRA', 'SEAT CUPRA UI Kit', 'https://www.npmjs.com/package/@cupra/ui-kit', '@cupra/ui-kit', '', 'automotive'),
 ('Volvo Group', 'Volvo Experience System', 'https://www.volvogroup.com/experiencesystem/en/', '', '', 'automotive'),
 ('Toyota Research Institute', 'Lakefront', 'https://github.com/ToyotaResearchInstitute/lakefront', '@toyota-research-institute/lakefront', 'ToyotaResearchInstitute/lakefront', 'automotive'),
 ('Michelin', 'Michelin Design System', 'https://designsystem.michelin.com/', '@michelin/theme', '', 'automotive'),
 ('Renault Group', 'Renault Design System', 'https://design.renault.com/', '', '', 'automotive'),
]

REJECTED_V30 = [
 ('General Motors', 'https://design.gm.com/', 'the page answers with the title "Human Interface Guidelines" but its content is rendered by JavaScript and could not be read; not added because scope could not be verified'),
 ('BMW Group', '@bmw-ds/components', 'npm name is a security placeholder (0.0.1-security); no public site found'),
 ('Audi', '@audi/audi-ui-react / react.ui.audi', 'package and site not found; Audi stays in the dataset through its two existing rows'),
 ('Mercedes-Benz', 'designsystem.mercedes-benz.com, @mercedes-benz/design-system, @workbench/core', 'host does not resolve, packages and repository not found'),
 ('Volkswagen', '@group-ui/group-ui-react, @volkswagen-onehub/components-core', 'packages not found in the public registry'),
 ('Polestar', '@polestar/component-warehouse-react', 'package not found in the public registry'),
 ('Ford; Toyota; Honda; Nissan; Hyundai; Kia; Tesla; Stellantis; Jaguar Land Rover; Mazda; Subaru; MAN; Daimler Truck; Rivian; Bosch; Continental; Opel; Peugeot; BYD; Lucid; Ferrari; Harley-Davidson',
  'guessed design.<brand> host names', 'no public design-system site found at the guessed hosts; an npm registry search for each brand returned no official package'),
]

INDUSTRY_EXISTING_V30 = {
 'audi-ui': 'automotive', 'audi-ui-2': 'automotive', 'tegel': 'automotive', 'scania-digital-design-system': 'automotive', 'volvo': 'automotive',
}
ADD_NOTES_V30 = {
 'skoda-flow': 'url: no public documentation site was found; the row points to the npm package page. Licence: SKODA AUTO Library EULA.',
 'seat-cupra-ui-kit': 'url: no public documentation site was found; the row points to the npm package page. Licence: SEAT S.A. Library EULA.',
 'lakefront': 'industry: research institute of a car maker; the system is not the Toyota brand design system.',
 'michelin-design-system': 'industry: tyre manufacturer (automotive supplier).',
 'volvo-experience-system': 'industry: commercial vehicles (Volvo Group, not Volvo Cars).',
}
