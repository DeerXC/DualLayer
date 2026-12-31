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
// Looking up: the camera goes round her only as far down as kOrbitUp (OrbitPitch); past it the eye stays and the view alone
//         tilts up, so the ground never stops it and she sinks out of the picture as the sky fills it.
// Distance: the player sets how far behind the camera rests, with the wheel (Zoom), between nearDistance and
//         farDistance. Closer than fullDistance the lens and the framing follow the distance on one straight line
//         (Reach): near, the lens is narrower (nearFovDeg), so she is larger without a wide lens stretching her legs,
//         and the head sits higher (nearHeadBelow), so the frame shows her body below the head instead of the sky
//         above it. From fullDistance out they are the far view's, fovDeg and headBelow: the start distance keeps the
//         lens the first frame was framed for (the lighthouse just under its top edge). The wall pulls in from the
//         distance chosen, so Pull, the swing and the widening work the same at every distance.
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
    float distance = 3.0f;      ///< UNITS: metres behind the pivot when nothing is in the way: the player's, set by Zoom.
                                ///< [camera] view_distance is the one a run starts with
    float nearDistance = 1.5f;  ///< UNITS: metres, the closest the wheel brings the camera. [camera] near_distance
    float farDistance = 5.0f;   ///< UNITS: metres, the farthest the wheel takes it. [camera] far_distance
    float fullDistance = 3.0f;  ///< UNITS: metres from which out the lens and the framing are the far ones (fovDeg,
                                ///< headBelow). [camera] full_distance
    float nearFovDeg = 45.0f;   ///< UNITS: degrees, vertical, the lens at nearDistance. [camera] near_fov_deg
    float fovDeg = 55.0f;       ///< UNITS: degrees, vertical, the lens from fullDistance out. [camera] fov_deg
    float wheelStep = 0.25f;    ///< UNITS: metres one notch of the wheel moves the camera. [camera] wheel_step
    float zoomEase = 12.0f;     ///< UNITS: 1 / seconds, how fast the camera follows the wheel (most of it in 0.2 s)
    float pivotDrop = 0.20f;    ///< UNITS: metres the pivot is under the body's eye (about the middle of the head)
    float headBelow = 0.06f;    ///< part of the frame's height the head is under the centre from fullDistance out (56 %
                                ///< from the top). [camera] head_below
    float nearHeadBelow = -0.12f; ///< the same at nearDistance (-0.12: over the centre, 38 % from the top). [camera]
                                  ///< near_head_below
    float pulledFovDeg = 70.0f; ///< UNITS: degrees, the lens when the wall has pulled the camera all the way in
    float pulledRise = 0.55f;   ///< UNITS: radians the boom swings up when pulled all the way in
    float pullEase = 6.0f;      ///< UNITS: 1 / seconds, how fast the swing follows the wall (about 0.3 s to most of it)
    float pitchMin = -0.90f;    ///< UNITS: radians, the lowest the player can look
    float pitchMax = 1.40f;     ///< UNITS: radians, the highest the player can look (80 degrees); the camera itself goes
                                ///< no lower than kOrbitUp takes it
};

/// UNITS: metres: the least room between the wheel's near and far ends. WHY: with far == near the wheel moves nothing,
/// and the settings menu's bar of the distance (scene/Menu.h) would have no length to show a place on.
constexpr float kMinSpan = 0.5f;
constexpr float kFarthest = 8.0f; ///< UNITS: metres, the farthest a far end may be

/// The far end of the wheel for a near end `nearDistance` and a far end asked for: at least kMinSpan past the near
/// end and at most kFarthest; one that is not a number is the default's 5 m (or kMinSpan past the near end). The
/// config's reader (app/TownRules.cpp) and the menu's bar use it, so the two keep the same ends.
inline float FarEnd(float nearDistance, float asked)
{
    const float lo = nearDistance + kMinSpan;
    const float hi = (std::max)(kFarthest, lo);
    return std::isfinite(asked) ? std::clamp(asked, lo, hi) : std::clamp(Settings{}.farDistance, lo, hi);
}

