# Values for the thesis: GOV.UK and Carbon

Dataset v33. Registry and repository values were read on 2026-11-14; the component pages of the two sites on 2026-11-15. Produced by `scripts/09_thesis_values.py` from the dataset rows and the evidence files.

| System | Measure | Value | Definition | Source | Date |
|---|---|---|---|---|---|
| GOV.UK Design System | component count: documented pages on the site | **37** | pages listed in the Components section of the system site, counted by hand; one page = one component | https://design-system.service.gov.uk/components/ (pages listed under Components, read 2026-11-15; govuk-frontend 6.6.0 was current. The package has 39 component folders: hint and label have no page of their own, and the page "Text input" is the folder input.) | 2026-11-15 |
| GOV.UK Design System | component count: package | **39** | method manual; Folders in dist/govuk/components (_index files excluded); one folder = one component. The Design System website documents 37 component pages: hint and label have a folder but no page of their own, and the folder "input" is the page "text-input". Counted on version 6.6.0. | https://registry.npmjs.org/govuk-frontend | 2026-11-14 |
| GOV.UK Design System | median days between stable npm releases | **24.5** | package govuk-frontend; stable versions only (x.y.z, no rc/beta/alpha/next suffix); period 2024-11-15 .. 2026-11-14 (730 days); median of the gaps between consecutive publish timestamps | https://registry.npmjs.org/govuk-frontend (time map) | 2026-11-14 |
| GOV.UK Design System | n stable releases used | **21** | stable versions published in 2024-11-15 .. 2026-11-14; the median is taken over n - 1 gaps; release_gap_eligible = yes (n >= 10) | https://registry.npmjs.org/govuk-frontend (time map) | 2026-11-14 |
| GOV.UK Design System | period | **2024-11-15 .. 2026-11-14** | observation window of the release measures |  | 2026-11-14 |
| GOV.UK Design System | share of releases on a day with another release | **0.19** | stable releases in the window published on a day that has more than one stable release |  | 2026-11-14 |
| GOV.UK Design System | release automation | **signal_detected** | see data dictionary; signals are listed in row_notes |  | 2026-11-14 |
| GOV.UK Design System | release status | **active** | active = last stable release within 365 days of the collection date |  | 2026-11-14 |
| GOV.UK Design System | for comparison: median, stable versions, all time | **26.1** | n = 88 versions, 2018-06-14 .. 2026-11-14 |  | 2026-11-14 |
| GOV.UK Design System | for comparison: median, all versions incl. prereleases, all time | **23.0** | n = 103 versions; NOT the dataset definition |  | 2026-11-14 |
| GOV.UK Design System | licence of the code | **MIT** | source npm_registry; status confirmed; conflict check no (npm field: MIT; repository file: MIT) | https://registry.npmjs.org/govuk-frontend/6.6.0 | 2026-11-14 |
| GOV.UK Design System | changelog file | **yes** | accepted only in the repository root or the main package; changelog_scope = root | https://github.com/alphagov/govuk-frontend/blob/a11bd3316363ab4702fcef81d6ce06a947c464ef/CHANGELOG.md | 2026-11-14 |
| GOV.UK Design System | latest package version | **6.6.0** | govuk-frontend, registry latest tag | https://registry.npmjs.org/govuk-frontend/6.6.0 | 2026-11-14 |
| GOV.UK Design System | dataset version | **v33** | row gov-uk-design-system; scope original_323; tier core |  | 2026-11-14 |
| GOV.UK Design System | collection dates | **2026-11-14; site pages 2026-11-15** | registry and repository data were read on the first date; the component pages of the site on the second |  |  |
| Carbon Design System | component count: documented pages on the site | **42** | pages listed in the Components section of the system site, counted by hand; one page = one component | https://carbondesignsystem.com/components/overview/components/ (entries of the Components navigation without the Overview entry, read 2026-11-15 (page last updated 2026-08-18); @carbon/react 1.120.0 was current on npm. The website repository (carbon-design-system/carbon-website, src/pages/components) has 43 component folders, the figure used earlier: the folder overflow-menu is not listed in the navigation. The overview page shows 41 tiles (one UI shell tile for three pages, plus a Multiselect tile that links into Dropdown).) | 2026-11-15 |
| Carbon Design System | component count: package | **51** | method manual; The 123 folders in lib/components, each with an explicit decision (scripts/04_carbon_manual_count.py): 51 counted, 54 merged into a parent (Fluid*, *Item, *Group, *Skeleton, button variants), 18 excluded (utilities, providers, items exported only as preview__/unstable_, deprecated). Counted on version 1.120.0. | https://registry.npmjs.org/@carbon/react | 2026-11-14 |
| Carbon Design System | median days between stable npm releases | **13.8** | package @carbon/react; stable versions only (x.y.z, no rc/beta/alpha/next suffix); period 2024-11-15 .. 2026-11-14 (730 days); median of the gaps between consecutive publish timestamps | https://registry.npmjs.org/@carbon/react (time map) | 2026-11-14 |
| Carbon Design System | n stable releases used | **63** | stable versions published in 2024-11-15 .. 2026-11-14; the median is taken over n - 1 gaps; release_gap_eligible = yes (n >= 10) | https://registry.npmjs.org/@carbon/react (time map) | 2026-11-14 |
| Carbon Design System | period | **2024-11-15 .. 2026-11-14** | observation window of the release measures |  | 2026-11-14 |
| Carbon Design System | share of releases on a day with another release | **0.03** | stable releases in the window published on a day that has more than one stable release |  | 2026-11-14 |
| Carbon Design System | release automation | **signal_detected** | see data dictionary; signals are listed in row_notes |  | 2026-11-14 |
| Carbon Design System | release status | **active** | active = last stable release within 365 days of the collection date |  | 2026-11-14 |
| Carbon Design System | for comparison: median, stable versions, all time | **12.9** | n = 186 versions, 2021-07-30 .. 2026-11-14 |  | 2026-11-14 |
| Carbon Design System | for comparison: median, all versions incl. prereleases, all time | **3.9** | n = 339 versions; NOT the dataset definition |  | 2026-11-14 |
| Carbon Design System | licence of the code | **Apache-2.0** | source npm_registry; status confirmed; conflict check no (npm field: Apache-2.0; repository file: Apache-2.0) | https://registry.npmjs.org/@carbon/react/1.120.0 | 2026-11-14 |
| Carbon Design System | changelog file | **not_found** | accepted only in the repository root or the main package; changelog_scope = other | https://github.com/carbon-design-system/carbon/releases | 2026-11-14 |
| Carbon Design System | latest package version | **1.120.0** | @carbon/react, registry latest tag | https://registry.npmjs.org/@carbon/react/1.120.0 | 2026-11-14 |
| Carbon Design System | dataset version | **v33** | row carbon-design-system; scope original_323; tier core |  | 2026-11-14 |
| Carbon Design System | collection dates | **2026-11-14; site pages 2026-11-15** | registry and repository data were read on the first date; the component pages of the site on the second |  |  |

