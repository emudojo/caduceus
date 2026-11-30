#!/usr/bin/env python3
"""Prepare E-M1 II 3.7 New UI and C17 + New UI manifests for offline validation."""

import argparse
import base64
import hashlib
import json
import struct
import sys
import tempfile
import zlib
from pathlib import Path

if not getattr(sys, 'frozen', False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import caduceus

DB_SHA256 = '1513b2f2dad3b0911d509386a18af5dc09690ec0b6052a7d8da4b32b6f920adb'
DB_MANIFEST = b'assets\\em1iii-new-ui-patches.json'
DB_TARGET = 'em1ii-3.7'
BASE_RELEASE = 'v0.4c17'
MENU_VTABLE_COMPARES = (0x60BCBAF6, 0x60BCBB2D, 0x60BCBBAC)
DB_MENU_COMPARE = bytes.fromhex('fcc8680d2261')
E125_MENU_COMPARE = bytes.fromhex('fcc8640d2261')
ARCHIVE_COOKIE = struct.Struct('!8sIIII64s')
ARCHIVE_ENTRY = struct.Struct('!iIIIBc')


def read_db_target(path):
    """Read the data entry from the hash-pinned Windows release archive."""
    archive = path.read_bytes()
    if hashlib.sha256(archive).hexdigest() != DB_SHA256:
        raise ValueError('expected the published db firmware v0.4.7 Windows asset')

    cookie = archive.rfind(b'MEI\x0c\x0b\x0a\x0b\x0e')
    _, length, toc_offset, toc_length, _, _ = ARCHIVE_COOKIE.unpack_from(archive, cookie)
    start = cookie + ARCHIVE_COOKIE.size - length
    cursor = start + toc_offset
    end = cursor + toc_length
    while cursor < end:
        entry_size, offset, size, expanded_size, compressed, _ = ARCHIVE_ENTRY.unpack_from(archive, cursor)
        next_entry = cursor + entry_size
        name = archive[cursor + ARCHIVE_ENTRY.size:next_entry].rstrip(b'\0')
        if name == DB_MANIFEST:
            payload = archive[start + offset:start + offset + size]
            raw = zlib.decompress(payload) if compressed else payload
            if len(raw) != expanded_size:
                raise ValueError('db firmware New UI manifest has the wrong size')
            return json.loads(raw)['targets'][DB_TARGET]
        cursor = next_entry
    raise ValueError('db firmware archive is missing the New UI manifest')


def new_ui_edits(target, camera):
    if target['firmware'] != camera.stock_name or target['source_sha256'] != camera.stock_sha:
        raise ValueError('db firmware and C17 require different stock firmware')

    edits = []
    written = 0
    remaining_compares = set(MENU_VTABLE_COMPARES)
    for patch in target['patches']:
        if patch['block'] != 0 or target['expanded_modules']:
            raise ValueError('expected edits against the unexpanded main firmware component')
        old = base64.b64decode(patch['old'], validate=True)
        new = bytearray(base64.b64decode(patch['new'], validate=True))
        address = camera.main_base + patch['offset']
        # The E125 constructor stores 0x61220d64 as the menu object's vtable pointer.
        # A match selects the menu ID at +0x50 for arrows and dials.
        for compare in MENU_VTABLE_COMPARES:
            offset = compare - address
            if not 0 <= offset < len(new):
                continue
            end = offset + len(DB_MENU_COMPARE)
            if compare not in remaining_compares or new[offset:end] != DB_MENU_COMPARE:
                raise ValueError(f'unexpected New UI menu vtable comparison at {compare:#x}')
            new[offset:end] = E125_MENU_COMPARE
            remaining_compares.remove(compare)
        edits.append(dict(kind='0x100', addr=hex(address), expect=old.hex(), new=new.hex(),
                          why='db firmware v0.4.7 New UI for E-M1 II'))
        written += len(new)
    if remaining_compares:
        raise ValueError('db firmware manifest is missing a New UI menu vtable comparison')
    if len(edits) != target['patch_count'] or written != target['changed_bytes']:
        raise ValueError('db firmware New UI edit counts do not match the manifest')
    return edits


def prepare(db_release, stock, output, vietnamese_font=None, emulator_images=False):
    c17, _, _, camera = caduceus.load_release(BASE_RELEASE, 'em1mk2')
    if output.exists():
        raise ValueError(f'{output} already exists; choose a new output directory')
    target = read_db_target(db_release)
    edits = new_ui_edits(target, camera)
    stock = stock or caduceus.find_stock(camera)
    if stock is None:
        raise ValueError(f'{camera.stock_name} not found; pass --stock with the C17 stock file')
    stock_bytes = stock.read_bytes()
    if caduceus.sha(stock_bytes) != camera.stock_sha:
        raise ValueError('stock firmware SHA-256 does not match C17 and db firmware')

    db = {**c17, 'version': 'dbv0.4.7-em1ii-new-ui', 'edits': edits}
    combined = {**c17, 'version': 'v0.4c17-dbv0.4.7-new-ui', 'edits': [*c17['edits'], *edits]}
    manifests = {'db-new-ui.edits.json': db, 'c17-new-ui.edits.json': combined}
    candidate = combined
    if vietnamese_font is not None:
        from omdem1mk2_vietnamese import vietnamese_edits
        osd = next(data for _, head, data, _ in caduceus.parse(stock_bytes) if caduceus.kind(head) == 0x101)
        localized = vietnamese_edits(osd, vietnamese_font)
        candidate = {**combined, 'version': combined['version'] + '-vi',
                     'edits': [*combined['edits'], *localized]}
        manifests['c17-new-ui-vi.edits.json'] = candidate
        if emulator_images:
            manifests['stock-vi.edits.json'] = {**c17, 'version': 'stock-em1ii-3.7-vi', 'edits': localized}
    # Reuse the package builder's stock-byte, overlap, checksum and round-trip checks.
    patched, _ = caduceus.apply_edits(candidate, stock_bytes, camera)

    published = output / 'manifests'
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.em1ii-new-ui-', dir=output.parent) as temporary:
        staged = Path(temporary) / 'manifests'
        staged.mkdir()
        for name, manifest in manifests.items():
            (staged / name).write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        if emulator_images:
            for name, manifest in manifests.items():
                image = patched if manifest is candidate else caduceus.apply_edits(manifest, stock_bytes, camera)[0]
                (staged / name.replace('.edits.json', '.pkg.bin')).write_bytes(image)
        output.mkdir()
        try:
            staged.rename(published)
        except BaseException:
            if not published.exists():
                output.rmdir()
            raise
    print(f'{published}: {len(edits)} New UI edits, {len(combined["edits"])} combined edits')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('db_release', type=Path, help='db.firmware.0.4.7.exe from the db firmware release')
    parser.add_argument('--stock', type=Path, help='path to the original E-M1 II firmware 3.7')
    parser.add_argument('--vietnamese-font', type=Path, metavar='TTF',
                        help='also prepare the Vietnamese test variant using DejaVuSansCondensed.ttf (requires Pillow)')
    parser.add_argument('--emulator-images', action='store_true',
                        help='write verified .pkg.bin images for use with OM-Emu')
    parser.add_argument('--out', type=Path, default=caduceus.APP_ROOT / 'out/em1ii-c17-new-ui',
                        help='new directory for the emulator manifests')
    args = parser.parse_args()
    try:
        prepare(args.db_release, args.stock, args.out, args.vietnamese_font, args.emulator_images)
    except (OSError, ValueError, caduceus.Refuse) as exc:
        parser.exit(1, f'{exc}\n')


if __name__ == '__main__':
    main()
