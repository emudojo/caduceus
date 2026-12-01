#!/usr/bin/env python3
"""Capture paired English and Vietnamese E-M1 II screens with OM-Emu."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import subprocess


def walk(first, key, prefix, count):
    steps = list(first)
    for i in range(1, count + 1):
        if i > 1:
            steps.append(key)
        steps.append(f'shot:{prefix}-{i:02}.png')
    return steps


def info_walk(count):
    """Open and close the INFO help on each of the first menu rows."""
    steps = ['menu']
    for i in range(1, count + 1):
        steps += [f'shot:row-{i:02}.png', 'info', f'shot:info-{i:02}.png', 'info', 'down']
    return steps


# The SCP cursor order: the arrow keys follow the stock cell order on both layouts.
SCP_WALK = ['ok', 'shot:scp.png', *(step for i in range(1, 13) for step in ('right', f'shot:right-{i:02}.png')),
            'down', 'shot:down-1.png', 'down', 'shot:down-2.png']


CASES = {
    'stock-tabs': ('stock', walk(['menu'], 'down', 'tab', 6)),
    'stock-custom': ('stock', walk(['menu', *(['down'] * 4), 'right'], 'down', 'custom', 21)),
    'stock-dial': ('stock', [
        'menu', *(['down'] * 4), 'right', *(['down'] * 4), 'right', *(['down'] * 3),
        'ok', 'right', 'shot:dial-one.png', 'down', 'shot:dial-two.png',
    ]),
    'stock-format': ('stock', [
        'menu', *(['down'] * 5), 'right', 'ok', 'shot:format-dialog.png',
        'down', 'shot:format-warning.png', 'menu',
    ]),
    'stock-language': ('stock', [
        'menu', *(['down'] * 5), 'right', 'down', 'down', 'shot:language-row.png',
        'ok', 'shot:language-picker.png',
    ]),
    'stock-info': ('stock', info_walk(6)),
    'stock-scp': ('stock', SCP_WALK),
    'new-ui-info': ('new-ui', info_walk(6)),
    'new-ui-scp': ('new-ui', SCP_WALK),
    'new-ui-tabs': ('new-ui', [
        *walk(['menu'], 'right', 'forward', 8), 'right', 'shot:forward-wrap.png',
        *walk(['left'], 'left', 'backward', 8), 'left', 'shot:backward-wrap.png',
        'sub_dial:+1', 'shot:sub-dial-tab.png',
    ]),
    'new-ui-pages': ('new-ui', walk(['menu'], 'main_dial:+1', 'page', 41)),
    'new-ui-language': ('new-ui', [
        'menu', *(['right'] * 6), *(['down'] * 7), 'shot:language-row.png',
        'ok', 'shot:language-picker.png',
    ]),
    'new-ui-aspect-scp': ('new-ui', [
        'menu', 'shot:menu.png', 'down', 'down', 'down', 'ok', 'shot:aspect.png',
        'sub_dial:+1', 'shot:aspect-next.png', 'menu', 'menu', 'ok', 'shot:scp.png',
        'left', 'shot:scp-picture-mode.png',
    ]),
    'new-ui-format': ('new-ui', [
        'menu', *(['right'] * 6), 'down', 'ok', 'shot:format-dialog.png',
        'down', 'shot:format-warning.png', 'menu',
    ]),
    'new-ui-warning': ('new-ui', [
        'menu', 'down', 'ok', 'shot:reset-options.png', 'ok', 'shot:reset-scope.png',
        'ok', 'shot:reset-return.png', 'card:out', 's2', 'shot:no-card.png',
    ]),
}


def help_box(row, info):
    """True when INFO drew the help box: a near-black panel of at least 5% of the screen more than the row view."""
    from PIL import Image

    def dark(path):
        with Image.open(path) as image:
            grey = image.convert('L')
            return sum(grey.histogram()[:12]), grey.width * grey.height
    before, area = dark(row)
    after, _ = dark(info)
    return after - before > area // 20


def capture(session, out, device, case, language, image):
    _, steps = CASES[case]
    target = out / case / language
    target.mkdir(parents=True)
    args = ['node', str(session), '--model', 'E125', '--lang', 'bg' if language == 'vi' else 'en', '--device', device,
            '--osd-errors', 'report', '--out', str(target)]
    if image is not None:
        args += ['--main', str(image)]
    with (target / 'session.jsonl').open('wb') as log, (target / 'session.log').open('wb') as errors:
        result = subprocess.run([*args, *steps], cwd=session.parents[2], stdout=log, stderr=errors,
                                timeout=300, check=False)

    rows = [json.loads(line) for line in (target / 'session.jsonl').read_text(encoding='utf-8').splitlines()]
    summary = next((row for row in rows if row.get('summary')), {})
    shots = {row['token'][5:]: row['frame'] for row in rows
             if row.get('token', '').startswith('shot:') and row.get('ok')}
    ok = (result.returncode == 0 and summary.get('ok') and not summary.get('errors')
          and not summary.get('pokes') and len(shots) == sum(step.startswith('shot:') for step in steps))
    if case == 'new-ui-tabs':
        for direction in ('forward', 'backward'):
            frames = {shots.get(f'{direction}-{i:02}.png') for i in range(1, 9)}
            ok = ok and None not in frames and len(frames) == 8
    if case == 'new-ui-pages':
        frames = {shots.get(f'page-{i:02}.png') for i in range(1, 41)}
        ok = ok and None not in frames and len(frames) == 40
    # The stock menu is drawn on black, so only the New UI's grey page shows the help box this way.
    if case == 'new-ui-info' and ok:
        empty = [i for i in range(1, 7) if not help_box(target / f'row-{i:02}.png', target / f'info-{i:02}.png')]
        if empty:
            print(f'{case}/{language}: no help box at rows {empty}', flush=True)
        ok = not empty
    print(f'{case}/{language}: {len(shots)} captures, {"pass" if ok else "fail"} (session exit {result.returncode})',
          flush=True)
    return ok, shots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--emulator', required=True, type=Path, help='OM-Emu checkout')
    parser.add_argument('--images', required=True, type=Path, help='manifests/ from --emulator-images')
    parser.add_argument('--out', required=True, type=Path, help='new directory for comparisons and session logs')
    parser.add_argument('--device', choices=('tft', 'evf'), default='tft', help='display to capture')
    parser.add_argument('--case', action='append', choices=CASES, help='repeat to select cases; defaults to all')
    args = parser.parse_args()
    session = args.emulator.resolve() / 'emu/bin/session.mjs'
    images = args.images.resolve()
    out = args.out.resolve()
    variants = {
        'stock': {'en': None, 'vi': images / 'stock-vi.pkg.bin'},
        'new-ui': {'en': images / 'c17-new-ui.pkg.bin', 'vi': images / 'c17-new-ui-vi.pkg.bin'},
    }
    cases = dict.fromkeys(args.case or CASES)
    jobs = {(case, language): image for case in cases for language, image in variants[CASES[case][0]].items()}
    for path in [session, *(path for path in jobs.values() if path is not None)]:
        if not path.is_file():
            parser.error(f'file not found: {path}')
    out.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        sessions = {key: pool.submit(capture, session, out, args.device, *key, image) for key, image in jobs.items()}
        sessions = {key: future.result() for key, future in sessions.items()}

    with (out / 'captures.csv').open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['case', 'screen', 'en_png', 'vi_png', 'en_frame', 'vi_frame'])
        for case in cases:
            en, vi = (sessions[case, lang][1] for lang in ('en', 'vi'))
            for name in sorted(en.keys() | vi.keys()):
                writer.writerow([case, name, f'{case}/en/{name}' if name in en else '',
                                 f'{case}/vi/{name}' if name in vi else '', en.get(name, ''), vi.get(name, '')])
    return 0 if all(ok for ok, _ in sessions.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
