// test_help.cpp - help when stuck without a window: the clue help points at for a Day, its two levels and the reset
// on progress (src/scene/Help.h, data/help.tsv).
// The source stays ASCII: the Japanese lines are read from data/, and compared as UTF-8 bytes.
// What is checked:
//   1. the rows: faults refused with their line (columns, a favour or an unknown thread, a fact that is not a name or
//      has a row already, a thread whose rows are split); a refused file keeps none
//   2. the real data: 20 clues, five for each of the four threads in the order aerial, sea watch, stair, family; the
//      threads are flags of the Day; the first row holds the two lines DESIGN 10.9 quotes
//   3. the order: the first unread clue of the thread whose clue was read last, or of the earliest open one; a
//      thread done, or every clue of it read, leads on to the next one
//   4. the levels: vague before exact_seconds, exact with the circle from then on, no circle for a clue with no
//      place; an unwritten line shows the mark ? (pages::kPlaceholder)
//   5. the reset on progress: Stuck counts the seconds and starts again when the Day gains a fact or a flag; the icon
//      shows once, as the level turns to 2
//   6. every thread done, or every clue read: no hint
//   7. [help]: read, held to its range, the default that of config/default.ini
//   8. what teaches each clue's fact: a clue no talk teaches is listed (Untaught); the real data's such clues are
//      printed: a thing or a photo teaches them (data/clues.tsv, tests/test_clues.cpp)
//   9. players who dawdle: the threads in every order, after none, half or all of their clues, saved and loaded at every step: help
//      points at a clue that can be had now, with words at both levels
// Returns 1 when a check fails.

#include "check.h"
#include "core/Config.h"
#include "scene/Clues.h"
#include "scene/Day.h"
#include "scene/Help.h"
#include "scene/Talk.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <initializer_list>
#include <string>
#include <vector>

