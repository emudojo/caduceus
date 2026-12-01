// Fit the display-sRGB look rendered by Caduceus C17 on the E-M1 II.
// The discrete search follows caduceus-om3's converter (see om3convert.ts).
import { HL_MAX, SAT_MAX } from './format';
import { targetLab } from './lut-transform';
import { lab, rgbToHsv, testColours, type RGB, type Transform } from './om3convert';
import { blankLook, TONE_HSM_MAX, type Look } from './pack';
import { renderLook } from './preview';
import { toEm1 } from './targets/em1mk2';

export { flog2Transform, parseLutCube, presetTransform, targetTransform } from './lut-transform';

export interface FitOptions {
  reference?: Transform;
  noWb?: boolean;
  warmK?: number;
  smoothness?: number; // Weight of the mean squared step across neighbouring sectors.
}

type Group = 'gray' | 'skin' | 'sky' | 'foliage' | 'hue';
interface ErrorStats {
  mean: number;
  p95: number;
  groups: Record<Group, number>;
}

export interface FitResult {
  look: Look;
  before: ErrorStats;
  after: ErrorStats;
  grade: 'close' | 'fair' | 'rough';
  neutral: { a: number; b: number; wb: { a_b: number; g_m: number } };
}

type Lab = [number, number, number];
const RADIANS = Math.PI / 180;
const LAMBDA = 0.0005; // penalize unused steps while retaining changes visible in the preview
const MAX_SWEEPS = 12;
// testColours() starts with 12 grays, six skin patches, two sky and two foliage patches.
const GROUPS: Record<Group, [number, number?]> = {
  gray: [0, 12], skin: [12, 18], sky: [18, 20], foliage: [20, 22], hue: [22],
};

function lightnessError(first: number, second: number): number {
  const distanceFromMid = ((first + second) / 2 - 50) ** 2;
  return (second - first) / (1 + 0.015 * distanceFromMid / Math.sqrt(20 + distanceFromMid));
}

function hueDegrees(a: number, b: number): number {
  const hue = Math.atan2(b, a) / RADIANS;
  return hue < 0 ? hue + 360 : hue;
}

function chromaFactor(chroma: number): number {
  const power = chroma ** 7;
  return Math.sqrt(power / (power + 25 ** 7));
}

// CIEDE2000, with unit parametric factors. Sharma, Wu & Dalal (2005), doi:10.1002/col.20070.
function de2000Squared(first: Lab, second: Lab): number {
  const [l1, a1, b1] = first, [l2, a2, b2] = second;
  const chroma = (Math.hypot(a1, b1) + Math.hypot(a2, b2)) / 2;
  const gain = 1 + 0.5 * (1 - chromaFactor(chroma));
  const c1 = Math.hypot(a1 * gain, b1), c2 = Math.hypot(a2 * gain, b2);
  const h1 = c1 ? hueDegrees(a1 * gain, b1) : 0;
  const h2 = c2 ? hueDegrees(a2 * gain, b2) : 0;
  let hueDifference = h2 - h1;
  let meanHue = h1 + h2;
  if (c1 && c2) {
    if (hueDifference > 180) hueDifference -= 360;
    else if (hueDifference < -180) hueDifference += 360;
    if (Math.abs(h2 - h1) > 180) meanHue += meanHue < 360 ? 360 : -360;
    meanHue /= 2;
  } else {
    hueDifference = 0;
  }
  const hueDelta = 2 * Math.sqrt(c1 * c2) * Math.sin(hueDifference * RADIANS / 2);
  const meanChroma = (c1 + c2) / 2;
  const hueWeight = 1 - 0.17 * Math.cos((meanHue - 30) * RADIANS)
    + 0.24 * Math.cos(2 * meanHue * RADIANS)
    + 0.32 * Math.cos((3 * meanHue + 6) * RADIANS)
    - 0.20 * Math.cos((4 * meanHue - 63) * RADIANS);
  const l = lightnessError(l1, l2);
  const c = (c2 - c1) / (1 + 0.045 * meanChroma);
  const h = hueDelta / (1 + 0.015 * meanChroma * hueWeight);
  const rotation = -2 * chromaFactor(meanChroma) * Math.sin(60 * RADIANS * Math.exp(-(((meanHue - 275) / 25) ** 2)));
  return Math.max(0, l * l + c * c + h * h + rotation * c * h);
}

