// SheetView.h - from where the view reads a sheet or a mark (docs/DESIGN.md 3.7): the eye that looks at the middle of its box.
// A sheet that lies flat is behind her back: the eye stands over it, a little toward her. A mark on a wall is partly behind her head: the
//          eye stands straight before the wall, on her side of it, and as far off as the whole mark needs. At a distance d the
//          picture is 2 d tan(half the lens) high, so a half height h fills the share kFill of it at d = h / (kFill tan(half the
//          lens)); the width asks the same with the lens times the aspect, and the farther of the two shows both.
// UNITS:   metres, radians, degrees where the name says so.
// Threading: none (a plain function).
#pragma once

#include "scene/TownTypes.h"

#include <algorithm>
#include <cmath>

namespace dl::town
{

inline constexpr float kSheetThick = 0.02f; ///< UNITS: metres: half of a box that is a sheet or a mark, across its thin side
inline constexpr float kSheetBack = 0.25f;  ///< UNITS: metres: over a flat sheet the eye stands this far toward her
inline constexpr float kSheetUp = 0.55f;    ///< ... and this high above it
inline constexpr float kFill = 0.75f;       ///< the share of the picture a mark on a wall may fill
/// UNITS: metres: the least before a wall. WHY: a small mark is read by what is round it (the empty hook by the board and its other keys).
inline constexpr float kWallLeast = 0.65f;

/// Whether `box` is a sheet or a mark, and then the eye that reads it for a reader at `feet`.
inline bool SheetEye(const ThingBox& box, const Vec3& feet, float fovDeg, float aspect, Vec3& eye)
{
    const Vec3& at = box.centre;
    const Vec3 to{feet.x - at.x, 0.0f, feet.z - at.z};
    if (box.half.y <= kSheetThick)
    {
        const float away = (std::max)(0.01f, std::hypot(to.x, to.z));
        eye = {at.x + kSheetBack * to.x / away, at.y + kSheetUp, at.z + kSheetBack * to.z / away};
        return true;
    }
    const bool alongZ = box.half.z <= box.half.x; // the thin side of the two: the way off the wall
    if ((std::min)(box.half.x, box.half.z) > kSheetThick)
    {
        return false;
    }
    Vec3 off = alongZ ? Vec3{-std::sin(box.yaw), 0.0f, std::cos(box.yaw)} : Vec3{std::cos(box.yaw), 0.0f, std::sin(box.yaw)};
    const float side = off.x * to.x + off.z * to.z < 0.0f ? -1.0f : 1.0f;
    const float half = std::tan(0.5f * fovDeg * 0.017453292f);
    const float wide = (std::max)(box.half.x, box.half.z);
    const float d = (std::max)({kWallLeast, box.half.y / (kFill * half), wide / (kFill * half * aspect)});
    eye = {at.x + side * d * off.x, at.y, at.z + side * d * off.z};
    return true;
}

} // namespace dl::town
