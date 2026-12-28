// NotebookPage.h - a page of Nagi's notebook on the screen (docs/DESIGN.md 4): a sheet of paper with four paper tabs
// on its right edge, the page's title, and what the page holds (scene/NotebookPages.h), in the glyphs of the overlay.
// Layout:  Arrange works out every box from the window's size and the page as Show kept it; Draw puts it into the
//          overlay. The paper and the tabs are one group, centred in the window; sizes follow the window's height.
//          The font pixel is a whole number of screen pixels a dot, one for each full 360 rows (2 from 720 rows, 3
//          from 1080), but a smooth letter is never lower than 16 pixels (render/OverlayBatch.h). Between those heights the
//          paper grows and the text stays, so the whole list fits. Under 720 rows the smooth letters are large for
//          the paper: their rows stand closer.
//          The subtitle's pixel (render/Subtitle.h) is rounded to the nearest instead, so from 900 to 1079 rows the
//          page's text is a size smaller than the subtitle's (2 against 3).
// List:    one row of names beside each heading, more rows where they do not fit the width, in the largest letters with which the
//          whole list is on its sheet (Roll). A saved name keeps its place and its letters; a red ring is drawn round it
//          over fade_seconds the first time the list is shown with it, and stands from then on.
// Knows:   the line of help when stuck (DESIGN 10.9) between the title and the facts, wrapped to the paper's width;
//          one row is kept when help has no line, so that the facts move only when the line grows past a row (help
//          changes only on progress, never while the notebook is open); each fact wrapped to its column, its rows
//          kept together, two cells in; a pencil dot before an unseen one (OnSheet: the facts in sight, for
//          pages::Pages::Seen). Facts past the last column
//          run on to the next sheet of the page: Arrange places the sheet Shown::sheet names and counts the sheets,
//          and Turn leads through them before the next page.
// Album:   5 by 2 instant photos (the paper of render/Subtitle.h's card), the number on the paper below, underlined in
//          red once the photo was entered. A photo with no picture yet is a flat colour, light for noon and
//          amber for the evening. A turned photo shows its back: plain paper and the
//          line in pencil.
// Map:     the paper and the tabs; the map view draws into `content`, the whole paper (its tab is its title).
// Lines a page cannot hold are counted in `hidden`: the list's past its one sheet (the checks hold it to 0 for
// data/lost.tsv), a fact longer than a whole column (that fact alone; the facts after it go on).
// Space:   screen pixels, (0, 0) the top left, +y down (render/OverlayBatch.h).
// Plain C++, no Windows: the layout is tested without a window (tests/test_pages.cpp).
#pragma once

#include "core/Config.h"
#include "core/Text.h"
#include "render/Hud.h"
#include "render/OverlayBatch.h"
#include "render/PaperInk.h"
#include "render/Subtitle.h"
#include "scene/NotebookPages.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <string>
#include <utility>
#include <vector>