/// Where a camera of this yaw and pitch looks, unit length (the same as Camera::Forward).
inline Vec3 Forward(float yaw, float pitch)
{
    const float cp = std::cos(pitch);
    return {std::sin(yaw) * cp, std::sin(pitch), std::cos(yaw) * cp};
}

constexpr float kOrbitUp = 0.38f; ///< UNITS: radians: the lowest the eye goes round her, at 3 m about 0.4 m over the ground. TUNE: 0.3 .. 0.4
constexpr float kLookUp = 1.0f;   ///< UNITS: radians past kOrbitUp over which LooksUp grows to 1. TUNE: 0.6 .. 1

/// The pitch that places the eye for the player's pitch: the same down to kOrbitUp, and that one for all that is higher.
inline float OrbitPitch(float playerPitch)
{
    return std::min(playerPitch, kOrbitUp);
}

/// How far the player looks past her at what is overhead: 0 while the eye still goes round her, 1 at kLookUp past that. The
/// swing of a wall and the cut into one frame her, and both fade by it.
inline float LooksUp(float playerPitch)
{
    return std::clamp((playerPitch - kOrbitUp) / kLookUp, 0.0f, 1.0f);
}

/// How much the wall has pulled the camera in: 0 when the whole distance is clear, 1 when nothing is.
inline float Pull(const Settings& s, float clear)
{
    return s.distance > 0.0f ? std::clamp(1.0f - clear / s.distance, 0.0f, 1.0f) : 0.0f;
}

/// The distance after `notches` of the wheel from `distance` (a notch forward, positive, brings the camera closer), held
/// between nearDistance and farDistance.
inline float Zoom(const Settings& s, float distance, float notches)
{
    return std::clamp(distance - notches * s.wheelStep, s.nearDistance, s.farDistance);
}

/// `x` held to lo .. hi; a value that is not a number is `fallback` (std::clamp passes NaN through).
inline float HeldTo(float x, float lo, float hi, float fallback)
{
    return std::isfinite(x) ? std::clamp(x, lo, hi) : std::clamp(fallback, lo, hi);
}

/// The settings as asked (the config's [camera], app/TownRules.cpp FollowSettingsFrom) held to ranges that still frame
/// the figure: the near end 1 .. 4 m, the far end by FarEnd, the start and the full distance between them, the lenses
/// within `minFovDeg` .. `maxFovDeg` (render/Projection.h). A value that is not a number takes the default's.
inline Settings Held(const Settings& a, float minFovDeg, float maxFovDeg)
{
    const Settings d{};
    Settings s = a;
    s.nearDistance = HeldTo(a.nearDistance, 1.0f, 4.0f, d.nearDistance);
    s.farDistance = FarEnd(s.nearDistance, a.farDistance);
    s.fullDistance = HeldTo(a.fullDistance, s.nearDistance, s.farDistance, d.fullDistance);
    s.distance = HeldTo(a.distance, s.nearDistance, s.farDistance, d.distance);
    s.wheelStep = HeldTo(a.wheelStep, 0.05f, 1.0f, d.wheelStep);
    s.zoomEase = HeldTo(a.zoomEase, 1.0f, 60.0f, d.zoomEase);
    s.nearFovDeg = HeldTo(a.nearFovDeg, minFovDeg, maxFovDeg, d.nearFovDeg);
    s.fovDeg = HeldTo(a.fovDeg, minFovDeg, maxFovDeg, d.fovDeg);
    s.pivotDrop = HeldTo(a.pivotDrop, 0.0f, 0.6f, d.pivotDrop);
    s.headBelow = HeldTo(a.headBelow, -0.2f, 0.2f, d.headBelow);
    s.nearHeadBelow = HeldTo(a.nearHeadBelow, -0.3f, 0.2f, d.nearHeadBelow);
    s.pulledFovDeg = HeldTo(a.pulledFovDeg, minFovDeg, maxFovDeg, d.pulledFovDeg);
    s.pulledRise = HeldTo(a.pulledRise, 0.0f, 1.2f, d.pulledRise);
    s.pullEase = HeldTo(a.pullEase, 0.5f, 30.0f, d.pullEase);
    s.pitchMin = HeldTo(a.pitchMin, -1.5f, 0.0f, d.pitchMin);
    s.pitchMax = HeldTo(a.pitchMax, 0.0f, 1.5f, d.pitchMax);
    return s;
}

