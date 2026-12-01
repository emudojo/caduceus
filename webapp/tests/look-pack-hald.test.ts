import { deflateSync, inflateSync } from 'node:zlib';
import { describe, expect, it } from 'vitest';
import { decodeHaldPixels, haldInflatedSize, parseHaldPng } from '../scripts/look-pack-hald';
import { crc32 } from '../src/format';
import { cubeApply } from '../src/om3convert';

function chunk(type: string, data: Buffer): Buffer {
  const out = Buffer.alloc(12 + data.length);
  out.writeUInt32BE(data.length);
  out.write(type, 4, 'ascii');
  data.copy(out, 8);
  out.writeUInt32BE(crc32(out.subarray(4, 8 + data.length)), 8 + data.length);
  return out;
}

function png(depth: 8 | 16, channels: 3 | 4, corrupt?: 'filter' | 'length' | 'dimensions') {
  const side = 8, bpp = depth / 8 * channels, stride = side * bpp, max = 2 ** depth - 1;
  // Level 2 identity cube, written in RGB order with a different PNG predictor on each row.
  const samples = Buffer.alloc(side * stride);
  for (let i = 0; i < side ** 2; i++) {
    const rgba = [i % 4, (i >> 2) % 4, i >> 4, 1];
    for (let c = 0; c < channels; c++) samples.writeUIntBE(rgba[c] * max / 3, i * bpp + c * depth / 8, depth / 8);
  }
  const filters = [
    () => 0,
    (left: number) => left,
    (_left: number, up: number) => up,
    (left: number, up: number) => Math.floor((left + up) / 2),
    (left: number, up: number, corner: number) => {
      const estimate = left + up - corner;
      return [left, up, corner].reduce((a, b) => Math.abs(estimate - a) <= Math.abs(estimate - b) ? a : b);
    },
  ];
  const raw = Buffer.alloc(side * (stride + 1));
  for (let y = 0; y < side; y++) {
    const filter = y % filters.length;
    raw[y * (stride + 1)] = filter;
    const row = y * stride;
    for (let x = 0; x < stride; x++) {
      const left = x >= bpp ? samples[row + x - bpp] : 0;
      const up = y ? samples[row + x - stride] : 0;
      const corner = y && x >= bpp ? samples[row + x - stride - bpp] : 0;
      raw[y * (stride + 1) + 1 + x] = samples[row + x] - filters[filter](left, up, corner);
    }
  }
  if (corrupt === 'filter') raw[0] = 5;
  const header = Buffer.alloc(13);
  header.writeUInt32BE(side);
  header.writeUInt32BE(corrupt === 'dimensions' ? 16 : side, 4);
  header[8] = depth;
  header[9] = channels === 3 ? 2 : 6;
  const data = deflateSync(corrupt === 'length' ? raw.subarray(0, raw.length - 1) : raw);
  return Buffer.concat([
    Buffer.from('89504e470d0a1a0a', 'hex'), chunk('IHDR', header),
    chunk('IDAT', data.subarray(0, 2)), chunk('IDAT', data.subarray(2)), chunk('IEND', Buffer.alloc(0)),
  ]);
}

function read(pngData: Buffer) {
  const { image, compressed } = parseHaldPng(pngData);
  return decodeHaldPixels(image, inflateSync(compressed, { maxOutputLength: haldInflatedSize(image) }));
}

describe('HaldCLUT PNG for the look-pack builder', () => {
  it.each([[8, 3], [16, 4]] as const)('reconstructs all filters for %i-bit PNGs with %i channels', (depth, channels) => {
    const cube = read(png(depth, channels));
    expect(cube.size).toBe(4);
    for (let i = 0; i < 64; i++) {
      expect(cube.data.slice(i * 3, i * 3 + 3)).toEqual(Float32Array.of((i % 4) / 3, ((i >> 2) % 4) / 3, (i >> 4) / 3));
    }
    const [r, g, b] = cubeApply(cube, [0.21, 0.58, 0.92]);
    expect(r).toBeCloseTo(0.21, 6);
    expect(g).toBeCloseTo(0.58, 6);
    expect(b).toBeCloseTo(0.92, 6);
  });

  it('rejects damaged PNG bytes, filters and Hald dimensions', () => {
    const valid = png(8, 3);
    const badCrc = Buffer.from(valid);
    badCrc[20] ^= 1;
    expect(() => read(badCrc)).toThrow(/IHDR CRC/);
    expect(() => read(valid.subarray(0, valid.length - 1))).toThrow(/Truncated PNG chunk/);
    expect(() => read(png(8, 3, 'filter'))).toThrow(/Unknown PNG filter 5/);
    expect(() => read(png(8, 3, 'length'))).toThrow(/PNG size/);
    expect(() => read(png(8, 3, 'dimensions'))).toThrow(/Invalid HaldCLUT dimensions/);
  });
});
