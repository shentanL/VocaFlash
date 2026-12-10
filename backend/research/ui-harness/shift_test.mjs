// Test whether two screenshots differ only by a small vertical shift.
import fs from 'node:fs';
import { PNG } from 'pngjs';

const [A, B] = process.argv.slice(2);
const a = PNG.sync.read(fs.readFileSync(A));
const b = PNG.sync.read(fs.readFileSync(B));
function countDiff(shiftY) {
  let cnt = 0;
  for (let y = 0; y < a.height; y++) {
    const yy = y + shiftY;
    if (yy < 0 || yy >= b.height) continue;
    for (let x = 0; x < a.width; x++) {
      const i = (y * a.width + x) * 4;
      const j = (yy * b.width + x) * 4;
      const d = Math.abs(a.data[i] - b.data[j]) + Math.abs(a.data[i + 1] - b.data[j + 1]) + Math.abs(a.data[i + 2] - b.data[j + 2]);
      if (d > 8) cnt++;
    }
  }
  return cnt;
}
for (const s of [-2, -1, 0, 1, 2]) console.log(`shiftY=${s}: ${countDiff(s)} px`);
