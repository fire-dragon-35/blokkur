# DESIGN.md — blokkur

**Status: locked, v1.12 (19 Dec 2026).** Every blokkur UI follows this file.
Change it only on purpose: bump the version and note the change in the changelog at the bottom.

A dark, warm, data-first interface with an old-tavern mood. The chrome is warm neutral plus one gold accent, and every other colour is data.
The model is a ledger: a dense list of packages where every number has its own aligned column.

---

## 1. Principles

1. **Colour means data.** Chrome is warm neutral plus one gold accent (`accent`: active tab, focus ring, panel inner line). Any other colour carries information: a package tier (§2.2) or a change up or down (§2.3).
2. **Numbers stand out.** Tabular figures in `text` at weight 500; the words around them are `text-secondary`.
3. **Dense but calm.** Hairline dividers instead of boxes, few surfaces, no decoration.
4. **One way to say a thing.** One number format, one selected state, one link style.
5. **Everything visible.** Stats are shown in the row, not hidden behind hover or popovers.

---

## 2. Colour

### 2.1 Neutrals

Warm browns (slight red-yellow tint); light mode is parchment. Dark is the default.

| Token            | Dark      | Light     | Use                                             |
| ---------------- | --------- | --------- | ----------------------------------------------- |
| `bg`             | `#16100B` | `#F3EBDD` | Page background                                 |
| `surface`        | `#21180F` | `#FBF6EC` | Panels, tiles                                   |
| `surface-hover`  | `#2A1F14` | `#EFE5D3` | Row and card hover                              |
| `border`         | `#4A3722` | `#CDB994` | Panel borders, secondary controls               |
| `divider`        | `#2E2216` | `#E2D6BD` | Row dividers                                    |
| `text`           | `#EDE3D1` | `#2A1E12` | Primary text and numbers                        |
| `text-secondary` | `#A8977C` | `#6B5A42` | Labels, metadata, column headers                |
| `text-disabled`  | `#6B5B45` | `#A1927A` | Disabled labels, cancelled states               |
| `accent`         | `#C9A45C` | `#7A5C14` | Chrome only: active tab, focus ring, panel line |

### 2.2 Tier colours

The score shown is a block's percentile within its own list (npm, PyPI or MCP servers): the best is 100, the worst 0. The tier is a fixed range of that score, assigned with it by `assign_scores()`; rows with no score get no tier. The colour goes in exactly three places: the **package name text**, the **tier marker** and the **score gauge** (§7). The tier marker is a small block before the name. Never on backgrounds, borders, badges or whole rows, and never on anything that isn't a tier.

| Tier | Score  | Dark                 | Light     |
| ---- | ------ | -------------------- | --------- |
| 5    | score 95–100 | `#FF8000`            | `#B03A0A` |
| 4    | score 80–95 | `#B55CF2`            | `#7E22CE` |
| 3    | score 50–80 | `#3D8EF0`            | `#1D4ED8` |
| 2    | score 20–50 | `#1EFF00`            | `#11702F` |
| 1    | score 0–20 | `#9D9D9D`            | `#75695A` |

Refer to tiers by number ("tier 5"). Never use game words such as "legendary", "epic" or "rare".
Every page that colours names by tier shows a tier legend.

### 2.3 Change colours

| Token  | Dark      | Light     | Use             |
| ------ | --------- | --------- | --------------- |
| `up`   | `#4ADE80` | `#137A3A` | Positive change |
| `down` | `#F87171` | `#C41F1F` | Negative change |

Always pair them with a glyph, `▲` or `▼`, so meaning never depends on colour alone and `up` is never mistaken for tier 3.

### 2.4 Status without colour

A status that is neither a tier nor a change (CI pass or fail, vulnerabilities, archived) is shown in greys and words, not hues:

| State                         | Colour                 |
| ----------------------------- | ---------------------- |
| Normal or passed              | `text-secondary`       |
| Needs attention or failed     | `text` (the highlight) |
| Cancelled, missing or skipped | `text-disabled`        |

Show a legend wherever such a strip appears.

---

## 3. Typography

- **Font:** Inter, falling back to `system-ui, sans-serif`, for body, numbers and code. Headings and panel titles use Cinzel (self-hosted, Fontsource), falling back to Georgia.
- **Numbers:** always `font-variant-numeric: tabular-nums`.
- **Weights:** 400 and 500 only.
- **Case:** sentence case everywhere. Column headers render as small caps with 0.06em letter spacing.
- **Panels:** 1px `border`, a 2px-inset `accent` line at 30% opacity, radius 4px. No images or textures.

