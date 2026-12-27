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

inline constexpr int kBeamGlows = 74; ///< the last one 350 m out, on the sea
inline constexpr float kBeamFirst = 2.5f;   ///< UNITS: metres from the lens to the first glow
inline constexpr float kBeamGrows = 1.07f;  ///< each glow stands this much farther out than the one before
inline constexpr float kBeamDown = 0.17f;   ///< radians under the horizon: it meets the sea before its last glow. TUNE
inline constexpr float kBeamWide = 0.22f;   ///< a glow is this much of its distance across: TUNE
inline constexpr float kBeamCore = 0.07f;   ///< and its heart this much: as wide as the step to the next one, or the hearts are seen as a row of beads
inline constexpr float kBeamGlow = 0.20f;   ///< at the lens: the sea is seen through it. TUNE
inline constexpr float kBeamAir = 110.0f;   ///< UNITS: metres in which the wet air takes 63% of it (Beer and Lambert): no end is seen. TUNE
inline constexpr float kBeamFlare = 4.5f;   ///< UNITS: metres across: the glare where the beam leaves the lens. TUNE

/// A light under the beam that goes round with it.
struct BeamPool
{
    float out;   ///< UNITS: metres from the tower
    float up;    ///< UNITS: metres over the sea
    float range; ///< UNITS: metres: long, or the lamp is left out so far from the eye (render/Lights.h LampFade); its pool on a wall reaches 0.45 of it ([lighting] lamp_pool), on the sea the whole (shaders/water.hlsli WaterBeam)
    float light; ///< a light falls with the square of the way: 1 at one metre, so the farther the pool, the stronger
};
inline constexpr BeamPool kBeamPools[] = {{80.0f, 24.0f, 200.0f, 2500.0f}, // the town's
                                          // the two ends of the light on the open sea, which the water joins to one long patch
                                          {100.0f, 40.0f, 640.0f, 8000.0f},
                                          {290.0f, 40.0f, 640.0f, 8000.0f}}; // TUNE

/// The light of the beam on what it passes over, added to `out`: the walls of the town and the foam of the sea turn warm as it goes by.
/// WHY lamps under the beam and no spot light: the renderer has point lights only, and what is seen from the air behind the tower is the pool.
inline void BeamLight(float yaw, std::vector<PointLight>& out)
{
    const float srgb[3] = {1.0f, 0.82f, 0.50f};
    for (const BeamPool& pool : kBeamPools)
    {
        PointLight l;
        l.pos[0] = kLanternAt.x + std::sin(yaw) * pool.out;
        l.pos[1] = pool.up;
        l.pos[2] = kLanternAt.z + std::cos(yaw) * pool.out;
        l.range = pool.range;
        for (int i = 0; i < 3; ++i)
        {
            l.color[i] = lamps_detail::Linear(srgb[i]) * pool.light;
        }
        l.image = 0.0f; // the water takes it as light: a mirror image would stand under the air, where no lamp is
        l.states = scene::kStorm;
        out.push_back(l);
    }
}

/// The beam of the lit lens toward `yaw`, as seen from `eye`, outside. Returns the new count.
/// A glow is weaker the smaller the angle at which the eye looks along the beam (its sine): a beam that goes away draws together on the picture, and its glows,
/// which are added up, made a bright ball of its far end.
inline int AddBeam(float yaw, const float eye[3], scene::SceneObject* out, int count, int capacity)
{
    if (out == nullptr || count < 0 || count + kBeamGlows + 1 > capacity)
    {
        return count;
    }
    float away = kBeamFirst;
    for (int i = 0; i < kBeamGlows; ++i)
    {
        scene::SceneObject o{};
        o.shape = scene::ShapeKind::Sphere;
        o.position[0] = kLanternAt.x + std::sin(yaw) * std::cos(kBeamDown) * away;
        o.position[1] = kLanternAt.y - std::sin(kBeamDown) * away;
        o.position[2] = kLanternAt.z + std::cos(yaw) * std::cos(kBeamDown) * away;
        o.scale[0] = o.scale[1] = o.scale[2] = kBeamWide * away;
        o.colorSrgb[0] = 1.0f;
        o.colorSrgb[1] = 0.84f;
        o.colorSrgb[2] = 0.52f;
        o.checker = scene::kMatHalo;
        o.shineStrength = kBeamCore * away;
        o.shininess = kNeverOut;
        const float to[3] = {o.position[0] - eye[0], o.position[1] - eye[1], o.position[2] - eye[2]};
        const float ahead = (to[0] * std::sin(yaw) + to[2] * std::cos(yaw)) * std::cos(kBeamDown) - to[1] * std::sin(kBeamDown);
        const float metres2 = std::max(to[0] * to[0] + to[1] * to[1] + to[2] * to[2], 1.0f);
        const float aside = std::sqrt(std::clamp(1.0f - ahead * ahead / metres2, 0.0f, 1.0f));
        o.glow = kBeamGlow * aside * std::exp(-away / kBeamAir);
        out[count++] = o;
        away *= kBeamGrows;
    }
    // the glare last, so that the glows before it are the beam alone: nearly white, on the side of the lens that the beam leaves
    scene::SceneObject flare = out[count - kBeamGlows];
    flare.scale[0] = flare.scale[1] = flare.scale[2] = kBeamFlare;
    flare.colorSrgb[1] = 0.95f;
    flare.colorSrgb[2] = 0.82f;
    flare.shineStrength = 0.5f;
    flare.glow = 1.2f;
    out[count++] = flare;
    return count;
}

} // namespace dl::town
