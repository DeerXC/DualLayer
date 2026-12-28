// test_sources.cpp - the places of the point sounds (src/sound/Sources.h, data/sources.tsv; no window, no sound device).
// What is checked:
//   1. the rows; each fault refused with its line, nothing changed; a flag and its opposite; the festival night of the opening
//   2. the real table on the real town: every thing is there, on the map or among the things left, once in a moment;
//      of the radio's two sounds of the night one is heard, by the aerial; the noise reaches the end of the net loft lane well, before the office's window is in sight
//   3. the ground under the feet at places of the real town, every material of which has a row in data/soles.tsv (src/sound/Steps.h)
// Returns 1 when a check fails.
#include "check.h"
#include "scene/BeatPlaces.h"
#include "scene/LeftThings.h"
#include "scene/Things.h"
#include "sound/Sources.h"
#include "sound/Steps.h"

#include <algorithm>
#include <chrono>
#include <cstdio>
#include <string>
#include <vector>

namespace
{

using dl::sound::Sources;

dl::sound::SoundList List()
{
    dl::sound::SoundList list;
    std::string error;
    CHECK(list.Load("data/sounds.tsv", error));
    return list;
}

void TestRows()
{
    const dl::sound::SoundList list = List();
    Sources s;
    std::string error;
    CHECK(s.Parse("radio_noise\tradio\t3\t45\t!aerial\nquay_sea\tthe sea\t1\t2\t\n", list, error) && s.All().size() == 2);
    dl::day::Day day;
    CHECK(s.All()[0].Heard(day) && s.All()[1].Heard(day));
    day.Set("aerial");
    CHECK(!s.All()[0].Heard(day) && s.All()[1].Heard(day));
    // the opening: only the festival's own sources, and those only while its night is shown
    CHECK(!s.All()[1].Heard(day, true, true));
    CHECK(s.Parse("festival_night\tthe pole\t3\t45\tplayed\n", list, error)); // whatever the hour and the storm are
    CHECK(s.All()[0].Heard(day, true, false, true) && !s.All()[0].Heard(day, true, true, false) && !s.All()[0].Heard(day));
    CHECK(s.Parse("festival_night\tthe pole\t3\t45\tfestival\n", list, error));
    CHECK(s.All()[0].Heard(day, true, true) && !s.All()[0].Heard(day, true, false) && !s.All()[0].Heard(day));
    CHECK(s.Parse("radio_noise\tradio\t3\t45\t!aerial\nquay_sea\tthe sea\t1\t2\t\n", list, error));
    for (const char* bad : {"radio_noise\tradio\t3\t45\n", "bell\tradio\t3\t45\t\n", "nothing\tradio\t3\t45\t\n", "radio_noise\t\t3\t45\t\n",
                            "radio_noise\tradio\t3\t3.5\t\n", "radio_noise\tradio\tx\t45\t\n", "radio_noise\tradio\t3\t45\t!\n"})
    {
        CHECK(!s.Parse(bad, list, error) && error.find("line 1:") == 0 && s.All().size() == 2);
    }
}

void TestReal()
{
    Sources s;
    std::string error;
    CHECK(s.Load("data/sources.tsv", List(), error) && !s.All().empty());
    dl::town::TownData town;
    CHECK(town.Load(dl::town::kPath, error));
    dl::town::Things things;
    things.Init(town);
    std::string rows;
    std::vector<dl::left::Left> left;
    CHECK(dl::tsv::ReadFile("data/left.tsv", rows, error) && dl::left::Parse(rows, left, error));
    dl::beats::BeatPlaces opening;
    CHECK(opening.Load("data/opening.tsv", error) && opening.OneOf("player") != nullptr && opening.OneOf("audience") == nullptr);
    dl::day::Day before;
    dl::day::Day mended;
    mended.Set("aerial");
    for (const dl::sound::Source& r : s.All())
    {
        std::size_t i = 0;
        while (i < town.things.size() && town.things[i].name != r.thing)
        {
            ++i;
        }
        const bool lies = std::any_of(left.begin(), left.end(), [&r](const dl::left::Left& l) { return l.thing == r.thing; });
        const bool person = opening.OneOf(r.thing) != nullptr;
        CHECK((i < town.things.size()) + (town.PlaceOf(r.thing) != nullptr) + lies + person == 1); // one of the four, or the first would hide the others
        for (std::size_t m = 0; lies && m < 3; ++m) // one of a name in a moment: the sound has one place
        {
            CHECK(std::count_if(left.begin(), left.end(), [&](const dl::left::Left& l) { return l.thing == r.thing && l.moments[m]; }) <= 1);
        }
        if (i == town.things.size())
        {
            continue;
        }
        if (r.sound == "radio_noise" || r.sound == "radio_clear")
        {
            CHECK(r.Heard(before) == (r.sound == "radio_noise") && r.Heard(mended) == (r.sound == "radio_clear"));
            const dl::Vec3 at = things.HandleOf(i);
            const float lane = std::hypot(at.x + 8.3f, at.z + 20.6f); // the lane's end
            CHECK(dl::sound::DistanceGain(lane, r.inner, r.outer) > 0.4f);
        }
    }
}

/// What Nagi hears under her feet in the real town: the slabs of the quay and of the market lie over sand and grass.
void TestFloors()
{
    std::string error;
    dl::town::TownData town;
    CHECK(town.Load(dl::town::kPath, error));
    dl::sound::Soles soles;
    CHECK(soles.Load("data/soles.tsv", error) && soles.GroundRows() == dl::kGroundKinds);
    for (const dl::town::Material& m : town.materials) // a new material is given its sound, and no silent default
    {
        const bool told = soles.OfMaterial(m.name) != dl::sound::Soles::kMissing;
        if (!told)
        {
            std::printf("  the material '%s' has no row in data/soles.tsv\n", m.name.c_str());
        }
        CHECK(told);
    }
    dl::sound::Floors floors;
    floors.Build(town, soles);
    using dl::sound::Sole;
    constexpr struct
    {
        const char* place;
        Sole sole;
    } kPlaces[] = {{"the west quay (2)", Sole::Stone}, {"the market square", Sole::Stone}, {"the pier", Sole::Wood},
                   {"the keeper's timber stair", Sole::Wood}, {"the net loft", Sole::Wood}, {"the lighthouse door", Sole::Earth}};
    for (const auto& p : kPlaces)
    {
        const dl::town::Place* place = town.PlaceOf(p.place);
        CHECK(place != nullptr);
        if (place != nullptr && floors.Under(place->at, dl::scene::kStateStorm, false) != p.sole)
        {
            std::printf("  %s: not the ground expected\n", p.place);
            CHECK(false);
        }
    }
    // between two boards of the timber stair, where the ground shows (a step of a played run)
    CHECK(floors.Under({-10.46f, 21.38f, 31.05f}, dl::scene::kStateNoon, false) == Sole::Wood);
    // it is asked at every step: how long that takes is printed, and must stay far under a frame
    const auto from = std::chrono::steady_clock::now();
    for (int i = 0; i < 20; ++i)
    {
        floors.Under(town.PlaceOf("the market square")->at, dl::scene::kStateNoon, false);
    }
    const double each = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - from).count() / 20.0;
    std::printf("  the ground under a foot is found in %.2f ms\n", each);
    CHECK(each < 1.0);
}

} // namespace

int main()
{
    TestRows();
    TestReal();
    TestFloors();
    std::printf("sources: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
