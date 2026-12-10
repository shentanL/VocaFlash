// Diff bbox: where do two screenshots differ?
import fs from 'node:fs';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';

const [A, B] = process.argv.slice(2);
const a = PNG.sync.read(fs.readFileSync(A));
const b = PNG.sync.read(fs.readFileSync(B));
const d = new PNG({ width: a.width, height: a.height });
pixelmatch(a.data, b.data, d.data, a.width, a.height, { threshold: 0.1 });
let minX = a.width, minY = a.height, maxX = 0, maxY = 0, count = 0;
for (let y = 0; y < a.height; y++) {
  for (let x = 0; x < a.width; x++) {
    const i = (y * a.width + x) * 4;
    if (d.data[i] > 0) {
      count++;
      if (x < minX) minX = x;
      if (x > maxX) maxX = x;
      if (y < minY) minY = y;
      if (y > maxY) maxY = y;
    }
  }
}
console.log(JSON.stringify({ count, bbox: count ? [minX, minY, maxX, maxY] : null }));
