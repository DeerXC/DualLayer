// Subtitle.h - a line of a talk on the screen (docs/DESIGN.md 3.11): film subtitles. A faint dark gradient along the
// bottom with no frame, the line in one or two rows, and for the main characters the portrait left of the line: an instant photo with
// the name in pencil on its foot. One without a portrait has the name on a strip of paper above the line. A change of face is a change
// of card. The key that goes on with a talk stands after the line (DrawNext).
// Layout:  Arrange works out every box from the window's size, the name and the line; Draw puts them into the
//          overlay. The card and the text are one group, centred across the window; the rows and the name start at
//          the group's text edge, and the card's bottom lines up with the last row's. Sizes follow the window's
//          height, so a window of any size shows the same picture.
// Card:    an instant photo's paper is narrow on three sides and wide below (88 x 107: the picture a square, the
//          paper under it about a quarter of the height). Until the portraits are made the picture is a
//          placeholder: a muted colour of the person, a little lighter or darker by the face, with the face's word.
// Space:   screen pixels, (0, 0) the top left, +y down (render/OverlayBatch.h).
// Plain C++, no Windows: the layout is tested without a window (tests/test_subtitle.cpp).
#pragma once

#include "render/Hud.h"
#include "render/LightingSet.h"
#include "render/OverlayBatch.h"
#include "scene/Talk.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <string>
#include <vector>

namespace dl::subtitle
{

struct Box
{
    float x = 0.0f;
    float y = 0.0f;
    float w = 0.0f;
    float h = 0.0f;

