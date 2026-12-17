// Sight.h - Sora's sight (docs/DESIGN.md 3.15): a cone ahead of her, of a set angle and distance. While Nagi is in it
// the photos fade, the more the nearer she comes; stepping back restores them. Closer than the stop distance Nagi
// stops by herself and says the line of the talk entry kStopEntry, until the three threads (aerial, sea watch, stair)
// are done: then she no longer stops, and the finale is open (5.2, 8.11).
// Cone:    on the ground, in x and z: the heights of Sora and Nagi are left out, so a step or a stair between them
//          changes nothing. Nagi is in it when she is no farther than [sight] distance and the angle between Sora's
//          facing and the way to Nagi is no more than half of [sight] angle. The far edge counts as inside; on a
//          side's exact line the rounding of the cosines decides, either way. The angle is compared by its cosine (the
//          dot product of the facing and the way to Nagi over their two lengths), which falls as the angle grows from
//          0 to 180 degrees, so no arc cosine is needed.
// Fade:    0 .. 1, a straight line in the distance: 0 at the cone's far edge, 1 at the stop distance and nearer, 0
//          outside the cone. A straight line makes every step toward Sora count the same, so the player reads at once
//          how near the stop is. The cone's sides are a hard edge (stepping in at its side near Sora starts at once
//          high); how the photos show a fade, and how fast they follow it, is the drawing's part.
// Stop:    a circle round Sora of [sight] stop_distance, whichever way she faces: Sora walks away with her back to
//          Nagi (3.12), so Nagi comes up from behind, and 8.11 has her stop whenever she comes near. HoldOut moves a
//          place inside the circle out to its edge; StopLine says the line once each time she comes up to it, and
//          again only after she has stepped back [sight] rearm beyond it or Reset has armed it for a new noon visit.
// Out:     Sora's place and walk, the moment (Sora is there at noon only), walls between the two and the photos'
//          drawing belong to the game; this file asks only two places, a facing and the Day.
// Plain C++, no Windows: tested without a window (tests/test_sight.cpp).
// UNITS: metres; [sight] angle in degrees.
#pragma once

#include "core/Config.h"
#include "scene/Camera.h"
#include "scene/Day.h"

#include <algorithm>
#include <cmath>

