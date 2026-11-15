"""v33: targeted evidence audit of component counts (AI-assisted, performed by Claude on 2026-11-15).

This is NOT a representative or independent validation. Records were chosen on purpose: the two thesis case studies,
the three records criticised in the external review of v30 (Amplify UI, Garden, Diia), small and large counts,
different package structures (folders, export names, CSS partials, JSON schemas) and counts marked as rough.
Every revised count lists the counted names, so it can be checked again against the package version named.

REVISED   slug -> (package, version, list of counted names, unit, exclusions, ambiguity)
WITHDRAWN slug -> reason (value removed from component_count_package; the record keeps the reason in component_count_note)
KEPT      slug -> (unit, evidence, ambiguity) for audited counts that stand as they are
"""
REVISED = {
 'amplify-ui': ('@aws-amplify/ui-react', '6.15.7',
    'Accordion AccountSettings Alert Authenticator Autocomplete Avatar Badge Breadcrumbs Button Card CheckboxField Collection Divider DropZone Fieldset Flex Grid Heading '
    'HighlightMatch Icon Image Input Label Link Loader Menu Message Pagination PasswordField PhoneNumberField Placeholder RadioGroupField Rating ScrollView SearchField '
    'SelectField SliderField StepperField SwitchField Table Tabs Text TextAreaField TextField ToggleButton View VisuallyHidden',
    'export names of dist/types/index.d.ts, one documented component = one name',
    'ButtonGroup into Button; Checkbox into CheckboxField; Radio into RadioGroupField; MenuButton and MenuItem into Menu; Table* parts into Table; ToggleButtonGroup into ToggleButton; '
    'FieldGroupIconButton (internal building block, no documentation page) and ComponentPropsToStyleProps* (utilities) excluded',
    'The documentation (ui.docs.amplify.aws/react/components, read 2026-11-15) lists 45 primitives; this package also exports two connected components (Authenticator, AccountSettings). '
    'Other connected components (Storage, Geo, Face Liveness, In-App Messaging) ship in separate packages and are not in this count, so it does not cover the whole system.'),
 'sumup-circuit-ui': ('@sumup-oss/circuit-ui', '12.6.0',
    'ActionMenu Anchor AspectRatio Avatar Badge Body Button ButtonGroup Calendar Callout Card Carousel Checkbox CheckboxGroup ComparisonTable Compact Display Hamburger Headline Hr Image '
    'Input List Modal NotificationBanner NotificationFullscreen NotificationInline Numeral Pagination Popover ProgressBar RadioButtonGroup Select SelectorGroup SideNavigation SkipLink '
    'Spinner Status Table Tabs Tag TextArea TierIndicator Timestamp Toggle Toggletip Tooltip TopNavigation',
    'export names of the main entry, the rule of the original note applied to the names that exist in this version',
    'all *Input variants (Autocomplete, Color, Currency, Date, Image, Percentage, PhoneNumber, Search) into Input; CloseButton and IconButton into Button; NotificationModal into Modal; '
    'CardHeader/CardFooter into Card; CarouselComposer/CarouselPagination into Carousel; ListItem/ListItemGroup into List; Tab/TabList/TabPanel into Tabs; Step (headless primitive) and SumUpLogo (brand asset) excluded',
    'The original value 77 exceeds the number of component-like names exported by the main entry of this version, and the original note names internal parts '
    '(FieldLabel, SortArrow, StackItem, DateSegment) that are not exports of the main entry, so it was taken from a wider file set than its stated unit; it is replaced. '
    'Whether Step and SumUpLogo count is a judgement call (+2 at most).'),
 'wikimedia-codex': ('@wikimedia/codex', '2.8.0',
    'Accordion Button ButtonGroup Card Checkbox ChipInput Combobox Dialog Field Image InfoChip Label Lookup Menu MenuButton Message MultiselectLookup Popover ProgressBar ProgressIndicator '
    'Radio SearchInput Select Table Tabs TextArea TextInput Thumbnail Toast ToggleButton ToggleButtonGroup ToggleSwitch Tooltip TypeaheadSearch',
    'Cdx* component exports of the main entry, prefix omitted',
    'MenuItem into Menu; Tab into Tabs; ToastContainer into Toast; SearchResultTitle into TypeaheadSearch; data types and constants (MenuItemData, TableColumn, ...) excluded',
    'The original value 36 was made without a saved list; the difference of 2 cannot be traced. ButtonGroup and ToggleButtonGroup are counted because Codex documents them as components of their own.'),
}
WITHDRAWN = {
 'monday-vibe': 'the count covered only the names exported directly by dist/index.d.ts; the type entry re-exports most components through "export *" lines that were not followed, '
                'and the package has 57 folders under dist/components. The value 11 is an undercount and no defensible recount was made',
 'altinn-components': 'the original note calls the value a rough estimate not reviewed line by line (249 exports, 114 name families, 89 after removing parts by hand); '
                      'the decisions were not saved and the package exports 222 component-like names, so the value cannot be reproduced',
 'power-home-remodeling-playbook': 'the value counts JSON schemas in dist/ai/kits; the original note states that not every schema is a UI component, so the unit is not a component count',
 'pluralsight-design-system-ps-design-system-core': 'the package holds only tokens and layout modules; the system publishes its components in other @pluralsight/ps-design-system-* packages, '
                      'so 0 is correct for this package but says nothing about the components of the system',
}
KEPT = {
 'gov-uk-design-system': ('folders in dist/govuk/components of govuk-frontend 6.6.0, one folder = one component', 'folder list in thesis_values_govuk_carbon.md',
                          'none for the package unit; the site documents 37 pages (hint and label have no page; input is the page text-input)'),
 'carbon-design-system': ('component families of @carbon/react 1.120.0 from the 123 folders of lib/components', 'decision per folder in scripts/04_carbon_manual_count.py',
                          'merging rules (Fluid*, *Item, *Group, *Skeleton, button variants) are a choice; the site lists 42 component pages'),
 'mantine': ('export names of @mantine/core 9.8.0 reviewed one by one', 'list in scripts/27_manual_counts_v32.py', 'large package; layout primitives are counted'),
 'auth0-styleguide-react-components': ('folders in lib/ of @auth0/styleguide-react-components 1.0.4', 'folder list in component_count_audit.csv',
                                       'SidebarItem and SidebarSubitem merged into Sidebar'),
 'ray': ('folders in src/components of @wework/ray-core 1.16.9', 'folder list in component_count_audit.csv', 'radio-checkbox and radio-pill counted separately'),
 'vanilla-framework': ('SCSS _patterns_* partials of vanilla-framework 4.61.0', 'none saved',
                       'CSS-only package; partials are not components; confidence low, so excluded from the eligible component subset by rule'),
 'garden': ('no count', 'npm mapping rejected (no stable single package; v9 is split into @zendeskgarden/react-* packages)',
            'not counted; the documentation shows at least 40 component pages, but the full navigation could not be read'),
 'diia': ('no count', 'automatic result 303 withdrawn (protobuf and type definitions, no UI implementation); row out of scope', 'none'),
}
