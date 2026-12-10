import fs from 'node:fs';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';
const [A, B] = process.argv.slice(2);
const a = PNG.sync.read(fs.readFileSync(A));
const b = PNG.sync.read(fs.readFileSync(B));
const d = new PNG({ width: a.width, height: a.height });
const n = pixelmatch(a.data, b.data, d.data, a.width, a.height, { threshold: 0.1 });
let cnt = 0, minX = 1e9, minY = 1e9, maxX = -1, maxY = -1;
for (let y = 0; y < a.height; y++) for (let x = 0; x < a.width; x++) {
  const i = (y * a.width + x) * 4;
  if (d.data[i] > 0 || d.data[i + 1] > 0 || d.data[i + 2] > 0) { cnt++; if (x < minX) minX = x; if (x > maxX) maxX = x; if (y < minY) minY = y; if (y > maxY) maxY = y; }
}
console.log('pixelmatch返回:', n, '| 非零像素:', cnt, '| bbox:', [minX, minY, maxX, maxY]);
