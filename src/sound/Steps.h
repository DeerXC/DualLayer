// Steps.h - the footsteps (docs/DESIGN.md 10.8): which of the recorded steps a foot takes, how loud, and on what ground, from
// the town file. When a foot comes down is read from the pose shown (render/Footfalls.h); sound/Sound.h plays the step.
// Files:   the WAV of a step holds kStepsInFile steps in slots of one length (tools/sound/recipes.py); a foot takes
//          another one than the foot before, at a pitch a little apart, so that no two steps in a row are the same.
// Plain C++, no Windows: tested without a window or a sound device (tests/test_sound.cpp).
#pragma once

#include "scene/SceneData.h"
#include "scene/Town.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iterator>
#include <string>
#include <vector>

namespace dl::sound
{

inline constexpr int kStepsOfPace = 8;                 ///< the steps of a walk, then as many of a run
inline constexpr int kStepsInFile = 2 * kStepsOfPace;
inline constexpr float kRunFrom = 2.6f; ///< UNITS: m/s: between the walk's pace and the jog's ([player] walk_speed)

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

    /// Which step of the file the last foot takes at `speed` m/s: 3 on each time, which visits all 8 of its pace before it
    /// repeats. WHY two paces: in a walk the heel is heard and then the ball, in a run they are one blow.
    int Slot(float speed) const
    {
        return static_cast<int>(m_count * 3u % static_cast<unsigned>(kStepsOfPace)) + (speed >= kRunFrom ? kStepsOfPace : 0);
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

/// The normal of the outline `v[0 .. count)`, its length twice the area (Newell).
inline Vec3 OutlineNormal(const Vec3* v, int count)
{
    Vec3 n{};
    for (int i = 0, j = count - 1; i < count; j = i++)
    {
        const Vec3& a = v[j];
        const Vec3& b = v[i];
        n.x += (a.y - b.y) * (a.z + b.z);
        n.y += (a.z - b.z) * (a.x + b.x);
        n.z += (a.x - b.x) * (a.y + b.y);
    }
    return n;
}

/// Whether a polygon can be stood on: it leans less than 45 degrees.
inline bool Level(const Vec3* v, int count)
{
    const Vec3 n = OutlineNormal(v, count);
    return std::fabs(n.y) > 0.7f * std::sqrt(n.x * n.x + n.y * n.y + n.z * n.z);
}

/// Whether (x, z) lies inside the level polygon `v[0 .. count)` seen from above (a line to the east crosses its edges an odd
/// number of times); its height there into `y`, on the plane of the polygon.
inline bool LevelOver(const Vec3* v, int count, float x, float z, float& y)
{
    bool inside = false;
    for (int i = 0, j = count - 1; i < count; j = i++)
    {
        const Vec3& a = v[j];
        const Vec3& b = v[i];
        if ((a.z > z) != (b.z > z) && x < (b.x - a.x) * (z - a.z) / (b.z - a.z) + a.x)
        {
            inside = !inside;
        }
    }
    if (!inside)
    {
        return false;
    }
    const Vec3 n = OutlineNormal(v, count);
    y = v[0].y - (n.x * (x - v[0].x) + n.z * (z - v[0].z)) / n.y;
    return true;
}

/// What is under a foot, as the ear tells it.
enum class Sole : std::uint8_t
{
    Stone,
    Wood,
    Grass,
    Earth, ///< a trodden path: earth with grit in it
    Sand,
    Count
};

/// The name of the footstep on `sole` (data/sounds.tsv). `wet`: rain falls on it, and what is soft turns to mud.
inline const char* StepName(Sole sole, bool wet)
{
    static constexpr const char* kNames[static_cast<int>(Sole::Count)][2] = {{"step_stone", "step_stone_wet"},
                                                                             {"step_wood", "step_wood_wet"},
                                                                             {"step_grass", "step_mud"},
                                                                             {"step_earth", "step_mud"},
                                                                             {"step_sand", "step_mud"}};
    return kNames[static_cast<int>(sole)][wet ? 1 : 0];
}

/// The table of the soles (data/soles.tsv): what each material of the town and each kind of the ground sounds like.
/// WHY a table: a new material of the map is given its sound there, and one without a row fails tests/test_sources.cpp.
class Soles
{
  public:
    static constexpr int kNone = -1;    ///< nobody stands on it: what lies under it is heard
    static constexpr int kMissing = -2; ///< it has no row

    /// Reads the table; false with the line's fault in `error`, and nothing is changed.
    bool Parse(const std::string& text, std::string& error)
    {
        std::vector<Row> materials;
        std::vector<int> ground;
        const bool ok = tsv::EachRow(text, [&](const std::vector<std::string>& cells, int number)
        {
            int sole = kMissing;
            if (cells.size() != 4 || cells[1].empty() || !Read(cells[2], sole))
            {
                return tsv::Fail(error, number, "a row is: material or ground, its name, a sole or -, why");
            }
            if (cells[0] == "material")
            {
                materials.push_back({cells[1], sole});
                return true;
            }
            if (cells[0] != "ground" || sole == kNone)
            {
                return tsv::Fail(error, number, "a row is of a material or of a kind of the ground, which has a sole");
            }
            ground.push_back(sole);
            return true;
        });
        if (ok)
        {
            m_materials = materials;
            m_ground = ground;
        }
        return ok;
    }

    bool Load(const char* path, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, error);
    }

    /// The sole of the material `name` as a number of Sole, by the longest start that has a row; kNone or kMissing.
    int OfMaterial(const std::string& name) const
    {
        int sole = kMissing;
        std::size_t longest = 0;
        for (const Row& row : m_materials)
        {
            if (row.start.size() > longest && name.rfind(row.start, 0) == 0)
            {
                longest = row.start.size();
                sole = row.sole;
            }
        }
        return sole;
    }

    /// The same for the kind `kind` of the map of the ground.
    int OfGround(int kind) const
    {
        return kind >= 0 && kind < GroundRows() ? m_ground[static_cast<std::size_t>(kind)] : kMissing;
    }
    int GroundRows() const { return static_cast<int>(m_ground.size()); }

  private:
    struct Row
    {
        std::string start;
        int sole = kNone;
    };

    static bool Read(const std::string& word, int& sole)
    {
        static constexpr const char* kWords[static_cast<int>(Sole::Count)] = {"stone", "wood", "grass", "earth", "sand"};
        sole = kNone;
        for (int i = 0; i < static_cast<int>(Sole::Count); ++i)
        {
            sole = word == kWords[i] ? i : sole;
        }
        return word == "-" || sole != kNone;
    }

    std::vector<Row> m_materials;
    std::vector<int> m_ground;
};

/// What the feet stand on, from what the town draws there.
/// WHY what is drawn and not the map of the ground alone: the map holds the kind of the terrain, which goes on under the slabs
/// of the quay (sand) and of the market square (grass), so both sounded soft. The map is asked where the terrain itself is
/// the floor.
/// Cost: the faces are sorted by squares of kCell metres once, and a step looks through one square. Looking through the whole
/// town at each step took 14 ms, a frame dropped at every footfall.
class Floors
{
  public:
    /// The level faces of `town`, which must outlive this, each with its sole of `table`.
    void Build(const town::TownData& town, const Soles& table)
    {
        m_town = &town;
        m_faces.clear();
        std::vector<int> soles;
        for (const town::Material& m : town.materials)
        {
            soles.push_back(std::max(table.OfMaterial(m.name), Soles::kNone)); // without a row: as the test tells
        }
        for (const town::Polygon& p : town.polygons)
        {
            if (soles[p.material] >= 0 && p.kind != town::Kind::Water)
            {
                Add(&town.vertices[p.first], {0, p.first, p.count, p.states, static_cast<std::uint8_t>(soles[p.material]), p.kind != town::Kind::Collider, false});
            }
        }
        for (std::size_t i = 0; i < town.art.size(); ++i)
        {
            const town::ArtMesh& mesh = town.art[i];
            for (std::size_t k = 0; soles[mesh.material] >= 0 && k + 2 < mesh.indices.size(); k += 3)
            {
                const Face face{0, static_cast<std::uint32_t>(k), 3, mesh.states, static_cast<std::uint8_t>(soles[mesh.material]), true, true, static_cast<std::uint32_t>(i)};
                Vec3 corners[3];
                Add(Corners(face, corners), face);
            }
        }
        for (int i = 0; i < kGroundKinds; ++i)
        {
            const int sole = table.OfGround(i);
            m_kinds[static_cast<std::size_t>(i)] = sole >= 0 ? static_cast<Sole>(sole) : Sole::Stone;
        }
        std::sort(m_faces.begin(), m_faces.end(), [](const Face& a, const Face& b) { return a.cell < b.cell; });
        m_faces.shrink_to_fit();
    }

