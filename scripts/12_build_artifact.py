"""Build the browsable page for the current version from the CSV and the data dictionary.

Design goals (v30): a visitor should understand the dataset in a few seconds and find a system without reading 60 columns.
  * default view: one readable row per system (name, organisation, badges, components, release rhythm, downloads, licence, links)
  * quick filters as chips with live counts (core, open source, banks and finance, automotive, public sector, with component count)
  * one search box, one sort control
  * a detail panel per system: grouped fields, evidence links, unchecked fields hidden until asked for
  * the full table (all columns, column groups, header definitions) is one click away for researchers
  * every figure in the header is computed in the page from the embedded data; column names are checked at build time

Output: out/design_systems_<version>.html (single self-contained file; fonts from Google Fonts with system fallbacks)
"""
import csv, json, os
from common import *

rows = list(csv.DictReader(open(os.path.join(OUT, f'design_systems_{VERSION}.csv'), encoding='utf-8')))
COLS = list(rows[0].keys())
MEANING = {r['column']: r['meaning'] + (' Allowed: ' + r['allowed_values'] + '.' if r['allowed_values'] else '') + (' Rule: ' + r['method'] if r['method'] else '')
           for r in csv.DictReader(open(os.path.join(OUT, 'data_dictionary.csv'), encoding='utf-8'))}
NUMERIC = ['organisation_rows', 'npm_versions_total', 'release_count_used', 'release_gap_median_days', 'release_same_day_share', 'npm_downloads_last_month',
           'component_count_package', 'component_count_auto_raw', 'component_count_site_pages', 'color_count', 'css_custom_property_count']
URLCOLS = ['url', 'source_repo_url', 'license_evidence_url', 'figma_search_url']
GROUPS = {
 'Identity and scope': ['slug', 'organisation', 'organisation_rows', 'design_system', 'url', 'category', 'category_basis', 'industry', 'source_list', 'batch', 'in_scope', 'scope', 'verification_tier', 'duplicate_of', 'review_method', 'review_date', 'evidence_refetched'],
 'Repository and licence': ['source_repo_url', 'source_repo_basis', 'repo_last_commit_date', 'license', 'license_source', 'license_status', 'license_npm_declared',
                            'license_repo_file', 'license_conflict', 'license_conflict_detail', 'open_source', 'license_evidence_url', 'github_candidates_rejected', 'eligible_license_analysis'],
 'npm and releases': ['npm_package', 'npm_mapping_verified', 'npm_mapping_evidence', 'eligible_release_cadence', 'npm_latest_version', 'npm_first_publish', 'npm_last_publish', 'npm_versions_total',
                      'release_count_used', 'release_gap_median_days', 'release_gap_eligible', 'release_same_day_share', 'release_window_start',
                      'release_automation_signal', 'release_status', 'npm_downloads_last_month', 'npm_peer_dependencies'],
 'Components, tokens, fonts': ['component_count_package', 'eligible_component_count', 'component_count_review', 'component_count_method', 'component_count_validity', 'component_count_confidence', 'component_count_auto_raw',
                               'component_count_note', 'component_count_site_pages', 'component_count_site_pages_source',
                               'color_count', 'css_custom_property_count', 'token_count_method', 'token_count_confidence',
                               'font_family_detected', 'font_license_class', 'font_license_basis'],
 'Documentation and Figma': ['docs_changelog', 'changelog_scope', 'docs_storybook', 'docs_component_docs', 'docs_accessibility', 'docs_figma_link',
                             'docs_evidence_urls', 'figma_search_status', 'figma_search_url'],
 'Homepage and reachability': ['reachability', 'reachability_evidence', 'homepage_mentions_docs', 'homepage_mentions_figma',
                               'homepage_mentions_storybook', 'homepage_mentions_changelog', 'homepage_mentions_design_tokens',
                               'homepage_mentions_dark_mode', 'homepage_mentions_accessibility', 'homepage_mentions_ai', 'llms_txt'],
 'Record': ['checked_on', 'row_notes'],
}
USED = ['organisation', 'design_system', 'url', 'verification_tier', 'open_source', 'industry', 'category', 'license', 'npm_package', 'component_count_package',
        'component_count_method', 'component_count_validity', 'component_count_site_pages', 'release_gap_median_days', 'release_count_used', 'release_gap_eligible',
        'release_status', 'release_automation_signal', 'npm_downloads_last_month', 'source_repo_url', 'checked_on', 'slug', 'license_status', 'in_scope', 'scope', 'reachability']
for name in NUMERIC + URLCOLS + USED + [c for g in GROUPS.values() for c in g]:
    assert name in COLS, f'page refers to a column that does not exist: {name}'
assert set(c for g in GROUPS.values() for c in g) == set(COLS), sorted(set(COLS) ^ set(c for g in GROUPS.values() for c in g))
assert set(MEANING) == set(COLS)


def cell(v):
    try:
        return int(v)
    except ValueError:
        try:
            return float(v)
        except ValueError:
            return v


DATA = [[cell(r[c]) if c in NUMERIC and r[c] != '' else r[c] for c in COLS] for r in rows]

