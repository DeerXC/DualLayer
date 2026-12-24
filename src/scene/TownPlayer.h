// TownPlayer.h - the camera of the walking player kept out of the walls of the town: how far behind its pivot it can
// stand (docs/DESIGN.md 3.7; the follow camera itself is scene/FollowCamera.h).
// Plain maths, no Windows, no Direct3D: tested without a window (tests/test_town_player.cpp).
// UNITS: metres. Space: left-handed, +Y up.
#pragma once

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
inline float CameraClearDistance(const Moments& moments, const Vec3& pivot, const Vec3& forward, float reach, int state,
                                 int other)
{
    constexpr float radius = 0.20f;
    constexpr float step = 0.09f;
    constexpr float skin = 0.02f;
    const auto blocked = [&](float distance, int in)
    {
        Vec3 p = Along(pivot, forward, -distance);
        return moments.PushOut(p, radius, in) > 0.001f;
    };
    const int count = static_cast<int>(std::ceil(reach / step));
    for (int i = 0; i <= count; ++i)
    {
        const float d = (std::min)(reach, step * static_cast<float>(i));
        if (blocked(d, state) || (other != state && blocked(d, other)))
        {
            return (std::max)(0.0f, d - step - skin);
        }
    }
    return reach;
}

} // namespace dl::town
