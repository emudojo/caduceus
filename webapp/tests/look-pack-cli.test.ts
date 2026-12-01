import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { expect, it } from 'vitest';
import { checkLooksBin, decodeLooksBin } from '../src/format';

const root = fileURLToPath(new URL('../../', import.meta.url));
const canRunTypeScriptCli = process.allowedNodeEnvironmentFlags.has('--experimental-transform-types');

it.runIf(canRunTypeScriptCli)('builds a deterministic 16-slot pack, and rejects a malformed source even when it has a fallback', () => {
  const tempDir = resolve(tmpdir());
  const scratch = mkdtempSync(join(tempDir, 'c17-look-pack-'));
  try {
    const manifest = join(scratch, 'manifest.json');
    const grade = join(scratch, 'Rec709 display.cube');
    const entries = [
      { name: 'Provia' },
      { name: 'Classic Chrome', kind: 'cube-srgb', file: 'Rec709 display.cube', fallback: 'Cl. Chrome' },
      { name: 'Missing LUT', kind: 'cube-srgb', file: 'absent.cube', fallback: 'Velvia' },
      { name: 'Preset', kind: 'xmp', file: 'saturation.xmp' },
      ...Array.from({ length: 12 }, (_, i) => ({ name: `Placeholder ${i + 1}`, fallback: 'neutral' })),
    ];
    writeFileSync(manifest, JSON.stringify(entries));
    writeFileSync(grade, 'TITLE "Rec.709 display grade"\nLUT_3D_SIZE 2\n0 0 0\n0.85 0 0\n0 0.9 0\n0.85 0.9 0\n0 0 1\n0.85 0 1\n0 0.9 1\n0.85 0.9 1\n');
    writeFileSync(join(scratch, 'saturation.xmp'), '<rdf:Description crs:Saturation="-20" />');

    const run = (destination: string) => spawnSync(process.execPath,
      ['--experimental-transform-types', 'webapp/scripts/build-look-pack.ts', manifest, destination],
      { cwd: root, encoding: 'utf8' });
    const first = join(scratch, 'first'), second = join(scratch, 'second');
    for (const destination of [first, second]) {
      const proc = run(destination);
      expect(proc.status, proc.stderr).toBe(0);
      expect(proc.stdout).toContain('16 slots, 2 fitted, 13 fallback');
    }
    const sums = readFileSync(join(first, 'SHA256SUMS'), 'utf8');
    expect(sums).toBe(readFileSync(join(second, 'SHA256SUMS'), 'utf8'));
    for (const line of sums.trim().split('\n')) {
      const [hash, file] = line.split('  ');
      const contents = readFileSync(join(first, file));
      expect(createHash('sha256').update(contents).digest('hex')).toBe(hash);
      expect(contents.equals(readFileSync(join(second, file)))).toBe(true);
    }

    const bin = readFileSync(join(first, 'EM1MOD/LOOKS.BIN'));
    expect(bin.length).toBe(1088);
    expect(checkLooksBin(bin)).toEqual([]);
    const looks = decodeLooksBin(bin).looks;
    expect(looks.map(({ name }) => name)).toEqual(entries.map(({ name }) => name));
    expect(looks[2].sat.some((value) => value !== 0)).toBe(true);
    expect(looks[4].sat).toEqual(looks[0].sat);
    const probes = decodeLooksBin(readFileSync(join(first, 'probe/EM1MOD/LOOKS.BIN'))).looks;
    expect(probes.map(({ name }) => name)).toEqual(['Probe H+7 Red', 'Probe H-7 Red']);
    expect(probes.map(({ hue }) => hue)).toEqual([[0, 0, 7, 7, 0, 0, 0, 0, 0, 0, 0, 0], [0, 0, -7, -7, 0, 0, 0, 0, 0, 0, 0, 0]]);
    expect(readFileSync(join(first, 'report.md'), 'utf8')).toMatch(/Missing LUT[^\n]+— \| — \| Chưa có nguồn chuẩn[^\n]+Velvia[^\n]+absent\.cube/);

    writeFileSync(grade, 'LUT_3D_SIZE 2\n0 0 0\n');
    const bad = join(scratch, 'invalid');
    const proc = run(bad);
    expect(proc.status).toBe(1);
    expect(proc.stderr).toMatch(/Slot 2 Classic Chrome.*Rec709 display\.cube.*expected 8/);
    expect(existsSync(bad)).toBe(false);
  } finally {
    if (dirname(scratch) === tempDir) rmSync(scratch, { recursive: true });
  }
});
