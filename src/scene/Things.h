// Things.h - the things that change in the town (docs/DESIGN.md 3.3, 3.5, 3.6 and 8): a gate raised by its winch, a
// crate pushed down a slip, a paper taken and given to a person, a mark read.
// Data:      each thing comes from the model (data/town.dlt, scene/Town.h ThingDef): a handle and boxes, each box in
//            one or both moments and in one state (shut or open), and, for a thing that exists only after another is
//            open, the name of that one (`after`: the Alba's log on her deck exists after the gate is opened). `after`
//            may also name a big thing of scene/Carry.h: then the thing exists while what twelve years left of that big
//            thing still stands in B (the lock keeper's diary in his box on the dry shelf, P3); Carry::Tell says so.
// Verbs:     what the prompt says: OPEN (a gate), PUSH (a crate), TAKE (a paper: it goes to the hands, one thing at a
//            time), GIVE (to a person: he needs the thing in the hands, takes it and the thing opens; anything else he
//            refuses with his line and nothing is lost), READ (a mark, in the moment it stands in: nothing changes
//            but that it has been read, which the guidance and the notebook use; a mark that has been read is in the
//            notebook and claims E no more, so the lantern can be set down beside it).
// Rule:      the causal rule. E at the handle, in A, standing, opens the thing; it opens in A and in B at once (what is
//            done in A leaves its trace in B). Nothing in B opens anything: at the handle in B, E does nothing, except
//            that a mark is read in either moment (in B also a mark of A inside the circle of the lantern). An opening
//            that would put a box of A where the body is, is refused.
// Solid:     the boxes of the state now are solids of their moments (Moments::SetExtra through ApplyTo), so the circle
//            of the lantern treats them as the town's own triangles. A paper and a mark are small things to look at and
//            read, not walls: they are drawn and never solid.
// Drawn:     AddDraw gives each box of the state now as its look (the parts the town file gives it: a crate of planks,
//            a paper written in lines) or, with none, as a turned cube of its material's colour in that moment; the
//            handle of a shut thing glows gold in A (gold means use). The boxes of B of an opened thing carry its trace
//            (Traces). A thing that does not exist yet (`after`) is neither drawn, solid nor in reach.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_things.cpp).
// UNITS: metres. Space: left-handed, +Y up.
#pragma once

#include "scene/Lantern.h" // Traces
#include "scene/Moments.h"
#include "scene/SceneData.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"
#include "scene/Words.h"

#include <cmath>
#include <cstddef>
#include <string>
#include <vector>

namespace dl::town
{
inline constexpr float kHandleReach =
    1.6f; ///< UNITS: metres between the feet and a handle (on the ground plane), for E
/// UNITS: metres from the camera beyond which a thing is drawn as its box and not as its look: a part of a look is a few
/// centimetres (a stroke of chalk is 5 cm), a pixel or less out there, and the looks of the whole island at once fill
/// the table of what is drawn one by one (app/TownSession.h kDrawCapacity) before the figure is put in it
inline constexpr float kLookDistance = 30.0f;

class Things
{
  public:
    enum class Result
    {
        Nothing,     ///< no handle in reach
        Opened,      ///< opened, in A and B
        AlreadyOpen, ///< in reach, but it is open
        OnlyInPast,  ///< in reach in B: nothing done in B changes anything
        Refused,     ///< opening would put a box of A where the body is
        Taken,       ///< a paper taken: it is in the hands (Held)
        HandsFull,   ///< a take with the hands full
        Given,       ///< handed over, and the thing opened (in A and in B)
        NeedsItem,   ///< a give without the thing in the hands: refused, at no cost (Text has his line)
        Read,        ///< a mark read (Text has it)
    };

