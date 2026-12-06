// Carry.h - the big things: carried in both hands in A, put down on a slot, and what twelve years leave of each in B
// (docs/DESIGN.md 3.6, 3.9, 3.10).
// Data:      the slots and the big things of the town file (scene/Town.h SlotDef, BigDef). Each big thing lies on a
//            slot, its home at the start, or is in the hands.
// Rules:     in A only, standing. E near a big thing on a slot takes it into the hands; the caller sets the lantern
//            down first, because a big thing takes both hands. E with a big thing near a free slot puts it there.
//            One big thing at a time. A take is refused while the body stands on the thing, a put while the thing
//            would be where the body is. While a big thing is carried, Tab is refused (the caller asks Carrying).
// B:         ledger::Age of what the thing is made of at the sites of its slot. What still holds (it stands, a heap,
//            iron stuck shut) is the same box in B, solid, in the colour of its material in B; what is gone leaves a
//            dark stain on the floor, which is not solid (over a gap, two stubs at the ends where it rested). A seed that
//            grew is a tree on its slot: a trunk and a slab for each place to stand of its ledger::TreeDef (a limb, the
//            crown), solid, in the materials named "olive" (wood) and "leaves" of the town file (P2). The other outcomes
//            come with the stations that use them; until then they are drawn as what stands.
// Solid:     the boxes go to Moments as group 1 of its extra solids (Things has group 0).
// Things:    a thing whose `after` names a big thing exists while that big thing stands in B (the diary in the box on
//            the dry shelf, P3): Tell passes that on after every take, put and reset.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_carry.cpp).
// UNITS: metres, radians. Space: left-handed, +Y up.
#pragma once

#include "scene/Ledger.h"
#include "scene/Moments.h"
#include "scene/SceneData.h"
#include "scene/Things.h" // Things::AddBoxTo
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <vector>

namespace dl::town
{
inline constexpr float kBigReach = 1.2f;   ///< UNITS: metres from the feet to the edge of a big thing or a slot, for E
inline constexpr float kBigReachUp = 1.5f; ///< UNITS: metres the floor of a slot may lie over or under the feet
inline constexpr float kStubShare = 0.08f; ///< the part of its length at each end that a rotted plank over a gap leaves
inline constexpr float kStainHalf = 0.01f; ///< UNITS: metres: half the thickness of the stain that a rotted thing leaves
inline constexpr float kTrunkHalf = 0.18f; ///< UNITS: metres: half the width of the trunk of a grown tree
inline constexpr float kLimbHalf = 0.6f;   ///< UNITS: metres: half the width of a limb to stand on (a body is 0.7 m)
inline constexpr float kCrownHalf = 1.0f;  ///< UNITS: metres: half the width of the crown, the last place to stand
inline constexpr float kSlabHalf = 0.15f;  ///< UNITS: metres: half the thickness of a limb or the crown
inline constexpr int kTreeBoxes = 6;       ///< the trunk and at most five places to stand (the vine of the ledger)

class Carry
{
  public:
    enum class Result
    {
        Nothing,    ///< nothing in reach
        Taken,      ///< in the hands
        Put,        ///< on the slot
        OnlyInPast, ///< in B nothing is carried
        NotStanding,///< the body is in the air
        HandsFull,  ///< a big thing is in the hands already
        Refused,    ///< the body stands on it, or it would be where the body is
    };

    /// Every big thing on its home slot. `town` and `table` must outlive this.
    void Init(const TownData& town, const ledger::Table& table = ledger::DefaultTable())
    {
        m_town = &town;
        m_table = &table;
        m_carried = -1;
        m_at.clear();
        for (const BigDef& b : town.bigs)
        {
            m_at.push_back(b.home);
        }
        m_mesh.assign(town.bigs.size() * 2, TriMesh{});
        m_wood = m_leaves = -1;
        for (std::size_t k = 0; k < town.materials.size(); ++k)
        {
            m_wood = town.materials[k].name == "olive" ? static_cast<int>(k) : m_wood;
            m_leaves = town.materials[k].name == "leaves" ? static_cast<int>(k) : m_leaves;
        }
        Rebuild();
    }

    std::size_t Count() const
    {
        return m_at.size();
    }
    bool Carrying() const
    {
        return m_carried >= 0;
    }
    /// The big thing in the hands, or -1.
    int Carried() const
    {
        return m_carried;
    }
    /// The slot big thing `i` lies on, or -1 while it is carried.
    int SlotOf(std::size_t i) const
    {
        return i < m_at.size() ? m_at[i] : -1;
    }

