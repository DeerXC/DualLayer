#!/usr/bin/env python3
"""bake.py - the glyphs of the Japanese text, baked from the Shinonome 12-dot fonts into src/render/Glyphs12.h, and the smooth letters of
the same characters into data/font.png.

Why:    the game has no font library: it draws the letters of an atlas, and where the atlas is missing, rectangles from the 12 x 12 bitmaps
        (render/OverlayBatch.h). A font of Japanese has about 7,000 glyphs; the game shows a few hundred. This tool takes only those, so
        the header and the atlas stay small.
What:   every glyph of
          1. the Latin letters, digits and signs (0x20 .. 0x7e) of shnm6x12a.bdf, 6 pixels wide;
          2. the signs, the hiragana and the katakana (rows 1, 4 and 5 of JIS X 0208) of shnmk12.bdf, 12 pixels wide;
          3. every other character of the Japanese column of data/text_ja.tsv, of the names shown in data/people.tsv and of
             the lines of data/talk.tsv (scene/Talk.h), data/beats.tsv (scene/Beats.h), data/facts.tsv, data/aims.tsv, data/homes.tsv,
             data/questions.tsv, data/changed.tsv and data/help.tsv (the notebook), data/mapnames.tsv (the map page) and the backs of data/photos.tsv
             (scene/PhotoSpots.h), from shnmk12.bdf.
        A character of the table that neither font has stops the bake with its line number (a missing glyph is never shipped).
Format: a glyph is its code point, its advance (6 or 12 pixels: the gap to the next is inside the bitmap) and 12 rows of 12 bits, top row
        first, bit 11 the leftmost pixel. The table is sorted by code point (render/Font12.h finds a glyph by a binary search).
Smooth: the letters the game draws are those of data/font.png (atlas.py), one cell a glyph in the order of the table, and data/font.tsv
        lists the cells. While FONT is not there no atlas is made, and without an atlas the game draws the dots. A character of the texts
        that FONT does not have stops the bake; a sign of the JIS rows that no text uses is listed and drawn as a box.
Use:    python tools/font/bake.py               write src/render/Glyphs12.h, and data/font.png and .tsv when FONT is there
        python tools/font/bake.py --check       exit 1 when the header or the atlas is not that of the table and the fonts
        python tools/font/bake.py --font FILE   a trial of another font: only build/font/trial.png and .tsv are written, which git ignores (a font
                                                of Windows may not be passed on, nor a picture of its letters)
Plain Python 3, standard library only; the atlas alone needs the packages atlas.py names.
"""
import argparse
import hashlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
FONTS = ROOT / "third_party" / "shinonome"
TABLE = ROOT / "data" / "text_ja.tsv"
PEOPLE = ROOT / "data" / "people.tsv"        # name, the name shown
TALK = ROOT / "data" / "talk.tsv"            # eight columns, the line last (scene/Talk.h)
BEATS = ROOT / "data" / "beats.tsv"          # eight columns, the line last (scene/Beats.h)
PHOTOS = ROOT / "data" / "photos.tsv"        # six columns, the place and the back last (scene/PhotoSpots.h)
FACTS = ROOT / "data" / "facts.tsv"          # two or three columns, the line second (scene/NotebookPages.h)
AIMS = ROOT / "data" / "aims.tsv"            # both lines in the fourth and fifth column (scene/Aims.h)
HOMES = ROOT / "data" / "homes.tsv"          # four columns, both lines last (scene/Homes.h)
QUESTIONS = ROOT / "data" / "questions.tsv"  # four columns, the line last (scene/NotebookPages.h)
CHANGED = ROOT / "data" / "changed.tsv"      # three columns, the line last (scene/NotebookPages.h)
HELP = ROOT / "data" / "help.tsv"            # five columns, both lines last (scene/Help.h)
MAPNAMES = ROOT / "data" / "mapnames.tsv"    # two columns, the name last (scene/MapNames.h)
HEADER = ROOT / "src" / "render" / "Glyphs12.h"
FONT = ROOT / "third_party" / "zenmarugothic" / "ZenMaruGothic-Medium.ttf"   # its licence beside it: OFL.txt
ATLAS = ROOT / "data" / "font.png"
TRIAL = ROOT / "build" / "font" / "trial.png"
HEIGHT = 12                                  # rows of a glyph; both fonts have an ascent of 10 and a descent of 2
JIS_ROWS = (0x21, 0x24, 0x25)                # signs, hiragana, katakana: always baked, so a new line rarely needs a new bake


