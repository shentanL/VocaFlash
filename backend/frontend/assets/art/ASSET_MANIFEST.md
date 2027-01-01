# VocaFlash Art Asset Manifest (2027-01-01)

Generation source: Zhipu BigModel `cogview-3-flash` text-to-image (existing project `ZHIPU_API_KEY`; no new paid service purchased).
Post-processing: bottom watermark strip cropped from backgrounds; chroma/flood-fill background removal + alpha trim for transparent PNGs.
No reference screenshot pixels were copied into assets. No generated image contains UI chrome; all labels/values are native HTML.

| Required name | File | Source / processing |
|---|---|---|
| mascot-driver.png | `mascot/mascot-driver.png` | generated master (adult cat mechanic in orange-red buggy, teal goggles), alpha keyed |
| mascot-avatar.png | `mascot/mascot-avatar.png` | head crop of the same master (character-consistent) |
| mascot-study.png | `mascot/mascot-study.png` | same master sprite reused (not a separate pose) |
| mascot-encouragement.png | `mascot/mascot-encouragement.png` | same master sprite reused (not a separate pose) |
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

Honest limitations: outputs are 1344×768 backgrounds (not 2560×1440) and 1024² transparent sprites; model style is softer 3D than the reference's painted rendering; mascot is rounder/younger than the reference adult cat; study/encouragement share the master sprite instead of independent poses.
