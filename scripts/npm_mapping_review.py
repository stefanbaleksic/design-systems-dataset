"""v31, item 4: manual review of the npm packages that scripts/14_discover_npm.py attached to rows (2026-11-15).

Reviewed: all 57 packages attached by the heuristic (54 of them on core rows in v30), i.e. more than the 20 asked for, weak links first.
For each one the registry record was read: description, repository field and directory, homepage, publisher, last publish,
number of stable releases in 24 months, and the sibling packages of the same scope. The review was done by an AI assistant
(Claude) reading these records; no second reviewer checked it.

Verdict rule: manual_ok       the package is published from the system's own repository or organisation and is its main
                              component / style / token package, or one of several equal ones
              manual_corrected the package belongs to the system but is not its main package; replaced by the package named here
              manual_rejected  the package is not a published, stable package of this system; npm fields are withdrawn
Second round (v32): the 88 packages inherited from the v27 file were reviewed the same way; 4 were corrected, none rejected.
No mapping is left unverified.
"""
CORRECTED = {
 'amplify-ui': ('@aws-amplify/ui-react', "@aws-amplify/ui is the framework-agnostic logic and style package ('low-level logic & styles ... for re-use in framework-specific implementations'); the documented React components are imported from @aws-amplify/ui-react (same repository, packages/react)"),
 'gravity': ('@buildit/gravity-ui-web', "@buildit/gravity-particles is the design-token and asset package; the pattern library at style.buildit.digital states that styles and components are provided by @buildit/gravity-ui-web"),
}
CORRECTED.update({  # second round, 2026-11-15: the 88 packages inherited from the v27 file
 'u-s-web-design-system': ('@uswds/uswds', "the unscoped package uswds stopped at 2.14.0 (2023-04-07); USWDS 3 is published from the same repository as @uswds/uswds"),
 'ontario-design-system': ('@ongov/ontario-design-system-component-library', "the registry describes @ontario-lrc/ontario-design-system-component-library as a carbon copy; the package published from the Ontario repository is @ongov/ontario-design-system-component-library"),
 'ilo-design-system-ilo-org-designsystem': ('@ilo-org/react', "@ilo-org/designsystem is the repository root package with a single version 0.0.1; the components are published as @ilo-org/react (same repository, packages/react)"),
 'intergalactic': ('@semcore/ui', "the unscoped package intergalactic (tools/entry-point) stopped at 15.131.0 (2025-05-14); the registry describes @semcore/ui as the package that re-exports all components, published from the same repository"),
})
REJECTED = {
 'garden': "@zendeskgarden/react-components has no stable release (10.0.0-next.0, a release candidate that bundles all components); the stable line (v9) is published as separate @zendeskgarden/react-* packages, so no single package represents the system",
 'nl-design-system': "@utrecht/component-library-react is the component library of the Municipality of Utrecht built on the NL Design System architecture, not a package of NL Design System itself",
}
OK_NOTES = {  # reviewed and kept, with a caveat worth recording
 'gov-cy-unified-design-system': 'a renderer of the design elements (Nunjucks/JSON to HTML); no separate component package was found in the registry',
 'clarity-vmware': 'CSS package; @clr/angular exists beside it',
 'hedwig-design-system': 'CSS package; a React package exists beside it',
 'gov-gr-design-system': 'CSS package of the digigov libraries',
 'revolut-ui-kit': 'public shim of an internal package',
 'undataforum-tokens-undataforum-tokens': 'token package; the row describes the tokens',
 'spectrum': 'one of two React implementations: @adobe/react-spectrum is React Spectrum v3; Spectrum 2 ships in @react-spectrum/s2',
 'mozaic-design-system': 'style package; framework packages (@mozaic-ds/vue, react, angular ...) exist beside it',
 'primer': 'CSS implementation; @primer/react exists beside it',
 'sparebank-1-designsystem': 'one of many @sb1/ffe-* packages (typography components only)',
 'design-system-amsterdam': 'CSS package; @amsterdam/design-system-react exists beside it',
 'studio': "the registry description says 'Not available for external use'",
 'polaris': 'the package is in maintenance; few stable releases in the window',
}

# repositories that the link rules of 05_github_candidates.py accepted but that belong to another organisation's implementation
REPO_REJECTED = {  # '*' = every candidate of the row
 'nl-design-system': {'*': 'municipal_or_community_implementation_not_the_system'},
}

# repositories confirmed by reading them, where no automatic link rule applies once the npm package is withdrawn
REPO_CONFIRMED = {
 'garden': ('zendeskgarden/react-components', "README (read 2026-11-15): the repository of the Garden React components; its homepage field is garden.zendesk.com"),
}

INHERITED_REVIEWED = True  # v32: every package inherited from v27 was read in the registry; see the docstring
