// OverlayBatch.h - what the screen overlay draws in one frame, as a list of triangles in screen pixels: coloured
// rectangles, frames and text (render/Font5x7.h), and pictures. render/Overlay.h puts the list on the GPU; this part has
// no Windows and no Direct3D, so the layout is tested without a window (tests/test_overlay.cpp).
// Space:     screen pixels, (0, 0) = the top-left corner of the client area, +x to the right, +y down.
// Colour:    sRGB with alpha (0 .. 1), as a designer writes it; the overlay converts it to linear when it is drawn (the
//            back buffer is written through an sRGB view, docs/CONVENTIONS.md).
// Text:      every row of a glyph is cut into runs of lit pixels, and each run is one rectangle (a letter is a few
//            rectangles, not 35). Text is UTF-8. `scale` is the size of a pixel of the 5 x 7 face in screen pixels.
// Faces:     one for all text, chosen once at the start by the language of the text ([text] language): the 5 x 7 face of
//            the English capitals (render/Font5x7.h), or the 12-dot face of the Japanese (render/Font12.h). The 12-dot face
//            is drawn with whole screen pixels per font pixel, as near to the height of the 5 x 7 face as that allows
//            (Pixel), so the layout of the screens fits both. Widths are counted in cells (CellWidth): one letter of the
//            5 x 7 face, half a kanji.
// Smooth:    with the atlas of the letters on the GPU (SetSmooth, by render/Overlay.cpp) a glyph of the 12-dot face is one rectangle
//            with its cell of the atlas, and a Latin letter has the font's own advance. Every width is a sum of Advance, so what is
//            measured is what is drawn; CellsOf rounds up to whole cells, so a wrapped row is never wider than its cells. Shapes have u = v = 0, the atlas's full cell, so shapes and text
//            are still one run and one draw call.
// Pictures:  a rectangle with a picture (AddPicture), named by its file or by a name the game gave to a texture of its own
//            (render/Overlay.h SetPicture). The batch keeps names, so it needs no Direct3D and a batch kept over a lost
//            device stays good.
// Order:     what is added later lies over what was added before, pictures, shapes and text alike. The list is cut into
//            runs of one picture ("" for shapes and text), and each run is one draw call: the caller that adds all
//            papers, then all pictures, then all text pays for fewer calls than one that goes card by card.
// Limits:    at most kMaxVertices; what does not fit is dropped whole (a rectangle is never half drawn), and Full()
//            says so.
#pragma once

#include "render/Font12.h"
#include "render/Font5x7.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <string>
#include <utility>
#include <vector>

namespace dl
{

struct OverlayVertex
{
    float x;
    float y;
    float r;
    float g;
    float b;
    float a;
    float u;    ///< the place in the picture (smooth letters: in the atlas), 0 .. 1 from its left; 0 for shapes and dots
    float v;    ///< ... and from its top
    float halo; ///< 1: the soft dark round a smooth letter, not the letter; else 0
};
static_assert(sizeof(OverlayVertex) == 36,
              "the input layout of the overlay (render/Overlay.cpp) assumes 36 bytes per vertex");

struct OverlayColor
{
    float r = 1.0f;
    float g = 1.0f;
    float b = 1.0f;
    float a = 1.0f;
};

/// The part of a picture that is shown, 0 .. 1 from its top left: the whole of it unless the caller cuts it.
struct PictureCrop
{
    float left = 0.0f;
    float top = 0.0f;
    float right = 1.0f;
    float bottom = 1.0f;
};

/// Neighbours in the list with the same picture: one draw call.
struct OverlayRun
{
    std::string picture; ///< "" for shapes and text
    int first = 0;       ///< its first vertex
    int count = 0;       ///< its vertices
};

/// The plain card in the place of a picture that cannot be read: a warm grey, so a hole in the data is seen and the page
/// around it stays readable.
constexpr OverlayColor kMissingPicture = {0.55f, 0.52f, 0.47f, 1.0f};

enum class Face
{
    Small, ///< 5 x 7, the English capitals
    Dot12, ///< 12-dot, Japanese
};

class OverlayBatch
{
  public:
    /// The face of all text (set once, before the first frame).
    static Face& FaceNow()
    {
        static Face face = Face::Small;
        return face;
    }
    static void SetFace(Face face)
    {
        FaceNow() = face;
    }
    /// Whether the 12-dot face is drawn smooth, from the atlas (font12::kAtlasPath), or in its dots.
    static bool Smooth()
    {
        return !Advances().empty();
    }
    /// The advances of the atlas's glyphs (font12::ReadAdvances); none: the dots.
    static void SetSmooth(std::vector<float> advances)
    {
        Advances() = std::move(advances);
    }
    /// From a glyph of the 12-dot face to the next, in font pixels.
    static float Advance(const font12::Glyph& g)
    {
        const bool atlas = Smooth() && &g != &font12::kBox;
        return atlas ? Advances()[static_cast<std::size_t>(&g - font12::kGlyphs)] : static_cast<float>(g.advance);
    }
    static constexpr char kNotAscii = 1; ///< what the 5 x 7 face is asked for a character that is not ASCII (it has no glyph: the box)
    /// The 12-dot face: screen pixels per font pixel for a 5 x 7 pixel of `scale` (12 rows about as high as 7). Dots need a whole number,
    /// at least 1; smooth letters are never lower than 16 pixels, because the strokes of a kanji of 12 are thinner than a pixel and run together.
    static float Pixel(float scale)
    {
        return std::max(Smooth() ? 16.0f / 12.0f : 1.0f, std::round(scale * 7.0f / 12.0f));
    }
    static constexpr int kMaxVertices =
        240000; ///< 40000 rectangles: the HUD needs a few hundred, the map (smooth ink) up to ~50000 vertices

