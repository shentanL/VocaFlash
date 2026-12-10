// Direct RGBA comparison of two PNGs → diff count + bbox + row histogram.
import fs from 'node:fs';
import { PNG } from 'pngjs';

const [A, B] = process.argv.slice(2);
const a = PNG.sync.read(fs.readFileSync(A));
const b = PNG.sync.read(fs.readFileSync(B));
if (a.width !== b.width || a.height !== b.height) { console.error('size mismatch'); process.exit(1); }
let cnt = 0, minX = 1e9, minY = 1e9, maxX = -1, maxY = -1;
const rows = new Map();
for (let y = 0; y < a.height; y++) {
  for (let x = 0; x < a.width; x++) {
    const i = (y * a.width + x) * 4;
    const dpx = Math.abs(a.data[i] - b.data[i]) + Math.abs(a.data[i+1] - b.data[i+1]) + Math.abs(a.data[i+2] - b.data[i+2]) + Math.abs(a.data[i+3] - b.data[i+3]);
    if (dpx > 8) {
      cnt++;
      if (x < minX) minX = x;
      if (x > maxX) maxX = x;
      if (y < minY) minY = y;
      if (y > maxY) maxY = y;
      rows.set(y, (rows.get(y) || 0) + 1);
    }
  }
}
const topRows = [...rows.entries()].sort((p, q) => q[1] - p[1]).slice(0, 12).map(([y, n]) => `y=${y}:${n}`);
console.log(JSON.stringify({ diffPixels: cnt, bbox: cnt ? [minX, minY, maxX, maxY] : null, hotRows: topRows }));
