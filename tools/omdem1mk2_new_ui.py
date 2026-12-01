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
from omdem1mk2_menu_help import menu_help_edits

DB_SHA256 = '1513b2f2dad3b0911d509386a18af5dc09690ec0b6052a7d8da4b32b6f920adb'
DB_MANIFEST = b'assets\\em1iii-new-ui-patches.json'
DB_TARGET = 'em1ii-3.7'
BASE_RELEASE = 'v0.4c17'
MENU_VTABLE_COMPARES = (0x60BCBAF6, 0x60BCBB2D, 0x60BCBBAC)
DB_MENU_COMPARE = bytes.fromhex('fcc8680d2261')
E125_MENU_COMPARE = bytes.fromhex('fcc8640d2261')
DB_MENU_SUB_JMP = 0x60BC8A94
DB_SUB_JMP_BYTES = bytes.fromhex('dcff732700')
E125_SUB_JMP_BYTES = bytes.fromhex('dcf4732700')
DB_WRONG_VTABLE_SLOT = 0x61220DA8
E125_RIGHT_VTABLE_SLOT = 0x61220DA4
DB_WRONG_SLOT_OLD = bytes.fromhex('93fee3')
E125_RIGHT_SLOT_OLD = bytes.fromhex('88fee3')
DB_SLOT_HOOK = bytes.fromhex('898abc')
# DB edits used only by the Super Control Panel, kept out so the SCP stays the stock E-M1 II layout and
# cursor order: the SCP view's draw method redirected to DB's 4x6 grid (0x60bc99a0), its colour tables, and
# the SCP title and highlighted-cell text colour indices (28 -> 25 and 27 -> 31, white on the stock panel).
# Found in OM-Emu by tracing which DB edits the menu and the SCP read, then by removing edits until the SCP
# matched C17 pixel for pixel with the New UI menu screens unchanged.
# Values: SHA-256 prefix of DB's new bytes, so a different DB release is refused rather than half-applied.
DB_SCP_EDITS = {
    0x60E0E7FB: '68aa2e2ee5dff96e',
    0x60E10C7C: 'ffe679bb831c95b6',
    0x6117B214: '6ee0571e12e159cc',
    0x611ED370: 'c9fb2f00d4887b0f',
    0x611ED76C: '57c26ca1ed0cf93c',
    0x611ED7C0: 'b8368b2309d2c5fe',
    0x611ED820: '5e3f33cd14231bd4',
}
DB_UI_BLOCK = 0x60BC8800
DB_TITLE_COPY = 0x60BC988D
DB_TITLE_TABLE = 0x60BD4228
DB_PAGE_TABLE = 0x60BD4456
VI_TITLE_CODE = 0x60BEB4A0
VI_TITLE_TABLE = VI_TITLE_CODE + 0x80
DB_SECTION_END = 0x60BF1000
ACTIVE_STRING_INDEX = 0x61FBC1DC
VI_STRING_INDEX = 0xA3CAE110
VI_PAGE_TITLES = {
    'Basic Settings/Image Quality': 'Cài đặt cơ bản / Chất lượng ảnh',
    'Picture Mode/WB': 'Chế độ màu / WB',
    'ISO/Noise Reduction': 'ISO / Giảm nhiễu',
    'Exposure': 'Phơi sáng',
    'Metering': 'Đo sáng',
    'Flash': 'Đèn chớp',
    'Drive Mode': 'Kiểu chụp',
    'Image Stabilizer': 'Chống rung',
    'Computational Modes': 'Chế độ nhiếp ảnh tính toán',
    'Other Shooting Functions': 'Chức năng chụp khác',
    'Bracketing': 'Chụp bù trừ',
    'AF': 'Lấy nét tự động',
    'Movie AF': 'Lấy nét tự động khi quay',
    'AF Target Settings & Operations': 'Cài đặt và thao tác điểm AF',
    'MF': 'Lấy nét tay',
    'Sound Recording/Connection': 'Ghi âm / Kết nối',
    'File': 'Tệp',
    'Operations': 'Thao tác',
    'Displays': 'Hiển thị',
    'Operations (2)': 'Thao tác (2)',
    'Live View': 'Xem trực tiếp',
    'Information': 'Thông tin',
    'Grid/Other Displays': 'Lưới / Hiển thị khác',
    'Card/Folder/File': 'Thẻ / Thư mục / Tệp',
    'Information Record': 'Ghi thông tin',
    'Monitor/Sound/Connection': 'Màn hình / Âm thanh / Kết nối',
    'Battery/Sleep': 'Pin / Ngủ',
    'Reset/Clock/Language/Others': 'Đặt lại / Đồng hồ / Ngôn ngữ / Khác',
    'My Menu': 'Menu riêng',
}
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
    fixed_sub_jmp = False
    fixed_sub_slot = False
    for patch in target['patches']:
        if patch['block'] != 0 or target['expanded_modules']:
            raise ValueError('expected edits against the unexpanded main firmware component')
        old = base64.b64decode(patch['old'], validate=True)
        new = bytearray(base64.b64decode(patch['new'], validate=True))
        address = camera.main_base + patch['offset']
        # The E125 constructor stores 0x61220d64 as the menu object's vtable pointer.
        # A match selects the menu ID at +0x50 for arrows and dials, and vtable+0x40
        # is 0x61220da4 (0x60e3fe88) rather than 0x61220da8 (0x60e3fe93).
        for compare in MENU_VTABLE_COMPARES:
            offset = compare - address
            if not 0 <= offset < len(new):
                continue
            end = offset + len(DB_MENU_COMPARE)
            if compare not in remaining_compares or new[offset:end] != DB_MENU_COMPARE:
                raise ValueError(f'unexpected New UI menu vtable comparison at {compare:#x}')
            new[offset:end] = E125_MENU_COMPARE
            remaining_compares.remove(compare)
        jmp_offset = DB_MENU_SUB_JMP - address
        if 0 <= jmp_offset < len(new):
            jmp_end = jmp_offset + len(DB_SUB_JMP_BYTES)
            if fixed_sub_jmp or new[jmp_offset:jmp_end] != DB_SUB_JMP_BYTES:
                raise ValueError(f'unexpected New UI submenu return jump at {DB_MENU_SUB_JMP:#x}')
            new[jmp_offset:jmp_end] = E125_SUB_JMP_BYTES
            fixed_sub_jmp = True
        if address == DB_WRONG_VTABLE_SLOT:
            if fixed_sub_slot or old != DB_WRONG_SLOT_OLD or bytes(new) != DB_SLOT_HOOK:
                raise ValueError(f'unexpected New UI vtable hook at {address:#x}')
            address = E125_RIGHT_VTABLE_SLOT
            old = E125_RIGHT_SLOT_OLD
            fixed_sub_slot = True
        edits.append(dict(kind='0x100', addr=hex(address), expect=old.hex(), new=new.hex(),
                          why='db firmware v0.4.7 New UI for E-M1 II'))
        written += len(new)
    if remaining_compares or not fixed_sub_jmp or not fixed_sub_slot:
        raise ValueError('db firmware manifest is missing a New UI menu vtable fixup')
    if len(edits) != target['patch_count'] or written != target['changed_bytes']:
        raise ValueError('db firmware New UI edit counts do not match the manifest')
    return edits


