# DESIGN.md — blokkur

**Status: locked, v1.2 (16 Dec 2026).** Every blokkur UI follows this file.
Change it only on purpose: bump the version and note the change in the changelog at the bottom.

A dark, neutral, data-first interface. The chrome is greyscale, and colour is used only for data.
The model is a ledger: a dense list of packages where every number has its own aligned column.

---

## 1. Principles

1. **Colour means data.** Backgrounds, borders, buttons, tabs, links and icons are greyscale. If something has a colour, it carries information: a package tier (§2.2) or a change up or down (§2.3).
2. **Numbers line up.** Tabular figures, right-aligned, decimals in line.
3. **Dense but calm.** Hairline dividers instead of boxes, few surfaces, no decoration.
4. **One way to say a thing.** One number format, one selected state, one link style.
5. **Everything visible.** Stats are shown in the row, not hidden behind hover or popovers.

---

## 2. Colour

### 2.1 Neutrals

Pure greys (R = G = B), so tier colours stay clean. Dark is the default.

| Token | Dark | Light | Use |
|---|---|---|---|
| `bg` | `#0E0E0E` | `#FAFAFA` | Page background |
| `surface` | `#171717` | `#FFFFFF` | Panels, tiles |
| `surface-hover` | `#1F1F1F` | `#F4F4F5` | Row and card hover |
| `border` | `#262626` | `#E4E4E7` | Panel borders, secondary controls |
| `divider` | `#1F1F1F` | `#ECECEF` | Row dividers |
| `text` | `#EDEDED` | `#18181B` | Primary text and numbers |
| `text-secondary` | `#8A8A8A` | `#71717A` | Labels, metadata, column headers |
| `text-disabled` | `#525252` | `#A1A1AA` | Disabled labels, cancelled states |

### 2.2 Tier colours

A package's tier comes from its blokkur score. The colour goes in exactly two places: the **package name text** and the **tier marker**, a small block before the name (§7). Never on backgrounds, borders, badges or whole rows, and never on anything that isn't a tier.

| Tier | Score | Dark | Light |
|---|---|---|---|
| 6 | 90–100 | `#FF8000` | `#C2410C` |
| 5 | 85–89 | `#B55CF2` | `#7E22CE` |
| 4 | 80–84 | `#3D8EF0` | `#1D4ED8` |
| 3 | 70–79 | `#1EFF00` | `#15803D` |
| 2 | 60–69 | `#EDEDED` (= `text`) | `#18181B` |
| 1 | 0–59 | `#9D9D9D` | `#A1A1AA` |

Refer to tiers by number ("tier 5"). Never use game words such as "legendary", "epic" or "rare".
Every page that colours names by tier shows a tier legend.

### 2.3 Change colours

| Token | Dark | Light | Use |
|---|---|---|---|
| `up` | `#4ADE80` | `#16A34A` | Positive change |
| `down` | `#F87171` | `#DC2626` | Negative change |

Always pair them with a glyph, `▲` or `▼`, so meaning never depends on colour alone and `up` is never mistaken for tier 3.

### 2.4 Status without colour

A status that is neither a tier nor a change (CI pass or fail, vulnerabilities, archived) is shown in greys and words, not hues:

| State | Colour |
|---|---|
| Normal or passed | `text-secondary` |
| Needs attention or failed | `text` (the highlight) |
| Cancelled, missing or skipped | `text-disabled` |

Show a legend wherever such a strip appears.

---

## 3. Typography

- **Font:** Inter, falling back to `system-ui, sans-serif`. Install commands and code use Inter too.
- **Numbers:** always `font-variant-numeric: tabular-nums`.
- **Weights:** 400 and 500 only.
- **Case:** sentence case everywhere, including column headers. No all caps.

