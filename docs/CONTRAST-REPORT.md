# Contrast pass — Animal Island theme (G8)

Date: 2026-12-29. Target: WCAG 2.1 AA normal-text contrast (≥ 4.5:1) for visible text
against its nearest opaque surface, in both light and dark themes.

## Method

- Browser-computed colours (Chromium / Edge via CDP) at 1440×900 on `/`, `/vocab`,
  `/ability`, `/weekly`, `/study`, in both `light` and `dark` themes.
- Every visible leaf text node was compared to its nearest opaque ancestor
  background using relative luminance; violations below 4.5:1 were listed.
- Token-level ratios were also calculated directly from the CSS custom properties
  for all seven pastel tile pairs (light & dark).

## Fixes applied

| Item | Before | After | Ratio (light) |
|---|---|---|---|
| Muted body text `--animal-text-muted` | `#8a7b66` (3.69 on `rgb(247,243,223)`) | `#6a5e4e` | 5.67 |
| Secondary/faint text `--animal-text-secondary` | `#9f927d` (2.74 on content) | `#796c5a` | 4.59 |
| Tile pink ink `--tile-pink-ink` | `#a85565` (4.20) | `#8a3d4e` | 6.59 |
| Active nav pill / active chip text | `#fffdf7` on `#19c8b9` (2.06) | `#143a36` on `#19c8b9` | 5.93 |
| Ribbon h1 text | `#fffdf7` on `#27d039` (2.03) | `#fffdf7` on deepened ribbon green `#1b7f34` (tails `#146a2d`) | 5.00 |
| Active tab text `--animal-tab-content` | `#fff9e3` on `#0cc0b5` (2.16) | `#123c38` (light) / `#241d16` (dark) | 5.33 / 7.31 |
| Grammar badges `.cnt-badge` / `.mc-badge` / `.plural-t` | legacy fixed hex (2.2–4.4, worse in dark) | Animal tile pastel bg + tile ink | ≥ 5.3 light, ≥ 8.9 dark |
| Inline `style="color:var(--accent)"` links | primary mint on cream (1.88) | `#0e6f67` light / `#64dfcd` dark | 5.0+ |

## Token-level tile pairs (ink on tile bg)

Light theme:
- blue 5.76, green 5.58, yellow 5.31, orange 6.10, teal 5.75, pink 6.59, purple 6.59 — all ≥ 4.5.

Dark theme:
- blue 8.93, green 9.04, yellow 9.11, orange 9.26, teal 9.49, pink 9.45, purple 9.30 — all ≥ 4.5.

## Post-fix browser scan

| Page | Light violations | Dark violations |
|---|---|---|
| `/` home | 0 | 0 |
| `/vocab` | 0 | 0 |
| `/ability` | 0 | 0 |
| `/weekly` | 0 | 0 |
| `/study` | 0 | 0 |

Notes: the scan only covers visible text in the viewport; decorative SVG artwork
and disabled controls are exempt. Contrast is unchanged on opaque cards because
the island backdrop sits behind every card.
