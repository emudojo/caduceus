"""Build the optional E125 3.7 Vietnamese OSD in the Bulgarian resource slots."""

from collections import Counter
from itertools import groupby
from pathlib import Path
import json
import re
import struct
import unicodedata

from osd_extract import decode_rle

OSD_BASE = 0x42060020
STRINGS = 0xA3C7F540
FONT = 0xA3BB7540
IMAGES = 0xA3691000  # load address of OSD record 69, the image blob stored plain
SYMBOLS = 0xA2C91000  # load address of OSD record 0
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


def translated_bank(english, bulgarian, extra_labels=()):
    catalog = json.loads(CATALOG.read_text(encoding='utf-8'))
    for label, translation in catalog.items():
        # A0CC includes the English word Mode. A0A8 draws the AF target icon alone.
        icons = ICON.findall(label.replace('@A0CC@', '@A0A8@') if label == '@A0CC@Settings' else label)
        if Counter(icons) != Counter(ICON.findall(translation)):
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
        # A full label can specify its own spacing. Otherwise reuse the text translation with its icons.
        prefix, label, suffix = '', value, ''
        if label not in catalog:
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
    chars = set(''.join(catalog.values()) + result[8] + ''.join(extra_labels))
    return out, sorted(c for c in chars if ord(c) > 127)


CELL = 40         # glyph cell height of the E125 menu font; the baseline is under row 32
CAP_RISE = 6      # stock capital accents (Á, Â) sit six rows above the lowercase ones (á, â)
FOOTER_RISE = 2   # the picker footers draw font glyphs two rows higher than the menu cell
SPACING = 2       # pixels the firmware leaves between glyphs (matches the stock Bulgarian footer)
# Accents taken from the stock fonts, by the letter that carries them in some E125 language.
STOCK_MARKS = {'̀': 'àÀ', '́': 'áÁ', '̂': 'âÂ', '̃': 'ãÃ', '̆': 'ăĂ'}
# Marks no E125 language uses, drawn in the stock stroke: '.', '+' and '#' are the font's three inks.
HOOK = (' .++.', '.#++#+', '    ##', '  .##.', '  ##.')  # hỏi, on the rows of the lowercase acute
HORN = ('   .##', '   +##', '  .##+', '.+##+.')         # móc, its last row on the letter's top row
BAR = ('+++++++', '#######', '+++++++')                 # the bar of Đ, across the stem of D


def font_pages(font):
    """Offset of the 40-pixel size's 256-entry page table in a font record."""
    sizes = u32(font, u32(font, 4) - FONT + 8) - FONT
    return u32(font, sizes + 16) - FONT


