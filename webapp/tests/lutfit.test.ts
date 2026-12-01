import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { validateLook } from '../src/format';
import { de2000, fitEm1Look, flog2Transform, parseLutCube, presetTransform, targetTransform } from '../src/lutfit';
import { cubeApply, lab, type Cube, type RGB, type Transform } from '../src/om3convert';
import { blankLook, type Look } from '../src/pack';
import { renderLook } from '../src/preview';
import { toEm1 } from '../src/targets/em1mk2';

const fixture = (name: string) => readFileSync(new URL('./fixtures/lut/' + name, import.meta.url), 'utf8');
const identity = () => parseLutCube(fixture('identity.cube'));
const parameters = (look: Look) => [...look.sat, ...look.hue, ...look.light, look.tone.highlights, look.tone.midtones, look.tone.shadows];

function modelCube(look: Look, size: number): Cube {
  const width = size ** 3;
  const source: ImageData = { width, height: 1, data: new Uint8ClampedArray(width * 4), colorSpace: 'srgb' };
  const pixels = new Float32Array(source.data.length);
  const output = { ...source, data: pixels } as unknown as ImageData;
  for (let b = 0, i = 0; b < size; b++) for (let g = 0; g < size; g++) for (let r = 0; r < size; r++, i += 4) {
    source.data.set([r, g, b].map((v) => Math.round(v * 255 / (size - 1))), i);
    source.data[i + 3] = 255;
  }
  renderLook(source, output, toEm1(look), { advice: false });
  const data = new Float32Array(width * 3);
  for (let i = 0; i < width; i++) for (let c = 0; c < 3; c++) data[i * 3 + c] = (pixels[i * 4 + c] - 0.5) / 255;
  return { ...identity(), size, data };
}

function variedLook(seed: number): Look {
  const step = (limit: number) => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return Math.floor(seed / 2 ** 32 * (2 * limit + 1)) - limit;
  };
  const look = blankLook('colour', 'Reference');
  look.sat = look.sat.map(() => step(5));
  look.hue = look.hue.map(() => step(7));
  look.light = look.light.map(() => step(7));
  look.tone.highlights = step(7);
  look.tone.midtones = step(7);
  look.tone.shadows = step(7);
  return look;
}

describe('C17 colour fit', () => {
  it.each([
    [[50, 2.6772, -79.7751], [50, 0, -82.7485], 2.0425],
    [[50, 0, 0], [50, -1, 2], 2.3669],
    [[50, 2.5, 0], [73, 25, -18], 27.1492],
  ] as [RGB, RGB, number][])('matches CIEDE2000 supplementary data for %j and %j', (a, b, expected) => {
    expect(de2000(a, b)).toBeCloseTo(expected, 3);
    expect(de2000(b, a)).toBeCloseTo(expected, 3);
  });

  it('fits an identity cube to the neutral look and reports both sets of errors', () => {
    const cube = identity();
    const result = fitEm1Look('Identity', (colour) => cubeApply(cube, colour));
    expect(parameters(result.look)).toEqual(parameters(blankLook()));
    expect(result.after.mean).toBeLessThan(0.5);
    expect(result.after.p95).toBeLessThan(1);
    expect(result.before).toEqual(result.after);
    expect(result.grade).toBe('close');
    expect(Object.keys(result.after.groups)).toEqual(['gray', 'skin', 'sky', 'foliage', 'hue']);
  });

  it.each([13, 261201, 712])('recovers a seeded C17 look from a 33³ cube (seed %i)', (seed) => {
    const wanted = variedLook(seed);
    const cube = modelCube(wanted, 33);
    const result = fitEm1Look('Recovered', (colour) => cubeApply(cube, colour));
    const actual = parameters(result.look);
    const expected = parameters(wanted);
    const recovered = actual.filter((value, i) => Math.abs(value - expected[i]) <= 1);
    expect(recovered.length / expected.length, `wanted ${expected}, fitted ${actual}`).toBeGreaterThanOrEqual(0.95);
    expect(result.after.mean).toBeLessThan(result.before.mean / 3);
    expect(validateLook(result.look)).toEqual([]);
  });

  it('fits zero change when the source and relative reference are identical', () => {
    const transform: Transform = ([r,g,b]) => [r * 0.9, g * 0.8 + 0.03, b ** 2];
    const result = fitEm1Look('Relative', transform, { reference: transform });
    expect(parameters(result.look)).toEqual(parameters(blankLook()));
    expect(result.after.mean).toBeLessThan(0.5);
    const test: RGB = [0.18, 0.57, 0.81];
    targetTransform(transform, transform)(test).forEach((value, i) => expect(value).toBeCloseTo(test[i], 5));
  });

  it('reduces the hue jump where the last and first sectors meet', () => {
    const wanted = blankLook();
    wanted.hue[0] = 7;
    wanted.hue[11] = -7;
    const cube = modelCube(wanted, 33);
    const transform: Transform = (colour) => cubeApply(cube, colour);
    const baseline = fitEm1Look('Baseline', transform);
    const smooth = fitEm1Look('Smooth', transform, { smoothness: 0.75 });
    const seam = (look: Look) => Math.abs(look.hue[0] - look.hue[11]);
    expect(seam(baseline.look)).toBeGreaterThanOrEqual(12);
    expect(seam(smooth.look)).toBeLessThan(seam(baseline.look) / 2);
    expect(smooth.after.mean).toBeLessThan(smooth.before.mean);
    expect(validateLook(smooth.look)).toEqual([]);
  });

  it('pushes a warm cast into orange/yellow and reports both WB axes without writing WB', () => {
    const warm = parseLutCube(fixture('warm.cube'));
    const transform: Transform = (colour) => cubeApply(warm, colour);
    const result = fitEm1Look('Warm', transform);
    expect(result.neutral.b).toBeGreaterThan(3);
    expect(result.neutral.wb.a_b).toBeGreaterThan(0);
    expect(Number.isFinite(result.neutral.wb.g_m)).toBe(true);
    expect(result.look.wb).toBeNull();
    expect(result.after.mean).toBeLessThan(result.before.mean);
    expect(result.look.sat.slice(0, 3).reduce((a, b) => a + b, 0)).toBeGreaterThan(0);
  });

  it('scores a gray-only chroma cast in the report while leaving the camera settings neutral', () => {
    const y = (v: number) => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    const display = (v: number) => v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055;
    const transform: Transform = ([r, g, b]) => r === g && g === b
      ? [display(y(r) * 1.032), display(y(g) * (1 + (0.0722 * 0.12 - 0.2126 * 0.032) / 0.7152)), display(y(b) * 0.88)]
      : [r, g, b];
    const result = fitEm1Look('Tint', transform, { warmK: 0 });
    expect(parameters(result.look)).toEqual(parameters(blankLook()));
    expect(result.after.groups.gray).toBeGreaterThan(1);
    expect(result.neutral.b).toBeGreaterThan(1);
  });

  it('rejects a warm compensation that makes the search cost non-finite', () => {
    const transform: Transform = ([r, g, b]) => [r, g, b * 0.86];
    expect(() => fitEm1Look('Warm', transform, { warmK: 1e308 })).toThrow(/could not score this target/);
  });
});

