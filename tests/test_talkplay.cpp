// test_talkplay.cpp - tests of where the people stand and of a talk as it is played (no window, no GPU):
// src/scene/Stands.h, src/scene/TalkPlay.h.
// What is checked:
//   1. the table: data/stands.tsv reads; each kind of wrong row is refused and the rows of before are kept; the first row
//      whose flag holds is used, and a row without a place puts nobody there
//      the head turns to Nagi, at most 45 degrees, with no jump behind the back
//   2. whom E talks to: the nearest in reach on the same floor who has something to say
//   3. a talk: E goes line by line, the end is noted on the Day with its effects, a first meeting goes on by itself into
//      the next entry
//      a photo shown is answered at once; what it cut short is taken up again, a last line counts as heard
//   4. walking off or leaving the moment ends it and notes nothing; a step aside does not; the line fades and is gone
//   5. who stands at a placed row is in no wall in the town of its moment, and Nagi's body fits beside each of them, where she talks from
// Returns 1 when a check fails.
#include "check.h"
#include "scene/BeatPlaces.h"
#include "scene/Moments.h"
#include "scene/Scenery.h"
#include "scene/Stands.h"
#include "scene/TalkPlay.h"
#include "scene/Things.h"
#include "scene/Town.h"

#include <array>
#include <cmath>
#include <cstdio>
#include <string>