    void Clear()
    {
        m_count = 0;
        m_full = false;
        m_runs.clear();
    }

    /// A filled rectangle. Nothing for a width or height that is not above 0.
    void AddRect(float x, float y, float w, float h, const OverlayColor& c)
    {
        AddQuad("", x, y, w, h, c, {0.0f, 0.0f, 0.0f, 0.0f});
    }

    /// A rectangle with the picture `picture`: a file (UTF-8, relative to the working folder) or a name given to
    /// Overlay::SetPicture. Its colours are multiplied by `tint` (white: as they are; a lower alpha: see-through), and
    /// `crop` is the part of it that fills the rectangle. The border of a photo is the caller's: a larger AddRect before.
    /// A picture that cannot be read is a plain card (kMissingPicture).
    void AddPicture(float x, float y, float w, float h, const std::string& picture, const OverlayColor& tint = {},
                    const PictureCrop& crop = {})
    {
        AddQuad(picture, x, y, w, h, tint, crop);
    }

    /// A rectangle of w x h round its centre (cx, cy), turned by `angle` (radians, positive to the right), with a picture or, for
    /// "", in the colour `tint` alone.
    void AddTilted(float cx, float cy, float w, float h, float angle, const std::string& picture, const OverlayColor& tint = {})
    {
        if (!(w > 0.0f) || !(h > 0.0f))
        {
            return;
        }
        if (m_count + 6 > kMaxVertices)
        {
            m_full = true;
            return;
        }
        StartRun(picture);
        const float s = std::sin(angle);
        const float c = std::cos(angle);
        // the same two triangles as AddQuad, each corner turned round the centre
        for (const auto& [u, v] : {std::pair{0.0f, 0.0f}, {1.0f, 0.0f}, {1.0f, 1.0f}, {0.0f, 0.0f}, {1.0f, 1.0f}, {0.0f, 1.0f}})
        {
            const float x = (u - 0.5f) * w;
            const float y = (v - 0.5f) * h;
            const float shown = picture.empty() ? 0.0f : 1.0f; // a shape stays in the corner of the atlas
            Put(cx + x * c - y * s, cy + x * s + y * c, tint, shown * u, shown * v);
        }
    }

    /// Adds every vertex of `other` (a layer that was built earlier and kept), its pictures too. Dropped whole when it
    /// does not fit.
    void Append(const OverlayBatch& other)
    {
        if (other.m_count <= 0)
        {
            return;
        }
        if (m_count + other.m_count > kMaxVertices)
        {
            m_full = true;
            return;
        }
        for (const OverlayRun& run : other.m_runs)
        {
            StartRun(run.picture);
            m_runs.back().count += run.count;
        }
        for (int i = 0; i < other.m_count; ++i)
        {
            m_vertices[static_cast<std::size_t>(m_count++)] = other.m_vertices[static_cast<std::size_t>(i)];
        }
    }

    /// A filled triangle (any order of the corners: the overlay is drawn without culling).
    void AddTriangle(float x0, float y0, float x1, float y1, float x2, float y2, const OverlayColor& c)
    {
        if (m_count + 3 > kMaxVertices)
        {
            m_full = true;
            return;
        }
        StartRun("");
        Put(x0, y0, c);
        Put(x1, y1, c);
        Put(x2, y2, c);
    }

