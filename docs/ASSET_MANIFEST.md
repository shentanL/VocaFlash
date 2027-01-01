# VocaFlash Art Asset Manifest (2027-01-01)

Generation source: Zhipu BigModel `cogview-3-flash` text-to-image (existing project `ZHIPU_API_KEY`; no new paid service purchased).
Post-processing: bottom watermark strip cropped from backgrounds; chroma/flood-fill background removal + alpha trim for transparent PNGs.
No reference screenshot pixels were copied into assets. No generated image contains UI chrome; all labels/values are native HTML.

| Required name | File | Source / processing |
|---|---|---|
| mascot-driver.png | `mascot/mascot-driver.png` | generated master (adult cat mechanic in orange-red buggy, teal goggles), alpha keyed |
| mascot-avatar.png | `mascot/mascot-avatar.png` | head crop of the same master (character-consistent) |
| mascot-study.png | `mascot/mascot-study.png` | separately generated studying-at-desk pose with same locked character description; alpha keyed; watermark strip cropped |
| mascot-encouragement.png | `mascot/mascot-encouragement.png` | separately generated thumbs-up encouragement pose; alpha keyed |
| bg-home-workshop.webp | `backgrounds/bg-home-workshop.webp` | generated coastal workshop harbor, watermark strip cropped |
| bg-vocab-library.webp | `backgrounds/bg-vocab-library.webp` | generated workshop library |
| bg-study-room.webp | `backgrounds/bg-study-room.webp` | generated workshop study room |
| bg-weekly-arena.webp | `backgrounds/bg-weekly-arena.webp` | generated arena stage (no text) |
| bg-weekly-result.webp | `backgrounds/bg-weekly-result.webp` | generated celebration stage (no text) |
| ability-workshop.png | `illustrations/ability-workshop.png` | generated analytics console, alpha keyed |
| practice-workshop.png | `illustrations/practice-workshop.png` | generated practice workbench, alpha keyed |
| achievement-hall.png | `illustrations/achievement-hall.png` | generated trophy cabinet, alpha keyed |
| wrongs-archive.png | `illustrations/wrongs-archive.png` | generated repair bench, alpha keyed |
| empty-words.png | `empty-states/empty-words.png` | generated empty crate + magnifier, alpha keyed |
| empty-history.png | `empty-states/empty-history.png` | generated calendar/ledger/clock illustration, alpha keyed |
| vocaflash-logo.svg | `branding/vocaflash-logo.svg` | hand-authored SVG wordmark + emblem |
| workshop-decoration-sheet.png | `decorations/workshop-decoration-sheet.png` | generated 4x4 mechanical parts sprite sheet, alpha keyed |
| achievement-badge-sheet.png | `decorations/achievement-badge-sheet.png` | generated 3x3 badge sprite sheet, alpha keyed |

V2.0 update (2027-01-01): all five backgrounds had the remaining bottom watermark strip cropped and were Lanczos-exported to 2560×1440 (interpolated from 1344×724 generated sources, not native 2560×1440 renders). mascot-study.png and mascot-encouragement.png are now separately generated poses (distinct SHA-256; study-at-desk, thumbs-up) with the same locked character description; study watermark strip cropped. Honest limits: model style is softer 3D than the reference's painted rendering; mascot still rounder/teal-accented than the reference brown-goggle adult cat; study/encouragement faces are close but not pixel-identical to driver.
