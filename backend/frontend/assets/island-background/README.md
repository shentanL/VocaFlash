# Island backdrop

Original VocaFlash day/night island background artwork (vector, local, offline).

| File | Purpose |
|---|---|
| `island-day.svg` | Light theme landscape backdrop (1600×900) |
| `island-night.svg` | Dark theme landscape backdrop (1600×900) |
| `island-day-mobile.svg` | Light theme portrait composition (800×1400) |
| `island-night-mobile.svg` | Dark theme portrait composition (800×1400) |
| `island-bg.css` | Fixed, non-interactive layer behind the app (`body::before`) |

## Rules

- Fixed layer (`position: fixed; inset: 0; z-index: -1; pointer-events: none`), so it never scrolls or captures clicks.
- All reading content sits on opaque cream / wood cards; the scene only shows in page gutters, header margin and the bottom strip. Text contrast is unchanged.
- Decoration stays in the outer margins; sky centre is intentionally empty.
- Static by default; hidden on print; no external requests or runtime image server.
- Under 640px a dedicated portrait composition is used, keeping the sun/moon and both islands visible.
- Colours match the Animal Island palette (mint sea, leaf green, sand, cream; warm brown night with lit lighthouse and fireflies).

The original two landscape files came from `D:\GALGAME\island-background.zip` (review draft
approved as the direction); portrait versions are composed from the same shapes and palette.