    /// Builds the solids of every thing in every state and moment. `town` must outlive this.
    void Init(const TownData& town)
    {
        m_town = &town;
        const std::size_t n = town.things.size();
        m_open.assign(n, false);
        m_read.assign(n, false);
        m_after.assign(n, -1);
        m_afterBig.assign(n, false);
        m_bigStands.assign(n, false);
        m_lastRead.clear();
        m_mesh.assign(n * 4, TriMesh{});
        for (std::size_t i = 0; i < n; ++i)
        {
            for (std::size_t k = 0; k < n && !town.things[i].after.empty(); ++k)
            {
                m_after[i] = town.things[k].name == town.things[i].after ? static_cast<int>(k) : m_after[i];
            }
            for (const BigDef& big : town.bigs)
            {
                m_afterBig[i] = m_afterBig[i] || (!town.things[i].after.empty() && big.name == town.things[i].after);
            }
            if (!IsSolid(town.things[i].verb))
            {
                continue; // drawn, never solid
            }
            for (const ThingBox& b : town.things[i].boxes)
            {
                for (int layer = 0; layer < 2; ++layer)
                {
                    if ((b.worlds & (1u << layer)) != 0u)
                    {
                        AddBox(m_mesh[Slot(i, b.state, layer)], b);
                    }
                }
            }
        }
        for (TriMesh& m : m_mesh)
        {
            m.Build();
        }
    }

    std::size_t Count() const
    {
        return m_open.size();
    }
    /// What the hands hold ("" for nothing): one thing at a time.
    const std::string& Held() const
    {
        return m_held;
    }
    /// The line of the last use (a mark read, a thing taken or given, a give refused); "" when there is none.
    const std::string& Text() const
    {
        return m_text;
    }
    bool Open(std::size_t i) const
    {
        return i < m_open.size() && m_open[i];
    }
    /// The 12 triangles of box `b` added to `m` (used by scene/Carry.h too, so that every box of the town is made one way).
    static void AddBoxTo(TriMesh& m, const ThingBox& b)
    {
        AddBox(m, b);
    }

    /// A wall or a thing to push is solid; a paper to take and a mark to read are only seen.
    static bool IsSolid(Verb verb)
    {
        return verb != Verb::Take && verb != Verb::Read;
    }

    /// True when the thing is there at all: it has no `after`, or the thing it comes after is open, or the big thing it
    /// comes after stands in B.
    bool Exists(std::size_t i) const
    {
        if (i >= m_after.size())
        {
            return false;
        }
        if (m_afterBig[i])
        {
            return m_bigStands[i];
        }
        return m_after[i] < 0 || m_open[static_cast<std::size_t>(m_after[i])];
    }

    /// What twelve years left of the big thing named `big` stands in B, or not (scene/Carry.h Tell): every thing that comes
    /// after it exists, or not.
    void SetStanding(const std::string& big, bool stands)
    {
        for (std::size_t i = 0; m_town != nullptr && i < m_afterBig.size(); ++i)
        {
            if (m_afterBig[i] && m_town->things[i].after == big)
            {
                m_bigStands[i] = stands;
            }
        }
    }
    /// True when the mark has been read.
    bool IsRead(std::size_t i) const
    {
        return i < m_read.size() && m_read[i];
    }
    /// Hears the mark `name` from wherever the body is: it is read, and its line is Text(). The question the player is
    /// on (LastRead) stays as it was, since nothing has been looked for yet. The index, or -1 for no such mark.
    int Hear(const std::string& name)
    {
        m_text.clear();
        for (std::size_t i = 0; m_town != nullptr && i < m_town->things.size(); ++i)
        {
            const ThingDef& def = m_town->things[i];
            if (def.verb == Verb::Read && def.name == name)
            {
                m_read[i] = true;
                m_text = def.text;
                return static_cast<int>(i);
            }
        }
        return -1;
    }
    /// The page (the `item`) of the mark read last, or "" when none has been read: the question the player is on.
    const std::string& LastRead() const
    {
        return m_lastRead;
    }

    /// Gives `moments` the solids of the things as they are now.
    void ApplyTo(Moments& moments) const
    {
        for (int layer = 0; layer < 2; ++layer)
        {
            std::vector<const TriMesh*> list;
            for (std::size_t i = 0; i < m_open.size(); ++i)
            {
                if (!Exists(i))
                {
                    continue;
                }
                const TriMesh& m = m_mesh[Slot(i, m_open[i] ? 1 : 0, layer)];
                if (m.TriangleCount() > 0)
                {
                    list.push_back(&m);
                }
            }
            moments.SetExtra(layer, list);
        }
    }

