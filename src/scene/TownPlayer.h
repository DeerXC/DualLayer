#pragma once

#include "scene/Avatar.h"
#include "scene/Flame.h"
#include "scene/LanternModel.h"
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
// so even a thin wall cannot be skipped. During a ripple, either visible world may block it.
inline float CameraClearDistance(const Moments& moments, const Vec3& pivot, const Vec3& forward, float reach, int layer,
                                 bool both)
{
    constexpr float radius = 0.20f;
    constexpr float step = 0.09f;
    constexpr float skin = 0.02f;
    const auto blocked = [&](float distance, int world)
    {
        Vec3 p = Along(pivot, forward, -distance);
        return moments.PushOut(p, radius, world) > 0.001f;
    };
    const int count = static_cast<int>(std::ceil(reach / step));
    for (int i = 0; i <= count; ++i)
    {
        const float d = (std::min)(reach, step * static_cast<float>(i));
        if (blocked(d, layer) || (both && blocked(d, 1 - layer)))
        {
            return (std::max)(0.0f, d - step - skin);
        }
    }
    return reach;
}

inline bool MantleBodyFits(const Player& player, const Moments& moments, const Vec3& feet, int layer)
{
    const Vec3 origin = player.Feet();
    for (int i = 0; i < 3; ++i)
    {
        const Vec3 ball = player.Ball(i);
        Vec3 probe{feet.x, feet.y + (ball.y - origin.y), feet.z};
        if (moments.PushOut(probe, player.GetSettings().radius - 0.015f, layer) > 0.004f)
        {
            return false;
        }
    }
    return true;
}

// Only a deliberate forward jump may climb. Check a low face, a supported top,
// then the whole lift-and-cross path, without moving the collision body until accepted. Then the body is pulled up
// along that path (Player::StartMantle): true means that the pull-up has begun, not that it is over.
inline bool TryTownMantle(Player& player, const Moments& moments, const TownData& town, int layer, float maxRise)
{
    const Vec3 from = player.Feet();
    const Vec3 wish = player.WishDirection();
    if (!player.Jumping() || player.VerticalSpeed() < -0.3f || maxRise <= 0.0f ||
        wish.x * wish.x + wish.z * wish.z < 0.5f)
    {
        return false;
    }
    const float r = player.GetSettings().radius;
    const float reach = r * 2.0f + 0.15f;
    Vec3 top = Along(from, wish, reach);
    const float upper = (std::min)(player.TakeoffHeight() + maxRise, from.y + 0.48f);
    const float lower = (std::max)(player.TakeoffHeight() + 0.35f, from.y + 0.06f);
    if (upper < lower || !moments.FloorAt(top.x, top.z, upper, lower, layer, top.y))
    {
        return false;
    }
    Vec3 face = Along(from, wish, r + 0.08f);
    face.y = top.y - 0.18f;
    if (moments.PushOut(face, 0.13f, layer) < 0.005f)
    {
        return false;
    }
    const Vec3 side{wish.z, 0.0f, -wish.x};
    for (const Vec3& direction : {wish, Vec3{-wish.x, 0.0f, -wish.z}, side, Vec3{-side.x, 0.0f, -side.z}})
    {
        const Vec3 p = Along(top, direction, r * 0.60f);
        float support = 0.0f;
        if (!moments.FloorAt(p.x, p.z, top.y + 0.08f, top.y - 0.10f, layer, support))
        {
            return false;
        }
    }
    top.y += 0.025f;
    if (town.Submerged(top, layer, moments.GetCircle()))
    {
        return false;
    }
    constexpr int samples = 12;
    for (int i = 0; i <= samples; ++i)
    {
        const float t = static_cast<float>(i) / static_cast<float>(samples);
        const Vec3 up{from.x, from.y + (top.y - from.y) * t, from.z};
        Vec3 across = Along(from, wish, reach * t);
        across.y = top.y;
        if (!MantleBodyFits(player, moments, up, layer) || !MantleBodyFits(player, moments, across, layer))
        {
            return false;
        }
    }
    player.StartMantle(top); // a pull-up of a third of a second; the path above is the one that it follows
    return true;
}

// The traveller that is drawn (the figure, its poses and its cape) is scene/Avatar.h.

} // namespace dl::town
