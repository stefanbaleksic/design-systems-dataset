"""Section B: manual component count for Carbon (@carbon/react 1.120.0), same rule as the other systems.

Rule (identical to the other manually counted packages):
  count standalone public UI components exported from the package's main entry;
  a family is counted once (sub-parts, groups, skeletons and variants are merged into the parent);
  exclude utilities, providers, prefix/feature-flag helpers, icons, internal building blocks,
  deprecated items, and items exported only under a preview__/unstable_ name.

Unit of analysis: the 123 folders in lib/components of the published tarball
(https://registry.npmjs.org/@carbon/react/-/react-1.120.0.tgz). Every folder gets an explicit decision
below, so the count can be audited line by line. The script fails if a folder has no decision.

Output: work/carbon_count.json
"""
import json, os, re
from common import *

PKG_DIR = ensure_package('@carbon/react', '1.120.0')
COUNT, EX = 'count', 'exclude'
D = {
 'AILabel': COUNT, 'AISkeleton': 'merge:Skeleton', 'Accordion': COUNT, 'AccordionItem': 'merge:Accordion',
 'AspectRatio': COUNT, 'BadgeIndicator': EX + ':not exported from the main entry',
 'Breadcrumb': COUNT, 'BreadcrumbItem': 'merge:Breadcrumb', 'Button': COUNT, 'ButtonSet': 'merge:Button',
 'Card': EX + ':exported only as preview__Card', 'ChatButton': 'merge:Button', 'Checkbox': COUNT,
 'CheckboxGroup': 'merge:Checkbox', 'ClassPrefix': EX + ':utility (class prefix provider)', 'CodeSnippet': COUNT,
 'ComboBox': COUNT, 'ComboButton': 'merge:Button', 'ComposedModal': 'merge:Modal', 'ContainedList': COUNT,
 'ContentSwitcher': COUNT, 'ContextMenu': 'merge:Menu', 'Copy': COUNT, 'CopyButton': 'merge:Copy',
 'DangerButton': 'merge:Button', 'DataTable': COUNT, 'DataTableSkeleton': 'merge:DataTable', 'DatePicker': COUNT,
 'DatePickerInput': 'merge:DatePicker', 'Dialog': EX + ':exported only as preview__Dialog',
 'Disclosure': EX + ':not exported from the main entry', 'Dropdown': COUNT, 'ErrorBoundary': EX + ':utility',
 'ExpandableSearch': 'merge:Search', 'FeatureFlags': EX + ':utility (feature flags)', 'FileUploader': COUNT,
 'FluidComboBox': 'merge:ComboBox', 'FluidDatePicker': 'merge:DatePicker', 'FluidDatePickerInput': 'merge:DatePicker',
 'FluidDropdown': 'merge:Dropdown', 'FluidForm': 'merge:Form', 'FluidMultiSelect': 'merge:MultiSelect',
 'FluidNumberInput': 'merge:NumberInput', 'FluidSearch': 'merge:Search', 'FluidSelect': 'merge:Select',
 'FluidTextArea': 'merge:TextArea', 'FluidTextInput': 'merge:TextInput', 'FluidTimePicker': 'merge:TimePicker',
 'FluidTimePickerSelect': 'merge:TimePicker', 'Form': COUNT, 'FormGroup': 'merge:Form', 'FormItem': 'merge:Form',
 'FormLabel': 'merge:Form', 'Grid': COUNT, 'Heading': COUNT, 'Icon': EX + ':icon helper',
 'IconButton': 'merge:Button', 'IconIndicator': EX + ':exported only as preview__IconIndicator',
 'IdPrefix': EX + ':utility (id prefix provider)', 'InlineCheckbox': 'merge:Checkbox', 'InlineLoading': 'merge:Loading',
 'Layer': COUNT, 'Layout': EX + ':exported only as unstable_Layout', 'LayoutDirection': EX + ':exported only as unstable_LayoutDirection',
 'Link': COUNT, 'ListBox': EX + ':internal building block of Dropdown/ComboBox/MultiSelect (types exported only)',
 'ListItem': 'merge:UnorderedList', 'Loading': COUNT, 'Menu': COUNT, 'MenuButton': 'merge:Button', 'Modal': COUNT,
 'ModalWrapper': 'merge:Modal', 'MultiSelect': COUNT, 'Notification': COUNT, 'NumberInput': COUNT, 'OrderedList': COUNT,
 'OverflowMenu': COUNT, 'OverflowMenuItem': 'merge:OverflowMenu', 'OverflowMenuV2': 'merge:OverflowMenu',
 'PageHeaderDeprecated': EX + ':deprecated / preview only', 'Pagination': COUNT, 'PaginationNav': 'merge:Pagination',
 'PasswordInput': 'merge:TextInput', 'Popover': COUNT, 'Portal': EX + ':utility', 'PrimaryButton': 'merge:Button',
 'ProgressBar': COUNT, 'ProgressIndicator': COUNT, 'RadioButton': COUNT, 'RadioButtonGroup': 'merge:RadioButton',
 'RadioTile': 'merge:Tile', 'Search': COUNT, 'SecondaryButton': 'merge:Button', 'Select': COUNT,
 'SelectItem': 'merge:Select', 'SelectItemGroup': 'merge:Select', 'ShapeIndicator': EX + ':exported only as preview__ShapeIndicator',
 'SkeletonIcon': 'merge:Skeleton', 'SkeletonPlaceholder': 'merge:Skeleton', 'SkeletonText': 'count_as:Skeleton',
 'Slider': COUNT, 'Stack': COUNT, 'StructuredList': COUNT, 'Switch': 'merge:ContentSwitcher', 'Tab': 'merge:Tabs',
 'TabContent': 'merge:Tabs', 'Tabs': COUNT, 'Tag': COUNT, 'Text': EX + ':exported only as unstable_Text (text-direction helper)',
 'TextArea': COUNT, 'TextInput': COUNT, 'Theme': EX + ':utility (theme provider)', 'Tile': COUNT, 'TileGroup': 'merge:Tile',
 'TimePicker': COUNT, 'TimePickerSelect': 'merge:TimePicker', 'Toggle': COUNT, 'ToggleSmall': 'merge:Toggle',
 'Toggletip': COUNT, 'Tooltip': COUNT, 'TreeView': COUNT, 'UIShell': COUNT, 'UnorderedList': COUNT,
}


