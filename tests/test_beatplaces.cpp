// test_beatplaces.cpp - where the opening and the ending happen (src/scene/BeatPlaces.h; data/opening.tsv, data/ending.tsv; no window, no GPU).
// Why: data/beats.tsv names places, shots and stands, data/opening.tsv gives them their metres. A name written differently in the
// two would hold the opening for ever at a place nobody can reach, and show only in play.
// What is checked: each kind of row read; each fault refused with its line, nothing kept; a place of several rows, its radius and
// its floor; every place, shot and stand that the rows `opening`, `finale` and `ending` name is there, and every group of people.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Aims.h"
#include "scene/BeatPlaces.h"
#include "scene/Beats.h"
#include "scene/Prompts.h"

#include <algorithm>
#include <cstdio>
#include <string>
#include <vector>

namespace
{

using dl::beats::Act;
using dl::beats::BeatPlaces;
using dl::beats::Step;
using dl::beats::Wait;

void TestRows()
{
    BeatPlaces p;
    std::string error;
    CHECK(p.Parse("# a scene\nplace\tstage\t1 2 3\t2\t\nplace\tstage\t11 2 3\t1\t\nstand\tquay\t4 5 6\t90 -10\t\n"
                  "shot\tsea\t1 2 3\t4 5 6\t0 2 1\nfigure\tsuzu\t1 2 3\t180\tstage\n",
                  error));
    const auto at = [&](float x, float y, float z)
    {
        std::vector<std::string> names;
        p.AddPlacesAt({x, y, z}, names);
        return names;
    };
    CHECK(at(2.5f, 2.0f, 3.0f) == std::vector<std::string>{"stage"} && at(11.5f, 2.0f, 3.0f).size() == 1);
    CHECK(at(3.5f, 2.0f, 3.0f).empty() && at(1.0f, 5.0f, 3.0f).empty()); // outside the radius; the floor above
    CHECK(p.FindStand("quay") != nullptr && std::fabs(p.FindStand("quay")->yaw - 1.5708f) < 1e-3f && p.FindStand("sea") == nullptr);
    CHECK(p.FindShot("sea") != nullptr && p.FindShot("sea")->at.x == 4.0f && p.FindShot("sea")->hold == 2.0f);
    CHECK(p.Figures().size() == 1 && p.Figures()[0].with == "stage");
    CHECK(p.Parse("figure\tsuzu\t1 2 3\t180\tsong:sit:hear\n", error) && p.Figures()[0].with == "song" && p.Figures()[0].idle == dl::stand::Idle::Sit && p.Figures()[0].does == "hear");
    CHECK(!p.Parse("figure\tsuzu\t1 2 3\t180\tsong:sleep\n", error));
    const std::string good = "place\tstage\t1 2 3\t2\t\n";
    for (const char* fault : {"place\tstage\t1 2 3\t2\n", "place\tthe stage\t1 2 3\t2\t\n", "place\tstage\t1 2\t2\t\n", "place\tstage\t1 2 3 4\t2\t\n",
                              "place\tstage\t1 2 3\t0\t\n", "stand\tquay\t1 2 3\t90\t\n", "shot\tsea\t1 2 3\t4 5 6\t0 0 1\n",
                              "shot\tsea\t1 2 3\t4 5\t0 1 1\n", "figure\tsuzu\t1 2 3\t\t\n", "door\tstage\t1 2 3\t2\t\n"})
    {
        CHECK(!p.Parse(good + fault, error) && error.find("line 2:") == 0 && at(1.0f, 2.0f, 3.0f).empty());
    }
    const std::string shot = "shot\tsea\t1 2 3\t4 5 6\t0 2 1\n";
    CHECK(!p.Parse(shot + shot, error)); // one name, two poses
}

/// The picture never jumps where the player has the view (docs/DESIGN.md 3.7). A scene of chapter 5 that stops her begins with the view of now: a turn or a
/// flight. She is put elsewhere, and a shot cuts, only under black, and as she may walk again no black is left. Any other scene stops nobody.
void CheckJoins(const dl::beats::Sequence& s, const BeatPlaces& places, const BeatPlaces& end)
{
    const bool chapter5 = s.name == "opening" || s.name == "finale" || s.name == "ending" || s.name == "gallery";
    bool locked = s.name == "ending"; // it goes on from the finale's black
    bool entering = false;            // stopped, and the picture is still that of play
    bool black = locked;
    for (const Step& step : s.steps)
    {
        const dl::beats::Shot* shot = step.act != Act::Shot ? nullptr : places.FindShot(step.arg) != nullptr ? places.FindShot(step.arg) : end.FindShot(step.arg);
        bool good = true;
        if (step.act == Act::Lock)
        {
            good = chapter5 || s.name == "chapter_finale";
            entering = !locked && !black;
            locked = true;
        }
        else if (step.act == Act::Free)
        {
            good = !black;
            locked = false;
        }
        else if (step.act == Act::FadeOut || step.act == Act::Card)
        {
            good = !entering || step.act == Act::FadeOut;
            good = good && !(entering && step.fade > 0.0f); // the turn comes first
            black = true;
        }
        else if (step.act == Act::FadeIn)
        {
            black = false;
        }
        else if (step.act == Act::Turn)
        {
            good = locked && !black;
            entering = false;
        }
        else if (step.act == Act::Shot)
        {
            good = !locked || black || !entering || shot == nullptr || shot->in > 0.0f;
            entering = false;
        }
        else if (step.act == Act::Props && step.arg.rfind("nagi=", 0) == 0)
        {
            good = black || step.arg == "nagi=first_photo"; // under the view of the box
        }
        CHECK(good);
        if (!good)
        {
            std::printf("  data/beats.tsv line %d: %s: a jump of the picture between play and a scene\n", step.row, s.name.c_str());
        }
    }
}

/// Every place, shot, stand, prompt and group of people that the sequence `name` asks for has its row in `file`.
void CheckNames(const dl::beats::Beats& beats, const char* name, const BeatPlaces& places, const char* file)
{
    const dl::beats::Sequence* sequence = beats.Find(name);
    CHECK(sequence != nullptr);
    if (sequence == nullptr)
    {
        return;
    }
    for (const Step& s : sequence->steps)
    {
        const bool put = s.act == Act::Props && s.arg.rfind("nagi=", 0) == 0;
        const bool group = s.act == Act::Props && s.arg.rfind("people=", 0) == 0;
        const bool known = (s.wait != Wait::Place || places.FindPlace(s.waitName) != nullptr) &&
                           ((s.act != Act::Shot && s.act != Act::Turn) || places.FindShot(s.arg) != nullptr) &&
                           (!put || places.FindStand(s.arg.substr(5)) != nullptr) &&
                           (!group || std::any_of(places.Figures().begin(), places.Figures().end(),
                                                  [&](const dl::beats::Figure& f) { return f.with == s.arg.substr(7); })) &&
                           (s.act != Act::Prompt || s.line.empty() ||
                            dl::prompt::KindOf(s.line, dl::prompt::Kind::Count) != dl::prompt::Kind::Count);
        if (!known)
        {
            std::printf("  data/beats.tsv line %d: %s%s has no row in %s, or its verb no prompt\n", s.row, s.waitName.c_str(), s.arg.c_str(), file);
        }
        CHECK(known);
    }
}

void TestData()
{
    dl::talk::Talks people;
    dl::beats::Beats beats;
    BeatPlaces places;
    BeatPlaces end;
    std::string error;
    CHECK(people.Load("data/people.tsv", "data/talk.tsv", error) && beats.Load("data/beats.tsv", people, error) &&
          places.Load("data/opening.tsv", error) && end.Load("data/ending.tsv", error));
    if (!error.empty())
    {
        std::printf("  %s\n", error.c_str());
    }
    CheckNames(beats, "opening", places, "data/opening.tsv");
    CheckNames(beats, "finale", end, "data/ending.tsv");
    CheckNames(beats, "ending", end, "data/ending.tsv");
    // a scene between them takes its shots from either table; two are worked out from the thing they show
    for (const dl::beats::Sequence& s : beats.Sequences())
    {
        CheckJoins(s, places, end);
        for (const Step& step : s.steps)
        {
            const bool known = (step.act != Act::Shot && step.act != Act::Turn) || step.arg == "tin_close" || step.arg == "church_light" ||
                               places.FindShot(step.arg) != nullptr || end.FindShot(step.arg) != nullptr;
            CHECK(known);
        }
    }
    CHECK(end.FindPlace("studio_door") != nullptr);
    // the place that an aim names is a shot of the table of the ending
    dl::aim::Aims aims;
    CHECK(aims.Load("data/aims.tsv", error));
    for (const dl::aim::Aim& a : aims.Rows())
    {
        CHECK(a.shot.empty() || end.FindShot(a.shot) != nullptr);
    }
    CHECK(places.FindShot("title") != nullptr && places.FindStand("quay") != nullptr && places.FindStand("tin_box") != nullptr);
    // the captain and Suzu, who speak, are drawn
    for (const char* who : {"captain", "suzu"})
    {
        CHECK(std::any_of(places.Figures().begin(), places.Figures().end(), [&](const dl::beats::Figure& f) { return f.name == who; }));
    }
}

} // namespace

int main()
{
    TestRows();
    TestData();
    std::printf("beatplaces: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