HTML = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="claude:viewport-fit-sides" content="cover">
<title>Design Systems Dataset</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&family=JetBrains+Mono:wght@400;500&display=swap">
<style>
:root {
  --bg:#f6f4ee; --surface:#ffffff; --ink:#1b1a17; --muted:#6a665d; --line:#e0dbcf; --line-strong:#cbc5b6;
  --accent:#17605b; --accent-ink:#ffffff; --accent-soft:#e3f0ee; --ok:#2c6a3f; --ok-soft:#e5f1e7; --warn:#8a5a0a; --warn-soft:#f6ecd9;
  --chip:#efece3; --shade:rgba(24,22,18,.5); --focus:#17605b;
  color-scheme: light;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) { --bg:#141412; --surface:#1d1c19; --ink:#edeae2; --muted:#a09a8d; --line:#33312b; --line-strong:#4a473f;
    --accent:#7fcfc6; --accent-ink:#0f1f1e; --accent-soft:#1c2f2d; --ok:#8fd0a0; --ok-soft:#1d2c21; --warn:#e6bb6b; --warn-soft:#322a19;
    --chip:#272622; --shade:rgba(0,0,0,.65); --focus:#7fcfc6; color-scheme: dark; }
}
:root[data-theme="dark"] { --bg:#141412; --surface:#1d1c19; --ink:#edeae2; --muted:#a09a8d; --line:#33312b; --line-strong:#4a473f;
  --accent:#7fcfc6; --accent-ink:#0f1f1e; --accent-soft:#1c2f2d; --ok:#8fd0a0; --ok-soft:#1d2c21; --warn:#e6bb6b; --warn-soft:#322a19;
  --chip:#272622; --shade:rgba(0,0,0,.65); --focus:#7fcfc6; color-scheme: dark; }
* { box-sizing:border-box; }
html, body { background:var(--bg); color:var(--ink); }
body { margin:0; font:15px/1.55 Inter,system-ui,-apple-system,"Segoe UI",sans-serif; padding-left:max(16px,env(safe-area-inset-left,0px)); padding-right:max(16px,env(safe-area-inset-right,0px)); padding-block:28px 48px; }
.page { max-width:1120px; margin:0 auto; }
h1 { font:600 clamp(26px,4vw,36px)/1.1 "Space Grotesk",Inter,system-ui,sans-serif; letter-spacing:-.01em; margin:0 0 10px; text-wrap:balance; }
h2 { font:600 18px/1.25 "Space Grotesk",Inter,system-ui,sans-serif; margin:0; text-wrap:balance; }
.lede { max-width:none; color:var(--muted); margin:0 0 8px; }
.meta { font:400 12.5px/1.4 "JetBrains Mono",ui-monospace,Menlo,monospace; color:var(--muted); }
.figures { display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); gap:1px; background:var(--line); border:1px solid var(--line); border-radius:12px; overflow:hidden; margin:22px 0 26px; }
.fig { background:var(--surface); padding:14px 16px; min-width:0; }
.fig b { display:block; font:600 26px/1.1 "Space Grotesk",Inter,sans-serif; font-variant-numeric:tabular-nums; }
.fig span { font-size:12.5px; color:var(--muted); }
.controls { position:sticky; top:env(safe-area-inset-top,0px); z-index:5; background:var(--bg); padding:10px 0 12px; border-bottom:1px solid var(--line); }
.row1 { display:flex; flex-wrap:wrap; gap:10px; align-items:center; }
:root { --ctl-h:44px; }
input[type=search] { flex:1 1 260px; min-width:0; height:var(--ctl-h); padding:0 14px; border:1px solid var(--line-strong); border-radius:10px; background:var(--surface); color:var(--ink); font:inherit; }
select, .btn { height:var(--ctl-h); padding:0 14px; border:1px solid var(--line-strong); border-radius:10px; background:var(--surface); color:var(--ink); font:inherit; line-height:1; max-width:100%; cursor:pointer; }
.btn { display:inline-flex; align-items:center; justify-content:center; white-space:nowrap; }
select { appearance:none; -webkit-appearance:none; -moz-appearance:none; padding-right:42px; background-color:var(--surface);
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8'%3E%3Cpath d='M1 1.5l5 5 5-5' fill='none' stroke='%236a665d' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");
  background-repeat:no-repeat; background-position:right 14px center; background-size:12px 8px; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) select { background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8'%3E%3Cpath d='M1 1.5l5 5 5-5' fill='none' stroke='%23a09a8d' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E"); } }
:root[data-theme="dark"] select { background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8'%3E%3Cpath d='M1 1.5l5 5 5-5' fill='none' stroke='%23a09a8d' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E"); }
.btn[aria-pressed="true"] { background:var(--ink); color:var(--bg); border-color:var(--ink); }
:focus-visible { outline:2px solid var(--focus); outline-offset:2px; }
.chips { display:flex; flex-wrap:wrap; gap:8px; }
.filters { display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:16px 22px; margin-top:12px; padding:14px 16px; border:1px solid var(--line); border-radius:12px; background:var(--surface); }
.fgroup-title { font:500 11px/1.3 Inter,system-ui,sans-serif; text-transform:uppercase; letter-spacing:.07em; color:var(--muted); margin:0 0 8px; }
.chip { border:1px solid var(--line-strong); background:var(--surface); color:var(--ink); border-radius:999px; padding:6px 12px; font:inherit; font-size:13.5px; cursor:pointer; display:inline-flex; gap:8px; align-items:center; }
.chip i { font-style:normal; font-size:12px; color:var(--muted); font-variant-numeric:tabular-nums; }
.chip[aria-pressed="true"] { background:var(--accent); border-color:var(--accent); color:var(--accent-ink); }
.chip[aria-pressed="true"] i { color:inherit; opacity:.85; }
.status { display:flex; flex-wrap:wrap; justify-content:space-between; gap:8px; align-items:baseline; margin:14px 0 8px; color:var(--muted); font-size:13.5px; }
.linkbtn { background:none; border:0; color:var(--accent); font:inherit; cursor:pointer; padding:0; text-decoration:underline; text-underline-offset:3px; }
.list { list-style:none; margin:0; padding:0; border:1px solid var(--line); border-radius:12px; background:var(--surface); overflow:hidden; }
.head, .item { display:grid; grid-template-columns:minmax(0,2.4fr) minmax(0,.9fr) minmax(0,.9fr) minmax(0,.9fr) minmax(0,1.1fr) 96px; gap:14px; align-items:center; padding:12px 16px; }
.head { font-size:11.5px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); border-bottom:1px solid var(--line); background:var(--surface); }
.item { border-bottom:1px solid var(--line); cursor:pointer; }
.item:last-child { border-bottom:0; }
.item:hover, .item:focus-visible { background:var(--accent-soft); }
.name { font-weight:600; overflow-wrap:anywhere; }
.org { color:var(--muted); font-size:13.5px; overflow-wrap:anywhere; }
.badges { display:flex; flex-wrap:wrap; gap:6px; margin-top:6px; }
.badge { font-size:11.5px; line-height:1; padding:4px 7px; border-radius:6px; background:var(--chip); color:var(--muted); white-space:nowrap; }
.badge.core { background:var(--accent-soft); color:var(--accent); font-weight:600; }
.badge.oss { background:var(--ok-soft); color:var(--ok); font-weight:600; }
.badge.warn { background:var(--warn-soft); color:var(--warn); font-weight:600; }
.flag { display:inline-block; margin-top:4px; font-size:11.5px; line-height:1.25; padding:3px 6px; border-radius:6px; background:var(--warn-soft); color:var(--warn); font-weight:600; overflow-wrap:anywhere; }
.num, .lic { min-width:0; }
.num { font-variant-numeric:tabular-nums; }
.num small, .lic small { display:block; color:var(--muted); font-size:12px; }
.none { color:var(--muted); }
.links { display:flex; gap:10px; justify-content:flex-end; font-size:13px; }
.links a, a { color:var(--accent); text-underline-offset:3px; }
.lbl { display:none; }
.empty { padding:36px 16px; text-align:center; color:var(--muted); }
.more { display:block; margin:14px auto 0; }
@media (max-width:820px) {
  .head { display:none; }
  .item { grid-template-columns:1fr 1fr 1fr; gap:10px 14px; padding:14px 16px; }
  .item > .main { grid-column:1 / -1; }
  .item > .lic { grid-column:1 / 3; }
  .links { justify-content:flex-start; }
  .lbl { display:block; font-size:11px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); }
}
.tablewrap { overflow:auto; max-height:72vh; border:1px solid var(--line); border-radius:12px; background:var(--surface); }
table { border-collapse:collapse; width:max-content; min-width:100%; font-size:12.5px; }
th, td { text-align:left; padding:7px 9px; border-bottom:1px solid var(--line); white-space:nowrap; max-width:300px; overflow:hidden; text-overflow:ellipsis; }
th { position:sticky; top:0; background:var(--surface); cursor:pointer; user-select:none; font:500 11.5px/1.3 "JetBrains Mono",ui-monospace,monospace; color:var(--muted); z-index:1; }
th.sorted-asc::after { content:" \25B2"; } th.sorted-desc::after { content:" \25BC"; }
tbody tr { cursor:pointer; } tbody tr:hover td { background:var(--accent-soft); }
td.r { text-align:right; font-variant-numeric:tabular-nums; }
.v-yes { color:var(--ok); font-weight:600; } .v-no { color:var(--muted); } .v-nc { color:var(--warn); }
.about-more { margin-top:28px; border:1px solid var(--line); border-radius:12px; background:var(--surface); }
.about-more > summary { list-style:none; cursor:pointer; display:flex; align-items:center; justify-content:space-between; gap:12px; padding:14px 18px; font:600 16px/1.25 "Space Grotesk",Inter,system-ui,sans-serif; }
.about-more > summary::-webkit-details-marker { display:none; }
.about-more > summary::after { content:""; width:9px; height:9px; border-right:2px solid var(--muted); border-bottom:2px solid var(--muted); transform:rotate(45deg); transition:transform .15s; margin-right:4px; }
.about-more[open] > summary::after { transform:rotate(-135deg); }
.about-more[open] > summary { border-bottom:1px solid var(--line); }
.about { padding:14px 18px 18px; display:flex; flex-direction:column; gap:12px; }
.card { border:1px solid var(--line); border-radius:12px; background:var(--surface); padding:16px 18px; min-width:0; }
.card h2 { font-size:15px; margin-bottom:6px; }
.card p, .card li { color:var(--muted); font-size:14px; margin:0 0 6px; }
.card ul { margin:0; padding-left:18px; }
code { font:400 12.5px "JetBrains Mono",ui-monospace,monospace; background:var(--chip); padding:1px 5px; border-radius:4px; overflow-wrap:anywhere; }
dialog { border:1px solid var(--line-strong); border-radius:14px; background:var(--surface); color:var(--ink); padding:0; width:min(780px, calc(100vw - 24px)); max-height:88vh; }
dialog::backdrop { background:var(--shade); }
.dhead { position:sticky; top:0; background:var(--surface); border-bottom:1px solid var(--line); padding:16px 18px; display:flex; gap:12px; align-items:flex-start; justify-content:space-between; z-index:2; }
.dbody { padding:4px 18px 20px; }
.dsum { display:grid; grid-template-columns:repeat(auto-fit,minmax(130px,1fr)); gap:10px; margin:14px 0 4px; }
.dsum div { border:1px solid var(--line); border-radius:10px; padding:10px 12px; min-width:0; }
.dsum b { display:block; font:600 18px/1.2 "Space Grotesk",Inter,sans-serif; overflow-wrap:anywhere; }
.dsum span { font-size:12px; color:var(--muted); }
.dbody h3 { font:500 11.5px/1.3 Inter,sans-serif; text-transform:uppercase; letter-spacing:.07em; color:var(--muted); margin:20px 0 6px; }
.kv { display:grid; grid-template-columns:minmax(0,230px) minmax(0,1fr); gap:4px 16px; margin:0; }
.kv dt { font:400 12.5px/1.5 "JetBrains Mono",ui-monospace,monospace; color:var(--muted); overflow-wrap:anywhere; }
.kv dd { margin:0; overflow-wrap:anywhere; }
.dfoot { margin-top:18px; }
@media (max-width:560px) { .kv { grid-template-columns:1fr; } .kv dd { margin-bottom:8px; } }
[hidden] { display:none !important; }
</style>
</head>
<body>
<div class="page">
<header>
  <h1>Design Systems Dataset</h1>
  <p class="lede">A catalogue of publicly documented design systems with checked facts: licence, source repository, release rhythm, component counts and documentation signals. Every value names its source.</p>
  <div class="meta" id="meta"></div>
  <div class="figures" id="figures"></div>