def without_db_scp(edits):
    """Drop DB's Super Control Panel edits, checking each one is the expected DB change."""
    kept = []
    found = set()
    for edit in edits:
        address = int(edit['addr'], 16)
        if address not in DB_SCP_EDITS:
            kept.append(edit)
            continue
        if hashlib.sha256(bytes.fromhex(edit['new'])).hexdigest()[:16] != DB_SCP_EDITS[address]:
            raise ValueError(f'unexpected New UI SCP edit at {address:#x}')
        found.add(address)
    if found != DB_SCP_EDITS.keys():
        raise ValueError('db firmware manifest is missing a New UI SCP edit')
    return kept


def title_jump(address, target):
    return b'\xdc' + struct.pack('<i', target - address)


def vietnamese_title_edits(edits, main, camera):
    db = next(edit for edit in edits if edit['addr'] == hex(DB_UI_BLOCK))
    block = bytearray.fromhex(db['new'])
    copy_offset = DB_TITLE_COPY - DB_UI_BLOCK
    original_copy = bytes.fromhex('005c18f160fc442842bd60f1e0f1703f2328f17cf87406a500c80740a02cc9e3')
    if block[copy_offset:copy_offset + len(original_copy)] != original_copy:
        raise ValueError('unexpected New UI title copy loop')

    table = block[DB_TITLE_TABLE - DB_UI_BLOCK:DB_PAGE_TABLE - DB_UI_BLOCK]
    page_table = DB_PAGE_TABLE - DB_UI_BLOCK
    titles = {}
    for page in range(40):
        offset = struct.unpack_from('<H', block, page_table + 20 * page + 18)[0]
        if offset >= len(table) or (offset and table[offset - 1] != 0):
            raise ValueError(f'invalid New UI title offset for page {page + 1}')
        titles[offset] = bytes(table[offset:table.index(0, offset)]).decode('ascii')
    if len(titles) != 40 or set(titles.values()) != VI_PAGE_TITLES.keys():
        raise ValueError('New UI page titles do not match the Vietnamese catalog')

    # The DB copy loop already has the page title's byte offset at sp+24. Use it
    # to index pointers to UTF-16 strings while the Vietnamese string bank is active.
    pointers = bytearray(4 * len(table))
    strings = bytearray()
    addresses = {}
    for offset, english in titles.items():
        if english not in addresses:
            encoded = VI_PAGE_TITLES[english].encode('utf-16le')
            if len(encoded) > 44 * 2:
                raise ValueError(f'Vietnamese New UI title is too long: {english}')
            addresses[english] = VI_TITLE_TABLE + len(pointers) + len(strings)
            strings.extend(encoded + b'\0\0')
        struct.pack_into('<I', pointers, 4 * offset, addresses[english])

    # Look up the active OSD string index, which is updated by the stock language
    # loader. Replay DB's ASCII copy for every other language.
    prefix = struct.pack('<2sI2sI', b'\xfc\xa5', ACTIVE_STRING_INDEX, b'\xfc\xc9', VI_STRING_INDEX)
    vi_copy = bytes.fromhex('5c18f170f170fc20') + struct.pack('<I', VI_TITLE_TABLE)
    vi_copy += bytes.fromhex('4318005c18f160f160f064')
    # Load UTF-16 at source+2*index, then use DB's store, NUL test and 44-unit limit.
    vi_copy += original_copy[11:-1] + b'\xe5'
    resume = DB_TITLE_COPY + len(original_copy)
    vi_copy += title_jump(VI_TITLE_CODE + len(prefix) + 2 + len(vi_copy), resume)
    code = prefix + bytes((0xc9, len(vi_copy) + 2)) + vi_copy + original_copy
    code += title_jump(VI_TITLE_CODE + len(code), resume)
    if len(code) > VI_TITLE_TABLE - VI_TITLE_CODE:
        raise ValueError('Vietnamese title code overlaps its table')
    payload = code.ljust(VI_TITLE_TABLE - VI_TITLE_CODE, b'\xff') + pointers + strings
    offset = VI_TITLE_CODE - camera.main_base
    old = main[offset:offset + len(payload)]
    if (DB_UI_BLOCK + len(block) > VI_TITLE_CODE or VI_TITLE_CODE + len(payload) > DB_SECTION_END
            or old != b'\xff' * len(payload)):
        raise ValueError('Vietnamese title code does not fit the loaded New UI section')

    block[copy_offset:copy_offset + 5] = title_jump(DB_TITLE_COPY, VI_TITLE_CODE)
    localized_db = {**db, 'new': block.hex()}
    title_edit = dict(kind='0x100', addr=hex(VI_TITLE_CODE), expect=old.hex(), new=payload.hex(),
                      why='Draw Vietnamese New UI titles for the active Vietnamese OSD bank')
    return [*(localized_db if edit is db else edit for edit in edits), title_edit]


