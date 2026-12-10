// Sample pixel colors at given coordinates from a PNG.
import fs from 'node:fs';
import { PNG } from 'pngjs';

const [file, coordsJson] = process.argv.slice(2);
const img = PNG.sync.read(fs.readFileSync(file));
const coords = JSON.parse(coordsJson);
for (const [x, y] of coords) {
  const i = (y * img.width + x) * 4;
  console.log(`(${x},${y}) rgba(${img.data[i]},${img.data[i+1]},${img.data[i+2]},${img.data[i+3]})`);
}
