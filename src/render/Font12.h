// Font12.h - the 12-dot face of the screen overlay: the Japanese text (docs/DESIGN.md 1.1, said by core/Text.h), and the Latin letters
// beside it.
// Data:      render/Glyphs12.h, baked by tools/font/bake.py from the Shinonome fonts (public domain, third_party/shinonome):
//            only the glyphs the game shows. A glyph is 12 rows of 12 bits and an advance of 6 pixels (a Latin letter) or
//            12 (kana, kanji and full-width signs); the gap to the next glyph is inside the bitmap.
// Find:      a binary search over the table, which is sorted by code point. A character that is not in the table is
//            drawn as a box, so a missing glyph is seen at once (as in render/Font5x7.h).
// UTF-8:     the text of the game is UTF-8 (data/text_ja.tsv); Next reads one code point and moves past it. A byte that
//            does not start a valid sequence is read as one U+FFFD, so a broken line still advances.
// Smooth:    where data/font.png is there (tools/font/atlas.py), the letters are drawn from it. Its cells follow the order of the table
//            (AtlasCell); data/font.tsv lists them with the advances of the letters, and ReadAdvances refuses the list of another table.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_overlay.cpp).
#pragma once

#include "render/Glyphs12.h"

#include <cstddef>
#include <cstdint>
#include <istream>
#include <iterator>
#include <string>
#include <vector>

namespace dl::font12
{

inline constexpr int kHeight = 12;    ///< rows of a glyph
inline constexpr int kHalf = 6;       ///< the advance of a Latin letter, in pixels: the cell that line widths are counted in
inline constexpr char32_t kNone = 0xFFFD;

// The atlas of the smooth letters. KEEP IN SYNC: tools/font/atlas.py (EM, MARGIN, COLUMNS) and FIELD_TEXELS in shaders/overlay.hlsl.
inline constexpr char kAtlasPath[] = "data/font.png";
inline constexpr int kAtlasColumns = 32;
inline constexpr int kAtlasRows = static_cast<int>(std::size(kGlyphs)) / kAtlasColumns + 1; ///< cell 0 is a full one, for the shapes
inline constexpr int kAtlasMargin = 2; ///< round the glyph in its cell, in font pixels (12 are the 48 texels of the em)
inline constexpr int kAtlasCell = kHeight + 2 * kAtlasMargin;

inline constexpr char kAdvancesPath[] = "data/font.tsv";

/// The advances of the smooth glyphs in font pixels, in the order of kGlyphs, from the list the bake writes beside the atlas. Empty when the
/// list is not of exactly these glyphs: the texts were baked again without the atlas, and its cells would show wrong letters.
inline std::vector<float> ReadAdvances(std::istream& in)
{
    std::vector<float> advances;
    std::uint32_t code = 0;
    float advance = 0.0f;
    for (const Glyph& g : kGlyphs)
    {
        if (!(in >> std::hex >> code >> std::dec >> advance) || code != g.code)
        {
            return {};
        }
        advances.push_back(advance);
    }
    std::string more;
    return in >> more ? std::vector<float>{} : advances;
}

/// What a character that is not in the table is drawn as: a frame of 10 x 10.
inline constexpr Glyph kBox = {kNone, 12, {0x000, 0xFFC, 0x804, 0x804, 0x804, 0x804, 0x804, 0x804, 0x804, 0x804, 0xFFC, 0x000}};

/// The glyph of `c`, or kBox.
inline const Glyph& Find(char32_t c)
{
    std::size_t lo = 0;
    std::size_t hi = std::size(kGlyphs);
    while (lo < hi)
    {
        const std::size_t mid = (lo + hi) / 2;
        if (kGlyphs[mid].code < c)
        {
            lo = mid + 1;
        }
        else
        {
            hi = mid;
        }
    }
    return lo < std::size(kGlyphs) && kGlyphs[lo].code == c ? kGlyphs[lo] : kBox;
}

/// The cell of `g`, a glyph of the table, in the atlas: counted along the rows from the top left.
inline int AtlasCell(const Glyph& g)
{
    return static_cast<int>(&g - kGlyphs) + 1;
}

/// True when pixel (x, y) of `g` is lit; x from the left, y from the top.
inline bool Lit(const Glyph& g, int x, int y)
{
    return x >= 0 && x < 12 && y >= 0 && y < kHeight && ((g.rows[y] >> (11 - x)) & 1u) != 0u;
}

/// Reads the code point that starts at `p` and moves `p` past it. `p` must not point at the terminating zero.
inline char32_t Next(const char*& p)
{
    const auto b = [&](int k) { return static_cast<unsigned char>(p[k]); };
    const unsigned char lead = b(0);
    int more = 0;
    char32_t c = 0;
    if (lead < 0x80)
    {
        ++p;
        return lead;
    }
    if ((lead & 0xE0u) == 0xC0u)
    {
        more = 1;
        c = lead & 0x1Fu;
    }
    else if ((lead & 0xF0u) == 0xE0u)
    {
        more = 2;
        c = lead & 0x0Fu;
    }
    else if ((lead & 0xF8u) == 0xF0u)
    {
        more = 3;
        c = lead & 0x07u;
    }
    else
    {
        ++p; // a byte that starts nothing
        return kNone;
    }
    for (int k = 1; k <= more; ++k)
    {
        if ((b(k) & 0xC0u) != 0x80u) // cut short (this also stops at the terminating zero)
        {
            p += k;
            return kNone;
        }
        c = (c << 6) | (b(k) & 0x3Fu);
    }
    p += more + 1;
    return c;
}

} // namespace dl::font12