namespace dl::sight
{

/// The talk entry (data/talk.tsv) whose line Nagi says at the stop, the one DESIGN 3.15 quotes. Not yet in the file:
/// the line is added there when this is wired in, so the font is baked with its glyphs and test_talk checks it.
inline constexpr char kStopEntry[] = "sight.stop";

/// The three threads whose flags (scene/Day.h Threads) lift the stop: the finale (DESIGN 3.15, 8.11).
inline constexpr const char* kFinaleThreads[] = {"aerial", "sea_watch", "stair"};

/// How near the stop distance still counts as at it: HoldOut puts Nagi on the circle, and a float's last bit must not
/// take her off it. UNITS: metres.
constexpr float kEdge = 0.001f;

/// The numbers of [sight] in the config (first guesses, TUNE in play).
struct SightSettings
{
    float angle = 90.0f;       ///< 10 .. 180 degrees: the whole width of the cone, half of it each side of her facing
    float distance = 12.0f;    ///< 2 .. 50: how far the cone reaches
    float stopDistance = 4.0f; ///< 0.5 .. distance - 0.5: closer than this Nagi stops, until the finale
    float rearm = 1.0f;        ///< 0.1 .. 10: how far beyond the stop distance she steps back before the line again
};

inline float SightClamp(float v, float lo, float hi, float fallback)
{
    return std::isfinite(v) ? std::clamp(v, lo, hi) : fallback;
}

/// `in` held to its ranges; a number that is not finite takes the default. The stop distance stays at least 0.5 inside
/// the cone's reach, so the fade has a way to grow over.
inline SightSettings Sanitize(const SightSettings& in)
{
    const SightSettings d{};
    SightSettings s;
    s.angle = SightClamp(in.angle, 10.0f, 180.0f, d.angle);
    s.distance = SightClamp(in.distance, 2.0f, 50.0f, d.distance);
    s.stopDistance = SightClamp(in.stopDistance, 0.5f, s.distance - 0.5f, std::min(d.stopDistance, s.distance - 0.5f));
    s.rearm = SightClamp(in.rearm, 0.1f, 10.0f, d.rearm);
    return s;
}

inline SightSettings ReadSightSettings(const Config& c)
{
    const SightSettings d{};
    SightSettings s;
    s.angle = c.GetFloat("sight", "angle", d.angle);
    s.distance = c.GetFloat("sight", "distance", d.distance);
    s.stopDistance = c.GetFloat("sight", "stop_distance", d.stopDistance);
    s.rearm = c.GetFloat("sight", "rearm", d.rearm);
    return Sanitize(s);
}

/// True when the three threads of kFinaleThreads are done: Nagi no longer stops.
inline bool FinaleOpen(const day::Day& day)
{
    for (const char* flag : kFinaleThreads)
    {
        if (!day.Has(flag))
        {
            return false;
        }
    }
    return true;
}

/// What Sora's sight makes of Nagi in one frame.
struct Seen
{
    float distance = 0.0f; ///< from Sora to Nagi on the ground
    bool inCone = false;   ///< Nagi in the cone
    float fade = 0.0f;     ///< 0 .. 1: how far the photos fade (0 outside the cone)
    bool stopped = false;  ///< at or inside the stop distance, the finale not yet open
};

/// Sora's sight of Nagi: Sora at `sora` facing `facing` (any length; only x and z count), Nagi at `nagi`, the progress
/// in `day`, the numbers `s` as Sanitize gives them. A facing of no length on the ground sees nothing; the stop still
/// holds.
inline Seen Look(const Vec3& sora, const Vec3& facing, const Vec3& nagi, const day::Day& day, const SightSettings& s)
{
    Seen seen;
    const float dx = nagi.x - sora.x;
    const float dz = nagi.z - sora.z;
    seen.distance = std::sqrt(dx * dx + dz * dz);
    const float length = std::sqrt(facing.x * facing.x + facing.z * facing.z);
    if (length > 1.0e-6f && seen.distance <= s.distance)
    {
        // the cosine of the angle between her facing and the way to Nagi; standing on Sora's own place is inside
        const float halfAngle = s.angle * 0.5f * 3.14159265f / 180.0f;
        const float dot = dx * facing.x + dz * facing.z;
        const float cosine = seen.distance > 1.0e-6f ? dot / (seen.distance * length) : 1.0f;
        seen.inCone = cosine >= std::cos(halfAngle);
    }
    if (seen.inCone)
    {
        seen.fade = std::clamp((s.distance - seen.distance) / (s.distance - s.stopDistance), 0.0f, 1.0f);
    }
    seen.stopped = seen.distance <= s.stopDistance + kEdge && !FinaleOpen(day);
    return seen;
}

/// Where Nagi may stand when she asks for `wanted`: `wanted` itself when it is outside the stop circle round `sora`,
/// otherwise the point of the circle's edge on the line from Sora through `wanted` (its height kept), so she can walk
/// round Sora but never nearer. On Sora's very place the line through `before` (where Nagi stood the frame before) is
/// used; when that is Sora's place too, `before` is returned. Call it every frame the finale is not open, with the
/// place the walk asks for: Look answers for where Nagi already stands, so the step that crosses the circle (4.2 m
/// from Sora asking for 3.6 m) starts outside it and is held only because HoldOut is asked anyway.
inline Vec3 HoldOut(const Vec3& sora, const Vec3& wanted, const Vec3& before, const SightSettings& s)
{
    float dx = wanted.x - sora.x;
    float dz = wanted.z - sora.z;
    float d = std::sqrt(dx * dx + dz * dz);
    if (d >= s.stopDistance)
    {
        return wanted;
    }
    if (d <= 1.0e-6f)
    {
        dx = before.x - sora.x;
        dz = before.z - sora.z;
        d = std::sqrt(dx * dx + dz * dz);
        if (d <= 1.0e-6f)
        {
            return before;
        }
    }
    return {sora.x + dx / d * s.stopDistance, wanted.y, sora.z + dz / d * s.stopDistance};
}

/// When to say the stop's line: once as Nagi comes up to the stop, and again only after she has been more than
/// [sight] rearm beyond it. Without the step back the line would start again each time a frame's walk takes her a
/// hair off the circle and back.
class StopLine
{
  public:
    /// True on the frame the line is to be said.
    bool Update(const Seen& seen, const SightSettings& s)
    {
        if (seen.stopped && m_armed)
        {
            m_armed = false;
            return true;
        }
        if (seen.distance > s.stopDistance + s.rearm)
        {
            m_armed = true;
        }
        return false;
    }

    /// Armed again, as at the start: called when Sora's noon visit begins, so the line is said at each visit's first
    /// stop even where the last visit ended with Nagi held on the circle.
    void Reset()
    {
        m_armed = true;
    }

  private:
    bool m_armed = true;
};

} // namespace dl::sight
