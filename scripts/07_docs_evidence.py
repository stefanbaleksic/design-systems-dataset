"""Section F: documentation signals read from the confirmed public repository, each with an evidence URL.

Only presence can be proven from a repository. Therefore every flag is either
  yes          a concrete file/directory was found; its permalink (pinned to the commit read) is the evidence
  not_checked  nothing was found in the repository, or the row has no confirmed public repository
`no` is never written: a changelog, Storybook or accessibility guide may live outside the repository.

Flags (evidence = permalink at the HEAD commit of the default branch on 2026-11-14):
  docs_changelog        a CHANGELOG / CHANGES / HISTORY / RELEASE-NOTES / WHATS-NEW file (optional language or version
                        qualifier), or Markdown files in a releaseNotes/ directory; shortest path wins; or a manually verified
                        releases page listed in MANUAL_EVIDENCE below
  docs_storybook        a .storybook/ configuration directory, or at least 3 *.stories.* files
  docs_component_docs   a directory named components/ (or docs/ ...) holding at least 5 Markdown/MDX/Nunjucks doc files
  docs_accessibility    a documentation file whose path contains "accessibility" or "a11y"
  docs_figma_link       the root README contains a figma.com URL (evidence = the README permalink)

The homepage summaries used in v27 for 25 rows are NOT used here.

Output: work/docs.json keyed by slug.
"""
import re, collections
from common import *

SKIP = re.compile(r'(^|/)(node_modules|vendor|dist|build|__tests__|tests?|fixtures|\.github|e2e|__snapshots__)/', re.I)
DOC_EXT = re.compile(r'\.(md|mdx|njk|markdown|mdoc|rst|adoc)$', re.I)

# Evidence confirmed by a person/agent reading the page; kept explicit and minimal.
MANUAL_EVIDENCE = {
    'carbon-design-system/carbon': {
        'docs_changelog': 'https://github.com/carbon-design-system/carbon/releases',  # release notes per stable version, read 2026-11-14
    },
}


def check(repo, f):
    t = tree(repo) or []
    sha = f['head_sha']
    out = {}
    # changelog
    # file named CHANGELOG / CHANGES / HISTORY / RELEASE-NOTES / WHATS-NEW, optionally with a language or version qualifier
    # (CHANGELOG.en-US.md, changelog-v3.html), or Markdown files inside a releaseNotes/ directory
    cl = [p for p in t if not SKIP.search(p) and (
        re.search(r'(^|/)(CHANGELOG|CHANGES|HISTORY|RELEASE[-_]?NOTES|WHATS?-NEW)([._-](v?\d+|[a-z]{2}(-[A-Za-z]{2})?))*(\.(md|mdx|txt|markdown|rst|html))?$', p, re.I)
        or re.search(r'(^|/)release[-_]?notes/[^/]+\.mdx?$', p, re.I))]
    if repo in MANUAL_EVIDENCE and 'docs_changelog' in MANUAL_EVIDENCE[repo]:
        out['docs_changelog'] = MANUAL_EVIDENCE[repo]['docs_changelog']
    elif cl:
        cl.sort(key=lambda p: (p.count('/'), len(p)))
        out['docs_changelog'] = blob_url(repo, sha, cl[0])
    # storybook
    sb = sorted({p[:p.index('.storybook') + len('.storybook')] for p in t if re.search(r'(^|/)\.storybook/', p)}, key=lambda p: (p.count('/'), len(p)))
    stories = [p for p in t if re.search(r'\.stor(y|ies)\.(jsx?|tsx?|mdx|vue|svelte)$', p) and not SKIP.search(p)]
    if sb:
        out['docs_storybook'] = tree_url(repo, sha, sb[0])
    elif len(stories) >= 3:
        out['docs_storybook'] = blob_url(repo, sha, sorted(stories, key=lambda p: (p.count('/'), len(p)))[0])
    # component documentation
    docs = [p for p in t if DOC_EXT.search(p) and not SKIP.search(p)
            and not re.search(r'(^|/)(CHANGELOG|LICEN[CS]E|CONTRIBUTING|CODE_OF_CONDUCT|SECURITY)', p, re.I)]
    by_dir = collections.Counter()
    for p in docs:
        parts = p.split('/')
        for i, seg in enumerate(parts[:-1]):
            if re.fullmatch(r'components?|patterns|docs?|documentation|content|pages', seg, re.I):
                by_dir['/'.join(parts[:i + 1])] += 1
    comp_dirs = {d: n for d, n in by_dir.items() if re.search(r'(^|/)(components?|patterns)$', d, re.I) and n >= 5}
    if comp_dirs:
        best = sorted(comp_dirs.items(), key=lambda kv: (-kv[1], kv[0].count('/')))[0]
        out['docs_component_docs'] = tree_url(repo, sha, best[0])
        out['_component_doc_files'] = best[1]
    # accessibility
    acc = [p for p in docs if re.search(r'accessib|a11y', p, re.I)]
    if acc:
        acc.sort(key=lambda p: (p.count('/'), len(p)))
        out['docs_accessibility'] = blob_url(repo, sha, acc[0])
    # figma link in README
    for p in t:
        if '/' not in p and re.match(r'readme(\.[a-z]+)?$', p, re.I):
            st, txt = raw_fetch(repo, sha, p)
            if st == 200:
                m = re.search(r'https?://(www\.)?figma\.com/[^\s)\]>"\']+', txt)
                if m:
                    out['docs_figma_link'] = blob_url(repo, sha, p)
                    out['_figma_url'] = m.group(0)
                break
    return out


def main():
    gh = load_json('github.json')
    facts = repo_facts()
    res = {}
    for slug, g in gh.items():
        repo = g['github_repo']
        if repo and facts.get(repo, {}).get('status') == 'ok':
            res[slug] = dict(check(repo, facts[repo]), _repo=repo)
        else:
            res[slug] = {}
    save_json(res, 'docs.json')
    n_repo = sum(1 for v in res.values() if v)
    print('rows with confirmed readable repo:', n_repo)
    for k in ('docs_changelog', 'docs_storybook', 'docs_component_docs', 'docs_accessibility', 'docs_figma_link'):
        print(' ', k, 'yes:', sum(1 for v in res.values() if k in v))
    for s in ('carbon-design-system', 'gov-uk-design-system'):
        print(s, {k: v for k, v in res[s].items()})


if __name__ == '__main__':
    main()
