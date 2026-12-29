// MenuScreen.h - the title menu and the pause menu on the screen (scene/Menu.h).
// Layout:  Arrange works out every box from the window's size and the menu as it stands; Draw puts them into the
//          overlay. The rows are one column, starting at [menu] top of the window's height (higher when the last row
//          would end below the window), at the left of the window on every screen; the cursor is a small square left of
//          its row, and the row it is on is warm, the others grey. A settings row has its bar right of the words: one square a step, the
//          steps up to the value lit; a switch has its two words there, the one that holds in a pencil frame. Over the rows of the title stands the name of the game. Sizes follow the window's height as the subtitle's do
//          (render/Subtitle.h), so a window of any size shows about the same picture: a font pixel is a whole number
//          of screen pixels, round(height / 360), so the text's share of the height steps between those sizes.
// Behind:  the title over a view of the island (app/TownSessionMenu.cpp), dark at the left edge by [menu] title_dim and clear from
//          kFadeEnd on, so the words are read and the view is not dimmed; the pause over the game dimmed by [menu] pause_dim.
// Paper:   the pause and the settings are written in pencil on a ruled sheet of the notebook (Layout::sheet, render/PaperInk.h), the
//          row of the cursor underlined in red. The sheet gives the words the same contrast over a white sky and a black night.
//          Rejected: a darker picture under light words, because over the noon it had to hide the game and still read badly.
// Keys:    beside the rows of the pause, on a white sheet, stand the keys of the game (kKeys): each is taught once as it is first needed, and a player who
//          comes back days later finds them where the game is held. Rejected: a screen of its own behind one more row, because a
//          player who has forgotten the keys would have to look for it.
// Arrival: the title comes out of black, then its name, then its rows one after the other; the pause fades in at once. The functions
//          below give each part's share by the seconds since the menu was opened, and Draw is given those seconds. A choice and the
//          game after it go through black as well (kLeaveSeconds, kEnterSeconds: app/TownSessionMenu.cpp).
// Pointer: RowAt says which row a point of the window is on (the whole width of the column, no gap between two rows, so
//          the cursor never flickers), BarAt how much of a bar a click asks for.
// Space:   screen pixels, (0, 0) the top left, +y down (render/OverlayBatch.h).
// Plain C++, no Windows: the layout is tested without a window (tests/test_menu.cpp).
#pragma once

#include "core/Gamepad.h"
#include "core/Text.h"
#include "render/OverlayBatch.h"
#include "render/PaperInk.h"
#include "render/PhotoFan.h"
#include "render/Subtitle.h"
#include "scene/Menu.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <iterator>
#include <vector>

