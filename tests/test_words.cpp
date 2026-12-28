// test_words.cpp - the words on the screen (src/render/Hud.h WrapText, AddWords; src/render/PromptTag.h): no window, no GPU, no town file.
// What is checked:
//   1. every character is in the font; a long line is wrapped to the width, nothing is lost of it, and no rectangle
//      leaves the screen, on a laptop screen and on a small window
//   2. Japanese wrapping (the 12-dot face): a line of kana is cut between any two characters to the cells of the
//      width (a kana is two), a full stop never starts a line and an opening bracket never ends one, and nothing is
//      lost; English in the same face still breaks at spaces
//   3. the row of the key prompt: inside the window, above the bottom edge while no subtitle is shown and in the margin
//      below the subtitle's last row while one is, in both faces
//   4. the tag of the prompt (render/PromptTag.h): inside the window and clear of her for a thing anywhere in the picture, its side held
//      past the middle; it comes and goes, and one prompt waits for the one before
// Returns 1 when a check fails.

#include "check.h"
#include "faces.h"
#include "render/Font5x7.h"
#include "render/Hud.h"
#include "render/OverlayBatch.h"
#include "render/PromptTag.h"
#include "render/Subtitle.h"

#include <cstdio>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace
{

using dl::OverlayBatch;
namespace font = dl::font;

bool InFont(const std::string& text)
{
    for (const char c : text)
    {
        if (&font::Find(c) == &font::Find('\x01')) // the box of a character that is not in the set
        {
            return false;
        }
    }
    return true;
}

bool Inside(const OverlayBatch& b, float w, float h)
{
    const dl::OverlayVertex* v = b.Data();
    for (int i = 0; i < b.Count(); ++i)
    {
        if (v[i].x < -0.01f || v[i].y < -0.01f || v[i].x > w + 0.01f || v[i].y > h + 0.01f)
        {
            return false;
        }
    }
    return true;
}

void CheckEnglishWrap(const std::string& line)
{
    for (const std::size_t chars : {8u, 20u, 40u})
    {
        std::string joined;
        for (const std::string& r : dl::WrapText(line, chars))
        {
            CHECK(r.size() <= chars && !r.empty());
            joined += (joined.empty() ? "" : " ") + r;
        }
        CHECK(joined == line); // nothing is lost
    }
    CHECK(dl::WrapText("", 10).empty());
    CHECK(dl::WrapText("ABCDEFGHIJKL", 5).size() == 3); // a word longer than a line is cut
}

void TestWords()
{
    const std::string line = "THE MASON LOOKS UP AT THE LINTEL. A CRACK RUNS THROUGH IT: NOBODY GOES UP THE STAIR TONIGHT, WHOEVER ASKS.";
    CHECK(InFont(line) && InFont("HOLDING: BELL ROPE"));
    if (!OverlayBatch::Smooth()) // a letter is one cell; a smooth one may take two
    {
        CheckEnglishWrap(line);
    }
    for (const auto& size : {std::pair<int, int>{2560, 1600}, {1280, 720}, {640, 360}})
    {
        auto hud = std::make_unique<OverlayBatch>(); // (a batch is big: not on the stack)
        dl::AddWords(*hud, size.first, size.second, "BELL ROPE", line.c_str(), 1.0f);
        CHECK(hud->Count() > 0 && !hud->Full());
        CHECK(Inside(*hud, static_cast<float>(size.first), static_cast<float>(size.second)));
        auto none = std::make_unique<OverlayBatch>();
        dl::AddWords(*none, size.first, size.second, "", "", 1.0f);
        CHECK(none->Count() == 0);
        dl::AddWords(*none, size.first, size.second, nullptr, line.c_str(), 0.0f);
        CHECK(none->Count() == 0); // a line that has faded away is not drawn
    }
}

void TestPromptRow()
{
    for (const dl::Face face : {dl::Face::Small, dl::Face::Dot12})
    {
        OverlayBatch::SetFace(face);
        for (const int height : {540, 600, 720, 900, 1080, 1440, 2160})
        {
            const float h = static_cast<float>(height);
            const dl::PromptRow free = dl::PlacePrompt(height, false);
            CHECK(free.top > 0.9f * h && free.top + free.height <= 0.985f * h);
            const dl::PromptRow under = dl::PlacePrompt(height, true);
            CHECK(under.top >= h * (1.0f - dl::subtitle::kMarginBelow) && under.top + under.height <= h);
        }
    }
}

/// Whether the sheet of `t` is inside the window and clear of the column in the middle where she stands.
bool WellPlaced(const dl::prompttag::Tag& t, float w, float h)
{
    const bool clear = t.x >= 0.5f * w + dl::prompttag::kHerHalf * h - 1.0f || t.x + t.w <= 0.5f * w - dl::prompttag::kHerHalf * h + 1.0f;
    return clear && t.x >= 0.0f && t.y >= 0.0f && t.x + t.w <= w && t.y + t.h <= h;
}

void TestTag()
{
    namespace pt = dl::prompttag;
    OverlayBatch::SetFace(dl::Face::Dot12);
    const pt::Key key{"E", "TAKE"};
    for (const auto& size : {std::pair<float, float>{1024.0f, 768.0f}, {1280.0f, 720.0f}, {1920.0f, 1080.0f}, {2560.0f, 1080.0f}, {3840.0f, 2160.0f}})
    {
        const float w = size.first;
        const float h = size.second;
        bool placed = true;
        for (float px = 0.0f; px <= 1.0f; px += 0.05f) // a thing anywhere in the picture, and past its upper and lower edge
        {
            for (float py = -0.2f; py <= 1.2f; py += 0.1f)
            {
                for (const bool right : {false, true})
                {
                    const pt::Tag t = pt::Place(w, h, key, "BOAT HOOK", px * w, py * h, right, 0.94f * h);
                    placed = placed && WellPlaced(t, w, h) && t.y + t.h <= 0.94f * h + 1.0f && t.keyTop > t.y;
                }
            }
        }
        CHECK(placed);
        // at the side of the thing; past the middle the side is held a little, so it does not jump to and fro
        CHECK(pt::Place(w, h, key, "", 0.7f * w, 0.5f * h, false, h).right && !pt::Place(w, h, key, "", 0.3f * w, 0.5f * h, true, h).right);
        CHECK(pt::Place(w, h, key, "", 0.49f * w, 0.5f * h, true, h).right && !pt::Place(w, h, key, "", 0.51f * w, 0.5f * h, false, h).right);
        // no line over her when the thing is behind her
        CHECK(pt::Place(w, h, key, "", 0.7f * w, 0.5f * h, true, h).line && !pt::Place(w, h, key, "", 0.5f * w, 0.5f * h, true, h).line);
    }
}

void TestShowing()
{
    using dl::prompt::Kind;
    const float dt = 1.0f / 60.0f;
    const dl::prompt::Shown none{};
    const dl::prompt::Shown take{Kind::Take, 1.0f, "BOAT HOOK"};
    const dl::prompt::Shown talk{Kind::Talk, 1.0f};
    const dl::Vec3 here{1.0f, 1.0f, 1.0f};
    dl::prompttag::Showing s;
    s.Update(dt, none, nullptr, false);
    CHECK(s.Alpha() == 0.0f);
    const auto after = [&](const dl::prompt::Shown& want, const dl::Vec3* at, float seconds)
    {
        for (float t = 0.0f; t < seconds; t += dt)
        {
            s.Update(dt, want, at, false);
        }
    };
    s.Update(dt, take, &here, false);
    CHECK(s.Kind() == Kind::Take && s.Alpha() < 0.2f); // begins at once, faint
    after(take, &here, 0.15f);
    CHECK(s.Alpha() == 1.0f);
    // it follows its thing; another thing waits until the one before has gone
    const dl::Vec3 moved{1.1f, 1.0f, 1.0f};
    s.Update(dt, take, &moved, false);
    CHECK(s.Alpha() == 1.0f && s.At().x == 1.1f);
    s.Update(dt, talk, &here, false);
    CHECK(s.Kind() == Kind::Take && s.Alpha() < 1.0f);
    after(talk, &here, 0.3f);
    CHECK(s.Kind() == Kind::Talk && s.Alpha() == 1.0f);
    after(none, nullptr, 0.15f);
    CHECK(s.Alpha() == 0.0f && s.Kind() == Kind::Count);
    // drawn: nothing when it has gone; inside the window beside its thing, and at the bottom without a place
    auto hud = std::make_unique<OverlayBatch>();
    s.Draw(*hud, 1280, 720, true, true, 900.0f, 300.0f, 700.0f, false);
    CHECK(hud->Count() == 0);
    after(take, &here, 0.3f);
    s.Draw(*hud, 1280, 720, true, true, 900.0f, 300.0f, 700.0f, false);
    CHECK(hud->Count() > 0 && Inside(*hud, 1280.0f, 720.0f));
    hud->Clear();
    s.Draw(*hud, 1280, 720, false, false, 0.0f, 0.0f, 700.0f, false);
    CHECK(hud->Count() > 0 && Inside(*hud, 1280.0f, 720.0f) && hud->Data()[0].y > 0.85f * 720.0f);
    // the keys of the photos on one strip, in every size of window
    for (const auto& size : {std::pair<int, int>{800, 600}, {1280, 720}, {1920, 1080}})
    {
        hud->Clear();
        dl::prompttag::AddStrip(*hud, size.first, size.second, {{"A D", "CHOOSE"}, {"SPACE", "TURN OVER"}, {"E", "SHOW A PHOTO"}, {"Q", "PUT AWAY"}}, "", 1.0f, true);
        CHECK(hud->Count() > 0 && Inside(*hud, static_cast<float>(size.first), static_cast<float>(size.second)));
    }
}

} // namespace