| Role                           | Size | Weight           | Colour                           |
| ------------------------------ | ---- | ---------------- | -------------------------------- |
| Page title                     | 17px | 500              | `text`                           |
| Wordmark                       | 15px | 500              | `text`                           |
| Package name                   | 14px | 500              | tier colour                      |
| Row line                       | 13px | 400, numbers 500 | `text-secondary`, numbers `text` |
| Table body, controls           | 13px | 400              | `text`                           |
| Summary text                   | 12px | 400              | `text-secondary`                 |
| Column header, label, metadata | 11px | 400              | `text-secondary`                 |
| Delta (`▲ 6.00%`)              | 11px | 400              | `up` / `down`                    |
| Chart axis                     | 10px | 400              | `text-secondary`                 |

---

## 4. Number formatting

The decimal separator is a dot. Use two decimals unless the value is a whole count under 1,000 or a score.

| Value                                | Rule                                                           | Example                        |
| ------------------------------------ | -------------------------------------------------------------- | ------------------------------ |
| Count ≥ 1,000                        | Compact `k` / `m` / `b`, 2 decimals                            | `14.20k`, `212.40m`, `1.10b`   |
| Count < 1,000                        | Whole number                                                   | `31`, `220`                    |
| Blokkur score and sub-scores (0–100) | Whole number                                                   | `86`                           |
| Scorecard total (0–10)               | 2 decimals                                                     | `7.10`                         |
| Scorecard check (0–10)               | Whole number                                                   | `8`                            |
| Percentage                           | 2 decimals                                                     | `94.00%`                       |
| Change                               | Glyph, then the value                                          | `▲ 6.00%`, `▼ 3.20%`           |
| Relative time                        | Short unit: `m` < 1h, `h` < 1d, `d` < 90d, `mo` < 1y, then `y` | `9m`, `3h`, `20d`, `3mo`, `2y` |
| Missing value                        | Em dash                                                        | `—`                            |
| Version                              | As published                                                   | `0.29.0`                       |

Use a real minus sign (`−`), not a hyphen. Never write a number inside a label (`14 sold`): give it its own aligned cell.

---

## 5. Alignment

- Every column is left-aligned, and its content starts exactly at the header's left edge: icons, gauges and tier markers included.
- Inside a cell, stats are lines (§7, Row), not a label/value grid.
- A data list is a real `<table>` (`th scope="col"` / `scope="row"`). A CSS grid is allowed when the alignment rules above still hold.

---

## 6. Layout and spacing

Raw values (colours, fonts, sizes, spacing) live only in `web/src/ui/tokens.css`. Feature code uses the `ui` components and the spacing names `hair`, `line`, `group`, `item`, `section`, `landing`; no `gap={n}`. Pages use `Page` with `Section` (heading, then content one `group` apart; sections one `section` apart; landing sections one `landing` apart).

- **Width.** One content width for the whole site: `ui` `Container` with `--container-max: 76rem` (1216px). Navbar, pages and footer share it, so their edges line up.
- **Footer.** `ui` `Footer`, centred: brand, then one centred link row (Packages · MCP servers · How it works · Pricing · Sources · Terms · GitHub) and `© 2026 blokkur`. No titled columns, no tagline. Data credits and licences (ecosyste.ms CC BY-SA 4.0) live on the Sources page (`#/sources`, nav link "Sources"): every source with what it gives, then the licences; never state a licence we have not checked.

- Base unit 4px. Steps: 4, 8, 12, 16, 24.
- Page padding 24px. Panel padding 12–16px. Cell padding 12px.
- Gap between tiles 8px. At most two tiles per row on mobile, four on desktop.
- Tables scroll sideways inside their panel on narrow screens; the page itself never does. Scrollbars are thin and themed (`scrollbar-width: thin`, thumb in `border`, transparent track), never the native default.

| Element                        | Radius       |
| ------------------------------ | ------------ |
| Outer panel                    | 12px         |
| Tile, chart panel              | 8px          |
| Buttons, inputs                | 8px          |
| Chips, nav, segmented controls | 999px (pill) |

No shadows, gradients or glows. Depth comes only from `surface` against `bg`.

---

## 7. Components

**Header.** Logo mark and wordmark on the left, pill nav, search on the right. Solid, never glass: `surface` background, `border` hairline below, no blur, no shadow.

