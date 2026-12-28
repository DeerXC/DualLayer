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

/// UNITS: radians from the middle of the picture, to the side.
float Aside(const Vec3& feet, float yaw, const Vec3& at)
{
    return std::remainder(std::atan2(at.x - feet.x, at.z - feet.z) - yaw, 6.2831853f);
}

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
    const dl::beats::Standing* road = places.FindStand("first_night");
    CHECK(road != nullptr);
    if (road == nullptr)
    {
        return;
    }
    const dl::beats::Standing* door = places.FindStand("first_lamp");
    CHECK(door != nullptr);
    if (door == nullptr)
    {
        return;
    }
    stands.push_back({"first_night", road->feet});
    stands.push_back({"first_lamp", door->feet});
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

    constexpr float kInView = 0.35f; // UNITS: radians: TownSession::InView: no turn
    const dl::beats::Shot* lantern = places.FindShot("lantern_night");
    const dl::beats::Shot* church = places.FindShot("church_light");
    const dl::beats::Shot* crate = places.FindShot("crate_night");
    CHECK(lantern != nullptr && church != nullptr && crate != nullptr);
    if (lantern == nullptr || church == nullptr || crate == nullptr)
    {
        return;
    }
    CHECK(night.Sees(door->feet, *lantern) && night.Sees(road->feet, *church));
    CHECK(std::fabs(Aside(door->feet, door->yaw, lantern->at)) < kInView && std::fabs(Aside(road->feet, road->yaw, church->at)) < kInView);
    CHECK(night.Sees({23.0f, 8.3f, -7.0f}, *crate));
}

} // namespace

int main()
{
    TestSeen();
    std::printf("seen: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
