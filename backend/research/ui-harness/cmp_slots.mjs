// Compare N specific screenshots between two dirs (absolute paths, no browser).
import fs from 'node:fs';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';

const pairs = [
  ['study__sakura__768'], ['study__sakura__1440'], ['study__tech__768'], ['study__dark__768'],
];
const DIR_A = process.argv[2];
const DIR_B = process.argv[3];
for (const [name] of pairs) {
  const A = `${DIR_A}/${name}.png`;
  const B = `${DIR_B}/${name}.png`;
  const a = PNG.sync.read(fs.readFileSync(A));
  const b = PNG.sync.read(fs.readFileSync(B));
  const d = new PNG({ width: a.width, height: a.height });
  const n = pixelmatch(a.data, b.data, d.data, a.width, a.height, { threshold: 0.1 });
  console.log(`${name}: ${n} px (${(100 * n / (a.width * a.height)).toFixed(3)}%)`);
}
