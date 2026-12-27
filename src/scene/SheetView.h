// SheetView.h - from where the view reads a sheet or a mark (docs/DESIGN.md 3.7): the eye that looks at the middle of its box.
// A sheet that lies flat is behind her back: the eye stands over it, a little toward her. A mark on a wall is partly behind her head: the
//          eye stands straight before the wall, on her side of it, and as far off as the whole mark needs. At a distance d the
//          picture is 2 d tan(half the lens) high, so a half height h fills the share kFill of it at d = h / (kFill tan(half the
//          lens)); the width asks the same with the lens times the aspect, and the farther of the two shows both.
// The words she says to it stand at the bottom (render/Hud.h), so the sheet has the part of the picture over them, kFree of its height, and
//          its middle in the middle of that part: the eye and what it looks at go down together (over a table: toward her), (1 - kFree) of
//          half the picture's height. Tilting the eye down would do the same and draw a plaque as a trapezium.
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
inline constexpr float kFree = 0.71f;       ///< the share of the picture's height over the words
inline constexpr float kFill = 0.80f;       ///< the share of that part, and of the width, that a sheet or a mark may fill
/// UNITS: metres: the least before a wall. WHY: a small mark is read by what is round it (the empty hook by the board and its other keys).
inline constexpr float kWallLeast = 0.65f;

/// Whether `box` is a sheet or a mark, and then the eye that reads it for a reader at `feet`, and the point it looks at.
inline bool SheetEye(const ThingBox& box, const Vec3& feet, float fovDeg, float aspect, Vec3& eye, Vec3& looksAt)
{
    const Vec3& at = box.centre;
    const Vec3 to{feet.x - at.x, 0.0f, feet.z - at.z};
    const float half = std::tan(0.5f * fovDeg * 0.017453292f);
    if (box.half.y <= kSheetThick)
    {
        const float away = (std::max)(0.01f, std::hypot(to.x, to.z));
        const float least = std::hypot(kSheetBack, kSheetUp);
        const float times = (std::max)(1.0f, (std::max)(box.half.x, box.half.z) / (kFill * kFree * half) / least); // a large sheet from farther off
        const float nearer = (1.0f - kFree) * times * least * half * least / kSheetUp; // over the slant at which the table is seen
        looksAt = {at.x + nearer * to.x / away, at.y, at.z + nearer * to.z / away};
        eye = {looksAt.x + times * kSheetBack * to.x / away, at.y + times * kSheetUp, looksAt.z + times * kSheetBack * to.z / away};
        return true;
    }
    const bool alongZ = box.half.z <= box.half.x; // the thin side of the two: the way off the wall
    if ((std::min)(box.half.x, box.half.z) > kSheetThick)
    {
        return false;
    }
    Vec3 off = alongZ ? Vec3{-std::sin(box.yaw), 0.0f, std::cos(box.yaw)} : Vec3{std::cos(box.yaw), 0.0f, std::sin(box.yaw)};
    const float side = off.x * to.x + off.z * to.z < 0.0f ? -1.0f : 1.0f;
    const float wide = (std::max)(box.half.x, box.half.z);
    const float d = (std::max)({kWallLeast, box.half.y / (kFill * kFree * half), wide / (kFill * half * aspect)});
    looksAt = {at.x, at.y - (1.0f - kFree) * d * half, at.z};
    eye = {at.x + side * d * off.x, looksAt.y, at.z + side * d * off.z};
    return true;
}

} // namespace dl::town