</header>

<div class="controls">
  <div class="row1">
    <input type="search" id="q" placeholder="Search by system, organisation, licence, package…" aria-label="Search">
    <select id="sort" aria-label="Sort by">
      <option value="verified">Sort: verified first</option>
      <option value="name">Sort: name</option>
      <option value="downloads">Sort: npm downloads</option>
      <option value="components">Sort: component count</option>
      <option value="cadence">Sort: shortest release gap</option>
      <option value="org">Sort: organisation</option>
    </select>
    <select id="scopesel" aria-label="Set of systems"></select>
    <button class="btn" id="viewbtn" aria-pressed="false" title="Show every column as a table">All columns</button>
  </div>
</div>
<div class="filters" id="chips" role="group" aria-label="Filters"></div>

<div class="status"><span id="count" aria-live="polite"></span><button class="linkbtn" id="reset" hidden>Clear filters</button></div>

<div id="listview">
  <div class="list">
    <div class="head"><div>System</div><div title="Component families counted in one npm package. Manual counts are usable; automatic counts are low confidence and excluded from every aggregate.">Components (package)</div><div title="Median days between stable npm releases (x.y.z only, no rc/beta/alpha/next) in the 730 days before the collection date. Reliable when n is at least 10.">Release gap, stable only</div><div title="npm downloads in one fixed 30-day period; includes CI and mirrors, not a user count.">Downloads / month</div><div>Licence</div><div></div></div>
    <ul id="items" style="list-style:none;margin:0;padding:0"></ul>
  </div>
  <button class="btn more" id="more" hidden>Show more</button>
