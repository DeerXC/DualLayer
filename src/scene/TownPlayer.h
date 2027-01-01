// TownPlayer.h - the camera of the walking player kept out of the walls of the town: how far behind its pivot it can
// stand (docs/DESIGN.md 3.7; the follow camera itself is scene/FollowCamera.h).
// Plain maths, no Windows, no Direct3D: tested without a window (tests/test_town_player.cpp).
// UNITS: metres. Space: left-handed, +Y up.
#pragma once

#include "scene/Lamps.h" // InPanes
#include "scene/Player.h"
#include "scene/Town.h"
#include <algorithm>
#include <cmath>

namespace dl::town
{
inline Vec3 Along(const Vec3& point, const Vec3& direction, float distance)
{
    return {point.x + direction.x * distance, point.y + direction.y * distance, point.z + direction.z * distance};
}

// March a camera sphere towards the desired eye. The step is smaller than its radius,
// so even a thin wall cannot be skipped. During a ripple the walls of both prop states are on the screen, and either may
// block it: `state` the one that is solid, `other` the one that is left (the same when no ripple runs).
// A post is no wall: the sphere goes on behind what is narrow and short, and the picture sees through it
// (shaders/seethrough.hlsli). The camera never stands in it: a way that ends inside goes back to the free place before it.
// Under a ceiling nothing is a post: the pier between two windows is as narrow as one, and past it the camera would stand
// outside the room. By a window the sphere does not leave it either: where the ceiling ends just behind a sill, it goes back to the
// sill. By a door or an arch, which have none, it does.
// The clear glass of the lighthouse's lantern is no wall for it (InPanes): on the gallery there is a metre between the rail and the panes.
// WHY the width is measured where it is met: a solid is a shell, and the middle of a thick one reads free.
inline float CameraClearDistance(const Moments& moments, const Vec3& pivot, const Vec3& forward, float reach, int state,
                                 int other)
{
    constexpr float radius = 0.20f;
    constexpr float step = 0.09f;
    constexpr float skin = 0.02f;
    constexpr float aside = 0.05f; // the step to each side in which the width of what is met is felt
    constexpr float wide = 0.86f;  // the most a post takes from the way of the sphere: 0.35 m, the sphere's 0.4 and two steps
    constexpr float deep = 1.0f;   // and the most along the way: a wall met end-on is narrow and long
    constexpr float ceiling = 14.0f; // over her head up to here: she is in a room (the nave is the highest)
    constexpr float waist = 0.9f;  // a sill is higher than this under the pivot
    constexpr float eave = 0.9f;   // and the ceiling ends at most this far behind it
    constexpr float close = 0.5f;  // what is nearer to the figure than this blocks, post or not: it is not seen through
    const auto blocked = [&](const Vec3& at)
    {
        if (InPanes(at, radius))
        {
            return false;
        }
        Vec3 p = at;
        if (moments.PushOut(p, radius, state) > 0.001f)
        {
            return true;
        }
        p = at;
        return other != state && moments.PushOut(p, radius, other) > 0.001f;
    };
    const float level = std::sqrt(forward.x * forward.x + forward.z * forward.z);
    const Vec3 side = level > 1.0e-4f ? Vec3{forward.z / level, 0.0f, -forward.x / level} : Vec3{1.0f, 0.0f, 0.0f};
    const auto between = [&](const Vec3& at, float top, float bottom)
    {
        float y = 0.0f;
        return moments.FloorAt(at.x, at.z, top, bottom, state, y);
    };
    const auto post = [&](const Vec3& at)
    {
        float across = 0.0f; // from the first free place on one side to the first on the other
        for (const float way : {1.0f, -1.0f})
        {
            float to = aside;
            while (across + to <= wide && blocked(Along(at, side, way * to)))
            {
                to += aside;
            }
            across += to;
        }
        return across <= wide;
    };
    const bool indoors = between(pivot, pivot.y + ceiling, pivot.y);
    float sill = -1.0f; // the free place before the last sill passed; under 0: none yet
    bool on = false;    // over a sill now
    float left = 0.0f;  // where it ended
    const int count = static_cast<int>(std::ceil(reach / step));
    float stop = -1.0f; // the free place before the post the sphere is in; under 0: it is in none
    for (int i = 0; i <= count; ++i)
    {
        const float d = (std::min)(reach, step * static_cast<float>(i));
        const Vec3 at = Along(pivot, forward, -d);
        if (!blocked(at))
        {
            if (indoors)
            {
                const bool roof = between(at, at.y + ceiling, at.y);
                const bool over = roof && at.y > pivot.y - waist && between(at, at.y, pivot.y - waist);
                sill = over && !on ? (std::max)(0.0f, d - radius) : sill;
                left = over ? d : left;
                on = over;
                if (sill >= 0.0f && d - left < eave && !roof)
                {
                    return sill;
                }
            }
            stop = -1.0f;
            continue;
        }
        stop = stop < 0.0f ? (std::max)(0.0f, d - step - skin) : stop;
        if (d < close || d - stop > deep || indoors || !post(at))
        {
            return stop;
        }
    }
    return stop < 0.0f ? reach : stop;
}

/// How far the camera has to look further down than `pitch` to find `least` metres of free way behind the pivot, up to `most` radians: 0
/// when it has them already. Where no pitch has them it is the one with the longest way.
inline float RiseFor(const Moments& moments, const Vec3& pivot, float yaw, float pitch, float least, float most, int state, int other)
{
    constexpr int kSteps = 6;
    float best = 0.0f;
    float longest = -1.0f;
    for (int i = 0; i <= kSteps; ++i)
    {
        const float rise = most * static_cast<float>(i) / static_cast<float>(kSteps);
        const float down = pitch - rise;
        const Vec3 forward{std::sin(yaw) * std::cos(down), std::sin(down), std::cos(yaw) * std::cos(down)};
        const float clear = CameraClearDistance(moments, pivot, forward, least, state, other);
        if (clear > longest + 0.05f)
        {
            longest = clear;
            best = rise;
        }
        if (clear >= least)
        {
            break;
        }
    }
    return best;
}

} // namespace dl::town
