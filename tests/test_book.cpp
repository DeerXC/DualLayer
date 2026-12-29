// test_book.cpp - tests of the notebook as the game holds it (no window, no GPU): src/render/Book.h on the game's own
// tables, and the map's place on its page (src/render/MapView.h).
// What is checked:
//   1. it opens at the list, then at the page last read; at the map when asked; shut, a click and a turn do nothing
//   2. A and D: through the four pages and no further; the pointer: each tab, a photo to its back and again, beside them
//      nothing; a photo turned over is turned back when the page is shown again
//   3. the album draws the photos that have a picture as pictures
//   4. facts learned show the slip once for kIconSeconds, never of a save, and the notebook then opens at their page; its dot is gone once
//      the page with it was seen
//      while somebody speaks it waits; a line that begins over it sends it away, and it comes again unless most of it was read
//      another aim has its slip in the night only, over a clue that comes with it, and none after it was read on the list
//      of clues that come soon after one another only the first has a slip, until the notebook was looked at or a minute is over
//   5. help grows exact after its seconds and shows the icon once; the seconds stand still while the book is open
//   6. the plan, its buttons and the page, a photo's spot and the circle of help drawn on it: the map lies inside the paper on three windows, open or zoomed
//   7. the book rises to its place as it opens, by whole pixels, and is there at the end; no turn of a page and no map rises
// Returns 1 when a check fails.
#include "check.h"
#include "faces.h"
#include "render/Book.h"
#include "render/MapView.h"

#include <algorithm>
#include <cstdio>
#include <memory>
#include <string>

