// test_words.cpp - the words on the screen (src/render/Hud.h WrapText, AddWords): no window, no GPU, no town file.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_words.cpp -o test_words
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only words
// What is checked:
//   1. every character is in the font; a long line is wrapped to the width, nothing is lost of it, and no rectangle
//      leaves the screen, on a laptop screen and on a small window
//   2. Japanese wrapping (the 12-dot face): a line of kana is cut between any two characters to the cells of the
//      width (a kana is two), a full stop never starts a line and an opening bracket never ends one, and nothing is
//      lost; English in the same face still breaks at spaces
//   3. the row of the key prompt: inside the window, above the bottom edge while no subtitle is shown and in the margin
//      below the subtitle's last row while one is, in both faces
// Returns 1 when a check fails.

#include "check.h"
#include "faces.h"
#include "render/Font5x7.h"
#include "render/Hud.h"
#include "render/OverlayBatch.h"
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
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