**Motion.** Only `opacity` and `background-color`, 120ms, ease-out, on links, buttons and pager, plus a 120ms fade-in of new rows. Never on row hover, `height`, `width` or `top`. Off under `prefers-reduced-motion: reduce`. A page change keeps the old rows until the new ones arrive and scrolls to the table top without smooth scrolling.

**Nav and range chips.** Unselected: transparent, 1px `border`, `text-secondary`. Selected: `text` fill, `bg` label. This inverted fill is the only selected state.

**Row (the core view).** One row per package or MCP server. Nothing is hidden behind a click or hover. Code: `web/src/components/row/`.

- Columns, in order: package or server · (servers: what it does) · score (the gauge only) · adoption · maintenance · quality · security. Each part column opens with its part score as `N/100` with the `score` icon, set larger with a hairline under it, which marks nothing else; no other icon appears in two columns. The How it works page gives the formulas. An input we could not observe counts as a neutral 0.5 in its part, and its line says so in italics (`no Scorecard overall data, counted as neutral`). With no adoption input the gauge reads `not enough data`. Inputs that are optional (coverage, release, trend) stay hidden.
- The first column opens with a lead: tier marker and name (linked to the repo), version, description, then the install commands. Every other cell is lines only.
- Every piece of data is one line, and every line looks the same: a 12px icon, then the text, 13px, `text-secondary`, with 4px between lines. There is no head line or bigger first value.
- A change is a glyph and a percentage in `up` or `down`: `▲ 12.00% downloads past 90 days`. A quantity is the number first, in `text` at weight 500, then its unit in words: `14.20k stars`, `2.00b downloads past 30 days`, `8.20/10 Scorecard`. An event starts with its verb, and its time is the number: `pushed to GitHub 4h ago`, `v7.1.2 released 12h ago`.
- A list of names (registry and kind, labels, works with, server badges) is one line of pills. A single value is plain text.
- A line without an icon starts at the column edge: the score gauge, and the topics line `#a #b #c` (always last).
- Problems are red, the whole line: vulnerabilities above 0, deprecated, no CI, stale or archived repo, missing data. Nothing else is red.
- Lower case, except proper nouns (GitHub, PyPI, CI) and package names.
- The install command is the only bordered element: grey, copyable.
- A missing value is no line; never print `—` in a row.

Header row: 11px `text-secondary`, no fill. Rows are separated by `divider`, with none under the last row.

**Tier marker.** The logo cube (§8) at 12px in the tier colour: left face at full colour, right face at 70% opacity, top face at 45%. It sits before the package name, vertically centred, and is decorative (`aria-hidden`): the tier is also in the name colour and the legend. Tier legends use it at 10px before each tier number.

**Score gauge.** A half circle, 48 × 28px: track `text-secondary` at 30%, arc filled to the score in the tier colour, the whole number inside in the tier colour at weight 500.

**Charts and sparklines.** Lines and bars use `text-secondary`; the current or highlighted value uses `text`. Gridlines use `divider`. Use tier colours only when the series is a tier.

**Buttons.** Primary (at most one per view): `text` fill, `bg` label. Secondary: transparent, 1px `border`, `text` label. Icon buttons: 44 × 44px, 1px `border`, icon `text-secondary`, `text` on hover.

**Links.** `text` colour, underlined, `text-underline-offset: 3px`.

**Focus.** 2px `text` outline with a 2px offset. Never coloured.

**Icons.** Outline style, 16–18px, `text-secondary`; `text` on hover or when active.

**Pager.** Under each table: secondary buttons `‹ Prev` and `Next ›` around `Page 3 of 2,000`, centred. Ten rows a page, no infinite scroll; the page is in the URL (`?page=3`). Prev is disabled on page 1, Next on the last page.

**Footnotes.** 11px `text-secondary` under the panel: legends, a link to How it works, last update.

---

### Landing (`#/`)

Top to bottom: hero, agent demo, live top 5 lists, tier legend, footer.

