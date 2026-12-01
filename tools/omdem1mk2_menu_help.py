"""Let the New UI menu show the stock INFO help of every item, whichever stock menu the item comes from.

The stock E125 3.7 help lookup (0x60e7b044) finds the help of the highlighted item only in the help table
of the stock menu page the menu screen is built on. DB's New UI mixes items from every stock menu on
pages that stay on that stock page, so INFO shows no help for most items (the menu is cleared and the box
is not drawn). This hook keeps the stock page search and, when it misses, searches one table of every
help record the stock firmware has: the level-1 menu pages and the Custom Menu submenu groups.
"""

import struct

LOOKUP_HOOK = 0x60E7B0C9        # after the item key is in d0 and the current page entry in a2
LOOKUP_HOOK_OLD = bytes.fromhex('f17bf06b040ca6c344')  # add a2,a3; movhu (a3),d2; clr d1; clr d3; cmp; ble
LOOKUP_FOUND = 0x60E7B0EC       # stock code after the help record pointer is stored at (28,sp)
LOOKUP_MISS = 0x60E7B114        # stock epilogue
HELP_HEADER = 0x6124EEA4        # u16 page count at +2, 28-byte page entries at +16
CUSTOM_GROUPS = 0x61233008      # 20-byte Custom Menu groups, 36-byte items with the help record at +16
CUSTOM_GROUP_COUNT = 24
CAVE = 0x60BED000               # free, loaded part of DB's New UI section (ends 0x60BF1000)
CAVE_END = 0x60BF1000
STRING_COUNT = 3384

# Assembled with mn10300-elf-as (am33_2) at CAVE; the two jumps are added below, pc-relative.
#   cmp 0,a2; beq fallback; movhu (2,a2),d2; mov (8,a2),a0; cmp 0,a0; beq fallback
#   ploop: cmp 0,d2; beq fallback; mov (a0),d1; cmp d1,d0; beq found; add 12,a0; add -1,d2; bra ploop
#   fallback: mov TABLE,a0; mov COUNT,d2
#   floop: cmp 0,d2; beq miss; mov (a0),d1; cmp d1,d0; beq ffound; add 8,a0; add -1,d2; bra floop
#   ffound: mov (4,a0),a0; bra store
#   found: add 4,a0
#   store: mov a0,(28,sp); jmp LOOKUP_FOUND
#   miss: jmp LOOKUP_MISS
CODE = bytes.fromhex(
    'ba00c81a' 'f86a02' 'f82208' 'b000' 'c810'
    'aa00' 'c80c' '74' 'a4' 'c827' '200c' '2aff' 'caf4'
    'fcdc00000000' 'fcce00000000'
    'aa00' 'c81a' '74' 'a4' 'c808' '2008' '2aff' 'caf4'
    'f82004' 'ca04'
    '2004'
    '431c')
TABLE_IMM, COUNT_IMM = 0x1E, 0x24
STORE_JUMP = len(CODE)            # 0x3f
MISS_JUMP = STORE_JUMP + 5        # 0x44
TABLE = CAVE + 0x4C


def jump(address, target):
    return b'\xdc' + struct.pack('<i', target - address)


def help_records(main, base):
    """Return {item key: help record address}, the stock page tables first, then the Custom Menu groups."""
    u16 = lambda a: struct.unpack_from('<H', main, a - base)[0]
    u32 = lambda a: struct.unpack_from('<I', main, a - base)[0]
    records = {}

    def add(key, record):
        cmd, string = u16(record), u16(record + 2)
        if cmd != 4 or not 0 < string < STRING_COUNT:
            raise ValueError(f'unexpected help record at {record:#x}')
        records.setdefault(key, record)

    pages = u32(HELP_HEADER + 16)
    for page in range(u16(HELP_HEADER + 2)):
        entry = pages + 28 * page
        if u16(entry) != page:
            raise ValueError(f'unexpected stock menu page entry at {entry:#x}')
        table = u32(entry + 8)
        for i in range(u16(entry + 2) if table else 0):
            add(u32(table + 12 * i), table + 12 * i + 4)
    for group in range(CUSTOM_GROUP_COUNT):
        entry = CUSTOM_GROUPS + 20 * group
        items = u32(entry + 12)
        for i in range(u16(entry + 2)):
            add(u16(items + 36 * i), items + 36 * i + 16)
    return records


def menu_help_edits(main, camera):
    """Hook the stock help lookup so a miss on the current page falls back to every stock help record."""
    base = camera.main_base
    hook = LOOKUP_HOOK - base
    if main[hook:hook + len(LOOKUP_HOOK_OLD)] != LOOKUP_HOOK_OLD:
        raise ValueError('unexpected stock menu help lookup')
    records = help_records(main, base)
    table = b''.join(struct.pack('<II', key, record) for key, record in records.items())

    code = bytearray(CODE)
    struct.pack_into('<I', code, TABLE_IMM, TABLE)
    struct.pack_into('<I', code, COUNT_IMM, len(records))
    code += jump(CAVE + STORE_JUMP, LOOKUP_FOUND) + jump(CAVE + MISS_JUMP, LOOKUP_MISS)
    payload = bytes(code.ljust(TABLE - CAVE, b'\xff')) + table
    start = CAVE - base
    old = main[start:start + len(payload)]
    if CAVE + len(payload) > CAVE_END or old != b'\xff' * len(payload):
        raise ValueError('menu help fallback does not fit the loaded New UI section')

    patch = jump(LOOKUP_HOOK, CAVE).ljust(len(LOOKUP_HOOK_OLD), b'\xcb')  # 0xcb: nop
    why = 'Show stock INFO help for New UI items from every stock menu'
    return [dict(kind='0x100', addr=hex(LOOKUP_HOOK), expect=LOOKUP_HOOK_OLD.hex(), new=patch.hex(), why=why),
            dict(kind='0x100', addr=hex(CAVE), expect=old.hex(), new=payload.hex(), why=why)]