    /// What twelve years leave of big thing `i` on the slot it lies on (in the hands: what stands).
    ledger::Outcome Aged(std::size_t i) const
    {
        if (m_town == nullptr || i >= m_at.size() || m_at[i] < 0)
        {
            return ledger::Outcome{};
        }
        const BigDef& b = m_town->bigs[i];
        const SlotDef& s = m_town->slots[static_cast<std::size_t>(m_at[i])];
        return ledger::Age(*m_table, ledger::Subject{b.stuff, 2.0f * b.half.y}, s.sites);
    }

    /// True when what is left of big thing `i` in B is still there to stand on.
    bool StandsInB(std::size_t i) const
    {
        const ledger::Becomes b = Aged(i).becomes;
        return b != ledger::Becomes::Gone && b != ledger::Becomes::Nothing;
    }

    /// Tells `things` which big things stand in B now (Things::SetStanding). A big thing in the hands counts as gone.
    void Tell(Things& things) const
    {
        for (std::size_t i = 0; m_town != nullptr && i < m_at.size(); ++i)
        {
            things.SetStanding(m_town->bigs[i].name, m_at[i] >= 0 && StandsInB(i));
        }
    }

    /// The big thing on a slot whose edge is in reach of the feet, nearest first, or -1.
    int TakeInReach(const Vec3& feet) const
    {
        int best = -1;
        float bestD = kBigReach;
        for (std::size_t i = 0; m_town != nullptr && i < m_at.size(); ++i)
        {
            if (m_at[i] < 0)
            {
                continue;
            }
            const ThingBox box = BoxOn(i, m_at[i]);
            const float d = EdgeDistance(feet, box);
            if (d <= bestD && std::fabs(feet.y - (box.centre.y - box.half.y)) <= kBigReachUp)
            {
                best = static_cast<int>(i);
                bestD = d;
            }
        }
        return best;
    }

    /// While a big thing is carried: the free slot whose box for it is in reach of the feet, nearest first, or -1.
    int SlotInReach(const Vec3& feet) const
    {
        if (m_town == nullptr || m_carried < 0)
        {
            return -1;
        }
        int best = -1;
        float bestD = kBigReach;
        for (std::size_t s = 0; s < m_town->slots.size(); ++s)
        {
            if (Taken(static_cast<int>(s)))
            {
                continue;
            }
            const ThingBox box = BoxOn(static_cast<std::size_t>(m_carried), static_cast<int>(s));
            const float d = EdgeDistance(feet, box);
            if (d <= bestD && std::fabs(feet.y - m_town->slots[s].at.y) <= kBigReachUp)
            {
                best = static_cast<int>(s);
                bestD = d;
            }
        }
        return best;
    }

    /// E with empty hands: takes the big thing in reach. `layer`: the moment (0 A).
    Result Take(const Vec3& feet, bool grounded, int layer, Moments& moments)
    {
        const int i = TakeInReach(feet);
        if (i < 0)
        {
            return Result::Nothing;
        }
        if (layer != 0)
        {
            return Result::OnlyInPast;
        }
        if (!grounded)
        {
            return Result::NotStanding;
        }
        if (m_carried >= 0)
        {
            return Result::HandsFull;
        }
        if (StandsOn(feet, BoxOn(static_cast<std::size_t>(i), m_at[static_cast<std::size_t>(i)])))
        {
            return Result::Refused;
        }
        m_at[static_cast<std::size_t>(i)] = -1;
        m_carried = i;
        Rebuild();
        ApplyTo(moments);
        return Result::Taken;
    }

    /// E with a big thing in the hands: puts it on the free slot in reach. `balls`: the centres of the body's balls,
    /// `radius` their radius.
    Result Put(const Vec3& feet, bool grounded, int layer, const Vec3* balls, int ballCount, float radius,
               Moments& moments)
    {
        if (m_carried < 0)
        {
            return Result::Nothing;
        }
        const int s = SlotInReach(feet);
        if (s < 0)
        {
            return Result::Nothing;
        }
        if (layer != 0)
        {
            return Result::OnlyInPast;
        }
        if (!grounded)
        {
            return Result::NotStanding;
        }
        TriMesh box;
        Things::AddBoxTo(box, BoxOn(static_cast<std::size_t>(m_carried), s));
        box.Build();
        for (int b = 0; b < ballCount; ++b)
        {
            Vec3 c = balls[b];
            if (box.PushOut(c, radius - 0.03f) > 0.005f)
            {
                return Result::Refused;
            }
        }
        m_at[static_cast<std::size_t>(m_carried)] = s;
        m_carried = -1;
        Rebuild();
        ApplyTo(moments);
        return Result::Put;
    }

