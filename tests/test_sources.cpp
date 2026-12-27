// test_sources.cpp - the places of the point sounds (src/sound/Sources.h, data/sources.tsv; no window, no sound device).
// What is checked:
//   1. the rows; each fault refused with its line, nothing changed; a flag and its opposite; the festival night of the opening
//   2. the real table on the real town: every thing is there, on the map or among the things left, once in a moment;
//      of the radio's two sounds of the night one is heard, by the aerial; the noise reaches the end of the net loft lane well, before the office's window is in sight
// Returns 1 when a check fails.
#include "check.h"
#include "scene/BeatPlaces.h"
#include "scene/LeftThings.h"
#include "scene/Things.h"
#include "sound/Sources.h"

#include <algorithm>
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

} // namespace

int main()
{
    TestRows();
    TestReal();
    std::printf("sources: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
