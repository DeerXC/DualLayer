// test_overlay.cpp - tests of the parts of the screen overlay that need no window and no GPU: the font
// (src/render/Font5x7.h), the batch of rectangles and text (src/render/OverlayBatch.h) and the choice of prompts
// (src/scene/Prompts.h).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_overlay.cpp -o test_overlay
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only overlay
// Header-only: there is no .cpp to add to the project. What is checked:
//   1. the font: every letter, digit and sign that the game writes has its own glyph; a small letter is drawn as its
//      capital; an unknown character is a box; some glyphs pixel by pixel ('E', 'T', '1')
//   2. the batch: a rectangle is six vertices with the right corners and colour; a frame is four rectangles round the
//      inside of its box; text covers exactly the lit pixels of its glyphs (the area is counted), its width is n * 6 -
//      1 font pixels; a full batch drops whole rectangles and says so; nothing for a size that is not above 0
//   4. the 12-dot face (src/render/Font12.h, the glyphs of tools/font/bake.py): UTF-8 is read a code point at a time and a
//      broken sequence is one U+FFFD that still moves on; the table is sorted, a kana is 12 pixels wide and a Latin letter
//      6, a character that is not baked is the box; with the face chosen, the height, the widths and the cells follow
//      it, and text covers exactly the lit pixels at whole screen pixels per font pixel; smooth, a glyph
//      is one rectangle with its cell of the atlas and its own advance, the list of another table is refused, and every shape reads the full cell
//   5. the pictures: the runs of one picture in the order they were added, neighbours merged, shapes and text a run of
//      their own; the corners of the picture and of a part of it; a kept layer brings its pictures; a full batch drops a
//      picture whole and starts no run for it
//   3. the prompts: nothing unless the body walks; a shut thing in reach in the evening wins and says its verb (a mark
//      is read in the storm night too), then the map; nothing for a thing in the storm night; every prompt text can be drawn by
//      the font
// Returns 1 when a check fails.

#include "check.h"
#include "render/OverlayBatch.h"
#include "scene/Prompts.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <sstream>
#include <string>
#include <vector>
#include <cstring>
#include <iterator>