export function de2000(first: Lab, second: Lab): number {
  return Math.sqrt(de2000Squared(first, second));
}

function sampleRenderer(rgb: RGB[]): (look: Look) => Lab[] {
  // The renderer only uses the dimensions and pixel buffer. No Canvas or DOM is required here.
  const width = rgb.length;
  const source: ImageData = {
    width, height: 1, colorSpace: 'srgb',
    data: Uint8ClampedArray.from(rgb.flatMap(([r, g, b]) => [r * 255, g * 255, b * 255, 255])),
  };
  // Capture the values before Canvas quantizes them. The preview adds half a byte at the write.
  const pixels = new Float32Array(source.data.length);
  const output = { ...source, data: pixels } as unknown as ImageData;
  return (look) => {
    renderLook(source, output, look, { advice: false });
    return rgb.map((_, i) => {
      const p = 4 * i;
      return lab([(pixels[p] - 0.5) / 255, (pixels[p + 1] - 0.5) / 255, (pixels[p + 2] - 0.5) / 255]);
    });
  };
}

interface Parameter {
  get: (look: Look) => number;
  set: (look: Look, value: number) => void;
  limit: number;
}

function sectorParameters(field: 'sat' | 'hue' | 'light', limit: number): Parameter[] {
  return Array.from({ length: 12 }, (_, i) => ({
    get: (look) => look[field][i], set: (look, value) => { look[field][i] = value; }, limit,
  }));
}

const TONE_ORDER = ['midtones', 'highlights', 'shadows'] as const;
const PARAMETERS: Parameter[] = [
  ...TONE_ORDER.map((field): Parameter => ({
    get: (look) => look.tone[field], set: (look, value) => { look.tone[field] = value; }, limit: TONE_HSM_MAX,
  })),
  ...sectorParameters('sat', SAT_MAX),
  ...sectorParameters('hue', HL_MAX),
  ...sectorParameters('light', HL_MAX),
];

function sectorRoughness(look: Look): number {
  let squaredSteps = 0, edges = 0;
  for (const field of ['sat', 'hue', 'light'] as const) {
    const values = look[field];
    for (let i = 0; i < values.length; i++) squaredSteps += (values[i] - values[(i + 1) % values.length]) ** 2;
    edges += values.length;
  }
  return squaredSteps / edges;
}

// Fill in the native YCbCr hue ring with unclipped colours at two chroma strengths and lightnesses.
// Anchor those patches on the common 33-point grid to reduce LUT interpolation error.
const SECTOR_PATCHES: RGB[] = Array.from({ length: 72 }, (_, i) => {
  const angle = i * 5 * RADIANS;
  const patches: RGB[] = [];
  for (const y of [0.42, 0.58]) for (const chroma of [0.14, 0.23]) {
    const cb = chroma * Math.cos(angle), cr = chroma * Math.sin(angle);
    const rgb = [y + 1.402 * cr, y - 0.344136 * cb - 0.714136 * cr, y + 1.772 * cb];
    patches.push(rgb.map((value) => Math.round(value * 32) / 32) as RGB);
  }
  return patches;
}).flat();

function solveNormalEquations(columns: Float64Array[], residual: Float64Array): number[] {
  const dot = (a: Float64Array, b: Float64Array) => a.reduce((sum, value, i) => sum + value * b[i], 0);
  const n = columns.length;
  const matrix = columns.map((column, i) => {
    const row = columns.map((other) => dot(column, other));
    row[i] += 0.001 * Math.max(row[i], 1);
    row.push(dot(column, residual));
    return row;
  });
  for (let i = 0; i < n; i++) {
    for (let j = i + 1; j < n; j++) {
      const factor = matrix[j][i] / matrix[i][i];
      for (let k = i + 1; k <= n; k++) matrix[j][k] -= factor * matrix[i][k];
    }
  }
  const step = new Array<number>(n).fill(0);
  for (let i = n - 1; i >= 0; i--) {
    let value = matrix[i][n];
    for (let j = i + 1; j < n; j++) value -= matrix[i][j] * step[j];
    step[i] = value / matrix[i][i];
  }
  return step;
}