def build_manifests(db_release, stock_bytes, vietnamese=False, vietnamese_titles=True, emulator_images=False):
    """Return the manifests by name and the one to install, built from a local db firmware release."""
    c17, _, _, camera = caduceus.load_release(BASE_RELEASE, 'em1mk2')
    if caduceus.sha(stock_bytes) != camera.stock_sha:
        raise ValueError('stock firmware SHA-256 does not match C17 and db firmware')
    db_edits = new_ui_edits(read_db_target(db_release), camera)
    components = {caduceus.kind(head): data for _, head, data, _ in caduceus.parse(stock_bytes)}
    # DB's pages mix items from every stock menu; without this INFO finds help only for the hosting page.
    edits = [*without_db_scp(db_edits), *menu_help_edits(components[0x100], camera)]

    db = {**c17, 'version': 'dbv0.4.7-em1ii-new-ui', 'edits': db_edits}
    combined = {**c17, 'version': 'v0.4c17-dbv0.4.7-new-ui', 'edits': [*c17['edits'], *edits]}
    manifests = {'db-new-ui.edits.json': db, 'c17-new-ui.edits.json': combined}
    candidate = combined
    if vietnamese:
        from omdem1mk2_vietnamese import vietnamese_edits
        extra = VI_PAGE_TITLES.values() if vietnamese_titles else ()
        localized = vietnamese_edits(components[0x101], extra)
        ui_edits = vietnamese_title_edits(edits, components[0x100], camera) if vietnamese_titles else edits
        candidate = {**combined, 'version': combined['version'] + '-vi',
                     'edits': [*c17['edits'], *ui_edits, *localized]}
        manifests['c17-new-ui-vi.edits.json'] = candidate
        if emulator_images:
            manifests['stock-vi.edits.json'] = {**c17, 'version': 'stock-em1ii-3.7-vi', 'edits': localized}
    return manifests, candidate, camera