    /// The thing whose handle is nearest to the feet and in reach, or -1.
    int InReach(const Vec3& feet) const
    {
        return Nearest(feet, -1, Circle{});
    }

    /// The same, for the moment `layer` on the screen: a mark is only there in the moment that has a box of it (or, in B,
    /// a box of A that the circle of the lantern holds), and only a mark is used in B.
    int Reachable(const Vec3& feet, int layer, const Circle& circle = Circle{}) const
    {
        return Nearest(feet, layer, circle);
    }

    /// E: uses the thing in reach: in A it opens (a take or a give as its verb says), in B only a mark is read.
    /// `balls` are the centres of the body's balls, `radius` their radius.
    Result Use(const Vec3& feet, const Vec3* balls, int ballCount, float radius, int layer, Moments& moments,
               Traces& traces)
    {
        m_text.clear();
        const int i = Nearest(feet, layer, moments.GetCircle());
        if (i < 0)
        {
            return Result::Nothing;
        }
        const std::size_t k = static_cast<std::size_t>(i);
        const ThingDef& def = m_town->things[k];
        if (def.verb == Verb::Read)
        {
            m_text = def.text;
            m_read[k] = true;
            m_lastRead = def.item;
            return Result::Read;
        }
        if (m_open[k])
        {
            return Result::AlreadyOpen;
        }
        if (layer != 0)
        {
            return Result::OnlyInPast;
        }
        if (def.verb == Verb::Take && !m_held.empty())
        {
            m_text = words::kHandsFull;
            return Result::HandsFull;
        }
        if (def.verb == Verb::Give && m_held != def.item)
        {
            m_text = Part(def.text, 1);
            return Result::NeedsItem;
        }
        const TriMesh& opened = m_mesh[Slot(k, 1, 0)];
        for (int b = 0; b < ballCount && opened.TriangleCount() > 0; ++b)
        {
            Vec3 c = balls[b];
            if (opened.PushOut(c, radius - 0.03f) > 0.005f)
            {
                return Result::Refused;
            }
        }
        m_open[k] = true;
        traces.Changed(i);
        ApplyTo(moments);
        if (def.verb == Verb::Take)
        {
            m_held = def.item;
            m_text = Part(def.text, 0);
            return Result::Taken;
        }
        if (def.verb == Verb::Give)
        {
            m_held.clear();
            m_text = Part(def.text, 0);
            return Result::Given;
        }
        m_text = Part(def.text, 0);
        return Result::Opened;
    }

    /// Every thing shut again, the hands empty (a restart).
    void Reset(Moments& moments, Traces& traces)
    {
        m_held.clear();
        m_text.clear();
        m_lastRead.clear();
        for (std::size_t i = 0; i < m_open.size(); ++i)
        {
            m_open[i] = false;
            m_read[i] = false;
            traces.Undo(static_cast<int>(i));
        }
        ApplyTo(moments);
    }