// Estimate an integer starting point jointly, since two neighbouring sliders can cancel each other.
// The exact perceptual cost still decides which changes are accepted.
function jointStep(look: Look, model: (look: Look) => Lab[], output: Lab[], target: Lab[], weights: number[], grayCount: number): number[] {
  const differences = (a: Lab[], b: Lab[], divisor = 1) => {
    const result = new Float64Array(a.length * 3);
    for (let i = 0; i < a.length; i++) {
      const [l, u, v] = target[i];
      const weight = Math.sqrt(weights[i]) / divisor;
      const chromaWeight = i < grayCount ? 0 : weight / (1 + 0.035 * Math.hypot(u, v));
      const lightnessWeight = weight * (l < 50 ? 0.8 : 1);
      result[3 * i] = (a[i][0] - b[i][0]) * lightnessWeight;
      result[3 * i + 1] = (a[i][1] - b[i][1]) * chromaWeight;
      result[3 * i + 2] = (a[i][2] - b[i][2]) * chromaWeight;
    }
    return result;
  };
  const columns = PARAMETERS.map((parameter) => {
    const current = parameter.get(look);
    const low = Math.max(-parameter.limit, current - 1);
    const high = Math.min(parameter.limit, current + 1);
    parameter.set(look, low);
    const minus = low === current ? output : model(look);
    parameter.set(look, high);
    const plus = high === current ? output : model(look);
    parameter.set(look, current);
    return differences(plus, minus, high - low);
  });
  return solveNormalEquations(columns, differences(target, output));
}

function mean(values: number[]): number {
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}

function metrics(output: Lab[], target: Lab[], weights: number[]): ErrorStats {
  const differences = output.map((colour, i) => de2000(colour, target[i]));
  const sorted = differences.slice().sort((a, b) => a - b);
  const groups = Object.fromEntries(Object.entries(GROUPS).map(([name, [start, end]]) =>
    [name, mean(differences.slice(start, end))],
  )) as ErrorStats['groups'];
  return {
    mean: differences.reduce((sum, error, i) => sum + error * weights[i], 0) / weights.reduce((a, b) => a + b, 0),
    p95: sorted[Math.ceil(0.95 * sorted.length) - 1],
    groups,
  };
}

// Estimate both axes from the preview's response to +/-1 WB step across the gray ramp.
function equivalentWb(render: (look: Look) => Lab[], a: number, b: number): FitResult['neutral']['wb'] {
  if (Math.abs(a) + Math.abs(b) < 1e-9) return { a_b: 0, g_m: 0 };
  const steps = (axis: 'a_b' | 'g_m', value: number) => {
    const look = blankLook();
    look.wb = { a_b: 0, g_m: 0, [axis]: value };
    return render(look).slice(...GROUPS.gray);
  };
  const response = (axis: 'a_b' | 'g_m') => {
    const plus = steps(axis, 1), minus = steps(axis, -1);
    return [mean(plus.map((c, i) => (c[1] - minus[i][1]) / 2)), mean(plus.map((c, i) => (c[2] - minus[i][2]) / 2))];
  };
  const [abA, abB] = response('a_b'), [gmA, gmB] = response('g_m');
  const determinant = abA * gmB - abB * gmA;
  return { a_b: (a * gmB - b * gmA) / determinant, g_m: (b * abA - a * abB) / determinant };
}