def prepare(db_release, stock, output, vietnamese=False, emulator_images=False, vietnamese_titles=True):
    if output.exists():
        raise ValueError(f'{output} already exists; choose a new output directory')
    camera = caduceus.load_release(BASE_RELEASE, 'em1mk2')[3]
    stock = stock or caduceus.find_stock(camera)
    if stock is None:
        raise ValueError(f'{camera.stock_name} not found; pass --stock with the C17 stock file')
    stock_bytes = stock.read_bytes()
    manifests, candidate, camera = build_manifests(db_release, stock_bytes, vietnamese, vietnamese_titles,
                                                   emulator_images)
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
    db, combined = manifests['db-new-ui.edits.json'], manifests['c17-new-ui.edits.json']
    print(f'{published}: {len(db["edits"])} New UI edits, {len(combined["edits"])} combined edits')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('db_release', type=Path, help='db.firmware.0.4.7.exe from the db firmware release')
    parser.add_argument('--stock', type=Path, help='path to the original E-M1 II firmware 3.7')
    parser.add_argument('--vietnamese', action='store_true',
                        help='also prepare the Vietnamese variant, drawn from the stock font glyphs (requires Pillow)')
    parser.add_argument('--no-vietnamese-titles', action='store_false', dest='vietnamese_titles',
                        help='keep DB New UI horizontal page titles in main untouched (OSD-only Vietnamese)')
    parser.add_argument('--emulator-images', action='store_true',
                        help='write verified .pkg.bin images for use with OM-Emu')
    parser.add_argument('--out', type=Path, default=caduceus.APP_ROOT / 'out/em1ii-c17-new-ui',
                        help='new directory for the emulator manifests')
    args = parser.parse_args()
    try:
        prepare(args.db_release, args.stock, args.out, args.vietnamese, args.emulator_images,
                args.vietnamese_titles)
    except (OSError, ValueError, caduceus.Refuse) as exc:
        parser.exit(1, f'{exc}\n')


if __name__ == '__main__':
    main()
