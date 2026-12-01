import { crc32 } from '../src/format';
import type { Cube } from '../src/om3convert';

const PNG_SIGNATURE = [137, 80, 78, 71, 13, 10, 26, 10];

export interface HaldImage {
  width: number;
  depth: 8 | 16;
  channels: 3 | 4;
}

function paeth(left: number, above: number, corner: number) {
  const p = left + above - corner;
  const a = Math.abs(p - left), b = Math.abs(p - above), c = Math.abs(p - corner);
  return a <= b && a <= c ? left : b <= c ? above : corner;
}

const predictors = [
  (_left: number, _above: number, _corner: number) => 0,
  (left: number) => left,
  (_left: number, above: number) => above,
  (left: number, above: number) => (left + above) >>> 1,
  paeth,
];

/** Extract the original zlib stream from a noninterlaced RGB/RGBA HaldCLUT PNG. */
export function parseHaldPng(png: Uint8Array): { image: HaldImage; compressed: Uint8Array } {
  if (!PNG_SIGNATURE.every((value, i) => png[i] === value)) throw new Error('Expected a PNG HaldCLUT.');
  const parts: Uint8Array[] = [];
  let width = 0, height = 0, depth: 8 | 16 = 8, channels: 3 | 4 = 3;
  let endedData = false;
  let endedImage = false;
  const view = new DataView(png.buffer, png.byteOffset, png.byteLength);
  for (let pos = 8; pos < png.length;) {
    if (png.length - pos < 12) throw new Error('Truncated PNG chunk.');
    const size = view.getUint32(pos);
    const end = pos + 8 + size;
    const type = String.fromCharCode(...png.subarray(pos + 4, pos + 8));
    if (end + 4 > png.length) throw new Error(`Truncated PNG ${type} chunk.`);
    if (crc32(png.subarray(pos + 4, end)) !== view.getUint32(end)) throw new Error(`Bad PNG ${type} CRC.`);
    const chunk = png.subarray(pos + 8, end);
    if (pos === 8 && type !== 'IHDR') throw new Error('Missing PNG IHDR.');

    if (type === 'IHDR') {
      if (pos !== 8 || size !== 13) throw new Error('Invalid PNG IHDR.');
      width = view.getUint32(pos + 8);
      height = view.getUint32(pos + 12);
      if ((chunk[9] !== 2 && chunk[9] !== 6) || (chunk[8] !== 8 && chunk[8] !== 16) || chunk[10] || chunk[11] || chunk[12]) {
        throw new Error('Use a noninterlaced 8-bit or 16-bit RGB/RGBA PNG for a HaldCLUT.');
      }
      depth = chunk[8];
      channels = chunk[9] === 2 ? 3 : 4;
    } else if (type === 'IDAT') {
      if (endedData) throw new Error('PNG IDAT chunks must be consecutive.');
      parts.push(chunk);
    } else if (type === 'IEND') {
      if (size !== 0 || end + 4 !== png.length) throw new Error('Invalid PNG IEND.');
      endedImage = true;
    } else {
      if ((png[pos + 4] & 32) === 0 && type !== 'PLTE') throw new Error(`Unsupported PNG chunk ${type}.`);
      endedData = parts.length > 0;
    }
    pos = end + 4;
  }

  // A level-L Hald is L³ pixels per side and stores an L² cube in row order, with red changing fastest.
  const level = Math.round(Math.cbrt(width));
  if (width !== height || width !== level ** 3 || level < 2 || level > 16) {
    throw new Error(`Invalid HaldCLUT dimensions ${width}×${height}. Use a level 2–16 HaldCLUT.`);
  }
  if (!endedImage || !parts.length) throw new Error('Incomplete PNG image data.');
  const compressed = new Uint8Array(parts.reduce((sum, part) => sum + part.length, 0));
  let offset = 0;
  for (const part of parts) {
    compressed.set(part, offset);
    offset += part.length;
  }
  return { image: { width, depth, channels }, compressed };
}

const stride = ({ width, depth, channels }: HaldImage) => 1 + width * channels * depth / 8;
export const haldInflatedSize = (image: HaldImage): number => image.width * stride(image);

/** Undo the PNG row filters in place and read the first three channels in Hald order. */
export function decodeHaldPixels(image: HaldImage, raw: Uint8Array): Cube {
  const { width, depth, channels } = image;
  const bytesPerChannel = depth / 8;
  const bytesPerPixel = channels * bytesPerChannel;
  const rowBytes = stride(image);
  if (raw.length !== haldInflatedSize(image)) throw new Error('PNG size does not match its image data.');

  const data = new Float32Array(width ** 2 * 3);
  for (let y = 0; y < width; y++) {
    const start = y * rowBytes;
    const filter = raw[start];
    const predict = predictors[filter];
    if (!predict) throw new Error(`Unknown PNG filter ${filter}.`);
    const row = raw.subarray(start + 1, start + rowBytes);
    const above = y > 0 ? raw.subarray(start - rowBytes + 1, start) : undefined;
    if (filter) for (let x = 0; x < row.length; x++) {
      const left = x >= bytesPerPixel ? row[x - bytesPerPixel] : 0;
      const corner = x >= bytesPerPixel ? above?.[x - bytesPerPixel] ?? 0 : 0;
      row[x] += predict(left, above?.[x] ?? 0, corner);
    }
    for (let x = 0; x < width; x++) for (let c = 0; c < 3; c++) {
      const at = x * bytesPerPixel + c * bytesPerChannel;
      data[(y * width + x) * 3 + c] = depth === 8 ? row[at] / 255 : (row[at] * 256 + row[at + 1]) / 65535;
    }
  }
  return { title: '', size: Math.round(Math.cbrt(width)) ** 2, dim: 3, min: [0, 0, 0], max: [1, 1, 1], data };
}