namespace
{

using dl::OverlayBatch;
using dl::OverlayColor;
namespace font = dl::font;
namespace prompt = dl::prompt;

bool Near(float a, float b, float eps = 1e-4f)
{
    return std::fabs(a - b) <= eps;
}

int LitPixels(const font::Glyph& g)
{
    int n = 0;
    for (int y = 0; y < font::kGlyphHeight; ++y)
    {
        for (int x = 0; x < font::kGlyphWidth; ++x)
        {
            n += font::Lit(g, x, y) ? 1 : 0;
        }
    }
    return n;
}

/// The area covered by the triangles of the batch (each triangle by the shoelace formula).
float Area(const OverlayBatch& b, int first = 0)
{
    float area = 0.0f;
    const dl::OverlayVertex* v = b.Data();
    for (int i = first; i + 2 < b.Count(); i += 3)
    {
        area += 0.5f * std::fabs((v[i + 1].x - v[i].x) * (v[i + 2].y - v[i].y) -
                                 (v[i + 2].x - v[i].x) * (v[i + 1].y - v[i].y));
    }
    return area;
}

void TestFont()
{
    const char* needed = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 :/.,-+=()!?'<>*";
    for (const char* p = needed; *p != '\0'; ++p)
    {
        CHECK(&font::Find(*p) != &font::kMissing);
    }
    CHECK(&font::Find('e') == &font::Find('E') && &font::Find('z') == &font::Find('Z'));
    CHECK(&font::Find('~') == &font::kMissing && LitPixels(font::kMissing) == 5 + 5 + 5 * 2);
    CHECK(LitPixels(font::Find(' ')) == 0);
    const font::Glyph& e =
        font::Find('E'); // the top row is full, the middle row is four from the left, the left column is full
    for (int x = 0; x < 5; ++x)
    {
        CHECK(font::Lit(e, x, 0) && font::Lit(e, x, 6));
    }
    CHECK(font::Lit(e, 3, 3) && !font::Lit(e, 4, 3));
    for (int y = 0; y < 7; ++y)
    {
        CHECK(font::Lit(e, 0, y));
    }
    const font::Glyph& t = font::Find('T');
    CHECK(LitPixels(t) == 5 + 6);
    const font::Glyph& one = font::Find('1');
    CHECK(font::Lit(one, 2, 0) && font::Lit(one, 1, 1) && LitPixels(one) == 1 + 2 + 4 + 3);
    CHECK(!font::Lit(e, -1, 0) && !font::Lit(e, 5, 0) && !font::Lit(e, 0, 7)); // outside: not lit
}

void TestBatch()
{
    static OverlayBatch b;
    const OverlayColor red{1.0f, 0.0f, 0.0f, 0.5f};
    b.AddRect(10.0f, 20.0f, 30.0f, 40.0f, red);
    CHECK(b.Count() == 6 && Near(Area(b), 1200.0f));
    float minX = 1e9f;
    float maxX = -1e9f;
    float minY = 1e9f;
    float maxY = -1e9f;
    for (int i = 0; i < 6; ++i)
    {
        const dl::OverlayVertex& v = b.Data()[i];
        minX = std::fmin(minX, v.x);
        maxX = std::fmax(maxX, v.x);
        minY = std::fmin(minY, v.y);
        maxY = std::fmax(maxY, v.y);
        CHECK(v.r == 1.0f && v.g == 0.0f && v.a == 0.5f);
    }
    CHECK(minX == 10.0f && maxX == 40.0f && minY == 20.0f && maxY == 60.0f);
    b.AddRect(0.0f, 0.0f, 0.0f, 5.0f, red); // nothing for a size that is not above 0
    b.AddRect(0.0f, 0.0f, 5.0f, -1.0f, red);
    CHECK(b.Count() == 6);
    b.Clear();
    b.AddFrame(0.0f, 0.0f, 100.0f, 50.0f, 4.0f, red); // the ring inside the box
    CHECK(b.Count() == 24 && Near(Area(b), 100.0f * 50.0f - 92.0f * 42.0f));
    b.Clear();
    const float scale = 3.0f;
    const char* text = "E TAKE";
    const float width = b.AddText(5.0f, 7.0f, scale, text, red);
    CHECK(Near(width, static_cast<float>(6 * 6 - 1) * scale) && Near(width, OverlayBatch::TextWidth(text, scale)));
    int lit = 0;
    for (const char* p = text; *p != '\0'; ++p)
    {
        lit += LitPixels(font::Find(*p));
    }
    CHECK(Near(Area(b), static_cast<float>(lit) * scale * scale, 1e-2f)); // exactly the lit pixels, none twice
    bool inside = true;
    for (int i = 0; i < b.Count(); ++i)
    {
        const dl::OverlayVertex& v = b.Data()[i];
        inside = inside && v.x >= 5.0f && v.x <= 5.0f + width && v.y >= 7.0f &&
                 v.y <= 7.0f + OverlayBatch::TextHeight(scale);
    }
    CHECK(inside);
    CHECK(b.Count() < lit * 6); // runs of pixels are merged: fewer rectangles than lit pixels
    CHECK(OverlayBatch::TextWidth("", 2.0f) == 0.0f && OverlayBatch::TextWidth(nullptr, 2.0f) == 0.0f);
    CHECK(b.AddText(0.0f, 0.0f, 0.0f, "A", red) == 0.0f);
    // a full batch drops whole rectangles and says so
    static OverlayBatch full;
    for (int i = 0; i < OverlayBatch::kMaxVertices / 6 + 10; ++i)
    {
        full.AddRect(0.0f, 0.0f, 1.0f, 1.0f, red);
    }
    CHECK(full.Count() == OverlayBatch::kMaxVertices && full.Full());
    full.Clear();
    CHECK(full.Count() == 0 && !full.Full());
    // a layer kept from an earlier frame is added whole; one that does not fit is dropped whole and the batch says so
    static OverlayBatch kept;
    static OverlayBatch target;
    kept.Clear();
    target.Clear();
    kept.AddRect(0.0f, 0.0f, 10.0f, 10.0f, {1.0f, 0.0f, 0.0f, 1.0f});
    kept.AddTriangle(0.0f, 0.0f, 5.0f, 0.0f, 0.0f, 5.0f, {0.0f, 1.0f, 0.0f, 1.0f});
    target.AddRect(1.0f, 1.0f, 2.0f, 2.0f, {0.0f, 0.0f, 1.0f, 1.0f});
    target.Append(kept);
    CHECK(target.Count() == 6 + 9 && !target.Full());
    CHECK(Near(target.Data()[6].r, 1.0f) && Near(target.Data()[12].g, 1.0f));
    static OverlayBatch nothing; // (static: a batch is too large for the stack)
    target.Append(nothing);
    CHECK(target.Count() == 15);
    while (!target.Full())
    {
        target.AddRect(0.0f, 0.0f, 1.0f, 1.0f, {1.0f, 1.0f, 1.0f, 1.0f});
    }
    const int before = target.Count();
    target.Append(kept);
    CHECK(target.Count() == before && target.Full());
}

void TestShapes()
{
    static OverlayBatch b;
    const OverlayColor c{0.2f, 0.4f, 0.6f, 0.8f};
    b.AddTriangle(0.0f, 0.0f, 10.0f, 0.0f, 0.0f, 10.0f, c);
    CHECK(b.Count() == 3 && Near(Area(b), 50.0f) && b.Data()[1].x == 10.0f && b.Data()[2].g == 0.4f);
    b.Clear();
    b.AddLine(0.0f, 0.0f, 10.0f, 0.0f, 2.0f, c); // a line of 10 x 2
    CHECK(b.Count() == 6 && Near(Area(b), 20.0f, 1e-3f));
    b.Clear();
    b.AddLine(0.0f, 0.0f, 6.0f, 8.0f, 2.0f, c); // any direction: the same area (length 10)
    CHECK(Near(Area(b), 20.0f, 1e-3f));
    float minY = 1e9f;
    for (int i = 0; i < b.Count(); ++i)
    {
        minY = std::fmin(minY, b.Data()[i].y);
    }
    CHECK(minY < 0.0f); // the thickness is on both sides of the line
    b.Clear();
    b.AddLine(1.0f, 1.0f, 1.0f, 1.0f, 2.0f, c); // no length, no thickness: nothing
    b.AddLine(0.0f, 0.0f, 5.0f, 0.0f, 0.0f, c);
    b.AddLine(0.0f, 0.0f, 5.0f, 0.0f, -1.0f, c);
    CHECK(b.Count() == 0);
    // a full batch drops whole shapes, triangles and lines too
    for (int i = 0; i < OverlayBatch::kMaxVertices / 6; ++i)
    {
        b.AddRect(0.0f, 0.0f, 1.0f, 1.0f, c);
    }
    CHECK(b.Count() == OverlayBatch::kMaxVertices - OverlayBatch::kMaxVertices % 6 && !b.Full());
    b.AddLine(0.0f, 0.0f, 5.0f, 0.0f, 1.0f, c);
    b.AddTriangle(0.0f, 0.0f, 1.0f, 0.0f, 0.0f, 1.0f, c);
    b.AddRect(0.0f, 0.0f, 1.0f, 1.0f, c);
    CHECK(b.Count() <= OverlayBatch::kMaxVertices && b.Full());
    b.Clear();
    CHECK(b.Count() == 0 && !b.Full());
}

/// The runs as "first+count name, ..." in one line, and whether they cover the vertices without a gap.
std::string Runs(const OverlayBatch& b)
{
    std::string line;
    int next = 0;
    for (const dl::OverlayRun& run : b.Runs())
    {
        CHECK(run.first == next && run.count > 0);
        next = run.first + run.count;
        line += (line.empty() ? "" : ", ") + std::to_string(run.first) + "+" + std::to_string(run.count) + " " +
                (run.picture.empty() ? "-" : run.picture);
    }
    CHECK(next == b.Count());
    return line;
}

void TestPictures()
{
    static OverlayBatch b;
    const OverlayColor white{1.0f, 1.0f, 1.0f, 1.0f};
    CHECK(b.Runs().empty());
    // paper, picture, its number, then a second card with the same picture twice
    b.AddRect(0.0f, 0.0f, 50.0f, 60.0f, white);
    b.AddFrame(0.0f, 0.0f, 50.0f, 60.0f, 1.0f, white);
    b.AddPicture(5.0f, 5.0f, 40.0f, 40.0f, "a.png");
    b.AddLine(0.0f, 0.0f, 9.0f, 9.0f, 1.0f, white);
    b.AddTriangle(0.0f, 0.0f, 9.0f, 0.0f, 0.0f, 9.0f, white);
    b.AddPicture(5.0f, 65.0f, 40.0f, 40.0f, "photo:E1");
    b.AddPicture(5.0f, 125.0f, 40.0f, 40.0f, "photo:E1");
    b.AddPicture(5.0f, 185.0f, 40.0f, 40.0f, "a.png");
    CHECK(Runs(b) == "0+30 -, 30+6 a.png, 36+9 -, 45+12 photo:E1, 57+6 a.png");
    // the picture's corners lie at the rectangle's, each with its colour; a shape reads the corner of its white texel
    for (int i = 30; i < 36; ++i)
    {
        const dl::OverlayVertex& v = b.Data()[i];
        CHECK(v.u == (v.x == 5.0f ? 0.0f : 1.0f) && v.v == (v.y == 5.0f ? 0.0f : 1.0f) && v.r == 1.0f && v.a == 1.0f);
    }
    CHECK(b.Data()[0].u == 0.0f && b.Data()[2].u == 0.0f && b.Data()[2].v == 0.0f);
    // a kept layer: its first run joins the last one of the same picture, the rest follow
    static OverlayBatch target;
    target.AddPicture(0.0f, 0.0f, 1.0f, 1.0f, "a.png");
    target.AddRect(0.0f, 0.0f, 1.0f, 1.0f, white);
    target.Append(b);
    CHECK(Runs(target) == "0+6 a.png, 6+36 -, 42+6 a.png, 48+9 -, 57+12 photo:E1, 69+6 a.png");
    // a part of the picture, tinted and half see-through; nothing for a size that is not above 0, and no empty run
    b.Clear();
    CHECK(b.Runs().empty());
    b.AddPicture(0.0f, 0.0f, 0.0f, 10.0f, "a.png");
    CHECK(b.Runs().empty() && b.Count() == 0);
    b.AddPicture(10.0f, 20.0f, 30.0f, 40.0f, "a.png", {0.5f, 0.6f, 0.7f, 0.25f}, {0.1f, 0.2f, 0.6f, 0.9f});
    for (int i = 0; i < 6; ++i)
    {
        const dl::OverlayVertex& v = b.Data()[i];
        CHECK(v.u == (v.x == 10.0f ? 0.1f : 0.6f) && v.v == (v.y == 20.0f ? 0.2f : 0.9f));
        CHECK(v.r == 0.5f && v.g == 0.6f && v.b == 0.7f && v.a == 0.25f);
    }
    // a full batch: the picture is dropped whole and leaves no run
    b.Clear();
    for (int i = 0; i < OverlayBatch::kMaxVertices / 6; ++i)
    {
        b.AddRect(0.0f, 0.0f, 1.0f, 1.0f, white);
    }
    b.AddPicture(0.0f, 0.0f, 1.0f, 1.0f, "a.png");
    CHECK(b.Full() && b.Runs().size() == 1 && b.Runs()[0].count == b.Count());
}

void TestPrompts()
{
    prompt::Input in;
    CHECK(prompt::Choose(in).kind == prompt::Kind::Count); // not active: nothing
    in.active = true;
    CHECK(prompt::Choose(in).kind == prompt::Kind::Count); // nothing in reach: nothing
    {
        prompt::Input held = in; // a thing to push gripped: E only lets go, whatever else is in reach
        held.gripping = true;
        held.thing = prompt::Kind::Push;
        CHECK(prompt::Choose(held).kind == prompt::Kind::LetGo);
        held.moveTold = false; // the first one: the keys that move it come first
        CHECK(prompt::Choose(held).kind == prompt::Kind::Move);
        CHECK(std::string(prompt::TextOf(prompt::Kind::Push).verb) == "GRAB" && std::string(prompt::TextOf(prompt::Kind::LetGo).verb) == "LET GO");
    }
    // a shut thing in reach, before the storm only, with the prompt of its verb; a mark is read in the storm night
    // too
    const prompt::Kind verbs[4] = {prompt::Kind::Open, prompt::Kind::Push, prompt::Kind::Take, prompt::Kind::Give};
    for (const prompt::Kind v : verbs)
    {
        in.thing = v;
        in.state = dl::scene::kStateEvening;
        CHECK(prompt::Choose(in).kind == v && Near(prompt::Choose(in).alpha, 1.0f));
        in.state = dl::scene::kStateStorm;
        CHECK(prompt::Choose(in).kind == prompt::Kind::Count);
    }
    in.thing = prompt::Kind::Open;
    in.state = dl::scene::kStateNoon; // noon is as the evening
    CHECK(prompt::Choose(in).kind == prompt::Kind::Open);
    in.thing = prompt::Kind::Read;
    in.state = dl::scene::kStateEvening;
    CHECK(prompt::Choose(in).kind == prompt::Kind::Read);
    in.state = dl::scene::kStateStorm;
    CHECK(prompt::Choose(in).kind == prompt::Kind::Read && Near(prompt::Choose(in).alpha, 1.0f));
    in.state = dl::scene::kStateEvening;
    in.thing = prompt::Kind::Open;
    in.active = false; // sinking or flying: E means nothing
    CHECK(prompt::Choose(in).kind == prompt::Kind::Count);
    // the map is offered last of all: anything else comes first, nothing when not active
    in = prompt::Input{};
    in.active = true;
    in.offerMap = true;
    CHECK(prompt::Choose(in).kind == prompt::Kind::Map && Near(prompt::Choose(in).alpha, prompt::kMapAlpha));
    in.thing = prompt::Kind::Open;
    CHECK(prompt::Choose(in).kind == prompt::Kind::Open);
    in.active = false;
    CHECK(prompt::Choose(in).kind == prompt::Kind::Count);
    for (int k = 0; k < prompt::kKindCount; ++k) // every text can be drawn
    {
        const prompt::Text text = prompt::TextOf(static_cast<prompt::Kind>(k));
        CHECK(std::strlen(text.key) > 0 && std::strlen(text.verb) > 0);
        for (const char* p = text.verb; *p != '\0'; ++p)
        {
            CHECK(&font::Find(*p) != &font::kMissing);
        }
        for (const char* p = text.key; *p != '\0'; ++p)
        {
            CHECK(&font::Find(*p) != &font::kMissing);
        }
    }
}

/// Which prompt the screen shows when several things ask for a key at once (prompt::OnScreen).
void TestOnScreen()
{
    using prompt::Kind;
    const prompt::Shown thing{Kind::Read, 1.0f, "a mark"};
    const prompt::Shown map{Kind::Map, prompt::kMapAlpha};
    const auto kind = [](const prompt::Shown& at, const prompt::Asked& now) { return prompt::OnScreen(at, now).kind; };
    prompt::Asked now;
    CHECK(kind({}, now) == Kind::Count);
    CHECK(kind(thing, now) == Kind::Read && std::string(prompt::OnScreen(thing, now).label) == "a mark");
    CHECK(kind(map, now) == Kind::Map && Near(prompt::OnScreen(map, now).alpha, prompt::kMapAlpha));
    // what is only told takes the place of the map at most
    now.notebook = true;
    CHECK(kind({}, now) == Kind::Notebook && kind(map, now) == Kind::Notebook && kind(thing, now) == Kind::Read);
    now.walk = true;
    CHECK(kind({}, now) == Kind::Walk && kind(thing, now) == Kind::Read);
    now.lesson = Kind::Raise;
    CHECK(kind({}, now) == Kind::Raise && kind(map, now) == Kind::Raise && kind(thing, now) == Kind::Read);
    // each further one that asks comes before those so far
    now.way = Kind::GoUp;
    CHECK(kind({}, now) == Kind::GoUp && kind(map, now) == Kind::GoUp && kind(thing, now) == Kind::GoUp);
    CHECK(kind({Kind::LetGo, 1.0f}, now) == Kind::LetGo); // her hands are on a thing to push
    now.lineHasKey = true;
    CHECK(kind(thing, now) == Kind::Raise); // her hands are full: E does nothing here, and the lesson has room
    now.line = Kind::PutDown;
    CHECK(kind(thing, now) == Kind::PutDown);
    now.person = true;
    CHECK(kind(thing, now) == Kind::Talk);
    now.beat = true;
    CHECK(kind(thing, now) == Kind::Talk); // a key that cannot be pressed yet is not shown
    now.beatKey = Kind::Shutter;
    CHECK(kind(thing, now) == Kind::Shutter);
    now.words = true;
    CHECK(kind(thing, now) == Kind::Shutter); // the scene's own key stands beside its line
    now.studio = true;
    CHECK(kind(thing, now) == Kind::Knock);
    now.beat = false;
    CHECK(kind(thing, now) == Kind::Raise); // the words alone, but for how the camera is used: they are about it
    now.lesson = Kind::Count;
    CHECK(kind(thing, now) == Kind::Count);
    now.talking = true;
    CHECK(kind(thing, now) == Kind::Count); // the line first
    now.lineRead = true;
    CHECK(kind(thing, now) == Kind::Photos);
    now.photosTold = true;
    CHECK(kind(thing, now) == Kind::Count);
}

void TestFace12()
{
    namespace f12 = dl::font12;
    const char* p = "A";
    CHECK(f12::Next(p) == U'A' && *p == 0);
    const char* a = "\xE3\x81\x82";                     // hiragana a, U+3042, in UTF-8
    p = a;
    CHECK(f12::Next(p) == 0x3042 && p == a + 3);
    const char* cut = "\xE3\x81";                         // cut short by the end of the string
    p = cut;
    CHECK(f12::Next(p) == f12::kNone && *p == 0);
    const char* bad = "\xFF" "A";                         // a byte that starts nothing, then a letter
    p = bad;
    CHECK(f12::Next(p) == f12::kNone && f12::Next(p) == U'A');
    bool sorted = true;
    for (std::size_t k = 1; k < std::size(f12::kGlyphs); ++k)
    {
        sorted = sorted && f12::kGlyphs[k - 1].code < f12::kGlyphs[k].code;
    }
    CHECK(sorted);
    CHECK(f12::Find(0x3042).advance == 12 && f12::Find(U'A').advance == 6);
    CHECK(&f12::Find(0x9F98) == &f12::kBox);               // a kanji the game does not show is not baked
    CHECK(f12::Lit(f12::Find(0x3042), 4, 0) && !f12::Lit(f12::Find(0x3042), 0, 0));

    OverlayBatch::SetFace(dl::Face::Dot12);
    CHECK(OverlayBatch::Pixel(2.0f) == 1.0f && OverlayBatch::Pixel(3.0f) == 2.0f && OverlayBatch::Pixel(4.0f) == 2.0f);
    CHECK(OverlayBatch::TextHeight(3.0f) == 24.0f && OverlayBatch::CellWidth(3.0f) == 12.0f);
    const char* mixed = "A\xE3\x81\x82";                 // "A" and hiragana a
    CHECK(OverlayBatch::TextWidth(mixed, 3.0f) == 36.0f && OverlayBatch::Cells(mixed) == 3);
    static OverlayBatch batch;
    batch.Clear();
    const float w = batch.AddText(0.0f, 0.0f, 3.0f, a, {});
    CHECK(w == 24.0f);
    int lit = 0;
    for (int y = 0; y < f12::kHeight; ++y)
    {
        for (int x = 0; x < 12; ++x)
        {
            lit += f12::Lit(f12::Find(0x3042), x, y) ? 1 : 0;
        }
    }
    float area = 0.0f;
    for (int k = 0; k + 5 < batch.Count(); k += 6)
    {
        const dl::OverlayVertex* v = batch.Data() + k;
        float x0 = v[0].x, x1 = v[0].x, y0 = v[0].y, y1 = v[0].y;
        for (int q = 1; q < 6; ++q)
        {
            x0 = std::min(x0, v[q].x);
            x1 = std::max(x1, v[q].x);
            y0 = std::min(y0, v[q].y);
            y1 = std::max(y1, v[q].y);
        }
        area += (x1 - x0) * (y1 - y0);
    }
    CHECK(std::fabs(area - static_cast<float>(lit) * 4.0f) < 0.01f); // two screen pixels a side for each font pixel

    // the list of the atlas: of the glyphs of the table it gives their advances; one glyph other, short or too many, nothing
    std::vector<std::string> lines;
    for (const f12::Glyph& g : f12::kGlyphs)
    {
        char line[32];
        std::snprintf(line, sizeof(line), "%04X\t%.2f\n", static_cast<unsigned>(g.code), g.code == U'A' ? 7.5 : static_cast<double>(g.advance));
        lines.push_back(line);
    }
    const auto read = [](const std::vector<std::string>& all)
    {
        std::string text;
        for (const std::string& line : all)
        {
            text += line;
        }
        std::istringstream in(text);
        return f12::ReadAdvances(in);
    };
    const std::vector<float> advances = read(lines);
    CHECK(advances.size() == std::size(f12::kGlyphs));
    std::vector<std::string> other = lines;
    other[100] = "9F98\t12.00\n";
    CHECK(read(other).empty());
    other = lines;
    other.pop_back();
    CHECK(read(other).empty());
    other = lines;
    other.push_back("FFFF\t12.00\n");
    CHECK(read(other).empty());

    // smooth letters: one rectangle a glyph with its own cell of the atlas, the next one after its own advance (A is 7.5 here)
    OverlayBatch::SetSmooth(advances);
    CHECK(OverlayBatch::TextHeight(2.0f) == 16.0f && OverlayBatch::TextHeight(3.0f) == 24.0f); // the smallest are 16 high, not 12
    batch.Clear();
    CHECK(batch.AddText(10.0f, 20.0f, 3.0f, mixed, {}) == 39.0f && batch.Count() == 12 && batch.Runs().size() == 1);
    CHECK(OverlayBatch::TextWidth(mixed, 3.0f) == 39.0f && OverlayBatch::Cells(mixed) == 4); // cells: room enough, never less
    for (int glyph = 0; glyph < 2; ++glyph)
    {
        const f12::Glyph& g = f12::Find(glyph == 0 ? U'A' : char32_t{0x3042});
        const int cell = f12::AtlasCell(g);
        const dl::OverlayVertex& first = batch.Data()[6 * glyph];    // its top left corner
        const dl::OverlayVertex& last = batch.Data()[6 * glyph + 2]; // its bottom right one
        CHECK(first.x == 10.0f + 15.0f * static_cast<float>(glyph) - 4.0f && first.y == 20.0f - 4.0f);
        CHECK(last.x - first.x == 2.0f * (OverlayBatch::Advance(g) + 4.0f) && last.y - first.y == 32.0f);
        CHECK(std::fabs(first.u * 32.0f - static_cast<float>(cell % 32)) < 1e-4f);
        CHECK(std::fabs(first.v * static_cast<float>(f12::kAtlasRows) - static_cast<float>(cell / 32)) < 1e-4f);
        CHECK(first.halo == 0.0f);
    }
    CHECK(f12::AtlasCell(f12::kGlyphs[0]) == 1); // cell 0 is the shapes'
    CHECK(static_cast<int>(std::size(f12::kGlyphs)) < f12::kAtlasColumns * f12::kAtlasRows);
    batch.Clear();
    batch.AddTextShadow(10.0f, 20.0f, 3.0f, "A", {});
    CHECK(batch.Count() == 6 && batch.Data()[0].x == 6.0f && batch.Data()[0].halo == 1.0f); // the edge lies round the letter
    batch.Clear();
    batch.AddText(0.0f, 0.0f, 3.0f, "\xE9\xBE\x98", {}); // U+9F98 is not baked: the box, in rectangles of the full cell
    CHECK(batch.Count() > 6 && batch.Data()[2].u == 0.0f && batch.Data()[2].v == 0.0f);
    batch.Clear();
    batch.AddTilted(50.0f, 50.0f, 20.0f, 10.0f, 0.3f, "");
    CHECK(batch.Data()[2].u == 0.0f && batch.Data()[2].v == 0.0f); // a turned shape reads the full cell too
    OverlayBatch::SetSmooth({});
    batch.Clear();
    batch.AddTextShadow(10.0f, 20.0f, 3.0f, "-", {}); // the dots have their shadow a dot (2 pixels) down and right
    const float shadowX = batch.Data()[0].x;
    batch.Clear();
    batch.AddText(10.0f, 20.0f, 3.0f, "-", {});
    CHECK(shadowX == batch.Data()[0].x + 2.0f);

    OverlayBatch::SetFace(dl::Face::Small);
    CHECK(OverlayBatch::TextHeight(3.0f) == 21.0f && OverlayBatch::Cells(mixed) == 2); // the 5 x 7 face: one cell each, a box for the kana
}

} // namespace

int main()
{
    TestFont();
    TestBatch();
    TestShapes();
    TestPictures();
    TestPrompts();
    TestOnScreen();
    TestFace12();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
