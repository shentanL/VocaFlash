# Island backdrop — animated day/night island

VocaFlash's own original island scenery: vector layers, local files, no external
requests. The animated version is mounted by `island-bg.js` into `#island-bg`
(fixed, `z-index:-1`, `pointer-events:none`) so the scene stays in the page margins
and never captures clicks or covers the opaque content cards.

| Path | Purpose |
|---|---|
| `island-bg.css` | Layer layout, GPU-friendly animations (transform/opacity only), reduced-motion / `html.ib-still` stop, print hide, and a static no-JS fallback. |
| `island-bg.js` | Builds the correct layer stack for the current theme and viewport, follows `data-theme` switches, and rebuilds on the 640px portrait breakpoint. Load after `animal-island.js` on every page. |
| `island/` | 36 cropped SVG layer files + `manifest.json` (4 scenes: day / night × landscape / portrait). |
| `static/` | Four single-image still fallbacks: `island-day.svg`, `island-night.svg`, `island-day-portrait.svg`, `island-night-portrait.svg`. |
| `vocabflash-mark.svg` | Brand mark used in the top navigation badge. |

## Behaviour

- Only whole layers move or fade (clouds drift in two parallax layers, daylight birds
  cross the sky, sea swells, boat bobs, halo breathes; night stars twinkle, lighthouse
  lamp pulses, fireflies glow) using smooth `ease-in-out`/`linear` motion — no
  stepwise jumps. Nothing is redrawn per frame.
- Stops under the OS `prefers-reduced-motion: reduce` setting and when
  `localStorage.vf_island_motion = "off"` (adds `html.ib-still`).
- v4 loader detects software-only rendering (SwiftShader/llvmpipe/basic render) and
  defaults to the still scene so smooth animation never burns CPU without a GPU;
  `localStorage.vf_island_motion = "on"` forces motion, `"off"` forces stillness.
- Hidden when printing; browsers pause animations in background tabs.
- Light theme adds a soft cream veil at the top for header text contrast; the dark
  theme needs none. Cards remain opaque in both themes.
- 640px and narrower falls back to the portrait layer set automatically.
- The old static root files were archived to
  `D:/Hermes/cache/scratch/ui-experiment-archive/island-old-static-20261229/` and
  replaced by the refined `static/` scenes from the v3 package.

Source package: `D:\GALGAME\island-background (1).zip` (all art drawn in code;
no raster images, no third-party artwork).