| Role | Size | Weight | Colour |
|---|---|---|---|
| Page title | 17px | 500 | `text` |
| Wordmark | 15px | 500 | `text` |
| Headline number (score, KPI) | 20px | 500, letter-spacing −0.3px | `text` |
| Package name | 14px | 500 | tier colour |
| Primary cell value | 14px | 400 | `text` |
| Table body, controls | 13px | 400 | `text` |
| Summary text | 12px | 400 | `text-secondary` |
| Column header, label, metadata | 11px | 400 | `text-secondary` |
| Delta (`▲ 6.00%`) | 11px | 400 | `up` / `down` |
| Chart axis | 10px | 400 | `text-secondary` |

---

## 4. Number formatting

The decimal separator is a dot. Use two decimals unless the value is a whole count under 1,000 or a score.

| Value | Rule | Example |
|---|---|---|
| Count ≥ 1,000 | Compact `k` / `m` / `b`, 2 decimals | `14.20k`, `212.40m`, `1.10b` |
| Count < 1,000 | Whole number | `31`, `220` |
| Blokkur score and sub-scores (0–100) | Whole number | `86` |
| Scorecard total (0–10) | 2 decimals | `7.10` |
| Scorecard check (0–10) | Whole number | `8` |
| Percentage | 2 decimals | `94.00%` |
| Change | Glyph, then the value | `▲ 6.00%`, `▼ 3.20%` |
| Relative time | Short unit: `m` < 1h, `h` < 1d, `d` < 90d, `mo` < 1y, then `y` | `9m`, `3h`, `20d`, `3mo`, `2y` |
| Missing value | Em dash | `—` |
| Version | As published | `0.29.0` |

Use a real minus sign (`−`), not a hyphen. Never write a number inside a label (`14 sold`): give it its own aligned cell.

---

## 5. Alignment

- Numeric columns are right-aligned; text columns are left-aligned. Column headers align with their column.
- Reserve a 1ch suffix slot after compact numbers so `1.10b` and `312` line up.
- Inside a cell, a group of related stats is a label/value grid: labels left in `text-secondary`, values right in `text`, e.g. `grid-template-columns: minmax(0,1fr) 44px`, `align-items: baseline`.
- A data list is a real `<table>` (`th scope="col"` / `scope="row"`). A CSS grid is allowed when the alignment rules above still hold.

---

## 6. Layout and spacing

- Base unit 4px. Steps: 4, 8, 12, 16, 24.
- Page padding 24px. Panel padding 12–16px. Cell padding 12px.
- Gap between tiles 8px. At most two tiles per row on mobile, four on desktop.
- Tables scroll sideways inside their panel on narrow screens; the page itself never does.

| Element | Radius |
|---|---|
| Outer panel | 12px |
| Tile, chart panel | 8px |
| Buttons, inputs | 8px |
| Chips, nav, segmented controls | 999px (pill) |

No shadows, gradients or glows. Depth comes only from `surface` against `bg`.

---

## 7. Components

**Header.** Logo mark and wordmark on the left, pill nav, search on the right, `border` hairline below.

**Nav and range chips.** Unselected: transparent, 1px `border`, `text-secondary`. Selected: `text` fill, `bg` label. This inverted fill is the only selected state.

**Package list (the core view).** One row per package, all stats inline, in this column order:
package (tier-coloured name, version, registry chip, summary, licence · Python · repo link, install command) · score (ring, number, sub-scores, rating) · downloads (value, delta, 180-day sparkline) · GitHub (stars, forks, open issues) · CI (run strip, pass rate, passed, failed, cancelled, branch) · Scorecard (total, scan age, five checks) · vulnerabilities (count, note) · last upload · actions.
Header row: 11px `text-secondary`, no fill. Rows are separated by `divider`, with none under the last row, and use `surface-hover` on hover.

**Tier marker.** The logo cube (§8) at 12px in the tier colour: left face at full colour, right face at 70% opacity, top face at 45%. It sits before the package name, vertically centred, and is decorative (`aria-hidden`): the tier is also in the name colour and the legend. Tier legends use it at 10px before each tier number.