describe('LUT and preset transforms', () => {
  it('honours per-channel .cube domains and Resolve input ranges for 1D', () => {
    const cube = parseLutCube(fixture('identity.cube') + '\nDOMAIN_MIN 0 0.25 0.5\nDOMAIN_MAX 0.5 0.75 1');
    expect(cubeApply(cube, [0.25, 0.5, 0.75])).toEqual([0.5, 0.5, 0.5]);
    const curve = parseLutCube('LUT_1D_SIZE 2\nLUT_1D_INPUT_RANGE 0.25 0.75\n0 0 0\n1 1 1');
    expect(cubeApply(curve, [0, 0.5, 1])).toEqual([0, 0.5, 1]);
  });

  it.each([
    ['LUT_3D_SIZE 2\n0 0 0', /expected 8/],
    ['LUT_1D_SIZE 2\n0 0 0\n1 1 1\n0 0 0', /expected 2/],
    ['LUT_1D_SIZE 2\n0 0 0\n1 NaN 1', /numbers/],
    ['LUT_1D_SIZE 2\nDOMAIN_MAX 0 1 1\n0 0 0\n1 1 1', /minimum/],
    ['LUT_1D_SIZE 2\nLUT_3D_SIZE 2', /single/],
  ] as [string, RegExp][])('rejects an invalid .cube table', (text, error) => {
    expect(() => parseLutCube(text)).toThrow(error);
  });

  it('maps scene gray and black to the published F-Log2 input code values', () => {
    const transform = flog2Transform(identity(), 0);
    const videoLevel = (srgb: number) => (srgb < 0.04045 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4) ** (1 / 2.4);
    expect(videoLevel(transform([1, 1, 1])[0])).toBeCloseTo(400 / 1023, 3);
    expect(videoLevel(transform([0, 0, 0])[0])).toBeCloseTo(95 / 1023, 3);
    expect(flog2Transform(identity())([1, 1, 1])[0]).toBeGreaterThan(transform([1, 1, 1])[0]);
  });

  it('interprets Lightroom XMP and lrtemplate colour adjustments without a DOM', () => {
    const xmp = presetTransform('<rdf:Description crs:Saturation="-100" />');
    const legacy = presetTransform('s = { settings = { Saturation = -100 }, title = "Desaturate" }');
    const rgb: RGB = [0.8, 0.55, 0.3];
    expect(xmp(rgb)).toEqual(legacy(rgb));
    expect(Math.hypot(...lab(xmp(rgb)).slice(1))).toBeLessThan(0.02);
    expect(() => presetTransform('<rdf:Description crs:CameraProfile="Camera Standard" />')).toThrow(/supported colour/);
  });
});
