// Clockwork.h - the clockwork that turns the light of the lighthouse, wound by the player in the ending (docs/DESIGN.md 5.4 beat 2).
// Wind:   while E is held the crank turns and the weight rises; let go, it goes on to the top of its turn and the ratchet holds the
//         weight there. It cannot be failed, only waited with. At the top it stays, and the beam starts on its way round over the sea.
// Hands:  the crank waits for them and follows them, in the times of the clips wind_in and wind_out (data/motion/player.toml): it rests
//         at kRest, is taken at kTaken and is at full speed at the top of its turn at kIn; let go, it runs out to -kRest within kOut and
//         falls back to its rest. WHY whole turns only: the clips meet the loop at the top of the turn, so the fist opens on a handle
//         that is there. Rejected: a stop at any angle, for which a clip of letting go would be needed at every one.
// Drawn:  its moving parts by scene/ClockworkParts.h, from Crank and Share. The beam is a row of glows (scene::kMatHaloOver) that
//         grow and pale along it. WHY not a cone: a hard edge in the rain reads as a solid, and the glow of a lamp already fades at
//         its rim and behind what stands before it.
// Plain C++, no Windows: tested without a window (tests/test_clockwork.cpp).
// UNITS:  metres, seconds, radians.
#pragma once

#include "scene/Camera.h" // Vec3
#include "scene/Lamps.h"
#include "scene/SceneData.h"

#include <algorithm>
#include <cmath>
#include <iterator>
#include <vector>

namespace dl::town
{

class Clockwork
{
  public:
    static constexpr int kTurns = 4;              ///< of the crank until the weight is up. TUNE: 3 .. 6
    static constexpr float kTurnSeconds = 1.4f;   ///< one of them, as the clip `wind` has it
    static constexpr float kTaken = 0.45f;        ///< of wind_in: the fist has the handle
    static constexpr float kIn = 0.65f;           ///< its length: from here the crank turns at full speed
    static constexpr float kOut = 0.20f;          ///< of wind_out: until the crank stands
    static constexpr float kOpen = 0.30f;         ///< until the fist is off the handle
    static constexpr float kOutWhole = 0.70f;     ///< its length: the hands are down
    static constexpr float kRest = -0.45f;        ///< UNITS: radians from the top, clockwise as she sees it (26 degrees before it)
    static constexpr float kLap = 11.0f;          ///< the beam once round. TUNE: 8 .. 15

    /// One frame. `asked`: the scene asks for it; `held`: E is down.
    void Update(float dt, bool asked, bool held)
    {
        if (Wound())
        {
            m_beam += dt * 2.0f * kPi / kLap;
        }
        const bool goesOn = asked && held && !Wound();
        m_time += dt;
        switch (m_part)
        {
        case Part::Rest:
        case Part::Out:
            if (goesOn)
            {
                Begin(Part::In);
            }
            else if (m_time >= kOutWhole)
            {
                m_part = Part::Rest;
            }
            break;
        case Part::In:
            if (m_time >= kIn)
            {
                Begin(Part::Turn);
            }
            break;
        case Part::Turn:
        {
            const float top = std::floor(m_turns) + 1.0f;
            m_turns += dt / kTurnSeconds;
            if (m_turns >= top && (!goesOn || top >= static_cast<float>(kTurns)))
            {
                m_turns = top;
                Begin(Part::Out);
            }
            break;
        }
        }
        m_angle = Angle(dt);
    }

    bool Wound() const
    {
        return m_turns >= static_cast<float>(kTurns);
    }

    /// Her hands are at it (render/Deeds.h Wind).
    bool Winding() const
    {
        return m_part == Part::In || m_part == Part::Turn;
    }

    /// How far the weight is up, 0 .. 1.
    float Share() const
    {
        return m_turns / static_cast<float>(kTurns);
    }

    /// The turns done, for the clip of her hands: a whole number whenever they are not on it.
    float Turns() const
    {
        return m_turns;
    }

