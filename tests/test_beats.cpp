// test_beats.cpp - the table of beats (src/scene/Beats.h; data/beats.tsv; no window, no GPU).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_beats.cpp src/core/Config.cpp -o test_beats
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only beats
// Why: the opening and the ending are data the author edits; a row that names no act, a wait that can never come or a
// player stopped where the next step waits for them to walk somewhere would show only in play, as a scene that
// hangs. They are found here.
// What is checked:
//   1. the rows: each wait and each act read with its columns; each fault (columns, a sequence, a beat, a wait, an act,
//      the columns an act does not take, a speaker who is no one, a face, a key, a key waited for with no prompt
//      before it) refused with its line, nothing kept
//   2. the run: steps that wait for nothing follow in the same frame; waits for time add up to their sum over frames;
//      a place or a key only while given; nothing before a start or after the end; a skip keeps what stays and the
//      last fade (a skip on black ends shown); a fade's seconds apart from the wait before it; a key press answers
//      one wait, and never a wait that began in the press's own frame; the run plays until the frame after its last
//      step
//   3. the real file: the opening and the ending, their beats in the order of DESIGN 5.1 and 5.4; played through, every
//      step comes once in order; the player is never freed on black; no place is waited for while the player is
//      stopped; the opening leaves the player walking and the ending leaves them still; every character of the lines
//      has a glyph (tools/font/bake.py)
// Returns 1 when a check fails.

#include "check.h"
#include "render/Font12.h"
#include "scene/Beats.h"

#include <cstdio>
#include <string>
#include <vector>