    /// A line of `thickness` pixels from (x0, y0) to (x1, y1), flat ended. Nothing for a line without length.
    void AddLine(float x0, float y0, float x1, float y1, float thickness, const OverlayColor& c)
    {
        const float dx = x1 - x0;
        const float dy = y1 - y0;
        const float length = std::sqrt(dx * dx + dy * dy);
        if (!(length > 1.0e-4f) || !(thickness > 0.0f))
        {
            return;
        }
        if (m_count + 6 > kMaxVertices)
        {
            m_full = true;
            return;
        }
        const float nx = -dy / length * 0.5f * thickness;
        const float ny = dx / length * 0.5f * thickness;
        StartRun("");
        Put(x0 + nx, y0 + ny, c);
        Put(x1 + nx, y1 + ny, c);
        Put(x1 - nx, y1 - ny, c);
        Put(x0 + nx, y0 + ny, c);
        Put(x1 - nx, y1 - ny, c);
        Put(x0 - nx, y0 - ny, c);
    }

    /// A frame of `thickness` inside the rectangle.
    void AddFrame(float x, float y, float w, float h, float thickness, const OverlayColor& c)
    {
        AddRect(x, y, w, thickness, c);
        AddRect(x, y + h - thickness, w, thickness, c);
        AddRect(x, y + thickness, thickness, h - 2.0f * thickness, c);
        AddRect(x + w - thickness, y + thickness, thickness, h - 2.0f * thickness, c);
    }

    /// Text with its top-left corner at (x, y). Returns its width in screen pixels.
    float AddText(float x, float y, float scale, const char* text, const OverlayColor& c)
    {
        return AddLetters(x, y, scale, text, c, 0.0f);
    }

    /// What makes the AddText at the same place readable over a bright picture, added before it: a soft edge two font pixels wide
    /// round every smooth letter; for dots, which have no such edge, the text once more, a dot down and right.
    void AddTextShadow(float x, float y, float scale, const char* text, const OverlayColor& c)
    {
        const bool smooth = FaceNow() == Face::Dot12 && Smooth();
        const float dot = smooth ? 0.0f : FaceNow() == Face::Dot12 ? Pixel(scale) : scale;
        AddLetters(x + dot, y + dot, scale, text, c, smooth ? 1.0f : 0.0f);
    }

    /// The width of `text` at `scale` (the 5 x 7 face: without the gap after the last character).
    static float TextWidth(const char* text, float scale)
    {
        if (text == nullptr)
        {
            return 0.0f;
        }
        if (FaceNow() == Face::Dot12)
        {
            float pixels = 0.0f;
            for (const char* p = text; *p != 0;)
            {
                pixels += Advance(font12::Find(font12::Next(p)));
            }
            return pixels * Pixel(scale);
        }
        const int n = Cells(text);
        return n == 0 ? 0.0f : static_cast<float>(n * font::kAdvance - (font::kAdvance - font::kGlyphWidth)) * scale;
    }

    static float TextHeight(float scale)
    {
        return FaceNow() == Face::Dot12 ? static_cast<float>(font12::kHeight) * Pixel(scale)
                                        : static_cast<float>(font::kGlyphHeight) * scale;
    }

    /// The width of one cell at `scale`: a letter of the 5 x 7 face, a Latin letter (half a kanji) of the 12-dot face.
    static float CellWidth(float scale)
    {
        return FaceNow() == Face::Dot12 ? static_cast<float>(font12::kHalf) * Pixel(scale)
                                        : static_cast<float>(font::kAdvance) * scale;
    }

    /// The cells of one code point: 1, or 2 for a kanji, a kana, a full-width sign or a smooth letter wider than one, in the 12-dot face.
    static int CellsOf(char32_t code)
    {
        return FaceNow() == Face::Dot12 && Advance(font12::Find(code)) > static_cast<float>(font12::kHalf) ? 2 : 1;
    }

    /// The cells of `text` (what a line of so many cells holds: render/Hud.h WrapText).
    static int Cells(const char* text)
    {
        int n = 0;
        for (const char* p = text; p != nullptr && *p != 0;)
        {
            n += CellsOf(font12::Next(p));
        }
        return n;
    }

    int Count() const
    {
        return m_count;
    }

    bool Full() const
    {
        return m_full;
    }

    const OverlayVertex* Data() const
    {
        return m_vertices.data();
    }

    /// The runs in the order they are drawn; together they cover the vertices 0 .. Count() - 1 without a gap.
    const std::vector<OverlayRun>& Runs() const
    {
        return m_runs;
    }

  private:
    static std::vector<float>& Advances()
    {
        static std::vector<float> advances;
        return advances;
    }

