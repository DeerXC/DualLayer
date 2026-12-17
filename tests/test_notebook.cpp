// test_notebook.cpp - the notebook of the traveller (src/scene/Notebook.h) and the words on the screen (src/render/Hud.h
// AddWords, AddNotebook): no window, no GPU, no town file.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_notebook.cpp -o test_notebook
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only notebook
// What is checked:
//   1. the pages: two, one for each question, in order, each with its own title and first line (capitals and the signs
//      of the overlay font only); a page opens once; a line goes under its page once (the same line twice is not
//      written), opens the page it belongs to, and a line for a page that does not exist is refused
//   2. unread: a new page or line is unread, MarkRead clears it, a line already written does not make it unread again
//   3. the words of the screen: every character is in the font; a long line is wrapped to the width, nothing is lost
//      of it, and no rectangle leaves the screen, on a laptop screen and on a small window
//   5. Japanese wrapping (the 12-dot face): a line of kana is cut between any two characters to the cells of the
//      width (a kana is two), a full stop never starts a line and an opening bracket never ends one, and nothing is
//      lost; English in the same face still breaks at spaces
//   4. the notebook page: every rectangle is inside the window with both pages open and many lines (it stops at the
//      end of the page and never overflows), also in a small window
// Returns 1 when a check fails.

#include "check.h"
#include "render/Font5x7.h"
#include "render/Hud.h"
#include "render/OverlayBatch.h"
#include "scene/Notebook.h"

#include <cstdio>
#include <cstring>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace
{

using dl::OverlayBatch;
using dl::town::Notebook;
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

void TestPages()
{
    CHECK(dl::town::kNotePageCount == 2);
    const char* ids[2] = {"Q2", "Q4"};
    for (int i = 0; i < 2; ++i)
    {
        CHECK(std::strcmp(dl::town::kNotePages[i].id, ids[i]) == 0);
        CHECK(Notebook::PageOf(ids[i]) == i);
        CHECK(InFont(dl::town::kNotePages[i].title) && InFont(dl::town::kNotePages[i].first));
    }
    CHECK(Notebook::PageOf("Q5") < 0 && Notebook::PageOf("") < 0);
    CHECK(Notebook::PageOf("Q1") < 0 && Notebook::PageOf("Q3") < 0); // the deleted questions have no page
    Notebook b;
    CHECK(b.OpenPages() == 0);
    CHECK(b.Open("Q4") && !b.Open("Q4") && b.IsOpen(1) && !b.IsOpen(0));
    CHECK(b.Add("Q2", "THE MASON'S NOTE: THE LINTEL IS CRACKED.")); // opens its page
    CHECK(b.IsOpen(0) && b.OpenPages() == 2);
    CHECK(!b.Add("Q2", "THE MASON'S NOTE: THE LINTEL IS CRACKED.")); // once
    CHECK(b.Add("Q2", "THE PROP WAS ONLY A STICK.") && b.Lines(0).size() == 2);
    CHECK(!b.Add("Q9", "NOWHERE") && !b.Add("Q2", ""));
    CHECK(b.Lines(0)[0].find("NOTE") != std::string::npos); // in the order found
    CHECK(b.Lines(7).empty() && !b.IsOpen(7));
}

void TestUnread()
{
    Notebook b;
    CHECK(!b.AnyUnread());
    b.Open("Q4");
    CHECK(b.AnyUnread() && b.Unread(1));
    b.MarkRead();
    CHECK(!b.AnyUnread());
    CHECK(!b.Add("Q4", "") && !b.AnyUnread());
    CHECK(b.Add("Q4", "THE KEEPER'S LOG.") && b.Unread(1) && !b.Unread(0));
    b.MarkRead();
    CHECK(!b.Add("Q4", "THE KEEPER'S LOG.") && !b.AnyUnread()); // a line already written is not news
    b.Clear();
    CHECK(b.OpenPages() == 0 && !b.AnyUnread());
}

void TestWords()
{
    const std::string line = "THE MASON LOOKS UP AT THE LINTEL. A CRACK RUNS THROUGH IT: NOBODY GOES UP THE STAIR TONIGHT, WHOEVER ASKS.";
    CHECK(InFont(line) && InFont("HOLDING: BELL ROPE"));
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

void TestNotebookPage()
{
    Notebook b;
    for (const char* id : {"Q2", "Q4"})
    {
        for (int k = 0; k < 12; ++k)
        {
            b.Add(id, std::string("A LONG LINE OF THE NOTEBOOK THAT HAS TO BE WRAPPED ACROSS THE PAGE, NUMBER ") + std::to_string(k));
        }
    }
    for (const auto& size : {std::pair<int, int>{2560, 1600}, {1600, 900}, {640, 360}})
    {
        auto hud = std::make_unique<OverlayBatch>();
        dl::AddNotebook(*hud, size.first, size.second, b);
        CHECK(hud->Count() > 0);
        CHECK(Inside(*hud, static_cast<float>(size.first), static_cast<float>(size.second)));
    }
    Notebook empty;
    auto page = std::make_unique<OverlayBatch>();
    dl::AddNotebook(*page, 1280, 720, empty);
    CHECK(page->Count() > 0 && Inside(*page, 1280.0f, 720.0f)); // an empty notebook is a page with its heading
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
    TestPages();
    TestUnread();
    TestWords();
    TestNotebookPage();
    TestJapaneseWrap();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
