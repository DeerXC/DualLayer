// InSight.h - whether a thing that a scene shows can be seen from where she stands (docs/DESIGN.md 3.7): near enough to be made out, and
// nothing solid on the line to it.
// Line:   the camera turns round her, so once it looks at the target the target lies behind her head in the picture, on the line from her eye.
//         One line serves for both; the camera itself is held off the walls by the follow camera.
// Cost:   a ball pushed along the line, at most one test for each 0.2 m; the distance is asked first and leaves most targets out.
// UNITS:  metres.
// Plain maths, no Windows: tested without a window, on the real map (tests/test_seen.cpp).
#pragma once

#include "scene/Camera.h"
#include "scene/Moments.h"

#include <algorithm>
#include <cmath>

namespace dl::view
{

inline constexpr float kFarther = 2.0f; ///< times the distance it was framed from: from farther away it is too small to be made out. TUNE: 1.5 .. 3

/// `eye`: hers; `away`: the distance `at` was framed from; `state`: the props of the moment; `spares`: metres before
/// the target that are not asked, as it lies in a wall or on what is shown.
inline constexpr float kNearest = 5.0f; ///< UNITS: metres: what was framed from nearer counts as framed from here. WHY: four people framed from 2.8 m were in the picture at 8 m
                                       ///< and she passed them without a word. TUNE: 4 .. 6

inline bool InSight(const town::Moments& moments, const Vec3& eye, const Vec3& at, float away, int state, float spares = 2.5f)
{
    constexpr float kStep = 0.2f;
    constexpr float kSlim = 0.12f;  // round the line
    const Vec3 way{at.x - eye.x, at.y - eye.y, at.z - eye.z};
    const float length = std::sqrt(way.x * way.x + way.y * way.y + way.z * way.z);
    if (length > kFarther * std::max(away, kNearest))
    {
        return false;
    }
    for (float d = 0.3f; d < length - spares; d += kStep)
    {
        Vec3 ball{eye.x + way.x * d / length, eye.y + way.y * d / length, eye.z + way.z * d / length};
        if (moments.PushOut(ball, kSlim, state) > 0.0f)
        {
            return false;
        }
    }
    return true;
}

} // namespace dl::view
