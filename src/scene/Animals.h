// Animals.h - the cats and gulls of the town (docs/DESIGN.md 6.5): where each is in a moment and how it moves. data/animals.tsv, one row an
//             animal, read and checked here; render/AnimalBody.h turns a pose into the matrices of its body.
// Method:  a pose is a function of the animal's own seconds (Sitting, Standing, Circling, Flying), as a round is (scene/Rounds.h). An animal
//          holds a pose and changes it at once: Held gives a new value every few seconds and goes there fast. That is what tells a gull
//          from a machine; a head that swings evenly reads as a toy.
// Nagi:    a cat turns its head to her when she is near, and raises its tail when she is beside it; when she only stands there it looks elsewhere
//          for a while. A gull that sees her come draws itself up and turns away with one eye on her; when she comes closer it flies to its other
//          place, and comes back when she has gone. This is all that is kept from frame to frame (Animal).
// Rejected: flocks that steer round each other. Three gulls on circles of different size, height and pace never look alike from the quay.
// Plain C++, no Windows: tested without a window (tests/test_animals.cpp).
// UNITS: metres, seconds; yaw in degrees in the file, radians here, 0 along +z.
#pragma once

#include "scene/Camera.h"
#include "scene/Day.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <sstream>
#include <string>
#include <vector>

namespace dl::animals
{

inline constexpr float kNotices = 4.5f; ///< UNITS: metres: a cat looks at her from here. TUNE: 3 .. 6
inline constexpr float kBeside = 1.9f;  ///< UNITS: metres: a cat raises its tail to her, and hears her behind it. TUNE: 1.5 .. 2.5
inline constexpr float kHeeds = 9.0f;   ///< UNITS: seconds a cat looks at her at a stretch; then it looks elsewhere for kTires
inline constexpr float kTires = 4.0f;
inline constexpr float kWary = 5.5f;    ///< UNITS: metres: a gull has seen her. TUNE: 4 .. 7
inline constexpr float kFlees = 2.6f;   ///< UNITS: metres: a gull flies off. TUNE: 2 .. 4
inline constexpr float kFar = 8.0f;     ///< UNITS: metres: she is gone from a place
inline constexpr float kStays = 14.0f;  ///< UNITS: seconds a gull that was driven off stays away at least
inline constexpr float kCrouch = 0.36f; ///< UNITS: seconds in which it bends its legs and opens its wings before it leaves
inline constexpr float kBends = 0.04f;  ///< UNITS: metres it goes down for that
inline constexpr float kLeap = 0.3f;    ///< UNITS: seconds from its feet to its full pace: the first stroke of the wings lifts it
inline constexpr float kPace = 6.5f;    ///< UNITS: m/s from one place to the other

/// The parts that move, of a cat and of a gull; every file of data/animals has them all, in this order.
enum Joint
{
    Body, Head, Folded, Legs, LeftInner, LeftOuter, RightInner, RightOuter, Tail1, Tail2, Tail3, Tail4, JointCount
};
inline constexpr const char* kJointNames[JointCount] = {"body", "head", "folded", "legs", "left_inner", "left_outer", "right_inner", "right_outer", "tail1", "tail2", "tail3", "tail4"};

/// A turn from rest. UNITS: radians: pitch over the x axis (positive: down), yaw over y (positive: to +x), roll over z (positive: +x goes up).
struct Turn
{
    float pitch = 0.0f;
    float yaw = 0.0f;
    float roll = 0.0f;
};

struct Pose
{
    Vec3 feet{};
    float yaw = 0.0f;
    std::array<Turn, JointCount> turns{};
    float breath = 1.0f; ///< how wide the body is, times its rest
    bool spread = false; ///< a gull: the wings are out; else they are folded
    float open = 1.0f;   ///< the size of the wings that are out: 1 when they are open
    float crouch = 0.0f; ///< UNITS: metres the body of a gull is lower on its legs: the feet stay where they are
    float folded = 0.0f; ///< the size of the folded pair while the others are out: it draws in under the feathers of the body
};

enum class Does
{
    Sit,   ///< a cat
    Stand, ///< a gull, with a second place to fly to
    Circle ///< a gull in the air: feet is the middle, `to` the radius, the seconds of a turn (negative: the other way round) and the rise and fall
};

struct Spot
{
    std::string body;
    day::Moment moment = day::Moment::Noon;
    Does does = Does::Sit;
    Vec3 feet{};
    float yaw = 0.0f;
    Vec3 to{};
};

inline bool ParseNumbers(const std::string& cell, Vec3& out)
{
    std::istringstream in(cell);
    std::string rest;
    return in >> out.x >> out.y >> out.z && !(in >> rest);
}

/// The rows of data/animals.tsv. On a fault: false, `error` names the line, and `out` is empty.
inline bool Parse(const std::string& table, std::vector<Spot>& out, std::string& error)
{
    out.clear();
    const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
    {
        Spot s;
        bool good = cells.size() == 6 && !cells[0].empty() && ParseNumbers(cells[3], s.feet);
        if (good)
        {
            const bool cat = cells[0].rfind("cat", 0) == 0;
            s.body = cells[0];
            s.does = cells[2] == "sit" ? Does::Sit : cells[2] == "stand" ? Does::Stand : Does::Circle;
            good = (cells[2] == "sit" || cells[2] == "stand" || cells[2] == "circle") && cat == (s.does == Does::Sit) && (cat ? cells[5].empty() : ParseNumbers(cells[5], s.to));
            good = good && (cells[1] == "noon" || cells[1] == "evening" || cells[1] == "night") && (s.does != Does::Circle || (s.to.x > 1.0f && std::fabs(s.to.y) > 1.0f));
            s.moment = cells[1] == "noon" ? day::Moment::Noon : cells[1] == "evening" ? day::Moment::Evening : day::Moment::Night;
            std::istringstream yaw(cells[4]);
            good = good && static_cast<bool>(yaw >> s.yaw);
            s.yaw *= 3.14159265f / 180.0f;
        }
        if (!good)
        {
            return tsv::Fail(error, number, "an animal is a body, noon, evening or night, sit (a cat), stand or circle (a gull), x y z, a yaw, and of a gull three numbers more");
        }
        out.push_back(s);
        return true;
    });
    if (!ok)
    {
        out.clear();
    }
    return ok;
}