    /// Every big thing back on its home slot, the hands empty (a restart).
    void Reset(Moments& moments)
    {
        if (m_town == nullptr)
        {
            return;
        }
        for (std::size_t i = 0; i < m_at.size(); ++i)
        {
            m_at[i] = m_town->bigs[i].home;
        }
        m_carried = -1;
        Rebuild();
        ApplyTo(moments);
    }

    /// Gives `moments` the solids of the big things as they lie now (group 1 of its extra solids).
    void ApplyTo(Moments& moments) const
    {
        for (int layer = 0; layer < 2; ++layer)
        {
            std::vector<const TriMesh*> list;
            for (std::size_t i = 0; i < m_at.size(); ++i)
            {
                const TriMesh& m = m_mesh[i * 2 + static_cast<std::size_t>(layer)];
                if (m.TriangleCount() > 0)
                {
                    list.push_back(&m);
                }
            }
            moments.SetExtra(layer, list, 1);
        }
    }

    /// The big things as drawn: on a slot, the box in A and what is left of it in B; in the hands, a box held in front
    /// of the body along `forward` (flat). Returns the new count.
    int AddDraw(scene::SceneObject* out, int count, int capacity, const Vec3& feet, const Vec3& forward) const
    {
        if (m_town == nullptr || out == nullptr)
        {
            return count;
        }
        for (std::size_t i = 0; i < m_at.size(); ++i)
        {
            const BigDef& b = m_town->bigs[i];
            if (m_at[i] < 0)
            {
                if (count < capacity)
                {
                    count = AddBig(out, count, capacity, HeldBox(i, feet, forward), b, 0, scene::kLayerBoth);
                }
                continue;
            }
            const ThingBox box = BoxOn(i, m_at[i]);
            if (count < capacity)
            {
                count = AddBig(out, count, capacity, box, b, 0, scene::kLayerA);
            }
            ThingBox tree[kTreeBoxes];
            const int parts = TreeBoxes(i, tree);
            for (int k = 0; k < parts && count < capacity; ++k)
            {
                const int named = k == parts - 1 ? m_leaves : m_wood; // the crown is leaves, the rest wood
                const std::uint16_t material = named >= 0 ? static_cast<std::uint16_t>(named) : b.material;
                out[count++] = Object(tree[k], material, 1, scene::kLayerB);
            }
            if (parts > 0)
            {
                continue;
            }
            if (StandsInB(i))
            {
                if (count < capacity)
                {
                    count = AddBig(out, count, capacity, box, b, 1, scene::kLayerB);
                }
            }
            else if (!m_town->slots[static_cast<std::size_t>(m_at[i])].spans)
            {
                if (count < capacity)
                {
                    out[count++] = Stain(box, 0.0f, 1.0f);
                }
            }
            else
            {
                // over a gap nothing is left to lie on: two dark stubs where its ends rested (the rusted nails)
                for (int end = -1; end <= 1 && count < capacity; end += 2)
                {
                    out[count++] = Stain(box, static_cast<float>(end), kStubShare);
                }
            }
        }
        return count;
    }

    /// The box of big thing `i` lying on slot `s`: its floor is the slot's, turned as the slot.
    ThingBox BoxOn(std::size_t i, int s) const
    {
        const BigDef& b = m_town->bigs[i];
        const SlotDef& slot = m_town->slots[static_cast<std::size_t>(s)];
        ThingBox box;
        box.worlds = 3;
        box.material = b.material;
        box.half = b.half;
        box.centre = {slot.at.x, slot.at.y + b.half.y, slot.at.z};
        box.yaw = slot.yaw;
        return box;
    }

