import { deepStrictEqual } from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { endianness } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { deflateSync, inflateSync } from 'node:zlib';
import libraryJson from '../src/data/library.json';
import { checkLooksBin, decodeLooksBin } from '../src/format';
import { fitEm1Look, flog2Transform, parseLutCube, presetTransform } from '../src/lutfit';
import { cubeApply, looksLikeLog, type Cube, type Transform } from '../src/om3convert';
import { blankLook, cloneLook, PACK_SCHEMA, parsePack, SECTORS, type Look, type Pack } from '../src/pack';
import { encodeEm1LooksBin, toEm1 } from '../src/targets/em1mk2';
import { decodeHaldPixels, haldInflatedSize, parseHaldPng } from './look-pack-hald';
import { DEFAULT_WHITE_EV, parseManifest, type SourceKind } from './look-pack-manifest';
import { packReport, slotSummary, type PackSlot, type PreviewAsset, type PreviewData } from './look-pack-report';

const PACK_NAME = 'E-M1 II C17';
const LOOKS_BIN = 'EM1MOD/LOOKS.BIN';
const PHOTOS = [
  ['portrait', 'Chân dung'], ['harbour', 'Bến cá'], ['forest', 'Rừng'], ['brasserie', 'Quán ăn'], ['neon', 'Đèn neon'],
];
const library = new Map(parsePack(libraryJson).looks.map((look) => [look.name, look]));

type Source =
  | { type: 'cube'; cube: Cube; hald?: ReturnType<typeof parseHaldPng> }
  | { type: 'preset'; text: string; transform: Transform };

function readSource(file: string, base: string, kind: SourceKind): Source | null {
  let data: Buffer;
  try {
    data = readFileSync(resolve(base, file));
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') return null;
    throw error;
  }
  try {
    if (kind === 'hald') {
      const hald = parseHaldPng(data);
      const pixels = inflateSync(hald.compressed, { maxOutputLength: haldInflatedSize(hald.image) });
      return { type: 'cube', cube: decodeHaldPixels(hald.image, pixels), hald };
    }
    const text = data.toString('utf8');
    if (kind === 'xmp') return { type: 'preset', text, transform: presetTransform(text) };
    const cube = parseLutCube(text);
    if (kind === 'cube-log' && cube.dim !== 3) throw new Error('F-Log2 needs a 3D cube.');
    // Rec.709 is valid display input, while an explicitly named log encoding requires a matching log pipeline.
    const name = `${file} ${cube.title}`.replace(/\brec[.\s_-]*709\b/gi, '');
    if (kind === 'cube-srgb' && looksLikeLog(name, (color) => color)) {
      throw new Error('Log LUT supplied for cube-srgb. Supply an sRGB or Rec.709 input LUT.');
    }
    return { type: 'cube', cube };
  } catch (error) {
    throw new Error(`${file}: ${error instanceof Error ? error.message : String(error)}`);
  }
}

function sourceTransform(source: Source, whiteEv?: number): Transform {
  if (source.type === 'preset') return source.transform;
  return whiteEv === undefined ? (color) => cubeApply(source.cube, color) : flog2Transform(source.cube, whiteEv);
}

function previewAsset(source: Source): PreviewAsset {
  if (source.type === 'preset') return { type: 'preset', text: source.text };
  if (source.hald) {
    const { image, compressed } = source.hald;
    return { type: 'hald', image, data: Buffer.from(compressed).toString('base64') };
  }
  const { data, ...cube } = source.cube;
  const bytes = Buffer.from(data.buffer, data.byteOffset, data.byteLength);
  const littleEndian = endianness() === 'LE' ? bytes : Buffer.from(bytes).swap32();
  return { type: 'cube', cube, data: deflateSync(littleEndian).toString('base64') };
}

function fallbackLook(name: string, fallback: string): Look {
  const look = blankLook('colour', name);
  if (fallback === 'neutral') return look;
  const recipe = library.get(fallback);
  if (!recipe) throw new Error(`No built-in library look named ${JSON.stringify(fallback)}.`);
  const { sat, hue, light, tone } = toEm1(recipe);
  return { ...look, sat, hue, light, tone };
}