void TestJapaneseWrap()
{
    OverlayBatch::SetFace(dl::Face::Dot12);
    const std::string kana = "\xE3\x81\x82\xE3\x81\x84\xE3\x81\x86\xE3\x81\x88\xE3\x81\x8A"; // a i u e o: 10 cells
    const std::vector<std::string> rows = dl::WrapText(kana, 4);
    CHECK(rows.size() == 3 && rows[0] == kana.substr(0, 6) && rows[2] == kana.substr(12));
    std::string joined;
    for (const std::string& r : rows)
    {
        CHECK(OverlayBatch::Cells(r.c_str()) <= 4);
        joined += r;
    }
    CHECK(joined == kana);
    const std::string stop = "\xE3\x81\x82\xE3\x81\x84\xE3\x80\x82\xE3\x81\x86";          // a i, a full stop, u
    for (const std::string& r : dl::WrapText(stop, 4))
    {
        CHECK(r.compare(0, 3, "\xE3\x80\x82") != 0);                                       // never a full stop first
    }
    const std::string quote = "\xE3\x81\x82\xE3\x80\x8C\xE3\x81\x84\xE3\x81\x86";         // a, an opening bracket, i u
    for (const std::string& r : dl::WrapText(quote, 4))
    {
        CHECK(r.size() < 3 || r.compare(r.size() - 3, 3, "\xE3\x80\x8C") != 0);           // never a bracket last
    }
    const std::vector<std::string> words = dl::WrapText("THE LOCK KEEPER", 9);
    CHECK(words.size() == 2 && words[0] == "THE LOCK" && words[1] == "KEEPER");
    OverlayBatch::SetFace(dl::Face::Small);
}

int main()
{
    TestWords();
    InBothFaces([&] { TestWords(); });
    TestJapaneseWrap();
    TestPromptRow();
    TestTag();
    TestShowing();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
