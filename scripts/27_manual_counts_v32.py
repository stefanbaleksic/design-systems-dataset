"""v32: manual component counts for 12 packages drawn at random, used as an out-of-sample test of the automatic counter.

Sample: random.seed(32); 12 of the 42 packages whose automatic count was low_confidence, that had no manual count and were not
among the 20 packages the automatic rule was tuned on (work/oos_sample.json).
Method (2026-11-15, by an AI assistant, not replicated): the PascalCase export names of the type entry of the stated version
were read (work/auto_counts.json, export_names) and each name was assigned by hand, following the rule of the data dictionary:
a standalone public UI component counts once together with its sub-parts and variants that only exist inside it;
providers, hooks, utilities, enums, data constants and icons are not counted; layout and typography primitives are counted;
variants that are documented as components of their own (for example CardAction and CardFrame) are counted separately.
COUNTED lists the names that were counted; every other export of the package is a sub-part, variant or excluded item.
A library prefix (Nys, Gds) is omitted in the lists.

Output: work/manual_counts_v32.json (counts, lists, comparison with the automatic counter).
"""
import json, statistics
from common import *

PREFIX = {'@nysds/components': 'Nys', '@sebgroup/green-core': 'Gds'}
COUNTED = {
 '@ama-pt/agora-design-system': 'Accordion ActionButton Anchor Area Authenticated Avatar BackToTop Brand Breadcrumb Button ButtonUploader CardAction CardAnchor CardCategory CardExpandable CardFrame '
    'CardFullImage CardGeneral CardHeroIndex CardHighlight CardIllustrative CardLinks CardLogo CardNoResults CardNotification CardPills CardSectionIndex CardStatus CardTopics Checkbox Search Dialog '
    'DirectLink DragAndDropUploader Drawer Dropdown EcosystemBar EcosystemPanel Footer FederatedFooter PublicFooter Feedback GeneralBar GlossaryLetters Header Icon InputDate InputEmailBar InputNumber '
    'InputPassword InputPhone InputRange InputSearch InputSelect InputText InputTextArea InputTime Institutional Language LinkWrapper List LoaderDialog Logo NavigationBar NavigationRail PanelSwitcher '
    'Pill ProgressBar QuizOption RadioButton RatingButtons RatingIcons Scribbles Sidebar SkipNavigation StatusCard Stepper Switch Tabs Table Tag TimelineHorizontal TimelineVertical Toast Toggle Tooltip Unauthenticated',
 '@autoguru/overdrive': 'Actions Alert Anchor AutoSuggest Badge Box BulletList Button Calendar CheckBox ColourInput Columns DateField DateInput DatePicker DateTimeField DividerLine DonutChart DropDown '
    'EditableText FillHeightBox FilterChip FlexInline FlexStack Flyout Heading HorizontalAutoScroller Icon Image Inline IntentStripe LinearProgressIndicator LoadingBox MarkdownRenderer Meta Modal MinimalModal '
    'StandardModal NumberBubble NumberInput OptionGrid OptionList OrderedList Pagination SimplePagination ProgressBar ProgressSpinner Radio ScrollPane SearchBar Section SelectInput Slider SplitButton Stack '
    'StackedBarChart StarRating StepProgress Stepper StickyBox Switch Tabs Table Text TextAreaInput TextBubble TextContainer TextInput TextLink TimeField ToggleButtons Tooltip VisuallyHidden',
 '@bcgov/design-system-react-components': 'Accordion AlertBanner AlertDialog Button Calendar Callout Checkbox DatePicker Dialog Footer Form Header Heading InlineAlert Link Menu Modal NumberField ProgressBar '
    'ProgressCircle Radio Select Separator Subheader Switch TagGroup Text TextArea TextField TimeField ToggleButton Tooltip',
 '@chakra-ui/react': 'AbsoluteCenter Accordion ActionBar Alert AspectRatio Avatar Badge Bleed Blockquote Box Breadcrumb Button Card Carousel Center Checkbox CheckboxCard Checkmark Circle Clipboard CloseButton '
    'Code CodeBlock Collapsible ColorPicker ColorSwatch Combobox Command Container DataList DateInput DatePicker Dialog DownloadTrigger Drawer Editable Em EmptyStateContent Field Fieldset FileUpload Flex Float '
    'FloatingPanel FormatByte FormatNumber Grid Group Stack Heading Highlight HoverCard Icon IconButton Image Input Kbd Link LinkBox List Listbox Loader Mark Marquee Menu NativeSelect NumberInput Pagination '
    'PinInput Popover Progress ProgressCircle QrCode Quote RadioCard RadioGroup Radiomark RatingGroup ScrollArea SegmentGroup Select Separator SimpleGrid Skeleton SkipNavLink Slider Spacer Span Spinner Splitter '
    'Square Stat Status Steps Sticky Strong Switch Table Tabs Tag TagsInput Text Textarea Timeline Toast Toggle Tooltip TreeView VisuallyHidden Wrap',
 '@dnb/eufemia': 'Accordion Anchor Autocomplete Avatar Badge Blockquote Breadcrumb Button Card Checkbox Code CopyOnClick CountryFlag DateFormat DatePicker Dialog Dl Drawer Dropdown Filter Flex FormLabel FormStatus '
    'GlobalError GlobalStatus Grid Heading HeightAnimation HelpButton Hr Icon Img InfoCard Ingress Input InputMasked Lead List Ul ListFormat Logo Menu Modal NumberFormat Pagination Paragraph Popover '
    'ProgressIndicator Radio ScrollView Section Skeleton SkipContent Slider Space Span Div Stat StepIndicator Switch Table Tabs Tag TermDefinition Textarea Timeline ToggleButton Tooltip Typography Upload VisuallyHidden',
 '@equinor/eds-core-react': 'Accordion Autocomplete Avatar Banner Breadcrumbs Button Card Checkbox Chip CircularProgress DotProgress LinearProgress StarProgress DatePicker DateRangePicker Dialog Divider Heading '
    'Icon Input Label List Menu NativeSelect Pagination Paper Paragraph Popover Radio Scrim Search SideBar SideSheet Slider Snackbar Switch Tabs Table TableOfContents TextField Textarea ToggleButton Tooltip TopBar Typography',
 '@gympass/yoga': 'Accordion ActionRequirement AutoComplete Avatar Banner BottomSheet Box Button Card EventCard PlanCard Checkbox Chips Container Datepicker Dialog Divider Drawer Dropdown Feedback Header Heading '
    'Icon Input List Menu NavigationMenu Popover Progress RadioGroup Rating Skeleton Slider Snackbar Spinner Stepper Tag Text TextArea',
 '@mantine/core': 'Accordion ActionBar ActionIcon Affix Alert AlphaSlider Anchor AngleSlider AppShell AspectRatio Autocomplete Avatar BackgroundImage Badge Blockquote Box Breadcrumbs Burger Button Card Cascader '
    'Center Checkbox Chip CloseButton Code Collapse ColorInput ColorPicker ColorSwatch Combobox Container CopyButton DataList Dialog Divider Drawer EmptyStateTitle Fieldset FileButton FileInput Flex '
    'FloatingIndicator FloatingWindow Grid Group Highlight HoverCard HueSlider Image Indicator Input JsonInput Kbd List Loader LoadingOverlay Mark Marquee MaskInput Mentions Menu Menubar Modal MultiSelect '
    'NativeSelect NavLink Notification NumberFormatter NumberInput OverflowList Overlay Pagination Paper PasswordInput PhoneInput Pill PillsInput PinInput Popover Progress Radio RangeSlider Rating RingProgress '
    'RollingNumber ScrollArea Scroller SegmentedControl Select SemiCircleProgress SimpleGrid Skeleton Slider Space Splitter Spoiler Stack Stepper Switch Table TableOfContents Tabs TagsInput Text TextInput '
    'Textarea ThemeIcon Timeline Title Toggle Toolbar Tooltip Tour Transition Tree TreeSelect Typography UnstyledButton VisuallyHidden',
 '@nulogy/components': 'Alert AppTag ApplicationFrame AsyncSelect Banner EnvironmentBanner BottomSheet Box Branding Breadcrumbs Button IconicButton ControlIcon Card Checkbox DatePicker DateRange DateTimePicker '
    'MonthPicker WeekPicker TimePicker TimeRange DescriptionList Divider DropdownMenu DropdownButton Field Fieldset Flex Form Header Heading1 Icon Input Link List LoadingAnimation Modal Navigation Overlay Page '
    'Pagination Radio Select Sidebar StatusIndicator Summary Switch Switcher Tabs Table Text Textarea Toast Toggle Tooltip TopBar',
 '@nysds/components': 'Accordion Alert Avatar Backtotop Badge Breadcrumbs Button Card Checkbox Combobox Datepicker Divider DropdownMenu ErrorMessage Fileinput GlobalFooter GlobalHeader Icon Iconlist Label Modal '
    'Pagination Processlist Radiobutton Select Skipnav Stepper Tabgroup Table Textarea Textinput Toggle Tooltip UnavFooter UnavHeader Verticalnav Video',
 '@sebgroup/green-core': 'Alert Avatar Backdrop Badge Blur Breadcrumbs Button Card CardLinked SegmentedCard Checkbox Coachmark ContextMenu Datepicker Dialog Div Divider Dropdown Fab FilterChips Flex FormSummary '
    'Grid GroupedList Img Input Link List Mask MenuButton Pagination Popover Progress Radio RichText SegmentedControl Select Signal Slider Spinner Switch Tabs Table Text Textarea Tooltip Video',
 '@visa/nova-react': 'Accordion AnchorLinkMenu Avatar Badge Banner Breadcrumbs Button Checkbox Chip Combobox ContentCard Dialog Divider DropdownButton DropdownMenu Flag Footer Icon Input Label Link Listbox Message '
    'Nav Pagination Panel ProgressCircular ProgressLinear Radio ScreenReader SectionMessage Select Surface Switch Tabs Table Textarea Toggle Tooltip Typography VisaLogo Wizard',
}