## Notes on the numbers

- **Unit of the component count.** The thesis unit is the number of documented component pages on the system site: GOV.UK 37, Carbon 42. The package-based counts (GOV.UK 39 folders, Carbon 51 counted families) are a different unit and are kept in `component_count_package`.
- **GOV.UK, 39 folders vs 37 pages.** In the package without a page of their own: hint, input, label. On the site under a different name: text-input (package folder `input`). The site repository has 37 page folders, the same as the hand count.
- **Carbon, 42 pages, not 43.** The navigation of carbondesignsystem.com lists 42 component pages on 2026-11-15. The website repository has 43 component folders (the extra one is `overflow-menu`, which is not in the navigation). The earlier figure of 43 was the folder count. The components overview page shows 41 tiles: one UI shell tile stands for three pages, and it adds a Multiselect tile that links into the Dropdown page.
- **Release median.** Stable versions only, last 730 days: GOV.UK 24.5 days (n = 21), Carbon 13.8 days (n = 63). With prereleases included and all time the values are 23.0 and 3.9 days; these must not be mixed with the dataset definition.
- **Changelog.** GOV.UK keeps CHANGELOG.md in the repository root. Carbon has no changelog file in the root or in packages/react; its release notes are published as GitHub Releases, which the dataset rule records as `not_found` with `changelog_scope = other`. The thesis should describe this as "release notes on GitHub Releases", not as "no changelog".

## GOV.UK: the 39 package component folders

accordion, back-link, breadcrumbs, button, character-count, checkboxes, cookie-banner, date-input, details, error-message, error-summary, exit-this-page, feedback, fieldset, file-upload, footer, generic-header, header, hint, input, inset-text, label, language-navigation, notification-banner, pagination, panel, password-input, phase-banner, radios, select, service-navigation, skip-link, summary-list, table, tabs, tag, task-list, textarea, warning-text

## GOV.UK: the 37 page folders of the site repository

