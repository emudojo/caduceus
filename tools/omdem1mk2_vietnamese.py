"""Build the optional E125 3.7 Vietnamese OSD in the Bulgarian resource slots."""

from collections import Counter
from itertools import groupby
from pathlib import Path
import json
import re
import struct

from osd_extract import decode_rle

OSD_BASE = 0x42060020
STRINGS = 0xA3C7F540
FONT = 0xA3BB7540
IMAGES = 0xA3691000  # load address of OSD record 69, the image blob stored plain
# The language picker and its menu row draw each language name as a picture, not a
# string. The picker's 34-entry table (0xA36197C4 in OM-Emu RAM, entry 27) points the
# Bulgarian slot at this descriptor: type, width, height, depth, size, stream pointer.
NAME_PICTURE = 0xA3AF6E3C
CATALOG = Path(__file__).with_name('omdem1mk2-vi.json')
ICON = re.compile(r'@A[0-9A-F]{3}@')


def u32(data, at):
    return struct.unpack_from('<I', data, at)[0]


def record(osd, index):
    address, size = struct.unpack_from('<II', osd, index * 16)
    offset = address - OSD_BASE
    if not 0 <= offset <= len(osd) - size:
        raise ValueError(f'OSD record {index} outside component')
    return offset, osd[offset:offset + size]


def string_index(bank):
    first, end = struct.unpack_from('<II', bank)
    if end - first != 3384 * 4 or not 8 < first - STRINGS < end - STRINGS < len(bank):
        raise ValueError('unexpected E125 string index')
    return first - STRINGS


def strings(bank):
    index = string_index(bank)
    for sid in range(3384):
        start = u32(bank, index + sid * 4) - STRINGS
        if not 8 <= start < index or start % 2:
            raise ValueError(f'invalid string pointer {sid}')
        end = next(i for i in range(start, index, 2) if bank[i:i + 2] == b'\0\0')
        yield bank[start:end].decode('utf-16le')


def translated_bank(english, bulgarian):
    catalog = json.loads(CATALOG.read_text(encoding='utf-8'))
    for label, translation in catalog.items():
        if Counter(ICON.findall(label)) != Counter(ICON.findall(translation)):
            raise ValueError(f'OSD icon tokens changed for {label!r}')
    source = list(strings(english))
    target = list(strings(bulgarian))
    if target[8] != 'Български' or source[14] != 'English':
        raise ValueError('unexpected language-name slots')
    # Empty language-name IDs are meaningful. Keep the slot's own name at 8.
    result = source.copy()
    result[8:42] = target[8:42]
    result[8] = 'Tiếng Việt'
    used = set()
    for sid, value in enumerate(source):
        if 8 <= sid < 42:
            continue
        # Apply the same translation to a label with a leading/trailing icon.
        prefix, label, suffix = re.fullmatch(r'((?:@A[0-9A-F]{3}@)*)(.*?)((?:@A[0-9A-F]{3}@)*)', value, re.S).groups()
        if label in catalog:
            result[sid] = prefix + catalog[label] + suffix
            used.add(label)
    if used != set(catalog):
        raise ValueError(f'unknown E125 labels: {sorted(set(catalog) - used)}')
    out = bytearray(bulgarian)
    limit = string_index(out)
    pool = bytearray()
    pointers = {}
    for sid, value in enumerate(result):
        if value not in pointers:
            pointers[value] = STRINGS + 8 + len(pool)
            pool.extend(value.encode('utf-16le') + b'\0\0')
        struct.pack_into('<I', out, limit + sid * 4, pointers[value])
    if 8 + len(pool) > limit:
        raise ValueError('Vietnamese string pool exceeds its slot')
    out[8:limit] = pool.ljust(limit - 8, b'\0')
    if list(strings(out)) != result:
        raise ValueError('string table round trip failed')
    chars = set(''.join(catalog.values()) + result[8])
    return out, sorted(c for c in chars if ord(c) > 127)