- **Hero.** One `Grid` row, two equal columns (6 + 6, stacked below `md`). Left: headline "Package and MCP server rankings for your agent" (`Heading` display), subhead "Stop reinventing the wheel. Start building with already tried and proven solutions." (lg, secondary grey). Under it one copyable `ui` `Code` line, "Read <origin>/get-started.md and set up blokkur" (the setup details live in `public/get-started.md`). Vertically centred against the art. Right: the cottage, right edge on the container edge. No other copy box, no buttons. The navbar has only Packages, MCP servers, How it works and Pricing; the footer has every link. Old `#/integrate` links open the landing page. The headline left edge and the art right edge line up with the sections below.
- **Art.** An original isometric pixel-art storybook cottage on a grass island, with building blocks in the tier colours (`features/landing/cottage.png`, 142×164, about 4 KB, scaled 2× (max 284px) with `image-rendering: pixelated`, 70% opacity and 60% saturation so it sits back). Only animation: chimney smoke, CSS keyframes. Fixed-size box, `aria-hidden`, static under `prefers-reduced-motion`. The generator script is not in the repo; edit the PNG or regenerate.
- **Layout.** Every section is a `ui` `Grid` row in the page container: hero 6 + 6, demo one panel (conversation 5 + results 7), top lists 6 + 6, tier legend. Stacked below 768px (hero too). No layout CSS on grid children. Sections are one `--space-landing` apart (`--space-landing`: 3rem, 4rem from 768px).
- **Agent demo.** An agent asks blokkur what to use. One panel, no fixed tall height. Left: the question typed out character by character (28ms each, a small timer, no library); then a 0.7s pause before blokkur answers (call, then rows from 1.3s, then the build-yourself reply at 2.1s), the real `search_blocks(labels: [...])` call, then blokkur's reply "Use these. Build the rest yourself: <the part only the app can build>." (the goal is to reuse as much as possible, not everything). Right: up to 3 packages and 2 MCP servers from the database, each row two columns: left the tier marker, name and registry, then one detail line; right the score gauge in its own column (details never run under it). Below the panel content only the example dots, at a fixed position: every scenario is rendered in the same grid cell (the inactive ones `visibility: hidden`, `aria-hidden`), so the panel is always as tall as the tallest scenario and never changes height; data loads 600px before the panel scrolls into view. No text there. Detail line (download icon and `N past 30 days`, trend past 90 days with ▲/▼, contributors, vulnerabilities; missing values omitted). Three scenarios in `agent-scenarios.ts` cycle every 8s with dots (click only); scenarios without rows are skipped. Data loads once when the panel scrolls into view. Reduced motion: no typing, no cycling.
- **Top 5.** Two lists, Top 5 packages and Top 5 MCP servers: rank, tier marker and name, registry, score, one font size per row, labels gray. A See all link under each, and the real counts (`N packages · M MCP servers ranked`, formatted per §4).
- **Tier legend.** The tier legend, and a link to How it works. The score tiles and data sources live on the How it works page.

### How it works (`#/how`)

A `ui` `Page` with title and one-line intro, then sections one `gap` apart: the score formula and tier legend with ranges; four panels (Grid 6 + 6), one per part, with its weight and each input and scale (one text size, scales grey); missing data; sources as a list, each linked with what it provides; how often the sync runs. The formulas live only here. Packages and servers pages keep the tier legend, a link here, and the update time.

---

## 8. Logo