def read_bdf(path):
    """{ENCODING: (advance, [12 row bit masks])} of a BDF whose every glyph is a 12-row box (the BBX of both fonts)."""
    out = {}
    lines = path.read_text(encoding="ascii").splitlines()
    k = 0
    while k < len(lines):
        if not lines[k].startswith("STARTCHAR"):
            k += 1
            continue
        enc, width, rows = None, 0, []
        k += 1
        while not lines[k].startswith("ENDCHAR"):
            words = lines[k].split()
            if words[0] == "ENCODING":
                enc = int(words[1])
            elif words[0] == "BBX":
                width, height = int(words[1]), int(words[2])
                if height != HEIGHT or int(words[4]) != -2:
                    raise SystemExit("%s: a glyph of another box (%s)" % (path.name, lines[k]))
            elif words[0] == "BITMAP":
                for r in range(HEIGHT):
                    bits = int(lines[k + 1 + r], 16)
                    bytes_ = len(lines[k + 1 + r]) // 2
                    rows.append((bits << (16 - 8 * bytes_)) >> 4 & 0xFFF)     # left-align in 12 bits: bit 11 is the leftmost pixel
                k += HEIGHT
            k += 1
        if enc is not None:
            out[enc] = (width, rows)
        k += 1
    return out


def jis_to_char(code):
    """The character of a JIS X 0208 code (row in the high byte, cell in the low), through EUC-JP; None when Unicode has none."""
    try:
        return bytes([(code >> 8) | 0x80, (code & 0xFF) | 0x80]).decode("euc_jp")
    except UnicodeDecodeError:
        return None


def column_chars(path, columns, what, seen, lines=1, more=0):
    """Adds {char: "file:line"} of the last `lines` of the `columns` of each row of `path` (comment lines start with #) to `seen`.
    Up to `more` columns may follow, which are no text; a row of another number of columns stops the bake. A missing file adds nothing."""
    if not path.exists():
        return
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if not columns <= len(parts) <= columns + more:
            raise SystemExit("%s:%d: %s" % (path.name, n, what))
        for ch in "".join(parts[columns - lines:columns]):
            seen.setdefault(ch, "%s:%d" % (path.name, n))


def table_chars():
    """{char: "file:line" of its first use} of the text table's Japanese, the people's shown names, the talks' lines
    and the beats' lines."""
    seen = {}
    column_chars(TABLE, 2, "a line is an English line, a tab and its Japanese", seen)
    column_chars(PEOPLE, 2, "a person is a name, the name shown and, or not, the pace, split by tabs", seen, more=1)
    column_chars(TALK, 8, "a line of a talk has eight columns split by tabs", seen)
    column_chars(BEATS, 8, "a step has eight columns split by tabs", seen)
    column_chars(PHOTOS, 6, "a photo has six columns split by tabs", seen, lines=2)
    column_chars(FACTS, 2, "a fact is a name, a tab and its line, and may have a thread", seen, more=1)
    column_chars(HOMES, 4, "a home has four columns split by tabs", seen, lines=2)
    column_chars(AIMS, 4, "an aim has four columns split by tabs", seen)
    column_chars(QUESTIONS, 4, "a question has four columns split by tabs", seen)
    column_chars(CHANGED, 3, "a changed photo has three columns split by tabs", seen)
    column_chars(HELP, 5, "a clue of help has five columns split by tabs", seen, lines=2)
    column_chars(MAPNAMES, 2, "a name on the map is a place, a tab and its name", seen)
    return seen


def bake():
    glyphs = {}                                                  # {char: (advance, rows)}
    for code, g in read_bdf(FONTS / "shnm6x12a.bdf").items():    # ENCODING is the code point (ISO 8859-1)
        if 0x20 <= code <= 0x7E:
            glyphs[chr(code)] = g
    kanji = {}                                                   # {char: glyph} of every glyph of the 12 x 12 font
    for code, g in read_bdf(FONTS / "shnmk12.bdf").items():      # ENCODING is the JIS code
        ch = jis_to_char(code)
        if ch is None:
            continue
        kanji[ch] = g
        if (code >> 8) in JIS_ROWS:
            glyphs.setdefault(ch, g)
    missing = []
    for ch, n in table_chars().items():
        if ch in glyphs:
            continue
        if ch in kanji:
            glyphs[ch] = kanji[ch]
        else:
            missing.append("%r (U+%04X) at %s" % (ch, ord(ch), n))
    if missing:
        raise SystemExit("no glyph in either font for: " + ", ".join(missing))
    return glyphs