</div>

<div id="tableview" hidden>
  <div class="row1" style="margin-bottom:10px"><select id="group" aria-label="Column group"></select><span class="meta">Click a header to sort, hover it for the definition.</span></div>
  <div class="tablewrap"><table><thead><tr id="h"></tr></thead><tbody id="b"></tbody></table></div>
</div>

<details class="about-more"><summary>Additional information</summary><div class="about" aria-label="About the data">
  <div class="card"><h2>Core and catalogue</h2><p><b>Core</b> means the record is verified: in scope, code location identified, licence statements not in conflict. It does <b>not</b> mean every measure of the row is valid; each measure has its own validity field.</p><p><b>Catalogue</b> systems are listed with what could be checked.</p></div>
  <div class="card"><h2>Rules of the measures</h2><ul><li><b>Releases:</b> stable versions only (<code>x.y.z</code>, no rc, beta, alpha, next), last 730 days, the same for every system.</li><li>The release gap is <b>reliable only with n of at least 10</b> releases; otherwise it is flagged "low n".</li><li><b>Stale:</b> last stable release more than 365 days before the collection date.</li><li><b>Components:</b> families in one npm package. Only manual counts are usable; automatic counts are flagged and excluded from aggregates (out-of-sample check on 12 packages: median ratio automatic/manual __OOS__). Page counts of the site exist for GOV.UK and Carbon only.</li><li><b>Changelog:</b> counts only in the repository root or the main package.</li></ul></div>
  <div class="card"><h2>Reading the values</h2><ul><li><code>not_checked</code> means "could not be confirmed". It never means "no".</li><li><code>not_found</code> means "not at the accepted place", not "does not exist".</li><li>An empty field means the column does not apply.</li><li>Mentions of accessibility are not accessibility; downloads are not users; a Figma search hit is not a verified kit.</li></ul></div>
  <div class="card"><h2>Limits</h2><ul><li>A convenience sample, not a census. <span id="scopeline"></span></li><li>One collection date. Evidence links carry the commit or the version that was read.</li><li>Organisation type is unknown or weakly supported for <span id="catline"></span>.</li></ul></div>
