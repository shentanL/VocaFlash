# Island backdrop: animated day/night island

`island-bg.js` draws the whole scene on one canvas behind the interface (`#island-bg`, fixed,
`z-index:-1`, `pointer-events:none`). No image assets, no libraries, no network requests.

| Path | Purpose |
|---|---|
| `island-bg.js` | Draws and animates the scene; follows `data-theme` and window size. |
| `island-bg.css` | Places the layer, hides it when printing and on pages without navigation, and keeps the static no-JS fallback. |
| `static/` | Still fallbacks used only when JavaScript is unavailable. |
| `island/` | Old SVG layers and manifest. No longer used. |
| `vocabflash-mark.svg` | Brand mark in the navigation badge. |

## Behaviour
- Moving: lit clouds and thin high streaks, two sets of sun rays turning slowly in opposite
  directions / moon, stars and shooting stars, mist, birds, balloon, waves, surf, sun reflection,
  sailboats and wakes, jumping fish, buoy, rowing boat, palms, pines, bushes, grass, flowers,
  umbrella, chimney smoke, lighthouse flag, crab, gull, butterflies; at night also lit windows,
  fireflies and the lighthouse beam.
- Mountains (ridges, shadows, snow on the tall peaks), forested coast and two small villages.
- The sky art and mountain shading are painted just after the first frame, one piece at a time,
  so for a moment the clouds fade in and the mountains appear flat.
- Land, house, lighthouse, pier and rocks stay still; they are painted once and cached.
- Still image when the system asks for reduced motion, or after
  `localStorage.vf_island_motion = "off"`. `"on"` keeps it moving even with reduced motion.
- Pauses in background tabs. Lowers its drawing resolution if frames are slow.