accordion, back-link, breadcrumbs, button, character-count, checkboxes, cookie-banner, date-input, details, error-message, error-summary, exit-this-page, feedback, fieldset, file-upload, footer, generic-header, header, inset-text, language-navigation, notification-banner, pagination, panel, password-input, phase-banner, radios, select, service-navigation, skip-link, summary-list, table, tabs, tag, task-list, text-input, textarea, warning-text

## Carbon: the 51 counted component families of @carbon/react 1.120.0

AILabel, Accordion, AspectRatio, Breadcrumb, Button, Checkbox, CodeSnippet, ComboBox, ContainedList, ContentSwitcher, Copy, DataTable, DatePicker, Dropdown, FileUploader, Form, Grid, Heading, Layer, Link, Loading, Menu, Modal, MultiSelect, Notification, NumberInput, OrderedList, OverflowMenu, Pagination, Popover, ProgressBar, ProgressIndicator, RadioButton, Search, Select, Skeleton, Slider, Stack, StructuredList, Tabs, Tag, TextArea, TextInput, Tile, TimePicker, Toggle, Toggletip, Tooltip, TreeView, UIShell, UnorderedList

### Carbon: merged into a parent family

AISkeleton -> Skeleton, AccordionItem -> Accordion, BreadcrumbItem -> Breadcrumb, ButtonSet -> Button, ChatButton -> Button, CheckboxGroup -> Checkbox, ComboButton -> Button, ComposedModal -> Modal, ContextMenu -> Menu, CopyButton -> Copy, DangerButton -> Button, DataTableSkeleton -> DataTable, DatePickerInput -> DatePicker, ExpandableSearch -> Search, FluidComboBox -> ComboBox, FluidDatePicker -> DatePicker, FluidDatePickerInput -> DatePicker, FluidDropdown -> Dropdown, FluidForm -> Form, FluidMultiSelect -> MultiSelect, FluidNumberInput -> NumberInput, FluidSearch -> Search, FluidSelect -> Select, FluidTextArea -> TextArea, FluidTextInput -> TextInput, FluidTimePicker -> TimePicker, FluidTimePickerSelect -> TimePicker, FormGroup -> Form, FormItem -> Form, FormLabel -> Form, IconButton -> Button, InlineCheckbox -> Checkbox, InlineLoading -> Loading, ListItem -> UnorderedList, MenuButton -> Button, ModalWrapper -> Modal, OverflowMenuItem -> OverflowMenu, OverflowMenuV2 -> OverflowMenu, PaginationNav -> Pagination, PasswordInput -> TextInput, PrimaryButton -> Button, RadioButtonGroup -> RadioButton, RadioTile -> Tile, SecondaryButton -> Button, SelectItem -> Select, SelectItemGroup -> Select, SkeletonIcon -> Skeleton, SkeletonPlaceholder -> Skeleton, Switch -> ContentSwitcher, Tab -> Tabs, TabContent -> Tabs, TileGroup -> Tile, TimePickerSelect -> TimePicker, ToggleSmall -> Toggle

### Carbon: excluded

- BadgeIndicator: not exported from the main entry
- Card: exported only as preview__Card
- ClassPrefix: utility (class prefix provider)
- Dialog: exported only as preview__Dialog
- Disclosure: not exported from the main entry
- ErrorBoundary: utility
- FeatureFlags: utility (feature flags)
- Icon: icon helper
- IconIndicator: exported only as preview__IconIndicator
- IdPrefix: utility (id prefix provider)
- Layout: exported only as unstable_Layout
- LayoutDirection: exported only as unstable_LayoutDirection
- ListBox: internal building block of Dropdown/ComboBox/MultiSelect (types exported only)
- PageHeaderDeprecated: deprecated / preview only
- Portal: utility
- ShapeIndicator: exported only as preview__ShapeIndicator
- Text: exported only as unstable_Text (text-direction helper)
- Theme: utility (theme provider)

## Carbon: the 43 component folders of the website repository

UI-shell-header, UI-shell-left-panel, UI-shell-right-panel, accordion, ai-label, breadcrumb, button, checkbox, code-snippet, contained-list, content-switcher, data-table, date-picker, dropdown, file-uploader, form, inline-loading, link, list, loading, menu, menu-buttons, modal, notification, number-input, overflow-menu, pagination, popover, progress-bar, progress-indicator, radio-button, search, select, slider, structured-list, tabs, tag, text-input, tile, toggle, toggletip, tooltip, tree-view
