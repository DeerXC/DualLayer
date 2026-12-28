// test_beatplay.cpp - a sequence of beats as the picture shows it (src/scene/BeatPlay.h; no window, no GPU).
// What is checked:
//   1. the real sequence of the gallery (data/beats.tsv): black and stopped from its first frame, the card 23:30, the
//      picture back and the player free; the prompt only beside the tin box; its key counts only there, opens the box
//      once and ends the sequence
//   2. the line of the first return is said, fades and goes
//      a line that is read goes at a press of E, and words alone do not hold the camera
//   3. a result (DESIGN 10.1): what waits for no picture plays alone at once, each part that waits to be seen plays alone, in any order; the time
//      until its words are read is known as it begins
//   4. a fade runs evenly and lands on its end
// Returns 1 when a check fails.
#include "check.h"
#include "scene/BeatPlay.h"

#include <cmath>
#include <cstdio>
#include <string>

namespace
{

using dl::beats::BeatPlay;
using dl::beats::Step;
constexpr float kFrame = 1.0f / 60.0f;

void Run(BeatPlay& play, float seconds, std::vector<const Step*>& out, const std::vector<std::string>& places = {},
         const std::vector<std::string>& keys = {})
{
    for (float t = 0.0f; t < seconds; t += kFrame)
    {
        play.Update(kFrame, places, keys, out);
    }
}

void TestReal()
{
    dl::talk::Talks people;
    dl::beats::Beats beats;
    std::string error;
    CHECK(people.Load("data/people.tsv", "data/talk.tsv", error) && beats.Load("data/beats.tsv", people, error));
    const dl::beats::Sequence* gallery = beats.Find("gallery");
    const dl::beats::Sequence* back = beats.Find("first_return");
    CHECK(gallery != nullptr && back != nullptr);
    if (gallery == nullptr || back == nullptr)
    {
        return;
    }
    BeatPlay play;
    std::vector<const Step*> out;
    play.Start(*gallery);
    play.Update(kFrame, {}, {}, out);
    CHECK(play.Black() == 1.0f && play.Locked() && play.Card() == nullptr);
    Run(play, 1.5f, out);
    CHECK(play.Card() != nullptr && play.Card()->arg == "23:30" && play.Black() == 0.0f); // over the picture of the title, as the storm has left it
    Run(play, 7.0f, out);
    CHECK(play.Card() == nullptr && play.Black() == 0.0f && !play.Locked() && play.Prompt().empty());
    Run(play, 0.1f, out, {}, {"use"}); // far from the box E is not its key
    CHECK(play.Playing() && out.size() == 3 && out[0]->act == dl::beats::Act::Sound && out[2]->arg == "tin_close"); // the view shows her the box
    out.clear();
    Run(play, 0.1f, out, {"tin_box"});
    CHECK(play.Prompt() == "use");
    Run(play, 0.1f, out);
    CHECK(play.Prompt().empty()); // walked away
    Run(play, 0.1f, out, {}, {"use"});
    CHECK(play.Playing() && out.empty());
    Run(play, 0.1f, out, {"tin_box"});
    Run(play, 0.1f, out, {"tin_box"}, {"use"});
    CHECK(play.Prompt().empty() && play.Locked()); // held while the view is on the box, under which she is put on the spot of the photo
    Run(play, 6.0f, out);
    CHECK(play.Playing() && !play.Locked()); // what she says of the photos holds nobody
    Run(play, 6.0f, out);
    CHECK(!play.Playing());
    int opened = 0;
    for (const Step* s : out)
    {
        opened += s->act == dl::beats::Act::Props && s->arg == "tin_box=open" ? 1 : 0;
    }
    CHECK(opened == 1);

    // opened again: a press in the first moment of a line is the box's own, the next one brings the next line at once; as soon as only
    // words are left the camera may go up
    play.Start(*gallery);
    Run(play, 9.5f, out, {"tin_box"});
    Run(play, kFrame, out, {"tin_box"}, {"use"});
    Run(play, 0.6f, out);
    const Step* first = play.Line();
    CHECK(first != nullptr && !play.Hurry() && play.HoldsCamera());
    Run(play, 0.4f, out);
    CHECK(play.Hurry());
    play.Update(kFrame, {}, {}, out);
    CHECK(play.Line() != nullptr && play.Line() != first && play.HoldsCamera());
    Run(play, 1.4f, out);
    CHECK(play.Playing() && !play.HoldsCamera());

    play.Start(*back, 0); // the light is in sight
    CHECK(play.Shown());
    Run(play, 3.0f, out);
    CHECK(play.Line() != nullptr && play.Line()->who == "nagi" && play.LineAlpha() == 1.0f && !play.Locked());
    Run(play, BeatPlay::kLineSeconds, out);
    CHECK(play.Line() == nullptr && !play.Playing());
    // a line stays as long as it takes to read: a short one the least, one of 27 characters (three bytes each) nearly 6 s
    std::string line;
    for (int i = 0; i < 27; ++i)
    {
        line += "\xE3\x81\x82";
    }
    CHECK(BeatPlay::LineSeconds(line.substr(0, 12)) == BeatPlay::kLineSeconds && std::fabs(BeatPlay::LineSeconds(line) - 5.82f) < 0.01f);
}

/// The scenes of the night keep the camera down; a sequence that waits for the camera must let it up, or nobody passes it.
void TestCamera()
{
    dl::talk::Talks people;
    dl::beats::Beats beats;
    std::string error;
    CHECK(people.Load("data/people.tsv", "data/talk.tsv", error) && beats.Load("data/beats.tsv", people, error));
    const auto holds = [&](const char* name)
    {
        BeatPlay play;
        const dl::beats::Sequence* sequence = beats.Find(name);
        CHECK(sequence != nullptr);
        if (sequence != nullptr)
        {
            play.Start(*sequence);
        }
        return play.HoldsCamera();
    };
    CHECK(!BeatPlay{}.HoldsCamera());
    CHECK(holds("aerial_saved") && holds("sea_watch_saved"));
    CHECK(!holds("chapter_finale"));
    // two changes before one return: a scene each, one at a call; a flag taken back and set again has its scene again
    using dl::beats::NextSaved;
    std::set<std::string> seen{"ramp"};
    const std::set<std::string> now{"aerial", "plain", "ramp", "sea_watch"};
    CHECK(NextSaved(beats, now, seen) == beats.Find("aerial_saved"));
    CHECK(NextSaved(beats, now, seen) == beats.Find("sea_watch_saved"));
    CHECK(NextSaved(beats, now, seen) == nullptr && seen == now);
    CHECK(NextSaved(beats, {"sea_watch"}, seen) == nullptr && NextSaved(beats, now, seen) == beats.Find("aerial_saved"));
}

void TestParts()
{
    dl::talk::Talks people;
    dl::beats::Beats beats;
    std::string error;
    CHECK(people.Load("data/people.tsv", "data/talk.tsv", error));
    CHECK(beats.Parse("x\t0\ttime:1\tprops\tlamps=on\t\t\t\nx\t0\tseen\tshot\ta\t\t\t\nx\t0\ttime:0.5\tline\t\tnagi\t\tOh\nx\t0\tseen\tshot\tb\t\t\t\n", people, error));
    CHECK(!dl::beats::Beats{}.Parse("x\t0\tseen\tline\t\tnagi\t\tOh\n", people, error)); // only a picture is seen
    if (beats.Find("x") == nullptr)
    {
        return;
    }
    const dl::beats::Sequence& x = *beats.Find("x");
    CHECK(dl::beats::SeenParts(x) == (std::vector<std::size_t>{1, 3}));
    const auto played = [&](std::size_t from, bool shown, const char* arg, bool said)
    {
        BeatPlay play;
        std::vector<const Step*> out;
        play.Start(x, from);
        CHECK(play.Shown() == shown);
        Run(play, 1.2f, out);
        CHECK(out.size() == 1 && out[0]->arg == arg && (play.Line() != nullptr) == said);
        CHECK(std::fabs(play.SecondsLeft() - (said ? BeatPlay::kLineSeconds - 0.7f : 0.0f)) < 0.05f);
        Run(play, 0.1f, out);
        CHECK(!play.Playing() && out.size() == 1);
    };
    played(3, true, "b", false); // a picture without a word
    played(1, true, "a", true);
    played(0, false, "lamps=on", false);
}

void TestFade()
{
    dl::talk::Talks people;
    dl::beats::Beats beats;
    std::string error;
    CHECK(beats.Parse("x\t0\t\tfade_out\t1\t\t\t\n", people, error));
    BeatPlay play;
    std::vector<const Step*> out;
    play.Start(*beats.Find("x"));
    play.Update(0.0f, {}, {}, out);
    CHECK(play.Black() == 0.0f);
    play.Update(0.5f, {}, {}, out);
    CHECK(std::fabs(play.Black() - 0.5f) < 1e-5f);
    play.Update(0.25f, {}, {}, out);
    CHECK(std::fabs(play.Black() - 0.75f) < 1e-5f);
    play.Update(0.5f, {}, {}, out);
    CHECK(play.Black() == 1.0f);
}

} // namespace

int main()
{
    TestReal();
    TestCamera();
    TestParts();
    TestFade();
    std::printf("beatplay: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