namespace
{

using dl::beats::Act;
using dl::beats::BeatRun;
using dl::beats::Beats;
using dl::beats::Step;
using dl::beats::Wait;

constexpr char kPeople[] = "data/people.tsv";
constexpr char kBeats[] = "data/beats.tsv";

/// A row: sequence, beat, wait, do, arg, who, face, line.
std::string Row(const char* sequence, const char* beat, const char* wait, const char* act, const char* arg = "",
                const char* who = "", const char* face = "", const char* line = "")
{
    return std::string(sequence) + "\t" + beat + "\t" + wait + "\t" + act + "\t" + arg + "\t" + who + "\t" + face +
           "\t" + line + "\n";
}

dl::talk::Talks People()
{
    dl::talk::Talks people;
    std::string error;
    CHECK(people.ParsePeople("nagi\tNagi\nsuzu\tSuzu\n", error));
    return people;
}

void TestRows()
{
    const dl::talk::Talks people = People();
    Beats b;
    std::string error;
    const std::string table = "# a scene\n" + Row("intro", "0", "", "lock") + Row("intro", "0", "", "fade_out", "0.5") +
                              Row("intro", "1", "time:2", "card", "20:30", "", "", "the market") +
                              Row("intro", "1", "place:stage", "line", "", "suzu", "smile", "hello") +
                              Row("intro", "2", "", "prompt", "use") +
                              Row("intro", "2", "key:use", "props", "stage=broken") +
                              Row("intro", "2", "", "shot", "quay") + Row("intro", "2", "", "sound", "bell") +
                              Row("intro", "3", "", "line", "", "", "", "a caption") +
                              Row("intro", "3", "", "prompt", "shutter") + Row("intro", "3", "", "free") +
                              Row("outro", "1", "", "prompt", "aim") + Row("outro", "1", "key:aim", "fade_in", "2") +
                              Row("outro", "2", "time:3", "fade_in", "1");
    CHECK(b.Parse(table, people, error));
    CHECK(b.Sequences().size() == 2 && b.Find("intro") != nullptr && b.Find("nothing") == nullptr);
    const std::vector<Step>& s = b.Find("intro")->steps;
    CHECK(s.size() == 11 && s[0].act == Act::Lock && s[0].wait == Wait::None && s[0].row == 2);
    CHECK(s[1].act == Act::FadeOut && s[1].fade == 0.5f);
    CHECK(s[2].wait == Wait::Time && s[2].seconds == 2.0f && s[2].act == Act::Card && s[2].arg == "20:30" &&
          s[2].line == "the market" && s[2].beat == 1);
    CHECK(s[3].wait == Wait::Place && s[3].waitName == "stage" && s[3].who == "suzu" &&
          s[3].face == dl::talk::Face::Smile && s[3].line == "hello");
    CHECK(s[5].wait == Wait::Key && s[5].waitName == "use" && s[5].act == Act::Props && s[5].arg == "stage=broken");
    CHECK(s[8].act == Act::Line && s[8].who.empty() && s[9].act == Act::Prompt && s[9].arg == "shutter");
    CHECK(b.Find("outro")->steps[1].fade == 2.0f && b.Find("outro")->steps[1].waitName == "aim");
    // a fade after a wait of time: each its own seconds (the wait 3, the fade 1)
    CHECK(b.Find("outro")->steps[2].seconds == 3.0f && b.Find("outro")->steps[2].fade == 1.0f);
    CHECK(b.Names(Act::Sound) == std::vector<std::string>{"bell"} && b.Places() == std::vector<std::string>{"stage"});
    // each fault, refused with its line (the faulty row is line 2, after a good one), nothing kept
    const std::string good = Row("intro", "0", "", "lock");
    const std::string faults[] = {
        "intro\t0\t\tlock\t\t\t\n",                                // seven columns
        Row("the intro", "0", "", "lock"),                         // not a name
        Row("intro", "", "", "lock"),                              // no beat
        Row("intro", "-1", "", "lock"),                            // a beat under 0
        Row("intro", "one", "", "lock"),                           // a beat that is no number
        Row("intro", " 1", "", "lock"),                            // a space before the beat
        Row("intro", "+1", "", "lock"),                            // a sign before the beat
        Row("intro", "0", "time:soon", "lock"),                    // no seconds
        Row("intro", "0", "time:-1", "lock"),                      // seconds under 0
        Row("intro", "0", "time:inf", "lock"),                     // seconds without end
        Row("intro", "0", "time:0x2", "lock"),                     // seconds in hex
        Row("intro", "0", "time:1e3", "lock"),                     // seconds with an exponent
        Row("intro", "0", ("time:1" + std::string(39, '0')).c_str(), "lock"), // too many for a float: infinity
        Row("intro", "0", "time: 2", "lock"),                      // a space before the seconds
        Row("intro", "0", "time:1.2.3", "lock"),                   // two points
        Row("intro", "0", "time:.", "lock"),                       // a point alone
        Row("intro", "0", "place:the stage", "lock"),              // a place that is no name
        Row("intro", "0", "key:jump", "lock"),                     // no such key
        Row("intro", "0", "key:use", "lock"),                      // a key with no prompt before it
        Row("intro", "0", "later", "lock"),                        // no such wait
        Row("intro", "0", "", "dance"),                            // no such act
        Row("intro", "0", "", "card", "2030"),                     // a card's time
        Row("intro", "0", "", "card", "20:3"),                     // a card's time
        Row("intro", "0", "", "card", "99:99"),                    // no time of day
        Row("intro", "0", "", "card", "24:00"),                    // an hour past 23
        Row("intro", "0", "", "card", "12:60"),                    // minutes past 59
        Row("intro", "0", "", "card", "20:30", "suzu"),            // a card has no speaker
        Row("intro", "0", "", "fade_in", "soon"),                  // a fade's seconds
        Row("intro", "0", "", "fade_in", "1", "", "", "text"),     // a fade has no line
        Row("intro", "0", "", "shot", ""),                         // a shot's name
        Row("intro", "0", "", "sound", "the bell"),                // a sound's name
        Row("intro", "0", "", "props", "broken"),                  // THING=STATE
        Row("intro", "0", "", "props", "stage="),                  // THING=STATE
        Row("intro", "0", "", "line", "x", "", "", "text"),        // a line has no arg
        Row("intro", "0", "", "line"),                             // an empty line
        Row("intro", "0", "", "line", "", "teru", "", "text"),     // no such speaker
        Row("intro", "0", "", "line", "", "suzu", "angry", "text"), // no such face
        Row("intro", "0", "", "prompt", "jump"),                   // no such key
        Row("intro", "0", "", "free", "now"),                      // free takes nothing
    };
    for (const std::string& f : faults)
    {
        CHECK(b.Parse(good, people, error) && b.Sequences().size() == 1);
        CHECK(!b.Parse(good + f, people, error) && error.find("line 2:") == 0 && b.Sequences().empty());
    }
    // a prompt answers one wait: a second wait for the key needs a prompt again
    const std::string prompted = good + Row("intro", "0", "", "prompt", "use") + Row("intro", "0", "key:use", "lock");
    CHECK(b.Parse(prompted, people, error));
    // nor may another wait or another prompt stand between them: the press would be lost there
    const std::string use = good + Row("intro", "0", "", "prompt", "use");
    CHECK(b.Parse(use + Row("intro", "0", "", "lock") + Row("intro", "0", "key:use", "free"), people, error));
    CHECK(!b.Parse(use + Row("intro", "0", "time:1", "lock") + Row("intro", "0", "key:use", "free"), people, error));
    CHECK(!b.Parse(use + Row("intro", "0", "", "prompt", "aim") + Row("intro", "0", "key:use", "free"), people, error));
    CHECK(!b.Parse(prompted + Row("intro", "0", "key:use", "free"), people, error) && error.find("line 4:") == 0);
    // the prompt of another key does not do
    const std::string otherKey = good + Row("intro", "0", "", "prompt", "aim") + Row("intro", "0", "key:use", "lock");
    CHECK(!b.Parse(otherKey, people, error) && error.find("line 3:") == 0);
    // a sequence used again apart from its rows
    CHECK(!b.Parse(good + Row("outro", "0", "", "lock") + good, people, error) && error.find("line 3:") == 0);
}

/// The steps a run gives in one frame.
std::vector<const Step*> Frame(BeatRun& run, float seconds, const std::vector<std::string>& places = {},
                               const std::vector<std::string>& keys = {})
{
    std::vector<const Step*> out;
    run.Advance(seconds, places, keys, out);
    return out;
}

void TestRun()
{
    const dl::talk::Talks people = People();
    Beats b;
    std::string error;
    CHECK(b.Parse(Row("s", "0", "", "lock") + Row("s", "0", "", "sound", "a") +
                      Row("s", "1", "time:0.6", "sound", "b") + Row("s", "1", "time:0.6", "sound", "c") +
                      Row("s", "2", "place:stage", "props", "x=y") + Row("s", "2", "", "prompt", "use") +
                      Row("s", "2", "key:use", "shot", "d") +
                      Row("s", "3", "", "free"),
                  people, error));
    BeatRun run;
    CHECK(Frame(run, 1.0f).empty() && !run.Playing()); // nothing started
    run.Start(*b.Find("s"));
    CHECK(run.Playing());
    // the first two wait for nothing: both in the first frame
    std::vector<const Step*> got = Frame(run, 0.25f);
    CHECK(got.size() == 2 && got[0]->act == Act::Lock && got[1]->arg == "a");
    // 0.6 s after them (frames of 0.25: at 0.75), then 0.6 s after that: the second count starts at 0.6, the moment
    // the first wait ended, so it ends at 1.2 and comes in the frame that ends at 1.25; a new count at each frame
    // would give 1.5
    CHECK(Frame(run, 0.25f).empty());
    got = Frame(run, 0.25f);
    CHECK(got.size() == 1 && got[0]->arg == "b");
    CHECK(Frame(run, 0.25f).empty());
    got = Frame(run, 0.25f);
    CHECK(got.size() == 1 && got[0]->arg == "c");
    // a place only while the player stands in it; a key only in the frame it is pressed
    CHECK(Frame(run, 5.0f, {"quay"}, {"use"}).empty());
    // E in the frame the place is reached: the prompt comes, and the press answers nothing, for the prompt was not
    // on the screen when it was made
    got = Frame(run, 0.25f, {"quay", "stage"}, {"use"});
    CHECK(got.size() == 2 && got[0]->arg == "x=y" && got[1]->act == Act::Prompt);
    CHECK(Frame(run, 0.25f, {"stage"}, {"aim"}).empty());
    got = Frame(run, 0.25f, {}, {"use"});
    CHECK(got.size() == 2 && got[0]->arg == "d" && got[1]->act == Act::Free);
    // the frame that gives the last step still plays the sequence (the ending's monologue comes in it); the next
    // frame ends it, with nothing more
    CHECK(run.Playing());
    CHECK(Frame(run, 1.0f, {"stage"}, {"use"}).empty() && !run.Playing());
    // a skip: only what stays (props, lock, free), in order
    run.Start(*b.Find("s"));
    Frame(run, 0.25f); // the lock and the first sound
    got.clear();
    run.Skip(got);
    CHECK(got.size() == 2 && got[0]->act == Act::Props && got[1]->act == Act::Free && run.Playing());
    CHECK(Frame(run, 0.25f).empty() && !run.Playing());
    // a skip on black: the last fade left comes with what stays, so the picture is shown again; the fades and the
    // card before it are left out
    Beats black;
    CHECK(black.Parse(Row("k", "0", "", "fade_out", "1") + Row("k", "1", "time:2", "card", "20:30") +
                          Row("k", "1", "time:2", "fade_in", "1") + Row("k", "2", "", "fade_out", "1") +
                          Row("k", "2", "", "props", "x=y") + Row("k", "2", "time:1", "fade_in", "2") +
                          Row("k", "3", "", "free"),
                      people, error));
    run.Start(*black.Find("k"));
    CHECK(Frame(run, 0.25f).size() == 1); // the first fade_out
    got.clear();
    run.Skip(got);
    CHECK(got.size() == 3 && got[0]->act == Act::Props && got[1]->act == Act::FadeIn && got[1]->fade == 2.0f &&
          got[2]->act == Act::Free);
    // a skip that leaves black: the last fade left is a fade_out, and it comes, so the picture ends black as the
    // sequence leaves it
    Beats dark;
    CHECK(dark.Parse(Row("d", "0", "", "fade_out", "1") + Row("d", "0", "time:1", "fade_in", "1") +
                         Row("d", "1", "time:2", "props", "x=y") + Row("d", "1", "", "fade_out", "2"),
                     people, error));
    run.Start(*dark.Find("d"));
    CHECK(Frame(run, 0.25f).size() == 1); // the first fade_out
    got.clear();
    run.Skip(got);
    CHECK(got.size() == 2 && got[0]->act == Act::Props && got[1]->act == Act::FadeOut && got[1]->fade == 2.0f);
    // two waits for one key, E held in every frame: the first frame only shows the prompt, and each press after it
    // answers one wait
    Beats twice;
    CHECK(twice.Parse(Row("t", "0", "", "prompt", "use") + Row("t", "0", "key:use", "sound", "a") +
                          Row("t", "0", "", "prompt", "use") + Row("t", "0", "key:use", "sound", "b"),
                      people, error));
    run.Start(*twice.Find("t"));
    got = Frame(run, 0.1f, {}, {"use"});
    CHECK(got.size() == 1 && got[0]->act == Act::Prompt);
    got = Frame(run, 0.1f, {}, {"use"});
    CHECK(got.size() == 2 && got[0]->arg == "a" && got[1]->act == Act::Prompt);
    got = Frame(run, 0.1f, {}, {"use"});
    CHECK(got.size() == 1 && got[0]->arg == "b");
    // a fade held by a wait of time fires after the wait's seconds, whatever the fade's own
    Beats fades;
    CHECK(fades.Parse(Row("f", "0", "time:1.5", "fade_in", "0.5"), people, error));
    run.Start(*fades.Find("f"));
    CHECK(Frame(run, 0.5f).empty() && Frame(run, 0.5f).empty());
    got = Frame(run, 0.5f);
    CHECK(got.size() == 1 && got[0]->act == Act::FadeIn && got[0]->fade == 0.5f);
}

void TestData()
{
    dl::talk::Talks people;
    Beats b;
    std::string error;
    CHECK(people.Load(kPeople, "data/talk.tsv", error));
    CHECK(b.Load(kBeats, people, error));
    if (!error.empty())
    {
        std::printf("  %s\n", error.c_str());
    }
    const dl::beats::Sequence* opening = b.Find("opening");
    const dl::beats::Sequence* ending = b.Find("ending");
    CHECK(opening != nullptr && ending != nullptr);
    if (opening == nullptr || ending == nullptr)
    {
        return;
    }
    // the beats of DESIGN 5.1 (0 to 7; 8 is `gallery`, 9 and 10 the lessons of the camera) and 5.4 (1 to 6), each there, in order
    const auto beatsInOrder = [](const dl::beats::Sequence& s, int first, int last)
    {
        int at = first;
        bool ok = !s.steps.empty() && s.steps.front().beat == first;
        for (const Step& step : s.steps)
        {
            ok = ok && (step.beat == at || step.beat == at + 1);
            at = step.beat;
        }
        return ok && at == last;
    };
    CHECK(beatsInOrder(*opening, 0, 7));
    CHECK(beatsInOrder(*ending, 1, 6));
    for (const dl::beats::Sequence* s : {opening, ending})
    {
        // played through with every place and key given each frame: every step once, in order
        BeatRun run;
        run.Start(*s);
        std::vector<const Step*> played;
        for (int frame = 0; frame < 2000 && run.Playing(); ++frame)
        {
            run.Advance(0.5f, b.Places(), dl::beats::Keys(), played);
        }
        bool inOrder = played.size() == s->steps.size();
        for (std::size_t i = 0; inOrder && i < played.size(); ++i)
        {
            inOrder = played[i] == &s->steps[i];
        }
        CHECK(inOrder);
        // the player is never freed on black: a fade_out or a card leaves the picture black until a fade_in
        bool black = false;
        for (const Step* step : played)
        {
            if (step->act == Act::FadeOut || step->act == Act::Card)
            {
                black = true;
            }
            else if (step->act == Act::FadeIn)
            {
                black = false;
            }
            if (step->act == Act::Free && black)
            {
                std::printf("  line %d: %s frees the player on black\n", step->row, s->name.c_str());
                CHECK(false);
            }
        }
        // a place is never waited for while the player is stopped: the scene would hang
        bool locked = false;
        for (const Step& step : s->steps)
        {
            if (step.wait == Wait::Place && locked)
            {
                std::printf("  line %d: %s waits for a place while the player is stopped\n", step.row, s->name.c_str());
                CHECK(false);
            }
            locked = step.act == Act::Lock ? true : step.act == Act::Free ? false : locked;
        }
        // the opening hands over to `gallery`, the player walking; the ending with the photo, the player still
        CHECK(locked == (s == ending));
    }
    int boxes = 0;
    for (const dl::beats::Sequence& s : b.Sequences())
    {
        for (const Step& step : s.steps)
        {
            for (const std::string* text : {&step.line, &step.arg})
            {
                for (const char* p = text->c_str(); *p != 0;)
                {
                    const char32_t c = dl::font12::Next(p);
                    if (&dl::font12::Find(c) == &dl::font12::kBox)
                    {
                        std::printf("  line %d: no glyph for U+%04X\n", step.row, static_cast<unsigned>(c));
                        ++boxes;
                    }
                }
            }
        }
    }
    CHECK(boxes == 0); // python tools/font/bake.py
}

} // namespace

int main()
{
    TestRows();
    TestRun();
    TestData();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