    /// The things as drawn: each box of the state now, as its look within kLookDistance of `eye` (every look when it
    /// is null) and else in the colour of its material in its moment; the trace on the boxes of B of an opened thing;
    /// the gold handle of a shut thing in A. Returns the new count.
    int AddDraw(scene::SceneObject* out, int count, int capacity, const Traces& traces, const Vec3* eye = nullptr) const
    {
        if (m_town == nullptr || out == nullptr)
        {
            return count;
        }
        for (std::size_t i = 0; i < m_town->things.size(); ++i)
        {
            const ThingDef& t = m_town->things[i];
            if (!Exists(i))
            {
                continue;
            }
            const std::uint8_t state = m_open[i] ? 1 : 0;
            for (const ThingBox& b : t.boxes)
            {
                if (b.state != state)
                {
                    continue;
                }
                for (int layer = 0; layer < 2; ++layer)
                {
                    if ((b.worlds & (1u << layer)) == 0u || count >= capacity)
                    {
                        continue;
                    }
                    const float dx = eye != nullptr ? b.centre.x - eye->x : 0.0f;
                    const float dy = eye != nullptr ? b.centre.y - eye->y : 0.0f;
                    const float dz = eye != nullptr ? b.centre.z - eye->z : 0.0f;
                    if (b.parts.empty() || dx * dx + dy * dy + dz * dz > kLookDistance * kLookDistance)
                    {
                        scene::SceneObject o = Box(b, layer);
                        if (layer == 1 && m_open[i])
                        {
                            traces.Mark(static_cast<int>(i), o);
                        }
                        out[count++] = o;
                        continue;
                    }
                    for (const ThingPart& part : b.parts) // its look: drawn in place of the box, which stays what is solid
                    {
                        if (count >= capacity)
                        {
                            break;
                        }
                        scene::SceneObject o = Part(b, part, layer);
                        if (layer == 1 && m_open[i])
                        {
                            traces.Mark(static_cast<int>(i), o);
                        }
                        out[count++] = o;
                    }
                }
            }
            // gold means use: not a mark (it is read, not used), and not a person who still wants his paper
            const bool gold = t.verb != Verb::Read && (t.verb != Verb::Give || m_held == t.item);
            if (!m_open[i] && gold && count < capacity)
            {
                scene::SceneObject h{};
                h.shape = scene::ShapeKind::Cube;
                h.position[0] = t.handle.x;
                h.position[1] = t.handle.y;
                h.position[2] = t.handle.z;
                h.scale[0] = h.scale[1] = h.scale[2] = 0.22f;
                h.colorSrgb[0] = 0.96f;
                h.colorSrgb[1] = 0.70f;
                h.colorSrgb[2] = 0.26f;
                h.glow = 1.0f;
                h.layerMask = scene::kLayerA;
                out[count++] = h;
            }
        }
        return count;
    }

    /// A part of the look of a box: its place turned with the box (the turn of the model: x' = x cos - z sin,
    /// z' = x sin + z cos) and moved to the centre of the box; its own turn added to the box's.
    static scene::SceneObject Part(const ThingBox& b, const ThingPart& p, int layer)
    {
        scene::SceneObject o{};
        o.shape = p.shape == 1 ? scene::ShapeKind::Sphere : p.shape == 2 ? scene::ShapeKind::Cylinder : scene::ShapeKind::Cube;
        const float c = std::cos(b.yaw);
        const float s = std::sin(b.yaw);
        o.position[0] = b.centre.x + p.at.x * c - p.at.z * s;
        o.position[1] = b.centre.y + p.at.y;
        o.position[2] = b.centre.z + p.at.x * s + p.at.z * c;
        o.scale[0] = p.size.x;
        o.scale[1] = p.size.y;
        o.scale[2] = p.size.z;
        o.tilt = p.tilt;
        for (int k = 0; k < 3; ++k)
        {
            o.colorSrgb[k] = p.colour[k];
        }
        o.glow = p.glow;
        o.shineStrength = 0.08f;
        o.shininess = 16.0f;
        o.layerMask = layer == 0 ? scene::kLayerA : scene::kLayerB;
        o.yaw = -(b.yaw + p.yaw); // as Box: the turn of a SceneObject goes the other way round Y
        return o;
    }

  private:
    const TownData* m_town = nullptr;
    std::string m_held;
    std::string m_text;
    std::string m_lastRead;
    std::vector<bool> m_open;
    std::vector<bool> m_read;
    std::vector<int> m_after; ///< the index of the thing that this one comes after, or -1
    std::vector<bool> m_afterBig;  ///< `after` names a big thing (scene/Carry.h), not a thing
    std::vector<bool> m_bigStands; ///< ... and that big thing stands in B now (SetStanding)
    std::vector<TriMesh> m_mesh; ///< [thing][state][layer]