</div></details>
</div>

<dialog id="dlg" aria-labelledby="dtitle">
  <div class="dhead"><div><h2 id="dtitle"></h2><div class="org" id="dorg"></div><div class="badges" id="dbadges"></div></div><button class="btn" id="dclose">Close</button></div>
  <div class="dbody"><div class="dsum" id="dsum"></div><div id="dfields"></div>
    <div class="dfoot"><button class="linkbtn" id="dtoggle"></button></div></div>
</dialog>

<script>
const VERSION = "__VERSION__", CHECKED = "__DATE__";
const COLS = __COLS__;
const ROWS = __ROWS__;
const MEANING = __MEANING__;
const NUMERIC = new Set(__NUMERIC__);
const URLCOLS = new Set(__URLCOLS__);
const GROUPS = __GROUPS__;
const idx = Object.fromEntries(COLS.map((c,i)=>[c,i]));
const $ = id => document.getElementById(id);
const g = (r,c) => r[idx[c]];
const el = (tag, cls, text) => { const e=document.createElement(tag); if (cls) e.className=cls; if (text!==undefined) e.textContent=text; return e; };
const fmtInt = n => n==="" ? "" : Number(n).toLocaleString("en-US");
const compact = n => n==="" ? "" : n>=1e6 ? (n/1e6).toFixed(n>=1e7?0:1)+"M" : n>=1e3 ? (n/1e3).toFixed(n>=1e4?0:1)+"k" : String(n);
const INDUSTRY = {banking:"Bank", financial_services_other:"Finance", automotive:"Automotive"};
const PUBLIC = new Set(["public_sector","public_sector_local","international_org"]);

const FILTER_GROUPS = ["Status", "Licence", "Components", "Releases", "Documentation", "Organisation"];
const FILTERS = [
  {id:"core", group:"Status", label:"Verified core", fn:r=>g(r,"verification_tier")==="core"},
  {id:"primary", group:"Status", label:"Not a duplicate listing", fn:r=>g(r,"duplicate_of")===""},
  {id:"oss", group:"Licence", label:"Open source", fn:r=>g(r,"open_source")==="yes"},
  {id:"confirmed", group:"Licence", label:"Licence confirmed", fn:r=>g(r,"license_status")==="confirmed"},
  {id:"conflict", group:"Licence", label:"Licence conflict", fn:r=>g(r,"license_status")==="conflict"},
  {id:"manual", group:"Components", label:"Manual component count", fn:r=>g(r,"component_count_validity")==="manual"},
  {id:"big", group:"Components", label:"20 or more components", fn:r=>g(r,"component_count_validity")==="manual" && Number(g(r,"component_count_package"))>=20},
  {id:"sitepages", group:"Components", label:"Documentation page count", fn:r=>g(r,"component_count_site_pages")!==""},
  {id:"reliable", group:"Releases", label:"Reliable release data (n \u2265 10)", fn:r=>g(r,"release_gap_eligible")==="yes"},
  {id:"active", group:"Releases", label:"Released in last 12 months", fn:r=>g(r,"release_status")==="active"},
  {id:"fast", group:"Releases", label:"Median gap under 14 days", fn:r=>g(r,"release_gap_eligible")==="yes" && Number(g(r,"release_gap_median_days"))<14},
  {id:"signal", group:"Releases", label:"Automated release signal", fn:r=>g(r,"release_automation_signal")==="signal_detected"},
  {id:"changelog", group:"Documentation", label:"Has changelog", fn:r=>g(r,"docs_changelog")==="yes"},
  {id:"storybook", group:"Documentation", label:"Has Storybook", fn:r=>g(r,"docs_storybook")==="yes"},
  {id:"reach", group:"Documentation", label:"Homepage reachable", fn:r=>g(r,"reachability")==="reachable"},
  {id:"public", group:"Organisation", label:"Public sector", fn:r=>PUBLIC.has(g(r,"category"))},
  {id:"finance", group:"Organisation", label:"Banks and finance", fn:r=>g(r,"industry")==="banking"||g(r,"industry")==="financial_services_other"},
  {id:"auto", group:"Organisation", label:"Automotive", fn:r=>g(r,"industry")==="automotive"},
];
const FDEF = Object.fromEntries(FILTERS.map(f=>[f.id,f]));
const SCOPES = [["","All sets"],["original_323","Original set, in scope"],["banking_extension","Banking extension"],["automotive_extension","Automotive extension"],["out_of_scope","Out of scope"]];
const active = new Set();
let view = "list", limit = 60, sortCol = null, asc = true, showAll = false, current = null;