/// The wheel's notches that move the camera this frame: all of them while it orbits the body with no paper open; none in
/// first person, flight or noclip (the lens there is fovDeg, not the wheel's) or behind the map or the notebook. WHY
/// none and not kept: the notches are read every frame and those not taken are dropped; kept, they all landed at once
/// when the paper closed or the orbit came back, and the camera jumped.
inline float WheelTaken(float notches, bool orbit, bool paperOpen)
{
    return orbit && !paperOpen ? notches : 0.0f;
}

/// The lens away from the orbit (first person, flight, noclip): fovDeg, whatever the wheel's distance.
inline float FreeFovDeg(const Settings& s)
{
    return s.fovDeg;
}

/// How far s.distance is from the close view to the far one: 0 at nearDistance, 1 at fullDistance and beyond.
inline float Reach(const Settings& s)
{
    const float span = s.fullDistance - s.nearDistance;
    return span > 0.0f ? std::clamp((s.distance - s.nearDistance) / span, 0.0f, 1.0f) : 1.0f;
}

/// The lens when nothing is in the way, for s.distance: from nearFovDeg at nearDistance to fovDeg at fullDistance.
inline float RestFovDeg(const Settings& s)
{
    return s.nearFovDeg + (s.fovDeg - s.nearFovDeg) * Reach(s);
}

/// The part of the frame's height the head is under the centre, for s.distance: nearHeadBelow near, headBelow from
/// fullDistance out.
inline float HeadBelow(const Settings& s)
{
    return s.nearHeadBelow + (s.headBelow - s.nearHeadBelow) * Reach(s);
}

/// The lens for a pull: from RestFovDeg at 0 to pulledFovDeg at 1.
inline float FovDeg(const Settings& s, float pull)
{
    const float rest = RestFovDeg(s);
    return rest + (s.pulledFovDeg - rest) * pull;
}

/// The camera's pitch for the player's pitch and a pull: the boom swings up, so the camera looks further down.
inline float ViewPitch(const Settings& s, float playerPitch, float pull)
{
    return std::max(s.pitchMin, playerPitch - s.pulledRise * pull);
}

constexpr float kSwing = 1.0f; ///< UNITS: radians a second: a wall swings the view no faster, two thirds of the pace of a look (scene/ViewTurn.h). TUNE: 0.5 .. 1.5

/// How far the orbit centre is lifted over the pivot so that the pivot sits HeadBelow of the frame under the centre, for
/// a camera `boom` metres away with a vertical lens of fovDeg. The picture is 2 * boom * tan(fov / 2) high at the
/// pivot's distance; lifting the camera by a part of that moves the pivot down by the same part of the frame.
inline float Lift(const Settings& s, float boom, float fovDeg)
{
    const float halfFov = 0.5f * fovDeg * 0.017453292f;
    return HeadBelow(s) * 2.0f * boom * std::tan(halfFov); // under 0 near: the centre is lowered, the head sits high
}

/// The yaw from which two who stand face to face are both seen: `yaw` itself when it lies at least `least` off their
/// line (the yaw `line` from her to the other one, seen from either end), else the nearest one that does.
inline float BesideYaw(float yaw, float line, float least)
{
    const float off = std::remainder(yaw - line, 6.2831853f);
    const float held = std::clamp(std::fabs(off), least, 3.1415927f - least);
    return line + (off < 0.0f ? -held : held);
}

} // namespace dl::follow