    /// The angle of the crank from the top, clockwise as the winder sees it.
    float Crank() const
    {
        return m_angle;
    }

    /// How far the beam has gone round since the weight was up.
    float Beam() const
    {
        return m_beam;
    }

  private:
    enum class Part
    {
        Rest,
        In,   ///< the hands go to it, then it gathers speed
        Turn, ///< at full speed
        Out   ///< it runs out, the hands sink
    };

    void Begin(Part part)
    {
        m_part = part;
        m_time = 0.0f;
    }

    float Angle(float dt) const
    {
        if (m_part == Part::Turn)
        {
            return (m_turns - std::floor(m_turns)) * 2.0f * kPi;
        }
        if (m_part == Part::In && m_time > kTaken)
        {
            const float left = std::max(0.0f, (kIn - m_time) / (kIn - kTaken)); // evenly faster, so what is left to the top falls as 1 - t^2
            return kRest * (1.0f - (1.0f - left) * (1.0f - left));
        }
        if (m_part == Part::Out && m_time < kOpen)
        {
            const float left = std::max(0.0f, 1.0f - m_time / kOut);
            return -kRest * (1.0f - left * left);
        }
        constexpr float kFall = 4.0f; // UNITS: radians a second back to its rest, with no hand on it
        return std::max(kRest, m_angle - kFall * dt);
    }

