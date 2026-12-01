// From the repository root:
// node --experimental-transform-types webapp/scripts/build-look-pack.ts lut-sources/manifest.json out/em1-look-pack
import { join } from 'node:path';
import { build } from 'esbuild';

async function main(manifest: string, outDir: string, smoothness: number) {
  const scriptDir = import.meta.dirname;
  // Bundle the panel's extensionless TypeScript and JSON imports for native Node as well as for the browser.
  const { outputFiles: [runner] } = await build({
    entryPoints: [join(scriptDir, 'look-pack-builder.ts')], bundle: true,
    platform: 'node', target: 'node22', format: 'esm', write: false,
  });
  const { buildLookPack }: typeof import('./look-pack-builder') = await import(
    `data:text/javascript;base64,${Buffer.from(runner.contents).toString('base64')}`
  );
  await buildLookPack(manifest, outDir, scriptDir, async () => {
    const { outputFiles: [browser] } = await build({
      entryPoints: [join(scriptDir, 'look-pack-browser.ts')], bundle: true,
      platform: 'browser', target: 'es2022', format: 'iife', minify: true, write: false,
    });
    return browser.text;
  }, smoothness);
}

const [manifest, outDir, ...extra] = process.argv.slice(2);
const smoothness = extra.length === 0 ? 0 : Number(extra[1]);
if (!manifest || !outDir || (extra.length > 0 && (extra.length !== 2 || extra[0] !== '--smoothness' || !extra[1]?.trim()))
  || !Number.isFinite(smoothness) || smoothness < 0) {
  console.error('Usage: build-look-pack.ts <manifest.json> <out-dir> [--smoothness <nonnegative number>]');
  process.exitCode = 2;
} else {
  try {
    await main(manifest, outDir, smoothness);
  } catch (error) {
    console.error(error instanceof Error ? error.message : String(error));
    process.exitCode = 1;
  }
}