function fitSlots(entries: ReturnType<typeof parseManifest>, base: string, smoothness: number) {
  const cache = new Map<string, Source | null>();
  const assets: PreviewAsset[] = [];
  const assetIndexes = new Map<Source, number>();
  const load = (kind: SourceKind, path: string) => {
    const key = `${kind}:${resolve(base, path)}`;
    const cached = cache.get(key);
    if (cached !== undefined) return cached;
    const source = readSource(path, base, kind);
    cache.set(key, source);
    return source;
  };
  const assetIndex = (source: Source) => {
    const cached = assetIndexes.get(source);
    if (cached !== undefined) return cached;
    const index = assets.push(previewAsset(source)) - 1;
    assetIndexes.set(source, index);
    return index;
  };

  const rows = entries.map((entry, i): PackSlot => {
    const { name, kind, file, ref, fallback, warmK } = entry;
    if (i === 0) return { mode: 'neutral', entry, look: blankLook('colour', name) };
    try {
      const fallbackRecipe = fallback ? fallbackLook(name, fallback) : undefined;
      const source = kind && file ? load(kind, file) : null;
      const reference = ref ? load('cube-log', ref) : null;
      const missing = [...(file && !source ? [file] : []), ...(ref && !reference ? [ref] : [])];
      if (!source || missing.length) {
        if (!fallbackRecipe) throw new Error(`Missing source ${missing.join(', ')}. Supply the file or set a fallback.`);
        return { mode: 'fallback', entry, look: fallbackRecipe, missing };
      }
      const whiteEv = reference ? entry.whiteEv ?? DEFAULT_WHITE_EV : undefined;
      const fit = fitEm1Look(name, sourceTransform(source, whiteEv), {
        reference: reference ? sourceTransform(reference, whiteEv) : undefined, noWb: true, warmK, smoothness,
      });
      return { mode: 'fitted', entry, look: fit.look, fit, target: {
        source: assetIndex(source),
        ...(reference && whiteEv !== undefined ? { relative: { ref: assetIndex(reference), whiteEv } } : {}),
      } };
    } catch (error) {
      throw new Error(`Slot ${i + 1} ${name}: ${error instanceof Error ? error.message : String(error)}`);
    }
  });
  return { rows, assets };
}

function checkedBin(looks: Look[]): Uint8Array {
  const pack: Pack = { schema: PACK_SCHEMA, name: PACK_NAME, looks, slots: {} };
  const bin = encodeEm1LooksBin(pack);
  const problems = checkLooksBin(bin);
  if (problems.length) throw new Error(`LOOKS.BIN rejected: ${problems.join(', ')}.`);
  if (bin.length !== 64 + looks.length * 64) throw new Error(`Unexpected LOOKS.BIN size ${bin.length}.`);
  const decoded = decodeLooksBin(bin);
  // A signed-byte zero has one representation, regardless of a solver's rounded -0.
  deepStrictEqual(decoded.looks, looks.map(cloneLook), 'LOOKS.BIN changed the fitted look during encoding.');
  return bin;
}

function probes(): Look[] {
  return [7, -7].map((shift) => {
    const look = blankLook('colour', `Probe H${shift > 0 ? '+' : ''}${shift} Red`);
    for (const sector of ['Red', 'Orange-red'] as const) look.hue[SECTORS.indexOf(sector)] = shift;
    return look;
  });
}

function comparisonHtml(scriptDir: string, data: PreviewData, browserScript: string): string {
  const html = readFileSync(join(scriptDir, 'look-pack-preview.html'), 'utf8');
  const json = JSON.stringify(data).replaceAll('<', '\\u003c');
  return html.replace('<!-- compare-data -->', () => `<script type="application/json" id="compare-data">${json}</script>`)
    .replace('<!-- compare-script -->', () => `<script>${browserScript}</script>`);
}

const sha256 = (data: Uint8Array | string) => createHash('sha256').update(data).digest('hex');

export async function buildLookPack(manifestPath: string, outDir: string, scriptDir: string, buildBrowser: () => Promise<string>, smoothness = 0) {
  const entries = parseManifest(JSON.parse(readFileSync(manifestPath, 'utf8').replace(/^\uFEFF/, '')));
  const { rows, assets } = fitSlots(entries, dirname(resolve(manifestPath)), smoothness);
  const bin = checkedBin(rows.map(({ look }) => look));
  const probe = checkedBin(probes());
  const summary = packReport(rows, bin.length, sha256(bin), smoothness);
  const photos = PHOTOS.map(([name, label]) => ({
    label, url: `data:image/jpeg;base64,${readFileSync(join(scriptDir, '../public/samples', `${name}.jpg`)).toString('base64')}`,
  }));
  const looks = rows.map((row) => ({ look: row.look, summary: slotSummary(row), target: row.mode === 'fitted' ? row.target : undefined }));
  const compare = comparisonHtml(scriptDir, { assets, looks, photos }, await buildBrowser());
  const files: [string, Uint8Array | string][] = [
    [LOOKS_BIN, bin], [`probe/${LOOKS_BIN}`, probe], ['report.md', summary], ['compare.html', compare],
  ];
  const checksums = files.map(([path, data]) => `${sha256(data)}  ${path}`).join('\n') + '\n';
  files.push(['SHA256SUMS', checksums]);
  for (const [path, data] of files) {
    const destination = join(outDir, path);
    mkdirSync(dirname(destination), { recursive: true });
    writeFileSync(destination, data);
  }
  const fitted = rows.filter((row) => row.mode === 'fitted').length;
  const fallback = rows.filter((row) => row.mode === 'fallback').length;
  console.log(`Wrote ${outDir} (${rows.length} slots, ${fitted} fitted, ${fallback} fallback, ${bin.length} byte LOOKS.BIN).`);
}