def main():
    A = load_json('auto_counts.json')['counts']
    assert sorted(COUNTED) == load_json('oos_sample.json'), 'the counted packages must be exactly the drawn sample'
    out, ratios = {}, []
    for pkg, names in COUNTED.items():
        names = names.split()
        assert len(names) == len(set(names)), pkg
        exp = set(A[pkg]['export_names'])
        missing = [n for n in names if PREFIX.get(pkg, '') + n not in exp]
        assert not missing, (pkg, missing)
        auto = A[pkg]['auto_count']
        out[pkg] = {'version': A[pkg]['version'], 'manual': len(names), 'auto': auto, 'ratio': round(auto / len(names), 2), 'counted': names}
        ratios.append(auto / len(names))
        print(f"{pkg[:40]:40} manual {len(names):>4}  auto {auto:>4}  ratio {auto / len(names):.2f}")
    ratios.sort()
    q = statistics.quantiles(ratios, n=4)
    summ = {'n_pairs': len(ratios), 'median_ratio': round(statistics.median(ratios), 2), 'q1': round(q[0], 2), 'q3': round(q[2], 2), 'min': round(ratios[0], 2), 'max': round(ratios[-1], 2),
            'share_within_25pct': round(sum(1 for x in ratios if 0.75 <= x <= 1.25) / len(ratios), 2), 'share_within_10pct': round(sum(1 for x in ratios if 0.9 <= x <= 1.1) / len(ratios), 2),
            'pool': 42, 'seed': 32}
    save_json({'packages': out, 'out_of_sample': summ, 'date': '2026-11-15'}, 'manual_counts_v32.json')
    print(summ)


if __name__ == '__main__':
    main()