def stock_glyphs(osd):
    """Every glyph in the E125 language fonts (records 35-68) as {char: (width, ink by (x, y))}."""
    found = {}
    for index in range(35, 69):
        font = record(osd, index)[1]
        pages = font_pages(font)
        for high in range(256):
            page = u32(font, pages + high * 4)
            for low in range(256 if page else 0):
                width, height, pointer = struct.unpack_from('<HHI', font, page - FONT + low * 8)
                if not pointer:
                    continue
                if height != CELL:
                    raise ValueError(f'font {index}: unexpected {height}-pixel glyph')
                pixels = decode_rle(font[pointer - FONT:], width, CELL, exact_extent=False)[0]
                ink = {(i % width, i // width): v for i, v in enumerate(pixels) if v}
                # The languages share their common glyphs; a difference means a different font layout.
                if found.setdefault(chr(high * 256 + low), (width, ink)) != (width, ink):
                    raise ValueError(f'font {index}: {chr(high * 256 + low)!r} differs between languages')
    return found


def drawn(rows):
    return {(x, y): '.+#'.index(c) + 1 for y, row in enumerate(rows) for x, c in enumerate(row) if c != ' '}


def span(ink):
    xs = [x for x, _ in ink]
    ys = [y for _, y in ink]
    return min(xs), max(xs), min(ys), max(ys)


def moved(ink, dx, dy):
    return {(x + dx, y + dy): v for (x, y), v in ink.items()}


def centre(ink):
    left, right, _, _ = span(ink)
    return (left + right) // 2


def stock_mark(glyphs, mark, base):
    """A stock accent as ink centred on x = 0, at its height over a letter like `base`."""
    capital = base.isupper()
    donors = [c for c in (unicodedata.normalize('NFC', base + mark), *STOCK_MARKS[mark][::-1 if capital else 1])
              if c in glyphs]
    donor = donors[0]
    letter = unicodedata.normalize('NFD', donor)[0]
    width, ink = glyphs[donor]
    body = glyphs[letter][1]
    top = span(body)[2]
    # The accented glyph may be wider than its letter (í, î): find where the letter sits in it.
    # A few donors retouch a pixel or two of the letter (Hungarian Ó), so take the best match.
    lower = {p: v for p, v in ink.items() if p[1] >= top}
    shift = max(range(width - glyphs[letter][0] + 1),
                key=lambda dx: len(moved(body, dx, 0).items() & lower.items()))
    if 10 * len(moved(body, shift, 0).items() & lower.items()) < 9 * len(body):
        raise ValueError(f'{donor}: letter not found under the stock accent')
    rise = 0 if capital == letter.isupper() else -CAP_RISE if capital else CAP_RISE
    return moved({p: v for p, v in ink.items() if p[1] < top}, -shift - centre(body), rise)


def compose(glyphs, ch):
    """Build a Vietnamese letter from stock letters and accents; returns (width, ink by (x, y))."""
    if ch in glyphs:
        return glyphs[ch]
    letter, *marks = unicodedata.normalize('NFD', ch)
    above = [m for m in marks if m in STOCK_MARKS or m == '̉']
    if letter == 'i' and above:
        letter = 'ı'  # Vietnamese drops the dot under an accent, as the stock í does
    width, ink = glyphs[letter]
    ink = dict(ink)
    middle = centre(ink)
    rise = CAP_RISE if letter.isupper() else 0
    if '̛' in marks:
        # The horn grows from the top of the right stroke.
        top = span(ink)[2]
        right = max(x for x, y in ink if y <= top + 1)
        ink.update(moved(drawn(HORN), right - 1, top - len(HORN) + 1))
    first = None
    for mark in above:
        accent = drawn(HOOK) if mark == '̉' else stock_mark(glyphs, mark, letter)
        if mark == '̉':
            accent = moved(accent, -centre(accent), 9 - rise)
        accent = moved(accent, middle, 0)
        if first is not None:
            left, right, top, bottom = span(first)
            a_left, a_right, a_top, a_bottom = span(accent)
            if first_mark == '̂' and mark != '̃':
                # Vietnamese puts the tone beside the circumflex, at its upper right; under a
                # capital's circumflex there is room only to its side, from the top row.
                accent = moved(accent, 0, max(top + 1 - a_bottom, -a_top))
                near = {(x + i, y + j) for x, y in first for i in (-1, 0, 1) for j in (-1, 0, 1)}
                accent = moved(accent, next(dx for dx in range(1, CELL) if not moved(accent, dx, 0).keys() & near), 0)
            else:
                # Above the breve, and the tilde above the circumflex, the tone stacks centred.
                accent = moved(accent, 0, top - 1 - a_bottom)
        else:
            first, first_mark = accent, mark
        ink.update(accent)
    if '̣' in marks:
        # Nặng: the stock dot of i, one row clear of the baseline.
        dot = {p: v for p, v in glyphs['i'][1].items() if p[1] < span(glyphs['ı'][1])[2]}
        ink.update(moved(dot, middle - centre(dot), 34 - span(dot)[2]))
    left, right, top, bottom = span(ink)
    if top < 0 or bottom >= CELL:
        raise ValueError(f'{ch}: outside E125 glyph cell')
    shift = max(0, -left)
    return max(width + shift, right + shift + 1), moved(ink, shift, 0)


def letter_glyphs(osd, chars):
    """The stock glyph, or one composed from stock parts, for each character."""
    glyphs = stock_glyphs(osd)
    # Đ is not a decomposable letter: the stock D with a bar across the stem.
    width, ink = glyphs['D']
    bar = moved(drawn(BAR), -2, 19)
    glyphs = {**glyphs, 'Đ': (width + 2, moved({**ink, **bar}, 2, 0))} if 'Đ' not in glyphs else glyphs
    return {ch: compose(glyphs, ch) for ch in chars}


def glyph_pixels(width, ink, height=CELL, rise=0):
    pixels = bytearray(width * height)
    for (x, y), v in ink.items():
        if 0 <= y - rise < height:
            pixels[(y - rise) * width + x] = v
    return bytes(pixels)


def glyph_bitmap(ch, width, ink):
    pixels = glyph_pixels(width, ink)
    if not 0 < width < 254:
        raise ValueError(f'{ch}: outside E125 glyph cell')
    # Mode 9 has one 2-bit grey and a six-bit run length per byte.
    stream = bytearray(struct.pack('<I', 39 | ((width - 1) << 12) | (9 << 24)))
    for y in range(CELL):
        for grey, run in groupby(pixels[y * width:(y + 1) * width]):
            count = sum(1 for _ in run)
            stream.append((grey << 6) | (count - 1))
    if not any(pixels) or decode_rle(stream, width, CELL)[0] != pixels:
        raise ValueError(f'{ch}: invalid glyph')
    return stream


def text_ink(glyphs, text):
    """Lay out a line in the firmware's glyph spacing; returns (width, ink by (x, y))."""
    ink, x = {}, 0
    for ch in text:
        width, letter = glyphs[ch]
        ink.update(moved(letter, x, 0))
        x += width + SPACING
    return x - SPACING, ink


def vietnamese_font(english, bulgarian, glyphs):
    out = bytearray(english)
    # The E125 font selector uses the slot's font ID in both header records.
    for field in (0, 4):
        src = u32(bulgarian, field) - FONT
        dest = u32(english, field) - FONT
        struct.pack_into('<I', out, dest, u32(bulgarian, src))
    pages = font_pages(out)
    # New code pages share one zeroed block of 8-byte entries: Vietnamese uses few, disjoint low
    # bytes in U+01xx and U+1Exx, so each 256-entry page starts at the first offset where its
    # entries miss the ones already used. Every lookup still lands on an entry in the block.
    lows = {}
    for ch in glyphs:
        high, low = divmod(ord(ch), 256)
        if not u32(out, pages + high * 4):
            lows.setdefault(high, set()).add(low)
    used, starts = set(), {}
    for high, page in lows.items():
        starts[high] = next(k for k in range(CELL * 256) if not {k + low for low in page} & used)
        used |= {starts[high] + low for low in page}
    out.extend(bytes(-len(out) % 4))
    block = len(out)
    out.extend(bytes(8 * max((start + 256 for start in starts.values()), default=0)))
    for high, start in starts.items():
        struct.pack_into('<I', out, pages + high * 4, FONT + block + start * 8)
    for ch, (width, ink) in glyphs.items():
        high, low = divmod(ord(ch), 256)
        entry = u32(out, pages + high * 4) - FONT + low * 8
        if u32(out, entry + 4):
            continue
        struct.pack_into('<HHI', out, entry, width, CELL, FONT + len(out))
        out.extend(glyph_bitmap(ch, width, ink))
    if len(out) > len(bulgarian):
        raise ValueError(f'Vietnamese font needs {len(out)} bytes in a {len(bulgarian)}-byte slot')
    for ch, (width, ink) in glyphs.items():
        high, low = divmod(ord(ch), 256)
        stored, height, pointer = struct.unpack_from('<HHI', out, u32(out, pages + high * 4) - FONT + low * 8)
        if (stored, height) != (width, CELL) or decode_rle(out[pointer - FONT:], width, CELL,
                                                            exact_extent=False)[0] != glyph_pixels(width, ink):
            raise ValueError(f'{ch}: font round trip failed')
    return out.ljust(len(bulgarian), b'\0')


def name_picture(osd, glyphs, text='Tiếng Việt'):
    """Redraw the Bulgarian language-name picture in place; returns (offset, old, new)."""
    from PIL import Image
    blob = record(osd, 69)[0]
    at = blob + NAME_PICTURE - IMAGES
    kind, width, height, depth, _, size, stream = struct.unpack_from('<HHHHIII', osd, at)
    start = blob + stream - IMAGES
    # Stock: a 134x32 mode-11 stream of exactly `size` bytes, two zero bytes, then this descriptor.
    if (kind, width, height, depth, size) != (14, 134, 32, 8, 1390) or start + size + 2 != at:
        raise ValueError('unexpected Bulgarian language-name picture')
    if decode_rle(osd[start:start + size], width, height)[0].strip(b'\0') == b'':
        raise ValueError('empty Bulgarian language-name picture')
    # The stock names are the menu face at 19-pixel capitals (the menu font's are 24) with the
    # baseline under row 25 and 2-bit ink 22 (full), 23, 24 (faint). Scaling the 40-row menu
    # line by 19/24 gives the 32-row picture with the baseline under row 25. An area-average
    # scale keeps all four inks within the slot; sharper filters add edge runs that do not fit.
    line_width, ink = text_ink(glyphs, text)
    line = Image.frombytes('L', (line_width, CELL), bytes(v * 85 for v in glyph_pixels(line_width, ink)))
    scaled = line.resize((round(line_width * height / CELL), height), Image.Resampling.BOX)
    width = scaled.width + 2
    if width > 254:
        raise ValueError(f'{text}: outside the language-name picture')
    cell = Image.new('L', (width, height))
    cell.paste(scaled, (1, 0))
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


def language_footer(osd, glyphs, text, stream, extent, button_x, button_end, align_right):
    """Replace the text in a picker footer while retaining its original button graphic."""
    from PIL import Image

    offset, symbols = record(osd, 0)
    start = stream - SYMBOLS
    end = start + extent
    width, height = 200, 40
    if symbols[end:end + 8] != struct.pack('<HHI', width, height, stream):
        raise ValueError('unexpected Bulgarian picker footer descriptor')
    old = symbols[start:end]
    pixels, _, _, mode, _ = decode_rle(old, width, height)
    if mode != 1 or set(pixels) != {0, 1, 2, 3}:
        raise ValueError('unexpected Bulgarian picker footer format')

    # The stock footers draw the menu glyphs FOOTER_RISE rows up, five pixels clear of the button.
    text_width, ink = text_ink(glyphs, text)
    x = button_x - 5 - text_width if align_right else 0
    key_x = button_x if align_right else text_width + 5
    if x < 0 or key_x + button_end - button_x > width or min(y for _, y in ink) < FOOTER_RISE:
        raise ValueError(f'{text}: outside the language picker footer')
    button = Image.frombytes('L', (width, height), pixels).crop((button_x, 0, button_end, height))
    # A long label may not fit the original stream with every edge pixel; then drop the faint ink.
    for faint in (1, 0):
        text_pixels = bytes(faint if v == 1 else v for v in glyph_pixels(text_width, ink, height, FOOTER_RISE))
        indices = Image.new('L', (width, height))
        indices.paste(Image.frombytes('L', (text_width, height), text_pixels), (x, 0))
        indices.paste(button, (key_x, 0))
        pixels = indices.tobytes()

        # Mode 1 packs a 2-bit index and a run of up to four pixels per nibble.
        tokens = []
        for y in range(height):
            for index, run in groupby(pixels[y * width:(y + 1) * width]):
                full, rest = divmod(sum(1 for _ in run), 4)
                tokens.extend([(index << 2) | 3] * full)
                if rest:
                    tokens.append((index << 2) | (rest - 1))
        tokens.append(0)
        new = old[:4] + bytes(lo | hi << 4 for lo, hi in zip(tokens[::2], tokens[1::2]))
        if len(new) <= extent:
            break
    if len(new) > extent or decode_rle(new, width, height)[0] != pixels:
        raise ValueError(f'{text}: picker footer does not fit its original stream')
    return offset + start, old, new.ljust(extent, b'\0')


def vietnamese_edits(osd, extra_labels=()):
    string_offset, bg = record(osd, 1)
    font_offset, bg_font = record(osd, 35)
    localized, chars = translated_bank(record(osd, 8)[1], bg, extra_labels)
    name, back, set_label = 'Tiếng Việt', 'Quay lại', 'Đặt'
    glyphs = letter_glyphs(osd, sorted(set(chars) | set(name + back + set_label)))
    font = vietnamese_font(record(osd, 42)[1], bg_font, {ch: glyphs[ch] for ch in chars})
    picture_offset, bg_name, name = name_picture(osd, glyphs, name)
    back = language_footer(osd, glyphs, back, 0xA3629CE0, 1284, 88, 137, False)
    set_label = language_footer(osd, glyphs, set_label, 0xA3634880, 1220, 160, 196, True)
    return [dict(kind='0x101', addr=f'off:{offset:x}', expect=old.hex(), new=new.hex(), why=why)
            for offset, old, new, why in (
                (string_offset, bg, localized, 'Vietnamese UI labels with English fallback'),
                (font_offset, bg_font, font, 'Vietnamese menu glyphs in the Bulgarian font slot'),
                (picture_offset, bg_name, name, 'Vietnamese name in the language picker and its menu row'),
                (*back, 'Vietnamese Back label in the language picker'),
                (*set_label, 'Vietnamese Set label in the language picker'))]