namespace
{

using dl::OverlayBatch;
using dl::day::Day;
using dl::notepage::Book;
using dl::notepage::kIconSeconds;
using dl::pages::Page;

Book Loaded()
{
    Book book;
    dl::photo::PhotoSpots spots;
    std::string error;
    CHECK(spots.Load("data/photos.tsv", error));
    const bool ok = book.Load(spots, error);
    CHECK(ok);
    if (!ok)
    {
        std::printf("    %s\n", error.c_str());
    }
    book.SetWindow(1600.0f, 900.0f);
    return book;
}

Page Now(Book& b)
{
    return b.Pages().Current().page;
}

void TestPages()
{
    Book b = Loaded();
    Day day;
    CHECK(!b.Click(800.0f, 450.0f, day) && !b.IsOpen());
    b.Turn(1, day);
    CHECK(!b.IsOpen() && !b.News());
    b.Open(day);
    CHECK(b.IsOpen() && Now(b) == Page::List && !b.OnMap());
    b.Turn(-1, day);
    CHECK(Now(b) == Page::List);
    b.Turn(1, day);
    CHECK(Now(b) == Page::Album);
    b.Close();
    b.Open(day);
    CHECK(Now(b) == Page::Album); // the page last read
    b.Turn(1, day);
    b.Turn(1, day);
    CHECK(b.OnMap());
    b.Turn(1, day);
    CHECK(b.OnMap());
    b.Close();
    CHECK(!b.OnMap());
    b.OpenAt(Page::Map, day);
    CHECK(b.OnMap());

    for (int p = 0; p < dl::pages::kPageCount; ++p)
    {
        const dl::notepage::Box tab = b.Place().tabs[p];
        CHECK(b.Click(tab.x + 0.5f * tab.w, tab.y + 0.5f * tab.h, day) && Now(b) == static_cast<Page>(p));
    }
    CHECK(!b.Click(1.0f, 1.0f, day) && b.IsOpen());
}

void TestAlbum()
{
    Book b = Loaded();
    Day day;
    b.OpenAt(Page::Album, day);
    const dl::notepage::Layout l = b.Place();
    const auto click = [&](std::size_t i) { return b.Click(l.cards[i].card.x + 5.0f, l.cards[i].card.y + 5.0f, day); };
    CHECK(click(0) && b.Turned() == 0 && click(3) && b.Turned() == 3 && click(3) && b.Turned() == -1);
    CHECK(click(0));
    b.Open(day);
    CHECK(b.Turned() == -1);
    const auto pictures = [&b]
    {
        auto batch = std::make_unique<OverlayBatch>();
        b.Draw(*batch);
        std::size_t n = 0;
        for (const auto& run : batch->Runs())
        {
            n += run.picture.empty() ? 0u : 1u;
        }
        return n;
    };
    const std::size_t there = l.cards.size();
    CHECK(there >= 4 && there <= 10 && pictures() == there); // the photos that have a place, each with its picture
    CHECK(click(0) && pictures() == there - 1); // its back is paper
}

void TestIcon()
{
    Book b = Loaded();
    Day day;
    day.Learn("radio_noise");
    b.Settle(day);
    b.Update(0.1f, day);
    CHECK(!b.News()); // of a save
    day.Learn("aerial_bent");
    day.Learn("bunting_tied");
    float shown = 0.0f;
    for (int i = 0; i < 200; ++i)
    {
        b.Update(0.1f, day);
        shown += b.News() ? 0.1f : 0.0f;
        auto batch = std::make_unique<OverlayBatch>();
        b.Draw(*batch);
        CHECK(b.News() == (batch->Count() > 0));
    }
    CHECK(shown > kIconSeconds - 0.35f && shown < kIconSeconds + 0.35f); // two facts at once, one slip

    b.Open(day);
    CHECK(Now(b) == Page::Knows); // where the new lines are
    // the two facts and the question that the first opened and the second answered (data/questions.tsv)
    const auto dots = [&b]
    {
        const auto& facts = b.Pages().Current().facts;
        return std::count_if(facts.begin(), facts.end(), [](const auto& f) { return f.dot; });
    };
    CHECK(dots() == 3 && b.Pages().Current().facts.back().struck);
    b.OpenAt(Page::Knows, day);
    CHECK(dots() == 0);
}

/// Those who are saved: struck through one after the other on a strip of their own, which waits for whoever speaks.
void TestSavedNames()
{
    Book b = Loaded();
    Day day;
    CHECK(day.Set(dl::pages::kCopied));
    b.Settle(day);
    CHECK(day.Set("aerial"));
    b.Update(0.1f, day, true, true, false);
    CHECK(b.Strokes() == 0);
    int most = 0;
    float seconds = 0.0f;
    bool drawn = true;
    for (; seconds < 20.0f && (seconds == 0.0f || b.Strokes() > 0 || most == 0); seconds += 0.05f)
    {
        b.Update(0.05f, day);
        CHECK(b.Strokes() == 0 || b.Strokes() >= most);
        most = std::max(most, b.Strokes());
        auto batch = std::make_unique<OverlayBatch>();
        b.Draw(*batch);
        drawn = drawn && (batch->Count() > 0 || (most > 0 && b.Strokes() == 0));
    }
    CHECK(most == 4 && drawn && seconds > 4.0f && seconds < 7.0f);
    CHECK(dl::savednames::Seconds(10) < dl::savednames::Seconds(4) + 1.5f);
}

void TestNewsWaits()
{
    Book b = Loaded();
    Day day;
    b.Settle(day);
    day.Learn("aerial_bent");
    const auto pass = [&](float seconds, bool quiet)
    {
        for (float t = 0.0f; t < seconds; t += 0.1f)
        {
            b.Update(0.1f, day, true, true, quiet);
        }
    };
    pass(5.0f, false);
    CHECK(!b.News());
    pass(0.5f, true);
    CHECK(b.News());
    pass(1.0f, false); // sent away soon after it came
    CHECK(!b.News());
    pass(kIconSeconds - 0.3f, true); // its whole time again
    CHECK(b.News());
    pass(1.0f, false); // sent away near its end: it was seen
    pass(1.0f, true);
    CHECK(!b.News());
}

void TestAimSlip()
{
    Book b = Loaded();
    Day day;
    b.Settle(day);
    b.SetAim("one");
    b.Update(0.5f, day);
    CHECK(!b.News()); // of a save
    b.SetAim("two");
    b.Update(0.5f, day, true, false);
    CHECK(!b.News()); // in the noon
    day.Learn("aerial_bent");
    b.Update(0.5f, day);
    CHECK(b.News());
    b.Open(day);
    CHECK(Now(b) == Page::List); // over the clue
    b.Close();
    b.Update(0.5f, day);
    CHECK(!b.News());
    b.SetAim("three");
    b.OpenAt(Page::List, day);
    b.Close();
    b.Update(0.5f, day);
    CHECK(!b.News()); // read on the list
}

void TestSlipsGathered()
{
    Book b = Loaded();
    Day day;
    b.Settle(day);
    const auto shows = [&](const char* fact, float seconds)
    {
        day.Learn(fact);
        bool shown = false;
        for (float t = 0.0f; t < seconds; t += 0.1f)
        {
            b.Update(0.1f, day, false);
            shown = shown || b.News();
        }
        return shown;
    };
    CHECK(shows("aerial_bent", 9.0f));
    CHECK(!shows("bunting_tied", 9.0f));
    b.Open(day);
    CHECK(Now(b) == Page::Knows);
    b.Close();
    CHECK(shows("radio_noise", 9.0f)); // the notebook was looked at
    CHECK(!shows("suzu_letters", dl::notepage::kGather));
    CHECK(shows("stone_arch", 9.0f));

    Book aim = Loaded();
    Day night;
    aim.Settle(night);
    const auto pass = [&](float seconds)
    {
        bool shown = false;
        for (float t = 0.0f; t < seconds; t += 0.1f)
        {
            aim.Update(0.1f, night);
            shown = shown || aim.News();
        }
        return shown;
    };
    aim.SetAim("one");
    night.Learn("bunting_tied");
    CHECK(pass(9.0f));
    aim.SetAim("two");
    CHECK(pass(9.0f) && !aim.News());
    night.Learn("suzu_heard");
    CHECK(pass(9.0f)); // neither the clue before the other aim nor the aim itself silences it
    aim.Open(night);
    CHECK(Now(aim) == Page::Knows);
}

void TestHelp()
{
    Book b = Loaded();
    dl::help::HelpSettings soon;
    soon.exactSeconds = 10.0f;
    b.SetSettings({}, soon);
    Day day;
    b.Settle(day);
    for (int i = 0; i < 60; ++i)
    {
        b.Update(0.5f, day, false); // the opening: not stuck, nothing is asked of the player yet
    }
    CHECK(!b.News());
    b.Open(day);
    for (int i = 0; i < 30; ++i)
    {
        b.Update(0.5f, day); // 15 s of reading are not 15 s without progress
    }
    b.Close();
    b.Update(0.5f, day);
    CHECK(!b.News());
    float shown = 0.0f;
    for (int i = 0; i < 60; ++i)
    {
        b.Update(0.5f, day);
        shown += b.News() ? 0.5f : 0.0f;
    }
    CHECK(shown >= dl::notepage::kHelpSeconds - 0.6f && shown <= dl::notepage::kHelpSeconds + 0.6f); // she is stuck: longer than for a clue
    b.OpenAt(Page::Knows, day);
    CHECK(!b.Place().helpRows.empty());
}

void TestMapPage()
{
    dl::town::TownData town;
    std::string error;
    CHECK(town.Load(dl::town::kPath, error));
    Book b = Loaded();
    Day day;
    b.OpenAt(Page::Map, day);
    for (const auto& size : {std::pair<int, int>{1280, 720}, {1600, 900}, {2560, 1600}})
    {
        b.SetWindow(static_cast<float>(size.first), static_cast<float>(size.second));
        const dl::notepage::Box page = b.Place().content;
        dl::MapScene scene;
        scene.town = &town;
        scene.page = {page.x, page.y, page.w, page.h};
        const dl::MapFrame whole = dl::ComputeMapFrame(size.first, size.second, scene);
        const auto plain = std::make_unique<OverlayBatch>();
        dl::BuildMap(*plain, scene, whole);
        scene.spots = {{0.0f, 0.0f, "N1"}};
        const auto spot = std::make_unique<OverlayBatch>();
        dl::BuildMap(*spot, scene, whole);
        scene.circle = true;
        const auto both = std::make_unique<OverlayBatch>();
        dl::BuildMap(*both, scene, whole);
        CHECK(spot->Count() > plain->Count() && both->Count() > spot->Count()); // her pencil
        for (const float zoom : {1.0f, 4.0f})
        {
            scene.zoom = zoom;
            const dl::MapFrame f = dl::ComputeMapFrame(size.first, size.second, scene);
            CHECK(f.valid && f.size > 0.7f * page.h);
            auto batch = std::make_unique<OverlayBatch>();
            dl::BuildMap(*batch, scene, f);
            bool inside = batch->Count() > 0;
            for (int i = 0; i < batch->Count(); ++i)
            {
                const auto& v = batch->Data()[i];
                inside = inside && v.x >= page.x - 0.5f && v.x <= page.Right() + 0.5f && v.y >= page.y - 0.5f && v.y <= page.Bottom() + 0.5f;
            }
            CHECK(inside);
        }
    }
}

void TestRise()
{
    Book b = Loaded();
    Day day;
    b.Open(day);
    CHECK(b.Rise() == 36.0f); // 4 % of 900
    b.Update(0.5f * dl::notepage::kOpenSeconds, day);
    CHECK(b.Rise() == 18.0f);
    b.OpenAt(Page::Album, day);
    CHECK(b.Rise() == 18.0f); // turned while it opens: it goes on
    b.OpenAt(Page::Map, day);
    CHECK(b.Rise() == 0.0f);
    b.Update(dl::notepage::kOpenSeconds, day);
    b.OpenAt(Page::List, day);
    CHECK(b.Rise() == 0.0f);
    b.Close();
    b.Open(day);
    CHECK(b.Rise() == 36.0f);
}

} // namespace

int main()
{
    TestPages();
    InBothFaces([&] { TestPages(); });
    TestAlbum();
    InBothFaces([&] { TestAlbum(); });
    TestIcon();
    InBothFaces([&] { TestIcon(); });
    TestSavedNames();
    TestNewsWaits();
    TestAimSlip();
    TestSlipsGathered();
    TestHelp();
    InBothFaces([&] { TestHelp(); });
    TestMapPage();
    InBothFaces([&] { TestMapPage(); });
    TestRise();
    InBothFaces([&] { TestRise(); });
    std::printf("book: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