namespace
{

using namespace dl;
using day::Day;
using day::Moment;
using stand::Stands;
using talk::TalkPlay;
using talk::Talks;

Talks People()
{
    Talks t;
    std::string error;
    CHECK(t.ParsePeople("nagi\tN\nkochi\tK\nteru\tT\nsora\tS\n", error));
    CHECK(t.Parse("secret\t*\tnoon\tfirst\t\tnagi\t\tkeep it\n"
                  "secret\t\t\t\t\t*\t\tyes\n"
                  "bent\tkochi\t*\tphoto:E2\tset:showed\tkochi\t\tthe pole\n"
                  "other\t*\t*\tphoto\t\t*\t\twhat of it\n"
                  "radio\tkochi\t*\t\tlearn:kochi_noise\tkochi\t\tnoise\n"
                  "stop\tsora\t*\t\t\tnagi\t\tnot yet\n"
                  "word\tteru\tnight\tflag:aerial\t\tteru\t\tclosed\n",
                  error));
    return t;
}

const char* kTable = "kochi\tnoon\t0 0 0\t90\tstand\t\n"
                     "kochi\tnight\t10 0 0\t0\tstand\taerial\n"
                     "kochi\tnight\t20 0 0\t0\tsit\t\n"
                     "teru\tnight\t11 0 0\t0\tstand\t\n"
                     "sora\tnoon\t?\t?\tstand\t\n";

Stands Rows(const Talks& people)
{
    Stands s;
    std::string error;
    CHECK(s.Parse(kTable, people, error));
    return s;
}

void TestTable()
{
    const Talks people = People();
    Stands s = Rows(people);
    Day day;
    CHECK(s.There(Moment::Noon, day).size() == 1 && std::fabs(s.There(Moment::Noon, day)[0]->yaw - 1.5708f) < 1e-3f);
    CHECK(s.There(Moment::Evening, day).empty());
    const Vec3 seated = stand::BodyOf(*s.There(Moment::Night, day)[0]); // he sits and looks north: the seat is south of his feet
    CHECK(seated.x == 20.0f && std::fabs(seated.z + 0.45f) < 1e-4f && stand::BodyOf(*s.There(Moment::Noon, day)[0]).x == 0.0f);
    CHECK(s.There(Moment::Night, day)[0]->feet.x == 20.0f);
    day.Set("aerial");
    CHECK(s.There(Moment::Night, day).size() == 2 && s.There(Moment::Night, day)[0]->feet.x == 10.0f);

    const char* wrong[] = {
        "kochi\tnoon\t0 0 0\t0\tstand\n",             // five columns
        "bob\tnoon\t0 0 0\t0\tstand\t\n",             // nobody
        "nagi\tnoon\t0 0 0\t0\tstand\t\n",            // the player
        "kochi\tdawn\t0 0 0\t0\tstand\t\n",           // no moment
        "kochi\tnoon\t0 0\t0\tstand\t\n",             // two numbers and the yaw
        "kochi\tnoon\t0 0 0\t?\tstand\t\n",           // half a place
        "kochi\tnoon\t0 0 0\t0\tfly\t\n",             // no idle
        "kochi\tnoon\t0 0 0\t0\tstand\tmoon\n",       // no flag
        "kochi\tnoon\t0 0 0\t0\tstand\t!\n",          // not, of nothing
        "kochi\tnoon\t0 0 0\t0\tstand\t\nkochi\tnoon\t1 0 0\t0\tstand\taerial\n", // never used
    };
    for (const char* w : wrong)
    {
        std::string error;
        CHECK(!s.Parse(w, people, error) && !error.empty() && s.All().size() == 5);
    }
}

void TestHead()
{
    const Vec3 feet{5.0f, 0.0f, 5.0f};
    const auto turn = [&](float degrees, float metres)
    {
        const float a = degrees * 0.017453293f;
        return stand::HeadTurn(feet, 0.0f, {feet.x + metres * std::sin(a), 0.0f, feet.z + metres * std::cos(a)}) * 57.29578f;
    };
    CHECK(std::fabs(turn(30.0f, 1.5f) - 30.0f) < 0.1f && std::fabs(turn(-30.0f, 1.5f) + 30.0f) < 0.1f);
    CHECK(std::fabs(turn(80.0f, 1.5f) - 45.0f) < 0.1f && turn(30.0f, 5.0f) == 0.0f);
    CHECK(std::fabs(turn(179.0f, 1.5f) - turn(-179.0f, 1.5f)) < 3.0f); // no jump as she passes behind
}

void TestOffer()
{
    const Talks people = People();
    const Stands s = Rows(people);
    Day day;
    const auto who = [&](const Vec3& feet, Moment moment) -> std::string
    {
        const stand::Stand* found = TalkPlay::Offer(people, s.There(moment, day), feet, day, moment);
        return found == nullptr ? "" : found->person;
    };
    CHECK(who({1.5f, 0.0f, 0.0f}, Moment::Noon) == "kochi" && who({2.5f, 0.0f, 0.0f}, Moment::Noon).empty());
    CHECK(who({1.0f, 3.0f, 0.0f}, Moment::Noon).empty()); // a floor above
    Stands withSora;
    std::string error;
    CHECK(withSora.Parse("sora\tnoon\t0 0 0\t0\tstand\t\n", people, error));
    CHECK(TalkPlay::Offer(people, withSora.There(Moment::Noon, day), {0.5f, 0.0f, 0.0f}, day, Moment::Noon) == nullptr);
    CHECK(who({11.0f, 0.0f, 0.0f}, Moment::Night).empty()); // Teru has nothing to say yet, Kochi is elsewhere
    day.Set("aerial");
    CHECK(who({11.0f, 0.0f, 0.0f}, Moment::Night) == "teru" && who({10.2f, 0.0f, 0.0f}, Moment::Night) == "kochi");
}

void TestNamed()
{
    const Talks people = People();
    Day day;
    dl::talk::Entry entry = *people.Pick("kochi", day, Moment::Noon, "");
    entry.id = dl::talk::kOpening + "kochi";
    TalkPlay play;
    CHECK(play.Say(entry, {}, Moment::Night) && play.Running());
    for (std::size_t i = 0; i < entry.lines.size(); ++i)
    {
        play.Next(people, day);
    }
    CHECK(!play.Running() && !day.Met("kochi")); // his first meeting is still to come
}

void TestTalk()
{
    const Talks people = People();
    const Stands s = Rows(people);
    Day day;
    const stand::Stand& kochi = *s.There(Moment::Noon, day)[0];
    const Vec3 near{1.0f, 0.0f, 0.0f};
    TalkPlay play;
    CHECK(play.Shown() == nullptr && play.Start(people, kochi, day, Moment::Noon) && play.Running());
    play.Update(0.05f, near, Moment::Noon);
    CHECK(play.Shown() != nullptr && play.Shown()->text == "keep it" && play.Alpha() < 1.0f);
    play.Update(1.0f, near, Moment::Noon);
    CHECK(play.Alpha() == 1.0f && !play.LineRead());
    play.Update(2.0f, near, Moment::Noon); // a short line: read after 2.6 s, and it stays until E
    CHECK(play.LineRead() && play.Shown()->text == "keep it");
    play.Next(people, day);
    CHECK(!play.LineRead());
    CHECK(play.Shown()->text == "yes" && play.Shown()->speaker == "kochi" && !day.Met("kochi"));
    play.Next(people, day); // the first meeting is noted, and he goes on
    CHECK(day.Met("kochi") && play.Running() && play.Shown()->text == "noise" && !day.Knows("kochi_noise"));
    play.Next(people, day);
    CHECK(!play.Running() && day.Knows("kochi_noise") && play.Shown() != nullptr);
    CHECK(!play.Update(1.0f, near, Moment::Noon) && play.Shown() == nullptr);
    play.Next(people, day); // no talk: nothing
    CHECK(!play.Running());

    // broken off
    Day other;
    CHECK(play.Start(people, kochi, other, Moment::Noon));
    CHECK(!play.Update(0.1f, {3.0f, 0.0f, 0.0f}, Moment::Noon) && play.Running()); // a step aside
    CHECK(play.Update(0.1f, {3.6f, 0.0f, 0.0f}, Moment::Noon) && !play.Running() && !other.Met("kochi"));
    CHECK(play.Start(people, kochi, other, Moment::Noon));
    CHECK(play.Update(0.1f, near, Moment::Night) && !play.Running() && !other.Met("kochi"));
}

void TestPhoto()
{
    const Talks people = People();
    const Stands s = Rows(people);
    Day day;
    const stand::Stand& kochi = *s.There(Moment::Noon, day)[0];
    TalkPlay play;
    CHECK(!play.Show(people, day, "N1")); // no talk
    // cut short at the first line of a first meeting: answered, then taken up again there
    CHECK(play.Start(people, kochi, day, Moment::Noon));
    play.Update(1.0f, {1.0f, 0.0f, 0.0f}, Moment::Noon);
    CHECK(play.Show(people, day, "N1") && play.Shown()->text == "what of it" && play.Shown()->speaker == "kochi");
    CHECK(play.Show(people, day, "E2") && play.Shown()->text == "the pole"); // another one, at the last line of the answer
    play.Next(people, day);
    CHECK(play.Running() && play.Shown()->text == "keep it" && day.Has("showed"));
    // at the last line: that one was heard, and what follows a first meeting is kept for after the answer
    play.Next(people, day);
    CHECK(play.Shown()->text == "yes" && play.Show(people, day, "N1") && day.Met("kochi"));
    play.Next(people, day);
    CHECK(play.Running() && play.Shown()->text == "noise");
    CHECK(play.Show(people, day, "N1") && day.Knows("kochi_noise"));
    play.Next(people, day);
    CHECK(!play.Running());
    CHECK(people.Answer("sora", day, Moment::Noon, "N1") == nullptr); // not to be shown one

    // the answer has set what the cut line does not go with: that line is not taken up again
    Talks song;
    std::string error;
    CHECK(song.ParsePeople("nagi\tNagi\nsuzu\tSuzu\n", error) && song.Parse("yes.suzu\tsuzu\tnoon\tphoto:E1 !flag:sea_watch\tset:sea_watch\tsuzu\t\tat the church\n"
                     "wait.suzu\tsuzu\tnoon\t!flag:sea_watch\t\tsuzu\t\tnobody sees the dress\nwait.suzu\t\t\t\t\tsuzu\t\tnobody\n", error));
    Stands at;
    CHECK(!at.Parse("suzu\tnoon\t0 0 0\t0\tsit:\t\n", song, error) && !at.Parse("suzu\tnoon\t0 0 0\t0\thear\t\n", song, error));
    CHECK(at.Parse("suzu\tnoon\t0 0 0\t0\tsit:hear\t\n", song, error) && at.All()[0].idle == dl::stand::Idle::Sit && at.All()[0].does == "hear");
    CHECK(at.Parse("suzu\tnoon\t0 0 0\t0\tstand\t\n", song, error));
    Day sung;
    CHECK(play.Start(song, *at.There(Moment::Noon, sung)[0], sung, Moment::Noon) && play.Show(song, sung, "E1"));
    play.Next(song, sung);
    CHECK(sung.Has("sea_watch") && !play.Running());
}

// Whether the three balls of a body (scene/Player.h) with their radius taken as `radius` touch nothing solid with the feet at `feet`.
bool Fits(const town::Moments& solids, const Vec3& feet, float radius, int state)
{
    for (const float over : {0.41f, 1.01f, 1.61f}) // UNITS: metres: the balls 0.6 apart, the lowest clear of the floor
    {
        Vec3 ball{feet.x, feet.y + over, feet.z};
        if (solids.PushOut(ball, radius, state) > 0.005f)
        {
            return false;
        }
    }
    return true;
}

void TestTheGame()
{
    constexpr float kNagi = 0.32f;   // UNITS: metres: her body's 0.35 and room for a wall she touches
    constexpr float kPerson = 0.18f; // UNITS: metres: half as deep as a person is: they may stand against a bench, never in it
    Talks people;
    std::string error;
    CHECK(people.Load("data/people.tsv", "data/talk.tsv", error));
    Stands s;
    const bool ok = s.Load("data/stands.tsv", people, error);
    CHECK(ok && !s.All().empty());
    if (!ok)
    {
        std::printf("    %s\n", error.c_str());
    }
    town::TownData town;
    CHECK(town.Load(town::kPath, error));
    const town::TriMesh island(town.BuildMesh(town::TownData::kBase));
    const std::array<town::TriMesh, scene::kStateCount> props(town.BuildProps());
    town::Moments solids(&island, props);
    town::Things things;
    things.Init(town);
    things.ApplyTo(solids);
    int open = 0;
    const auto named = [](const stand::Stand& row, bool held) // a CHECK prints its line alone, and one line stands for every row of the table
    {
        if (!held)
        {
            std::printf("    %s, %s, at %.2f %.2f %.2f\n", row.person.c_str(), day::MomentWord(row.moment), row.feet.x, row.feet.y, row.feet.z);
        }
        return held;
    };
    for (const stand::Stand& row : s.All())
    {
        if (!row.placed)
        {
            ++open;
            continue;
        }
        const int state = scene::SceneryOf(row.moment).state;
        float y = 0.0f;
        CHECK(named(row, solids.FloorAt(row.feet.x, row.feet.z, row.feet.y + 0.5f, row.feet.y - 0.5f, state, y) && std::fabs(y - row.feet.y) < 0.1f));
        // one who sits has the seat at the back of the legs: only who stands is asked for
        CHECK(named(row, row.idle == stand::Idle::Sit || Fits(solids, row.feet, kPerson, state)));
        bool beside = false; // a place to talk from
        for (int k = 0; k < 8; ++k)
        {
            const float a = 0.785398f * static_cast<float>(k);
            Vec3 her{row.feet.x + 1.2f * std::sin(a), 0.0f, row.feet.z + 1.2f * std::cos(a)};
            beside = beside || (solids.FloorAt(her.x, her.z, row.feet.y + 0.5f, row.feet.y - 0.5f, state, her.y) && Fits(solids, her, kNagi, state));
        }
        CHECK(named(row, beside));
    }
    // the people of the finale and the ending stand on a floor too, none of them on a pew
    beats::BeatPlaces ending;
    std::string fault;
    CHECK(ending.Load("data/ending.tsv", fault));
    for (const beats::Figure& f : ending.Figures())
    {
        float y = 0.0f;
        const bool on = solids.FloorAt(f.feet.x, f.feet.z, f.feet.y + 0.5f, f.feet.y - 0.5f, scene::SceneryOf(day::Moment::Night).state, y) &&
                        std::fabs(y - f.feet.y) < 0.1f;
        if (!on)
        {
            std::printf("  %s of %s: feet %.2f, floor %.2f\n", f.name.c_str(), f.with.c_str(), f.feet.y, y);
        }
        CHECK(on);
    }
    // those of the opening who stand: on the quay, the stage and the stair; who is afloat sits in a boat, which is no floor
    beats::BeatPlaces opening;
    CHECK(opening.Load("data/opening.tsv", fault));
    for (const beats::Figure& f : opening.Figures())
    {
        float y = 0.0f;
        const bool on = f.with == "afloat" || (solids.FloorAt(f.feet.x, f.feet.z, f.feet.y + 0.5f, f.feet.y - 0.5f, scene::SceneryOf(day::Moment::Evening).state, y) &&
                                               std::fabs(y - f.feet.y) < 0.1f);
        if (!on)
        {
            std::printf("  %s of %s: feet %.2f, floor %.2f\n", f.name.c_str(), f.with.c_str(), f.feet.y, y);
        }
        CHECK(on);
    }
    std::printf("  stands: %d of %zu rows have no place yet\n", open, s.All().size());
}

// A line comes letter by letter at the pace of its speaker; E shows the rest first and goes on after that.
void TestPace()
{
    const std::string kStop = "a\xE3\x80\x82" "b"; // a, the full stop, b
    CHECK(text::Letters(kStop) == 3 && text::Spoken(kStop, 0.0f, 10.0f) == 0 && text::Spoken("abc", 0.0f, 0.0f) == 3);
    CHECK(text::Spoken("abc", 0.25f, 10.0f) == 2 && text::Spoken("abc", 0.35f, 10.0f) == 3);
    CHECK(text::Spoken(kStop, 0.35f, 10.0f) == 2 && text::Spoken(kStop, 0.6f, 10.0f) == 3); // the breath after a sentence
    Talks t;
    std::string error;
    CHECK(!t.ParsePeople("teru\tT\t9\n", error) && !t.ParsePeople("teru\tT\tx\n", error));
    CHECK(t.ParsePeople("nagi\tN\nteru\tT\t0.5\n", error) && t.Parse("one\tteru\tnoon\t\t\tteru\t\tabcd\none\t\t\t\t\tnagi\t\tabcd\n", error));
    Day day;
    TalkPlay play;
    play.SetSpeed(10.0f);
    play.Say(t.Entries().front(), {}, Moment::Noon);
    play.Update(0.25f, {}, Moment::Noon);
    CHECK(play.Spoken(t) == 1); // half as fast
    play.Next(t, day);
    CHECK(play.Spoken(t) == 4 && play.Shown()->speaker == "teru");
    play.Next(t, day);
    CHECK(play.Shown()->speaker == "nagi" && play.Spoken(t) == 0);
    play.Update(0.25f, {}, Moment::Noon);
    CHECK(play.Spoken(t) == 2);
}

} // namespace

int main()
{
    TestPace();
    TestTable();
    TestHead();
    TestOffer();
    TestNamed();
    TestTalk();
    TestPhoto();
    TestTheGame();
    std::printf("talkplay: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