    /// The ground under `feet` in the prop state `state`: the topmost level face drawn at their height, else a
    /// solid one that is not drawn, else the map of the ground. `roofed`: under a roof the map shows the ground below the
    /// house, and what is no stone there is its floor of boards.
    Sole Under(const Vec3& feet, int state, bool roofed) const
    {
        if (m_town == nullptr)
        {
            return Sole::Stone;
        }
        int sole = FaceUnder(feet, state);
        // WHY beside her too on a stair: between the boards of the timber stair the bare ground shows, and the middle of the foot
        // falls there in one step of thirty; the map knows a stair, and not of what.
        constexpr Vec3 kSides[] = {{kFoot, 0.0f, 0.0f}, {-kFoot, 0.0f, 0.0f}, {0.0f, 0.0f, kFoot}, {0.0f, 0.0f, -kFoot}};
        for (std::size_t i = 0; sole < 0 && KindAt(m_town->ground, feet) == kStair && i < std::size(kSides); ++i)
        {
            sole = FaceUnder({feet.x + kSides[i].x, feet.y, feet.z + kSides[i].z}, state);
        }
        return sole >= 0 ? static_cast<Sole>(sole) : OfTheMap(feet, roofed);
    }

  private:
    static constexpr float kNear = 0.2f; ///< UNITS: metres: a floor this far above or below the feet is the one stood on
    static constexpr float kLies = 0.06f; ///< UNITS: metres: boards and slabs are drawn a little over the floor that is walked
    static constexpr float kFoot = 0.15f; ///< UNITS: metres: half a foot's length
    static constexpr int kStair = 6;      ///< its place among the kinds of the ground (data/soles.tsv)
    static constexpr float kCell = 2.0f; ///< UNITS: metres

