// SavedNames.h - the names a change has saved, ringed in red before the player's eyes (docs/DESIGN.md 4): a strip of the notebook's paper at
// the top of the picture, what it tells over the names, the names large, and the pencil going round them one after the other.
// Time:   the strip comes, the names are read, then each has its ring; the whole strip goes together. Many names are ringed faster, so
//         that ten take little longer than four.
// Rejected: the same names small in the corner, fading away: in three blind reviews of a filmed run nobody took it for good news, and an empty line
//         tells nobody that somebody lives; names struck through: two more reviews read them as four deaths. A ring is the mark of a thing that
//         is right, as on a school paper.
// Space:  screen pixels (render/OverlayBatch.h). Plain C++, no Windows: tested without a window (tests/test_book.cpp).
#pragma once

#include "render/NotebookPage.h"

#include <algorithm>
#include <cmath>
#include <string>
#include <vector>

namespace dl::savednames
{

inline constexpr float kRead = 1.3f;     ///< UNITS: seconds from the strip's coming to the first stroke. TUNE: 0.8 .. 2
inline constexpr float kStroke = 0.36f;  ///< UNITS: seconds the pencil takes round a name
inline constexpr float kStrokes = 2.2f;  ///< UNITS: seconds all the strokes take at the most
inline constexpr float kEach = 0.5f;     ///< UNITS: seconds from one stroke to the next, for a few names
inline constexpr float kStays = 1.8f;    ///< UNITS: seconds the ringed names stay
inline constexpr float kFade = 0.35f;    ///< UNITS: seconds
inline constexpr const char* kTold = "came home"; ///< over the names: a row of data/text_ja.tsv
inline constexpr int kInARow = 5;        ///< names

/// UNITS: seconds from one name's ring to the next one's.
inline float Apart(std::size_t names)
{
    return names > 1 ? std::min(kEach, kStrokes / static_cast<float>(names - 1)) : kEach;
}

/// UNITS: seconds the strip is on the screen.
inline float Seconds(std::size_t names)
{
    return kRead + Apart(names) * static_cast<float>(names > 0 ? names - 1 : 0) + kStroke + kStays;
}

/// 0 .. 1: how far the pencil has gone round name `i` of `names`, `seconds` after the strip came.
inline float Struck(std::size_t i, std::size_t names, float seconds)
{
    return std::clamp((seconds - kRead - Apart(names) * static_cast<float>(i)) / kStroke, 0.0f, 1.0f);
}

/// How many strokes have begun: the pencil is heard as it grows.
inline int Begun(std::size_t names, float seconds)
{
    int begun = 0;
    for (std::size_t i = 0; i < names; ++i)
    {
        begun += Struck(i, names, seconds) > 0.0f ? 1 : 0;
    }
    return begun;
}

inline void Draw(OverlayBatch& batch, float width, float height, const std::vector<std::string>& names, float seconds)
{
    if (names.empty() || seconds < 0.0f || seconds >= Seconds(names.size()))
    {
        return;
    }
    const float in = photofan::Ease(std::clamp(seconds / kFade, 0.0f, 1.0f));
    const float alpha = std::min(in, std::clamp((Seconds(names.size()) - seconds) / kFade, 0.0f, 1.0f));
    const float dot = std::max(1.0f, std::round(height / 300.0f)); // a letter 36 pixels high at 900 rows
    const float scale = subtitle::ScaleFor(dot);
    const float letter = OverlayBatch::TextHeight(scale);
    float cell = 0.0f; // the widest name: they stand in columns
    for (const std::string& name : names)
    {
        cell = std::max(cell, OverlayBatch::TextWidth(name.c_str(), scale));
    }
    const std::size_t columns = std::min<std::size_t>(kInARow, names.size());
    const std::size_t rows = (names.size() + columns - 1) / columns;
    const float gap = std::round(1.4f * letter);
    const float row = std::round(1.8f * letter);
    const float pad = std::round(0.8f * letter);
    const float namesWide = cell * static_cast<float>(columns) + gap * static_cast<float>(columns - 1) + 2.0f * gap;
    const char* told = text::Say(kTold);
    const float headScale = subtitle::ScaleFor(std::max(1.0f, std::round(0.6f * dot)));
    const float head = std::round(1.5f * OverlayBatch::TextHeight(headScale)); // what the strip tells, over the names
    const float wide = OverlayBatch::TextWidth(told, headScale);
    const float h = head + letter + row * static_cast<float>(rows - 1) + 2.0f * pad;
    const float w = std::max(namesWide, wide + 2.0f * gap);
    const float x = std::round(0.5f * (width - w));
    const float y = std::round(0.07f * height - (1.0f - in) * 0.5f * letter);
    batch.AddRect(x + dot, y + 2.0f * dot, w, h, {0.0f, 0.0f, 0.0f, 0.35f * alpha});
    OverlayColor paper = notepage::Paper(1.0f);
    paper.a = alpha;
    batch.AddRect(x, y, w, h, paper);
    batch.AddText(std::round(x + 0.5f * (w - wide)), std::round(y + 0.6f * pad), headScale, told, notepage::Pencil(0.75f * alpha));
    for (std::size_t i = 0; i < names.size(); ++i)
    {
        const float struck = Struck(i, names.size(), seconds);
        const float own = OverlayBatch::TextWidth(names[i].c_str(), scale);
        const float left = std::round(x + 0.5f * (w - namesWide) + gap + (cell + gap) * static_cast<float>(i % columns) + 0.5f * (cell - own));
        const float top = y + pad + head + row * static_cast<float>(i / columns);
        batch.AddText(left, top, scale, names[i].c_str(), notepage::Pencil(0.92f * alpha));
        if (struck > 0.0f)
        {
            notepage::DrawRing(batch, left + 0.5f * own, top + 0.5f * letter, own + 1.0f * letter, 1.5f * letter, struck, 1.4f * dot, alpha);
        }
    }
}

} // namespace dl::savednames