$("meta").textContent = "Version " + VERSION + " · sources read on " + CHECKED + " · " + ROWS.length + " systems · " + COLS.length + " fields";
const figures = [
  [ROWS.length, "design systems listed"],
  [ROWS.filter(FDEF.core.fn).length, "in the verified core"],
  [ROWS.filter(FDEF.oss.fn).length, "with an open-source licence"],
  [ROWS.filter(FDEF.reliable.fn).length, "with reliable release data (n \u2265 10)"],
  [ROWS.filter(FDEF.manual.fn).length, "with a manual component count"],
];
const nScope = v => ROWS.filter(r=>g(r,"scope")===v).length;
$("scopeline").textContent = "Original set: " + nScope("original_323") + " in scope; extensions searched on purpose: " + nScope("banking_extension") + " banking, " + nScope("automotive_extension") + " automotive; " + nScope("out_of_scope") + " out of scope.";
$("catline").textContent = ROWS.filter(r=>g(r,"category")==="unknown"||g(r,"category_basis")==="wikidata_name_match"||g(r,"category_basis")==="organisation_name_review").length + " of " + ROWS.length + " systems";
$("figures").replaceChildren(...figures.map(([v,l])=>{ const d=el("div","fig"); d.append(el("b","",fmtInt(v)), el("span","",l)); return d; }));

