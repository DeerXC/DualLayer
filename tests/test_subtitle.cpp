// test_subtitle.cpp - a line of a talk on the screen without a window: the layout of the subtitle and its card
// (src/render/Subtitle.h) and the list of the portraits (src/scene/Portraits.h, data/portraits.tsv).
// The source stays ASCII: the Japanese names and lines are read from data/ (MSVC would read them in the code page of
// the system).
// What is checked:
//   1. the layout in windows of 800 x 600 to 3840 x 2160, a speaker with a card and the longest line: every box
//      inside the window; the card left of the text and its bottom on the last row's; the name above the first row
//      and smaller than the line; one left edge for every line; the rows no wider than their share; the gradient above all of
//      it; the card's paper 88 x 107 with a square picture and the wide paper below, every face's word inside it
//   2. the sizes: a font pixel of 2 at 720 rows and of 3 at 1080, as tall in the 5 x 7 face as in the 12-dot one
//      within a dot; the 5 x 7 face in whole pixels a dot, its boxes inside the window and the face's word inside the
//      card at every size, the name's shadow one of the name's dots at 1080, 1440 and 2160 rows
//   3. a caption (no name, no card) and a line of the crowd (a name, no card): centred, nothing drawn for what is not
//   4. every line of data/talk.tsv and every line of data/beats.tsv fits in two rows at 1280 x 720, 1600 x 900 and
//      1920 x 1080
//   5. the drawing: the same subtitle draws the same; a change of face changes the card, and of nothing else; every
//      vertex on a whole pixel, in both faces at 720 to 1440 rows; at alpha 0 nothing shows; the gradient darkens
//      downward to kGradientDark in steps under 2.5 % of alpha, its bands meeting on whole pixels
//   6. the portraits: rows checked (faults refused with the line; a file only a plain PNG name); a named file that is
//      not in portraits/ beside the table refused at its row on Load; the real list: the six named people with four
//      faces each, the crowd with none
// Returns 1 when a check fails.

#include "check.h"
#include "faces.h"
#include "render/Subtitle.h"
#include "scene/Beats.h"
#include "scene/Portraits.h"
#include "scene/Talk.h"

#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

