// Hud.h - the overlay of one frame: the dot in the middle, the status line at the top left, a tint when the body is under water, the
// line read and what the hands hold, and the place of the row at the bottom (the prompt itself: render/PromptTag.h). Sizes follow the height of the window, so the text is as big on a laptop as
// on a desktop screen.
// Owns:   nothing (it fills an OverlayBatch that the caller owns).
// UNITS:  pixels.
#pragma once

#include "core/Text.h"
#include "render/LayerRipple.h"
#include "render/OverlayBatch.h"
#include "render/PaperInk.h"
#include "scene/Words.h"

#include <algorithm>
#include <cmath>
#include <string>
#include <utility>
#include <vector>

namespace dl
{

/// The scale of OverlayBatch at which the face in use is as tall as the 12-dot face drawn `pixels` screen pixels a
/// dot. The 12-dot face draws Pixel(scale) = round(scale * 7 / 12) pixels a dot, so 12 / 7 of `pixels` is exact. The
/// 5 x 7 face draws `scale` pixels a dot and is 7 dots tall, so 12 / 7 of `pixels` makes it as tall, rounded to whole
/// pixels a dot (within one dot of the height) so that every stroke is as wide as every other.
inline float ScaleFor(float pixels)
{
    const float scale = pixels * 12.0f / 7.0f;
    return OverlayBatch::FaceNow() == Face::Dot12 ? scale : std::max(1.0f, std::round(scale));
}

/// The screen pixels of a dot of what is said and read in a window `height` high: 2 at 720 rows, 3 at 1080; `large`: one more, as the
/// settings offer it (scene/Menu.h LargeLines).
inline float LinePixel(float height, bool large)
{
    return std::max(1.0f, std::round(height / 360.0f)) + (large ? 1.0f : 0.0f);
}

/// Where the row of the prompt stands and how big it is.
struct PromptRow
{
    float unit = 1.0f; ///< the scale of its words
    float pad = 1.0f;  ///< round the words, inside the frame
    float top = 0.0f;  ///< of the frame
    float height = 0.0f;
    float labelTop = 0.0f; ///< of the row over it, for the name of its thing
};

inline constexpr float kPromptBottom = 0.965f; ///< the row's bottom, of the window's height: under her feet; at 0.90 it covered her legs. TUNE

/// The row in a window `height` pixels high. `underLine`: a subtitle is on the screen, whose words end 7 % over the bottom
/// (render/Subtitle.h): the row goes into the margin below them. A dot of the letters is a whole number of pixels, 2 at 900 rows and 3 at 1080.
inline PromptRow PlacePrompt(int height, bool underLine)
{
    const float h = static_cast<float>(height);
    const float dot = std::max(1.0f, std::round(h / 420.0f));
    PromptRow row;
    row.unit = ScaleFor(dot);
    row.pad = underLine ? 2.0f * dot : 4.0f * dot;
    row.height = OverlayBatch::TextHeight(row.unit) + 2.0f * row.pad;
    row.top = std::round(underLine ? h * 0.965f - 0.5f * row.height : h * kPromptBottom - row.height);
    row.labelTop = row.top - 2.0f * row.pad - row.height;
    return row;
}

/// Fills `hud` with the overlay of one frame. status: the line at the top left (empty: none). underwater: 0 .. 1, how deep the
/// tint is. reticle: the dot.
inline void BuildHud(OverlayBatch& hud, int width, int height, const char* status, float underwater, bool reticle)
{
    hud.Clear();
    const float w = static_cast<float>(width);
    const float h = static_cast<float>(height);
    // under water: the view is tinted deep green-blue and darker
    if (underwater > 0.0f)
    {
        hud.AddRect(0.0f, 0.0f, w, h, {0.03f, 0.20f, 0.26f, 0.55f * underwater});
    }
    const float unit = std::max(2.0f, std::floor(h / 320.0f)); // one font pixel, in screen pixels
    // the dot in the middle of the view: what E looks at
    const float dot = std::max(2.0f, std::floor(unit * 0.8f));
    if (reticle)
    {
        hud.AddRect(std::floor(0.5f * (w - dot)), std::floor(0.5f * (h - dot)), dot, dot, {1.0f, 1.0f, 1.0f, 0.75f});
    }
    // the status line
    const float statusUnit = std::max(2.0f, std::floor(unit * 0.6f));
    if (status[0] != 0)
    {
        hud.AddRect(0.0f, 0.0f, OverlayBatch::TextWidth(status, statusUnit) + 4.0f * statusUnit,
                    OverlayBatch::TextHeight(statusUnit) + 3.0f * statusUnit, {0.0f, 0.0f, 0.0f, 0.35f});
        hud.AddText(2.0f * statusUnit, 1.5f * statusUnit, statusUnit, status, {0.92f, 0.92f, 0.92f, 0.85f});
    }
}

/// The ring that fills while Tab is held (docs/DESIGN.md 10.6), over the row of the prompt: `part` 0 .. 1 of the way round,
/// clockwise from the top. Nothing at 0.
inline void AddHoldRing(OverlayBatch& hud, int width, int height, float part)
{
    if (part <= 0.0f)
    {
        return;
    }
    constexpr int kSides = 48; // the circle in short lines: at this size no corner is seen
    const float w = static_cast<float>(width);
    const float h = static_cast<float>(height);
    const float radius = 0.024f * h;
    const float thickness = std::max(2.0f, 0.006f * h);
    const float middle = PlacePrompt(height, false).top - 2.0f * radius;
    const auto at = [&](int k)
    {
        const float turn = 6.2831853f * static_cast<float>(k) / static_cast<float>(kSides);
        return std::pair<float, float>{0.5f * w + radius * std::sin(turn), middle - radius * std::cos(turn)};
    };
    for (int k = 0; k < kSides; ++k)
    {
        const auto [x0, y0] = at(k);
        const auto [x1, y1] = at(k + 1);
        hud.AddLine(x0, y0, x1, y1, 2.0f * thickness, ink::White(0.95f)); // the paper under it: seen on any picture
        if (static_cast<float>(k) < part * static_cast<float>(kSides))
        {
            hud.AddLine(x0, y0, x1, y1, thickness, ink::Red(1.0f)); // drawn round as a saved name is
        }
    }
}

/// True for a sign that never starts a line (Japanese line breaking, kinsoku): a comma, a full stop, a closing bracket,
/// the long vowel mark, the ellipsis, a small tsu. (Code points, not characters: the source stays ASCII for the compiler.)
inline bool ClosesLine(char32_t c)
{
    return c == 0x3001 || c == 0x3002 || c == 0x300D || c == 0x300F || c == 0xFF09 || c == 0xFF01 ||
           c == 0xFF1F || c == 0x30FC || c == 0x2026 || c == 0x3063 || c == 0x30C3;
}

/// True for a sign that never ends a line: an opening bracket.
inline bool OpensLine(char32_t c)
{
    return c == 0x300C || c == 0x300E || c == 0xFF08;
}

/// How a sign of Japanese is written: a word begins where the writing changes, but for the hiragana that end it.
enum class Script
{
    Hiragana,
    Katakana,
    Kanji, ///< and the wide figures, which stand before their counter
    Other,
};
inline Script ScriptOf(char32_t c)
{
    if (c >= 0x3041 && c <= 0x309F)
    {
        return Script::Hiragana;
    }
    if (c >= 0x30A1 && c <= 0x30FF)
    {
        return Script::Katakana;
    }
    return c == 0x3005 || (c >= 0x4E00 && c < 0xA000) || (c >= 0xFF10 && c <= 0xFF19) ? Script::Kanji : Script::Other;
}

inline constexpr std::size_t kPhraseCells = 20; ///< a longer run of Japanese without a change of writing may be cut anywhere

/// Cuts `text` into lines of at most `cells` cells (OverlayBatch::Cells: a letter is one, a kanji two). English breaks
/// at spaces; Japanese, which has none, before a word: where hiragana end and kanji or katakana begin, and after a pause. A closing sign
/// never starts a line and an opening one never ends one. A word longer than a line is cut.
/// WHY by the writing and not by a dictionary: the change of writing finds nearly every word of these lines, and needs no data. Rejected:
/// between any two signs, which cut the name of a thing in two (the aerial's, on the page of what she knows).
inline std::vector<std::string> WrapText(const std::string& text, std::size_t cells)
{
    struct Unit
    {
        std::string text;
        std::size_t cells = 0;
        bool space = false; ///< a space before it in the text
    };
    std::vector<Unit> units;
    bool space = false;
    bool inWord = false; ///< the last character was a letter of a word (not Japanese)
    bool glue = false;   ///< the last character was an opening sign: the next one joins it
    Script before = Script::Other;
    const std::size_t phrase = std::min(kPhraseCells, cells * 2 / 3); // in a narrow column shorter ones, or its rows would be ragged
    for (const char* p = text.c_str(); *p != 0;)
    {
        const char* from = p;
        const char32_t c = font12::Next(p);
        if (c == U' ')
        {
            space = true;
            inWord = false;
            continue;
        }
        const bool wide = (c >= 0x3000 && c < 0xA000) || (c >= 0xFF00 && c < 0xFFF0);
        const std::size_t n = static_cast<std::size_t>(OverlayBatch::CellsOf(c));
        const Script script = ScriptOf(c);
        const bool sameWord = script != Script::Other && before != Script::Other && (script == before || script == Script::Hiragana);
        const bool word = sameWord && !units.empty() && units.back().cells + n <= phrase;
        if (!units.empty() && !space && (glue || ClosesLine(c) || word || (!wide && inWord)))
        {
            units.back().text.append(from, p);
            units.back().cells += n;
        }
        else
        {
            units.push_back({std::string(from, p), n, space});
        }
        inWord = !wide;
        glue = OpensLine(c);
        before = script;
        space = false;
    }
    std::vector<std::string> out;
    std::string line;
    std::size_t used = 0;
    const auto flush = [&]()
    {
        if (!line.empty())
        {
            out.push_back(line);
        }
        line.clear();
        used = 0;
    };
    for (Unit& u : units)
    {
        while (u.cells > cells) // longer than a line: cut it, a character at a time
        {
            flush();
            std::string head;
            std::size_t headCells = 0;
            const char* p = u.text.c_str();
            while (*p != 0)
            {
                const char* from = p;
                const std::size_t n = static_cast<std::size_t>(OverlayBatch::CellsOf(font12::Next(p)));
                if (headCells + n > cells && headCells > 0)
                {
                    p = from;
                    break;
                }
                head.append(from, p);
                headCells += n;
            }
            out.push_back(head);
            u.text = u.text.substr(head.size());
            u.cells -= headCells;
            u.space = false;
        }
        const std::size_t gap = !line.empty() && u.space ? 1 : 0;
        if (!line.empty() && used + gap + u.cells > cells)
        {
            flush();
        }
        if (!line.empty() && u.space)
        {
            line += ' ';
            ++used;
        }
        line += u.text;
        used += u.cells;
    }
    flush();
    return out;
}

/// The caption of the print through which she goes into a photo: where and when, on the paper below the picture (render/LayerRipple.h).
inline void AddPrintCaption(OverlayBatch& hud, int width, int height, const PrintSquare& print, const std::string& caption)
{
    const float h = static_cast<float>(height);
    const float scale = ScaleFor(std::max(1.0f, std::round(0.5f * print.foot * h / 12.0f))); // half the paper's height
    const float x = 0.5f * (static_cast<float>(width) - OverlayBatch::TextWidth(caption.c_str(), scale));
    const float y = (0.5f + print.half + 0.5f * print.foot) * h - 0.5f * OverlayBatch::TextHeight(scale);
    if (y < h)
    {
        hud.AddText(std::floor(x), std::floor(y), scale, caption.c_str(), {0.20f, 0.19f, 0.22f, 0.92f});
    }
}

// WHY not `small`: <windows.h> (rpcndr.h) defines `small` as `char`, so a variable of that name does not compile in the game (it did in the tests, which do not include it).
/// What the hands hold (top right) and the last line read or heard (above the prompt and the name of its thing): the words of the marks, the
/// people and the things of the town (scene/Things.h). `held` "" : nothing. `line` "" : none; `lineAlpha` 0 .. 1 fades it, `large`: a size larger.
inline void AddWords(OverlayBatch& hud, int width, int height, const char* held, const char* line, float lineAlpha,
                     bool large = false)
{
    const float w = static_cast<float>(width);
    const float h = static_cast<float>(height);
    const float unit = std::max(2.0f, std::floor(h / 320.0f));
    const float noteUnit = std::max(2.0f, std::floor(unit * 0.6f));
    if (held != nullptr && held[0] != '\0')
    {
        const std::string text = std::string(text::Say(words::kHolding)) + " " + text::Say(held);
        const float tw = OverlayBatch::TextWidth(text.c_str(), noteUnit);
        const float x = w - tw - 4.0f * noteUnit;
        hud.AddRect(x - 2.0f * noteUnit, 0.0f, tw + 4.0f * noteUnit, OverlayBatch::TextHeight(noteUnit) + 3.0f * noteUnit, ink::White(0.92f));
        hud.AddText(x, 1.5f * noteUnit, noteUnit, text.c_str(), ink::Pencil(1.0f));
    }
    if (line != nullptr && line[0] != '\0' && lineAlpha > 0.0f)
    {
        const PromptRow row = PlacePrompt(height, false);
        const float words = ScaleFor(LinePixel(h, large)); // as large as what is said (render/Subtitle.h): a line of a log is a clue
        const std::size_t chars = static_cast<std::size_t>(std::max(12.0f, std::floor((w * 0.62f) / OverlayBatch::CellWidth(words))));
        const std::vector<std::string> rows = WrapText(text::Say(line), chars);
        const float rowH = OverlayBatch::TextHeight(words) + row.pad;
        float widest = 0.0f;
        for (const std::string& r : rows)
        {
            widest = std::max(widest, OverlayBatch::TextWidth(r.c_str(), words));
        }
        const float y0 = row.labelTop - 2.0f * row.pad - rowH * static_cast<float>(rows.size());
        const float x0 = std::floor(0.5f * (w - widest));
        ink::AddSheet(hud, x0 - 3.0f * row.pad, y0 - 2.0f * row.pad, widest + 6.0f * row.pad, rowH * static_cast<float>(rows.size()) + 3.0f * row.pad,
                      std::max(2.0f, std::round(h / 360.0f)), ink::White(0.95f * lineAlpha));
        for (std::size_t k = 0; k < rows.size(); ++k)
        {
            hud.AddText(x0, y0 + rowH * static_cast<float>(k), words, rows[k].c_str(), ink::Pencil(lineAlpha));
        }
    }
}

} // namespace dl
