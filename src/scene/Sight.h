// Sight.h - Sora's sight (docs/DESIGN.md 3.15): a cone ahead of her, of a set angle and distance. While Nagi is in it
// the photos fade, the more the nearer she comes; stepping back restores them. Closer than the stop distance Nagi
// stops by herself and says the line of the talk entry kStopEntry; once the three threads (aerial, sea watch, stair)
// are done, the finale is open (5.2, 8.11) and the line is kDoorEntry, which says where the two are to meet.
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
//          Nagi (3.12), so Nagi comes up from behind, and 8.11 has her stop whenever she comes near. Watch says which step
//          the session takes back (app/TownSessionSight.cpp KeepFromSora); StopLine says the line once each time she
//          comes up to it, and again only after she has stepped back [sight] rearm beyond it or Reset has armed it for
//          a new noon visit.
// Out:     Sora's place and walk, the moment (Sora is there at noon only), and the photos' drawing belong to the game; this file asks only two places, a facing and the Day.
// LIMIT:     walls between the two are not asked for, so the photos fade for a Sora round a corner as well.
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

/// The talk entry (data/talk.tsv) whose line Nagi says at the stop, the one DESIGN 3.15 quotes; test_talk checks the
/// font has its glyphs.
inline constexpr char kStopEntry[] = "sight.stop";
inline constexpr char kDoorEntry[] = "sight.door"; ///< the same once the finale is open: where she is to be met

/// The three threads whose flags (scene/Day.h Threads) lift the stop: the finale (DESIGN 3.15, 8.11).
inline constexpr const char* kFinaleThreads[] = {"aerial", "sea_watch", "stair"};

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
    bool stopped = false;  ///< at or inside the stop distance
};

/// Sora's sight of Nagi: Sora at `sora` facing `facing` (any length; only x and z count), Nagi at `nagi`, the
/// numbers `s` as Sanitize gives them. A facing of no length on the ground sees nothing; the stop still
/// holds.
inline Seen Look(const Vec3& sora, const Vec3& facing, const Vec3& nagi, const SightSettings& s)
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
    seen.stopped = seen.distance <= s.stopDistance;
    return seen;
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

/// The two meet: Sora is `there` at noon, on Nagi's level. The street above or below her is out of her sight.
inline bool Meets(bool there, day::Moment moment, float soraY, float nagiY)
{
    constexpr float kLevel = 2.5f; // UNITS: metres
    return there && moment == day::Moment::Noon && std::fabs(soraY - nagiY) < kLevel;
}

/// What her sight has done so far: the photo's fade, eased, and the time the line of the stop stays.
class Watch
{
  public:
    /// True when the step from `before` to `feet` comes nearer to Sora inside the stop's circle: the caller takes it back.
    /// A step away, or along the circle, is free. `meets`: Meets of this frame.
    bool HoldsBack(bool meets, const Vec3& sora, const Vec3& before, const Vec3& feet, const SightSettings& s)
    {
        const float now = std::hypot(feet.x - sora.x, feet.z - sora.z);
        m_heldBack = meets && now < s.stopDistance && now < std::hypot(before.x - sora.x, before.z - sora.z);
        return m_heldBack;
    }

    /// Sora is met in another photo: the line may be said again.
    void NewVisit()
    {
        m_line.Reset();
    }

    /// Moves on by `dt` seconds; `seen` is what Look gives, or nothing when the two do not meet (`meets`). True on the frame
    /// the line of the stop begins.
    bool Update(bool meets, Seen seen, const SightSettings& s, float dt)
    {
        constexpr float kFadeEase = 5.0f;    // UNITS: 1/s: how fast the photo follows the fade
        constexpr float kLineSeconds = 3.0f; // UNITS: seconds the stop's line stays
        bool begins = false;
        if (meets)
        {
            seen.stopped = seen.stopped || m_heldBack; // held a step outside the circle: she never comes onto it
            begins = m_line.Update(seen, s);
        }
        m_lineLeft = std::max(0.0f, (begins ? kLineSeconds : m_lineLeft) - dt);
        m_fade += ((meets ? seen.fade : 0.0f) - m_fade) * (1.0f - std::exp(-kFadeEase * dt));
        return begins;
    }

    float Fade() const { return m_fade; }         ///< 0 .. 1: how far the photo has faded
    float LineLeft() const { return m_lineLeft; } ///< UNITS: seconds the line of the stop still stays

  private:
    StopLine m_line;
    bool m_heldBack = false;
    float m_fade = 0.0f;
    float m_lineLeft = 0.0f;
};

} // namespace dl::sight