    float Bottom() const
    {
        return y + h;
    }
    float Right() const
    {
        return x + w;
    }
};

/// The share of the window's height or width that each part takes. TUNE by eye once the portraits are made.
constexpr float kMarginBelow = 0.07f;   ///< from the last row's bottom to the window's bottom
constexpr float kTextWidth = 0.55f;     ///< the widest a row may be, of the window's width
constexpr float kLargeWidth = 0.64f;    ///< the same for the large lines
constexpr float kCardHeight = 0.17f;    ///< the card, of the window's height: 122 px against the line's 24 at 720. At 0.12 a face was 80 px wide at 1080 and
                                        ///< its change was not seen. TUNE
constexpr float kGapToCard = 0.02f;     ///< between the card and the text, of the window's height
constexpr float kGradientTop = 0.62f;   ///< the gradient starts at most this far down (higher when the card is higher)
constexpr float kGradientDark = 0.80f;  ///< its alpha at the window's bottom
constexpr int kGradientBands = 72;      ///< flat bands, each a little darker: OverlayBatch adds each shape in one
                                        ///< colour. The darkest step is 0.55 (2n - 1) / n^2 of alpha: 2.3 % at 48
constexpr float kCardAspect = 88.0f / 107.0f; ///< an instant photo's paper, width over height

/// Every box of one subtitle.
struct Layout
{
    float lineScale = 1.0f; ///< OverlayBatch's scale of the line
    float nameScale = 1.0f; ///< of the name
    float wordScale = 1.0f; ///< of the face's word on the card: the name's, or smaller where the widest word needs it
    float rowHeight = 0.0f; ///< from one row's top to the next one's
    std::vector<std::string> rows;
    std::string nameText; ///< the name Arrange measured for `name`, drawn as it is (empty: none)
    Box text;  ///< the rows together
    Box name;  ///< w 0: no name (a caption)
    Box card;  ///< w 0: no card (the crowd, a caption)
    Box photo; ///< the card's picture, a square in the paper
    float gradientTop = 0.0f;
    float width = 0.0f;
    float height = 0.0f;
};

/// Leaves the first `letters` characters of the rows: a line that is still being spoken. The boxes stay those of the whole line, so what is
/// there already does not move as the rest comes.
inline void CutTo(Layout& layout, std::size_t letters)
{
    for (std::string& row : layout.rows)
    {
        std::size_t end = 0;
        while (end < row.size() && letters > 0)
        {
            ++end;
            while (end < row.size() && (static_cast<unsigned char>(row[end]) & 0xC0u) == 0x80u)
            {
                ++end;
            }
            --letters;
        }
        row.resize(end);
    }
}

/// The word of a face, as pencilled on the placeholder card.
inline const char* FaceWord(talk::Face face)
{
    return face == talk::Face::Smile      ? "smile"
           : face == talk::Face::Surprise ? "surprise"
           : face == talk::Face::Sorrow   ? "sorrow"
                                          : "neutral";
}

using dl::ScaleFor; // render/Hud.h: the prompt and the subtitle share it

/// The screen pixels of one dot of the face in use at `scale`.
inline float DotSize(float scale)
{
    return OverlayBatch::FaceNow() == Face::Dot12 ? OverlayBatch::Pixel(scale) : scale;
}

/// The scale at which the face in use draws `dots` screen pixels a dot (whole numbers: crisp strokes).
inline float DotScale(float dots)
{
    return OverlayBatch::FaceNow() == Face::Dot12 ? dots * 12.0f / 7.0f : dots;
}

/// Wraps `line` into rows of at most `cells` cells. Where the last row would hold less than a third of the longest (a few signs
/// alone), the rows are drawn in, still as many: to the widest cut that ends each row but the last on a sign of a pause, or
/// else until they are even.
inline std::vector<std::string> WrapEven(const std::string& line, std::size_t cells)
{
    const std::vector<std::string> full = WrapText(line, cells);
    const auto wide = [](const std::string& row) { return OverlayBatch::Cells(row.c_str()); };
    if (full.size() < 2 || wide(full.back()) * 3 >= wide(full.front()))
    {
        return full;
    }
    const auto pauses = [](const std::vector<std::string>& rows)
    {
        for (std::size_t i = 0; i + 1 < rows.size(); ++i)
        {
            const std::string end = rows[i].size() >= 3 ? rows[i].substr(rows[i].size() - 3) : rows[i];
            // the pauses of Japanese, in UTF-8: a comma, a full stop, a closing bracket, an ellipsis
            if (end != "\xE3\x80\x81" && end != "\xE3\x80\x82" && end != "\xE3\x80\x8D" && end != "\xE2\x80\xA6")
            {
                return false;
            }
        }
        return true;
    };
    std::vector<std::string> even = full;
    for (std::size_t less = cells - 1; less >= 8; --less)
    {
        std::vector<std::string> rows = WrapText(line, less);
        if (rows.size() != full.size())
        {
            break;
        }
        if (pauses(rows))
        {
            return rows;
        }
        even = std::move(rows);
    }
    return even;
}

/// The boxes of a subtitle in a window of `width` x `height`: `name` shown above (empty: none), `line` wrapped into
/// rows, and a card when `card`. `large`: the letters of the line a size larger.
inline Layout Arrange(float width, float height, const std::string& name, const std::string& line, bool card, bool large = false)
{
    Layout l;
    l.width = width;
    l.height = height;
    l.nameText = name;
    // a font pixel: 2 screen pixels at 720 rows, 3 at 1080; the name about 0.6 of it
    const float pixel = LinePixel(height, false);
    l.lineScale = ScaleFor(LinePixel(height, large));
    l.nameScale = ScaleFor(std::max(1.0f, std::round(pixel * 0.6f)));
    const float lineHeight = OverlayBatch::TextHeight(l.lineScale);
    l.rowHeight = std::round(lineHeight * 1.35f); // every position on a whole pixel (Draw's dots edge to edge)
    const std::size_t cells =
        static_cast<std::size_t>(std::max(8.0f, std::floor(width * (large ? kLargeWidth : kTextWidth) / OverlayBatch::CellWidth(l.lineScale))));
    l.rows = WrapEven(line, cells);
    float textWidth = 0.0f;
    for (const std::string& r : l.rows)
    {
        textWidth = std::max(textWidth, OverlayBatch::TextWidth(r.c_str(), l.lineScale));
    }
    const float rowCount = static_cast<float>(std::max<std::size_t>(l.rows.size(), 1));
    l.text.h = lineHeight + (rowCount - 1.0f) * l.rowHeight;
    l.text.w = textWidth;
    l.text.y = std::round(height * (1.0f - kMarginBelow) - l.text.h);
    float blockWidth = textWidth;
    if (!name.empty())
    {
        l.name.w = OverlayBatch::TextWidth(name.c_str(), l.nameScale);
        l.name.h = OverlayBatch::TextHeight(l.nameScale);
        l.name.y = std::round(l.text.y - lineHeight * 0.6f - l.name.h);
        blockWidth = card ? blockWidth : std::max(blockWidth, l.name.w);
    }
    float groupWidth = blockWidth;
    const float gap = std::round(height * kGapToCard); // between the card and the text
    if (card)
    {
        l.card.h = std::round(height * kCardHeight);
        l.card.w = std::round(l.card.h * kCardAspect);
        groupWidth += l.card.w + gap;
    }
    // a caption is centred. Who speaks has one left edge for every line, that of a row as wide as rows may be: the card at it, then the text;
    // one without a card has the text at the same place. A window too narrow: from its edge
    const float cardWide = std::round(std::round(height * kCardHeight) * kCardAspect) + gap;
    const float whole = name.empty() ? groupWidth : std::max(groupWidth, cardWide + static_cast<float>(cells) * OverlayBatch::CellWidth(l.lineScale));
    const float left = std::max(0.0f, std::round((width - whole) * 0.5f));
    l.text.x = card || !name.empty() ? left + cardWide : left;
    l.name.x = l.text.x;
    if (card)
    {
        l.card.x = left;
        l.card.y = l.text.Bottom() - l.card.h;
        const float border = std::round(l.card.w * 0.06f); // the paper at the sides and the top
        l.photo = {l.card.x + border, l.card.y + border, l.card.w - 2.0f * border, l.card.w - 2.0f * border};
        if (!name.empty()) // written on the paper below the picture, in the middle
        {
            l.name.x = std::round(l.card.x + 0.5f * (l.card.w - l.name.w));
            l.name.y = std::round(l.photo.Bottom() + 0.5f * (l.card.Bottom() - l.photo.Bottom() - l.name.h));
        }
        // the word in at most 0.8 of the picture's width: the widest of the four words decides, one size for all, so
        // a change of face never changes the word's size. Whole dots, from the name's down to 1, in the face in use
        // (the 5 x 7 face writes "surprise" 47 dots wide, the 12-dot face 48 pixels at one pixel a dot)
        float widest = 0.0f;
        for (talk::Face f : {talk::Face::Neutral, talk::Face::Smile, talk::Face::Surprise, talk::Face::Sorrow})
        {
            widest = std::max(widest, OverlayBatch::TextWidth(FaceWord(f), DotScale(1.0f)));
        }
        const float most = std::max(1.0f, DotSize(l.nameScale));
        const float fits = std::floor(l.photo.w * 0.8f / widest);
        l.wordScale = DotScale(std::max(1.0f, std::min(most, fits)));
    }
    // the gradient begins above whatever is drawn, and no lower than kGradientTop
    float top = height * kGradientTop;
    const float above = height * 0.03f;
    top = std::min(top, (name.empty() ? l.text.y : l.name.y) - above);
    if (card)
    {
        top = std::min(top, l.card.y - above);
    }
    l.gradientTop = std::max(0.0f, top);
    return l;
}

/// The alpha of band `band` (0 at the top, kGradientBands - 1 at the bottom): rising as the square of the depth, so
/// the top edge fades in without a line and the dark gathers near the bottom.
inline float BandAlpha(int band)
{
    const float t = static_cast<float>(band + 1) / static_cast<float>(kGradientBands);
    return kGradientDark * t * t;
}

/// The top of band `band` of the gradient of `layout` (kGradientBands: the window's bottom), on a whole pixel. A band
/// runs from its top to the next one's, so the bands meet with no gap and no row drawn twice: on a fractional edge
/// each band would cover a part of the row they share, and the row would show as a thin line of another darkness.
inline float BandTop(const Layout& layout, int band)
{
    const float share = static_cast<float>(band) / static_cast<float>(kGradientBands);
    return std::round(layout.gradientTop + (layout.height - layout.gradientTop) * share);
}

/// The muted colour of a person's placeholder picture, the same each time for the same name, a little lighter or
/// darker by the face (a smile lighter, sorrow darker), so a change of face is seen at once.
inline OverlayColor PlaceholderColour(const std::string& name, talk::Face face)
{
    static const OverlayColor kMuted[] = {{0.55f, 0.62f, 0.70f, 1.0f}, {0.70f, 0.58f, 0.52f, 1.0f},
                                          {0.58f, 0.66f, 0.56f, 1.0f}, {0.68f, 0.60f, 0.68f, 1.0f},
                                          {0.72f, 0.67f, 0.52f, 1.0f}, {0.52f, 0.64f, 0.66f, 1.0f}};
    std::uint32_t h = 2166136261u; // FNV-1a of the name: a stable pick
    for (char c : name)
    {
        h = (h ^ static_cast<unsigned char>(c)) * 16777619u;
    }
    OverlayColor c = kMuted[h % 6u];
    const float light = face == talk::Face::Smile      ? 1.15f
                        : face == talk::Face::Surprise ? 1.07f
                        : face == talk::Face::Sorrow   ? 0.80f
                                                       : 1.0f;
    c.r = std::min(1.0f, c.r * light);
    c.g = std::min(1.0f, c.g * light);
    c.b = std::min(1.0f, c.b * light);
    return c;
}

/// The light that a portrait is seen in, linear and multiplied on: the photos are taken at noon, and in the evening or the storm a blue
/// noon sky stood beside the line. The figure takes it with the sky behind it, so the photo is one of this hour. `light`: the set of
/// light (kLightNoon .. kLightClear); `red`: in the darkroom of the finale. TUNE by eye.
inline OverlayColor PortraitLight(int light, bool red)
{
    static const OverlayColor kLights[kLightingCount] = {
        {1.0f, 1.0f, 1.0f, 1.0f}, {1.0f, 0.64f, 0.56f, 1.0f}, {0.42f, 0.50f, 0.64f, 1.0f}, {0.42f, 0.50f, 0.74f, 1.0f}};
    return red ? OverlayColor{1.0f, 0.24f, 0.18f, 1.0f} : kLights[std::clamp(light, 0, kLightingCount - 1)];
}

/// The subtitle of `layout` into `batch`, `alpha` of it (0 .. 1: its fade in and out): the name Arrange measured, the
/// card of `who` with `face` when the layout has one: `picture` is its file, and while none is made (empty) a colour and the face's word
/// stand there. `seenIn`: the light on the picture (PortraitLight).
inline void Draw(OverlayBatch& batch, const Layout& arranged, const std::string& who, talk::Face face, float alpha, const std::string& picture = {},
                 float cardIn = 1.0f, const OverlayColor& seenIn = {1.0f, 1.0f, 1.0f, 1.0f})
{
    const float a = std::clamp(alpha, 0.0f, 1.0f);
    const float in = std::clamp(cardIn, 0.0f, 1.0f);
    const float card = a * in; // the portrait's own share
    Layout layout = arranged;
    const float rise = std::round((1.0f - in) * 0.12f * layout.card.h); // it comes up into its place
    layout.card.y += rise;
    layout.photo.y += rise;
    for (int band = 0; band < kGradientBands; ++band)
    {
        const float top = BandTop(layout, band);
        const float bottom = BandTop(layout, band + 1);
        batch.AddRect(0.0f, top, layout.width, bottom - top, {0.0f, 0.0f, 0.0f, BandAlpha(band) * a});
    }
    if (layout.card.w > 0.0f)
    {
        const Box& c = layout.card;
        batch.AddRect(c.x, c.y, c.w, c.h, {0.95f, 0.93f, 0.87f, card}); // the paper
    }
    if (layout.card.w > 0.0f && !picture.empty())
    {
        batch.AddPicture(layout.photo.x, layout.photo.y, layout.photo.w, layout.photo.h, picture, {seenIn.r, seenIn.g, seenIn.b, card});
    }
    else if (layout.card.w > 0.0f)
    {
        const Box& p = layout.photo;
        OverlayColor colour = PlaceholderColour(who, face);
        colour.a = card;
        batch.AddRect(p.x, p.y, p.w, p.h, colour);
        // centred on whole pixels: a dot's edge on a half pixel lies on the centres of two pixels, and the rasteriser
        // takes either of them by the float's last bit, so strokes would come out one or two pixels wide
        const float wordW = OverlayBatch::TextWidth(FaceWord(face), layout.wordScale);
        const float wordX = std::round(p.x + (p.w - wordW) * 0.5f);
        const float wordY = std::round(p.y + 0.5f * (p.h - OverlayBatch::TextHeight(layout.wordScale))); // the paper below has the name
        batch.AddText(wordX, wordY, layout.wordScale, FaceWord(face), {0.35f, 0.35f, 0.38f, card});
    }
    // the text with a shadow of its own (OverlayBatch::AddTextShadow), so it reads over a light ground the gradient leaves
    const OverlayColor dark{0.0f, 0.0f, 0.0f, 0.6f * a};
    if (layout.name.w > 0.0f)
    {
        const char* name = layout.nameText.c_str();
        const bool onCard = layout.card.w > 0.0f;
        const Box& n = layout.name;
        if (!onCard) // one without a portrait: a strip of the same paper over the line
        {
            const float pad = std::round(2.0f * DotSize(layout.nameScale));
            batch.AddRect(n.x - 2.0f * pad, n.y - pad, std::round(n.w) + 4.0f * pad, n.h + 2.0f * pad, ink::White(a));
        }
        batch.AddText(n.x, n.y + (onCard ? rise : 0.0f), layout.nameScale, name, ink::Pencil(onCard ? card : a));
    }
    for (std::size_t i = 0; i < layout.rows.size(); ++i)
    {
        const float y = layout.text.y + layout.rowHeight * static_cast<float>(i);
        batch.AddTextShadow(layout.text.x, y, layout.lineScale, layout.rows[i].c_str(), dark);
        batch.AddText(layout.text.x, y, layout.lineScale, layout.rows[i].c_str(), {1.0f, 1.0f, 1.0f, a});
    }
}

/// The key that goes on with a talk, after the last sign of the line: `alpha` of it, `down` 0 .. 1 how far it is pressed. Its cap is the
/// letters are a dot smaller than the line's, so it is no part of it.
inline void DrawNext(OverlayBatch& batch, const Layout& layout, const char* key, float alpha, float down)
{
    if (layout.rows.empty() || alpha <= 0.0f)
    {
        return;
    }
    const float scale = DotScale(std::max(1.0f, DotSize(layout.lineScale) - 1.0f));
    const float line = OverlayBatch::TextHeight(layout.lineScale);
    const float end = layout.text.x + OverlayBatch::TextWidth(layout.rows.back().c_str(), layout.lineScale) + 0.6f * line;
    const float x = std::round(std::min(end, layout.width - ink::KeycapWidth(key, scale) - 0.25f * line));
    const float y = std::round(layout.text.Bottom() - 0.5f * (line + OverlayBatch::TextHeight(scale)));
    ink::AddKeycap(batch, x, y, scale, key, alpha, down);
}

} // namespace dl::subtitle
