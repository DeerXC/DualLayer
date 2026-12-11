// FollowCamera.h - the follow camera's framing: where the orbit centre is, how far it swings up and how wide the lens
// opens when a wall pulls it in (docs/DESIGN.md 3.7 "Camera rules"). Plain maths, no DirectX, so it is tested without a
// window (tests/test_camera.cpp) and the first frame's test uses the same numbers (tests/test_firstminute.cpp).
// Space:  left-handed, +Y up; yaw = 0 looks along +Z, a positive pitch looks up (scene/Camera.h).
// UNITS:  metres, radians, degrees where the name says so.
// Framing: the head sits a little below the centre of the frame because the orbit centre is lifted over it, by the
//         height that puts the head `headBelow` of the frame under the centre at the camera's distance. A projection
//         with its centre shifted (a lens shift) would do the same, but the one projection of the program is read by
//         every pass (render/Projection.h), and several rebuild their rays from a centred lens.
// Pulled in: how far in the wall pulls the camera along the player's own view (0 none, 1 to the pivot) swings the
//         boom up by up to `pulledRise` and widens the lens toward `pulledFovDeg`, so that from close the camera looks
//         down on the whole figure instead of cutting it at the hips.
// Threading: none (plain functions).
#pragma once

#include "scene/Camera.h"

#include <algorithm>
#include <cmath>

namespace dl::follow
{

/// The numbers of [camera] in config/default.ini; the defaults here are the same, for the tests.
struct Settings
{
    float distance = 4.0f;      ///< UNITS: metres behind the pivot, when nothing is in the way. [camera] orbit_distance
    float fovDeg = 55.0f;       ///< UNITS: degrees, vertical. [camera] fov_deg
    float pivotDrop = 0.20f;    ///< UNITS: metres the pivot is under the body's eye (about the middle of the head)
    float headBelow = 0.06f;    ///< part of the frame's height the head is under the centre (0.06: at 56 % from the top)
    float pulledFovDeg = 70.0f; ///< UNITS: degrees, the lens when the wall has pulled the camera all the way in
    float pulledRise = 0.55f;   ///< UNITS: radians the boom swings up when pulled all the way in
    float pullEase = 6.0f;      ///< UNITS: 1 / seconds, how fast the swing follows the wall (about 0.3 s to most of it)
    float pitchMin = -0.90f;    ///< UNITS: radians, the lowest the player can look
    float pitchMax = 0.38f;     ///< UNITS: radians, the highest the player can look
};

/// Where a camera of this yaw and pitch looks, unit length (the same as Camera::Forward).
inline Vec3 Forward(float yaw, float pitch)
{
    const float cp = std::cos(pitch);
    return {std::sin(yaw) * cp, std::sin(pitch), std::cos(yaw) * cp};
}

/// How much the wall has pulled the camera in: 0 when the whole distance is clear, 1 when nothing is.
inline float Pull(const Settings& s, float clear)
{
    return s.distance > 0.0f ? std::clamp(1.0f - clear / s.distance, 0.0f, 1.0f) : 0.0f;
}

/// The lens for a pull: from fovDeg at 0 to pulledFovDeg at 1.
inline float FovDeg(const Settings& s, float pull)
{
    return s.fovDeg + (s.pulledFovDeg - s.fovDeg) * pull;
}

/// The camera's pitch for the player's pitch and a pull: the boom swings up, so the camera looks further down.
inline float ViewPitch(const Settings& s, float playerPitch, float pull)
{
    return std::max(s.pitchMin, playerPitch - s.pulledRise * pull);
}

/// How far the orbit centre is lifted over the pivot so that the pivot sits headBelow of the frame under the centre, for
/// a camera `boom` metres away with a vertical lens of fovDeg. The picture is 2 * boom * tan(fov / 2) high at the
/// pivot's distance; lifting the camera by a part of that moves the pivot down by the same part of the frame.
inline float Lift(const Settings& s, float boom, float fovDeg)
{
    const float halfFov = 0.5f * fovDeg * 0.017453292f;
    return s.headBelow * 2.0f * boom * std::tan(halfFov);
}

} // namespace dl::follow
