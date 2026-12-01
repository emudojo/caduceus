import { isAbsolute, win32 } from 'node:path';
import { nameProblem, SLOT_NAME_MAX } from '../src/format';

const KINDS = ['cube-srgb', 'cube-log', 'hald', 'xmp'] as const;
const FIELDS = ['name', 'kind', 'file', 'ref', 'log', 'whiteEv', 'warmK', 'fallback', 'source'];
export const SLOT_COUNT = 16;
export const DEFAULT_WHITE_EV = 2.5;
export const DEFAULT_WARM_K = 1;
export type SourceKind = (typeof KINDS)[number];

export interface Slot {
  name: string;
  kind?: SourceKind;
  file?: string;
  ref?: string;
  whiteEv?: number;
  warmK: number;
  fallback?: string;
  source?: string;
}

function textField(row: Record<string, unknown>, field: string, detail: string): string | undefined {
  const value = row[field];
  if (value === undefined) return undefined;
  if (typeof value !== 'string' || !value.trim() || /[\x00-\x1f\x7f]/.test(value)) {
    throw new Error(`${detail}: ${field} must be nonempty single-line text.`);
  }
  return value;
}

function numberField(value: unknown, field: string, detail: string): number | undefined {
  if (value === undefined) return undefined;
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    throw new Error(`${detail}: ${field} must be a finite number.`);
  }
  return value;
}

export function parseManifest(value: unknown): Slot[] {
  if (!Array.isArray(value) || value.length !== SLOT_COUNT) {
    throw new Error(`The manifest must be an array with exactly ${SLOT_COUNT} slots.`);
  }
  const names = new Set<string>();
  return value.map((entry: unknown, i): Slot => {
    const detail = `Slot ${i + 1}`;
    if (typeof entry !== 'object' || !entry || Array.isArray(entry)) throw new Error(`${detail} must be an object.`);
    const row = entry as Record<string, unknown>;
    const name = textField(row, 'name', detail) ?? '';
    const badName = nameProblem(name, SLOT_NAME_MAX);
    if (badName) throw new Error(`${detail}: ${badName}`);
    const key = name.toLowerCase();
    if (names.has(key)) throw new Error(`${detail}: duplicate name ${name}.`);
    names.add(key);

    if (i === 0) {
      if (name !== 'Provia' || Object.keys(row).length !== 1) {
        throw new Error('Slot 1 must be { "name": "Provia" }, the neutral reference.');
      }
      return { name, warmK: DEFAULT_WARM_K };
    }
    for (const field of Object.keys(row)) {
      if (!FIELDS.includes(field)) throw new Error(`${detail}: unknown field ${field}.`);
    }
    const kind = KINDS.find((item) => item === row.kind);
    if (!kind && row.kind !== undefined) throw new Error(`${detail}: kind must be ${KINDS.join(', ')}.`);
    const file = textField(row, 'file', detail);
    const ref = textField(row, 'ref', detail);
    const fallback = textField(row, 'fallback', detail);
    const source = textField(row, 'source', detail);
    for (const path of [file, ref]) {
      if (path && (isAbsolute(path) || win32.isAbsolute(path) || /^[a-z]:/i.test(path))) {
        throw new Error(`${detail}: ${path} must be relative to the manifest.`);
      }
    }
    if (file && !kind) throw new Error(`${detail}: file requires a source kind.`);
    if (!file && !fallback) throw new Error(`${detail}: supply a source file or a fallback.`);
    const warmK = numberField(row.warmK, 'warmK', detail) ?? DEFAULT_WARM_K;
    if (warmK < 0) throw new Error(`${detail}: warmK must be nonnegative.`);
    const whiteEv = numberField(row.whiteEv, 'whiteEv', detail);
    if (kind === 'cube-log') {
      if (file && !ref) throw new Error(`${detail}: cube-log requires a Provia ref.`);
      if (row.log !== undefined && row.log !== 'flog2') throw new Error(`${detail}: cube-log supports flog2.`);
    } else if (ref || row.log !== undefined || whiteEv !== undefined) {
      throw new Error(`${detail}: ref, log and whiteEv apply to cube-log only.`);
    }
    return { name, kind, file, ref, fallback, source, warmK, whiteEv };
  });
}