    /// A level polygon of the town, or a triangle of an art mesh, in one square; one in several squares stands in each.
    struct Face
    {
        std::uint64_t cell = 0;
        std::uint32_t first = 0; ///< its first vertex of the town, or its first index of the mesh
        std::uint8_t count = 0;
        std::uint8_t states = 0;
        std::uint8_t sole = 0;
        bool drawn = true; ///< false: solid alone
        bool art = false;
        std::uint32_t mesh = 0;
    };

    static std::int32_t Square(float metres)
    {
        return static_cast<std::int32_t>(std::floor(metres / kCell));
    }
    static std::uint64_t CellOf(std::int32_t i, std::int32_t j)
    {
        return static_cast<std::uint64_t>(static_cast<std::uint32_t>(i)) << 32 | static_cast<std::uint32_t>(j);
    }

    /// The corners of `face`: those of the town, or a triangle of a mesh gathered into `room`.
    const Vec3* Corners(const Face& face, Vec3 (&room)[3]) const
    {
        if (!face.art)
        {
            return &m_town->vertices[face.first];
        }
        const town::ArtMesh& mesh = m_town->art[face.mesh];
        for (std::uint32_t c = 0; c < 3; ++c)
        {
            room[c] = mesh.vertices[mesh.indices[face.first + c]].position;
        }
        return room;
    }

    /// `face` with the corners `v` into every square that its box touches, unless it stands upright.
    void Add(const Vec3* v, Face face)
    {
        Vec3 lo = v[0];
        Vec3 hi = v[0];
        for (int i = 1; i < face.count; ++i)
        {
            lo = {std::min(lo.x, v[i].x), 0.0f, std::min(lo.z, v[i].z)};
            hi = {std::max(hi.x, v[i].x), 0.0f, std::max(hi.z, v[i].z)};
        }
        if (!Level(v, face.count))
        {
            return;
        }
        for (std::int32_t i = Square(lo.x); i <= Square(hi.x); ++i)
        {
            for (std::int32_t j = Square(lo.z); j <= Square(hi.z); ++j)
            {
                face.cell = CellOf(i, j);
                m_faces.push_back(face);
            }
        }
    }

    /// The sole of the topmost level face drawn at the height of `feet`, else of a solid one that is not drawn; below 0: none.
    int FaceUnder(const Vec3& feet, int state) const
    {
        struct Found
        {
            float off = 2.0f; ///< the least yet
            int sole = -1;    ///< below 0: none yet
        };
        Found drawn;
        Found solid;
        const std::uint64_t cell = CellOf(Square(feet.x), Square(feet.z));
        auto face = std::lower_bound(m_faces.begin(), m_faces.end(), cell, [](const Face& f, std::uint64_t c) { return f.cell < c; });
        for (; face != m_faces.end() && face->cell == cell; ++face)
        {
            Vec3 corners[3];
            float y = 0.0f;
            Found& found = face->drawn ? drawn : solid;
            if ((face->states & scene::StateBit(state)) == 0u || !LevelOver(Corners(*face, corners), face->count, feet.x, feet.z, y) ||
                std::fabs(y - feet.y) >= kNear)
            {
                continue;
            }
            // the topmost up to kLies over the feet (boards on a slab); what lies higher is beside the foot and comes last
            const float over = y - feet.y;
            const float off = over <= kLies ? kLies - over : 1.0f + over;
            if (off < found.off)
            {
                found = {off, face->sole};
            }
        }
        return drawn.sole >= 0 ? drawn.sole : solid.sole;
    }

    /// The kind of the ground at `feet`; -1 off the map.
    static int KindAt(const GroundMap& g, const Vec3& feet)
    {
        const float i = g.Valid() ? (feet.x - g.x0) / g.texel : -1.0f;
        const float j = g.Valid() ? (feet.z - g.z0) / g.texel : -1.0f;
        if (i < 0.0f || j < 0.0f || i >= static_cast<float>(g.nx) || j >= static_cast<float>(g.nz))
        {
            return -1;
        }
        const std::size_t texel = static_cast<std::size_t>(j) * static_cast<std::size_t>(g.nx) + static_cast<std::size_t>(i);
        return g.texels[2 * texel];
    }

    Sole OfTheMap(const Vec3& feet, bool roofed) const
    {
        const int kind = KindAt(m_town->ground, feet);
        const Sole sole = kind >= 0 && kind < kGroundKinds ? m_kinds[static_cast<std::size_t>(kind)] : Sole::Stone;
        return roofed && sole != Sole::Stone ? Sole::Wood : sole;
    }

    const town::TownData* m_town = nullptr;
    std::array<Sole, kGroundKinds> m_kinds{}; ///< of each kind of the ground
    std::vector<Face> m_faces; ///< in the order of their squares
};

} // namespace dl::sound