    /// What big thing `i` grew into on its slot, if it grew: the trunk, then a slab for each place to stand of its
    /// tree, the crown last. Returns how many (0 when it is no tree). The limbs stand out from the trunk along the slot,
    /// turn about, beyond the crown, so that each is stepped onto from the one below, not hidden under it.
    int TreeBoxes(std::size_t i, ThingBox* out) const
    {
        if (m_town == nullptr || m_at[i] < 0)
        {
            return 0;
        }
        const ledger::Outcome o = Aged(i);
        const ledger::TreeDef* d = ledger::FindTree(*m_table, m_town->bigs[i].stuff);
        if (o.becomes != ledger::Becomes::Tree || d == nullptr || d->stands.empty())
        {
            return 0;
        }
        const SlotDef& slot = m_town->slots[static_cast<std::size_t>(m_at[i])];
        const Vec3 foot = slot.at;
        const float c = std::cos(slot.yaw);
        const float s = std::sin(slot.yaw);
        int n = 0;
        ThingBox trunk;
        trunk.worlds = 2;
        trunk.half = {kTrunkHalf, 0.5f * d->top, kTrunkHalf};
        trunk.centre = {foot.x, foot.y + 0.5f * d->top, foot.z};
        trunk.yaw = slot.yaw;
        out[n++] = trunk;
        const std::size_t last = d->stands.size() - 1;
        for (std::size_t k = 0; k <= last && n < kTreeBoxes; ++k)
        {
            const bool crown = k == last;
            const float half = crown ? kCrownHalf : kLimbHalf;
            const float side = (k % 2 == 0) ? 1.0f : -1.0f;
            const float reach = crown ? 0.0f : side * (kCrownHalf + kLimbHalf); // beside the crown, alternate sides
            ThingBox slab;
            slab.worlds = 2;
            slab.half = {half, kSlabHalf, half};
            slab.centre = {foot.x + reach * c, foot.y + d->stands[k] - kSlabHalf, foot.z + reach * s};
            slab.yaw = slot.yaw;
            out[n++] = slab;
        }
        return n;
    }

  private:
    const TownData* m_town = nullptr;
    const ledger::Table* m_table = nullptr;
    std::vector<int> m_at;       ///< [big thing]: its slot, or -1 in the hands
    int m_carried = -1;          ///< the big thing in the hands, or -1
    std::vector<TriMesh> m_mesh; ///< [big thing][layer]: its solid as it lies now
    int m_wood = -1;             ///< the material named "olive" (the wood of a grown tree), or -1
    int m_leaves = -1;           ///< the material named "leaves" (its crown), or -1

    bool Taken(int slot) const
    {
        return std::find(m_at.begin(), m_at.end(), slot) != m_at.end();
    }

    void Rebuild()
    {
        for (std::size_t i = 0; i < m_at.size(); ++i)
        {
            for (int layer = 0; layer < 2; ++layer)
            {
                TriMesh& m = m_mesh[i * 2 + static_cast<std::size_t>(layer)];
                m = TriMesh{};
                ThingBox tree[kTreeBoxes];
                const int parts = layer == 1 ? TreeBoxes(i, tree) : 0;
                for (int k = 0; k < parts; ++k)
                {
                    Things::AddBoxTo(m, tree[k]);
                }
                if (parts == 0 && m_at[i] >= 0 && (layer == 0 || StandsInB(i)))
                {
                    Things::AddBoxTo(m, BoxOn(i, m_at[i]));
                }
                m.Build();
            }
        }
    }

    /// The feet in the box's own frame (x along its first axis, z along its second).
    static void ToLocal(const Vec3& p, const ThingBox& box, float& u, float& v)
    {
        const float dx = p.x - box.centre.x;
        const float dz = p.z - box.centre.z;
        const float c = std::cos(box.yaw);
        const float s = std::sin(box.yaw);
        u = dx * c + dz * s;
        v = -dx * s + dz * c;
    }

    /// How far the feet are from the box's footprint on the ground plane (0 inside it).
    static float EdgeDistance(const Vec3& feet, const ThingBox& box)
    {
        float u = 0.0f;
        float v = 0.0f;
        ToLocal(feet, box, u, v);
        const float du = std::max(0.0f, std::fabs(u) - box.half.x);
        const float dv = std::max(0.0f, std::fabs(v) - box.half.z);
        return std::sqrt(du * du + dv * dv);
    }

    /// True when the feet stand on the top of the box.
    static bool StandsOn(const Vec3& feet, const ThingBox& box)
    {
        return EdgeDistance(feet, box) < 0.05f && std::fabs(feet.y - (box.centre.y + box.half.y)) < 0.25f;
    }

