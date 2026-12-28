// Picture.h - whether a point is in the picture, seen as from the camera of the last frame (docs/DESIGN.md 3.11). E and
// its prompt ask it: a person or a thing within reach but behind the camera is not offered.
// How:     the point is taken in the camera's own axes: `ahead` along where it looks, `side` to its right. The picture is
//          2 * ahead * tan(half the lens) wide at that depth, so the point is in it when |side| is at most half of that.
// Only left and right are asked. WHY: what is within reach stands about a metre from her, and a low handle or a head can
//          lie over or under the frame while the rest of the thing fills it.
// UNITS:   metres, radians, degrees where the name says so. Left-handed, +Y up, yaw 0 looks along +Z (scene/Camera.h).
// Threading: none (plain data).
#pragma once

#include "scene/Camera.h"

#include <cmath>

namespace dl::scene
{

struct Picture
{
    Vec3 eye{};
    float yaw = 0.0f;
    float pitch = 0.0f;
    float fovDeg = 0.0f; ///< the vertical lens; 0: no camera is known yet, and everything counts as seen
    float aspect = 1.0f; ///< width over height

    /// UNITS: metres a point may lie past the edge. WHY: a person is about 0.5 m wide, so half of them is still seen.
    static constexpr float kHalfWidth = 0.25f;

    bool Holds(const Vec3& at) const
    {
        if (fovDeg <= 0.0f)
        {
            return true;
        }
        const Vec3 to{at.x - eye.x, at.y - eye.y, at.z - eye.z};
        const float level = to.x * std::sin(yaw) + to.z * std::cos(yaw);
        const float ahead = level * std::cos(pitch) + to.y * std::sin(pitch);
        const float side = to.x * std::cos(yaw) - to.z * std::sin(yaw);
        const float half = ahead * std::tan(0.5f * fovDeg * 0.017453292f) * aspect;
        return ahead > 0.0f && std::fabs(side) <= half + kHalfWidth;
    }

    /// Where a point stands in the picture: `x` 0 .. 1 from its left, `y` 0 .. 1 from its top (outside that range: past an edge). False
    /// for a point behind the camera. The same three lengths as a projection matrix gives, without DirectX: along the view, to its
    /// right and above it; the last two over the first are the slope of the ray, and the lens says how much of it fills the picture.
    bool Project(const Vec3& at, float& x, float& y) const
    {
        const Vec3 to{at.x - eye.x, at.y - eye.y, at.z - eye.z};
        const float level = to.x * std::sin(yaw) + to.z * std::cos(yaw);
        const float ahead = level * std::cos(pitch) + to.y * std::sin(pitch);
        const float side = to.x * std::cos(yaw) - to.z * std::sin(yaw);
        const float above = to.y * std::cos(pitch) - level * std::sin(pitch);
        if (ahead <= 0.05f || fovDeg <= 0.0f)
        {
            return false;
        }
        const float half = std::tan(0.5f * fovDeg * 0.017453292f);
        x = 0.5f + 0.5f * side / (ahead * half * aspect);
        y = 0.5f - 0.5f * above / (ahead * half);
        return true;
    }

    /// UNITS: radians: how far a point lies to the left or the right of the middle of the picture. Of two things in reach, the
    /// one she looks at has the smaller one.
    float OffMiddle(const Vec3& at) const
    {
        return std::fabs(std::remainder(std::atan2(at.x - eye.x, at.z - eye.z) - yaw, 6.2831853f));
    }
};

} // namespace dl::scene
