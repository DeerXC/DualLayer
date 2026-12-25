"""atlas.py - the smooth letters of the overlay: one grey picture that holds every glyph of render/Glyphs12.h as a distance field.

What:   a texel of a glyph says how far it is from the outline: 0.5 on it, 1 at MARGIN texels inside or deeper, 0 at MARGIN outside or
        farther. The shader (shaders/overlay.hlsl PSText) turns the distance into an edge one screen pixel wide at any size.
Why:    the letters are drawn from 16 to 216 pixels high, and a picture of plain coverage is right only near the size it was drawn for.
        Against the font drawn at the size itself (RMS of the coverage, an em of 48 texels both): letters of 24 pixels 0.03 from the
        field and 0.02 from coverage, letters of 216 pixels 0.05 and 0.12. The soft dark round the subtitles comes from the same field.
Size:   an em of 48 texels: with 64 the letters of 216 pixels are nearer by 0.007 only, for 1.6 times the texels.
Place:  cells of 64 x 64, 32 in a row: an em of 48 and MARGIN round it. Cell 0 is all inside: what a shape without a picture reads.
        Then the glyphs in the order of the table. KEEP IN SYNC: kAtlas* in src/render/Font12.h.
Latin:  a letter has the advance the font gives it: in half an em each, as the dots stand, a narrow l is adrift and a wide M is squeezed.
        Kana, kanji and the signs of their width keep the whole em, so the grid of the Japanese stays.
        The space keeps half an em too: the 0.28 of the font is meant between Latin words, and beside kana it is hardly seen.
Signs:  the font means the ellipsis (U+2026) for Latin: its points lie on the foot of the line and it is narrower than an em. In Japanese
        they stand at the middle, and two of them make one even row, so it is set from three of the font's points at a sixth, a half and
        five sixths of the em. The other narrow signs of a full cell (the multiplication sign is the one in use) are moved to its middle.
        Brackets, commas and the long bar have a full em in the font and lie where they belong.
Needs Pillow, numpy and scipy (tools/map/requirements.txt).
"""
import hashlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
from scipy.ndimage import distance_transform_edt

EM = 48
MARGIN = 8
CELL = EM + 2 * MARGIN
COLUMNS = 32
BASELINE = 0.88      # from the top of the em, as Japanese fonts place it
FINE = 8             # the outline is drawn so many times larger before the distances are measured


def drawn(font, ch, full):
    """The cell of `ch` as a black and white picture, FINE times larger; `full`: its glyph has the whole em."""
    cell = Image.new("L", (CELL * FINE, CELL * FINE))
    if ch == "\u2026":
        point = Image.new("L", cell.size)
        ImageDraw.Draw(point).text((cell.width // 2, cell.height // 2), ".", font=font, fill=255, anchor="ms")
        point = point.crop(point.getbbox())
        for sixth in (1, 3, 5):
            middle = (MARGIN * FINE + sixth * EM * FINE // 6, cell.height // 2)
            cell.paste(point, (middle[0] - point.width // 2, middle[1] - point.height // 2))
        return np.asarray(cell) > 127
    left = MARGIN * FINE + (max(0, EM * FINE - font.getlength(ch)) / 2 if full else 0)
    ImageDraw.Draw(cell).text((left, (MARGIN + BASELINE * EM) * FINE), ch, font=font, fill=255, anchor="ls")
    return np.asarray(cell) > 127


def field(inside):
    """The distances of a cell, one byte a texel, from its picture FINE times larger."""
    if not inside.any():
        return np.zeros((CELL, CELL), np.uint8)
    fine = np.where(inside, distance_transform_edt(inside) - 0.5, 0.5 - distance_transform_edt(~inside)) / FINE   # in texels
    texel = fine.reshape(CELL, FINE, CELL, FINE)[:, FINE // 2 - 1:FINE // 2 + 1, :, FINE // 2 - 1:FINE // 2 + 1].mean((1, 3))
    return np.round(255 * np.clip(0.5 + 0.5 * texel / MARGIN, 0, 1)).astype(np.uint8)


def bake(font_path, glyphs, out, marks):
    """Writes the atlas of `glyphs` ({char: (advance, rows)}) from the font file into `out`, with `marks` ({name: text}) and the hash
    of its list in the file. Beside it, with the ending .tsv, goes the list of its cells: the code point and the advance of each glyph, an em being 12. The game
    draws the atlas only when that list names the glyphs of its own table (ReadAdvances in src/render/Font12.h).
    Returns the characters the font does not have: their cells hold a box."""
    font = ImageFont.truetype(str(font_path), EM * FINE)
    none = bytes(font.getmask("\U0010FFFD"))          # what the font draws for a character it does not have
    box = np.zeros((CELL * FINE, CELL * FINE), bool)
    box[(MARGIN + 4) * FINE:(MARGIN + 44) * FINE, (MARGIN + 4) * FINE:(MARGIN + 20) * FINE] = True     # half an em wide: a sign of any
    box[(MARGIN + 7) * FINE:(MARGIN + 41) * FINE, (MARGIN + 7) * FINE:(MARGIN + 17) * FINE] = False    # width has room for it
    rows = len(glyphs) // COLUMNS + 1                 # one cell more than glyphs, rounded up
    atlas = np.zeros((rows * CELL, COLUMNS * CELL), np.uint8)
    atlas[:CELL, :CELL] = 255
    missing = []
    cells = []
    for k, ch in enumerate(sorted(glyphs, key=ord), 1):
        if not ch.isspace() and bytes(font.getmask(ch)) == none:      # a font may draw nothing for one it lacks, as for a space
            missing.append(ch)
        inside = box if ch in missing else drawn(font, ch, glyphs[ch][0] == 12)
        y, x = k // COLUMNS * CELL, k % COLUMNS * CELL
        atlas[y:y + CELL, x:x + CELL] = field(inside)
        wide = glyphs[ch][0]
        if wide == 6 and ch != " " and ch not in missing:
            wide = font.getlength(ch) / (EM * FINE) * 12
        cells.append("%04X\t%.2f\n" % (ord(ch), wide))
    listed = "".join(cells)
    info = PngImagePlugin.PngInfo()
    info.add_text("list", hashlib.sha256(listed.encode("ascii")).hexdigest())
    for name, text in marks.items():
        info.add_text(name, text)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(atlas).save(out, optimize=True, pnginfo=info)
    out.with_suffix(".tsv").write_text(listed, encoding="ascii", newline="\n")
    return missing
