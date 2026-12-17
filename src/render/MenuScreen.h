// MenuScreen.h - the title menu and the pause menu on the screen (scene/Menu.h).
// Layout:  Arrange works out every box from the window's size and the menu as it stands; Draw puts them into the
//          overlay. The rows are one column, starting at [menu] top of the window's height (higher when the last row
//          would end below the window), the column centred across the window; the cursor is a small square left of
//          its row. A settings row has its volume's bar right of the words: one square a step, the steps up to the
//          volume lit, framed while up and down move it. Sizes follow the window's height as the subtitle's do
//          (render/Subtitle.h), so a window of any size shows about the same picture: a font pixel is a whole number
//          of screen pixels, round(height / 360), so the text's share of the height steps between those sizes.
// Behind:  the title is drawn over a dark ground (until the title has a picture of its own); the pause menu, and the
//          settings opened from it, over the game dimmed by [menu] pause_dim.
// Space:   screen pixels, (0, 0) the top left, +y down (render/OverlayBatch.h).
// Plain C++, no Windows: the layout is tested without a window (tests/test_menu.cpp).
#pragma once

#include "core/Text.h"
#include "render/OverlayBatch.h"
#include "render/Subtitle.h"
#include "scene/Menu.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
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
    Box cursor;             ///< the square left of the cursor's row
    int adjusting = -1;     ///< the row whose bar is framed (-1: none)
    std::vector<Row> rows;
};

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
    l.behind = overGame ? s.pauseDim : 1.0f;

    const std::vector<menu::Item> items = m.Items();
    const float gap = OverlayBatch::CellWidth(l.scale) * 2.0f; // between the words and the bar, and the cursor
    float wordsWidth = 0.0f;
    bool bars = false;
    for (menu::Item item : items)
    {
        wordsWidth = std::max(wordsWidth, OverlayBatch::TextWidth(text::Say(menu::ItemWord(item)), l.scale));
        bars = bars || menu::IsBar(item);
    }
    const float barWidth = static_cast<float>(l.steps - 1) * l.pitch + l.square;
    const float columnWidth = wordsWidth + (bars ? gap + barWidth : 0.0f);
    const float left = std::max(0.0f, std::round((width - columnWidth) * 0.5f)); // a window too narrow: from its edge
    // [menu] top, held up so the last row ends inside the window (a low top with wide rows would push it out)
    const float column = l.rowHeight * (static_cast<float>(items.size()) - 1.0f) + lineHeight;
    const float top = std::max(0.0f, std::min(std::round(height * s.top), height - column));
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
            const float part = menu::IsVolume(items[i]) ? menu::VolumeOf(m.Volumes(), items[i])
                                                        : menu::ViewPart(m.ViewDistance(), s.viewNear, s.viewFar);
            r.lit = static_cast<int>(std::lround(part * static_cast<float>(l.steps)));
        }
        l.rows.push_back(r);
    }
    if (!l.rows.empty())
    {
        const Box& at = l.rows[static_cast<std::size_t>(m.Cursor())].text;
        l.cursor = {std::max(0.0f, at.x - gap * 0.5f - l.square), std::round(at.y + (lineHeight - l.square) * 0.5f),
                    l.square, l.square};
        l.adjusting = m.Adjusting() ? m.Cursor() : -1;
    }
    return l;
}

/// The menu of `layout` into `batch`. Nothing when no menu is shown.
inline void Draw(OverlayBatch& batch, const Layout& layout)
{
    if (layout.rows.empty())
    {
        return;
    }
    batch.AddRect(0.0f, 0.0f, layout.width, layout.height, {0.02f, 0.03f, 0.05f, layout.behind});
    const OverlayColor bright{0.92f, 0.92f, 0.90f, 1.0f};
    const OverlayColor faint{0.40f, 0.40f, 0.42f, 1.0f};
    batch.AddRect(layout.cursor.x, layout.cursor.y, layout.cursor.w, layout.cursor.h, bright);
    for (std::size_t i = 0; i < layout.rows.size(); ++i)
    {
        const Row& r = layout.rows[i];
        batch.AddText(r.text.x, r.text.y, layout.scale, text::Say(menu::ItemWord(r.item)), r.enabled ? bright : faint);
        if (r.bar.w <= 0.0f)
        {
            continue;
        }
        for (int step = 0; step < layout.steps; ++step)
        {
            const float x = r.bar.x + layout.pitch * static_cast<float>(step);
            batch.AddRect(x, r.bar.y, layout.square, layout.square, step < r.lit ? bright : faint);
        }
        if (static_cast<int>(i) == layout.adjusting)
        {
            const float pad = std::max(1.0f, std::round(layout.square * 0.25f));
            batch.AddFrame(r.bar.x - 2.0f * pad, r.bar.y - 2.0f * pad, r.bar.w + 4.0f * pad, r.bar.h + 4.0f * pad, pad,
                           bright);
        }
    }
}

} // namespace dl::menuscreen
