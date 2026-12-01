import type { fitEm1Look } from '../src/lutfit';
import type { Cube } from '../src/om3convert';
import { SECTORS, type Look } from '../src/pack';
import type { HaldImage } from './look-pack-hald';
import type { Slot } from './look-pack-manifest';

export type PreviewAsset =
  | { type: 'cube'; cube: Omit<Cube, 'data'>; data: string }
  | { type: 'hald'; image: HaldImage; data: string }
  | { type: 'preset'; text: string };

export interface PreviewTarget {
  source: number;
  relative?: { ref: number; whiteEv: number };
}

export interface PreviewData {
  assets: PreviewAsset[];
  looks: { look: Look; summary: string; target?: PreviewTarget }[];
  photos: { label: string; url: string }[];
}

export type PackSlot = { entry: Slot; look: Look } & (
  | { mode: 'neutral' }
  | { mode: 'fallback'; missing: string[] }
  | { mode: 'fitted'; fit: ReturnType<typeof fitEm1Look>; target: PreviewTarget }
);

export function slotSummary(row: PackSlot): string {
  if (row.mode === 'neutral') return 'Mốc Provia trung tính';
  if (row.mode === 'fitted') return `${row.entry.kind} · ΔE ${row.fit.after.mean.toFixed(2)} · ${row.fit.grade}`;
  return row.entry.fallback === 'neutral'
    ? 'Chưa có nguồn chuẩn · tạm dùng Provia trung tính'
    : `Chưa có nguồn chuẩn · look thư viện ${row.entry.fallback}`;
}

const tableText = (s: string) => s.replace(/[\\|*_\[\]`<>]/g, '\\$&');
const signed = (n: number) => n > 0 ? `+${n}` : `${n}`;
const signedDecimal = (n: number) => `${n >= 0 ? '+' : ''}${n.toFixed(2)}`;
const pair = (before: number, after: number) => `${before.toFixed(2)} → ${after.toFixed(2)}`;

export function packReport(rows: PackSlot[], size: number, sha256: string, smoothness = 0): string {
  const md = [
    '# Bộ look E-M1 II (C17)', '',
    `${rows.length} slot · LOOKS.BIN ${size} byte · SHA-256 \`${sha256}\``, '',
    'ΔE là CIEDE2000 so với đích nguồn trước khi bù ấm. Giá trị trước dùng Provia trung tính và giá trị sau dùng look C17 đã fit. Báo cáo ΔE tính cả màu của mẫu xám. Khi fit, mẫu xám chỉ tính độ sáng và mẫu ấm được tăng trọng số để bù phần ám xám.', '',
    '| # | Look | Chế độ | File và nguồn | ΔE trung bình trước → sau | P95 trước → sau | Kết quả |',
    '|---|---|---|---|---|---|---|',
  ];
  rows.forEach((row, i) => {
    const { entry } = row;
    const sources = [entry.kind, entry.file, entry.ref && `ref ${entry.ref}`, entry.source].filter(Boolean).join(' · ');
    const source = sources ? tableText(sources) : '—';
    const cell = `| ${i + 1} | ${tableText(entry.name)} |`;
    if (row.mode === 'fitted') {
      const { before, after, grade } = row.fit;
      md.push(`${cell} ${row.target.relative ? 'Tương đối' : 'Tuyệt đối'} | ${source} | ${pair(before.mean, after.mean)} | ${pair(before.p95, after.p95)} | ${grade} |`);
    } else if (row.mode === 'fallback') {
      const missing = row.missing.length ? ` · thiếu ${row.missing.join(', ')}` : '';
      md.push(`${cell} Fallback | ${source} | — | — | ${tableText(slotSummary(row) + missing)} |`);
    } else {
      md.push(`${cell} Mốc trung tính | — | — | — | Provia · tham số đều bằng 0 |`);
    }
  });

  if (smoothness) {
    md.push('', `Trọng số làm mượt ${smoothness} áp vào trung bình bình phương chênh lệch giữa các vùng kề trên vòng Sat, Hue và Light.`);
  }

  md.push('', '## Sai số theo nhóm và bù ấm', '',
    'Các cặp ΔE bên dưới ghi sai số trung bình trước → sau. WB A–B và G–M là số bước ước tính từ ám xám bị bỏ trong fit.', '',
    '| # | Look | Xám | Da | Trời | Lá | Vòng hue | Δa* | Δb* | WB A–B | WB G–M | warmK | whiteEv |',
    '|---|---|---|---|---|---|---|---|---|---|---|---|---|');
  rows.forEach((row, i) => {
    if (row.mode !== 'fitted') return;
    const { before, after, neutral } = row.fit;
    const groups = (['gray', 'skin', 'sky', 'foliage', 'hue'] as const)
      .map((key) => pair(before.groups[key], after.groups[key]));
    md.push(`| ${i + 1} | ${tableText(row.entry.name)} | ${groups.join(' | ')} | ${neutral.a.toFixed(2)} | ${neutral.b.toFixed(2)} | ${signedDecimal(neutral.wb.a_b)} | ${signedDecimal(neutral.wb.g_m)} | ${row.entry.warmK} | ${row.target.relative?.whiteEv ?? '—'} |`);
  });

  md.push('', '## Tham số trên thẻ', '',
    `| # | Look | Tham số | ${SECTORS.join(' | ')} |`, `|---|---|---|${SECTORS.map(() => '---|').join('')}`);
  rows.forEach(({ look }, i) => {
    for (const key of ['sat', 'hue', 'light'] as const) {
      md.push(`| ${i + 1} | ${tableText(look.name)} | ${key} | ${look[key].map(signed).join(' | ')} |`);
    }
  });
  md.push('', '| # | Look | Highlights | Midtones | Shadows |', '|---|---|---|---|---|');
  rows.forEach(({ look }, i) => {
    const { highlights, midtones, shadows } = look.tone;
    md.push(`| ${i + 1} | ${tableText(look.name)} | ${signed(highlights)} | ${signed(midtones)} | ${signed(shadows)} |`);
  });
  return md.join('\n') + '\n';
}