// Filters combine across groups (AND) and within a group (OR), so "Banks" or "Automotive" widens the list.
function groupsOk(r, except) {
  const byGroup = new Map();
  for (const id of active) { const f=FDEF[id]; if (!byGroup.has(f.group)) byGroup.set(f.group, []); byGroup.get(f.group).push(f.fn); }
  for (const [grp, fns] of byGroup) { if (grp===except) continue; if (!fns.some(fn=>fn(r))) return false; }
  return true;
}
function chips() {
  const base = baseRows();
  $("chips").replaceChildren(...FILTER_GROUPS.map(gname => {
    const wrap = el("div", "fgroup");
    wrap.append(el("div", "fgroup-title", gname));
    const row = el("div", "chips");
    for (const f of FILTERS.filter(x=>x.group===gname)) {
      const b = el("button", "chip"); b.type = "button"; b.setAttribute("aria-pressed", String(active.has(f.id)));
      const n = base.filter(r => groupsOk(r, f.group) && f.fn(r)).length;
      b.append(document.createTextNode(f.label), el("i", "", String(n)));
      b.onclick = () => { active.has(f.id) ? active.delete(f.id) : active.add(f.id); limit=60; update(); };
      row.append(b);
    }
    wrap.append(row);
    return wrap;
  }));
}
function baseRows() { const q=$("q").value.trim().toLowerCase(), sc=$("scopesel").value; let out = sc ? ROWS.filter(r=>g(r,"scope")===sc) : ROWS; return q ? out.filter(r=>r.join(" ").toLowerCase().includes(q)) : out; }
function numSort(a,b,c,dir) { const x=g(a,c), y=g(b,c); if (x===y) return 0; if (x==="") return 1; if (y==="") return -1; return dir*(x-y); }
function filtered() {
  let out = baseRows().filter(r=>groupsOk(r, null));
  if (view==="table" && sortCol!==null) {
    const i=idx[sortCol];
    out = out.slice().sort((a,b)=> NUMERIC.has(sortCol) ? numSort(a,b,sortCol,asc?1:-1) : (asc?1:-1)*String(a[i]).localeCompare(String(b[i])));
  } else {
    const s=$("sort").value;
    out = out.slice().sort((a,b)=> s==="downloads" ? numSort(a,b,"npm_downloads_last_month",-1) : s==="components" ? numSort(a,b,"component_count_package",-1)
      : s==="cadence" ? numSort(a,b,"release_gap_median_days",1)
      : s==="verified" ? ((g(b,"verification_tier")==="core")-(g(a,"verification_tier")==="core") || String(g(a,"design_system")).localeCompare(String(g(b,"design_system"))))
      : s==="org" ? String(g(a,"organisation")).localeCompare(String(g(b,"organisation")))
      : String(g(a,"design_system")).localeCompare(String(g(b,"design_system"))));
  }
  return out;
}
function badges(r) {
  const out=[];
  if (g(r,"verification_tier")==="core") out.push(el("span","badge core","Core"));
  if (g(r,"open_source")==="yes") out.push(el("span","badge oss","Open source"));
  if (INDUSTRY[g(r,"industry")]) out.push(el("span","badge",INDUSTRY[g(r,"industry")]));
  if (PUBLIC.has(g(r,"category"))) out.push(el("span","badge","Public sector"));
  if (g(r,"in_scope")==="no") out.push(el("span","badge","Out of scope"));
  if (g(r,"duplicate_of")!=="") out.push(el("span","badge warn","Duplicate listing, not counted"));
  if (g(r,"npm_mapping_verified")==="manual_rejected") out.push(el("span","badge warn","npm mapping rejected"));
  if (g(r,"release_status")==="stale") out.push(el("span","badge warn","Stale"));
  if (g(r,"license_status")==="conflict") out.push(el("span","badge warn","Licence conflict"));
  return out;
}
function link(href, text) { const a=el("a","",text); a.href=href; a.target="_blank"; a.rel="noopener"; a.addEventListener("click", e=>e.stopPropagation()); return a; }
function metric(label, value, sub, flag, flagTitle) {
  const d=el("div","num"); d.append(el("span","lbl",label));
  if (value==="") d.append(el("span","none","\u2013")); else { d.append(document.createTextNode(value)); if (sub) d.append(el("small","",sub)); }
  if (flag) { const f=el("span","flag",flag); if (flagTitle) f.title=flagTitle; d.append(f); }
  return d;
}
function compCell(r) {
  const cc=g(r,"component_count_package"), v=g(r,"component_count_validity"), pages=g(r,"component_count_site_pages");
  const sub = pages!=="" ? pages + " pages on site" : (v==="manual" ? "manual count" : "");
  if (v==="invalid") return metric("Components (package)", "", "", "automatic count withdrawn", "The automatic result did not measure UI components; see the detail panel.");
  return metric("Components (package)", cc===""?"":String(cc), sub, v==="low_confidence" ? "automatic \u00b7 low confidence" : "", "Automatic, uncalibrated count. Excluded from every aggregate.");
}
function gapCell(r) {
  const gap=g(r,"release_gap_median_days"), n=g(r,"release_count_used"), rel=g(r,"release_gap_eligible");
  return metric("Release gap, stable only", gap===""?"":gap+" days", gap===""?"":"n = "+n+(g(r,"release_automation_signal")==="signal_detected"?" \u00b7 automated":""),
    gap!=="" && rel!=="yes" ? "low n" : "", "Fewer than 10 stable releases in 24 months: the median is not reliable.");
}
function renderList(list) {
  const frag=document.createDocumentFragment();
  list.slice(0,limit).forEach(r=>{
    const li=el("li","item"); li.tabIndex=0; li.setAttribute("role","button");
    const main=el("div","main"); main.append(el("div","name",g(r,"design_system")), el("div","org",g(r,"organisation")));
    const bd=el("div","badges"); bd.append(...badges(r)); main.append(bd);
    const dl=g(r,"npm_downloads_last_month");
    const lic=el("div","lic"); lic.append(el("span","lbl","Licence"));
    if (g(r,"license_status")==="conflict") { lic.append(document.createTextNode(g(r,"license"))); lic.append(el("span","flag","conflicting statements")); }
    else if (g(r,"license")) lic.append(document.createTextNode(g(r,"license"))); else lic.append(el("span","none", g(r,"license_status")==="no_public_code" ? "no public code" : "not confirmed"));
    const links=el("div","links");
    if (/^https?:/.test(g(r,"url"))) links.append(link(g(r,"url"),"Site"));
    if (g(r,"source_repo_url")) links.append(link(g(r,"source_repo_url"),"Code"));
    li.append(main, compCell(r), gapCell(r), metric("Downloads / month", dl===""?"":compact(dl)), lic, links);
    li.addEventListener("click", ()=>openRow(r)); li.addEventListener("keydown", e=>{ if (e.key==="Enter"||e.key===" ") { e.preventDefault(); openRow(r); } });
    frag.appendChild(li);
  });
  $("items").replaceChildren(frag);
  if (!list.length) $("items").append(el("li","empty","No system matches. Try fewer filters or a shorter search."));
  $("more").hidden = list.length<=limit; $("more").textContent = "Show " + Math.min(60, list.length-limit) + " more";
}
function cls(v) { return (v==="yes"||v==="core"||v==="confirmed"||v==="reachable") ? "v-yes" : (v==="no"||v==="catalog") ? "v-no"
  : (v==="not_checked"||v==="unknown"||v==="blocked_or_error"||v==="dead_confirmed"||v==="conflict"||v==="invalid"||v==="stale"||v==="not_found"||v==="low_confidence"||v==="manual_rejected") ? "v-nc" : ""; }