namespace dl::menuscreen
{

using subtitle::Box;

/// One row of a menu.
struct Row
{
    menu::Item item = menu::Item::NewGame;
    Box text;            ///< the words
    Box bar;             ///< the volume's squares together (w 0: not a volume)
    int lit = 0;         ///< the squares lit: the volume, or the camera distance's place in its range, in steps
    Box off;             ///< the first word of a switch (w 0: no switch)
    Box on;              ///< and the second
    bool switched = false; ///< the second holds
    bool enabled = true; ///< false: drawn faint, the cursor passes over it
};

/// Every box of one menu screen.
struct Layout
{
    float width = 0.0f;
    float height = 0.0f;
    float scale = 1.0f;     ///< OverlayBatch's scale of the words
    float rowHeight = 0.0f; ///< from one row's top to the next one's
    float square = 0.0f;    ///< the side of a volume's square
    float pitch = 0.0f;     ///< from one square's left to the next one's
    int steps = 0;          ///< the squares of a bar
    float behind = 1.0f;    ///< the alpha of the dark ground under the menu
    bool side = false;      ///< the ground fades to the right: the title
    float titleScale = 1.0f;
    Box title;  ///< the name of the game (w 0: not on this screen)
    Box cursor; ///< the square left of the cursor's row
    int cursorRow = 0; ///< that row, an index into `rows`: drawn warm
    Box sheet;  ///< the ruled paper under the rows (w 0: the title and the chapters, light words over the view)
    Box foot;   ///< the keys that change a setting, on its last row (w 0: none, or no room)
    Box column; ///< the cursor, the words and the bars of every row: where the pointer picks
    std::vector<Row> rows;
};

/// The name on the title (docs/DESIGN.md 14: not decided for good).
inline constexpr char kGameName[] = "DualLayer";

inline constexpr float kSideLeft = 0.09f; ///< the rows start here, of the window's width. TUNE
inline constexpr float kFadeEnd = 0.62f;  ///< the dark behind them ends here. TUNE
inline constexpr int kFadeStrips = 240;   ///< in so many strips: the steepest step is 0.8 * 1.5 / 0.65 / 240, under 1/130, no edge is seen (1/33 showed)
inline constexpr float kFadeFrom = 0.35f;  ///< of the fade: full up to here, so that the bars of the settings lie on dark ground. TUNE

// UNITS: seconds since the menu was opened, all of them. TUNE by eye.
inline constexpr float kBlackSeconds = 1.2f;    ///< the black over the view of the title goes in this time
inline constexpr float kNameFrom = 0.5f;        ///< the name of the game begins to show
inline constexpr float kNameSeconds = 0.6f;     ///< and takes so long
inline constexpr float kRowsFrom = 0.9f;        ///< the first row begins to show
inline constexpr float kRowSeconds = 0.35f;     ///< each row takes so long
inline constexpr float kRowAfterRow = 0.07f;    ///< and begins so long after the one above it
inline constexpr float kTitleSeconds = kRowsFrom + 4.0f * kRowAfterRow + kRowSeconds; ///< the title is there with its five rows
inline constexpr float kPauseSeconds = 0.15f;   ///< the pause, its dark and its words together
inline constexpr float kArrived = 60.0f;        ///< long after all of it: the menu as it stays
inline constexpr float kLeaveSeconds = 0.5f;    ///< to black after a choice that ends the session
inline constexpr float kEnterSeconds = 0.6f;    ///< out of black as the game after it begins

/// How much of something is there `seconds` after the menu was opened that begins at `from` and takes `length`: 0 .. 1, smooth.
inline float Come(float seconds, float from, float length)
{
    return photofan::Ease((seconds - from) / length);
}

/// The black over the view of the title.
inline float BlackShare(const Layout& l, float seconds)
{
    return l.side ? 1.0f - Come(seconds, 0.0f, kBlackSeconds) : 0.0f;
}

/// The name of the game.
inline float NameShare(float seconds)
{
    return Come(seconds, kNameFrom, kNameSeconds);
}

/// Row `row` with its cursor and its bar; over the game all rows, the dark and the keys together.
inline float RowShare(const Layout& l, std::size_t row, float seconds)
{
    return l.side ? Come(seconds, kRowsFrom + kRowAfterRow * static_cast<float>(row), kRowSeconds) : Come(seconds, 0.0f, kPauseSeconds);
}

/// `color` with its alpha times `part`.
inline OverlayColor Faded(OverlayColor color, float part)
{
    color.a *= part;
    return color;
}

/// A key of the game and what it does: rows of data/text_ja.tsv.
struct KeyLine
{
    const char* key;
    const char* does;
};

inline constexpr KeyLine kKeys[] = {
    {"W A S D", "WALK"},
    {"Shift", "RUN"},
    {"Ctrl", "SLOW OR QUICK STEPS"},
    {"R", "BACK TO THE WAY"},
    {"WHEEL", "CAMERA DISTANCE"},
    {"E", "TALK, TAKE, TIE"},
    {"Q", "NOTEBOOK"},
    {"M", "MAP"},
    {"HOLD RIGHT BUTTON", "CAMERA"},
    {"LEFT BUTTON", "SHUTTER, CAMERA UP"},
    {"HOLD TAB", "BACK TO THE NIGHT"},
};
/// The list stands in three parts with a gap between them: what moves her, what she does, the camera. The first keys of the last two.
inline constexpr std::size_t kKeyParts[] = {5, 8};
/// The gaps over line `i`.
inline float KeyGapsOver(std::size_t i)
{
    return static_cast<float>(std::count_if(std::begin(kKeyParts), std::end(kKeyParts), [i](std::size_t first) { return i >= first; }));
}
inline constexpr float kKeyPartGap = 0.6f; ///< of a row. TUNE
inline constexpr std::size_t kKeysOfCamera = 3; ///< the last of them: told once she has the camera

/// The list of the keys beside the rows of `l`, `count` lines of kKeys from the top.
struct KeyList
{
    float keys = 0.0f; ///< the left edge of the keys
    float does = 0.0f; ///< and of what they do
    float top = 0.0f;
    float rowHeight = 0.0f;
    float scale = 1.0f;    ///< of the words: the menu's, or smaller where they would not fit beside its rows
    std::size_t count = 0; ///< 0: nothing is drawn
    Box all;               ///< the sheet it is written on
};

/// The list with its words at `scale`; no lines when there is no room for it.
inline KeyList ArrangeKeysAt(const Layout& l, bool camera, float scale)
{
    KeyList k;
    k.scale = scale;
    const std::size_t count = std::size(kKeys) - (camera ? 0 : kKeysOfCamera);
    float keysWidth = 0.0f;
    float doesWidth = 0.0f;
    for (std::size_t i = 0; i < count; ++i)
    {
        keysWidth = std::max(keysWidth, ink::KeycapWidth(pad::Say(kKeys[i].key), scale));
        doesWidth = std::max(doesWidth, OverlayBatch::TextWidth(text::Say(kKeys[i].does), scale));
    }
    const float cell = OverlayBatch::CellWidth(scale);
    const float width = keysWidth + 2.0f * cell + doesWidth;
    const float line = OverlayBatch::TextHeight(scale);
    const float edge = std::round(1.2f * line); // the paper round the list
    k.rowHeight = std::round(line * 1.7f);
    const float height = std::round(k.rowHeight * (static_cast<float>(count - 1) + kKeyPartGap * KeyGapsOver(count - 1))) + line;
    k.keys = std::round(l.width - width - edge - 3.0f * cell);
    k.does = std::round(k.keys + keysWidth + 2.0f * cell);
    k.top = std::round((l.height - height) * 0.5f);
    k.all = {k.keys - edge, k.top - edge, width + 2.0f * edge, height + 2.0f * edge};
    if (k.all.x < l.sheet.Right() + cell || k.all.y < 0.0f)
    {
        return {};
    }
    k.count = count;
    return k;
}

inline KeyList ArrangeKeys(const Layout& l, const menu::Menu& m, bool camera)
{
    KeyList k;
    // a font pixel stays a whole number of screen pixels, so the words step down by one at a time; a very narrow window has no list
    for (float pixel = std::max(1.0f, std::round(l.height / 360.0f)); m.Shown() == menu::Screen::Pause && k.count == 0 && pixel >= 1.0f; pixel -= 1.0f)
    {
        k = ArrangeKeysAt(l, camera, subtitle::ScaleFor(pixel));
    }
    return k;
}

/// The list, `seconds` after the pause was opened.
inline void DrawKeys(OverlayBatch& batch, const KeyList& k, float seconds = kArrived)
{
    const float part = Come(seconds, 0.0f, kPauseSeconds);
    if (k.count > 0)
    {
        ink::AddSheet(batch, k.all.x, k.all.y, k.all.w, k.all.h, 2.0f * ink::Hair(k.scale), ink::White(part));
    }
    for (std::size_t i = 0; i < k.count; ++i)
    {
        const float y = std::round(k.top + k.rowHeight * (static_cast<float>(i) + kKeyPartGap * KeyGapsOver(i)));
        ink::AddKeycap(batch, k.keys, y, k.scale, pad::Say(kKeys[i].key), part);
        batch.AddText(k.does, y, k.scale, text::Say(kKeys[i].does), ink::Pencil(part));
    }
}

/// The boxes of `m` in a window of `width` x `height` (no rows when no menu is shown).
inline Layout Arrange(float width, float height, const menu::Menu& m)
{
    const menu::MenuSettings& s = m.Settings();
    Layout l;
    l.width = width;
    l.height = height;
    // a font pixel: 2 screen pixels at 720 rows, 3 at 1080, as the subtitle's line
    const float pixel = std::max(1.0f, std::round(height / 360.0f));
    l.scale = subtitle::ScaleFor(pixel);
    const float lineHeight = OverlayBatch::TextHeight(l.scale);
    l.rowHeight = std::round(lineHeight * s.rowSpacing);
    l.square = std::max(2.0f, std::round(lineHeight * 0.5f));
    l.pitch = l.square + std::max(1.0f, std::round(l.square * 0.5f));
    l.steps = s.volumeSteps;
    const menu::Screen shown = m.Shown();
    const bool overGame = shown == menu::Screen::Pause ||
                          (shown == menu::Screen::Settings && m.SettingsFrom() == menu::Screen::Pause);
    l.behind = overGame ? s.pauseDim : s.titleDim;
    l.side = !overGame;

    const std::vector<menu::Item> items = m.Items();
    const float gap = OverlayBatch::CellWidth(l.scale) * 2.0f; // between the words and the bar, and the cursor
    float wordsWidth = 0.0f;
    float valueWidth = 0.0f; // the bars and the words of the switches
    const float barWidth = static_cast<float>(l.steps - 1) * l.pitch + l.square;
    for (menu::Item item : items)
    {
        wordsWidth = std::max(wordsWidth, OverlayBatch::TextWidth(text::Say(menu::ItemWord(item)), l.scale));
        if (menu::IsBar(item))
        {
            valueWidth = std::max(valueWidth, barWidth);
        }
        else if (menu::IsSwitch(item))
        {
            const auto words = menu::SwitchWords(item);
            valueWidth = std::max(valueWidth, OverlayBatch::TextWidth(text::Say(words.first), l.scale) + gap +
                                                  OverlayBatch::TextWidth(text::Say(words.second), l.scale));
        }
    }
    const float columnWidth = wordsWidth + (valueWidth > 0.0f ? gap + valueWidth : 0.0f);
    // a window too narrow: from its edge
    const float left = std::max(0.0f, std::round(std::min(width * kSideLeft, width - columnWidth)));
    // [menu] top, held up so the last row ends inside the window (a low top with wide rows would push it out)
    const float column = l.rowHeight * (static_cast<float>(items.size()) - 1.0f) + lineHeight;
    const bool paper = shown == menu::Screen::Pause || shown == menu::Screen::Settings;
    const float top = paper ? std::max(0.0f, std::round((height - column) * 0.5f)) // the sheet in the middle of the height, as the keys beside it
                            : std::max(0.0f, std::min(std::round(height * s.top), height - column));
    for (std::size_t i = 0; i < items.size(); ++i)
    {
        Row r;
        r.item = items[i];
        r.enabled = m.Enabled(items[i]);
        r.text = {left, top + l.rowHeight * static_cast<float>(i),
                  OverlayBatch::TextWidth(text::Say(menu::ItemWord(items[i])), l.scale), lineHeight};
        if (menu::IsBar(items[i]))
        {
            r.bar = {left + wordsWidth + gap, std::round(r.text.y + (lineHeight - l.square) * 0.5f), barWidth,
                     l.square};
            r.lit = static_cast<int>(std::lround(m.BarPart(items[i]) * static_cast<float>(l.steps)));
        }
        else if (menu::IsSwitch(items[i]))
        {
            const auto words = menu::SwitchWords(items[i]);
            menu::Choices chosen = m.Chosen();
            r.switched = menu::SwitchOf(chosen, items[i]);
            r.off = {left + wordsWidth + gap, r.text.y, OverlayBatch::TextWidth(text::Say(words.first), l.scale), lineHeight};
            r.on = {r.off.Right() + gap, r.text.y, OverlayBatch::TextWidth(text::Say(words.second), l.scale), lineHeight};
        }
        l.rows.push_back(r);
    }
    if (!l.rows.empty())
    {
        l.cursorRow = m.Cursor();
        const Box& at = l.rows[static_cast<std::size_t>(l.cursorRow)].text;
        l.cursor = {std::max(0.0f, at.x - gap * 0.5f - l.square), std::round(at.y + (lineHeight - l.square) * 0.5f),
                    l.square, l.square};
        l.column = {l.cursor.x, top, left + columnWidth - l.cursor.x, l.rowHeight * static_cast<float>(items.size())};
    }
    if (paper)
    {
        const float edge = 1.5f * gap;
        const float x = std::max(0.0f, left - edge);
        const float y = std::max(0.0f, top - l.rowHeight);
        const float right = std::min(width, left + std::max(columnWidth, 7.0f * gap) + edge);
        l.sheet = {x, y, right - x, std::min(height, top + column + l.rowHeight) - y};
        if (shown == menu::Screen::Settings && l.sheet.Bottom() + 0.6f * l.rowHeight <= height)
        {
            l.sheet.h += std::round(0.6f * l.rowHeight);
            l.foot = {left, std::round(l.sheet.Bottom() - 1.1f * l.rowHeight), columnWidth, lineHeight};
        }
    }
    if (shown == menu::Screen::Title)
    {
        l.titleScale = subtitle::ScaleFor(3.0f * pixel);
        const float titleWidth = OverlayBatch::TextWidth(kGameName, l.titleScale);
        const float titleHeight = OverlayBatch::TextHeight(l.titleScale);
        l.title = {left, std::max(0.0f, std::round((top - titleHeight) * 0.5f)), titleWidth, titleHeight};
    }
    return l;
}

/// The row at (x, y), -1 for none.
inline int RowAt(const Layout& l, float x, float y)
{
    if (l.rows.empty() || x < l.column.x || x > l.column.Right() || y < l.column.y || y >= l.column.Bottom())
    {
        return -1;
    }
    return std::min(static_cast<int>((y - l.column.y) / l.rowHeight), static_cast<int>(l.rows.size()) - 1);
}

/// How much of the bar of row `row` a click at `x` asks for, 0 .. 1 (the square clicked is lit); negative off the bar.
/// A click just left of the first square empties the bar.
inline float BarAt(const Layout& l, int row, float x)
{
    const Box& bar = l.rows[static_cast<std::size_t>(row)].bar;
    if (bar.w <= 0.0f || x < bar.x - l.pitch || x > bar.Right())
    {
        return -1.0f;
    }
    return std::clamp((std::floor((x - bar.x) / l.pitch) + 1.0f) / static_cast<float>(l.steps), 0.0f, 1.0f);
}

/// The same for a pointer that holds the bar: past either end it stays there.
inline float BarHeldAt(const Layout& l, int row, float x)
{
    const Box& bar = l.rows[static_cast<std::size_t>(row)].bar;
    return bar.w <= 0.0f ? -1.0f : BarAt(l, row, std::clamp(x, bar.x - 1.0f, bar.Right()));
}

/// The rows of `layout` on their sheet of the notebook, `part` (0 .. 1) of them there.
inline void DrawOnPaper(OverlayBatch& batch, const Layout& layout, float part)
{
    const Box& paper = layout.sheet;
    const float line = ink::Hair(layout.scale);
    const float letter = OverlayBatch::TextHeight(layout.scale);
    ink::AddSheet(batch, paper.x, paper.y, paper.w, paper.h, 3.0f * line, Faded(ink::Paper(1.0f), part));
    const float first = layout.rows[0].text.Bottom() + std::round(0.5f * (layout.rowHeight - letter));
    for (std::size_t i = 0; i < layout.rows.size(); ++i)
    {
        batch.AddRect(paper.x, first + layout.rowHeight * static_cast<float>(i), paper.w, 1.0f, ink::Rule(0.55f * part));
    }
    batch.AddRect(std::round(layout.rows[0].text.x - 0.7f * letter), paper.y, 1.0f, paper.h, ink::Red(0.45f * part));
    for (std::size_t i = 0; i < layout.rows.size(); ++i)
    {
        const Row& r = layout.rows[i];
        const bool chosen = static_cast<int>(i) == layout.cursorRow;
        batch.AddText(r.text.x, r.text.y, layout.scale, text::Say(menu::ItemWord(r.item)), ink::Pencil(part * (r.enabled ? 1.0f : 0.5f)));
        if (chosen)
        {
            ink::AddUnderline(batch, r.text.x, r.text.Bottom() + 1.5f * line, r.text.w, line, part);
        }
        if (r.off.w > 0.0f)
        {
            const auto words = menu::SwitchWords(r.item);
            batch.AddText(r.off.x, r.off.y, layout.scale, text::Say(words.first), ink::Pencil(part * (r.switched ? 0.75f : 1.0f)));
            batch.AddText(r.on.x, r.on.y, layout.scale, text::Say(words.second), ink::Pencil(part * (r.switched ? 1.0f : 0.75f)));
            const Box& holds = r.switched ? r.on : r.off;
            const float out = std::round(0.25f * letter);
            batch.AddFrame(holds.x - out, holds.y - 0.6f * out, holds.w + 2.0f * out, holds.h + 1.2f * out, line, ink::Pencil(part));
        }
        for (int step = 0; r.bar.w > 0.0f && step < layout.steps; ++step)
        {
            const float x = r.bar.x + layout.pitch * static_cast<float>(step);
            batch.AddFrame(x, r.bar.y, layout.square, layout.square, std::max(1.0f, std::round(0.6f * line)), ink::Pencil(0.7f * part));
            if (step < r.lit)
            {
                batch.AddRect(x, r.bar.y, layout.square, layout.square, ink::Pencil(part));
            }
        }
    }
}

/// How a setting is changed and left, at the foot of its sheet.
inline void DrawFoot(OverlayBatch& batch, const Layout& layout, float part)
{
    const float scale = subtitle::DotScale(std::max(1.0f, subtitle::DotSize(layout.scale) - 1.0f)); // a dot smaller than the rows
    float x = layout.foot.x;
    for (const KeyLine& k : {KeyLine{"A D", "ADJUST"}, KeyLine{"Esc", "back"}})
    {
        x += ink::AddKeycap(batch, x, layout.foot.y, scale, pad::Say(k.key), part) + 0.5f * OverlayBatch::TextHeight(scale);
        batch.AddText(std::round(x), layout.foot.y, scale, text::Say(k.does), ink::Pencil(part));
        x = std::round(x + OverlayBatch::TextWidth(text::Say(k.does), scale) + 1.5f * OverlayBatch::TextHeight(scale));
    }
}

/// The menu of `layout` into `batch`, `seconds` after it was opened. Nothing when no menu is shown.
inline void Draw(OverlayBatch& batch, const Layout& layout, float seconds = kArrived)
{
    if (layout.rows.empty())
    {
        return;
    }
    if (layout.side)
    {
        for (int i = 0; i < kFadeStrips; ++i)
        {
            const float part = static_cast<float>(i) / static_cast<float>(kFadeStrips);
            const float gone = std::max(0.0f, (part - kFadeFrom) / (1.0f - kFadeFrom));
            const float x0 = std::round(layout.width * kFadeEnd * part);
            const float x1 = std::round(layout.width * kFadeEnd * (part + 1.0f / static_cast<float>(kFadeStrips)));
            batch.AddRect(x0, 0.0f, x1 - x0, layout.height, {0.02f, 0.03f, 0.05f, layout.behind * (1.0f - gone * gone * (3.0f - 2.0f * gone))});
        }
    }
    else
    {
        batch.AddRect(0.0f, 0.0f, layout.width, layout.height, {0.02f, 0.03f, 0.05f, layout.behind * RowShare(layout, 0, seconds)});
    }
    if (const float black = BlackShare(layout, seconds); black > 0.0f)
    {
        batch.AddRect(0.0f, 0.0f, layout.width, layout.height, {0.0f, 0.0f, 0.0f, black});
    }
    if (layout.sheet.w > 0.0f)
    {
        const float part = RowShare(layout, layout.rows.size() - 1, seconds);
        DrawOnPaper(batch, layout, part);
        if (layout.foot.w > 0.0f)
        {
            DrawFoot(batch, layout, part);
        }
        return;
    }
    const OverlayColor bright{0.92f, 0.92f, 0.90f, 1.0f};
    const OverlayColor chosen{1.0f, 0.82f, 0.50f, 1.0f}; // the row of the cursor. TUNE
    const OverlayColor other{0.80f, 0.82f, 0.85f, 1.0f}; // the rows beside it. TUNE
    const OverlayColor faint{0.58f, 0.62f, 0.70f, 1.0f}; // a row that cannot be chosen
    const OverlayColor empty{0.33f, 0.37f, 0.45f, 1.0f}; // a square of a bar over its value: far from the full ones
    if (layout.title.w > 0.0f)
    {
        batch.AddText(layout.title.x, layout.title.y, layout.titleScale, kGameName, Faded(bright, NameShare(seconds)));
    }
    batch.AddRect(layout.cursor.x, layout.cursor.y, layout.cursor.w, layout.cursor.h,
                  Faded(chosen, RowShare(layout, static_cast<std::size_t>(layout.cursorRow), seconds)));
    for (std::size_t i = 0; i < layout.rows.size(); ++i)
    {
        const Row& r = layout.rows[i];
        const float part = RowShare(layout, i, seconds);
        const OverlayColor words = !r.enabled ? faint : static_cast<int>(i) == layout.cursorRow ? chosen : other;
        batch.AddText(r.text.x, r.text.y, layout.scale, text::Say(menu::ItemWord(r.item)), Faded(words, part));
        if (r.bar.w <= 0.0f)
        {
            continue;
        }
        for (int step = 0; step < layout.steps; ++step)
        {
            const float x = r.bar.x + layout.pitch * static_cast<float>(step);
            batch.AddRect(x, r.bar.y, layout.square, layout.square, Faded(step < r.lit ? words : empty, part));
        }
    }
}

} // namespace dl::menuscreen