    static constexpr float kPi = 3.14159265f;
    Part m_part = Part::Rest;
    float m_time = kOutWhole; ///< in this part
    float m_turns = 0.0f;
    float m_angle = kRest;
    float m_beam = 0.0f;
};

inline constexpr int kBeamGlows = 74;      ///< the last one 1600 m out, under the horizon
inline constexpr float kBeamFirst = 2.5f;  ///< UNITS: metres from the lens to the first glow
inline constexpr float kBeamGrows = 1.093f; ///< each glow stands this much farther out than the one before
inline constexpr float kBeamDown = 0.035f;  ///< radians under the horizon: as flat as a lighthouse throws it, so that it ends near the horizon and not in the middle of the sea. TUNE
inline constexpr float kBeamLens = 0.45f;  ///< UNITS: metres: half its bright width at the lens, which it leaves as wide as the glass
inline constexpr float kBeamOpens = 0.05f; ///< and this much more for each metre out. TUNE
inline constexpr float kBeamGlow = 0.22f;  ///< the sea is seen through it. TUNE
inline constexpr float kBeamAir = 110.0f;  ///< UNITS: metres at which half of it is left. WHY as 1 / way: so does the place on the picture near to its vanishing point, where a cone ends in a round cap however long it is. TUNE
inline constexpr float kBeamNearer = 2.6f; ///< so much brighter still at the lens, gone within some ten metres
inline constexpr float kBeamFlare = 4.5f;  ///< UNITS: metres across: the glare where the beam leaves the lens. TUNE
inline constexpr float kBeamVeil = 19.0f;  ///< UNITS: metres: the light in the wet air before the eye as it goes over it: a ball of this radius, the eye at its rim, so that it fills the picture
inline constexpr float kBeamDazzles[] = {0.26f, 0.40f}; ///< UNITS: radians before the eye and past it: it swells in half a second and dies away in one. TUNE

/// A light on the town that goes round with the beam.
struct BeamPool
{
    float away;  ///< UNITS: metres along the beam: the piece of it that is seen to light the place
    float up;    ///< UNITS: metres over the sea: near the roofs there, so that a wall is lit as the beam comes to it and dark again behind it
    float range; ///< UNITS: metres: long, or the lamp is left out so far from the eye (render/Lights.h LampFade)
    float light; ///< a light falls with the square of the way: 1 at one metre
};
inline constexpr BeamPool kBeamPools[] = {{14.0f, 38.0f, 170.0f, 650.0f}, {18.0f, 15.0f, 170.0f, 620.0f}, {30.0f, 45.0f, 170.0f, 420.0f}, {40.0f, 18.0f, 170.0f, 300.0f}}; // TUNE
/// Two marks on the middle of the beam, by which the water knows where it goes: it lights the sea as a cone (shaders/water.hlsli WaterBeam). UNITS: metres along
/// it. KEEP IN SYNC: the second is twice as far as the first, and their reach is over WATER_BEAM_REACH. On a wall they are too weak to be seen.
inline constexpr float kBeamMarks[] = {120.0f, 240.0f};
inline constexpr float kBeamMarkReach = 640.0f;

/// The place `away` metres along the beam toward `yaw`.
inline Vec3 BeamAt(float yaw, float away)
{
    return {kLanternAt.x + std::sin(yaw) * std::cos(kBeamDown) * away, kLanternAt.y - std::sin(kBeamDown) * away,
            kLanternAt.z + std::cos(yaw) * std::cos(kBeamDown) * away};
}

/// The light of the beam on what it passes over, added to `out`: wall after wall of the town, and the sea where it comes down.
/// A lamp of the town stands where the line of sight through its piece of the beam comes down to the roofs. WHY not straight under the beam: it passes 20 m and
/// more over them, and from the air the church was seen to light up almost two seconds before the beam was seen to cross it. An `eye` that is not over the beam
/// (in the lamp room) sees none of them.
inline void BeamLight(float yaw, const float eye[3], std::vector<PointLight>& out)
{
    const float srgb[3] = {1.0f, 0.80f, 0.50f};
    const auto lamp = [&](const Vec3& at, float range, float light)
    {
        PointLight l;
        l.pos[0] = at.x;
        l.pos[1] = at.y;
        l.pos[2] = at.z;
        l.range = range;
        for (int i = 0; i < 3; ++i)
        {
            l.color[i] = lamps_detail::Linear(srgb[i]) * light;
        }
        l.image = 0.0f; // a mirror image would stand under the air, where no lamp is
        l.states = scene::kStorm;
        out.push_back(l);
    };
    for (const BeamPool& pool : kBeamPools)
    {
        const Vec3 at = BeamAt(yaw, pool.away);
        if (eye[1] > kLanternAt.y + 3.0f)
        {
            const float down = (eye[1] - pool.up) / (eye[1] - at.y);
            lamp({eye[0] + (at.x - eye[0]) * down, pool.up, eye[2] + (at.z - eye[2]) * down}, pool.range, pool.light);
        }
    }
    for (const float away : kBeamMarks)
    {
        lamp(BeamAt(yaw, away), kBeamMarkReach, 900.0f); // strong enough to be among the first lamps of the frame (render/Lights.h SelectLamps)
    }
}

/// How thick the wet air is at `p`, 0.64 .. 1.36: slow swells that the wind carries through the beam. Three sines and no noise: the beam is a row of glows
/// metres apart, and nothing finer would be seen.
inline float BeamMist(const Vec3& p, float seconds)
{
    const float x = p.x + 5.0f * seconds;
    const float z = p.z + 2.0f * seconds;
    return 1.0f + 0.20f * std::sin(0.31f * x + 0.11f * z) + 0.10f * std::sin(0.23f * z - 0.37f * p.y + 1.7f) + 0.06f * std::sin(0.71f * x - 0.53f * z + 0.6f);
}

/// How far the beam toward `yaw` goes over the eye, 0 .. 1: seen from there the lens is as bright as a small sun for a moment.
inline float BeamDazzle(float yaw, const float eye[3])
{
    const float off = std::remainder(yaw - std::atan2(eye[0] - kLanternAt.x, eye[2] - kLanternAt.z), 6.2831853f);
    const float share = off / kBeamDazzles[off < 0.0f ? 0 : 1];
    return std::exp(-share * share);
}

/// The beam of the lit lens toward `yaw`, as seen from `eye`, outside. Returns the new count.
/// A glow is weaker the smaller the angle at which the eye looks along the beam (its sine): a beam that goes away draws together on the picture, and its glows,
/// which are added up, made a bright ball of its far end.
inline int AddBeam(float yaw, const float eye[3], float seconds, scene::SceneObject* out, int count, int capacity)
{
    if (out == nullptr || count < 0 || count + kBeamGlows + 2 > capacity)
    {
        return count;
    }
    const Vec3 way = BeamAt(yaw, 1.0f);
    const Vec3 along{way.x - kLanternAt.x, way.y - kLanternAt.y, way.z - kLanternAt.z};
    float away = kBeamFirst;
    for (int i = 0; i < kBeamGlows; ++i)
    {
        const Vec3 at = BeamAt(yaw, away);
        const float core = kBeamLens + kBeamOpens * away;
        const float pale = std::exp(-away / 40.0f); // nearly white at the lens; the air takes the blue first
        scene::SceneObject o{};
        o.shape = scene::ShapeKind::Sphere;
        o.position[0] = at.x;
        o.position[1] = at.y;
        o.position[2] = at.z;
        o.scale[0] = o.scale[1] = o.scale[2] = 5.0f * core;
        o.colorSrgb[0] = 1.0f;
        o.colorSrgb[1] = 0.88f + 0.09f * pale;
        o.colorSrgb[2] = 0.66f + 0.22f * pale;
        o.checker = scene::kMatHalo;
        o.shineStrength = 0.75f * core;
        o.shininess = kNeverOut;
        const float to[3] = {at.x - eye[0], at.y - eye[1], at.z - eye[2]};
        const float ahead = to[0] * along.x + to[1] * along.y + to[2] * along.z;
        const float metres2 = std::max(to[0] * to[0] + to[1] * to[1] + to[2] * to[2], 1.0f);
        const float aside = std::sqrt(std::clamp(1.0f - ahead * ahead / metres2, 0.0f, 1.0f));
        const float share = (kBeamGrows - 1.0f) * away / core; // the glows stand closer at the lens than they are wide: each gives its part of the sum
        const float thin = away < 6.0f ? 1.0f : 0.2f + 0.8f * std::clamp((std::sqrt(metres2) - 14.0f) / 40.0f, 0.0f, 1.0f); // near the eye the town is seen through it
        o.glow = kBeamGlow * share * aside * thin * kBeamAir / (kBeamAir + away) * (1.0f + kBeamNearer * std::exp(-away / 9.0f)) * BeamMist(at, seconds);
        out[count++] = o;
        away *= kBeamGrows;
    }
    // the glare last, so that the glows before it are the beam alone: nearly white, on the side of the lens that the beam leaves. Over the eye it is hotter, and a
    // thin veil fills the picture. WHY two: one ball that grew was a milky disc with a rim, brighter than the lens
    const float dazzle = BeamDazzle(yaw, eye);
    scene::SceneObject flare = out[count - kBeamGlows];
    flare.scale[0] = flare.scale[1] = flare.scale[2] = kBeamFlare + 5.0f * dazzle;
    flare.colorSrgb[1] = 0.96f;
    flare.colorSrgb[2] = 0.86f;
    flare.shineStrength = 0.5f;
    flare.glow = 1.0f + 5.0f * dazzle;
    out[count++] = flare;
    const float toEye[3] = {eye[0] - kLanternAt.x, eye[1] - kLanternAt.y, eye[2] - kLanternAt.z};
    const float metres = std::max(std::hypot(toEye[0], toEye[1], toEye[2]), 1.0f);
    const float before = std::max(metres - kBeamVeil - 0.5f, 0.0f) / metres;
    flare.position[0] = kLanternAt.x + toEye[0] * before;
    flare.position[1] = kLanternAt.y + toEye[1] * before;
    flare.position[2] = kLanternAt.z + toEye[2] * before;
    flare.scale[0] = flare.scale[1] = flare.scale[2] = 2.0f * kBeamVeil;
    flare.colorSrgb[1] = 0.90f;
    flare.colorSrgb[2] = 0.70f;
    flare.shineStrength = 5.0f;
    flare.glow = 0.36f * dazzle; // TUNE
    out[count++] = flare;
    return count;
}

} // namespace dl::town
