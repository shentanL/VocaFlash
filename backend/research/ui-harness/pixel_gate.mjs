// Pixel-diff gate: capture now → compare against baseline. Output: per-file diff pixel counts.
// Usage: node pixel_gate.mjs <baselineDir> <newDir> [pagesJson]
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';

const BASE_URL = process.env.BASE_URL || 'http://127.0.0.1:8301';
const [baselineDir, newDir] = process.argv.slice(2);
const PAGES = ['index', 'study', 'practice', 'tutorials', 'vocab', 'wrongs', 'pronounce', 'essay', 'history', 'ability'];
const THEMES = ['dark', 'sakura', 'tech', 'gold'];
const WIDTHS = [390, 768, 1440];

fs.mkdirSync(newDir, { recursive: true });
const browser = await chromium.launch();
let totalDiff = 0, totalPixels = 0, failures = [];

for (const page of PAGES) {
  const route = page === 'index' ? '/' : `/${page}`;
  for (const theme of THEMES) {
    for (const width of WIDTHS) {
      const name = `${page}__${theme}__${width}`;
      const base = path.join(baselineDir, name + '.png');
      const cur = path.join(newDir, name + '.png');
      const ctx = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: 'reduce' });
      await ctx.addInitScript((t) => { try { localStorage.setItem('vf_theme', t); } catch (e) {} }, theme);
      const p = await ctx.newPage();
      try {
        await p.goto(BASE_URL + route, { waitUntil: 'networkidle', timeout: 30000 });
        await p.waitForTimeout(400);
        await p.screenshot({ path: cur });
      } catch (e) {
        failures.push(`${name}: capture failed — ${e.message}`);
        await ctx.close();
        continue;
      }
      await ctx.close();
      if (!fs.existsSync(base)) { failures.push(`${name}: no baseline`); continue; }
      const a = PNG.sync.read(fs.readFileSync(base));
      const b = PNG.sync.read(fs.readFileSync(cur));
      if (a.width !== b.width || a.height !== b.height) { failures.push(`${name}: size mismatch ${a.width}x${a.height} vs ${b.width}x${b.height}`); continue; }
      const diff = new PNG({ width: a.width, height: a.height });
      const n = pixelmatch(a.data, b.data, diff.data, a.width, a.height, { threshold: 0.1 });
      totalDiff += n; totalPixels += a.width * a.height;
      if (n > 0) failures.push(`${name}: ${n} diff px (${(100 * n / (a.width * a.height)).toFixed(3)}%)`);
    }
  }
  process.stdout.write(`done ${page}\n`);
}
await browser.close();
console.log(JSON.stringify({ totalDiffPixels: totalDiff, totalPixels, pct: (100 * totalDiff / totalPixels).toFixed(4), failures: failures.length, sample: failures.slice(0, 20) }, null, 2));
process.exit(totalDiff === 0 ? 0 : 1);