def header(glyphs):
    out = ["// Glyphs12.h - GENERATED by tools/font/bake.py from third_party/shinonome (public domain) and the text of",
           "// data/text_ja.tsv, people.tsv, talk.tsv, beats.tsv, photos.tsv, facts.tsv, aims.tsv, homes.tsv, questions.tsv, changed.tsv, help.tsv and mapnames.tsv: do not edit.",
           "// The glyphs of the 12-dot face (render/Font12.h): code point, advance in pixels, 12 rows of 12 bits (bit 11 the leftmost pixel).",
           "// %d glyphs, sorted by code point." % len(glyphs),
           "#pragma once",
           "",
           "#include <cstdint>",
           "",
           "namespace dl::font12",
           "{",
           "",
           "struct Glyph",
           "{",
           "    std::uint32_t code;",
           "    std::uint8_t advance;",
           "    std::uint16_t rows[12];",
           "};",
           "",
           "inline constexpr Glyph kGlyphs[] = {"]
    for ch in sorted(glyphs, key=ord):
        adv, rows = glyphs[ch]
        out.append("    {0x%04X, %d, {%s}}," % (ord(ch), adv, ", ".join("0x%03X" % r for r in rows)))
    out += ["};", "", "} // namespace dl::font12", ""]
    return "\n".join(out)


def marks(glyphs, font):
    """What the atlas says of itself in its PNG: the font it is of, and the characters of its cells and the script that drew them, each as
    a hash."""
    script = (pathlib.Path(__file__).parent / "atlas.py").read_text(encoding="utf-8")      # as text: a line end is one sign on every machine
    return {"font": font.name, "glyphs": digest("".join(sorted(glyphs, key=ord))), "script": digest(script)}


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def bake_atlas(glyphs, font, out):
    import atlas                                                 # here: --check needs none of its packages
    missing = atlas.bake(font, glyphs, out, marks(glyphs, font))
    used = table_chars()
    print("%s: %d glyphs of %s" % (out.relative_to(ROOT).as_posix(), len(glyphs), font.name))
    if missing:
        print("not in the font, a box: " + " ".join("%s U+%04X %s" % (ch, ord(ch), used.get(ch, "(in no text)")) for ch in missing))
    return 1 if any(ch in used for ch in missing) else 0


def atlas_error(glyphs):
    """What is wrong with data/font.png and its list, or None. The marks are read as the bytes of the PNG's text chunks."""
    if not ATLAS.exists():
        return "the font is there and data/font.png is not" if FONT.exists() else None
    data = ATLAS.read_bytes()
    cells = ATLAS.with_suffix(".tsv")
    if not cells.exists():
        return "data/font.png is there and data/font.tsv is not"
    wanted = marks(glyphs, FONT)
    wanted["list"] = digest(cells.read_text(encoding="ascii"))     # atlas.py marks the picture with the list it wrote beside it
    wrong = [name for name, text in wanted.items() if ("tEXt%s\0%s" % (name, text)).encode("ascii") not in data]
    if wrong:
        return "data/font.png is of another " + " and another ".join(wrong)
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="exit 1 when the header is out of date")
    ap.add_argument("--font", type=pathlib.Path, help="a trial atlas of this font in build/font, nothing else")
    args = ap.parse_args()
    glyphs = bake()
    if args.font:
        return bake_atlas(glyphs, args.font, TRIAL)
    text = header(glyphs)
    if args.check:
        now = HEADER.read_text(encoding="utf-8") if HEADER.exists() else ""
        if now != text:
            print("src/render/Glyphs12.h is out of date: python tools/font/bake.py")
            return 1
        error = atlas_error(glyphs)
        if error:
            print(error + ": python tools/font/bake.py")
            return 1
        print("src/render/Glyphs12.h is up to date; " + ("data/font.png too" if ATLAS.exists() else "no data/font.png, the game draws the dots"))
        return 0
    HEADER.write_text(text, encoding="utf-8", newline="\n")
    print("src/render/Glyphs12.h: %d glyphs" % text.count("\n    {0x"))
    return bake_atlas(glyphs, FONT, ATLAS) if FONT.exists() else 0


if __name__ == "__main__":
    sys.exit(main())