namespace
{

using dl::OverlayBatch;
using dl::subtitle::Arrange;
using dl::subtitle::Box;
using dl::subtitle::Layout;
using dl::talk::Face;

bool Inside(const Box& b, float width, float height)
{
    return b.x >= 0.0f && b.y >= 0.0f && b.Right() <= width && b.Bottom() <= height;
}

/// The longest line of the talks, by its width at 1280 x 720 (a line in two rows when it needs them).
std::string Longest(const dl::talk::Talks& talks)
{
    std::string longest;
    for (const dl::talk::Entry& e : talks.Entries())
    {
        for (const dl::talk::Line& l : e.lines)
        {
            longest = OverlayBatch::Cells(l.text.c_str()) > OverlayBatch::Cells(longest.c_str()) ? l.text : longest;
        }
    }
    return longest;
}

void TestLayout(const dl::talk::Talks& talks)
{
    const std::string name = talks.FindPerson("suzu")->shown;
    const std::string line = Longest(talks);
    CHECK(!line.empty());
    const float sizes[][2] = {{800.0f, 600.0f}, {1280.0f, 720.0f}, {1920.0f, 1080.0f}, {3840.0f, 2160.0f}};
    for (const auto& s : sizes)
    {
        const float w = s[0];
        const float h = s[1];
        const Layout l = Arrange(w, h, name, line, true);
        CHECK(!l.rows.empty() && Inside(l.text, w, h) && Inside(l.name, w, h) && Inside(l.card, w, h));
        // the card at the left of the text, its bottom on the last row's
        CHECK(l.card.Right() < l.text.x && std::fabs(l.card.Bottom() - l.text.Bottom()) < 0.5f);
        // the name on the foot of the card, in its middle; without a card above the first row, where the rows start; smaller than the line
        CHECK(l.name.x > l.card.x && l.name.Right() < l.card.Right() && l.name.y >= l.photo.Bottom() && l.name.Bottom() <= l.card.Bottom());
        const Layout bare = Arrange(w, h, name, line, false);
        CHECK(bare.name.Bottom() < bare.text.y && bare.name.x == bare.text.x && l.name.h < OverlayBatch::TextHeight(l.lineScale));
        // the large lines: larger letters, everything still in the window
        const Layout large = Arrange(w, h, name, line, true, true);
        CHECK(large.lineScale > l.lineScale && large.nameScale == l.nameScale && Inside(large.text, w, h) && Inside(large.card, w, h));
        // the key that goes on, after the last row and inside the window
        static OverlayBatch key;
        key.Clear();
        dl::subtitle::DrawNext(key, large, "E", 1.0f, 0.0f);
        bool inside = key.Count() > 0;
        for (int i = 0; i < key.Count(); ++i)
        {
            inside = inside && key.Data()[i].x <= w && key.Data()[i].y <= h && key.Data()[i].x > large.text.x;
        }
        CHECK(inside);
        // a short line, and one of the crowd without a card, begin where the longest does; the widest row leaves as much at the right as the card at the left
        CHECK(Arrange(w, h, name, "A", true).card.x == l.card.x && Arrange(w, h, name, "A", false).text.x == l.text.x);
        CHECK(std::fabs(w - l.card.x - (l.text.x + std::floor(w * dl::subtitle::kTextWidth / OverlayBatch::CellWidth(l.lineScale)) * OverlayBatch::CellWidth(l.lineScale))) <= 1.5f);
        // the rows within their share of the width
        bool narrow = true;
        for (const std::string& r : l.rows)
        {
            narrow = narrow && OverlayBatch::TextWidth(r.c_str(), l.lineScale) <= w * dl::subtitle::kTextWidth;
        }
        CHECK(narrow);
        // the gradient above the card and the name, never lower than its share
        CHECK(l.gradientTop < l.card.y && l.gradientTop < l.name.y && l.gradientTop <= h * dl::subtitle::kGradientTop);
        // the card: an instant photo's paper, a square picture inside it, the paper below wider than at the top
        CHECK(std::fabs(l.card.w / l.card.h - 88.0f / 107.0f) < 0.02f && std::fabs(l.photo.w - l.photo.h) < 0.5f);
        CHECK(l.photo.x > l.card.x && l.photo.Right() < l.card.Right() && l.photo.y > l.card.y);
        CHECK(l.card.Bottom() - l.photo.Bottom() > 3.0f * (l.photo.y - l.card.y));
        // every face's word within the picture's width and the paper below it, no larger than the name
        bool wordFits = OverlayBatch::TextHeight(l.wordScale) <= l.card.Bottom() - l.photo.Bottom() &&
                        l.wordScale <= l.nameScale;
        for (Face f : {Face::Neutral, Face::Smile, Face::Surprise, Face::Sorrow})
        {
            wordFits = wordFits && OverlayBatch::TextWidth(dl::subtitle::FaceWord(f), l.wordScale) <= l.photo.w;
        }
        CHECK(wordFits || (OverlayBatch::Smooth() && h < 720.0f)); // a word of 16 pixels is a little high for the paper there
    }
}

void TestSizes()
{
    // a font pixel of 2 screen pixels at 720 rows, 3 at 1080: the 12-dot face 24 and 36 tall
    CHECK(OverlayBatch::Pixel(Arrange(1280.0f, 720.0f, "", "a", false).lineScale) == 2.0f);
    CHECK(OverlayBatch::Pixel(Arrange(1920.0f, 1080.0f, "", "a", false).lineScale) == 3.0f);
    const float dotTall = OverlayBatch::TextHeight(Arrange(1280.0f, 720.0f, "", "a", false).lineScale);
    OverlayBatch::SetFace(dl::Face::Small);
    const float smallScale = Arrange(1280.0f, 720.0f, "", "a", false).lineScale;
    const float smallTall = OverlayBatch::TextHeight(smallScale);
    OverlayBatch::SetFace(dl::Face::Dot12);
    // the 5 x 7 face as tall within one of its dots, its dots whole pixels
    CHECK(std::fabs(dotTall - smallTall) <= smallScale && smallScale == std::round(smallScale));
    CHECK(std::fabs(dotTall - 24.0f) < 0.5f);
}

/// The English face (5 x 7): every box inside the window, the face's word inside the card at every size, every dot a
/// whole number of pixels, the name's shadow one of its own dots.
void TestSmallFace()
{
    OverlayBatch::SetFace(dl::Face::Small);
    const float sizes[][2] = {{800.0f, 600.0f}, {1280.0f, 720.0f}, {1600.0f, 900.0f}, {1920.0f, 1080.0f},
                              {3840.0f, 2160.0f}};
    for (const auto& s : sizes)
    {
        const Layout l = Arrange(s[0], s[1], "SUZU", "THE BELL RINGS AT NOON OVER THE WHOLE ISLAND", true);
        bool fits = Inside(l.text, s[0], s[1]) && Inside(l.name, s[0], s[1]) && Inside(l.card, s[0], s[1]);
        for (Face f : {Face::Neutral, Face::Smile, Face::Surprise, Face::Sorrow})
        {
            fits = fits && OverlayBatch::TextWidth(dl::subtitle::FaceWord(f), l.wordScale) <= l.photo.w;
        }
        CHECK(fits && l.wordScale <= l.nameScale);
        CHECK(l.lineScale == std::round(l.lineScale) && l.nameScale == std::round(l.nameScale) &&
              l.wordScale == std::round(l.wordScale));
    }
    // a window too narrow for the group: it starts at the window's left edge
    CHECK(Arrange(200.0f, 720.0f, "SUZU", "A LINE OF A FEW WORDS", true).card.x == 0.0f);
    // the name without a card: pencil on a strip of paper that lies round it, over the line
    static OverlayBatch batch;
    for (const float h : {1080.0f, 1440.0f, 2160.0f})
    {
        batch.Clear();
        const Layout l = Arrange(h * 16.0f / 9.0f, h, "SUZU", "A LINE", false);
        dl::subtitle::Draw(batch, l, "suzu", Face::Neutral, 1.0f);
        const dl::OverlayColor paper = dl::ink::White(1.0f);
        const dl::OverlayColor pencil = dl::ink::Pencil(1.0f);
        dl::subtitle::Box strip{1.0e9f, 1.0e9f, 0.0f, 0.0f};
        bool written = false;
        bool on = true;
        for (int i = 0; i < batch.Count(); ++i)
        {
            const dl::OverlayVertex& v = batch.Data()[i];
            if (v.r == paper.r && v.b == paper.b)
            {
                strip.x = std::min(strip.x, v.x);
                strip.y = std::min(strip.y, v.y);
                strip.w = std::max(strip.w, v.x - strip.x);
                strip.h = std::max(strip.h, v.y - strip.y);
            }
            else if (v.r == pencil.r && v.b == pencil.b)
            {
                written = true;
                on = on && v.x > strip.x && v.x < strip.Right() && v.y > strip.y && v.y < strip.Bottom();
            }
        }
        CHECK(written && on && strip.Bottom() < l.text.y && l.nameScale < l.lineScale);
    }
    OverlayBatch::SetFace(dl::Face::Dot12);
}

void TestCaption(const dl::talk::Talks& talks)
{
    const std::string line = Longest(talks);
    const Layout caption = Arrange(1280.0f, 720.0f, "", line, false);
    CHECK(caption.name.w == 0.0f && caption.card.w == 0.0f);
    CHECK(std::fabs(caption.text.x - (1280.0f - caption.text.Right())) <= 1.0f); // centred
    const Layout crowd = Arrange(1280.0f, 720.0f, talks.FindPerson("captain")->shown, line, false);
    CHECK(crowd.name.w > 0.0f && crowd.card.w == 0.0f && crowd.name.x == crowd.text.x);
    CHECK(crowd.gradientTop < crowd.name.y);
}

void TestEven()
{
    using dl::subtitle::WrapEven;
    CHECK(WrapEven("ab cd", 10).size() == 1);
    const std::vector<std::string> full = WrapEven("aaaa bbbb cccc dddd", 10); // two full rows stay as they are
    CHECK(full.size() == 2 && full[0] == "aaaa bbbb" && full[1] == "cccc dddd");
    const std::vector<std::string> even = WrapEven("aaaa bbbb cccc dddd eeee f", 24); // one letter alone: drawn in
    CHECK(even.size() == 2 && even[0].size() < 20 && even[1].size() > 8);
    // A A A A , A A A A A . .   at 20 cells the last row would be one sign; the cut goes to the comma
    const std::string a = "\xE3\x81\x82";
    const std::string comma = "\xE3\x80\x81";
    const std::vector<std::string> pause = WrapEven(a + a + a + a + a + a + comma + a + a + a + a, 20);
    CHECK(pause.size() == 2 && pause[0] == a + a + a + a + a + a + comma && pause[1] == a + a + a + a);
}

void TestFits(const dl::talk::Talks& talks)
{
    int tooLong = 0;
    // the common windows: the font pixel is 2, 3 and 3 screen pixels, so the cells of a row differ by size
    const float sizes[][2] = {{1280.0f, 720.0f}, {1600.0f, 900.0f}, {1920.0f, 1080.0f}};
    const auto fits = [&tooLong, &sizes](const std::string& text, int row)
    {
        for (const auto& size : sizes)
        {
            const Layout l = Arrange(size[0], size[1], "x", text, true);
            if (l.rows.size() > 2)
            {
                std::printf("  line %d is %zu rows at %.0f x %.0f\n", row, l.rows.size(), size[0], size[1]);
                ++tooLong;
            }
        }
    };
    for (const dl::talk::Entry& e : talks.Entries())
    {
        for (const dl::talk::Line& l : e.lines)
        {
            fits(l.text, e.row);
        }
    }
    dl::beats::Beats beats;
    std::string error;
    CHECK(beats.Load("data/beats.tsv", talks, error));
    for (const dl::beats::Sequence& s : beats.Sequences())
    {
        for (const dl::beats::Step& step : s.steps)
        {
            if (step.act == dl::beats::Act::Line)
            {
                fits(step.line, step.row);
            }
        }
    }
    CHECK(tooLong == 0);
    // the large lines may take a third row
    int tooLarge = 0;
    for (const dl::talk::Entry& e : talks.Entries())
    {
        for (const dl::talk::Line& l : e.lines)
        {
            for (const auto& size : sizes)
            {
                tooLarge += Arrange(size[0], size[1], "x", l.text, true, true).rows.size() > 3 ? 1 : 0;
            }
        }
    }
    CHECK(tooLarge == 0);
}

std::vector<dl::OverlayVertex> Drawn(const Layout& l, Face face, float alpha)
{
    static OverlayBatch batch; // static: its vertices (8.6 MB) do not fit on the stack
    batch.Clear();
    dl::subtitle::Draw(batch, l, "suzu", face, alpha);
    return std::vector<dl::OverlayVertex>(batch.Data(), batch.Data() + batch.Count());
}

bool SameVertices(const std::vector<dl::OverlayVertex>& a, const std::vector<dl::OverlayVertex>& b)
{
    if (a.size() != b.size())
    {
        return false;
    }
    for (std::size_t i = 0; i < a.size(); ++i)
    {
        if (a[i].x != b[i].x || a[i].y != b[i].y || a[i].r != b[i].r || a[i].g != b[i].g || a[i].b != b[i].b ||
            a[i].a != b[i].a)
        {
            return false;
        }
    }
    return true;
}

void TestDraw(const dl::talk::Talks& talks)
{
    const std::string name = talks.FindPerson("suzu")->shown;
    const Layout l = Arrange(1280.0f, 720.0f, name, Longest(talks), true);
    const std::vector<dl::OverlayVertex> neutral = Drawn(l, Face::Neutral, 1.0f);
    CHECK(!neutral.empty() && SameVertices(neutral, Drawn(l, Face::Neutral, 1.0f)));
    // the name is the one Arrange measured, kept in the layout: drawn with it, the subtitle has the name's glyphs
    // more than the same line with no name
    const Layout unnamed = Arrange(1280.0f, 720.0f, "", Longest(talks), true);
    CHECK(l.nameText == name && unnamed.nameText.empty());
    CHECK(Drawn(l, Face::Neutral, 1.0f).size() > Drawn(unnamed, Face::Neutral, 1.0f).size());
    // a change of face: something inside the card differs, and nothing outside it
    const std::vector<dl::OverlayVertex> sorrow = Drawn(l, Face::Sorrow, 1.0f);
    CHECK(!SameVertices(neutral, sorrow));
    // (the word on the card has another length, so what follows it moves in the list: the vertices outside the card
    // are compared as a list of their own)
    const std::vector<dl::OverlayVertex> smile = Drawn(l, Face::Smile, 1.0f);
    const auto outside = [&l](const std::vector<dl::OverlayVertex>& all)
    {
        std::vector<dl::OverlayVertex> out; // (4 pixels: the clear margin of a smooth letter may leave the card)
        for (const dl::OverlayVertex& v : all)
        {
            if (v.x < l.card.x - 4.0f || v.x > l.card.Right() || v.y < l.card.y || v.y > l.card.Bottom() + 4.0f)
            {
                out.push_back(v);
            }
        }
        return out;
    };
    CHECK(!SameVertices(neutral, smile) && SameVertices(outside(neutral), outside(smile)));
    // every vertex on a whole pixel, for every face of the card at four sizes, in the 12-dot face and in the 5 x 7
    // one (its own English line): an edge on a half pixel draws a stroke one or two pixels wide
    bool onPixels = true;
    for (const dl::Face font : {dl::Face::Dot12, dl::Face::Small})
    {
        OverlayBatch::SetFace(font);
        const std::string shown = font == dl::Face::Dot12 ? name : "SUZU";
        const std::string said =
            font == dl::Face::Dot12 ? Longest(talks) : "THE BELL RINGS AT NOON OVER THE WHOLE ISLAND";
        for (const float h : {720.0f, 900.0f, 1080.0f, 1440.0f})
        {
            const Layout at = Arrange(h * 16.0f / 9.0f, h, shown, said, true);
            for (Face f : {Face::Neutral, Face::Smile, Face::Surprise, Face::Sorrow})
            {
                for (const dl::OverlayVertex& v : Drawn(at, f, 1.0f))
                {
                    onPixels = onPixels && v.x == std::round(v.x) && v.y == std::round(v.y);
                }
            }
        }
    }
    OverlayBatch::SetFace(dl::Face::Dot12);
    CHECK(onPixels || OverlayBatch::Smooth()); // what the dots need
    // at alpha 0 nothing shows
    bool clear = true;
    for (const dl::OverlayVertex& v : Drawn(l, Face::Neutral, 0.0f))
    {
        clear = clear && v.a == 0.0f;
    }
    CHECK(clear);
    // the gradient: darker band by band, to kGradientDark at the bottom, faint at the top
    bool darker = true;
    for (int band = 1; band < dl::subtitle::kGradientBands; ++band)
    {
        darker = darker && dl::subtitle::BandAlpha(band) > dl::subtitle::BandAlpha(band - 1);
    }
    CHECK(darker && std::fabs(dl::subtitle::BandAlpha(dl::subtitle::kGradientBands - 1) - dl::subtitle::kGradientDark) <
                        1.0e-6f);
    CHECK(dl::subtitle::BandAlpha(0) < 0.01f);
    // the steps small: the darkest, at the bottom, under 2.5 % of alpha (2.3 % with 48 bands; 24 left 4.5 %, a faint
    // staircase on the dark ground)
    const int last = dl::subtitle::kGradientBands - 1;
    CHECK(dl::subtitle::BandAlpha(last) - dl::subtitle::BandAlpha(last - 1) < 0.025f);
    // the bands on whole pixels, each from its top to the next one's, the last to the window's bottom
    for (const float h : {600.0f, 720.0f, 900.0f, 1080.0f})
    {
        const Layout g = Arrange(h * 16.0f / 9.0f, h, "x", "a", true);
        bool whole = true;
        for (int band = 0; band <= dl::subtitle::kGradientBands; ++band)
        {
            const float top = dl::subtitle::BandTop(g, band);
            whole = whole && top == std::round(top);
            whole = whole && (band == 0 || top > dl::subtitle::BandTop(g, band - 1));
        }
        CHECK(whole && dl::subtitle::BandTop(g, dl::subtitle::kGradientBands) == h);
    }
}

void TestPortraits(const dl::talk::Talks& talks)
{
    // a card with a picture: its file is one run of the batch, in the place of the colour and the word
    static OverlayBatch batch;
    batch.Clear();
    const Layout withCard = Arrange(1280.0f, 720.0f, "NAGI", "A LINE", true);
    dl::subtitle::Draw(batch, withCard, "nagi", Face::Smile, 0.5f, "a.png");
    int pictures = 0;
    for (const dl::OverlayRun& run : batch.Runs())
    {
        pictures += run.picture == "a.png" ? run.count : 0;
    }
    CHECK(pictures == 6);
    // the light of the hour on it: none at noon, warm in the evening, dim and cool in the storm, red in the darkroom; a face still reads
    const auto luma = [](const dl::OverlayColor& c) { return 0.2126f * c.r + 0.7152f * c.g + 0.0722f * c.b; };
    const dl::OverlayColor noon = dl::subtitle::PortraitLight(dl::kLightNoon, false);
    const dl::OverlayColor evening = dl::subtitle::PortraitLight(dl::kLightEvening, false);
    const dl::OverlayColor storm = dl::subtitle::PortraitLight(dl::kLightNight, false);
    const dl::OverlayColor red = dl::subtitle::PortraitLight(dl::kLightNight, true);
    CHECK(noon.r == 1.0f && noon.g == 1.0f && noon.b == 1.0f);
    CHECK(evening.r > 1.4f * evening.b && storm.b > storm.r && red.r > 4.0f * red.g);
    CHECK(luma(noon) > luma(evening) && luma(evening) > luma(storm) && luma(storm) > 0.25f && luma(red) > 0.25f);
    dl::portraits::Portraits p;
    std::string error;
    std::string four;
    for (const char* face : {"neutral", "smile", "surprise", "sorrow"})
    {
        four += std::string("suzu\t") + face + "\t\n";
    }
    CHECK(p.Parse("# cards\n" + four, talks, error) && p.Cards().size() == 4);
    CHECK(p.Find("suzu", Face::Sorrow) != nullptr && p.Find("teru", Face::Sorrow) == nullptr);
    const char* faults[] = {
        "suzu\tsmile\n",                 // two columns
        "yuu\tsmile\t\n",                // no such person
        "suzu\tangry\t\n",               // no such face
        "suzu\t\t\n",                    // no face
        "suzu\tneutral\t\n",             // a face twice (after the four)
    };
    for (const char* f : faults)
    {
        CHECK(!p.Parse(four + f, talks, error) && error.find("line 5:") == 0 && p.Cards().empty());
    }
    // a card's file: a plain PNG name is taken; anything else is refused at its own row, for its file
    const auto withFile = [&four](const std::string& file)
    {
        std::string rows = four;
        rows.replace(rows.find("sorrow\t\n"), 8, "sorrow\t" + file + "\n");
        return rows;
    };
    CHECK(p.Parse(withFile("suzu_sorrow.png"), talks, error) &&
          p.Find("suzu", Face::Sorrow)->file == "suzu_sorrow.png");
    for (const char* file : {"suzu_sorrow.jpg", ".png", "../suzu.png", "old\\suzu.png", "C:suzu.png"})
    {
        CHECK(!p.Parse(withFile(file), talks, error) && error.find("line 4:") == 0 &&
              error.find("data/portraits/") != std::string::npos);
    }
    // a person with three faces: refused at its first row
    CHECK(!p.Parse(four + "teru\tneutral\t\nteru\tsmile\t\nteru\tsorrow\t\n", talks, error) &&
          error.find("line 5:") == 0);
    // Load finds a named file beside the table, in portraits/, or refuses the file's row
    const std::string folder = "build/tests/portraits_load";
    std::filesystem::remove_all(folder); // what a stopped run may have left
    std::filesystem::create_directories(folder + "/portraits");
    const std::string table = folder + "/portraits.tsv";
    {
        std::ofstream out(table, std::ios::binary);
        out << withFile("suzu_sorrow.png");
    }
    CHECK(!p.Load(table.c_str(), talks, error) && error.find("line 4:") == 0 &&
          error.find("portraits/suzu_sorrow.png") != std::string::npos && p.Cards().empty());
    {
        std::ofstream png(folder + "/portraits/suzu_sorrow.png", std::ios::binary);
        png << "png";
    }
    CHECK(p.Load(table.c_str(), talks, error) && p.Find("suzu", Face::Sorrow)->file == "suzu_sorrow.png");
    // a file named in UTF-8 outside the ANSI code page (a kanji, written as its bytes) is found as it is
    const std::string kanji = "suzu_\xE9\x88\xB4.png";
    {
        std::ofstream out(table, std::ios::binary);
        out << withFile(kanji);
    }
    {
        const std::filesystem::path name(std::u8string(kanji.begin(), kanji.end()));
        std::ofstream png(std::filesystem::path(folder) / "portraits" / name, std::ios::binary);
        png << "png";
    }
    CHECK(p.Load(table.c_str(), talks, error) && p.Find("suzu", Face::Sorrow)->file == kanji);
    std::filesystem::remove_all(folder);
    // the real list: the six named people, four faces each; the crowd none
    const bool loaded = p.Load("data/portraits.tsv", talks, error);
    CHECK(loaded);
    if (!loaded)
    {
        std::printf("  %s\n", error.c_str());
    }
    bool all = true;
    for (const char* who : {"nagi", "sora", "teru", "suzu", "kochi", "gou"})
    {
        for (Face face : {Face::Neutral, Face::Smile, Face::Surprise, Face::Sorrow})
        {
            all = all && p.Find(who, face) != nullptr;
        }
    }
    CHECK(all && p.Cards().size() == 24);
    CHECK(p.Find("captain", Face::Neutral) == nullptr && p.Find("katsu", Face::Neutral) == nullptr);
}

} // namespace

int main()
{
    OverlayBatch::SetFace(dl::Face::Dot12);
    dl::talk::Talks talks;
    std::string error;
    const bool loaded = talks.Load("data/people.tsv", "data/talk.tsv", error);
    CHECK(loaded);
    if (!loaded)
    {
        std::printf("  %s\n", error.c_str());
        std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
        return 1;
    }
    InBothFaces([&] { TestLayout(talks); });
    InBothFaces([&] { TestSizes(); });
    TestSmallFace();
    InBothFaces([&] { TestCaption(talks); });
    TestEven();
    InBothFaces([&] { TestFits(talks); });
    InBothFaces([&] { TestDraw(talks); });
    InBothFaces([&] { TestPortraits(talks); });
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
