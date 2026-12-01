import { cubeApply, lab, lightroomTransform, parseCube, parseLightroom, type Cube, type RGB, type Transform } from './om3convert';

const clamp01 = (value: number) => Math.max(0, Math.min(1, value));
const srgbDecode = (value: number) => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
const srgbEncode = (value: number) => value <= 0.0031308 ? value * 12.92 : 1.055 * value ** (1 / 2.4) - 0.055;
const numberToken = /^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/;

function numbers(tokens: string[], count: number, line: number): number[] {
  if (tokens.length !== count || !tokens.every((token) => numberToken.test(token) && Number.isFinite(Math.fround(Number(token))))) {
    throw new Error(`Invalid .cube numbers on line ${line}.`);
  }
  return tokens.map(Number);
}

/** Validate the table and input range before passing the rows to the shared .cube parser. */
export function parseLutCube(text: string): Cube {
  const rows: string[] = [];
  let size = 0, dimension = 0, entries = 0;
  let min: number[] | undefined, max: number[] | undefined;
  let range: { dimension: number; min: number; max: number } | undefined;
  let lineNumber = 0;
  for (const raw of text.split(/\r?\n/)) {
    lineNumber++;
    const line = raw.trim();
    if (!line || line.startsWith('#')) continue;
    if (/^TITLE\s/.test(line)) {
      rows.push(line);
      continue;
    }
    const [key, ...values] = line.replace(/\s*#.*$/, '').split(/\s+/);
    if (key === 'LUT_1D_SIZE' || key === 'LUT_3D_SIZE') {
      if (dimension) throw new Error('Use a .cube file with a single 1D or 3D table.');
      [size] = numbers(values, 1, lineNumber);
      if (!/^\d+$/.test(values[0]) || size < 2 || size > 256) {
        throw new Error(`Invalid .cube table size on line ${lineNumber}.`);
      }
      dimension = Number(key[4]);
      rows.push(`${key} ${size}`);
    } else if (key === 'DOMAIN_MIN' || key === 'DOMAIN_MAX') {
      if ((key === 'DOMAIN_MIN' ? min : max) || range) throw new Error('The .cube file defines its input range more than once.');
      const domain = numbers(values, 3, lineNumber);
      if (key === 'DOMAIN_MIN') min = domain;
      else max = domain;
    } else if (key === 'LUT_1D_INPUT_RANGE' || key === 'LUT_3D_INPUT_RANGE') {
      if (range || min || max) throw new Error('The .cube file defines its input range more than once.');
      const [low, high] = numbers(values, 2, lineNumber);
      range = { dimension: Number(key[4]), min: low, max: high };
    } else {
      if (!dimension) throw new Error(`Expected .cube table size before line ${lineNumber}.`);
      numbers([key, ...values], 3, lineNumber);
      rows.push([key, ...values].join(' '));
      entries++;
    }
  }
  if (!dimension) throw new Error('The .cube file has no table size.');
  if (entries !== size ** dimension) throw new Error(`The .cube table has ${entries} rows, expected ${size ** dimension}.`);
  if (range) {
    if (range.dimension !== dimension) throw new Error('The .cube input range and table dimensions differ.');
    min = Array(3).fill(range.min);
    max = Array(3).fill(range.max);
  }
  min ??= [0, 0, 0];
  max ??= [1, 1, 1];
  if (min.some((value, i) => value >= max[i])) throw new Error('Each .cube input minimum must be below its maximum.');
  rows.push(`DOMAIN_MIN ${min.join(' ')}`, `DOMAIN_MAX ${max.join(' ')}`);
  return parseCube(rows.join('\n'));
}

export function presetTransform(text: string): Transform {
  const preset = parseLightroom(text);
  const colourSetting = /^(Exposure(?:2012)?|Contrast(?:2012)?|(?:Highlights|Shadows|Whites|Blacks)2012|(?:Incremental)?(?:Temperature|Tint)|Saturation|Vibrance|(?:Hue|Saturation|Luminance)Adjustment\w+|SplitToning\w+|ColorGrade\w+|Parametric\w+)$/;
  if (!Object.keys(preset.s).some((key) => colourSetting.test(key)) && !Object.values(preset.curves).some((curve) => curve.length >= 2)) {
    throw new Error('The Lightroom preset has no supported colour or tone settings.');
  }
  return lightroomTransform(preset);
}

const bt709ToBt2020 = [
  [0.627404, 0.329283, 0.043313],
  [0.069097, 0.919540, 0.011363],
  [0.016392, 0.088013, 0.895595],
];

/** F-Log2/F-Gamut into a Fuji video LUT, then BT.1886 display light into sRGB (FILM_SIMS.md §2.1). */
export function flog2Transform(cube: Cube, whiteEv = 2.5): Transform {
  if (cube.dim !== 3) throw new Error('F-Log2 requires a 3D cube.');
  const white = 0.18 * 2 ** whiteEv;
  if (!Number.isFinite(white) || white <= 0) throw new Error('Invalid F-Log2 white exposure.');
  return (colour) => {
    const [r, g, b] = colour.map(srgbDecode);
    const flog2 = bt709ToBt2020.map(([mr, mg, mb]) => {
      const scene = white * (mr * r + mg * g + mb * b);
      return scene < 0.000889 ? 8.799461 * scene + 0.092864 : 0.245281 * Math.log10(5.555556 * scene + 0.064829) + 0.384316;
    }) as RGB;
    return cubeApply(cube, flog2).map((channel) => clamp01(srgbEncode(channel ** 2.4))) as RGB;
  };
}

export function targetLab(colour: RGB, transform: Transform, reference?: Transform): RGB {
  const transformed = lab(transform(colour).map(clamp01) as RGB);
  if (!reference) return transformed;
  const base = lab(reference(colour).map(clamp01) as RGB);
  const original = lab(colour);
  return [original[0] + (transformed[0] - base[0]), original[1] + (transformed[1] - base[1]), original[2] + (transformed[2] - base[2])];
}

/** Display the source target. Fit in Lab before clipping the relative target to the display gamut. */
export function targetTransform(transform: Transform, reference?: Transform): Transform {
  if (!reference) return (colour) => transform(colour).map(clamp01) as RGB;
  return (colour) => {
    const [lightness, a, b] = targetLab(colour, transform, reference);
    const fy = (lightness + 16) / 116;
    const inverse = (value: number) => value ** 3 > 0.008856 ? value ** 3 : (value - 16 / 116) / 7.787;
    const x = 0.95047 * inverse(fy + a / 500), y = inverse(fy), z = 1.08883 * inverse(fy - b / 200);
    return [3.2406255 * x - 1.5372080 * y - 0.4986286 * z,
      -0.9689307 * x + 1.8757561 * y + 0.0415175 * z,
      0.0557101 * x - 0.2040211 * y + 1.0569959 * z].map((value) => clamp01(srgbEncode(value))) as RGB;
  };
}
