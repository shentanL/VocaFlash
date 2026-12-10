// Offline compare of two existing screenshot dirs (no browser).
// Usage: node compare_dirs.mjs <dirA> <dirB>
import fs from 'node:fs';
import path from 'node:path';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';

const [dirA, dirB] = process.argv.slice(2);
const files = fs.readdirSync(dirA).filter((f) => f.endsWith('.png'));
let totalDiff = 0, totalPixels = 0, zeroCount = 0;
const diffs = [];
for (const f of files) {
  const a = path.join(dirA, f), b = path.join(dirB, f);
  if (!fs.existsSync(b)) { diffs.push(`${f}: missing in B`); continue; }
  const pa = PNG.sync.read(fs.readFileSync(a));
  const pb = PNG.sync.read(fs.readFileSync(b));
  if (pa.width !== pb.width || pa.height !== pb.height) { diffs.push(`${f}: size mismatch`); continue; }
  const d = new PNG({ width: pa.width, height: pa.height });
  const n = pixelmatch(pa.data, pb.data, d.data, pa.width, pa.height, { threshold: 0.1 });
  totalDiff += n; totalPixels += pa.width * pa.height;
  if (n === 0) zeroCount++;
  else diffs.push(`${f}: ${n} px (${(100 * n / (pa.width * pa.height)).toFixed(3)}%)`);
}
console.log(JSON.stringify({ files: files.length, zeroDiffFiles: zeroCount, totalDiffPixels: totalDiff, totalPixels, pct: (100 * totalDiff / totalPixels).toFixed(4), nonZero: diffs }, null, 2));