export function fitEm1Look(name: string, transform: Transform, options: FitOptions = {}): FitResult {
  const { reference, noWb = true, warmK = 1, smoothness = 0 } = options;
  if (!Number.isFinite(warmK) || warmK < 0) throw new Error('warmK must be a finite nonnegative number.');
  if (!Number.isFinite(smoothness) || smoothness < 0) throw new Error('smoothness must be a finite nonnegative number.');
  const samples = testColours();
  const reportCount = samples.rgb.length;
  const rgb = samples.rgb.map((colour) => colour.map((channel) => Math.round(channel * 255) / 255) as RGB).concat(SECTOR_PATCHES);
  const target = rgb.map((colour) => targetLab(colour, transform, reference));
  if (target.some((colour) => !colour.every(Number.isFinite))) throw new Error('The colour transform produced a non-finite target.');
  const grayCount = GROUPS.gray[1]!;
  const labs = rgb.slice(0, grayCount).map(lab);
  const a = mean(labs.map((c, i) => target[i][1] - c[1]));
  const b = mean(labs.map((c, i) => target[i][2] - c[2]));
  const weights = samples.w.concat(SECTOR_PATCHES.map(() => 2));
  const adjusted = target.map((colour, i): Lab => {
    const [hue, saturation] = rgbToHsv(rgb[i]);
    if (!noWb || saturation === 0 || hue < 15 || hue > 75) return colour;
    weights[i] *= 2;
    return [colour[0], colour[1] + warmK * a, colour[2] + warmK * b];
  });
  const weightSum = weights.reduce((sum, weight) => sum + weight, 0);
  const render = sampleRenderer(rgb);
  const model = (look: Look) => render(toEm1(look));
  const look = blankLook('colour', name);
  const cost = (output: Lab[], steps: number): number => {
    let error = 0;
    for (let i = 0; i < output.length; i++) {
      const difference = noWb && i < grayCount
        ? lightnessError(output[i][0], adjusted[i][0]) ** 2
        : de2000Squared(output[i], adjusted[i]);
      error += weights[i] * difference;
    }
    const fitCost = error / weightSum + LAMBDA * steps;
    return smoothness ? fitCost + smoothness * sectorRoughness(look) : fitCost;
  };

  const before = model(look);
  let steps = 0;
  let bestCost = cost(before, steps);
  if (!Number.isFinite(bestCost)) throw new Error('The fit could not score this target. Check warmK and the source transform.');
  let output = before;
  for (let iteration = 0; iteration < 5; iteration++) {
    if (bestCost < 0.02) break;
    const delta = jointStep(look, model, output, adjusted, weights, noWb ? grayCount : 0);
    const current = PARAMETERS.map((parameter) => parameter.get(look));
    let improved = false;
    for (const scale of [1, 0.5, 0.25]) {
      let candidateSteps = 0;
      PARAMETERS.forEach((parameter, i) => {
        const value = Math.max(-parameter.limit, Math.min(parameter.limit, Math.round(current[i] + scale * delta[i]))) || 0;
        parameter.set(look, value);
        candidateSteps += Math.abs(value);
      });
      const candidate = model(look);
      const candidateCost = cost(candidate, candidateSteps);
      if (candidateCost < bestCost - 1e-8) {
        output = candidate;
        bestCost = candidateCost;
        steps = candidateSteps;
        improved = true;
        break;
      }
    }
    if (!improved) {
      PARAMETERS.forEach((parameter, i) => parameter.set(look, current[i]));
      break;
    }
  }
  for (let sweep = 0; sweep < MAX_SWEEPS; sweep++) {
    let moved = false;
    for (const parameter of PARAMETERS) {
      const current = parameter.get(look);
      let best = current;
      for (let next = Math.max(-parameter.limit, current - 2); next <= Math.min(parameter.limit, current + 2); next++) {
        if (next === current) continue;
        parameter.set(look, next);
        const nextSteps = steps + Math.abs(next) - Math.abs(current);
        const nextCost = cost(model(look), nextSteps);
        if (nextCost < bestCost - 1e-8) {
          best = next;
          bestCost = nextCost;
        }
      }
      parameter.set(look, best);
      steps += Math.abs(best) - Math.abs(current);
      moved ||= best !== current;
    }
    if (!moved) break;
  }

  const reportTarget = target.slice(0, reportCount);
  const after = metrics(model(look).slice(0, reportCount), reportTarget, samples.w);
  return {
    look,
    before: metrics(before.slice(0, reportCount), reportTarget, samples.w),
    after,
    grade: after.mean < 4 ? 'close' : after.mean < 7 ? 'fair' : 'rough',
    neutral: { a, b, wb: equivalentWb(render, a, b) },
  };
}