def main():
    folders = sorted(os.listdir(os.path.join(PKG_DIR, 'lib', 'components')))
    missing = [f for f in folders if f not in D]
    extra = [f for f in D if f not in folders]
    assert not missing, f'no decision for: {missing}'
    counted = sorted(D[f].split(':')[-1] if D[f].startswith('count_as') else f for f in folders if D[f] == COUNT or D[f].startswith('count_as'))
    merged = {f: D[f].split(':', 1)[1] for f in folders if D[f].startswith('merge:')}
    excluded = {f: D[f].split(':', 1)[1] for f in folders if D[f].startswith(EX)}
    bad_targets = sorted({t for t in merged.values() if t not in counted})
    assert not bad_targets, f'merge targets that are not counted: {bad_targets}'
    res = {'package': '@carbon/react', 'version': json.load(open(os.path.join(PKG_DIR, 'package.json')))['version'],
           'unit': 'folders in lib/components of the published tarball', 'n_folders': len(folders),
           'count': len(counted), 'counted': counted, 'merged': merged, 'excluded': excluded,
           'decisions_without_folder': extra, 'check_date': CHECK_DATE,
           'source': 'https://registry.npmjs.org/@carbon/react/-/react-1.120.0.tgz'}
    save_json(res, 'carbon_count.json')
    print('folders', len(folders), '| counted', len(counted), '| merged', len(merged), '| excluded', len(excluded), '| stale decisions', extra)
    print(', '.join(counted))


if __name__ == '__main__':
    main()
