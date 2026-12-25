// Clockwork.h - the clockwork that turns the light of the lighthouse, wound by the player in the ending (docs/DESIGN.md 5.4 beat 2).
// Wind:   while E is held the crank turns and the weight rises; let go, it goes on to the top of its turn and the ratchet holds the
//         weight there. It cannot be failed, only waited with. At the top it stays, and the beam starts on its way round over the sea.
// Hands:  the crank waits for them and follows them, in the times of the clips wind_in and wind_out (data/motion/player.toml): it rests
//         at kRest, is taken at kTaken and is at full speed at the top of its turn at kIn; let go, it runs out to -kRest within kOut and
//         falls back to its rest. WHY whole turns only: the clips meet the loop at the top of the turn, so the fist opens on a handle
//         that is there. Rejected: a stop at any angle, for which a clip of letting go would be needed at every one.
// Drawn:  a post with a crank, a rope and a weight of plain shapes, until the lamp room has meshes of its own; the beam is a row of
//         glows (scene::kMatHaloOver) that grow and pale along it. WHY not a cone: a hard edge in the rain reads as a solid, and the
//         glow of a lamp already fades at its rim and behind what stands before it.
// Plain C++, no Windows: tested without a window (tests/test_clockwork.cpp).
// UNITS:  metres, seconds, radians.
#pragma once

#include "scene/Camera.h" // Vec3
#include "scene/Lamps.h"
#include "scene/SceneData.h"

#include <algorithm>
#include <cmath>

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

inline constexpr Vec3 kPostAt{-4.93f, 58.4f, 14.2f}; ///< UNITS: metres: the foot of the post, between Nagi and the lens (data/ending.tsv, figure nagi lamp)
inline constexpr float kPostHigh = 1.3f;
// the crank and the rest stand where her clips have the hands (data/motion/player.toml, loop.wind): 0.42 m before her feet
inline constexpr float kCrankAt = 1.12f;  ///< its axis over the floor; it lies along x, toward her
inline constexpr float kCrankArm = 0.16f; ///< the radius the handle goes round on
inline constexpr Vec3 kPalmAt{-0.25f, 1.18f, 0.27f}; ///< from the foot of the post: her left palm lies on the head of a stay there
inline constexpr float kWeightLow = 0.35f; ///< the middle of the weight over the floor before it is wound
inline constexpr float kWeightUp = 0.95f; ///< how far it rises
inline constexpr float kRopeTop = 2.2f;
inline constexpr int kClockParts = 7;

/// The clockwork as it stands. Returns the new count.
inline int AddClockwork(const Clockwork& clock, scene::SceneObject* out, int count, int capacity)
{
    if (out == nullptr || count < 0 || count + kClockParts > capacity)
    {
        return count;
    }
    const auto part = [&](scene::ShapeKind shape, const Vec3& at, const Vec3& size, const float (&srgb)[3], float tilt)
    {
        scene::SceneObject o{};
        o.shape = shape;
        o.position[0] = kPostAt.x + at.x;
        o.position[1] = kPostAt.y + at.y;
        o.position[2] = kPostAt.z + at.z;
        o.scale[0] = size.x;
        o.scale[1] = size.y;
        o.scale[2] = size.z;
        o.tilt = tilt;
        std::copy(srgb, srgb + 3, o.colorSrgb);
        o.shineStrength = 0.3f;
        o.shininess = 24.0f;
        out[count++] = o;
    };
    constexpr float kIron[3] = {0.20f, 0.23f, 0.25f};
    constexpr float kBrass[3] = {0.72f, 0.55f, 0.28f};
    constexpr float kWood[3] = {0.45f, 0.29f, 0.18f};
    constexpr float kPainted[3] = {0.62f, 0.14f, 0.10f}; // the arm: brass was lost before the brown chair behind it
    constexpr float kRope[3] = {0.62f, 0.54f, 0.40f};
    const float turn = -clock.Crank(); // the axis points away from her, so clockwise for her is the other way round it
    const float y = kCrankAt + kCrankArm * std::cos(turn);
    const float z = kCrankArm * std::sin(turn);
    const float weight = kWeightLow + kWeightUp * clock.Share();
    constexpr float kBeside = 0.42f; // the weight hangs beside the post, clear of the crank, on the side of the camera (data/ending.tsv, shot lamp_room)
    part(scene::ShapeKind::Cube, {0.0f, 0.5f * kPostHigh, 0.0f}, {0.2f, kPostHigh, 0.26f}, kIron, 0.0f);
    part(scene::ShapeKind::Cube, {-0.14f, kCrankAt, 0.0f}, {0.1f, 0.06f, 0.06f}, kBrass, turn);
    part(scene::ShapeKind::Cube, {-0.18f, 0.5f * (kCrankAt + y), 0.5f * z}, {0.03f, kCrankArm + 0.05f, 0.05f}, kPainted, turn);
    part(scene::ShapeKind::Cube, {-0.25f, y, z}, {0.13f, 0.04f, 0.04f}, kWood, turn);
    part(scene::ShapeKind::Cylinder, {0.0f, weight, kBeside}, {0.17f, 0.3f, 0.17f}, kBrass, 0.0f);
    part(scene::ShapeKind::Cube, {0.0f, 0.5f * (weight + kRopeTop), kBeside}, {0.02f, kRopeTop - weight, 0.02f}, kRope, 0.0f);
    constexpr float kHead = 0.05f; // UNITS: metres: the stay ends under her palm
    part(scene::ShapeKind::Cube, {kPalmAt.x, 0.5f * (kPalmAt.y - 0.02f), kPalmAt.z}, {kHead, kPalmAt.y - 0.02f, kHead}, kIron, 0.0f);
    return count;
}

inline constexpr int kBeamGlows = 34; ///< the last one 105 m out
inline constexpr float kBeamFirst = 2.5f;   ///< UNITS: metres from the lens to the first glow
inline constexpr float kBeamGrows = 1.12f;  ///< each glow stands this much farther out than the one before
inline constexpr float kBeamDown = 0.10f;   ///< radians under the horizon. TUNE
inline constexpr float kBeamWide = 0.42f;   ///< a glow is this much of its distance across: TUNE
inline constexpr float kBeamCore = 0.12f;   ///< and its heart this much: as wide as the step to the next one, or the hearts are seen as a row of beads
inline constexpr float kBeamGlow = 0.42f;   ///< at the lens: the sea is seen through it. It falls with the square of the way left. TUNE

/// The beam of the lit lens toward `yaw`, as seen from outside. Returns the new count.
inline int AddBeam(float yaw, scene::SceneObject* out, int count, int capacity)
{
    if (out == nullptr || count < 0 || count + kBeamGlows > capacity)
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
        const float left = 1.0f - static_cast<float>(i) / static_cast<float>(kBeamGlows);
        o.glow = kBeamGlow * left * left;
        out[count++] = o;
        away *= kBeamGrows;
    }
    return count;
}

} // namespace dl::town
