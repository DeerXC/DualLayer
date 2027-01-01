// test_rooms.cpp - the follow camera in the rooms of the town (docs/DESIGN.md 3.7, scene/TownPlayer.h): while she stands under
// a ceiling, the camera does not leave the room through a wall.
// Reads data/town.dlt (python tools/dlmap.py build). Method: from a place in each room the floor is filled, in steps of
// half a metre, as far as a ceiling hangs over it and a body fits; on every place the camera is asked for 16 yaws, three
// pitches and the start and the farthest distance of the wheel. A view has left the room when the camera is off the filled
// floor and the straight line from her head to it goes through something solid. A view through an open door is
// counted and printed only; one over the sill of a window has left the room too.
// Which places are a room is asked of the plan (Town.h RoomAt): all of the filled floor of a room, nothing under the open sky and nothing under an arch.
// Prints the worst places of each room. Returns 1 when a check fails.

#include "check.h"
#include "scene/FollowCamera.h"
#include "scene/Moments.h"
#include "scene/Scenery.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TownPlayer.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace
{
using dl::Vec3;
namespace town = dl::town;
namespace follow = dl::follow;

constexpr float kCell = 0.5f;     // UNITS: metres between two places
constexpr float kReach = 9.0f;    // UNITS: metres from the seed that the filling goes
constexpr float kCeiling = 14.0f; // UNITS: metres over the floor in which a ceiling is looked for (the nave is the highest)
constexpr float kPivot = 1.35f;   // UNITS: metres the pivot of the camera is over the feet

struct Room
{
    const char* name;
    float x, floor, z;
};
constexpr Room kRooms[] = {{"home", 5.5f, 34.8f, 8.6f},         {"church", -47.0f, 24.6f, 5.0f},   {"market hall", 15.1f, 8.3f, 1.0f},
                           {"upper hall", 15.0f, 16.0f, 1.0f},   {"harbour office", -1.7f, 1.0f, -15.0f},
                           {"radio room", 1.1f, 5.0f, -12.4f},   {"lighthouse", -1.6f, 40.0f, 14.0f}};

bool Roofed(const town::Moments& m, const Vec3& at, int state)
{
    float y = 0.0f;
    return m.FloorAt(at.x, at.z, at.y + kCeiling, at.y + 0.05f, state, y);
}

/// Whether the straight line from `a` to `b` meets something solid.
bool Crosses(const town::Moments& m, const Vec3& a, const Vec3& b, int state)
{
    constexpr float kThin = 0.03f;
    const Vec3 d{b.x - a.x, b.y - a.y, b.z - a.z};
    const float length = std::sqrt(d.x * d.x + d.y * d.y + d.z * d.z);
    for (float s = 0.0f; s < length; s += kThin)
    {
        Vec3 p{a.x + d.x * s / length, a.y + d.y * s / length, a.z + d.z * s / length};
        if (m.PushOut(p, kThin, state) > 1.0e-4f)
        {
            return true;
        }
    }
    return false;
}

/// The feet of a body on the places of a room.
std::vector<Vec3> Places(const town::Moments& m, const Room& room, int state)
{
    std::vector<Vec3> places;
    float y = 0.0f;
    std::set<std::pair<int, int>> seen;
    std::vector<std::pair<std::pair<int, int>, float>> open;
    for (int i = -2; i <= 2; ++i) // what stands on the seed itself does not matter
    {
        for (int j = -2; j <= 2; ++j)
        {
            if (m.FloorAt(room.x + kCell * static_cast<float>(i), room.z + kCell * static_cast<float>(j), room.floor + 1.2f, room.floor - 1.2f, state, y))
            {
                seen.insert({i, j});
                open.push_back({{i, j}, y});
            }
        }
    }
    while (!open.empty())
    {
        const auto [cell, from] = open.back();
        open.pop_back();
        const Vec3 at{room.x + kCell * static_cast<float>(cell.first), from, room.z + kCell * static_cast<float>(cell.second)};
        if (std::hypot(at.x - room.x, at.z - room.z) > kReach || !m.FloorAt(at.x, at.z, from + 0.45f, from - 0.45f, state, y) ||
            !Roofed(m, {at.x, y + 1.7f, at.z}, state))
        {
            continue;
        }
        Vec3 chest{at.x, y + 1.0f, at.z};
        if (m.PushOut(chest, 0.3f, state) > 1.0e-3f)
        {
            continue;
        }
        places.push_back({at.x, y, at.z});
        for (const auto& [i, j] : {std::pair{1, 0}, std::pair{-1, 0}, std::pair{0, 1}, std::pair{0, -1}})
        {
            const std::pair<int, int> next{cell.first + i, cell.second + j};
            if (seen.insert(next).second)
            {
                open.push_back({next, y});
            }
        }
    }
    return places;
}

/// Whether `at` is over the filled floor. A body keeps 0.3 m off a wall and the places are half a metre apart, so what is in the
/// room is nearer to one than kOff, and what is past a wall is not.
bool Over(const std::vector<Vec3>& places, const Vec3& at)
{
    constexpr float kOff = 0.85f; // UNITS: metres
    return std::any_of(places.begin(), places.end(), [&](const Vec3& p) { return std::hypot(p.x - at.x, p.z - at.z) < kOff; });
}

/// Whether the way from `from` to `eye` leaves the room over a sill: the sky over the eye, and on the last metre under the ceiling something solid
/// between the way and her waist.
bool Window(const town::Moments& m, const Vec3& from, const Vec3& eye, int state)
{
    if (Roofed(m, eye, state))
    {
        return false;
    }
    constexpr int kSteps = 100;
    for (int i = kSteps; i > 0; --i)
    {
        const float s = static_cast<float>(i) / kSteps;
        const Vec3 at{from.x + (eye.x - from.x) * s, from.y + (eye.y - from.y) * s, from.z + (eye.z - from.z) * s};
        if (!Roofed(m, at, state))
        {
            continue;
        }
        float y = 0.0f;
        for (int k = i; k > 0; --k)
        {
            const float t = static_cast<float>(k) / kSteps;
            const Vec3 back{from.x + (eye.x - from.x) * t, from.y + (eye.y - from.y) * t, from.z + (eye.z - from.z) * t};
            if (std::hypot(back.x - at.x, back.z - at.z) > 0.6f)
            {
                return false;
            }
            if (m.FloorAt(back.x, back.z, back.y, from.y - 0.8f, state, y))
            {
                return true;
            }
        }
    }
    return false;
}

void TestRooms(const town::Moments& m, int state)
{
    for (const Room& room : kRooms)
    {
        const std::vector<Vec3> places = Places(m, room, state);
        int views = 0;
        int through = 0;
        int openings = 0;
        int windows = 0;
        for (const Vec3& feet : places)
        {
            for (const float distance : {3.0f, 5.0f})
            {
                follow::Settings s;
                s.distance = distance;
                const Vec3 pivot{feet.x, feet.y + kPivot + follow::Lift(s, distance, follow::RestFovDeg(s)), feet.z};
                for (int k = 0; k < 16 * 3; ++k)
                {
                    const float yaw = 6.2831853f * static_cast<float>(k / 3) / 16.0f;
                    const float pitch = -0.5f + 0.35f * static_cast<float>(k % 3);
                    const Vec3 forward = follow::Forward(yaw, pitch);
                    const float clear = town::CameraClearDistance(m, pivot, forward, distance, state, state);
                    const Vec3 eye = town::Along(pivot, forward, -clear);
                    ++views;
                    if (Over(places, eye))
                    {
                        continue;
                    }
                    if (!Crosses(m, pivot, eye, state))
                    {
                        ++openings;
                        if (Window(m, pivot, eye, state) && ++windows % 100 == 1)
                        {
                            std::printf("    out by a window: feet %.2f %.2f %.2f, camera %.2f %.2f %.2f\n", static_cast<double>(feet.x), static_cast<double>(feet.y),
                                        static_cast<double>(feet.z), static_cast<double>(eye.x), static_cast<double>(eye.y), static_cast<double>(eye.z));
                        }
                    }
                    else if (++through <= 4)
                    {
                        std::printf("    through a wall: feet %.2f %.2f %.2f yaw %.2f pitch %.2f, camera %.2f %.2f %.2f\n", static_cast<double>(feet.x),
                                    static_cast<double>(feet.y), static_cast<double>(feet.z), static_cast<double>(yaw), static_cast<double>(pitch),
                                    static_cast<double>(eye.x), static_cast<double>(eye.y), static_cast<double>(eye.z));
                    }
                }
            }
        }
        std::printf("  %s, state %d: %zu places, %d views, %d through a wall, %d out by an opening, %d by a window\n", room.name, state, places.size(), views, through,
                    openings, windows);
        CHECK(places.size() >= 8);
        CHECK(through == 0);
        CHECK(windows * 1000 < views); // a rail thinner than a step of the camera's march is not felt
    }
}

/// The gallery round the lantern, a metre between the rail and the glass: the camera goes through the clear panes and keeps its distance, and the ring is
/// left out of the picture as it looks out from behind it.
void TestGallery(const town::Moments& m, int state)
{
    constexpr float kFeet = 58.4f;  // UNITS: metres: the floor of the gallery
    constexpr float kEnough = 2.0f; // UNITS: metres: she is seen to the knees
    follow::Settings s;
    s.distance = 3.0f;
    int views = 0;
    int close = 0;
    float least = s.distance;
    float sum = 0.0f;
    for (int i = 0; i < 36 * 48; ++i)
    {
        const float round = 6.2831853f * static_cast<float>(i / 48) / 36.0f;
        const float yaw = 6.2831853f * static_cast<float>(i % 48) / 48.0f;
        const Vec3 pivot{town::kLanternAt.x + 3.1f * std::sin(round), kFeet + kPivot + follow::Lift(s, s.distance, follow::RestFovDeg(s)),
                         town::kLanternAt.z + 3.1f * std::cos(round)};
        const float clear = town::CameraClearDistance(m, pivot, follow::Forward(yaw, -0.15f), s.distance, state, state);
        ++views;
        close += clear < kEnough;
        least = std::min(least, clear);
        sum += clear;
    }
    std::printf("  gallery, state %d: %d views, %d with less than %.1f m, the least %.2f m, the mean %.2f m\n", state, views, close, static_cast<double>(kEnough),
                static_cast<double>(least), static_cast<double>(sum) / views);
    CHECK(close == 0);
    const Vec3 her{town::kLanternAt.x + 3.1f, kFeet + kPivot, town::kLanternAt.z};
    CHECK(town::RingGone(her, {her.x - 3.0f, her.y, her.z}) == 1.0f);                          // from beside the lens the ring is left out
    CHECK(town::RingGone(her, {her.x + 1.0f, her.y, her.z}) == 0.0f);                          // from over the rail it stands
    CHECK(town::RingGone({her.x - 2.0f, her.y, her.z}, {her.x - 3.0f, her.y, her.z}) == 0.0f); // both in the lamp room
    const Vec3 within{her.x - 1.5f, her.y, her.z};
    CHECK(town::RingGone(within, {her.x + 0.3f, her.y, her.z}) == 1.0f);                       // she in the lamp room and the eye over the gallery: the side between them goes
    CHECK(town::RingGone(within, {town::kLanternAt.x + 0.5f * town::kPaneAcross + 0.01f, her.y, her.z}) == 1.0f); // ... as soon as the eye is at the glass
    CHECK(town::RingNear(within, {her.x + 0.3f, her.y, her.z}) < 1.9f);                        // ... and no more than that
    CHECK(town::RingNear(her, {her.x - 3.0f, her.y, her.z}) > 10.0f);
}

/// Every place of a room is in it, whatever hangs over that place, and the camera asks one room for all of them.
void TestInside(const town::TownData& data, const town::Moments& m, int state)
{
    CHECK(data.rooms.size() == 12);
    for (const town::Room& room : data.rooms)
    {
        const Vec3 middle{0.5f * (room.x0 + room.x1), room.floor, 0.5f * (room.z0 + room.z1)};
        int inside = 0;
        int other = 0;
        int past = 0; // filled out through a door: under the porch, on the gallery
        for (const Vec3& feet : Places(m, {room.name.c_str(), middle.x, middle.y, middle.z}, state))
        {
            const town::Room* at = data.RoomAt({feet.x, feet.y + kPivot, feet.z});
            const bool within = feet.x > room.x0 && feet.x < room.x1 && feet.z > room.z0 && feet.z < room.z1;
            inside += at == &room;
            other += at != nullptr && at != &room;
            past += at == nullptr;
            CHECK(at != nullptr || !within || room.round != 0);
        }
        std::printf("  the room %s, state %d: %d places in it, %d in another, %d past its door\n", room.name.c_str(), state, inside, other, past);
        CHECK(inside >= 4 && other == 0);
    }
}

/// Under the open sky nothing is a room, over the whole island; nor is an arch, a porch or a passage under a house.
void TestOutside(const town::TownData& data, const town::Moments& m, int state)
{
    constexpr float kFar = 60.0f; // UNITS: metres from the middle of the town
    int places = 0;
    int wrong = 0;
    int roofed = 0;
    for (float x = -kFar; x <= kFar; x += kCell)
    {
        for (float z = -kFar; z <= kFar; z += kCell)
        {
            float y = 0.0f;
            if (!m.FloorAt(x, z, 80.0f, 0.5f, state, y)) // the highest: nothing over it
            {
                continue;
            }
            const town::Room* at = data.RoomAt({x, y + kPivot, z});
            float under = 0.0f;
            if (m.FloorAt(x, z, y - 0.6f, 0.5f, state, under)) // a roof, where nobody walks, may lie lower than the ridge of its room
            {
                roofed += data.RoomAt({x, under + kPivot, z}) == nullptr;
                continue;
            }
            ++places;
            wrong += at != nullptr;
            if (at != nullptr && wrong <= 5)
            {
                std::printf("    taken for the room %s: %.2f %.2f %.2f\n", at->name.c_str(), static_cast<double>(x), static_cast<double>(y), static_cast<double>(z));
            }
        }
    }
    std::printf("  under the sky, state %d: %d places, %d taken for a room; under something and no room: %d\n", state, places, wrong, roofed);
    CHECK(places > 20000 && wrong == 0 && roofed > 100);
    CHECK(data.RoomAt({-37.5f, 24.6f + kPivot, 3.6f}) == nullptr);  // the porch of the church
    CHECK(data.RoomAt({-9.0f, 3.0f + kPivot, -15.4f}) == nullptr);  // the stair under the house on its arch
    CHECK(data.RoomAt({15.0f, 8.3f + kPivot, -5.0f}) == nullptr);   // before the hall of the market
    CHECK(data.RoomAt({-6.5f, 58.4f + kPivot, 14.0f}) == nullptr);  // the gallery of the lighthouse
    CHECK(data.RoomAt({0.0f, 16.0f + kPivot, 0.0f}) == nullptr);
}
} // namespace

int main()
{
    town::TownData t;
    std::string error;
    if (!t.Load(town::kPath, error))
    {
        std::printf("  cannot load %s: %s\n", town::kPath, error.c_str());
        return 1;
    }
    const town::TriMesh island = t.BuildMesh(town::TownData::kBase);
    const auto props = t.BuildProps();
    town::Moments moments(&island, props);
    town::Things things;
    things.Init(t);
    things.ApplyTo(moments);
    for (const int state : {dl::scene::kStateNoon, dl::scene::kStateStorm})
    {
        TestInside(t, moments, state);
        TestOutside(t, moments, state);
    }
    TestGallery(moments, dl::scene::kStateNoon);
    TestGallery(moments, dl::scene::kStateStorm);
    TestRooms(moments, dl::scene::kStateNoon);
    TestRooms(moments, dl::scene::kStateStorm);
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