namespace dl::notepage
{

using ink::Paper;
using ink::Pencil;
using subtitle::Box;

/// The numbers of [notebook] in the config (first guesses, TUNE by eye).
struct NotebookSettings
{
    float height = 0.86f;      ///< 0.8 .. 1: the paper's height, of the window's
    float aspect = 1.55f;      ///< 0.8 .. 2: the paper's width over its height (narrower when the window is)
    float fadeSeconds = 1.5f;  ///< 0.2 .. 10: how long a saved name takes to fade
    int columns = 2;           ///< 2 .. 4: the columns of the facts
};

inline float SettingClamp(float v, float lo, float hi, float fallback)
{
    return std::isfinite(v) ? std::clamp(v, lo, hi) : fallback;
}

inline NotebookSettings Sanitize(const NotebookSettings& in)
{
    const NotebookSettings d{};
    NotebookSettings s;
    // WHY 0.8 at least: the list of data/lost.tsv has one sheet and must fit it whole (tests/test_pages.cpp TestListFits)
    s.height = SettingClamp(in.height, 0.8f, 1.0f, d.height);
    s.aspect = SettingClamp(in.aspect, 0.8f, 2.0f, d.aspect);
    s.fadeSeconds = SettingClamp(in.fadeSeconds, 0.2f, 10.0f, d.fadeSeconds);
    s.columns = std::clamp(in.columns, 2, 4);
    return s;
}

inline NotebookSettings ReadNotebookSettings(const Config& c)
{
    const NotebookSettings d{};
    NotebookSettings s;
    s.height = c.GetFloat("notebook", "height", d.height);
    s.aspect = c.GetFloat("notebook", "aspect", d.aspect);
    s.fadeSeconds = c.GetFloat("notebook", "fade_seconds", d.fadeSeconds);
    s.columns = c.GetInt("notebook", "columns", d.columns);
    return Sanitize(s);
}

/// One row of text on a page of lines (the list, the facts).
struct Placed
{
    Box box;              ///< the row's text
    std::string text;     ///< as drawn
    std::size_t line = 0; ///< its line in Shown::list or Shown::facts
    bool first = true;    ///< the first row of its line (the pencil dot stands before it)
};

/// One photo of the album.
struct Card
{
    Box card;  ///< the paper
    Box photo; ///< the picture, a square
    Box label; ///< the place and the hour on the paper below the picture
    float labelScale = 1.0f; ///< of the word under the picture
    std::vector<std::string> back; ///< the rows of its back
    float backTop = 0.0f;          ///< the first row's top
};

/// Every box of one page.
struct Layout
{
    float width = 0.0f;
    float height = 0.0f;
    float lineScale = 1.0f;  ///< OverlayBatch's scale of the title, the tabs, the names, the facts and the photos' numbers
    float smallScale = 1.0f; ///< of the photos' backs
    float listScale = 1.0f;  ///< of the list, as large as its sheet allows
    float rowHeight = 0.0f;  ///< from one row's top to the next one's
    float columnWidth = 0.0f;
    float rulesFrom = 0.0f;  ///< the first printed rule of the paper, under the page's first row
    float rulesApart = 0.0f; ///< from one rule to the next; 0: a page without (the map)
    Box page;
    Box tabs[pages::kPageCount];
    Box title;
    Box help;    ///< the rows of help when stuck, on the page of what she knows only (empty elsewhere)
    std::vector<std::string> helpRows; ///< the line of help when stuck, or what she is about on the list, wrapped to `help`'s width
    float helpScale = 1.0f; ///< of that line: larger where it fits: it was read as a caption of the names
    Box content; ///< where the page's lines, photos or map go
    std::vector<Placed> rows;
    std::vector<Card> cards;
    std::size_t hidden = 0; ///< lines that did not fit
    int sheets = 1;         ///< the sheets the page's lines take (only the facts take more than one)
};

/// A page and its sheet, where a turn leads.
struct Turned
{
    pages::Page page = pages::Page::List;
    int sheet = 0;
};

// The shadows lift the paper off the dimmed view and the photos off the paper. UNITS: of the window's height, 9 and 4 pixels at 1080.
inline constexpr float kPageShadow = 9.0f / 1080.0f;  ///< to the right and down. TUNE
inline constexpr float kPhotoShadow = 4.0f / 1080.0f; ///< TUNE
inline constexpr float kPageShadowAlpha = 0.30f;      ///< TUNE
inline constexpr float kPhotoShadowAlpha = 0.18f;     ///< TUNE
inline constexpr float kRuleBelow = 5.0f; ///< UNITS: font pixels (3 screen pixels at 1080) from the title to the rule under it, one thick. TUNE
inline constexpr float kRuleAlpha = 0.35f; ///< TUNE

constexpr int kHoles = 9; ///< of the binding, down the left edge of a page. TUNE

/// The photos of the album in a row, and its rows.
constexpr int kAlbumColumns = 5;
constexpr int kAlbumRows = 2;

namespace detail
{

/// The gap between two columns of `l`'s content.
inline float ColumnGap(const Layout& l)
{
    return std::round(l.content.w * 0.05f);
}

/// The width of each of `columns` columns of `l`'s content.
inline float ColumnWidth(const Layout& l, int columns)
{
    const float n = static_cast<float>(columns);
    return std::floor((l.content.w - ColumnGap(l) * (n - 1.0f)) / n);
}

/// The rows of text that a column of `l`'s content holds.
inline int RowsIn(const Layout& l)
{
    return std::max(1, static_cast<int>(std::floor((l.content.h - OverlayBatch::TextHeight(l.lineScale)) / l.rowHeight)) + 1);
}

/// Lays the lines of a page down the columns of `l` (l.columnWidth set): `rows[i]` the rows of line i, `with[i]`
/// how many rows after line i stay in its column (1 for a heading), `indent` from the column's edge. With `more`, the lines past the last
/// column run on to the first column of a next sheet, and only the rows of `sheet` are placed; without it the page
/// has one sheet and the lines past it are hidden. A line longer than a whole column is hidden alone.
inline void Flow(Layout& l, int columns, const std::vector<std::vector<std::string>>& rows,
                 const std::vector<int>& with, float indent, bool more, int sheet)
{
    const float gap = ColumnGap(l);
    const float lineHeight = OverlayBatch::TextHeight(l.lineScale);
    const int perColumn = RowsIn(l);
    int at = 0; // the sheet the lines have reached
    int column = 0;
    int used = 0;
    for (std::size_t i = 0; i < rows.size(); ++i)
    {
        const int n = static_cast<int>(rows[i].size());
        const int need = n + with[i];
        if (need > perColumn)
        {
            ++l.hidden; // longer than a whole column: no column of any sheet holds it, and the lines after it go on
            continue;
        }
        if (used > 0 && used + need > perColumn)
        {
            ++column;
            used = 0;
        }
        if (column >= columns && more)
        {
            ++at;
            column = 0;
        }
        if (column >= columns)
        {
            l.hidden += rows.size() - i; // this line and every one after it, over the too-tall ones skipped before
            return;
        }
        l.sheets = at + 1;
        const float x = l.content.x + static_cast<float>(column) * (l.columnWidth + gap) + indent;
        for (int r = 0; r < n && at == sheet; ++r)
        {
            Placed p;
            p.text = rows[i][static_cast<std::size_t>(r)];
            p.box = {x, l.content.y + static_cast<float>(used + r) * l.rowHeight,
                     OverlayBatch::TextWidth(p.text.c_str(), l.lineScale), lineHeight};
            p.line = i;
            p.first = r == 0;
            l.rows.push_back(p);
        }
        used += n;
    }
}

/// The cells of a row of text `width` pixels wide at `scale`, at least 4.
inline std::size_t CellsIn(float width, float scale)
{
    return static_cast<std::size_t>(std::max(4.0f, std::floor(width / OverlayBatch::CellWidth(scale))));
}

/// Lays the list: each heading at the left edge, its names in rows beside it, `row` in letters. One distance for all rows: they stand on the rules.
/// False when a line did not fit; those are counted in `hidden`.
/// WHY not one name under the other: the names stood in the letters of the facts, half of the paper stayed empty, and in blind reviews of a filmed run the page was passed over.
inline bool Roll(Layout& l, const std::vector<pages::ListLine>& list, float scale, float row)
{
    const float letter = OverlayBatch::TextHeight(scale);
    float headings = 0.0f; // the widest of the groups that need the width: those of more than one name
    float names = 0.0f;
    for (std::size_t i = 0; i < list.size(); ++i)
    {
        if (!list[i].heading)
        {
            names = std::max(names, OverlayBatch::TextWidth(list[i].text.c_str(), scale));
        }
        else if (i + 2 < list.size() && !list[i + 1].heading && !list[i + 2].heading)
        {
            headings = std::max(headings, OverlayBatch::TextWidth(text::Say(list[i].text.c_str()), scale));
        }
    }
    const float left = headings + 1.2f * letter;
    const float cell = names + 1.1f * letter; // room for the rings of two neighbours
    const int across = std::max(1, static_cast<int>(std::floor((l.content.w - left + 0.6f * letter) / cell)));
    l.rows.clear();
    l.hidden = 0;
    l.listScale = scale;
    l.rulesApart = std::round(row * letter);
    l.rulesFrom = l.content.y + std::round(0.5f * (letter + l.rulesApart));
    l.columnWidth = l.content.w;
    float y = l.content.y;
    int in = 0; // the names of this group so far, and the columns its heading takes
    for (std::size_t i = 0; i < list.size(); ++i)
    {
        const bool heading = list[i].heading;
        const std::string word = heading ? text::Say(list[i].text.c_str()) : list[i].text;
        if (heading)
        {
            y += i > 0 ? std::round(row * letter) : 0.0f;
            // WHY: one long heading of a single name took a column of names from every group, and with it a row from the photo of the ending
            in = std::max(0, static_cast<int>(std::ceil((OverlayBatch::TextWidth(word.c_str(), scale) + 0.6f * letter - left) / cell)));
        }
        else if (in > 0 && in % across == 0)
        {
            y += std::round(row * letter);
        }
        const float x = heading ? l.content.x : std::round(l.content.x + left + static_cast<float>(in++ % across) * cell);
        const Box box{x, y, OverlayBatch::TextWidth(word.c_str(), scale), letter};
        if (box.Bottom() > l.content.Bottom() || box.Right() > l.content.Right())
        {
            ++l.hidden;
            continue;
        }
        l.rows.push_back({box, word, i, true});
    }
    return l.hidden == 0;
}

} // namespace detail

/// The boxes of `shown` in a window of `width` x `height`; `help` the line over the page (empty: none): on the list what she is
/// about (scene/Aims.h), on the page of what she knows the help when stuck (scene/Help.h).
inline Layout Arrange(float width, float height, const NotebookSettings& settings, const pages::Shown& shown,
                      const std::string& help = std::string())
{
    const NotebookSettings s = Sanitize(settings);
    Layout l;
    l.width = width;
    l.height = height;
    // a font pixel: one screen pixel for each full 360 rows (2 at 720 to 1079, 3 at 1080); the small text about 0.6
    // of it. Rounded down: at 360 rows a pixel the list of data/lost.tsv fits (15 rows of dots a column), and above that
    // the paper only grows.
    const float pixel = std::max(1.0f, std::floor(height / 360.0f));
    l.lineScale = subtitle::ScaleFor(pixel);
    l.smallScale = subtitle::ScaleFor(std::max(1.0f, std::round(pixel * 0.6f)));
    const float lineHeight = OverlayBatch::TextHeight(l.lineScale);
    const bool raised = lineHeight > 12.0f * pixel; // a smooth letter larger than the window asks for: its rows are closer
    l.rowHeight = std::round(lineHeight * (raised ? 1.2f : 1.35f));
    const float cell = OverlayBatch::CellWidth(l.lineScale);

    // the paper and the tabs, one group centred
    l.page.h = std::round(height * s.height);
    const float pad = std::max(2.0f, std::round(l.page.h * 0.015f)); // round a tab's word
    float tabWord = 0.0f;
    for (int p = 0; p < pages::kPageCount; ++p)
    {
        const char* word = text::Say(pages::TabWord(static_cast<pages::Page>(p)));
        tabWord = std::max(tabWord, OverlayBatch::TextWidth(word, l.lineScale));
    }
    const float tabW = std::round(tabWord + 2.0f * pad);
    l.page.w = std::round(std::min(l.page.h * s.aspect, width * 0.94f - tabW));
    l.page.x = std::max(0.0f, std::round((width - l.page.w - tabW) * 0.5f));
    l.page.y = std::round((height - l.page.h) * 0.25f); // over the middle: the strip of the keys stands under it
    const float margin = std::round(l.page.h * 0.07f);
    const float tabH = std::round(l.page.h * 0.14f);
    const float tabGap = std::round(l.page.h * 0.02f);
    for (int p = 0; p < pages::kPageCount; ++p)
    {
        l.tabs[p] = {l.page.Right(), l.page.y + margin + static_cast<float>(p) * (tabH + tabGap), tabW, tabH};
    }

    const char* title = text::Say(pages::Title(shown.page));
    l.title = {l.page.x + margin, l.page.y + margin, OverlayBatch::TextWidth(title, l.lineScale), lineHeight};
    l.content.x = l.page.x + margin;
    l.content.y = l.title.Bottom() + std::round(l.rowHeight * 0.8f);
    if (shown.page == pages::Page::Knows || (shown.page == pages::Page::List && !help.empty())) // the line's rows, as far below the title as the page below them
    {
        const float helpW = l.page.w - 2.0f * margin;
        const float larger = subtitle::ScaleFor(1.3f * pixel);
        const bool fits = OverlayBatch::TextWidth(help.c_str(), larger) <= helpW; // in one row: a second one takes the room of the names
        l.helpScale = fits ? larger : l.lineScale;
        l.helpRows = help.empty() ? std::vector<std::string>() : WrapText(help, detail::CellsIn(helpW, l.helpScale));
        const float extra = static_cast<float>(std::max<std::size_t>(l.helpRows.size(), 1) - 1);
        l.help = {l.content.x, l.content.y, helpW, OverlayBatch::TextHeight(l.helpScale) + extra * l.rowHeight};
        l.content.y = l.help.Bottom() + std::round(l.rowHeight * 0.8f);
    }
    l.content.w = l.page.w - 2.0f * margin;
    l.content.h = l.page.Bottom() - margin - l.content.y;
    l.columnWidth = detail::ColumnWidth(l, s.columns);
    l.rulesApart = l.rowHeight;
    l.rulesFrom = l.content.y + std::round(0.5f * (lineHeight + l.rowHeight));

    if (shown.page == pages::Page::Map)
    {
        l.title = {l.page.x, l.page.y, 0.0f, 0.0f};
        l.content = l.page;
        l.rulesApart = 0.0f;
    }
    else if (shown.page == pages::Page::List)
    {
        // the largest letters with which the whole list is on its sheet
        for (float size = std::round(1.7f * pixel); size > pixel; size -= 1.0f)
        {
            if (detail::Roll(l, shown.list, subtitle::ScaleFor(size), 1.75f))
            {
                return l;
            }
        }
        detail::Roll(l, shown.list, l.lineScale, 1.35f);
    }
    else if (shown.page == pages::Page::Knows)
    {
        const std::size_t cells = detail::CellsIn(l.columnWidth - 2.0f * cell, l.lineScale); // two cells in
        std::vector<std::vector<std::string>> rows;
        std::vector<int> with;
        for (const pages::FactLine& f : shown.facts)
        {
            rows.push_back(subtitle::WrapEven(f.text, cells)); // even rows: no single letter is left on the last one
            if (f.heading && rows.size() > 1)
            {
                rows.back().insert(rows.back().begin(), std::string()); // a part stands apart from the one before
            }
            with.push_back(f.heading ? 1 : 0); // a heading stays with its first line
        }
        // the last part, what is done with, stays whole where a column holds it: its end alone at the head of the next one was read as something open
        const auto last = std::find_if(shown.facts.rbegin(), shown.facts.rend(), [](const pages::FactLine& f) { return f.heading; });
        if (last != shown.facts.rend())
        {
            const std::size_t head = static_cast<std::size_t>(shown.facts.rend() - last) - 1;
            std::size_t whole = 0;
            for (std::size_t i = head; i < rows.size(); ++i)
            {
                whole += rows[i].size();
            }
            with[head] = whole <= static_cast<std::size_t>(detail::RowsIn(l)) ? static_cast<int>(whole - rows[head].size()) : with[head];
        }
        detail::Flow(l, s.columns, rows, with, 2.0f * cell, true, shown.sheet);
        if (shown.sheet >= l.sheets)
        {
            // the open sheet is past the last (a taller window, where the facts need fewer sheets): the last is placed
            const int lastSheet = l.sheets - 1;
            l.rows.clear();
            l.hidden = 0;
            l.sheets = 1;
            detail::Flow(l, s.columns, rows, with, 2.0f * cell, true, lastSheet);
        }
        for (Placed& p : l.rows) // a heading at the column's edge, its lines two cells in
        {
            p.box.x -= shown.facts[p.line].heading ? 2.0f * cell : 0.0f;
        }
    }
    else if (shown.page == pages::Page::Album)
    {
        const float gap = std::round(l.content.h * 0.03f);
        const float across = static_cast<float>(kAlbumColumns);
        const float down = static_cast<float>(kAlbumRows);
        const float byHeight = (l.content.h - gap * (down - 1.0f)) / down;
        const float byWidth = (l.content.w - gap * (across - 1.0f)) / across / subtitle::kCardAspect;
        const float cardH = std::floor(std::min(byHeight, byWidth));
        const float cardW = std::floor(cardH * subtitle::kCardAspect);
        const float gridW = cardW * across + gap * (across - 1.0f);
        const float gridH = cardH * down + gap * (down - 1.0f);
        const float left = l.content.x + std::round((l.content.w - gridW) * 0.5f);
        const float top = l.content.y + std::round((l.content.h - gridH) * 0.5f);
        const float smallHeight = OverlayBatch::TextHeight(l.smallScale);
        const float backRow = std::round(smallHeight * 1.35f);
        for (std::size_t i = 0; i < shown.album.size(); ++i)
        {
            const int col = static_cast<int>(i) % kAlbumColumns;
            const int row = static_cast<int>(i) / kAlbumColumns;
            Card c;
            c.card = {left + static_cast<float>(col) * (cardW + gap), top + static_cast<float>(row) * (cardH + gap),
                      cardW, cardH};
            const float border = std::round(cardW * 0.06f); // the paper at the sides and the top
            c.photo = {c.card.x + border, c.card.y + border, cardW - 2.0f * border, cardW - 2.0f * border};
            // a word that is wider than the card at the page's size is written small
            const std::string& label = shown.album[i].label;
            c.labelScale = OverlayBatch::TextWidth(label.c_str(), l.lineScale) > cardW * 0.9f ? l.smallScale : l.lineScale;
            const float labelW = OverlayBatch::TextWidth(label.c_str(), c.labelScale);
            const float labelH = OverlayBatch::TextHeight(c.labelScale);
            const float paper = c.card.Bottom() - c.photo.Bottom(); // the wide paper below the picture
            c.label = {std::round(c.card.x + (cardW - labelW) * 0.5f),
                       std::round(c.photo.Bottom() + (paper - labelH) * 0.5f), labelW, labelH};
            c.back = WrapText(shown.album[i].back, detail::CellsIn(cardW * 0.84f, l.smallScale));
            const float backH = c.back.empty() ? 0.0f : smallHeight + backRow * static_cast<float>(c.back.size() - 1);
            c.backTop = std::round(c.card.y + (cardH - backH) * 0.5f);
            l.cards.push_back(c);
        }
    }
    return l;
}

/// The facts `layout` places on its sheet of `shown`, for pages::Pages::Seen: only these were in sight, so a fact on
/// another sheet keeps its pencil dot. Empty on the other pages.
inline std::vector<std::string> OnSheet(const Layout& layout, const pages::Shown& shown)
{
    std::vector<std::string> out;
    for (const Placed& p : layout.rows)
    {
        if (shown.page == pages::Page::Knows && p.first && p.line < shown.facts.size() && !shown.facts[p.line].heading)
        {
            out.push_back(shown.facts[p.line].fact);
        }
    }
    return out;
}

/// Where a turn of the notebook leads from `shown`, laid out as `layout`: `step` +1 on, -1 back. On goes through the
/// page's sheets first, then to the next page; back goes to the sheet before, then to the page before (its first
/// sheet). The first and the last page turn no further, and a step of 0 stays. A sheet past the page's last (the
/// window grew taller since it was opened) counts as the last, as Arrange places it. The keys that turn are the
/// game's (render/Book.h).
inline Turned Turn(const pages::Shown& shown, const Layout& layout, int step)
{
    const int page = static_cast<int>(shown.page);
    const int sheet = std::min(shown.sheet, layout.sheets - 1);
    if (step > 0)
    {
        if (sheet + 1 < layout.sheets)
        {
            return {shown.page, sheet + 1};
        }
        if (page + 1 < pages::kPageCount)
        {
            return {static_cast<pages::Page>(page + 1), 0};
        }
    }
    else if (step < 0)
    {
        if (sheet > 0)
        {
            return {shown.page, sheet - 1};
        }
        if (page > 0)
        {
            return {static_cast<pages::Page>(page - 1), 0};
        }
    }
    return {shown.page, sheet};
}

/// The largest place of a photo at the lower right of the list that covers no name and no ring round one, a little over the page's edge as a
/// thing laid down by hand: under one of the rows and right of all the rows after it.
inline Box BareCorner(const Layout& layout)
{
    const float letter = OverlayBatch::TextHeight(layout.listScale);
    const float right = layout.page.Right() + 0.08f * layout.page.w;
    const float bottom = layout.page.Bottom() + 0.02f * layout.page.h;
    Box best{right, bottom, 0.0f, 0.0f};
    float left = layout.content.x;
    for (auto row = layout.rows.rbegin(); row != layout.rows.rend(); ++row) // from the last row up: each one narrows the place and lets it reach higher
    {
        const float top = row->box.y + 1.2f * letter; // under this row
        const Box place{left, top, right - left, bottom - top};
        if (std::min(place.h, place.w / subtitle::kCardAspect) > std::min(best.h, best.w / subtitle::kCardAspect))
        {
            best = place;
        }
        left = std::max(left, row->box.x + OverlayBatch::TextWidth(row->text.c_str(), layout.listScale) + 0.6f * letter);
    }
    return best;
}

/// A red ring drawn by hand round a word `w` wide and `h` high about (x, y), `part` (0 .. 1) of its way round: it starts at the upper
/// right and ends a little outside its beginning, as a pencil does.
inline void DrawRing(OverlayBatch& batch, float x, float y, float w, float h, float part, float thick, float alpha)
{
    constexpr int kSides = 28;
    constexpr float kTurn = 6.6f; // UNITS: radians: a little more than once round
    const auto at = [&](float t)
    {
        const float angle = -0.9f - kTurn * t;
        const float out = 1.0f + 0.07f * t;
        return std::pair<float, float>{x + 0.5f * w * out * std::cos(angle), y + 0.5f * h * out * std::sin(angle)};
    };
    for (int i = 0; i < kSides; ++i)
    {
        const float from = static_cast<float>(i) / kSides;
        const float to = std::min(static_cast<float>(i + 1) / kSides, part);
        if (to <= from)
        {
            break;
        }
        const auto a = at(from);
        const auto b = at(to);
        batch.AddLine(a.first, a.second, b.first, b.second, thick, ink::Red(0.95f * alpha));
    }
}

/// The shadow of `paper`, `by` pixels to the right and down: drawn before the paper.
inline void DrawShadow(OverlayBatch& batch, const Box& paper, float by, float alpha)
{
    batch.AddRect(paper.x + by, paper.y + by, paper.w, paper.h, {0.0f, 0.0f, 0.0f, alpha});
}

/// `layout` moved down by `by` pixels, everything on it: a page on its way into the picture.
inline Layout Lowered(Layout layout, float by)
{
    layout.page.y += by;
    layout.title.y += by;
    layout.content.y += by;
    layout.help.y += by;
    layout.rulesFrom += by;
    for (Box& tab : layout.tabs)
    {
        tab.y += by;
    }
    for (Placed& row : layout.rows)
    {
        row.box.y += by;
    }
    for (Card& card : layout.cards)
    {
        card.card.y += by;
        card.photo.y += by;
        card.label.y += by;
        card.backTop += by;
    }
    return layout;
}

/// The page of `layout` (arranged for `shown`; a row or a photo `shown` no longer has is skipped) into `batch`,
/// `seconds` after it was shown; `turned` the photo of the album shown by its back (-1: none). The line of help is the
/// one Arrange was given.
inline void Draw(OverlayBatch& batch, const Layout& layout, const pages::Shown& shown, float seconds,
                 const NotebookSettings& settings, int turned)
{
    const NotebookSettings s = Sanitize(settings);
    const float pageShadow = std::round(layout.height * kPageShadow);
    DrawShadow(batch, layout.page, pageShadow, kPageShadowAlpha);
    for (const Box& tab : layout.tabs)
    {
        DrawShadow(batch, tab, pageShadow, kPageShadowAlpha); // right of the page's own and apart from each other: no shadow lies on another
    }
    for (int p = 0; p < pages::kPageCount; ++p)
    {
        const Box& t = layout.tabs[p];
        const bool open = static_cast<pages::Page>(p) == shown.page; // the open page's tab is of its own paper
        batch.AddRect(t.x, t.y, t.w, t.h, Paper(open ? 1.0f : 0.86f));
        const char* word = text::Say(pages::TabWord(static_cast<pages::Page>(p)));
        const float wordX = std::round(t.x + (t.w - OverlayBatch::TextWidth(word, layout.lineScale)) * 0.5f);
        const float wordY = std::round(t.y + (t.h - OverlayBatch::TextHeight(layout.lineScale)) * 0.5f);
        batch.AddText(wordX, wordY, layout.lineScale, word, Pencil(open ? 1.0f : 0.75f));
    }
    const Box& pg = layout.page;
    batch.AddRect(pg.x, pg.y, pg.w, pg.h, Paper(1.0f));
    if (layout.rulesApart > 0.0f)
    {
        for (float y = layout.rulesFrom; y < pg.Bottom() - 0.5f * layout.rulesApart; y += layout.rulesApart)
        {
            batch.AddRect(pg.x, y, pg.w, 1.0f, ink::Rule(0.55f));
        }
    }
    if (shown.page != pages::Page::Map)
    {
        // the holes of the binding along its left edge: the dark behind shows through. On whole pixels, as all of the page
        const float radius = std::round(0.011f * pg.h);
        const float x = std::round(pg.x + 0.028f * pg.h);
        for (int k = 0; k < kHoles; ++k)
        {
            const float y = std::round(pg.y + pg.h * (static_cast<float>(k) + 0.5f) / static_cast<float>(kHoles));
            for (float row = -radius; row < radius; row += 1.0f)
            {
                const float half = std::round(std::sqrt(std::max(0.0f, radius * radius - (row + 0.5f) * (row + 0.5f))));
                batch.AddRect(x - half, y + row, 2.0f * half, 1.0f, {0.24f, 0.23f, 0.24f, 1.0f});
            }
        }
        batch.AddText(layout.title.x, layout.title.y, layout.lineScale, text::Say(pages::Title(shown.page)), Pencil(1.0f));
        const float pixel = std::max(1.0f, subtitle::DotSize(layout.lineScale));
        batch.AddRect(layout.content.x, layout.title.Bottom() + kRuleBelow * pixel, layout.content.w, pixel, Pencil(kRuleAlpha));
    }

    for (std::size_t r = 0; r < layout.helpRows.size(); ++r)
    {
        batch.AddText(layout.help.x, layout.help.y + static_cast<float>(r) * layout.rowHeight, layout.helpScale, layout.helpRows[r].c_str(),
                      Pencil(1.0f));
    }
    if (!layout.helpRows.empty()) // what she is about, on both pages in the same way
    {
        const float stroke = std::max(1.0f, subtitle::DotSize(layout.helpScale));
        const float under = std::round(layout.help.Bottom() + stroke);
        batch.AddRect(layout.help.x, under, std::round(OverlayBatch::TextWidth(layout.helpRows.back().c_str(), layout.helpScale)), std::round(stroke),
                      Pencil(0.8f)); // not in red: a red ring on the list is for who came home
    }

    if (shown.page == pages::Page::List)
    {
        const float faded = std::clamp(seconds / s.fadeSeconds, 0.0f, 1.0f);
        for (const Placed& p : layout.rows)
        {
            if (p.line >= shown.list.size()) // a layout arranged before the last Show: a line no longer there
            {
                continue;
            }
            const pages::ListLine& line = shown.list[p.line];
            const float saved = line.heading || line.ink == pages::Ink::Lost ? 0.0f : line.ink == pages::Ink::Fading ? faded : 1.0f;
            batch.AddText(p.box.x, p.box.y, layout.listScale, p.text.c_str(), Pencil(line.heading ? 0.75f : 1.0f));
            if (saved > 0.0f) // a red ring round who came home, as on the strip of render/SavedNames.h, and the name still there to be read
            {
                const float own = OverlayBatch::TextWidth(p.text.c_str(), layout.listScale);
                const float letter = OverlayBatch::TextHeight(layout.listScale);
                DrawRing(batch, p.box.x + 0.5f * own, p.box.y + 0.5f * letter, own + 0.9f * letter, 1.16f * letter, saved,
                         std::max(1.0f, 0.8f * subtitle::DotSize(layout.listScale)), 1.0f);
            }
        }
    }
    else if (shown.page == pages::Page::Knows)
    {
        const float dot = 3.0f * subtitle::DotSize(layout.lineScale);
        const float cell = OverlayBatch::CellWidth(layout.lineScale);
        for (const Placed& p : layout.rows)
        {
            if (p.line >= shown.facts.size()) // as on the list
            {
                continue;
            }
            if (shown.facts[p.line].heading) // underlined across its column
            {
                if (p.text.empty())
                {
                    continue; // the space over it
                }
                const float rule = std::max(1.0f, 0.5f * subtitle::DotSize(layout.lineScale));
                const float under = p.box.y + std::round(0.5f * (p.box.h + layout.rulesApart)); // over the printed rule of its row
                batch.AddText(p.box.x, p.box.y, layout.lineScale, p.text.c_str(), Pencil(1.0f));
                batch.AddRect(p.box.x, under, layout.columnWidth, rule, Pencil(0.5f));
                continue;
            }
            if (p.first && shown.facts[p.line].dot) // new: a red dot
            {
                batch.AddRect(std::round(p.box.x - 1.5f * cell), std::round(p.box.y + (p.box.h - dot) * 0.5f), dot, dot, ink::Red(1.0f));
            }
            else if (p.first) // a dash: where one thing ends and the next begins
            {
                const float thick = std::max(1.0f, std::round(0.25f * dot));
                batch.AddRect(std::round(p.box.x - 1.6f * cell), std::round(p.box.y + (p.box.h - thick) * 0.5f), std::round(cell), thick, Pencil(0.6f));
            }
            const bool struck = shown.facts[p.line].struck;
            batch.AddText(p.box.x, p.box.y, layout.lineScale, p.text.c_str(), Pencil(struck || shown.facts[p.line].settled ? 0.62f : 0.9f));
            if (struck)
            {
                const float stroke = std::max(1.0f, subtitle::DotSize(layout.lineScale));
                batch.AddRect(p.box.x, std::round(p.box.y + 0.5f * (OverlayBatch::TextHeight(layout.lineScale) - stroke)),
                              OverlayBatch::TextWidth(p.text.c_str(), layout.lineScale), stroke, Pencil(0.8f));
            }
        }
    }
    else if (shown.page == pages::Page::Album)
    {
        const float line = std::max(1.0f, subtitle::DotSize(layout.smallScale)); // a pencil stroke
        const float backRow = std::round(OverlayBatch::TextHeight(layout.smallScale) * 1.35f);
        const float photoShadow = std::round(layout.height * kPhotoShadow);
        for (std::size_t i = 0; i < layout.cards.size() && i < shown.album.size(); ++i)
        {
            const Card& c = layout.cards[i];
            DrawShadow(batch, c.card, photoShadow, kPhotoShadowAlpha);
            batch.AddRect(c.card.x, c.card.y, c.card.w, c.card.h, {0.97f, 0.96f, 0.92f, 1.0f}); // the photo's paper
            if (static_cast<int>(i) == turned)
            {
                for (std::size_t r = 0; r < c.back.size(); ++r)
                {
                    const float w = OverlayBatch::TextWidth(c.back[r].c_str(), layout.smallScale);
                    batch.AddText(std::round(c.card.x + (c.card.w - w) * 0.5f),
                                  c.backTop + backRow * static_cast<float>(r), layout.smallScale, c.back[r].c_str(),
                                  Pencil(0.9f));
                }
                continue;
            }
            const bool noon = !shown.album[i].id.empty() && shown.album[i].id[0] == 'N';
            const OverlayColor picture =
                noon ? OverlayColor{0.78f, 0.76f, 0.66f, 1.0f} : OverlayColor{0.80f, 0.56f, 0.40f, 1.0f};
            if (shown.album[i].picture.empty())
            {
                batch.AddRect(c.photo.x, c.photo.y, c.photo.w, c.photo.h, picture);
            }
            else
            {
                batch.AddPicture(c.photo.x, c.photo.y, c.photo.w, c.photo.h, shown.album[i].picture);
            }
            batch.AddText(c.label.x, c.label.y, c.labelScale, shown.album[i].label.c_str(), Pencil(0.9f));
            if (shown.album[i].entered) // underlined in red pencil. Rejected: a frame round it, which was wider than the photo
            {
                ink::AddUnderline(batch, c.label.x, c.label.Bottom() + line, c.label.w, line, 1.0f);
            }
        }
    }
}

} // namespace dl::notepage