namespace
{

using dl::day::Day;
using dl::day::Moment;
using dl::help::Clues;
using dl::help::HelpSettings;
using dl::help::Hint;
using dl::help::IconNow;
using dl::help::Stuck;

// two threads of two clues; the second clue of the aerial has both lines, the others none
const char* kMade = "# made\n"
                    "aerial\ta1\tthe radio room\t\t\n"
                    "aerial\ta2\tthe quay\tvague a2\texact a2\n"
                    "sea_watch\ts1\tthe wall\t\t\n"
                    "sea_watch\ts2\t\t\t\n";

Clues Made()
{
    Clues c;
    std::string error;
    CHECK(c.Parse(kMade, error) && c.Rows().size() == 4);
    return c;
}

void TestRows()
{
    Clues c;
    std::string error;
    const char* faults[] = {
        "aerial\ta1\tplace\tvague\n",                        // four columns
        "awning\ta1\t\t\t\n",                                // a favour, not a thread
        "harbour\ta1\t\t\t\n",                               // no such thread
        "aerial\ta 1\t\t\t\n",                               // the fact is not a name
        "aerial\ta1\t\t\t\naerial\ta1\t\t\t\n",              // a fact twice
        "aerial\ta1\t\t\t\nstair\tb1\t\t\t\naerial\ta2\t\t\t\n", // the aerial's rows split
    };
    for (const char* f : faults)
    {
        error.clear();
        CHECK(!c.Parse(f, error) && error.rfind("line ", 0) == 0 && c.Rows().empty());
    }
    CHECK(!c.Parse("# a comment\n\naerial\ta1\t\t\t\nfault\n", error) && error.rfind("line 4:", 0) == 0);
    CHECK(c.Parse(kMade, error) && c.Rows().size() == 4);
    CHECK(!c.Parse("aerial\ta1\n", error) && c.Rows().empty()); // a refused file keeps none
    CHECK(c.Parse(kMade, error));
    CHECK(!c.Load("data/no_such_file.tsv", error) && c.Rows().size() == 4); // a missing file keeps the clues before
}

void TestData()
{
    Clues c;
    std::string error;
    const bool loaded = c.Load("data/help.tsv", error);
    CHECK(loaded);
    if (!loaded)
    {
        std::printf("  %s\n", error.c_str());
        return;
    }
    const std::vector<dl::help::Clue>& rows = c.Rows();
    std::vector<std::string> order; // the threads as the rows bring them up
    for (const dl::help::Clue& r : rows)
    {
        CHECK(!r.vague.empty() && !r.exact.empty()); // a gap here is a player who is stuck and reads ?
        if (order.empty() || order.back() != r.thread)
        {
            order.push_back(r.thread);
        }
    }
    CHECK(order == dl::help::Threads());
    for (const std::string& t : dl::help::Threads())
    {
        bool flag = false;
        for (const std::string& f : dl::day::Threads())
        {
            flag = flag || f == t;
        }
        CHECK(flag); // a thread of help is a flag of the Day
    }
    // DESIGN 10.9: the first clue is the log paper; both its lines start with the harbour (U+6E2F, UTF-8 E6 B8 AF)
    const std::string harbour = "\xE6\xB8\xAF";
    CHECK(!rows.empty() && rows[0].fact == "radio_noise" && rows[0].vague.rfind(harbour, 0) == 0 &&
          rows[0].exact.rfind(harbour, 0) == 0 && rows[0].vague != rows[0].exact);
    const Hint h = c.For(Day(), 0.0f, HelpSettings{});
    CHECK(h.any && h.fact == "radio_noise" && h.line == rows[0].vague && !h.place.empty());
}

void TestOrder()
{
    const Clues c = Made();
    const HelpSettings s;
    Day day;
    CHECK(c.For(day, 0.0f, s).fact == "a1");
    day.Learn("a2"); // a later clue read first
    CHECK(c.For(day, 0.0f, s).fact == "a1");
    day.Learn("a1");
    CHECK(c.For(day, 0.0f, s).fact == "s1" && c.For(day, 0.0f, s).thread == "sea_watch"); // every aerial clue read
    Day done;
    done.Set("aerial"); // the aerial done with no clue read
    CHECK(c.For(done, 0.0f, s).fact == "s1");
    done.Learn("s1");
    CHECK(c.For(done, 0.0f, s).fact == "s2");
    Day later;
    later.Learn("s1"); // a clue of a later thread read: help goes on with the thread she follows
    CHECK(c.For(later, 0.0f, s).fact == "s2");
    later.Learn("s2"); // all of it read: the earliest open thread
    CHECK(c.For(later, 0.0f, s).fact == "a1");
    later.Learn("a1"); // the newest clue first, and a done thread is followed no longer
    CHECK(c.Followed(later) == std::vector<std::string>({"aerial", "sea_watch"}));
    later.Set("aerial");
    CHECK(c.Followed(later) == std::vector<std::string>({"sea_watch"}));
}

void TestLevels()
{
    const Clues c = Made();
    const HelpSettings s; // 180 s
    Day day;
    day.Learn("a1"); // the target is a2, whose lines are written
    const Hint vague = c.For(day, 0.0f, s);
    CHECK(vague.any && vague.level == 1 && vague.line == "vague a2" && !vague.circle && vague.place == "the quay");
    CHECK(c.For(day, 179.9f, s).level == 1);
    const Hint exact = c.For(day, 180.0f, s);
    CHECK(exact.level == 2 && exact.line == "exact a2" && exact.circle && exact.place == "the quay");
    CHECK(c.For(day, std::nanf(""), s).level == 1);
    HelpSettings quick;
    quick.exactSeconds = 30.0f;
    CHECK(c.For(day, 30.0f, quick).level == 2 && c.For(day, 29.0f, quick).level == 1);
    // a line not written yet shows the mark ?, at both levels, as every other gap of the notebook does
    const Day none;
    CHECK(c.For(none, 0.0f, s).line == "?" && c.For(none, 999.0f, s).line == "?" && c.For(none, 999.0f, s).circle);
    // a clue with no place: exact, but nowhere to circle
    Day placeless;
    placeless.Learn("a1");
    placeless.Learn("a2");
    placeless.Learn("s1"); // the target is s2
    const Hint nowhere = c.For(placeless, 999.0f, s);
    CHECK(nowhere.any && nowhere.fact == "s2" && nowhere.level == 2 && nowhere.place.empty() && !nowhere.circle);
}

void TestProgress()
{
    const Clues c = Made();
    const HelpSettings s;
    Day day;
    Stuck stuck;
    stuck.Update(0.0f, day);
    for (int i = 0; i < 18; ++i)
    {
        stuck.Update(10.0f, day);
    }
    CHECK(std::fabs(stuck.Seconds() - 180.0f) < 1.0e-3f);
    const Hint before = c.For(day, 170.0f, s);
    const Hint exact = c.For(day, stuck.Seconds(), s);
    CHECK(exact.level == 2);
    CHECK(IconNow(before, exact));  // turned exact: the icon shows
    CHECK(!IconNow(exact, exact));  // once only
    CHECK(!IconNow(before, before)); // still vague
    stuck.Update(-1.0f, day);
    stuck.Update(std::nanf(""), day);
    CHECK(std::fabs(stuck.Seconds() - 180.0f) < 1.0e-3f); // no time from a bad step
    day.Learn("a1"); // progress: a clue read
    stuck.Update(10.0f, day);
    CHECK(stuck.Seconds() == 0.0f && c.For(day, stuck.Seconds(), s).level == 1);
    stuck.Update(200.0f, day);
    CHECK(c.For(day, stuck.Seconds(), s).level == 2);
    day.Learn("s2"); // a fact of a later thread is progress as well, and the target goes over to it
    stuck.Update(10.0f, day);
    CHECK(stuck.Seconds() == 0.0f && c.For(day, stuck.Seconds(), s).fact == "s1");
    stuck.Update(200.0f, day);
    day.Set("awning"); // a flag gained
    stuck.Update(10.0f, day);
    CHECK(stuck.Seconds() == 0.0f);
    stuck.Update(200.0f, day);
    day.Clear("awning"); // one lost and one gained in the same frame: as many as before
    day.Set("candles");
    stuck.Update(10.0f, day);
    CHECK(stuck.Seconds() == 0.0f);
    // the icon again when the next clue turns exact, even straight from an exact line of the clue before
    const Hint s1 = c.For(day, 500.0f, s);
    day.Learn("s1");
    const Hint a2 = c.For(day, 500.0f, s);
    CHECK(s1.level == 2 && s1.fact == "s1" && a2.fact == "a2");
    CHECK(IconNow(s1, a2) && IconNow(c.For(day, 0.0f, s), a2));
}

void TestDone()
{
    const Clues c = Made();
    const HelpSettings s;
    Day all;
    all.Set("aerial");
    all.Set("sea_watch");
    const Hint h = c.For(all, 999.0f, s);
    CHECK(!h.any && h.line.empty() && !h.circle && h.fact.empty() && c.Target(all) == nullptr);
    CHECK(!IconNow(Hint{}, h));
    Day read; // every clue read, no thread done: nothing left to read
    for (const char* f : {"a1", "a2", "s1", "s2"})
    {
        read.Learn(f);
    }
    CHECK(!c.For(read, 999.0f, s).any);
    // the real data: the four threads done
    Clues real;
    std::string error;
    CHECK(real.Load("data/help.tsv", error));
    Day finished;
    for (const std::string& t : dl::help::Threads())
    {
        finished.Set(t);
    }
    CHECK(!real.For(finished, 999.0f, s).any);
    CHECK(real.For(finished, 999.0f, s).line.empty());
}

void TestSettings()
{
    dl::Config low;
    low.ParseString("[help]\nexact_seconds = 2\n");
    CHECK(dl::help::ReadHelpSettings(low).exactSeconds == 10.0f);
    dl::Config high;
    high.ParseString("[help]\nexact_seconds = 99999\n");
    CHECK(dl::help::ReadHelpSettings(high).exactSeconds == 1800.0f);
    HelpSettings bad;
    bad.exactSeconds = std::nanf("");
    CHECK(dl::help::Sanitize(bad).exactSeconds == 180.0f);
    dl::Config shipped;
    if (shipped.LoadFile("config/default.ini").errors.empty())
    {
        CHECK(shipped.GetFloat("help", "exact_seconds", -1.0f) > 0.0f); // the section is there
        CHECK(shipped.GetFloat("help", "aim_hint_seconds", -1.0f) > 0.0f);
        CHECK(std::fabs(dl::help::ReadHelpSettings(shipped).exactSeconds - HelpSettings{}.exactSeconds) < 1.0e-6f);
    }
    else
    {
        CHECK(false); // config/default.ini not found from the working directory
    }
}

void TestTaught()
{
    dl::talk::Talks talks;
    std::string error;
    const bool loaded = talks.Load("data/people.tsv", "data/talk.tsv", error);
    CHECK(loaded);
    if (!loaded)
    {
        std::printf("  %s\n", error.c_str());
        return;
    }
    dl::talk::Talks made = talks;
    CHECK(made.Parse("e1\tsuzu\tnoon\t\tlearn:a1 learn:s2\tsuzu\t\tline\n", error));
    const std::vector<std::string> untaught = Made().Untaught(made);
    CHECK(untaught.size() == 2 && untaught[0] == "a2" && untaught[1] == "s1");
    // the real data: the clues that a thing or a photo has to teach
    Clues real;
    CHECK(real.Load("data/help.tsv", error));
    const std::vector<std::string> silent = real.Untaught(talks);
    std::printf("  help: %zu of %zu clues' facts are taught by no talk:", silent.size(),
                real.Rows().size());
    for (const std::string& g : silent)
    {
        std::printf(" %s", g.c_str());
    }
    std::printf("\n");
}

/// Whether `fact` can be learned as `day` stands: by a clue that is still there, or from a person who is heard out in every moment.
bool CanLearn(const std::string& fact, const Day& day, const dl::clue::Clues& clues, const dl::talk::Talks& talks)
{
    for (const dl::clue::Clue& c : clues.All())
    {
        if (c.fact == fact && (c.until.empty() || !day.Has(c.until)))
        {
            return true;
        }
    }
    for (const dl::talk::Person& p : talks.People())
    {
        for (const Moment m : {Moment::Night, Moment::Noon, Moment::Evening})
        {
            Day heard = day;
            for (int i = 0; i < 8 && !heard.Knows(fact); ++i)
            {
                const dl::talk::Entry* said = talks.Pick(p.name, heard, m, "");
                if (said == nullptr)
                {
                    break;
                }
                dl::talk::Apply(*said, heard, m);
            }
            if (heard.Knows(fact))
            {
                return true;
            }
        }
    }
    return false;
}

// Players who dawdle (docs/DESIGN.md 10.9): the threads done in every order, each after none, half or all of its clues, the game quit
// and loaded at every step. While a thread is open, help points at a clue that can be had now, in the author's words or their stand-in.
void TestDawdlers()
{
    dl::clue::Clues clues;
    dl::talk::Talks talks;
    Clues help;
    std::string error;
    CHECK(clues.Load("data/clues.tsv", error) && talks.Load("data/people.tsv", "data/talk.tsv", error) && help.Load("data/help.tsv", error));
    const HelpSettings s;
    int steps = 0;
    int lost = 0;
    const auto check = [&](const Day& played)
    {
        Day day;
        const bool loaded = day.Load(played.Save(), error);
        const Hint vague = help.For(day, 0.0f, s);
        const Hint exact = help.For(day, s.exactSeconds, s);
        const bool same = loaded && vague.fact == help.For(played, 0.0f, s).fact;
        const bool said = !vague.any || (vague.level == 1 && exact.level == 2 && vague.line != "?" && exact.line != "?" && vague.line != exact.line);
        const bool there = !vague.any || CanLearn(vague.fact, day, clues, talks);
        ++steps;
        if (!same || !said || !there)
        {
            ++lost;
            std::printf("  help loses the player at %s: %s\n", vague.fact.c_str(), !same ? "another clue after loading" : !said ? "no words" : "it cannot be had now");
        }
    };
    std::vector<std::string> order = {"aerial", "sea_watch", "stair"};
    std::sort(order.begin(), order.end());
    do
    {
        for (int reads = 0; reads < 27; ++reads) // none, half or all of the clues of each thread
        {
            Day day;
            day.Set("names_copied");
            int part = reads;
            for (const std::string& thread : order)
            {
                std::vector<std::string> facts;
                for (const dl::help::Clue& c : help.Rows())
                {
                    if (c.thread == thread)
                    {
                        facts.push_back(c.fact);
                    }
                }
                const std::size_t read = facts.size() * static_cast<std::size_t>(part % 3) / 2;
                part /= 3;
                check(day);
                for (std::size_t i = 0; i < read; ++i)
                {
                    day.Learn(facts[facts.size() - 1 - i]); // from the last: out of help's order
                    check(day);
                }
                day.Set(thread);
                check(day);
            }
            CHECK(help.For(day, 0.0f, s).thread == "sora"); // the finale's clues are what is left
        }
    } while (std::next_permutation(order.begin(), order.end()));
    std::printf("  dawdling players: %d steps, %d lost\n", steps, lost);
    CHECK(steps > 500 && lost == 0);
}

} // namespace

int main()
{
    TestRows();
    TestData();
    TestOrder();
    TestLevels();
    TestProgress();
    TestDone();
    TestSettings();
    TestTaught();
    TestDawdlers();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
