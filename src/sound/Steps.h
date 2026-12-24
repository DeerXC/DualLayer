// Steps.h - the footsteps (docs/DESIGN.md 10.8): when a foot comes down, from the phase of the gait that is shown, and
// on what, from the town file. sound/Sound.h plays the step.
// Moments: the gaits' cycle is 0 at the left foot's strike and 0.5 at the right's (render/SkinClip.h), so a step is heard
//          as the phase passes one of the two: the ear and the picture cannot come apart, whatever the pace.
// Files:   the WAV of a step holds kStepsInFile steps in slots of one length (tools/sound/recipes.py); a foot takes
//          another one than the foot before, at a pitch a little apart, so that no two steps in a row are the same.
// Plain C++, no Windows: tested without a window or a sound device (tests/test_sound.cpp).
#pragma once

#include "scene/SceneData.h"
#include "scene/Town.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace dl::sound
{

inline constexpr int kStepsInFile = 8;

/// Tells the feet's strikes from the frames.
class Footfalls
{
  public:
    /// One frame: the gait's phase (0 .. 1), the speed on the ground in m/s, whether the body stands on something.
    /// True when a foot came down in it.
    bool Take(float phase, float speed, bool grounded, float seconds)
    {
        const float moved = phase - m_phase + (phase < m_phase ? 1.0f : 0.0f);
        // a phase that jumps is a move handing its foot to the gait (ClipGait::SetCycle), not a leg swung through
        const bool struck = grounded && speed > kLeastSpeed && moved < kMostPhase &&
                            std::floor(2.0f * m_phase) != std::floor(2.0f * (m_phase + moved));
        const bool landed = grounded && m_air > kLeastAir;
        m_phase = phase;
        m_air = grounded ? 0.0f : m_air + seconds;
        m_count += struck || landed ? 1u : 0u;
        return struck || landed;
    }

    /// Which step of the file the last foot takes: 3 on each time, which visits all 8 before it repeats.
    int Slot() const
    {
        return static_cast<int>(m_count * 3u % static_cast<unsigned>(kStepsInFile));
    }

    /// Its pitch, 0.95 .. 1.05 in five steps: with 8 slots, 40 steps until the same pair comes again.
    float Pitch() const
    {
        return 0.95f + 0.025f * static_cast<float>(m_count * 2u % 5u);
    }

  private:
    static constexpr float kLeastSpeed = 0.3f; ///< UNITS: m/s: slower, the feet only settle
    static constexpr float kMostPhase = 0.25f; ///< a frame of a sprint moves the phase by under 0.1
    static constexpr float kLeastAir = 0.2f;   ///< UNITS: seconds: a fall from a step is not heard as a landing

    float m_phase = 0.0f;
    float m_air = 0.0f; ///< UNITS: seconds since the feet left the ground
    unsigned m_count = 0;
};

/// How loud a step is at `speed` m/s: a walk softly, a sprint in full.
inline float StepGain(float speed)
{
    return std::clamp(0.35f + 0.12f * speed, 0.35f, 1.0f);
}

/// Whether (x, z) lies inside the polygon `v[0 .. count)` seen from above (a line to the east crosses its edges an odd
/// number of times); its height there into `y`, on the plane of the polygon. False for one that stands upright.
inline bool LevelOver(const Vec3* v, int count, float x, float z, float& y)
{
    bool inside = false;
    Vec3 n{};
    for (int i = 0, j = count - 1; i < count; j = i++)
    {
        const Vec3& a = v[j];
        const Vec3& b = v[i];
        if ((a.z > z) != (b.z > z) && x < (b.x - a.x) * (z - a.z) / (b.z - a.z) + a.x)
        {
            inside = !inside;
        }
        n.x += (a.y - b.y) * (a.z + b.z); // the normal of the whole outline (Newell)
        n.y += (a.z - b.z) * (a.x + b.x);
        n.z += (a.x - b.x) * (a.y + b.y);
    }
    if (!inside || std::fabs(n.y) < 0.7f * std::sqrt(n.x * n.x + n.y * n.y + n.z * n.z))
    {
        return false;
    }
    y = v[0].y - (n.x * (x - v[0].x) + n.z * (z - v[0].z)) / n.y;
    return true;
}

/// The name of the footstep for the ground under `feet` in the prop state `state`: wood when a level polygon of wood is
/// there, else by the map of the ground, grass, sand and earth soft, all the rest stone. `rain`: stone in the open is wet.
/// `roofed`: under a roof the map shows the ground below the house, and what is no stone there is its floor of boards. WHY all polygons are looked at: it is asked two or three times a second, and takes well under a
/// millisecond; a table of the floors would be one more thing to keep in step with the town.
inline std::string StepOn(const town::TownData& town, const Vec3& feet, int state, bool rain, bool roofed)
{
    constexpr float kNear = 0.2f; // UNITS: metres: a floor this far above or below the feet is the one stood on
    std::vector<bool> wood(town.materials.size());
    for (std::size_t i = 0; i < wood.size(); ++i)
    {
        wood[i] = town.materials[i].name.rfind("wood", 0) == 0;
    }
    for (const town::Polygon& p : town.polygons)
    {
        float y = 0.0f;
        if (wood[p.material] && (p.states & scene::StateBit(state)) != 0u &&
            LevelOver(&town.vertices[p.first], p.count, feet.x, feet.z, y) && std::fabs(y - feet.y) < kNear)
        {
            return "step_wood";
        }
    }
    const GroundMap& g = town.ground;
    const float i = g.Valid() ? (feet.x - g.x0) / g.texel : -1.0f;
    const float j = g.Valid() ? (feet.z - g.z0) / g.texel : -1.0f;
    if (i >= 0.0f && j >= 0.0f && i < static_cast<float>(g.nx) && j < static_cast<float>(g.nz))
    {
        constexpr std::uint8_t kGrass = 0;
        constexpr std::uint8_t kSand = 3;
        constexpr std::uint8_t kEarth = 4; // the kinds of render/GroundMap.h kGroundKinds
        const std::size_t texel = static_cast<std::size_t>(j) * static_cast<std::size_t>(g.nx) + static_cast<std::size_t>(i);
        const std::uint8_t kind = g.texels[2 * texel];
        if (kind == kGrass || kind == kSand || kind == kEarth)
        {
            return roofed ? "step_wood" : "step_soft";
        }
    }
    return rain && !roofed ? "step_wet" : "step_stone";
}

} // namespace dl::sound