inline float Ease(float t)
{
    t = std::clamp(t, 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

/// -1 .. 1, always the same for the same two numbers.
inline float Chance(std::uint32_t seed, std::uint32_t n)
{
    std::uint32_t h = seed * 0x9E3779B1u ^ (n + 1u) * 0x85EBCA77u;
    h = (h ^ (h >> 15)) * 0xC2B2AE3Du;
    h = (h ^ (h >> 13)) * 0x27D4EB2Fu;
    return static_cast<float>((h ^ (h >> 16)) & 0xFFFFu) / 32767.5f - 1.0f;
}

/// A value -1 .. 1 that is held and changes about every `every` seconds, within `quick` seconds.
inline float Held(float t, float every, float quick, std::uint32_t seed)
{
    const float turn = std::floor(t / every);
    const std::uint32_t n = static_cast<std::uint32_t>(turn) + 1u;
    const float late = (0.3f + 0.3f * Chance(seed + 7u, n)) * (every - quick); // the change comes sooner or later in its span
    return std::lerp(Chance(seed, n - 1u), Chance(seed, n), Ease((t - turn * every - late) / quick));
}

/// A cat that sits: it breathes, looks here and there, and the end of the tail moves. `toHer` is the turn of the head to Nagi, taken by `heed` 0 .. 1;
/// `beside` 0 .. 1: she is next to it.
inline Pose Sitting(const Spot& s, float t, std::uint32_t seed, float toHer, float heed, float beside = 0.0f)
{
    Pose p;
    p.feet = s.feet;
    p.yaw = s.yaw;
    p.breath = 1.0f + 0.012f * std::sin(6.2831853f * t / 2.8f);
    p.turns[Head].yaw = std::lerp(0.75f * Held(t, 4.6f, 0.45f, seed), toHer, heed);
    p.turns[Head].pitch = std::lerp(0.05f + 0.14f * Held(t, 6.1f, 0.6f, seed + 1u), -0.22f - 0.16f * beside, heed); // up at her
    p.turns[Head].roll = 0.08f * Held(t, 7.3f, 0.5f, seed + 2u) * (1.0f - heed);
    p.turns[Body].roll = 0.012f * Held(t, 9.0f, 1.6f, seed + 3u);
    // the tail: a slow curl that runs out to its end, and now and then a flick of the last two parts
    constexpr float kFlickEvery = 5.3f;
    const float since = std::fmod(t, kFlickEvery);
    const float flick = since < 0.9f && Chance(seed + 5u, static_cast<std::uint32_t>(t / kFlickEvery)) > -0.3f ? std::sin(6.2831853f * since / 0.45f) * std::sin(3.14159265f * since / 0.9f) : 0.0f;
    for (int k = 0; k < 4; ++k)
    {
        p.turns[Tail1 + k].yaw = 0.03f * static_cast<float>(k + 1) * std::sin(6.2831853f * t / 4.2f - 0.8f * static_cast<float>(k)) + (k >= 2 ? 0.34f * flick : 0.0f);
    }
    // she is beside it: it leans to her, and the end of the tail comes up from the ground and beats, while the rest stays round its feet
    p.turns[Body].pitch = 0.07f * beside;
    constexpr float kBeat = 1.9f; // UNITS: seconds from one beat to the next: quick up, slow down
    const float into = std::fmod(t, kBeat);
    const float up = Ease(into / 0.35f) * (1.0f - Ease((into - 0.5f) / 1.1f));
    p.turns[Tail3].pitch = -0.12f * beside; // the end lies toward +z at rest: less than 0 is up
    p.turns[Tail4].pitch = -(0.30f + 0.55f * up) * beside;
    p.turns[Tail4].yaw += 0.35f * up * beside;
    return p;
}

/// A gull on its feet at `feet`: the head goes in jerks, the body turns seldom. `wary` 0 .. 1: it has seen Nagi, stands tall, turned by `off` from its
/// place, and one eye stays on her: the eyes of a gull are at the sides.
inline Pose Standing(const Vec3& feet, float yaw, float t, std::uint32_t seed, float wary = 0.0f, float off = 0.0f)
{
    Pose p;
    p.feet = feet;
    p.yaw = yaw + std::lerp(0.5f * Held(t, 11.0f, 0.5f, seed + 3u), off, wary);
    p.turns[Head].yaw = std::lerp(1.2f, 0.4f, wary) * Held(t, 1.7f, 0.12f, seed);
    p.turns[Head].pitch = std::lerp(0.05f + 0.2f * Held(t, 2.6f, 0.12f, seed + 1u), 0.20f + 0.20f * Held(t, 0.9f, 0.1f, seed + 1u), wary);
    p.turns[Head].roll = 0.25f * Held(t, 3.9f, 0.1f, seed + 2u);
    // the balance: the breast dips and comes up again before the body turns
    p.turns[Body].pitch = 0.03f * std::sin(6.2831853f * t / 3.1f) + 0.06f * Held(t, 5.0f, 0.4f, seed + 4u) - 0.12f * wary; // tall: the breast up, the head level over it
    return p;
}

/// The wings of a gull that beats them by `power` 0 .. 1, `beat` in radians; without power they are held a little raised. The hand comes after the arm.
inline void Wings(Pose& p, float beat, float power)
{
    const float inner = std::lerp(0.13f, 0.10f + 0.62f * std::sin(beat), power);
    const float outer = std::lerp(-0.20f, -0.16f + 0.52f * std::sin(beat - 1.15f), power);
    p.spread = true;
    p.turns[RightInner].roll = inner;
    p.turns[LeftInner].roll = -inner;
    p.turns[RightOuter].roll = outer;
    p.turns[LeftOuter].roll = -outer;
    p.feet.y -= 0.035f * std::sin(beat) * power; // the body goes against the wings
}

/// The wings half open, `open` 0 .. 1. Shut they lie along the body and are as long as the folded pair, so that one takes the place of the other
/// while that draws in: feathers slide over each other, which a wing of two stiff parts shows by its size. The arm goes first, the hand after it.
inline void Unfold(Pose& p, float open)
{
    const float arm = 1.0f - Ease(open / 0.8f);
    const float hand = 1.0f - Ease((open - 0.2f) / 0.8f);
    p.open = std::lerp(0.35f, 1.0f, Ease(open));
    p.folded = 1.0f - Ease((open - 0.25f) / 0.5f);
    p.turns[RightInner].yaw = 1.45f * arm;
    p.turns[LeftInner].yaw = -p.turns[RightInner].yaw;
    p.turns[RightOuter].yaw = 0.5f * hand;
    p.turns[LeftOuter].yaw = -p.turns[RightOuter].yaw;
    p.turns[RightInner].roll = std::lerp(p.turns[RightInner].roll, -0.35f, arm);
    p.turns[LeftInner].roll = -p.turns[RightInner].roll;
}

/// A gull stands with its tail down and flies level: `share` 0 .. 1 of the turn between them. The wings keep their own slope to the air, and the head
/// looks ahead.
inline void Level(Pose& p, float share)
{
    constexpr float kSlope = 0.32f; // UNITS: radians: how far the back leans when it stands (art/animals/gull.py)
    p.turns[Body].pitch += kSlope * share;
    p.turns[LeftInner].pitch -= kSlope * share;
    p.turns[RightInner].pitch -= kSlope * share;
    p.turns[Head].pitch -= kSlope * share;
}

inline Vec3 CircleAt(const Spot& s, float t)
{
    const float a = s.yaw + 6.2831853f * t / s.to.y;
    const float r = s.to.x * (1.0f + 0.16f * std::sin(2.0f * a + 0.7f) + 0.09f * std::sin(0.37f * a));
    return {s.feet.x + r * std::sin(a), s.feet.y + s.to.z * std::sin(1.7f * a + 1.0f), s.feet.z + r * std::cos(a)};
}

/// A gull in the air round the middle of its row: it glides, leaned into the turn, and beats its wings for a while every few seconds.
inline Pose Circling(const Spot& s, float t, std::uint32_t seed)
{
    constexpr float kStep = 0.2f;
    const Vec3 a = CircleAt(s, t - kStep);
    const Vec3 b = CircleAt(s, t);
    const Vec3 c = CircleAt(s, t + kStep);
    Pose p;
    p.feet = b;
    p.yaw = std::atan2(c.x - a.x, c.z - a.z);
    const float speed = std::hypot(c.x - a.x, c.z - a.z) / (2.0f * kStep);
    const float bend = std::remainder(std::atan2(c.x - b.x, c.z - b.z) - std::atan2(b.x - a.x, b.z - a.z), 6.2831853f) / kStep;
    p.turns[Body].roll = -std::clamp(std::atan(speed * bend / 9.81f), -0.9f, 0.9f); // to the right the right wing goes down
    p.turns[Body].pitch = -std::atan2(c.y - a.y, 2.0f * kStep * std::max(speed, 0.1f));
    p.turns[Head].yaw = 0.35f * Held(t, 2.9f, 0.25f, seed);
    p.turns[Head].pitch = 0.18f + 0.12f * Held(t, 3.7f, 0.3f, seed + 1u); // it looks for fish
    p.turns[Legs].pitch = 1.2f; // back under the tail
    const float since = std::fmod(t + 3.0f * (1.0f + Chance(seed, 3u)), 6.4f);
    Wings(p, 6.2831853f * 2.6f * t, Ease(since / 0.4f) * Ease((2.4f - since) / 0.5f));
    Level(p, 1.0f);
    return p;
}

/// UNITS: seconds from one place to the other.
inline float FlightSeconds(const Vec3& a, const Vec3& b)
{
    return 0.5f * kLeap + 1.2f + std::sqrt((b.x - a.x) * (b.x - a.x) + (b.y - a.y) * (b.y - a.y) + (b.z - a.z) * (b.z - a.z)) / kPace;
}

inline Vec3 FlightAt(const Vec3& a, const Vec3& b, float t)
{
    t = std::max(t, 0.0f);
    const float flown = t < kLeap ? 0.5f * t * t / kLeap : t - 0.5f * kLeap; // the pace grows evenly over the leap: no jerk at the feet
    const float u = std::clamp(flown / (FlightSeconds(a, b) - 0.5f * kLeap), 0.0f, 1.0f);
    const float along = Ease(0.15f * u + 0.85f * u * (2.0f - u) * 0.5f + 0.425f * u * u); // it gathers pace and loses it
    const float dx = b.x - a.x;
    const float dz = b.z - a.z;
    const float aside = 0.16f * std::sin(3.14159265f * along); // a bow to one side, so that it is not a line
    const float over = (0.9f + 0.10f * std::hypot(dx, dz)) * std::sin(3.14159265f * std::sqrt(along));
    return {a.x + dx * along + dz * aside, a.y + (b.y - a.y) * along + over, a.z + dz * along - dx * aside};
}

/// `t` seconds after it left a for b; it stood at `from` before, and will at `to`.
inline Pose Flying(const Vec3& a, const Vec3& b, float from, float to, float t)
{
    if (t < kCrouch)
    {
        const float bent = Ease(t / kCrouch);
        const float opens = t / kCrouch;
        Pose p;
        p.feet = {a.x, a.y - kBends * bent, a.z};
        p.yaw = from;
        p.crouch = kBends * bent;
        Wings(p, 1.3f, 0.8f * bent);
        Unfold(p, opens);
        p.turns[Body].pitch = -0.35f * bent;
        p.turns[Head].pitch = 0.35f * bent;
        return p;
    }
    t -= kCrouch;
    const float whole = FlightSeconds(a, b);
    const float ahead = std::max(t, kLeap); // where it goes: near the start there is no way to measure yet
    const Vec3 before = FlightAt(a, b, ahead - 0.08f);
    const Vec3 after = FlightAt(a, b, ahead + 0.08f);
    const float off = Ease(t / 0.35f);
    const float rise = kBends * (1.0f - Ease(t / 0.1f)); // out of the crouch
    const float down = Ease((t - whole + 0.7f) / 0.6f);
    Pose p;
    p.feet = FlightAt(a, b, t);
    p.feet.y -= rise;
    p.crouch = rise;
    const float way = std::atan2(after.x - before.x, after.z - before.z);
    const float start = std::remainder(from - way, 6.2831853f) * (1.0f - off);
    p.yaw = way + start + std::remainder(to - way, 6.2831853f) * Ease((t - whole + 0.5f) / 0.5f);
    p.turns[Body].pitch = -0.35f * (1.0f - Ease(t / 0.4f)) - 0.6f * down * (1.0f - Ease((t - whole + 0.15f) / 0.15f)); // it brakes with the whole body
    p.turns[Head].pitch = -p.turns[Body].pitch;
    p.turns[Legs].pitch = 1.2f * off * (1.0f - down); // back under the tail
    const float effort = std::max(1.0f - Ease((t - 1.4f) / 0.8f), down);
    Wings(p, 6.2831853f * 3.6f * t + 1.3f, (0.35f + 0.65f * effort) * (1.0f - Ease((t - whole + 0.25f) / 0.25f))); // still when the feet are down
    Level(p, Ease(t / 0.5f) * (1.0f - down));
    return p;
}

/// One animal and what is kept of it.
struct Animal
{
    Spot spot;
    std::uint32_t seed = 0;
    float seconds = 0.0f;
    float heed = 0.0f;    ///< a cat: 0 .. 1, how far it has turned to her
    float toHer = 0.0f;
    float beside = 0.0f;  ///< a cat: 0 .. 1, she is next to it
    float stays = 0.0f;   ///< a cat: UNITS: seconds she has been near
    float wary = 0.0f;    ///< a gull: 0 .. 1, it has seen her
    float aside = 0.0f;   ///< a gull: UNITS: radians it has turned from its yaw, her at its side
    bool away = false;    ///< a gull: at its second place, or on the way there
    float flown = -1.0f;  ///< UNITS: seconds since it took off; negative: it stands
    float stood = 1.0f;   ///< UNITS: seconds since it came down

    const Vec3& Place(bool second) const { return second ? spot.to : spot.feet; }

    void Update(float dt, const Vec3& her)
    {
        seconds += dt;
        if (spot.does == Does::Circle)
        {
            return;
        }
        const auto off = [&her](const Vec3& at) { return std::hypot(her.x - at.x, her.y - at.y, her.z - at.z); };
        if (spot.does == Does::Sit)
        {
            const float way = std::remainder(std::atan2(her.x - spot.feet.x, her.z - spot.feet.z) - spot.yaw, 6.2831853f);
            const float gap = off(spot.feet);
            const bool here = gap < kNotices && (std::fabs(way) < 1.9f || gap < kBeside);
            stays = here ? stays + dt : 0.0f;
            const bool sees = here && std::fmod(stays, kHeeds + kTires) < kHeeds;
            const float follow = 1.0f - std::exp(-6.0f * dt);
            toHer += (std::clamp(way, -1.15f, 1.15f) - toHer) * follow;
            heed += ((sees ? 1.0f : 0.0f) - heed) * follow;
            beside = std::clamp(beside + (gap < kBeside ? dt : -dt) / 1.6f, 0.0f, 1.0f);
            return;
        }
        if (flown >= 0.0f)
        {
            flown += dt;
            if (flown >= kCrouch + FlightSeconds(Place(!away), Place(away)))
            {
                flown = -1.0f;
                stood = 0.0f;
            }
            return;
        }
        stood += dt;
        const Vec3& at = Place(away);
        const float way = std::remainder(std::atan2(her.x - at.x, her.z - at.z) - spot.yaw, 6.2831853f);
        const bool seen = off(at) < kWary;
        if (seen)
        {
            const float turned = std::remainder(way - aside, 6.2831853f); // she stays at the side she is on, a little behind it: it is ready to go
            const float wanted = aside + std::remainder(way - std::copysign(1.9f, turned) - aside, 6.2831853f);
            aside = wary < 0.02f ? wanted : aside + (wanted - aside) * (1.0f - std::exp(-5.0f * dt));
        }
        wary += ((seen ? 1.0f : 0.0f) - wary) * (1.0f - std::exp(-(seen ? 7.0f : 1.2f) * dt));
        const bool driven = off(Place(away)) < kFlees && off(Place(!away)) > kFlees;
        const bool home = away && stood > kStays && off(spot.feet) > kFar;
        if (driven || home)
        {
            away = !away;
            flown = 0.0f;
        }
    }

    Pose Now() const
    {
        if (spot.does == Does::Sit)
        {
            return Sitting(spot, seconds, seed, toHer, heed, Ease(beside));
        }
        if (spot.does == Does::Circle)
        {
            return Circling(spot, seconds, seed);
        }
        Pose stands = Standing(Place(away), spot.yaw, seconds, seed, wary, aside);
        if (flown < 0.0f)
        {
            if (stood < kCrouch) // the wings go back to the body, which finds its stance
            {
                for (const int part : {Body, Head})
                {
                    stands.turns[static_cast<std::size_t>(part)].pitch *= Ease(stood / kCrouch);
                    stands.turns[static_cast<std::size_t>(part)].yaw *= Ease(stood / kCrouch);
                }
                Wings(stands, 0.0f, 0.0f);
                Unfold(stands, 1.0f - stood / kCrouch);
            }
            return stands;
        }
        Pose flies = Flying(Place(!away), Place(away), stands.yaw, stands.yaw, flown);
        if (flown < kCrouch) // out of the pose it stood in
        {
            const float left = 1.0f - Ease(flown / kCrouch);
            flies.turns[Body].pitch += stands.turns[Body].pitch * left;
            flies.turns[Head].pitch += stands.turns[Head].pitch * left;
            flies.turns[Head].yaw = stands.turns[Head].yaw * left;
        }
        return flies;
    }
};

/// All of them.
class Animals
{
public:
    bool Load(const char* path, std::string& error)
    {
        std::string table;
        std::vector<Spot> spots;
        m_all.clear();
        if (!tsv::ReadFile(path, table, error) || !Parse(table, spots, error))
        {
            return false;
        }
        for (const Spot& s : spots)
        {
            Animal a;
            a.spot = s;
            a.seed = 101u * static_cast<std::uint32_t>(m_all.size() + 1);
            a.seconds = 13.7f * static_cast<float>(m_all.size()); // no two begin together
            m_all.push_back(a);
        }
        return true;
    }
    void Update(float dt, const Vec3& her)
    {
        for (Animal& a : m_all)
        {
            a.Update(dt, her);
        }
    }
    const std::vector<Animal>& All() const { return m_all; }

private:
    std::vector<Animal> m_all;
};

} // namespace dl::animals