**Score ring.** Track `border`, arc `text`, no colour. The number sits beside it.

**Charts and sparklines.** Lines and bars use `text-secondary`; the current or highlighted value uses `text`. Gridlines use `divider`. Use tier colours only when the series is a tier.

**Buttons.** Primary (at most one per view): `text` fill, `bg` label. Secondary: transparent, 1px `border`, `text` label. Icon buttons: 44 × 44px, 1px `border`, icon `text-secondary`, `text` on hover.

**Links.** `text` colour, underlined, `text-underline-offset: 3px`.

**Focus.** 2px `text` outline with a 2px offset. Never coloured.

**Icons.** Outline style, 16–18px, `text-secondary`; `text` on hover or when active.

**Footnotes.** 11px `text-secondary` under the panel: legends, sources, data caveats, last update.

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

| Do | Don't |
|---|---|
| Colour package names and tier markers by tier | Colour rows, badges, buttons or backgrounds |
| `212.40m`, `14.20k` | `212,400,000` or `212.4M` |
| `31` open issues | `31.00` open issues |
| `▲ 6.00%` in `up` | Green with no glyph |
| Failed CI run shown in `text` | Red CI bars |
| Inverted white chip for selection | A blue, violet or gold accent |
| All stats in the row | Hover cards or popovers for data |
| "Tier 5" | "Epic" |

---

## 11. CSS tokens

```css
:root {
  --bg: #0E0E0E;
  --surface: #171717;
  --surface-hover: #1F1F1F;
  --border: #262626;
  --divider: #1F1F1F;
  --text: #EDEDED;
  --text-secondary: #8A8A8A;
  --text-disabled: #525252;

  --tier-6: #FF8000;
  --tier-5: #B55CF2;
  --tier-4: #3D8EF0;
  --tier-3: #1EFF00;
  --tier-2: #EDEDED;
  --tier-1: #9D9D9D;

  --up: #4ADE80;
  --down: #F87171;

  --font: 'Inter', system-ui, sans-serif;
  --radius-panel: 12px;
  --radius-tile: 8px;
  --radius-control: 8px;
  --radius-pill: 999px;
  --target-min: 44px;
}

[data-theme="light"] {
  --bg: #FAFAFA;
  --surface: #FFFFFF;
  --surface-hover: #F4F4F5;
  --border: #E4E4E7;
  --divider: #ECECEF;
  --text: #18181B;
  --text-secondary: #71717A;
  --text-disabled: #A1A1AA;

  --tier-6: #C2410C;
  --tier-5: #7E22CE;
  --tier-4: #1D4ED8;
  --tier-3: #15803D;
  --tier-2: #18181B;
  --tier-1: #A1A1AA;

  --up: #16A34A;
  --down: #DC2626;
}

body {
  font-family: var(--font);
  font-variant-numeric: tabular-nums;
  background: var(--bg);
  color: var(--text);
}
:focus-visible { outline: 2px solid var(--text); outline-offset: 2px; }
```

```python
# Python helpers, so the collector and the UI agree on tiers.
def tier(score: int) -> int:
    return 6 if score >= 90 else 5 if score >= 85 else 4 if score >= 80 \
        else 3 if score >= 70 else 2 if score >= 60 else 1
```

---

## Changelog

- **v1.2 (16 Dec 2026):** New mark: the four-block checker is replaced by a cube, for the logo and the tier marker (§7, §8).

- **v1.1 (16 Dec 2026):** Tier marker added: a small tier-coloured copy of the logo mark before each name and in tier legends (§2.2, §7).

- **v1.0 (16 Dec 2026):** First locked version. Adapted from the Ledger dashboard spec for blokkur: tiers from the score, `b` suffix, scores and Scorecard formats, `mo`/`y` relative time, greyscale status (§2.4), the package list layout, logo, accessibility, and a ban on hover-only data.