def glyph_bitmap(ch, font):
    from PIL import Image, ImageDraw
    left, top, right, bottom = font.getbbox(ch, anchor='ls')
    width = max(right, round(font.getlength(ch))) - min(0, left)
    baseline = 33
    if not (0 <= top + baseline and bottom + baseline <= 40 and 0 < width < 254):
        raise ValueError(f'{ch}: outside E125 glyph cell')
    cell = Image.new('L', (width, 40))
    ImageDraw.Draw(cell).text((-min(0, left), baseline), ch, font=font, fill=255, anchor='ls')
    pixels = bytes((p * 3 + 127) // 255 for p in cell.tobytes())
    # Mode 9 has one 2-bit grey and a six-bit run length per byte.
    stream = bytearray(struct.pack('<I', 39 | ((width - 1) << 12) | (9 << 24)))
    for y in range(40):
        for grey, run in groupby(pixels[y * width:(y + 1) * width]):
            count = sum(1 for _ in run)
            stream.append((grey << 6) | (count - 1))
    if not any(pixels) or decode_rle(stream, width, 40)[0] != pixels:
        raise ValueError(f'{ch}: invalid glyph')
    return width, stream


def vietnamese_font(english, bulgarian, chars, typeface):
    from PIL import ImageFont
    # Keep the 40-pixel cell and baseline when fitting the additional accents.
    font = ImageFont.truetype(str(typeface), 26)
    out = bytearray(english)
    # The E125 font selector uses the slot's font ID in both header records.
    for field in (0, 4):
        src = u32(bulgarian, field) - FONT
        dest = u32(english, field) - FONT
        struct.pack_into('<I', out, dest, u32(bulgarian, src))
    sizes = u32(out, u32(out, 4) - FONT + 8) - FONT
    pages = u32(out, sizes + 16) - FONT
    for ch in chars:
        high, low = divmod(ord(ch), 256)
        slot = pages + high * 4
        if not u32(out, slot):
            out.extend(bytes(-len(out) % 4))
            struct.pack_into('<I', out, slot, FONT + len(out))
            out.extend(bytes(256 * 8))
        entry = u32(out, slot) - FONT + low * 8
        if u32(out, entry + 4):
            continue
        width, bitmap = glyph_bitmap(ch, font)
        struct.pack_into('<HHI', out, entry, width, 40, FONT + len(out))
        out.extend(bitmap)
    if len(out) > len(bulgarian):
        raise ValueError(f'Vietnamese font needs {len(out)} bytes in a {len(bulgarian)}-byte slot')
    return out.ljust(len(bulgarian), b'\0')


def name_picture(osd, typeface, text='Tiếng Việt'):
    """Redraw the Bulgarian language-name picture in place; returns (offset, old, new)."""
    from PIL import Image, ImageDraw, ImageFont
    blob = record(osd, 69)[0]
    at = blob + NAME_PICTURE - IMAGES
    kind, width, height, depth, _, size, stream = struct.unpack_from('<HHHHIII', osd, at)
    start = blob + stream - IMAGES
    # Stock: a 134x32 mode-11 stream of exactly `size` bytes, two zero bytes, then this descriptor.
    if (kind, width, height, depth, size) != (14, 134, 32, 8, 1390) or start + size + 2 != at:
        raise ValueError('unexpected Bulgarian language-name picture')
    if decode_rle(osd[start:start + size], width, height)[0].strip(b'\0') == b'':
        raise ValueError('empty Bulgarian language-name picture')
    # The menu glyphs' face. The stock names have 19-pixel capitals with the baseline under
    # row 25 and 2-bit ink 22 (full), 23, 24 (faint); size 26 needs 1532 bytes, so 25 keeps
    # the four ink levels within the 1390-byte slot.
    font = ImageFont.truetype(str(typeface), 25)
    left, top, right, bottom = font.getbbox(text, anchor='ls')
    width = right - min(0, left) + 2
    if not (0 <= top + 26 and bottom + 26 <= height and width <= 254):
        raise ValueError(f'{text}: outside the language-name picture')
    cell = Image.new('L', (width, height))
    ImageDraw.Draw(cell).text((1 - min(0, left), 26), text, font=font, fill=255, anchor='ls')
    pixels = bytes((0, 24, 23, 22)[(p * 3 + 127) // 255] for p in cell.tobytes())
    # Mode 11: 12-bit tokens (8-bit index, 4-bit run - 1), five per 64-bit group.
    tokens = []
    for y in range(height):
        for index, run in groupby(pixels[y * width:(y + 1) * width]):
            count = sum(1 for _ in run)
            while count:
                step = min(count, 16)
                tokens.append((index << 4) | (step - 1))
                count -= step
    out = bytearray(struct.pack('<I', (height - 1) | ((width - 1) << 12) | (11 << 24)))
    for g in range(0, len(tokens), 5):
        out += sum(t << (12 * i) for i, t in enumerate(tokens[g:g + 5])).to_bytes(8, 'little')
    new_size = len(out)
    if new_size > size:
        raise ValueError(f'{text}: {new_size}-byte picture exceeds the {size}-byte slot')
    if decode_rle(bytes(out), width, height)[0] != pixels:
        raise ValueError(f'{text}: picture round trip failed')
    descriptor = struct.pack('<HHHHIII', kind, width, height, depth, 0, new_size, stream)
    new = bytes(out).ljust(size + 2, b'\0') + descriptor
    return start, osd[start:at + len(descriptor)], new


def vietnamese_edits(osd, typeface):
    string_offset, bg = record(osd, 1)
    font_offset, bg_font = record(osd, 35)
    localized, chars = translated_bank(record(osd, 8)[1], bg)
    font = vietnamese_font(record(osd, 42)[1], bg_font, chars, typeface)
    picture_offset, bg_name, name = name_picture(osd, typeface)
    return [dict(kind='0x101', addr=f'off:{offset:x}', expect=old.hex(), new=new.hex(), why=why)
            for offset, old, new, why in (
                (string_offset, bg, localized, 'Vietnamese UI labels with English fallback'),
                (font_offset, bg_font, font, 'Vietnamese menu glyphs in the Bulgarian font slot'),
                (picture_offset, bg_name, name, 'Vietnamese name in the language picker and its menu row'))]