    /// Two triangles with a picture ("": none). Nothing for a width or height that is not above 0.
    void AddQuad(const std::string& picture, float x, float y, float w, float h, const OverlayColor& c, const PictureCrop& crop,
                 float halo = 0.0f)
    {
        if (!(w > 0.0f) || !(h > 0.0f))
        {
            return;
        }
        if (m_count + 6 > kMaxVertices)
        {
            m_full = true;
            return;
        }
        StartRun(picture);
        // two triangles, clockwise on the screen (y down): (x0 y0) (x1 y0) (x1 y1), (x0 y0) (x1 y1) (x0 y1)
        const float x1 = x + w;
        const float y1 = y + h;
        Put(x, y, c, crop.left, crop.top, halo);
        Put(x1, y, c, crop.right, crop.top, halo);
        Put(x1, y1, c, crop.right, crop.bottom, halo);
        Put(x, y, c, crop.left, crop.top, halo);
        Put(x1, y1, c, crop.right, crop.bottom, halo);
        Put(x, y1, c, crop.left, crop.bottom, halo);
    }

    /// The cell of `g` with its margin, each font pixel `px` screen pixels; as wide as its advance.
    void AddSmooth(float x, float y, float px, const font12::Glyph& g, const OverlayColor& c, float halo)
    {
        const int cell = font12::AtlasCell(g);
        const float columns = static_cast<float>(font12::kAtlasColumns);
        const float rows = static_cast<float>(font12::kAtlasRows);
        const float left = static_cast<float>(cell % font12::kAtlasColumns);
        const float top = static_cast<float>(cell / font12::kAtlasColumns);
        const float margin = static_cast<float>(font12::kAtlasMargin);
        const float wide = Advance(g) + 2.0f * margin;
        const float high = static_cast<float>(font12::kAtlasCell);
        AddQuad("", x - margin * px, y - margin * px, wide * px, high * px, c,
                {left / columns, top / rows, (left + wide / high) / columns, (top + 1.0f) / rows}, halo);
    }

    /// The vertices that follow belong to `picture`: a new run, unless the last one has the same picture already.
    void StartRun(const std::string& picture)
    {
        if (m_runs.empty() || m_runs.back().picture != picture)
        {
            m_runs.push_back({picture, m_runs.empty() ? 0 : m_runs.back().first + m_runs.back().count, 0});
        }
    }

    /// The letters of AddText, or with `halo` 1 the soft edge round them.
    float AddLetters(float x, float y, float scale, const char* text, const OverlayColor& c, float halo)
    {
        if (text == nullptr || !(scale > 0.0f))
        {
            return 0.0f;
        }
        float pen = x;
        for (const char* p = text; *p != 0;)
        {
            const char32_t code = font12::Next(p);
            if (FaceNow() == Face::Dot12)
            {
                const font12::Glyph& g = font12::Find(code);
                const float px = Pixel(scale);
                if (Smooth() && &g != &font12::kBox)
                {
                    AddSmooth(pen, y, px, g, c, halo);
                }
                else
                {
                    AddRuns(pen, y, px, 12, font12::kHeight, [&](int col, int row) { return font12::Lit(g, col, row); }, c);
                }
                pen += Advance(g) * px;
            }
            else
            {
                const font::Glyph& g = font::Find(code < 0x80 ? static_cast<char>(code) : kNotAscii); // not ASCII: the box
                AddRuns(pen, y, scale, font::kGlyphWidth, font::kGlyphHeight, [&](int col, int row) { return font::Lit(g, col, row); }, c);
                pen += static_cast<float>(font::kAdvance) * scale;
            }
        }
        return TextWidth(text, scale);
    }

    /// The lit pixels of a glyph of `cols` x `rows` (lit(col, row)), a rectangle per run of a row, each pixel `px` screen pixels.
    template <class LitFn>
    void AddRuns(float x, float y, float px, int cols, int rows, LitFn lit, const OverlayColor& c)
    {
        for (int row = 0; row < rows; ++row)
        {
            int col = 0;
            while (col < cols)
            {
                if (!lit(col, row))
                {
                    ++col;
                    continue;
                }
                int end = col;
                while (end < cols && lit(end, row))
                {
                    ++end;
                }
                AddRect(x + static_cast<float>(col) * px, y + static_cast<float>(row) * px, static_cast<float>(end - col) * px, px, c);
                col = end;
            }
        }
    }

    void Put(float x, float y, const OverlayColor& c, float u = 0.0f, float v = 0.0f, float halo = 0.0f)
    {
        m_vertices[static_cast<std::size_t>(m_count++)] = OverlayVertex{x, y, c.r, c.g, c.b, c.a, u, v, halo};
        ++m_runs.back().count;
    }

    // WHY no {}: only the first m_count vertices are ever read. With {} MSVC built a constant of all 240000 vertices
    // for each batch it compiled (about 4.5 GB per test that includes this file), and six such builds side by side
    // filled the page file (tests/run_tests.ps1 $buildMemoryLimit).
    std::array<OverlayVertex, kMaxVertices> m_vertices;
    std::vector<OverlayRun> m_runs;
    int m_count = 0;
    bool m_full = false;
};

} // namespace dl
