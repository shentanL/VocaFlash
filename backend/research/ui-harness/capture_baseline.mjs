// Phase 0 baseline capture: 10 pages x 4 themes x 3 widths
// Records screenshots, console messages, page errors and ordered /api/ requests.
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';

const BASE_URL = process.env.BASE_URL || 'http://127.0.0.1:8301';
const OUT = process.env.OUT || 'ui-baseline';
const PAGES = ['index', 'study', 'practice', 'tutorials', 'vocab', 'wrongs', 'pronounce', 'essay', 'history', 'ability'];
const THEMES = ['dark', 'sakura', 'tech', 'gold'];
const WIDTHS = [390, 768, 1440];

fs.mkdirSync(path.join(OUT, 'screenshots'), { recursive: true });
fs.mkdirSync(path.join(OUT, 'network'), { recursive: true });
fs.mkdirSync(path.join(OUT, 'console'), { recursive: true });

const browser = await chromium.launch();
const summary = { failures: [], counts: { shots: 0 } };

for (const page of PAGES) {
  const route = page === 'index' ? '/' : `/${page}`;
  for (const theme of THEMES) {
    for (const width of WIDTHS) {
      const ctx = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: 'reduce' });
      await ctx.addInitScript((t) => {
        try { localStorage.setItem('vf_theme', t); } catch (e) {}
      }, theme);
      const p = await ctx.newPage();
      const consoleMsgs = [];
      const pageErrors = [];
      const apiRequests = [];
      p.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') consoleMsgs.push(`[${m.type()}] ${m.text()}`); });
      p.on('pageerror', (e) => pageErrors.push(String(e)));
      p.on('request', (r) => {
        const u = r.url();
        if (u.includes('/api/')) apiRequests.push([r.method(), new URL(u).pathname, r.postData() || '']);
      });
      try {
        await p.goto(BASE_URL + route, { waitUntil: 'networkidle', timeout: 30000 });
        await p.waitForTimeout(400);
        const name = `${page}__${theme}__${width}`;
        await p.screenshot({ path: path.join(OUT, 'screenshots', name + '.png') });
        fs.writeFileSync(path.join(OUT, 'console', name + '.log'),
          consoleMsgs.join('\n') + '\n--- pageerrors ---\n' + pageErrors.join('\n') + '\n', 'utf-8');
        fs.writeFileSync(path.join(OUT, 'network', name + '.jsonl'),
          apiRequests.map((r) => JSON.stringify(r)).join('\n') + '\n', 'utf-8');
        summary.counts.shots++;
      } catch (e) {
        summary.failures.push(`${page}__${theme}__${width}: ${e.message}`);
      }
      await ctx.close();
    }
  }
  process.stdout.write(`done ${page}\n`);
}
await browser.close();
fs.writeFileSync(path.join(OUT, 'baseline-summary.json'), JSON.stringify(summary, null, 2));
console.log(JSON.stringify(summary, null, 2));
