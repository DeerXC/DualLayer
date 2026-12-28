// test_pages.cpp - the pages of Nagi's notebook without a window: what each page holds for a Day
// (src/scene/NotebookPages.h, data/lost.tsv, data/facts.tsv) and their layout on the screen
// (src/render/NotebookPage.h).
// The source stays ASCII: the Japanese names are read from data/, and a Japanese back is written in UTF-8 bytes.
// What is checked:
//   1. the lost: rows checked (faults refused with the line); the real list: 20 people, the counts and flags of
//      DESIGN 4 (4 aerial, 10 sea watch with Suzu, 4 stair, 1 awning, 1 candles, 1 Sora), in six groups
//   2. the facts: rows checked; every fact a talk or a beat teaches has a row (Unwritten), in the real data and in a made one;
//      every clue's fact of data/help.tsv has a row
//   3. the list for a Day: headings and names in the file's order; a saved name Fading the first time the list is
//      shown, Saved after; another page shown in between does not use the fade up; Settle notes all as seen
//   4. what she knows: the rows' order, then the rest by name; a row with no text, or no row, shows ?; the pencil dot
//      until the fact is noted as seen, then only on what was learned after; Added gives each new line once, none
//      of a Day settled
//   5. the album: the ten photos in order, entered or not, the backs given; the page the notebook opens at
//   6. the layout at 1280 x 720 and 1920 x 1080: the paper and the tabs inside the window, the title and the content
//      inside the paper; the whole list of data/lost.tsv on its page, no row over another or out of its column, a
//      heading beside its first name; the help row between the title and the facts, on that page only, a long line
//      wrapped inside the paper with the facts below it; a dozen two-row facts fit, and one fact longer than a
//      column among them is hidden alone (and counted with the lines after a full last column); a hundred run on over
//      sheets,
//      each fact on one sheet, none hidden, and Turn leads through the sheets before the next page (and back, and no
//      further than the first and last page); the ten photos
//      inside the content with their numbers and a back of 13 kana inside each card; the font pixel 2 and 3.
//      The whole list from 360 to 2160 rows, the smallest and the largest windows,, 16:9 and 16:10, at the ends of [notebook]'s ranges,
//      Sora's line the last drawn; the font pixel one for each full 360 rows
//   7. the drawing: every vertex on a whole pixel; a Fading name draws as a Lost one at 0 s and as a Saved one, ringed, after
//      fade_seconds; the pencil dot, the help line, the circle of an entered photo and a turned photo's back draw
//      something; the dot stands left of its own fact's first row, the circle round its own photo's number; a layout
//      arranged for a longer list or more facts draws the lines still shown as a fresh layout does, vertex for vertex
//   8. [notebook]: read, held to its ranges (at least 2 columns and 0.8 of the window, so the list fits), the
//      defaults those of config/default.ini
// Returns 1 when a check fails.

#include "check.h"
#include "faces.h"
#include "core/Config.h"
#include "render/NotebookPage.h"
#include "render/PhotoFan.h"
#include "scene/Beats.h"
#include "scene/Aims.h"
#include "scene/Help.h"
#include "scene/NotebookPages.h"
#include "scene/Talk.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <map>
#include <string>
#include <vector>

