import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const [outputDir] = process.argv.slice(2);
if (!outputDir) {
  throw new Error('Usage: node render-diagram.mjs OUTPUT_DIR');
}

await Promise.all(
  ['d1-symbols', 'd1-amplifier'].map((name) =>
    sharp(fileURLToPath(new URL(`./assets/${name}.svg`, import.meta.url)), { density: 130 })
      .png()
      .toFile(join(outputDir, `${name}.png`)),
  ),
);
