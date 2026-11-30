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

// The traveller that is drawn (the figure, its poses and its cape) is scene/Avatar.h.

} // namespace dl::town