namespace
{

using dl::OverlayBatch;
using dl::notepage::Arrange;
using dl::notepage::Box;
using dl::notepage::Layout;
using dl::notepage::NotebookSettings;
using dl::pages::Ink;
using dl::pages::Page;
using dl::pages::Pages;
using dl::pages::Shown;

bool Inside(const Box& b, const Box& in)
{
    return b.x >= in.x && b.y >= in.y && b.Right() <= in.Right() && b.Bottom() <= in.Bottom();
}

bool Overlap(const Box& a, const Box& b)
{
    return a.x < b.Right() && b.x < a.Right() && a.y < b.Bottom() && b.y < a.Bottom();
}

int Count(const std::vector<dl::pages::ListLine>& list, Ink ink)
{
    int n = 0;
    for (const dl::pages::ListLine& l : list)
    {
        n += !l.heading && l.ink == ink ? 1 : 0;
    }
    return n;
}

/// A day on which the names of the board are in the notebook.
dl::day::Day Copied()
{
    dl::day::Day day;
    day.Set(dl::pages::kCopied);
    return day;
}

void TestLost(const dl::talk::Talks& talks)
{
    Pages p;
    std::string error;
    const std::string good = "# the lost\nthe boats\taerial\t?\nthe quay\tsea_watch\tsuzu\n";
    CHECK(p.ParseLost(good, talks, error) && p.LostRows().size() == 2);
    CHECK(p.LostRows()[1].shown == talks.FindPerson("suzu")->shown && p.LostRows()[0].shown == "?");
    const char* faults[] = {
        "the quay\tsea_watch\n",         // two columns
        "\tsea_watch\t?\n",              // no group
        "the quay\tsea\t?\n",            // no such flag
        "the quay\tsea_watch\tyuu\n",    // no such person
        "the quay\tsea_watch\tsuzu\n",   // a person twice
    };
    for (const char* f : faults)
    {
        CHECK(!p.ParseLost(good + f, talks, error) && error.find("line 4:") == 0 && p.LostRows().empty());
    }
    // the real list
    const bool loaded = p.Load("data/lost.tsv", "data/facts.tsv", talks, error);
    CHECK(loaded);
    if (!loaded)
    {
        std::printf("  %s\n", error.c_str());
        return;
    }
    CHECK(p.LostRows().size() == 21);
    const std::map<std::string, int> wanted = {{"aerial", 4}, {"sea_watch", 10}, {"stair", 4},
                                               {"awning", 1}, {"candles", 1},    {"sora", 1}};
    std::map<std::string, int> counted;
    for (const dl::pages::Lost& l : p.LostRows())
    {
        ++counted[l.flag];
    }
    CHECK(counted == wanted);
    bool suzu = false;
    bool sora = false;
    for (const dl::pages::Lost& l : p.LostRows())
    {
        suzu = suzu || (l.person == "suzu" && l.flag == "sea_watch");
        sora = sora || (l.person == "sora" && l.flag == "sora");
    }
    CHECK(suzu && sora);
    int headings = 0;
    for (const dl::pages::ListLine& l : p.List(Copied()))
    {
        headings += l.heading ? 1 : 0;
    }
    CHECK(headings == 6);
}

void TestFacts(const dl::talk::Talks& talks)
{
    Pages p;
    std::string error;
    CHECK(p.ParseFacts("# facts\nradio\tthe radio\nboats\t\n", error));
    const char* faults[] = {
        "radio\n",                // one column
        "the radio\tsomething\n", // not a name
        "radio\tagain\n",         // a fact twice
    };
    for (const char* f : faults)
    {
        CHECK(!p.ParseFacts(std::string("radio\tthe radio\n") + f, error) && error.find("line 2:") == 0);
    }
    // a talk that teaches a fact with no row is found
    dl::talk::Talks taught = talks;
    CHECK(taught.Parse("e1\tsuzu\tnoon\t\tlearn:radio learn:storm\tsuzu\t\tline\n", error));
    CHECK(p.ParseFacts("radio\tthe radio\n", error));
    const std::vector<std::string> unwritten = p.Unwritten(taught);
    CHECK(unwritten.size() == 1 && unwritten[0] == "storm");
    // the real data: every fact taught has a row
    Pages real;
    CHECK(real.Load("data/lost.tsv", "data/facts.tsv", talks, error) && real.Unwritten(talks).empty());
    dl::beats::Beats beats;
    CHECK(beats.Load("data/beats.tsv", talks, error) && !beats.Names(dl::beats::Act::Learn).empty());
    for (const std::string& fact : beats.Names(dl::beats::Act::Learn))
    {
        CHECK(real.HasRow(fact));
    }
    // and every clue's fact of help (a gap row while its line is not written)
    dl::help::Clues clues;
    CHECK(clues.Load("data/help.tsv", error) && !clues.Rows().empty());
    for (const dl::help::Clue& c : clues.Rows())
    {
        if (!real.HasRow(c.fact))
        {
            std::printf("  the clue's fact %s has no row in data/facts.tsv\n", c.fact.c_str());
        }
        CHECK(real.HasRow(c.fact));
    }
}

void TestList(const Pages& loaded)
{
    Pages p = loaded;
    dl::day::Day day;
    // nothing before the names are copied, whoever is saved by then; then those fade the first time
    day.Set("stair");
    p.Show(Page::List, day);
    p.Settle(day);
    CHECK(p.List(day).empty() && p.Current().list.empty());
    day.Set(dl::pages::kCopied);
    CHECK(Count(p.List(day), Ink::Fading) == 4);
    day.Clear("stair");
    std::vector<dl::pages::ListLine> list = p.List(day);
    CHECK(list.size() == 27 && list[0].heading && list[0].text == "the boats" && !list[1].heading);
    CHECK(Count(list, Ink::Lost) == 21);
    CHECK(p.Last() == Page::List);
    // the aerial done: the four of the boats fade the first time the list is shown, and are gone after
    day.Set("aerial");
    p.Show(Page::Album, day); // another page: the fade is still to come
    CHECK(Count(p.List(day), Ink::Fading) == 4);
    p.Show(Page::List, day);
    CHECK(Count(p.Current().list, Ink::Fading) == 4 && Count(p.Current().list, Ink::Lost) == 17);
    CHECK(Count(p.List(day), Ink::Fading) == 0 && Count(p.List(day), Ink::Saved) == 4);
    p.Show(Page::List, day);
    CHECK(Count(p.Current().list, Ink::Saved) == 4 && Count(p.Current().list, Ink::Fading) == 0);
    // the stair done: only its four fade
    day.Set("stair");
    p.Show(Page::Knows, day);
    p.Show(Page::List, day);
    CHECK(Count(p.Current().list, Ink::Fading) == 4 && Count(p.Current().list, Ink::Saved) == 4);
    // a saved name keeps its place
    CHECK(p.Current().list.size() == 27);
    // a flag that saves no one changes nothing
    day.Set("something_else");
    CHECK(Count(p.List(day), Ink::Fading) == 0);
    // after a load: nothing fades that was saved before
    Pages fresh = loaded;
    dl::day::Day saved = Copied();
    saved.Set("sea_watch");
    fresh.Settle(saved);
    CHECK(Count(fresh.List(saved), Ink::Fading) == 0 && Count(fresh.List(saved), Ink::Saved) == 10);
}

void TestKnows()
{
    Pages p;
    std::string error;
    CHECK(p.ParseFacts("radio\tthe radio\nboats\t\n", error));
    dl::day::Day day;
    day.Learn("zeta");
    day.Learn("boats");
    day.Learn("radio");
    std::vector<dl::pages::FactLine> facts = p.Knows(day);
    CHECK(facts.size() == 3 && facts[0].fact == "radio" && facts[1].fact == "boats" && facts[2].fact == "zeta");
    CHECK(facts[0].text == "the radio" && facts[1].text == "?" && facts[2].text == "?"); // a gap, and no row
    CHECK(facts[0].dot && facts[1].dot && facts[2].dot);
    p.Show(Page::Knows, day);
    CHECK(p.Current().facts.size() == 3 && p.Current().facts[2].dot); // the dots of this showing are kept
    p.Show(Page::Knows, day);
    CHECK(p.Current().facts[0].dot); // shown, but not noted as seen
    p.Seen({"radio", "boats", "zeta"});
    p.Show(Page::Knows, day);
    CHECK(!p.Current().facts[0].dot && !p.Current().facts[1].dot && !p.Current().facts[2].dot);
    day.Learn("alpha");
    p.Show(Page::Map, day);
    facts = p.Knows(day);
    CHECK(facts.size() == 4 && facts[2].fact == "alpha" && facts[2].dot && !facts[0].dot && !facts[3].dot);
    CHECK(p.Last() == Page::Map && p.Current().facts.empty() && p.Current().list.empty());
    p.Settle(day);
    CHECK(!p.Knows(day)[2].dot);
    // the lines added, for the corner icon: each once, in the page's order, none of a Day settled
    Pages fresh;
    CHECK(fresh.ParseFacts("radio\tthe radio\nboats\t\n", error));
    dl::day::Day learning;
    CHECK(fresh.Added(learning).empty());
    learning.Learn("boats");
    learning.Learn("radio");
    const std::vector<dl::pages::FactLine> added = fresh.Added(learning);
    CHECK(added.size() == 2 && added[0].text == "the radio" && added[1].fact == "boats");
    CHECK(fresh.Added(learning).empty());
    learning.Learn("zeta");
    CHECK(fresh.Added(learning).size() == 1 && fresh.Added(learning).empty());
    learning.Learn("alpha");
    fresh.Settle(learning);
    CHECK(fresh.Added(learning).empty());
    // the sheet shown is kept, none below the first
    p.Show(Page::Knows, day, 2);
    CHECK(p.Current().sheet == 2);
    p.Show(Page::Knows, day, -1);
    CHECK(p.Current().sheet == 0);
}

void TestAlbum()
{
    Pages p;
    p.SetBacks({{"N1", "back one"}, {"E4", "back four"}});
    p.SetPlaces({{"N1", "the light"}, {"N3", "the hall"}});
    dl::day::Day day;
    day.Enter("N3");
    day.Enter("E4");
    p.Show(Page::Album, day);
    const std::vector<dl::pages::AlbumPhoto>& album = p.Current().album;
    CHECK(album.size() == 10 && album[0].id == "N1" && album[5].id == "N6" && album[6].id == "E1" &&
          album[9].id == "E4");
    int entered = 0;
    for (const dl::pages::AlbumPhoto& a : album)
    {
        entered += a.entered ? 1 : 0;
    }
    CHECK(entered == 2 && album[2].entered && album[9].entered);
    CHECK(album[0].label == "at noon" && album[2].label == "the hall\xE3\x83\xBB" "at noon" && album[9].label == "in the evening"); // the place of one entered
    CHECK(album[0].back == "back one" && album[9].back == "back four" && album[1].back.empty());
}

/// A photo that a mended thread changes: told once, and dotted until she has been in it again.
void TestChanges()
{
    Pages p;
    std::string error;
    CHECK(!p.ParseChanges("E9\taerial\n", error) && !p.ParseChanges("E2\taerial\ta line\n", error));
    CHECK(p.ParseChanges("E2\taerial\nE1\tsea_watch\n", error));
    dl::day::Day day;
    CHECK(!p.ChangedNow(day));
    day.Set("aerial");
    CHECK(p.ChangedNow(day));
    CHECK(!p.ChangedNow(day));
    CHECK(p.Album(day)[7].label == "\xE3\x83\xBB" "in the evening" && p.Album(day)[6].label == "in the evening");
    p.Looked("E2");
    CHECK(p.Album(day)[7].label == "in the evening");
    day.Set("sea_watch");
    p.Settle(day, {"sea_watch"}); // left before the night was seen
    CHECK(p.ChangedNow(day));

    std::string text;
    CHECK(dl::tsv::ReadFile("data/changed.tsv", text, error) && p.ParseChanges(text, error));
}

/// `n` hiragana A (UTF-8 bytes): of one width in the dots and in the smooth letters.
std::string Kana(int n)
{
    std::string s;
    for (int i = 0; i < n; ++i)
    {
        s += "\xE3\x81\x82";
    }
    return s;
}

/// A dozen facts of two rows, or `n` of them.
Shown ManyFacts(std::size_t n)
{
    Shown s;
    s.page = Page::Knows;
    for (std::size_t i = 0; i < n; ++i)
    {
        s.facts.push_back({"f" + std::to_string(i), Kana(20),
                           i % 2 == 0});
    }
    return s;
}

/// About as long as the longest back of DESIGN 3.13.
std::string LongBack()
{
    return Kana(13);
}

/// Sixty hiragana A (UTF-8 bytes): a help line about twice as long as a row of the page at 1280 x 720.
std::string LongHelp()
{
    std::string s;
    for (int i = 0; i < 60; ++i)
    {
        s += "\xE3\x81\x82";
    }
    return s;
}

/// The checks every page shares: the paper and the tabs inside the window, the title and the content in the paper.
void CheckFrame(const Layout& l, float w, float h)
{
    const Box window{0.0f, 0.0f, w, h};
    CHECK(Inside(l.page, window) && Inside(l.title, l.page) && Inside(l.content, l.page) && l.content.h > 0.0f);
    bool tabs = true;
    for (int i = 0; i < dl::pages::kPageCount; ++i)
    {
        tabs = tabs && Inside(l.tabs[i], window) && l.tabs[i].x == l.page.Right() &&
               l.tabs[i].Bottom() <= l.page.Bottom();
        tabs = tabs && (i == 0 || l.tabs[i].y >= l.tabs[i - 1].Bottom());
    }
    CHECK(tabs);
}

/// The rows of `l` inside the content, none over another, each inside its column.
void CheckRows(const Layout& l)
{
    bool inside = true;
    bool apart = true;
    for (std::size_t i = 0; i < l.rows.size(); ++i)
    {
        const Box& b = l.rows[i].box;
        inside = inside && Inside(b, l.content);
        // its column: the one whose left edge is the nearest at or before the row
        const float gap = std::round(l.content.w * 0.05f);
        const float column = std::floor((b.x - l.content.x) / (l.columnWidth + gap));
        const float right = l.content.x + column * (l.columnWidth + gap) + l.columnWidth;
        inside = inside && b.Right() <= right;
        for (std::size_t j = i + 1; j < l.rows.size(); ++j)
        {
            apart = apart && !Overlap(b, l.rows[j].box);
        }
    }
    CHECK(inside && apart);
}

/// Every heading of the list has its first name beside it.
bool HeadingsLead(const Layout& l, const Shown& shown)
{
    bool lead = true;
    for (std::size_t i = 0; i < l.rows.size(); ++i)
    {
        if (shown.list[l.rows[i].line].heading)
        {
            lead = lead && i + 1 < l.rows.size() && l.rows[i + 1].box.y == l.rows[i].box.y && l.rows[i + 1].box.x > l.rows[i].box.Right();
        }
    }
    return lead;
}

void TestLayout(const Pages& loaded)
{
    const NotebookSettings settings;
    const float sizes[][2] = {{1280.0f, 720.0f}, {1920.0f, 1080.0f}};
    for (const auto& size : sizes)
    {
        const float w = size[0];
        const float h = size[1];
        Pages p = loaded;
        dl::day::Day day = Copied();
        // the font pixel: 2 at 720 rows, 3 at 1080
        p.Show(Page::List, day);
        const Layout list = Arrange(w, h, settings, p.Current());
        CHECK(dl::subtitle::DotSize(list.lineScale) == h / 360.0f);
        CheckFrame(list, w, h);
        // the whole list on its page
        CHECK(list.hidden == 0 && list.rows.size() == 27);
        CheckRows(list);
        CHECK(HeadingsLead(list, p.Current()));
        CHECK(list.listScale > list.lineScale);
        // a heading every k lines
        for (std::size_t k = 2; k <= 6; ++k)
        {
            Shown made;
            for (std::size_t i = 0; i < 26; ++i)
            {
                made.list.push_back({"name", i % k == 0 && i + 1 < 26, Ink::Lost}); // the last a name
            }
            const Layout l = Arrange(w, h, settings, made);
            CHECK(l.hidden == 0 && HeadingsLead(l, made));
        }
        // what she knows: a dozen facts of two rows fit; a hundred do not, and are counted
        const Shown twelve = ManyFacts(12);
        const Layout knows = Arrange(w, h, settings, twelve);
        CheckFrame(knows, w, h);
        CHECK(knows.hidden == 0 && knows.rows.size() == 24); // two rows each
        CheckRows(knows);
        // one fact longer than a whole column: hidden alone, the eleven others placed
        Shown tall = twelve;
        tall.facts[3].text.clear();
        for (int i = 0; i < 400; ++i)
        {
            tall.facts[3].text += "a fact too long ";
        }
        const Layout tallLaid = Arrange(w, h, settings, tall);
        bool skipped = tallLaid.hidden == 1 && tallLaid.rows.size() == 22;
        for (const dl::notepage::Placed& r : tallLaid.rows)
        {
            skipped = skipped && r.line != 3;
        }
        CHECK(skipped && !tallLaid.rows.empty() && tallLaid.rows.back().line == 11);
        // the help row: in the paper, below the title, above every fact; no such row on another page
        CHECK(Inside(knows.help, knows.page) && knows.help.h > 0.0f && knows.help.y >= knows.title.Bottom() &&
              knows.help.Bottom() <= knows.content.y && !Overlap(knows.help, knows.rows[0].box));
        CHECK(list.help.h == 0.0f && list.content.y < knows.content.y);
        // a long help line: wrapped inside the paper, the facts below its last row; a short one or none keeps one row
        const Layout wrapped = Arrange(w, h, settings, twelve, LongHelp());
        bool rows = wrapped.helpRows.size() >= 2;
        for (const std::string& r : wrapped.helpRows)
        {
            rows = rows && OverlayBatch::TextWidth(r.c_str(), wrapped.lineScale) <= wrapped.help.w;
        }
        CHECK(rows && Inside(wrapped.help, wrapped.page) && wrapped.content.y > wrapped.help.Bottom() &&
              wrapped.help.Bottom() > knows.help.Bottom() && wrapped.rows[0].box.y >= wrapped.help.Bottom());
        const Layout shortHelp = Arrange(w, h, settings, twelve, "radio_noise");
        CHECK(shortHelp.helpRows.size() == 1 && shortHelp.content.y == knows.content.y && knows.helpRows.empty());
        // a hundred: on over the sheets, every fact on one sheet only, none hidden
        Shown hundred = ManyFacts(100);
        const Layout crowded = Arrange(w, h, settings, hundred);
        CHECK(crowded.hidden == 0 && crowded.sheets > 1 && !crowded.rows.empty() && crowded.rows[0].line == 0);
        std::vector<int> placed(hundred.facts.size(), 0);
        bool sheets = true;
        for (int sheet = 0; sheet < crowded.sheets; ++sheet)
        {
            hundred.sheet = sheet;
            const Layout one = Arrange(w, h, settings, hundred);
            sheets = sheets && one.sheets == crowded.sheets && one.hidden == 0 && !one.rows.empty();
            CheckRows(one);
            for (const dl::notepage::Placed& r : one.rows)
            {
                placed[r.line] += r.first ? 1 : 0;
            }
        }
        bool once = true;
        for (const int n : placed)
        {
            once = once && n == 1;
        }
        CHECK(sheets && once);
        // past the last sheet (the window grew taller since the sheet was opened): the last sheet is placed
        hundred.sheet = crowded.sheets - 1;
        const Layout lastSheet = Arrange(w, h, settings, hundred);
        hundred.sheet = crowded.sheets + 2;
        const Layout pastLast = Arrange(w, h, settings, hundred);
        CHECK(!pastLast.rows.empty() && pastLast.rows.size() == lastSheet.rows.size() &&
              pastLast.rows[0].line == lastSheet.rows[0].line && pastLast.sheets == crowded.sheets);
        // and a turn from there stays in range: back to the sheet before the last, on to the next page
        using dl::notepage::Turn;
        const dl::notepage::Turned back = Turn(hundred, pastLast, -1);
        CHECK(back.page == Page::Knows && back.sheet == crowded.sheets - 2);
        CHECK(Turn(hundred, pastLast, 1).page == Page::Map && Turn(hundred, pastLast, 0).sheet == crowded.sheets - 1);
        // the dots: only the facts of the sheet in sight are seen; those of the next sheet keep theirs
        Pages dots;
        dl::day::Day many;
        for (int i = 0; i < 100; ++i)
        {
            many.Learn("f" + std::to_string(100 + i)); // no rows: by name, in this order
        }
        dots.Show(Page::Knows, many);
        const Layout first = Arrange(w, h, settings, dots.Current());
        const std::vector<std::string> inSight = dl::notepage::OnSheet(first, dots.Current());
        CHECK(first.sheets > 1 && !inSight.empty() && inSight.size() < 100 && inSight[0] == "f100");
        dots.Seen(inSight);
        dots.Show(Page::Knows, many);
        const std::vector<dl::pages::FactLine>& again = dots.Current().facts;
        CHECK(again.size() == 100 && !again[0].dot && !again[inSight.size() - 1].dot && again[inSight.size()].dot &&
              again[99].dot);
        CHECK(dl::notepage::OnSheet(list, p.Current()).empty()); // the list holds no facts
        // turning: the sheets first, then the next page; back the same way; no further than the ends
        hundred.sheet = 0;
        CHECK(Turn(hundred, crowded, 1).page == Page::Knows && Turn(hundred, crowded, 1).sheet == 1);
        CHECK(Turn(hundred, crowded, -1).page == Page::Album && Turn(hundred, crowded, -1).sheet == 0);
        CHECK(Turn(hundred, crowded, 0).page == Page::Knows && Turn(hundred, crowded, 0).sheet == 0);
        hundred.sheet = crowded.sheets - 1;
        CHECK(Turn(hundred, crowded, 1).page == Page::Map && Turn(hundred, crowded, 1).sheet == 0);
        CHECK(Turn(hundred, crowded, -1).page == Page::Knows && Turn(hundred, crowded, -1).sheet == crowded.sheets - 2);
        CHECK(knows.sheets == 1 && Turn(twelve, knows, 1).page == Page::Map);
        CHECK(list.sheets == 1 && Turn(p.Current(), list, 1).page == Page::Album);
        CHECK(Turn(p.Current(), list, -1).page == Page::List);
        // the album: ten photos inside the content, apart, the number on the paper below the picture, a long back
        // inside its card
        p.SetBacks({{"N1", LongBack()}, {"N6", "a back of plain letters written long enough to wrap"}});
        p.Show(Page::Album, day);
        const Layout album = Arrange(w, h, settings, p.Current());
        CheckFrame(album, w, h);
        CHECK(album.cards.size() == 10);
        bool cards = true;
        for (std::size_t i = 0; i < album.cards.size(); ++i)
        {
            const dl::notepage::Card& c = album.cards[i];
            cards = cards && Inside(c.card, album.content) && Inside(c.photo, c.card) && Inside(c.label, c.card);
            cards = cards && c.label.y >= c.photo.Bottom() && std::fabs(c.photo.w - c.photo.h) < 0.5f;
            for (std::size_t j = i + 1; j < album.cards.size(); ++j)
            {
                cards = cards && !Overlap(c.card, album.cards[j].card);
            }
            const float rowStep = std::round(OverlayBatch::TextHeight(album.smallScale) * 1.35f);
            const float backBottom = c.backTop + rowStep * static_cast<float>(c.back.size());
            cards = cards && c.backTop >= c.card.y && backBottom <= c.card.Bottom();
            for (const std::string& r : c.back)
            {
                cards = cards && OverlayBatch::TextWidth(r.c_str(), album.smallScale) <= c.card.w;
            }
        }
        CHECK(cards && album.cards[0].back.size() >= 1 && album.cards[5].back.size() >= 2);
        CHECK(album.cards[4].card.y == album.cards[0].card.y && album.cards[5].card.y > album.cards[0].card.Bottom());
        // the map: only its frame; the map view draws into the content
        p.Show(Page::Map, day);
        const Layout map = Arrange(w, h, settings, p.Current());
        CheckFrame(map, w, h);
        CHECK(map.rows.empty() && map.cards.empty());
        CHECK(Turn(p.Current(), map, 1).page == Page::Map && Turn(p.Current(), map, -1).page == Page::Knows);
    }
}

/// Flow's count of hidden lines on one sheet: a too-tall line and the lines after a full last column together.
void TestFlowHidden()
{
    // one sheet of one column of three rows: a line of four rows is skipped alone, three lines fill the column and
    // the fourth has no room. Both count as hidden: the one too tall and the one after the full column
    using dl::notepage::Layout;
    Layout l;
    l.lineScale = 1.0f;
    l.rowHeight = dl::OverlayBatch::TextHeight(l.lineScale);
    l.content.h = l.rowHeight * 3.0f;
    l.columnWidth = 100.0f;
    const std::vector<std::vector<std::string>> rows = {{"a", "b", "c", "d"}, {"e"}, {"f"}, {"g"}, {"h"}};
    const std::vector<int> with(rows.size(), 0);
    dl::notepage::detail::Flow(l, 1, rows, with, 0.0f, false, 0);
    CHECK(l.rows.size() == 3 && l.hidden == 2);
}

/// The whole list of data/lost.tsv at window heights between and on the font pixel's steps, 16:9 and 16:10, at the
/// defaults and at every end of [notebook]'s ranges (asked beyond them too: one column, a paper of half the window).
void TestListFits(const Pages& loaded)
{
    std::vector<NotebookSettings> asked(6);
    asked[1].columns = 1;
    asked[2].height = 0.5f;
    asked[3].columns = 1;
    asked[3].height = 0.5f;
    asked[3].aspect = 0.8f;
    asked[4].columns = 4;
    asked[4].height = 1.0f;
    asked[4].aspect = 2.0f;
    asked[5].aspect = 0.8f;
    bool fits = true;
    bool whole = true;
    bool pixel = true;
    bool clear = true;
    for (const NotebookSettings& settings : asked)
    {
        for (const float h : {360.0f, 480.0f, 540.0f, 700.0f, 720.0f, 900.0f, 1080.0f, 1260.0f, 2160.0f})
        {
            if (h < 480.0f && &settings != &asked[0])
            {
                continue; // so low, the smooth letters fit the shipped paper only
            }
            for (const float w : {h * 16.0f / 9.0f, h * 16.0f / 10.0f})
            {
                Pages p = loaded;
                p.Show(Page::List, Copied());
                const Shown& shown = p.Current();
                const Layout l = Arrange(w, h, settings, shown);
                pixel = pixel && (dl::subtitle::DotSize(l.lineScale) == std::floor(h / 360.0f) ||
                                  (OverlayBatch::Smooth() && h < 720.0f && OverlayBatch::TextHeight(l.lineScale) == 16.0f));
                const bool all = l.hidden == 0 && l.rows.size() == shown.list.size() &&
                                 l.rows.back().line + 1 == shown.list.size() &&
                                 loaded.LostRows().back().person == "sora" &&
                                 shown.list.back().text == loaded.LostRows().back().shown; // Sora, the last line
                if (!all)
                {
                    std::printf("  the list at %.0f x %.0f, %d columns, height %.2f: %zu rows, %zu hidden\n", w, h,
                                settings.columns, settings.height, l.rows.size(), l.hidden);
                }
                fits = fits && all && HeadingsLead(l, shown);
                for (std::size_t i = 0; i + 1 < l.rows.size(); ++i) // a group's rows run down the sheet, none beside another group
                {
                    whole = whole && (shown.list[l.rows[i + 1].line].heading ? l.rows[i + 1].box.y > l.rows[i].box.y : l.rows[i + 1].box.y >= l.rows[i].box.y);
                }
                CheckRows(l);
                if (&settings == &asked[0]) // the last photo of the ending lies on the page and on no name, its ring included (DESIGN 5.4)
                {
                    const dl::photofan::Card photo = dl::photofan::LastCard(w, h, 1.0f, 1.0f, dl::notepage::BareCorner(l));
                    const float lean = 0.5f * photo.h * std::fabs(std::sin(photo.angle));
                    const float letter = OverlayBatch::TextHeight(l.listScale);
                    for (const auto& row : l.rows)
                    {
                        const float right = row.box.x + OverlayBatch::TextWidth(row.text.c_str(), l.listScale) + 0.45f * letter;
                        clear = clear && (right < photo.x - 0.5f * photo.w - lean || row.box.y + 1.1f * letter < photo.y - 0.5f * photo.h - lean);
                    }
                    clear = clear && photo.x + 0.5f * photo.w + lean < w && photo.y + 0.5f * photo.h + lean < h && photo.h > 0.35f * h;
                }
            }
        }
    }
    CHECK(clear);
    CHECK(fits);
    CHECK(whole);
    CHECK(pixel);
    // and with what she is about over it, in the shipped settings
    dl::aim::Aims aims;
    std::string error;
    CHECK(aims.Load("data/aims.tsv", error));
    for (const dl::aim::Aim& aim : aims.Rows())
    {
        for (const float h : {360.0f, 480.0f, 540.0f, 700.0f, 720.0f, 900.0f, 1080.0f, 1440.0f, 2160.0f})
        {
            Pages p = loaded;
            p.Show(Page::List, Copied());
            const Layout l = Arrange(h * 16.0f / 9.0f, h, NotebookSettings{}, p.Current(), aim.line);
            CHECK(l.hidden == 0 && (l.helpRows.size() == 1 || h < 480.0f));
        }
    }
}

std::vector<dl::OverlayVertex> Drawn(const Layout& l, const Shown& shown, float seconds, int turned)
{
    static OverlayBatch batch; // static: its vertices do not fit on the stack
    batch.Clear();
    dl::notepage::Draw(batch, l, shown, seconds, NotebookSettings{}, turned);
    return std::vector<dl::OverlayVertex>(batch.Data(), batch.Data() + batch.Count());
}

bool SameVertex(const dl::OverlayVertex& a, const dl::OverlayVertex& b)
{
    return std::fabs(a.x - b.x) < 1e-3f && std::fabs(a.y - b.y) < 1e-3f && a.r == b.r && a.g == b.g && a.b == b.b && a.a == b.a;
}

/// The same vertices in the same order, places and colours.
bool Same(const std::vector<dl::OverlayVertex>& a, const std::vector<dl::OverlayVertex>& b)
{
    bool same = a.size() == b.size();
    for (std::size_t i = 0; same && i < a.size(); ++i)
    {
        same = SameVertex(a[i], b[i]);
    }
    return same;
}

/// The box round the vertices `more` draws beyond `fewer`, when `more` is `fewer` with one run of vertices put in
/// where the two first differ. Empty when `more` has none more.
Box Added(const std::vector<dl::OverlayVertex>& fewer, const std::vector<dl::OverlayVertex>& more)
{
    if (more.size() <= fewer.size())
    {
        return Box{};
    }
    std::size_t i = 0;
    while (i < fewer.size() && SameVertex(fewer[i], more[i]))
    {
        ++i;
    }
    float x0 = more[i].x;
    float y0 = more[i].y;
    float x1 = x0;
    float y1 = y0;
    for (std::size_t k = i; k < i + (more.size() - fewer.size()); ++k)
    {
        x0 = std::min(x0, more[k].x);
        y0 = std::min(y0, more[k].y);
        x1 = std::max(x1, more[k].x);
        y1 = std::max(y1, more[k].y);
    }
    return {x0, y0, x1 - x0, y1 - y0};
}

/// Every corner on a whole pixel: what the dots need. Smooth letters have advances of their own and an edge drawn at any place.
bool IsRed(const dl::OverlayVertex& v)
{
    const dl::OverlayColor red = dl::ink::Red(1.0f);
    return v.r == red.r && v.g == red.g && v.b == red.b;
}

/// The box round all that the red pencil drew; empty when it drew nothing.
Box RedBox(const std::vector<dl::OverlayVertex>& all)
{
    float x0 = 1.0e9f, y0 = 1.0e9f, x1 = -1.0e9f, y1 = -1.0e9f;
    for (const dl::OverlayVertex& v : all)
    {
        if (IsRed(v))
        {
            x0 = std::min(x0, v.x);
            y0 = std::min(y0, v.y);
            x1 = std::max(x1, v.x);
            y1 = std::max(y1, v.y);
        }
    }
    return x1 < x0 ? Box{} : Box{x0, y0, x1 - x0, y1 - y0};
}

/// But for the red pencil, whose lines are drawn by hand.
bool OnPixels(const std::vector<dl::OverlayVertex>& all)
{
    bool whole = !all.empty();
    for (const dl::OverlayVertex& v : all)
    {
        whole = whole && (OverlayBatch::Smooth() || IsRed(v) || (v.x == std::round(v.x) && v.y == std::round(v.y)));
    }
    return whole;
}

void TestDraw(const Pages& loaded)
{
    const NotebookSettings settings;
    for (const float h : {720.0f, 1080.0f})
    {
        const float w = h * 16.0f / 9.0f;
        Pages p = loaded;
        p.SetBacks({{"N1", LongBack()}});
        dl::day::Day day = Copied();
        day.Learn("radio");
        day.Enter("N1");
        bool whole = true;
        bool lowered = true;
        for (Page page : {Page::List, Page::Album, Page::Knows, Page::Map})
        {
            p.Show(page, day);
            const Layout l = Arrange(w, h, settings, p.Current());
            whole = whole && OnPixels(Drawn(l, p.Current(), 0.0f, -1)) && OnPixels(Drawn(l, p.Current(), 0.0f, 0));
            // lowered, all of the page goes down together: the rows, the photos, the turned one's back
            std::vector<dl::OverlayVertex> down = Drawn(l, p.Current(), 0.0f, 0);
            for (dl::OverlayVertex& v : down)
            {
                v.y += 20.0f;
            }
            lowered = lowered && Same(Drawn(dl::notepage::Lowered(l, 20.0f), p.Current(), 0.0f, 0), down);
        }
        CHECK(whole);
        CHECK(lowered);
        // the rule under the title: over the first line below it, on every page but the map's
        p.Show(Page::Knows, day);
        const Layout ruled = Arrange(w, h, settings, p.Current(), "radio_noise");
        const auto rules = [](const std::vector<dl::OverlayVertex>& all)
        { return std::count_if(all.begin(), all.end(), [](const dl::OverlayVertex& v) { return v.a == dl::notepage::kRuleAlpha; }); };
        const float dotSize = dl::subtitle::DotSize(ruled.lineScale);
        CHECK(ruled.title.Bottom() + (dl::notepage::kRuleBelow + 1.0f) * dotSize < ruled.help.y);
        CHECK(rules(Drawn(ruled, p.Current(), 0.0f, -1)) == 6);
        p.Show(Page::Map, day);
        CHECK(rules(Drawn(Arrange(w, h, settings, p.Current()), p.Current(), 0.0f, -1)) == 0);
        // a fading name: as a lost one at first, as a saved one after the fade
        p.Show(Page::List, day);
        Shown lost = p.Current();
        const Layout l = Arrange(w, h, settings, lost);
        Shown fading = lost;
        Shown saved = lost;
        fading.list[1].ink = Ink::Fading;
        saved.list[1].ink = Ink::Saved;
        CHECK(Drawn(l, fading, 0.0f, -1).size() == Drawn(l, lost, 0.0f, -1).size());
        CHECK(Drawn(l, fading, settings.fadeSeconds, -1).size() == Drawn(l, saved, 0.0f, -1).size());
        CHECK(Drawn(l, saved, 0.0f, -1).size() > Drawn(l, lost, 0.0f, -1).size()); // the name, and the ring round it
        // half-way through a part of the ring is drawn, and the name is as dark as it was
        const std::vector<dl::OverlayVertex> none = Drawn(l, lost, 0.0f, -1);
        const std::vector<dl::OverlayVertex> half = Drawn(l, fading, settings.fadeSeconds * 0.5f, -1);
        CHECK(half.size() > none.size() && half.size() < Drawn(l, saved, 0.0f, -1).size());
        CHECK(std::all_of(half.begin(), half.end(), [](const dl::OverlayVertex& v) { return v.a > 0.0f; }));
        // the red dot of what is new; a dash for the rest
        Shown dotted = ManyFacts(3);
        Shown plain = dotted;
        for (dl::pages::FactLine& f : plain.facts)
        {
            f.dot = false;
        }
        const Layout k = Arrange(w, h, settings, dotted);
        CHECK(RedBox(Drawn(k, dotted, 0.0f, -1)).w > 0.0f && RedBox(Drawn(k, plain, 0.0f, -1)).w == 0.0f);
        // the dot of the second fact: left of its first row, within that row's height
        Shown second = plain;
        second.facts[1].dot = true;
        const Box dot = RedBox(Drawn(k, second, 0.0f, -1));
        bool dotPlaced = false;
        for (const dl::notepage::Placed& r : k.rows)
        {
            if (r.line == 1 && r.first)
            {
                dotPlaced = dot.w > 0.0f && dot.Right() <= r.box.x && dot.x >= k.content.x &&
                            dot.y >= r.box.y && dot.Bottom() <= r.box.Bottom();
            }
        }
        CHECK(dotPlaced);
        // the help line: drawn when given, on its whole pixels, inside the paper even when long; on another page
        // nothing
        const Layout helped = Arrange(w, h, settings, plain, "radio_noise");
        CHECK(Drawn(helped, plain, 0.0f, -1).size() > Drawn(k, plain, 0.0f, -1).size());
        CHECK(OnPixels(Drawn(helped, plain, 0.0f, -1)));
        Shown noFacts;
        noFacts.page = Page::Knows;
        const std::size_t frame = Drawn(Arrange(w, h, settings, noFacts), noFacts, 0.0f, -1).size();
        const std::vector<dl::OverlayVertex> longHelp =
            Drawn(Arrange(w, h, settings, noFacts, LongHelp()), noFacts, 0.0f, -1);
        bool inPaper = longHelp.size() > frame;
        for (std::size_t i = frame; i < longHelp.size(); ++i) // after the tabs, the paper and the title: the help
        {
            inPaper = inPaper && longHelp[i].x <= k.page.Right() - 0.5f * (k.page.Right() - k.content.Right());
        }
        CHECK(inPaper);
        // what she is about stands over the list
        CHECK(Drawn(Arrange(w, h, settings, lost, "radio_noise"), lost, 0.0f, -1).size() > Drawn(l, lost, 0.0f, -1).size());
        // a stale layout: arranged before the page lost lines, it draws only the lines still there
        Shown shorter = lost;
        shorter.list.resize(2); // the boats and their first name
        // as many letters as on a sheet of its own, whose letters are larger
        CHECK(Drawn(l, shorter, 0.0f, -1).size() == Drawn(Arrange(w, h, settings, shorter), shorter, 0.0f, -1).size());
        Shown fewer = ManyFacts(12);
        const Layout twelve = Arrange(w, h, settings, fewer);
        fewer.facts.resize(1);
        CHECK(Same(Drawn(twelve, fewer, 0.0f, -1), Drawn(Arrange(w, h, settings, fewer), fewer, 0.0f, -1)));
        // the album: the line under an entered photo's place, and a turned one's back
        p.Show(Page::Album, day);
        Shown entered = p.Current();
        Shown notEntered = entered;
        notEntered.album[0].entered = false;
        const Layout al = Arrange(w, h, settings, entered);
        CHECK(Drawn(al, entered, 0.0f, -1).size() > Drawn(al, notEntered, 0.0f, -1).size());
        // it stands under the first photo's words, on its own card
        const Box line = Added(Drawn(al, notEntered, 0.0f, -1), Drawn(al, entered, 0.0f, -1));
        const Box& label = al.cards[0].label;
        CHECK(line.y >= label.y + 0.8f * label.h && line.w > 0.8f * label.w && Inside(line, al.cards[0].card));
        const std::vector<dl::OverlayVertex> back = Drawn(al, entered, 0.0f, 0);
        CHECK(!back.empty() && back.size() != Drawn(al, entered, 0.0f, -1).size());
    }
}

void TestSettings()
{
    dl::Config config;
    config.ParseString("[notebook]\nheight = 3\naspect = 1.2\nfade_seconds = -1\ncolumns = 9\n");
    const NotebookSettings read = dl::notepage::ReadNotebookSettings(config);
    CHECK(read.height == 1.0f && std::fabs(read.aspect - 1.2f) < 1.0e-6f && read.fadeSeconds == 0.2f &&
          read.columns == 4);
    dl::Config low;
    low.ParseString("[notebook]\nheight = 0.5\ncolumns = 1\n");
    const NotebookSettings least = dl::notepage::ReadNotebookSettings(low);
    CHECK(std::fabs(least.height - 0.8f) < 1.0e-6f && least.columns == 2); // the least that holds the whole list
    dl::Config shipped;
    if (shipped.LoadFile("config/default.ini").errors.empty())
    {
        const NotebookSettings d = dl::notepage::ReadNotebookSettings(shipped);
        const NotebookSettings code;
        CHECK(std::fabs(d.height - code.height) < 1.0e-6f && std::fabs(d.aspect - code.aspect) < 1.0e-6f &&
              std::fabs(d.fadeSeconds - code.fadeSeconds) < 1.0e-6f && d.columns == code.columns);
        CHECK(shipped.GetFloat("notebook", "height", -1.0f) > 0.0f); // the section is there
    }
    else
    {
        CHECK(false); // config/default.ini not found from the working directory
    }
}

// The questions stand over the facts and are struck through as they are answered; the names a flag saves are given once.
void TestQuestions(const dl::talk::Talks& talks)
{
    Pages p;
    std::string error;
    CHECK(p.Load("data/lost.tsv", "data/facts.tsv", talks, error));
    for (const char* bad : {"a\tb\tc\n", "a\tb\t\tline\n", "a\tb\tc\t\n"})
    {
        CHECK(!p.ParseQuestions(bad, error) && p.Questions().empty());
    }
    std::string text;
    CHECK(dl::tsv::ReadFile("data/questions.tsv", text, error) && p.ParseQuestions(text, error) && !p.Questions().empty());
    for (const dl::pages::Question& q : p.Questions())
    {
        dl::day::Day day;
        CHECK(p.Knows(day).empty());
        const auto give = [&day](const std::string& name)
        {
            if (name == "names_copied" || name == "sora")
            {
                day.Set(name);
            }
            else
            {
                day.Learn(name);
            }
        };
        const auto find = [&]
        {
            const std::vector<dl::pages::FactLine> lines = p.Knows(day);
            for (const dl::pages::FactLine& f : lines)
            {
                if (f.fact == dl::pages::kAsks + q.name)
                {
                    return f.struck ? 2 : 1;
                }
            }
            return 0;
        };
        give(q.opens);
        CHECK(find() == 1);
        give(q.answers);
        CHECK(find() == 2);
    }
    dl::day::Day day;
    CHECK(p.SavedNow(day).empty());
    day.Set("aerial");
    CHECK(p.SavedNow(day).empty()); // the list is not copied: names that say nothing yet
    day.Set(dl::pages::kCopied);
    CHECK(p.SavedNow(day).size() == 4 && p.SavedNow(day).empty());
    p.Settle(day, {"aerial"}); // left before the night was seen
    CHECK(p.SavedNow(day).size() == 4);
    p.Settle(dl::day::Day{});
    CHECK(p.SavedNow(day).size() == 4);
    p.Settle(day);
    CHECK(p.SavedNow(day).empty() && p.Added(day).empty());
}

/// What was found out about a thread that is done stands after what is still looked for, with the answered questions.
void TestSettled(const dl::talk::Talks& talks)
{
    Pages p;
    std::string error;
    CHECK(p.Load("data/lost.tsv", "data/facts.tsv", talks, error));
    p.AddThreads({{"radio_noise", "aerial"}, {"suzu_letters", "sea_watch"}});
    dl::day::Day day;
    day.Learn("radio_noise");
    day.Learn("suzu_letters");
    day.Learn("shelter_radio"); // its thread stands in data/facts.tsv itself
    const auto place = [&p, &day](const char* fact)
    {
        const std::vector<dl::pages::FactLine> lines = Pages::Sorted(p.Knows(day));
        int at = 0;
        while (at < static_cast<int>(lines.size()) && lines[static_cast<std::size_t>(at)].fact != fact)
        {
            ++at;
        }
        CHECK(at < static_cast<int>(lines.size()));
        return std::pair<int, bool>(at, at < static_cast<int>(lines.size()) && lines[static_cast<std::size_t>(at)].settled);
    };
    CHECK(!place("radio_noise").second && !place("suzu_letters").second);
    day.Set("aerial");
    CHECK(place("radio_noise").second && !place("suzu_letters").second);
    CHECK(place("suzu_letters").first < place("radio_noise").first);
    CHECK(place("shelter_radio").second && Pages::Sorted(p.Knows(day)).size() == 5); // two headings
}

} // namespace

int main()
{
    OverlayBatch::SetFace(dl::Face::Dot12);
    dl::talk::Talks talks;
    std::string error;
    Pages pages;
    const bool loaded = talks.Load("data/people.tsv", "data/talk.tsv", error) &&
                        pages.Load("data/lost.tsv", "data/facts.tsv", talks, error);
    CHECK(loaded);
    if (!loaded)
    {
        std::printf("  %s\n", error.c_str());
        std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
        return 1;
    }
    TestLost(talks);
    TestFacts(talks);
    TestList(pages);
    TestKnows();
    TestSettled(talks);
    TestQuestions(talks);
    InBothFaces([&] { TestAlbum(); });
    TestChanges();
    InBothFaces([&] { TestLayout(pages); });
    InBothFaces([&] { TestListFits(pages); });
    TestFlowHidden();
    InBothFaces([&] { TestDraw(pages); });
    TestSettings();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
