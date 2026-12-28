// PaperInk.h - the paper, the pencil and the keycaps that every part of the interface is made of (docs/DESIGN.md 4, 10.5).
// Paper:   the page of the notebook (Paper) and the white strip of an instant photo (White), each with its shadow to the right and
//          down. A sheet can be ruled, with the red margin line of a school notebook.
// Pencil:  the words are written in pencil; what is chosen is marked with the red pencil Nagi rings a saved name with.
// Keycap:  a key is drawn as its cap: a small frame with round corners and a thicker lower edge, the key's name in it. While the key is
//          down the cap is filled and its name is white, so the press is answered in the frame it is made.
// Sizes:   from the scale of the words (render/OverlayBatch.h); lines are whole pixels, at least one.
// Space:   screen pixels, (0, 0) the top left, +y down.
// Plain C++, no Windows (tests/test_menu.cpp).
#pragma once

#include "render/OverlayBatch.h"

#include <algorithm>
#include <cmath>

namespace dl::ink
{

/// The paper of the notebook, `shade` of its brightness: a tab behind the page is a little darker.
inline OverlayColor Paper(float shade)
{
    return {0.93f * shade, 0.90f * shade, 0.82f * shade, 1.0f};
}

/// The strip below the picture of an instant photo, and every note that is no page of the notebook.
inline OverlayColor White(float alpha)
{
    return {0.95f, 0.94f, 0.91f, alpha};
}

/// Pencil, `alpha` of it.
inline OverlayColor Pencil(float alpha)
{
    return {0.30f, 0.28f, 0.27f, alpha};
}

/// The red pencil: what is chosen, and the ring round a saved name.
inline OverlayColor Red(float alpha)
{
    return {0.78f, 0.22f, 0.14f, alpha};
}

/// The blue of the printed rules.
inline OverlayColor Rule(float alpha)
{
    return {0.45f, 0.58f, 0.72f, alpha};
}

/// A font pixel at `scale` in whole screen pixels: the thickness of a line that goes with words of that scale.
inline float Hair(float scale)
{
    return std::max(1.0f, std::round(OverlayBatch::TextHeight(scale) / 14.0f));
}

/// A sheet of `paper` (its alpha the part of it that has come) with its shadow.
inline void AddSheet(OverlayBatch& batch, float x, float y, float w, float h, float shadow, const OverlayColor& paper)
{
    // four sheets of shadow, each a little smaller and nearer: together an edge that fades, without a blur
    for (int k = 4; k > 0; --k)
    {
        const float out = std::round(0.5f * shadow * static_cast<float>(k));
        batch.AddRect(x - 0.5f * out + shadow, y - 0.5f * out + shadow, w + out, h + out, {0.0f, 0.0f, 0.0f, 0.10f * paper.a});
    }
    batch.AddRect(x, y, w, h, paper);
}

/// A stroke of the red pencil under words `w` wide, drawn by hand: it rises a little to the right and is pressed harder at its start.
inline void AddUnderline(OverlayBatch& batch, float x, float y, float w, float thick, float alpha)
{
    batch.AddLine(x - 2.0f * thick, y + thick, x + 0.6f * w, y, 1.4f * thick, Red(0.95f * alpha));
    batch.AddLine(x + 0.6f * w, y, x + w + 2.0f * thick, y - 0.5f * thick, thick, Red(0.95f * alpha));
}

/// The space between the name of a key and the edge of its cap, left and right.
inline float KeycapPadding(float scale)
{
    return std::round(OverlayBatch::TextHeight(scale) * 0.32f);
}

/// The cap of `key` is never narrower than it is high.
inline float KeycapHeight(float scale)
{
    return std::round(OverlayBatch::TextHeight(scale) * 1.3f);
}

inline float KeycapWidth(const char* key, float scale)
{
    return std::max(KeycapHeight(scale), std::round(OverlayBatch::TextWidth(key, scale) + 2.0f * KeycapPadding(scale)));
}

/// The cap of `key` with its words at the height `y` (the top of the words beside it), its left edge at `x`. `down` (0 .. 1): how far
/// it is pressed. Returns its width.
inline float AddKeycap(OverlayBatch& batch, float x, float y, float scale, const char* key, float alpha, float down = 0.0f)
{
    const float w = KeycapWidth(key, scale);
    const float h = KeycapHeight(scale);
    const float line = Hair(scale);
    const float words = OverlayBatch::TextWidth(key, scale);
    const float top = std::round(y - 0.5f * (h - OverlayBatch::TextHeight(scale)));
    // a cap is two rectangles, each one line shorter where the other is longer: the corners are left out
    const auto cap = [&](float in, const OverlayColor& c)
    {
        batch.AddRect(x + in + line, top + in, w - 2.0f * (in + line), line, c);
        batch.AddRect(x + in, top + in + line, w - 2.0f * in, h - 2.0f * (in + line), c);
        batch.AddRect(x + in + line, top + h - in - line, w - 2.0f * (in + line), line, c);
    };
    cap(0.0f, Pencil(alpha));
    const float shown = std::clamp(down, 0.0f, 1.0f);
    OverlayColor face = White(alpha);
    const OverlayColor full = Pencil(alpha);
    face.r += (full.r - face.r) * shown;
    face.g += (full.g - face.g) * shown;
    face.b += (full.b - face.b) * shown;
    // the lower edge is thicker while the key is up
    batch.AddRect(x + line, top + line, w - 2.0f * line, h - 2.0f * line - std::round(line * (1.0f - shown)), face);
    batch.AddText(std::round(x + 0.5f * (w - words)), y, scale, key, shown > 0.5f ? White(alpha) : Pencil(alpha));
    return w;
}

} // namespace dl::ink
