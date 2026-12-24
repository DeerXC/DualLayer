// Steps.h - the footsteps (docs/DESIGN.md 10.8): which of the recorded steps a foot takes, how loud, and on what ground, from
// the town file. When a foot comes down is read from the pose shown (render/Footfalls.h); sound/Sound.h plays the step.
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

/// Which step of its file each footfall takes. The falls themselves come from the pose shown (render/Footfalls.h).
class StepPick
{
  public:
    /// The feet of this frame, whether each came down in it. True when a step is to be heard: one for a landing on both
    /// feet, and none for a fall that was heard already, as the pose stands still while the game does.
    bool Take(bool left, bool right)
    {
        const bool now = left || right;
        const bool heard = now && !m_down;
        m_down = now;
        m_count += heard ? 1u : 0u;
        return heard;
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
    bool m_down = false; ///< a foot came down in the frame before
    unsigned m_count = 0;
};

/// How loud a step is at `speed` m/s: a walk softly, a sprint in full; `both` feet at once, a landing, not softly.
inline float StepGain(float speed, bool both = false)
{
    return std::clamp(0.35f + 0.12f * speed, both ? 0.8f : 0.35f, 1.0f);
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
