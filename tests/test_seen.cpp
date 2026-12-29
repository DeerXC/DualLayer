// test_seen.cpp - seen first, then said (docs/DESIGN.md 3.7, 10.1), on the town file that the game loads (no window, no GPU).
// What is checked:
//   1. every row of data/beats.tsv that waits with `seen` belongs to the first return or to a result, and its shot is seen in the night from the
//      spot of a photo, the foot of the stair, the way to the shelter or the market: a line that waits for a picture nobody comes to is never said
//   2. the memory leaves her where the church's light is in the picture and no turn is needed; or by the lantern, as near the middle
//   3. the crushed crate is seen from the way to the stair, before its foot
// Returns 1 when a check fails.
#include "check.h"
#include "shipped_town.h"
#include "scene/BeatPlaces.h"
#include "scene/Beats.h"
#include "scene/InSight.h"
#include "scene/PhotoSpots.h"
#include "scene/Scenery.h"
#include "scene/Things.h"
#include "scene/TownPlayer.h"

#include <cmath>
#include <cstdio>
#include <string>
#include <utility>
#include <vector>

namespace
{

using dl::Vec3;

const float kEye = dl::Player::Settings{}.eyeHeight;

struct Night
{
    dl::town::TriMesh island = Town().BuildMesh(dl::town::TownData::kBase);
    decltype(Town().BuildProps()) props = Town().BuildProps();
    dl::town::Moments moments{&island, props};
    dl::town::Things things;
    int state = dl::scene::SceneryOf(dl::day::Moment::Night).state;

    Night()
    {
        things.Init(Town());
        things.ApplyTo(moments);
    }

    bool Sees(const Vec3& feet, const dl::beats::Shot& shot) const
    {
        const float away = dl::LookAt(shot.eye, shot.at).reach;
        return dl::view::InSight(moments, {feet.x, feet.y + kEye, feet.z}, shot.at, away, state);
    }
};

void TestSeen()
{
    dl::talk::Talks people;
    dl::beats::Beats beats;
    dl::beats::BeatPlaces places;
    dl::photo::PhotoSpots spots;
    std::string error;
    CHECK(people.Load("data/people.tsv", "data/talk.tsv", error) && beats.Load("data/beats.tsv", people, error) && places.Load("data/ending.tsv", error) &&
          spots.Load("data/photos.tsv", error));
    const Night night;

    std::vector<std::pair<std::string, Vec3>> stands = {{"the stair's foot", {24.5f, 8.3f, -7.0f}}, {"the way to the shelter", {-38.0f, 24.6f, 3.5f}}, {"the market", {13.0f, 8.3f, -9.0f}}};
    for (const dl::photo::Spot& s : spots.All())
    {
        if (s.placed)
        {
            stands.push_back({s.id, s.stand});
        }
    }
    // where the first return leaves her: before the lighthouse's door, or on the gallery (its photo's stand); and the steps on the way down
    const Vec3 door{4.0f, 39.2f, 14.0f};
    const Vec3 steps{-2.5f, 38.3f, 9.25f};
    stands.push_back({"the lighthouse's door", door});
    stands.push_back({"the steps down", steps});
    int parts = 0;
    for (const dl::beats::Sequence& s : beats.Sequences())
    {
        for (const std::size_t step : dl::beats::SeenParts(s))
        {
            ++parts;
            CHECK(s.name == "first_return" || s.steps[step].beat == 12);
            const dl::beats::Shot* shot = places.FindShot(s.steps[step].arg);
            CHECK(shot != nullptr);
            std::string from;
            for (const auto& [name, feet] : stands)
            {
                from += shot != nullptr && night.Sees(feet, *shot) ? " " + name : std::string();
            }
            std::printf("  %s, %s: seen from%s\n", s.name.c_str(), s.steps[step].arg.c_str(), from.c_str());
            CHECK(!from.empty());
        }
    }
    CHECK(parts > 0);

    const dl::beats::Shot* lantern = places.FindShot("lantern_night");
    const dl::beats::Shot* church = places.FindShot("church_light");
    const dl::beats::Shot* crate = places.FindShot("crate_night");
    CHECK(lantern != nullptr && church != nullptr && crate != nullptr);
    if (lantern == nullptr || church == nullptr || crate == nullptr)
    {
        return;
    }
    CHECK(night.Sees(door, *lantern) && night.Sees(steps, *church)); // on the way down from the first return both are shown
    CHECK(night.Sees({23.0f, 8.3f, -7.0f}, *crate));
}

} // namespace

int main()
{
    TestSeen();
    std::printf("seen: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