    /// The thing whose handle is nearest to the feet and in reach; with `layer` 0 or 1 only a thing that is used or read in that
    /// moment counts (-1: any).
    int Nearest(const Vec3& feet, int layer, const Circle& circle) const
    {
        if (m_town == nullptr)
        {
            return -1;
        }
        int best = -1;
        float bestD2 = kHandleReach * kHandleReach;
        for (std::size_t i = 0; i < m_town->things.size(); ++i)
        {
            const ThingDef& t = m_town->things[i];
            const Vec3& h = t.handle;
            const float dx = feet.x - h.x;
            const float dz = feet.z - h.z;
            const float d2 = dx * dx + dz * dz;
            if (d2 > bestD2 || std::fabs(feet.y + 1.0f - h.y) > 1.5f || !Exists(i) || (t.verb == Verb::Read && m_read[i]))
            {
                continue; // (a mark that has been read is in the notebook: E is free again for the lantern)
            }
            if (layer == 1 && t.verb != Verb::Read)
            {
                continue; // nothing in B is used
            }
            if (layer >= 0 && t.verb == Verb::Read && !HasBoxIn(i, layer) &&
                !(layer == 1 && circle.On() && circle.Contains(h) && HasBoxIn(i, 0)))
            {
                continue; // a mark of the other moment is not here (unless the lantern holds A round it)
            }
            best = static_cast<int>(i);
            bestD2 = d2;
        }
        return best;
    }

    bool HasBoxIn(std::size_t thing, int layer) const
    {
        for (const ThingBox& b : m_town->things[thing].boxes)
        {
            if ((b.worlds & (1u << layer)) != 0u)
            {
                return true;
            }
        }
        return false;
    }

    /// Part `n` of a text of parts separated by '|' (the last part again when there is no such part).
    static std::string Part(const std::string& text, int n)
    {
        std::size_t from = 0;
        for (int k = 0; k < n; ++k)
        {
            const std::size_t bar = text.find('|', from);
            if (bar == std::string::npos)
            {
                break;
            }
            from = bar + 1;
        }
        const std::size_t end = text.find('|', from);
        return text.substr(from, end == std::string::npos ? std::string::npos : end - from);
    }

    static std::size_t Slot(std::size_t thing, int state, int layer)
    {
        return thing * 4 + static_cast<std::size_t>(state) * 2 + static_cast<std::size_t>(layer);
    }

    /// The 8 corners of a box (bottom 0..3, top 4..7), turned like the model's rect.
    static void Corners(const ThingBox& b, Vec3 out[8])
    {
        const float c = std::cos(b.yaw);
        const float s = std::sin(b.yaw);
        const float u[4][2] = {
            {-b.half.x, -b.half.z}, {b.half.x, -b.half.z}, {b.half.x, b.half.z}, {-b.half.x, b.half.z}};
        for (int k = 0; k < 4; ++k)
        {
            const float x = b.centre.x + u[k][0] * c - u[k][1] * s;
            const float z = b.centre.z + u[k][0] * s + u[k][1] * c;
            out[k] = {x, b.centre.y - b.half.y, z};
            out[k + 4] = {x, b.centre.y + b.half.y, z};
        }
    }

    static void AddBox(TriMesh& m, const ThingBox& b)
    {
        Vec3 p[8];
        Corners(b, p);
        const int quads[6][4] = {{0, 1, 2, 3}, {4, 5, 6, 7}, {0, 1, 5, 4}, {1, 2, 6, 5}, {2, 3, 7, 6}, {3, 0, 4, 7}};
        for (const auto& q : quads)
        {
            m.Add(p[q[0]], p[q[1]], p[q[2]]);
            m.Add(p[q[0]], p[q[2]], p[q[3]]);
        }
    }

    scene::SceneObject Box(const ThingBox& b, int layer) const
    {
        scene::SceneObject o{};
        o.shape = scene::ShapeKind::Cube;
        o.position[0] = b.centre.x;
        o.position[1] = b.centre.y;
        o.position[2] = b.centre.z;
        o.scale[0] = 2.0f * b.half.x;
        o.scale[1] = 2.0f * b.half.y;
        o.scale[2] = 2.0f * b.half.z;
        const Material& m = m_town->materials[b.material];
        for (int k = 0; k < 3; ++k)
        {
            o.colorSrgb[k] = layer == 0 ? m.a[k] : m.b[k];
        }
        o.shineStrength = 0.08f;
        o.shininess = 16.0f;
        o.layerMask = layer == 0 ? scene::kLayerA : scene::kLayerB;
        // WHY minus: the model turns x toward +z by its angle (rect); a SceneObject's yaw turns the other way round Y
        // (DirectX, left-handed). All the boxes of the model so far have yaw 0; tests/test_things.cpp keeps it so.
        o.yaw = -b.yaw;
        return o;
    }
};
} // namespace dl::town
