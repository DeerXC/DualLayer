// Hud.h - the overlay of one frame: the dot in the middle, the prompt at the bottom, the status line at the top left,
// and a tint when the body is under water. Sizes follow the height of the window, so the text is as big on a laptop as
// on a desktop screen.
// Owns:   nothing (it fills an OverlayBatch that the caller owns).
// UNITS:  pixels.
#pragma once

#include "core/Text.h"
#include "render/OverlayBatch.h"
#include "scene/Notebook.h"
#include "scene/Prompts.h"
#include "scene/Words.h"

#include <algorithm>
#include <cmath>
#include <string>
#include <utility>
#include <vector>

namespace dl
{

/// Fills `hud` with the overlay of one frame. prompt: the row at the bottom ([KEY] VERB; kind Count: none), and the
/// label of its thing on a row over it. status: the
/// line at the top left. underwater: 0 .. 1, how deep the tint is. reticle: the dot.
inline void BuildHud(OverlayBatch& hud, int width, int height, const prompt::Shown& shown, const char* status,
                     float underwater, bool reticle)
{
    namespace pr = prompt;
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
    hud.AddRect(0.0f, 0.0f, OverlayBatch::TextWidth(status, statusUnit) + 4.0f * statusUnit,
                OverlayBatch::TextHeight(statusUnit) + 3.0f * statusUnit, {0.0f, 0.0f, 0.0f, 0.35f});
    hud.AddText(2.0f * statusUnit, 1.5f * statusUnit, statusUnit, status, {0.92f, 0.92f, 0.92f, 0.85f});
    // the prompt, one row at the bottom: [KEY] VERB
    if (shown.kind != pr::Kind::Count)
    {
        const float y = h - 6.0f * unit - OverlayBatch::TextHeight(unit);
        const pr::Text text = pr::TextOf(shown.kind);
        const float a = shown.alpha;
        const float pad = 2.0f * unit;
        const char* key = text::Say(text.key); // a letter has no row and stays as it is; a button of the mouse has a name
        const float keyWidth = OverlayBatch::TextWidth(key, unit) + 2.0f * pad;
        const char* verb = text::Say(text.verb);
        const float verbWidth = OverlayBatch::TextWidth(verb, unit);
        const float rowHeight = OverlayBatch::TextHeight(unit) + 2.0f * pad;
        const float total = keyWidth + 3.0f * unit + verbWidth;
        const float x = std::floor(0.5f * (w - total));
        hud.AddRect(x - 2.0f * unit, y - pad, total + 4.0f * unit, rowHeight, {0.0f, 0.0f, 0.0f, 0.45f * a});
        hud.AddFrame(x, y - pad, keyWidth, rowHeight, std::max(1.0f, std::floor(unit * 0.5f)), {1.0f, 0.86f, 0.45f, a});
        hud.AddText(x + pad, y, unit, key, {1.0f, 0.86f, 0.45f, a});
        hud.AddText(x + keyWidth + 3.0f * unit, y, unit, verb, {1.0f, 1.0f, 1.0f, a});
        if (shown.label != nullptr && shown.label[0] != 0)
        {
            // what it is, on a row of its own over the key: a noun alone needs no grammar of the language ("crate" over
            // [E] PUSH; in Japanese the particle would change with the verb)
            const char* label = text::Say(shown.label);
            const float labelWidth = OverlayBatch::TextWidth(label, unit);
            const float ly = y - pad - 2.0f * unit - rowHeight;
            const float lx = std::floor(0.5f * (w - labelWidth));
            hud.AddRect(lx - 2.0f * unit, ly, labelWidth + 4.0f * unit, rowHeight, {0.0f, 0.0f, 0.0f, 0.45f * a});
            hud.AddText(lx, ly + pad, unit, label, {1.0f, 0.86f, 0.45f, a});
        }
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
    const auto at = [&](int k)
    {
        const float turn = 6.2831853f * static_cast<float>(k) / static_cast<float>(kSides);
        return std::pair<float, float>{0.5f * w + radius * std::sin(turn), 0.912f * h - radius * std::cos(turn)};
    };
    for (int k = 0; k < kSides; ++k)
    {
        const auto [x0, y0] = at(k);
        const auto [x1, y1] = at(k + 1);
        hud.AddLine(x0, y0, x1, y1, 2.0f * thickness, {0.0f, 0.0f, 0.0f, 0.6f}); // the dark under it: seen on any picture
        if (static_cast<float>(k) < part * static_cast<float>(kSides))
        {
            hud.AddLine(x0, y0, x1, y1, thickness, {1.0f, 0.86f, 0.45f, 1.0f});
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

/// Cuts `text` into lines of at most `cells` cells (OverlayBatch::Cells: a letter is one, a kanji two). English breaks
/// at spaces; Japanese, which has none, between any two of its characters, except that a closing sign never starts a
/// line and an opening one never ends one. A word longer than a line is cut.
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
        if (!units.empty() && !space && (glue || ClosesLine(c) || (!wide && inWord)))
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

// WHY not `small`: <windows.h> (rpcndr.h) defines `small` as `char`, so a variable of that name does not compile in the game (it did in the tests, which do not include it).
/// What the hands hold (top right) and the last line read or heard (above the prompt): the words of the marks, the
/// people and the things of the town (scene/Things.h). `held` "" : nothing. `line` "" : none; `lineAlpha` 0 .. 1 fades it.
/// `unread`: the notebook has a line that has not been looked at: a noteUnit mark under the hands says so (J opens it).
inline void AddWords(OverlayBatch& hud, int width, int height, const char* held, const char* line, float lineAlpha,
                     bool unread = false)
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
        hud.AddRect(x - 2.0f * noteUnit, 0.0f, tw + 4.0f * noteUnit, OverlayBatch::TextHeight(noteUnit) + 3.0f * noteUnit, {0.0f, 0.0f, 0.0f, 0.35f});
        hud.AddText(x, 1.5f * noteUnit, noteUnit, text.c_str(), {1.0f, 0.86f, 0.45f, 0.9f});
    }
    if (unread)
    {
        const char* text = text::Say(words::kNotebookUnread);
        const float tw = OverlayBatch::TextWidth(text, noteUnit);
        const float y = OverlayBatch::TextHeight(noteUnit) + 4.5f * noteUnit;
        hud.AddRect(w - tw - 6.0f * noteUnit, y, tw + 4.0f * noteUnit, OverlayBatch::TextHeight(noteUnit) + 3.0f * noteUnit, {0.0f, 0.0f, 0.0f, 0.30f});
        hud.AddText(w - tw - 4.0f * noteUnit, y + 1.5f * noteUnit, noteUnit, text, {1.0f, 0.86f, 0.45f, 0.85f});
    }
    if (line != nullptr && line[0] != '\0' && lineAlpha > 0.0f)
    {
        const std::size_t chars = static_cast<std::size_t>(std::max(12.0f, std::floor((w * 0.8f) / OverlayBatch::CellWidth(noteUnit))));
        const std::vector<std::string> rows = WrapText(text::Say(line), chars);
        const float rowH = OverlayBatch::TextHeight(noteUnit) + 2.0f * noteUnit;
        float widest = 0.0f;
        for (const std::string& r : rows)
        {
            widest = std::max(widest, OverlayBatch::TextWidth(r.c_str(), noteUnit));
        }
        const float y0 = h - 6.0f * unit - OverlayBatch::TextHeight(unit) - 6.0f * unit - rowH * static_cast<float>(rows.size());
        const float x0 = std::floor(0.5f * (w - widest));
        hud.AddRect(x0 - 2.0f * noteUnit, y0 - noteUnit, widest + 4.0f * noteUnit, rowH * static_cast<float>(rows.size()) + noteUnit, {0.0f, 0.0f, 0.0f, 0.5f * lineAlpha});
        for (std::size_t k = 0; k < rows.size(); ++k)
        {
            hud.AddText(x0, y0 + rowH * static_cast<float>(k), noteUnit, rows[k].c_str(), {1.0f, 1.0f, 1.0f, lineAlpha});
        }
    }
}

/// The notebook, as a page over the view (J): the pages that are open, each with its question and its lines.
inline void AddNotebook(OverlayBatch& hud, int width, int height, const town::Notebook& book)
{
    const float w = static_cast<float>(width);
    const float h = static_cast<float>(height);
    const float unit = std::max(2.0f, std::floor(h / 320.0f));
    const float noteUnit = std::max(2.0f, std::floor(unit * 0.7f));
    const float pad = 4.0f * noteUnit;
    const float pw = std::min(w - 2.0f * pad, 90.0f * OverlayBatch::CellWidth(noteUnit));
    const float x = std::floor(0.5f * (w - pw));
    const float y = pad;
    hud.AddRect(x, y, pw, h - 2.0f * pad, {0.93f, 0.89f, 0.78f, 0.93f});
    hud.AddFrame(x, y, pw, h - 2.0f * pad, std::max(1.0f, noteUnit * 0.5f), {0.35f, 0.27f, 0.18f, 1.0f});
    const std::size_t chars = static_cast<std::size_t>(std::max(12.0f, std::floor((pw - 2.0f * pad) / OverlayBatch::CellWidth(noteUnit))));
    const float rowH = OverlayBatch::TextHeight(noteUnit) + 2.0f * noteUnit;
    float cy = y + pad;
    const float limit = y + h - 2.0f * pad - pad - rowH;
    hud.AddText(x + pad, cy, noteUnit, text::Say(words::kNotebookHead), {0.35f, 0.27f, 0.18f, 1.0f});
    cy += 2.0f * rowH;
    for (std::size_t p = 0; p < town::kNotePageCount; ++p)
    {
        if (!book.IsOpen(p))
        {
            continue;
        }
        std::vector<std::string> rows = WrapText(text::Say(town::kNotePages[p].title), chars);
        std::vector<std::string> lines;
        lines.push_back(text::Say(town::kNotePages[p].first));
        for (const std::string& l : book.Lines(p))
        {
            lines.push_back(text::Say(l.c_str()));
        }
        for (const std::string& r : rows)
        {
            if (cy > limit)
            {
                return;
            }
            hud.AddText(x + pad, cy, noteUnit, r.c_str(), {0.60f, 0.20f, 0.12f, 1.0f});
            cy += rowH;
        }
        for (const std::string& l : lines)
        {
            for (const std::string& r : WrapText("- " + l, chars))
            {
                if (cy > limit)
                {
                    return;
                }
                hud.AddText(x + pad, cy, noteUnit, r.c_str(), {0.15f, 0.12f, 0.10f, 1.0f});
                cy += rowH;
            }
        }
        cy += rowH;
    }
}

} // namespace dl