    /// A big thing in the hands: before the chest, its long side along the way the body faces.
    ThingBox HeldBox(std::size_t i, const Vec3& feet, const Vec3& forward) const
    {
        const BigDef& b = m_town->bigs[i];
        const float n = std::sqrt(forward.x * forward.x + forward.z * forward.z);
        const float fx = n > 1e-4f ? forward.x / n : 0.0f;
        const float fz = n > 1e-4f ? forward.z / n : 1.0f;
        ThingBox box;
        box.worlds = 3;
        box.material = b.material;
        box.half = b.half;
        // the long side along forward: x' = x cos - z sin, z' = x sin + z cos turns the first axis to (cos, sin)
        box.yaw = b.half.x >= b.half.z ? std::atan2(fz, fx) : std::atan2(-fx, fz);
        const float ahead = 0.45f + std::min(b.half.x, b.half.z);
        box.centre = {feet.x + fx * ahead, feet.y + 1.0f, feet.z + fz * ahead};
        return box;
    }

    /// A big thing in `box` as drawn: its look (tools/map/island/parts/looks.py BIG_LOOKS) or, with none, the box in the
    /// colour of its material. In B (layer 1) each part takes the weathering of the material, the colour of B over that
    /// of A, so the twelve years show on the look as on the box.
    int AddBig(scene::SceneObject* out, int count, int capacity, const ThingBox& box, const BigDef& b, int layer,
               std::uint8_t mask) const
    {
        if (b.parts.empty())
        {
            if (count < capacity)
            {
                out[count++] = Object(box, b.material, layer, mask);
            }
            return count;
        }
        const Material& m = m_town->materials[b.material];
        for (const ThingPart& p : b.parts)
        {
            if (count >= capacity)
            {
                break;
            }
            scene::SceneObject o = Things::Part(box, p, 0);
            o.layerMask = mask;
            for (int k = 0; layer == 1 && k < 3; ++k)
            {
                o.colorSrgb[k] = std::min(1.0f, o.colorSrgb[k] * m.b[k] / std::max(0.02f, m.a[k]));
            }
            out[count++] = o;
        }
        return count;
    }

    scene::SceneObject Object(const ThingBox& b, std::uint16_t material, int layer, std::uint8_t mask) const
    {
        scene::SceneObject o{};
        o.shape = scene::ShapeKind::Cube;
        o.position[0] = b.centre.x;
        o.position[1] = b.centre.y;
        o.position[2] = b.centre.z;
        o.scale[0] = 2.0f * b.half.x;
        o.scale[1] = 2.0f * b.half.y;
        o.scale[2] = 2.0f * b.half.z;
        const Material& m = m_town->materials[material];
        for (int k = 0; k < 3; ++k)
        {
            o.colorSrgb[k] = layer == 0 ? m.a[k] : m.b[k];
        }
        o.shineStrength = 0.08f;
        o.shininess = 16.0f;
        o.layerMask = mask;
        o.yaw = -b.yaw; // WHY minus: as Things::Box, a SceneObject turns the other way round Y
        return o;
    }

    /// What a thing that rotted leaves in B: a dark flat stain where it lay. `end` -1 or +1 puts a part `share` of its
    /// length at that end of its long side; 0 with share 1 is the whole of it.
    static scene::SceneObject Stain(const ThingBox& b, float end, float share)
    {
        const bool alongX = b.half.x >= b.half.z;
        const float longHalf = alongX ? b.half.x : b.half.z;
        const float offset = end * longHalf * (1.0f - share); // from the middle to the middle of the part
        const float c = std::cos(b.yaw);
        const float s = std::sin(b.yaw);
        const float ox = alongX ? offset * c : -offset * s; // the long axis turned as the box (x' = x c - z s, z' = x s + z c)
        const float oz = alongX ? offset * s : offset * c;
        scene::SceneObject o{};
        o.shape = scene::ShapeKind::Cube;
        o.position[0] = b.centre.x + ox;
        o.position[1] = b.centre.y - b.half.y + kStainHalf;
        o.position[2] = b.centre.z + oz;
        o.scale[0] = 2.0f * b.half.x * (alongX ? share : 1.0f);
        o.scale[1] = 2.0f * kStainHalf;
        o.scale[2] = 2.0f * b.half.z * (alongX ? 1.0f : share);
        o.colorSrgb[0] = 0.20f;
        o.colorSrgb[1] = 0.15f;
        o.colorSrgb[2] = 0.11f;
        o.layerMask = scene::kLayerB;
        o.yaw = -b.yaw;
        return o;
    }
};
} // namespace dl::town