function tableCols() { const gr=$("group").value; return gr ? ["design_system"].concat(GROUPS[gr].filter(c=>c!=="design_system")) : COLS; }
function renderTable(list) {
  const cols=tableCols();
  $("h").replaceChildren(...cols.map(c=>{ const th=el("th", c===sortCol?(asc?"sorted-asc":"sorted-desc"):"", c); th.title=MEANING[c]||""; th.onclick=()=>{ asc=(sortCol===c)?!asc:true; sortCol=c; update(); }; return th; }));
  const frag=document.createDocumentFragment();
  list.forEach(r=>{ const tr=el("tr"); tr.addEventListener("click", e=>{ if (e.target.tagName!=="A") openRow(r); });
    cols.forEach(c=>{ const v=r[idx[c]], td=el("td", NUMERIC.has(c)?"r":cls(v)); td.title=v;
      if (URLCOLS.has(c) && /^https?:\/\//.test(v)) td.append(link(v,v)); else td.textContent=v; tr.appendChild(td); });
    frag.appendChild(tr); });
  $("b").replaceChildren(frag);
}
function linkify(parent, text) {
  String(text).split(/(https?:\/\/[^\s;\])]+)/).forEach((p,i)=>{ if (i%2) parent.appendChild(link(p,p)); else if (p) parent.appendChild(document.createTextNode(p)); });
}
function openRow(r) {
  current=r;
  $("dtitle").textContent = g(r,"design_system"); $("dorg").textContent = g(r,"organisation");
  $("dbadges").replaceChildren(...badges(r));
  const cc=g(r,"component_count_package"), gap=g(r,"release_gap_median_days"), dl=g(r,"npm_downloads_last_month"), pages=g(r,"component_count_site_pages"), cv=g(r,"component_count_validity");
  const sum=[[(g(r,"license")||"\u2013")+(g(r,"license_status")==="conflict"?" (conflict)":""),"licence"],
    [cc===""?(cv==="invalid"?"withdrawn":"\u2013"):cc+(cv==="manual"?" (manual)":" (automatic, low confidence)"),"components in package"],
    [gap===""?"\u2013":gap+" days, n = "+g(r,"release_count_used")+(g(r,"release_gap_eligible")==="yes"?"":" (low n)"),"median gap, stable releases"],
    [dl===""?"\u2013":fmtInt(dl),"npm downloads / month"]];
  if (pages!=="") sum.splice(1,0,[pages,"component pages on site"]);
  $("dsum").replaceChildren(...sum.map(([v,l])=>{ const d=el("div"); d.append(el("b","",String(v)), el("span","",l)); return d; }));
  const body=$("dfields"); body.replaceChildren(); let hiddenCount=0;
  Object.entries(GROUPS).forEach(([name,cols])=>{
    const items = cols.filter(c=>{ const v=r[idx[c]]; if (v==="") return false; if (!showAll && (v==="not_checked"||v==="none")) { hiddenCount++; return false; } return true; });
    if (!items.length) return;
    const dl2=el("dl","kv");
    items.forEach(c=>{ const dt=el("dt","",c); dt.title=MEANING[c]||""; const dd=el("dd",cls(r[idx[c]])); linkify(dd, r[idx[c]]); dl2.append(dt,dd); });
    body.append(el("h3","",name), dl2);
  });
  $("dtoggle").textContent = showAll ? "Hide fields that were not checked" : "Show " + hiddenCount + " fields that were not checked";
  $("dtoggle").hidden = !showAll && hiddenCount===0;
  if (!$("dlg").open) $("dlg").showModal();
}
$("dtoggle").addEventListener("click", ()=>{ showAll=!showAll; if (current) openRow(current); });
$("dclose").addEventListener("click", ()=>$("dlg").close());
$("dlg").addEventListener("click", e=>{ if (e.target===$("dlg")) $("dlg").close(); });
function update() {
  const f=filtered(); chips();
  $("count").textContent = f.length===ROWS.length ? "All " + ROWS.length + " systems" : f.length + " of " + ROWS.length + " systems";
  $("reset").hidden = !(active.size || $("q").value.trim() || $("scopesel").value);
  $("listview").hidden = view!=="list"; $("tableview").hidden = view!=="table"; $("sort").hidden = view!=="list";
  if (view==="list") renderList(f); else renderTable(f);
}
const gsel=$("group");
[["","All " + COLS.length + " columns"]].concat(Object.keys(GROUPS).map(k=>[k,k])).forEach(([v,l])=>{ const o=el("option","",l); o.value=v; gsel.appendChild(o); });
gsel.value="Identity and scope";
$("q").addEventListener("input", ()=>{ limit=60; update(); });
$("sort").addEventListener("change", update); gsel.addEventListener("change", update);
$("more").addEventListener("click", ()=>{ limit+=60; update(); });
$("reset").addEventListener("click", ()=>{ active.clear(); $("q").value=""; $("scopesel").value=""; limit=60; update(); });
SCOPES.forEach(([v,l])=>{ const o=el("option","",l + (v ? " (" + nScope(v) + ")" : " (" + ROWS.length + ")")); o.value=v; $("scopesel").appendChild(o); });
$("scopesel").addEventListener("change", ()=>{ limit=60; update(); });
$("viewbtn").addEventListener("click", ()=>{ view = view==="list" ? "table" : "list"; $("viewbtn").setAttribute("aria-pressed", view==="table"); $("viewbtn").textContent = view==="table" ? "Simple list" : "All columns"; update(); });
update();
</script>
</body>
</html>
'''


def main():
    js = lambda o: json.dumps(o, ensure_ascii=False).replace('</', '<\\/')
    html = (HTML.replace('__VERSION__', VERSION).replace('__OOS__', str(load_json('manual_counts_v32.json')['out_of_sample']['median_ratio'])).replace('__DATE__', CHECK_DATE).replace('__COLS__', js(COLS))
            .replace('__ROWS__', js(DATA)).replace('__NUMERIC__', js(NUMERIC)).replace('__URLCOLS__', js(URLCOLS))
            .replace('__GROUPS__', js(GROUPS)).replace('__MEANING__', js(MEANING)))
    p = os.path.join(OUT, f'design_systems_{VERSION}.html')
    open(p, 'w', encoding='utf-8').write(html)
    print('written', p, len(html), 'bytes;', len(DATA), 'rows,', len(COLS), 'columns')


if __name__ == '__main__':
    main()
