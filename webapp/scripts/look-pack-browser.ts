import { flog2Transform, presetTransform, targetTransform } from '../src/lut-transform';
import { cubeApply, type Transform } from '../src/om3convert';
import type { Look } from '../src/pack';
import { renderLook } from '../src/preview';
import { toEm1 } from '../src/targets/em1mk2';
import { decodeHaldPixels } from './look-pack-hald';
import type { PreviewAsset, PreviewData, PreviewTarget } from './look-pack-report';

const VIEW_WIDTH = 360;
const SOURCE_MISSING = 'Chưa có nguồn chuẩn';
const littleEndian = new Uint8Array(new Uint16Array([1]).buffer)[0] === 1;

async function inflate(encoded: string): Promise<ArrayBuffer> {
  const base64 = atob(encoded);
  const bytes = new Uint8Array(base64.length);
  for (let i = 0; i < bytes.length; i++) bytes[i] = base64.charCodeAt(i);
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate'));
  return new Response(stream).arrayBuffer();
}

async function assetTransform(asset: PreviewAsset, whiteEv?: number): Promise<Transform> {
  if (asset.type === 'preset') return presetTransform(asset.text);
  const buffer = await inflate(asset.data);
  if (asset.type === 'hald') {
    const cube = decodeHaldPixels(asset.image, new Uint8Array(buffer));
    return (color) => cubeApply(cube, color);
  }
  const data = new Float32Array(buffer);
  if (!littleEndian) {
    const view = new DataView(buffer);
    for (let i = 0; i < data.length; i++) data[i] = view.getFloat32(i * 4, true);
  }
  const cube = { ...asset.cube, data };
  return whiteEv === undefined ? (color) => cubeApply(cube, color) : flog2Transform(cube, whiteEv);
}

function buildTargets(assets: PreviewAsset[]) {
  const loaded = new Map<string, Promise<Transform>>();
  const load = (id: number, whiteEv?: number) => {
    const key = `${id}:${whiteEv ?? ''}`;
    const previous = loaded.get(key);
    if (previous) return previous;
    const next = assetTransform(assets[id], whiteEv);
    loaded.set(key, next);
    return next;
  };
  return async ({ source, relative }: PreviewTarget) => {
    if (!relative) return targetTransform(await load(source));
    const { ref, whiteEv } = relative;
    const [grade, base] = await Promise.all([load(source, whiteEv), load(ref, whiteEv)]);
    return targetTransform(grade, base);
  };
}

function readPhoto(url: string): Promise<ImageData> {
  const image = new Image();
  return new Promise((resolve, reject) => {
    image.onerror = () => reject(new Error('Không mở được ảnh mẫu.'));
    image.onload = () => {
      const canvas = document.createElement('canvas');
      const height = Math.round(image.height * VIEW_WIDTH / image.width);
      canvas.width = VIEW_WIDTH;
      canvas.height = height;
      const context = canvas.getContext('2d')!;
      context.drawImage(image, 0, 0, VIEW_WIDTH, height);
      resolve(context.getImageData(0, 0, VIEW_WIDTH, height));
    };
    image.src = url;
  });
}

function renderC17(photo: ImageData, look: Look): ImageData {
  const result = new ImageData(photo.width, photo.height);
  renderLook(photo, result, toEm1(look), { advice: false });
  return result;
}

function renderTarget(photo: ImageData, transform: Transform): ImageData {
  const result = new ImageData(photo.width, photo.height);
  for (let p = 0; p < photo.data.length; p += 4) {
    const [r, g, b] = transform([photo.data[p] / 255, photo.data[p + 1] / 255, photo.data[p + 2] / 255]);
    result.data[p] = r * 255;
    result.data[p + 1] = g * 255;
    result.data[p + 2] = b * 255;
    result.data[p + 3] = 255;
  }
  return result;
}

function photoButton(label: string, c17: ImageData, provia: ImageData, loadTarget: (() => Promise<ImageData>) | undefined, isProvia: boolean, relative: boolean) {
  const button = document.createElement('button');
  button.type = 'button';
  const canvas = document.createElement('canvas');
  canvas.width = c17.width;
  canvas.height = c17.height;
  canvas.setAttribute('aria-hidden', 'true');
  const context = canvas.getContext('2d')!;
  const notice = document.createElement('span');
  notice.className = 'notice';
  const frame = document.createElement('span');
  frame.className = 'frame';
  frame.append(canvas, notice);
  const caption = document.createElement('span');
  caption.className = 'caption';
  caption.setAttribute('aria-live', 'polite');
  button.append(frame, caption);

  let mode = 0;
  let target: Promise<ImageData> | undefined;
  const names = ['Look C17', relative ? 'LUT gốc so với Provia' : 'LUT gốc', 'Provia'];
  function show(image: ImageData | undefined, labelText: string, message = '') {
    if (image) context.putImageData(image, 0, 0);
    canvas.style.visibility = image ? 'visible' : 'hidden';
    notice.hidden = !message;
    notice.textContent = message;
    caption.textContent = labelText;
    button.setAttribute('aria-label', `${label} · ${labelText}. Bấm để đổi chế độ.`);
  }
  show(c17, names[0]);
  button.addEventListener('click', async () => {
    mode = (mode + 1) % names.length;
    if (mode !== 1) {
      show(mode === 0 ? c17 : provia, names[mode]);
      return;
    }
    if (!loadTarget) {
      const detail = isProvia ? 'Provia là mốc trung tính' : SOURCE_MISSING;
      show(undefined, names[1], detail);
      return;
    }
    show(undefined, names[1], 'Đang áp dụng LUT…');
    try {
      target ??= loadTarget();
      const image = await target;
      if (mode === 1) show(image, names[1]);
    } catch {
      if (mode === 1) show(undefined, names[1], 'Không mở được LUT gốc.');
    }
  });
  return button;
}

async function showComparison() {
  const data: PreviewData = JSON.parse(document.getElementById('compare-data')!.textContent!);
  const photos = await Promise.all(data.photos.map(({ url }) => readPhoto(url)));
  const provia = photos.map((photo) => renderC17(photo, data.looks[0].look));
  const loadTarget = buildTargets(data.assets);
  const rows = document.getElementById('rows')!;
  data.looks.forEach(({ look, summary, target }, i) => {
    const row = document.createElement('section');
    row.className = 'row';
    const title = document.createElement('h2');
    title.textContent = `${i + 1}. ${look.name}`;
    const details = document.createElement('p');
    details.textContent = summary;
    const meta = document.createElement('div');
    meta.append(title, details);
    const grid = document.createElement('div');
    grid.className = 'photos';
    let transform: Promise<Transform> | undefined;
    photos.forEach((photo, j) => {
      const sourceView = target ? async () => {
        transform ??= loadTarget(target);
        return renderTarget(photo, await transform);
      } : undefined;
      const c17 = i === 0 ? provia[j] : renderC17(photo, look);
      grid.append(photoButton(data.photos[j].label, c17, provia[j], sourceView, i === 0, !!target?.relative));
    });
    row.append(meta, grid);
    rows.append(row);
  });
}

void showComparison().catch((error) => {
  const status = document.getElementById('status')!;
  status.hidden = false;
  status.textContent = error instanceof Error ? error.message : String(error);
});