The mark is a cube: one block seen from above, drawn as three faces in a 24-unit viewBox.
Left face `text` (#EDEDED), right face `#BDBDBD`, top face `text-secondary` (#8A8A8A). `#BDBDBD` is used for the logo only.
Show it at 20px in the header, beside the wordmark `blokkur` set in lower case.
Never add effects, outlines or other colours (tier markers are the one coloured use, §7), and never change the wordmark's case.

```svg
<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
  <polygon points="12,2 22,7.5 12,13 2,7.5"     fill="#8A8A8A"/>  <!-- top -->
  <polygon points="2,7.5 12,13 12,22.5 2,17"    fill="#EDEDED"/>  <!-- left -->
  <polygon points="22,7.5 12,13 12,22.5 22,17"  fill="#BDBDBD"/>  <!-- right -->
</svg>
```

Add `stroke` in the same colour as each face, 0.6 units with round joins, to close hairline gaps between faces.

---

## 9. Accessibility

- Text contrast is at least 4.5:1 against its background. `text-secondary` on `surface` is about 5.3:1. `text-disabled` is for non-text marks only.
- Touch targets are at least 44 × 44px.
- Meaning never relies on colour alone: use glyphs (`▲ ▼`), words or a legend.
- Charts and strips get `role="img"` and an `aria-label` that states the data. Decorative SVG gets `aria-hidden="true"`.
- Use real `<button>`, `<a href>` and `<label>` elements.

---

## 10. Do and don't

| Do                                                                   | Don't                                       |
| -------------------------------------------------------------------- | ------------------------------------------- |
| Colour package names and tier markers by tier                        | Colour rows, badges, buttons or backgrounds |
| `212.40m`, `14.20k`                                                  | `212,400,000` or `212.4M`                   |
| `31` open issues                                                     | `31.00` open issues                         |
| `▲ 6.00%` in `up`                                                    | Green with no glyph                         |
| A problem (vulnerabilities, no CI, stale or archived repo) in `down` | Red for anything that is fine               |
| Inverted white chip for selection                                    | A blue, violet or gold accent               |
| All stats in the row                                                 | Hover cards or popovers for data            |
| "Tier 5"                                                             | "Epic"                                      |

---

## 11. CSS tokens

```css
:root {
  --bg: #0e0e0e;
  --surface: #171717;
  --surface-hover: #1f1f1f;
  --border: #262626;
  --divider: #1f1f1f;
  --text: #ededed;
  --text-secondary: #8a8a8a;
  --text-disabled: #525252;

  --tier-5: #ff8000;
  --tier-4: #b55cf2;
  --tier-3: #3d8ef0;
  --tier-2: #1eff00;
  --tier-1: #9d9d9d;

  --up: #4ade80;
  --down: #f87171;

  --font: "Inter", system-ui, sans-serif;
  --radius-panel: 12px;
  --radius-tile: 8px;
  --radius-control: 8px;
  --radius-pill: 999px;
  --target-min: 44px;
}

[data-theme="light"] {
  --bg: #fafafa;
  --surface: #ffffff;
  --surface-hover: #f4f4f5;
  --border: #e4e4e7;
  --divider: #ececef;
  --text: #18181b;
  --text-secondary: #71717a;
  --text-disabled: #a1a1aa;

  --tier-5: #c2410c;
  --tier-4: #7e22ce;
  --tier-3: #1d4ed8;
  --tier-2: #15803d;
  --tier-1: #a1a1aa;

  --up: #16a34a;
  --down: #dc2626;
}

body {
  font-family: var(--font);
  font-variant-numeric: tabular-nums;
  background: var(--bg);
  color: var(--text);
}
:focus-visible {
  outline: 2px solid var(--text);
  outline-offset: 2px;
}
```

---

## Changelog

- **v1.12 (19 Dec 2026):** The score shown is the percentile within the list; tiers are fixed score ranges (95, 80, 50, 20) (§2.2).
- **v1.11 (19 Dec 2026):** Tiers are percentiles within each list (top 5%, 20%, 50%, 80%, bottom 20%), stored as `tier`, no longer fixed score cut-offs (§2.2).
- **v1.10 (18 Dec 2026):** How it works page (`#/how`); score tiles, sources and table footnotes move there (§7).
- **v1.9 (18 Dec 2026):** Landing on frame's Grid; agent demo; top 5 lists replace the tabbed top 10 (§7).
- **v1.8 (18 Dec 2026):** Landing page at `#/`; packages move to `#/packages` (§7).
- **v1.7 (18 Dec 2026):** Solid navbar and motion rules (§7).
- **v1.6 (18 Dec 2026):** Pager: ten rows a page instead of infinite scroll, page in the URL; `downloads in 90 days` is now `downloads past 90 days` (§7).
- **v1.5 (18 Dec 2026):** Warm "old tavern" theme: warm neutrals, gold `accent`, Cinzel headings, double-line panels, small-caps column headers; light tier, `up`, `down` values darkened to keep AA on parchment (§1, §2, §3).

- **v1.4 (18 Dec 2026):** One column per score part (adoption, maintenance, quality, security), each opening with `N/100`; the `score` icon marks only a part score (§7).
- **v1.3 (18 Dec 2026):** Uniform rows: every datum is one icon line with a bold number, columns are left-aligned to their headers, and the score ring is replaced by a tier-coloured half gauge (§1, §2.2, §5, §7).

- **v1.2 (16 Dec 2026):** New mark: the four-block checker is replaced by a cube, for the logo and the tier marker (§7, §8).

- **v1.1 (16 Dec 2026):** Tier marker added: a small tier-coloured copy of the logo mark before each name and in tier legends (§2.2, §7).

- **v1.0 (16 Dec 2026):** First locked version. Adapted from the Ledger dashboard spec for blokkur: tiers from the score, `b` suffix, scores and Scorecard formats, `mo`/`y` relative time, greyscale status (§2.4), the package list layout, logo, accessibility, and a ban on hover-only data.
