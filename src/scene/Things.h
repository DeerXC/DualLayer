// Things.h - the things that change in the town (docs/DESIGN.md 3.3, 3.5, 3.6 and 8): a gate opened, a crate pushed
// down a slip, a thing taken and given to a person, a mark read.
// Data:      each thing comes from the model (data/town.dlt, scene/Town.h ThingDef): a handle and boxes, each box in
//            some of the four prop states (scene/SceneData.h) and shut or open, and, for a thing that exists only after another is
//            open, the name of that one (`after`; with a ! before it, for a thing that is there while the other is shut).
// Verbs:     what the prompt says: OPEN (a gate), PUSH (a crate), TAKE (a paper: it goes to the hands, one thing at a
//            time), GIVE (to a person: he needs the thing in the hands, takes it and the thing opens; anything else he
//            refuses with his line and nothing is lost), READ (a mark, in the prop states it stands in: nothing changes
//            but that it has been read, which the notebook uses; a mark that has been read is in the
//            notebook and claims E no more). A thing with no line of text is used by no hand: the day sets it (Set), as the
//            aerial, bent or straight by where the bunting was tied (docs/DESIGN.md 8.8), and the tin box, shut or open (5.1).
// States:    before the storm (noon, the evening, the festival night: scene::kIntact) a thing is used; in the storm night it is
//            only marked. LIMIT: `Open` is one mark for all the states before the storm, so what is opened in the evening is
//            open at noon too; the moment a change was made in is the Day's (scene/Day.h).
// Rule:      the causal rule. E at the handle, before the storm, standing, opens the thing; it opens in the storm night at once as
//            well (what is done before leaves its trace there). Nothing done in the storm night opens anything: at the handle E
//            does nothing there, except that a mark is read in any state. An opening that would put a box where the body is, is
//            refused.
// Push:      a thing to push is not opened by E: it is gripped (scene/Shove.h) and slid by hand, pushed or pulled, a little
//            each frame (Slide, MoveTo). Its movers (the boxes of the shut state that stand where its first box stands: the
//            crate and the stone it leaves in the storm night) move together, so the night has it where the day left it. A heavy
//            thing slides on level ground only: the floor under its corners may differ by kPushSill (a seam between flags),
//            so a tread stops it going up and an edge stops it going down (it is never lost over the quay or down a stair),
//            and a wall stops it. Nothing else bounds it. On its goal (the place of its open state, DESIGN 3.6) it is
//            open and the open state's boxes stand there; slid off it, it is shut again.
// Solid:     the boxes of the state now are solids of their moments (Moments::SetExtra through ApplyTo). A paper and a
//            mark are small things to look at and read, not walls: they are drawn and never solid.
// Drawn:     AddDraw gives each box of the state now as its look (the parts the town file gives it: a crate of planks,
//            a paper written in lines) or, with none, as a turned cube of its material's colour in that moment. A thing
//            that can be used looks like itself, and within reach the prompt of E says its verb (scene/Prompts.h,
//            DESIGN 10.5), in the storm night too, where what was changed by day stands in its own colours with no glow. A thing that
//            does not exist yet (`after`) is neither drawn, solid nor in reach.
// Traces:    how long ago a thing was changed by day (Traces). LIMIT: nothing is drawn from it.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_things.cpp).
// UNITS: metres. Space: left-handed, +Y up.
#pragma once

#include "scene/Moments.h"
#include "scene/Picture.h"
#include "scene/SceneData.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"
#include "scene/Words.h"

#include <array>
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
/// UNITS: metres of a box's largest half extent up to which kLookDistance holds; a bigger box keeps its look farther, in
/// proportion (LookDistance): the bars of a portcullis 5 m high are seen across the harbour, and its box there is a wall
inline constexpr float kLookSpan = 0.5f;
/// UNITS: metres the floor under a pushed thing may lie over or under its bottom, at any corner: a seam or a worn flag, not a tread (0.15 m and
/// more): a heavy thing is not pushed up a stair, nor over an edge
inline constexpr float kPushSill = 0.06f;
/// UNITS: metres the ground of the storm night may lie over or under a mover there (the stone a crate leaves): it is not left over what the storm took
inline constexpr float kPushRuin = 0.8f;
/// UNITS: metres from its goal (on the ground) within which a pushed thing settles onto it (scene/Shove.h): the place is meant, not hit
inline constexpr float kPushNear = 0.3f;

// ---- traces

inline constexpr float kTraceRise = 1.5f; ///< UNITS: seconds a trace takes to come up after its change

class Traces
{
  public:
    static constexpr int kMax = 64;

    /// A thing (its id, from 0 .. kMax - 1) was changed: its trace starts to come up in the storm night.
    void Changed(int id)
    {
        if (id >= 0 && id < kMax && m_age[static_cast<std::size_t>(id)] < 0.0f)
        {
            m_age[static_cast<std::size_t>(id)] = 0.0f;
        }
    }
    /// The thing is as it was again (pulled off its goal): its trace is gone.
    void Undo(int id)
    {
        if (id >= 0 && id < kMax)
        {
            m_age[static_cast<std::size_t>(id)] = -1.0f;
        }
    }
    void Update(float dt)
    {
        for (float& a : m_age)
        {
            if (a >= 0.0f && dt > 0.0f)
            {
                a += dt;
            }
        }
    }
    /// 0 .. 1: how far the trace of `id` has come up.
    float Amount(int id) const
    {
        if (id < 0 || id >= kMax || m_age[static_cast<std::size_t>(id)] < 0.0f)
        {
            return 0.0f;
        }
        const float t = m_age[static_cast<std::size_t>(id)] / kTraceRise;
        return t >= 1.0f ? 1.0f : t * t * (3.0f - 2.0f * t);
    }

  private:
    std::array<float, kMax> m_age = MakeEmpty();

    static std::array<float, kMax> MakeEmpty()
    {
        std::array<float, kMax> a{};
        a.fill(-1.0f);
        return a;
    }
};

class Things
{
  public:
    enum class Result
    {
        Nothing,     ///< no handle in reach
        Opened,      ///< opened, before the storm and in its night
        AlreadyOpen, ///< in reach, but it is open
        OnlyInPast,  ///< in the storm night, where nothing is changed. No thing but a mark is in reach there, so E never gives it
        Refused,     ///< opening would put a box where the body is
        Taken,       ///< a paper taken: it is in the hands (Held)
        HandsFull,   ///< a take with the hands full
        Given,       ///< handed over, and the thing opened
        NeedsItem,   ///< a give without the thing in the hands: refused, at no cost (Text has his line)
        Read,        ///< a mark read (Text has it)
        Grip,        ///< a thing to push, before the storm: it is moved by hand from here (scene/Shove.h), nothing has changed yet
    };

    /// Builds the solids of every thing, shut and open, in every prop state. `town` must outlive this.
    void Init(const TownData& town)
    {
        m_town = &town;
        const std::size_t n = town.things.size();
        m_open.assign(n, false);
        m_fixed.assign(n, false);
        m_read.assign(n, false);
        m_after.assign(n, -1);
        m_afterShut.assign(n, false);
        m_mesh.assign(n * 2 * scene::kStateCount, TriMesh{});
        m_moving.assign(n * scene::kStateCount, TriMesh{});
        m_offset.assign(n, Vec3{});
        m_carried = -1;
        m_goal.assign(n, Vec3{});
        m_mover.assign(n, {});
        m_night = {town.BuildMesh(scene::kNightBroken), town.BuildMesh(scene::kNightMended)};
        for (std::size_t i = 0; i < n; ++i)
        {
            FindMovers(i);
        }
        for (std::size_t i = 0; i < n; ++i)
        {
            const std::string& after = town.things[i].after;
            m_afterShut[i] = !after.empty() && after[0] == '!';
            for (std::size_t k = 0; k < n && !after.empty(); ++k)
            {
                m_after[i] = after.compare(m_afterShut[i] ? 1u : 0u, std::string::npos, town.things[k].name) == 0
                                 ? static_cast<int>(k)
                                 : m_after[i];
            }
            if (!IsSolid(town.things[i].verb))
            {
                continue; // drawn, never solid
            }
            const std::vector<ThingBox>& boxes = town.things[i].boxes;
            for (std::size_t k = 0; k < boxes.size(); ++k)
            {
                for (int state = 0; state < scene::kStateCount; ++state)
                {
                    if (scene::HasState(boxes[k].states, state) && !m_mover[i][k]) // a mover is in m_moving, where it stands now
                    {
                        AddBox(m_mesh[Slot(i, boxes[k].state, state)], boxes[k]);
                    }
                }
            }
            BuildMoving(i);
        }
        for (TriMesh& m : m_mesh)
        {
            m.Build();
        }
    }

    // ---- a thing to push (scene/Shove.h moves it)

    bool IsPush(std::size_t i) const
    {
        return m_town != nullptr && i < m_town->things.size() && m_town->things[i].verb == Verb::Push;
    }
    /// Where the thing stands from where it started (y as the floor took it), or its goal when it is open.
    Vec3 Offset(std::size_t i) const
    {
        return i < m_offset.size() ? m_offset[i] : Vec3{};
    }
    /// From where it started to its goal (x and z; y is the open state's own).
    Vec3 Goal(std::size_t i) const
    {
        return i < m_goal.size() ? m_goal[i] : Vec3{};
    }
    /// The first box of the thing where it stands now (shut state's, moved): the faces the body grips.
    ThingBox Mover(std::size_t i) const
    {
        return Moved(m_town->things[i].boxes.front(), m_offset[i]);
    }
    /// The handle where the thing stands now.
    Vec3 HandleOf(std::size_t i) const
    {
        const Vec3& h = m_town->things[i].handle;
        const Vec3& d = m_offset[i];
        return {h.x + d.x, h.y + d.y, h.z + d.z};
    }
    /// Where a player looks for the thing: what is read is a sheet or a mark, often on a wall a metre behind the handle, which stands in the
    /// room so that nobody reads it through the wall; everything else is at its handle.
    Vec3 SeenAt(std::size_t i) const
    {
        const ThingDef& t = m_town->things[i];
        return t.verb == Verb::Read && !t.boxes.empty() ? t.boxes.front().centre : HandleOf(i);
    }
    /// Whether the thing can stand `by` (x and z) from where it stands: its movers have their floor there (FloorOfMovers), and nothing
    /// that stood before the storm is in their way (MoversFree). On true, `to` is the offset it would have (its height as the
    /// floor there takes it).
    bool Slide(std::size_t i, const Vec3& by, Moments& moments, Vec3& to)
    {
        if (!IsPush(i))
        {
            return false;
        }
        const Vec3& o = m_offset[i];
        to = {o.x + by.x, o.y, o.z + by.z};
        ApplyTo(moments, static_cast<int>(i)); // the town without this thing: what it stands on and runs into
        float rise = 0.0f;
        bool ok = FloorOfMovers(i, to, moments, rise);
        to.y += rise;
        ok = ok && MoversFree(i, to, moments);
        ApplyTo(moments);
        return ok;
    }

    /// The thing is within kPushNear of its goal (on the ground).
    bool NearGoal(std::size_t i) const
    {
        const Vec3& o = m_offset[i];
        const Vec3& g = m_goal[i];
        const float dx = o.x - g.x;
        const float dz = o.z - g.z;
        return dx * dx + dz * dz <= kPushNear * kPushNear;
    }

    /// Moves the thing to `to` (from Slide, or its goal): its movers stand there in every state; on its goal it is open (its trace starts in
    /// the storm night), off it shut. Returns true when this move opened it.
    bool MoveTo(std::size_t i, const Vec3& to, Moments& moments, Traces& traces)
    {
        const bool goal = AtGoal(i, to) && GoalDistance(i, to) <= GoalDistance(i, m_offset[i]); // WHY nearer: a slow pull off the goal is no arrival
        m_offset[i] = goal ? m_goal[i] : to; // on its goal it stands exactly where the plan put it
        const bool opened = goal && !m_open[i];
        if (goal != m_open[i])
        {
            m_open[i] = goal;
            if (goal)
            {
                traces.Changed(static_cast<int>(i));
                m_text = Part(m_town->things[i].text, 0);
            }
            else
            {
                traces.Undo(static_cast<int>(i));
            }
        }
        BuildMoving(i);
        ApplyTo(moments);
        return opened;
    }

    /// Puts the thing on its goal at once, as if it had been pushed there (the route solver and the tests of what follows).
    void PutAtGoal(std::size_t i, Moments& moments, Traces& traces)
    {
        const Vec3 g = m_goal[i];
        MoveTo(i, g, moments, traces);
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
    /// The 12 triangles of box `b` added to `m` (the tests build their walls with it, so that every box is made one way).
    static void AddBoxTo(TriMesh& m, const ThingBox& b)
    {
        AddBox(m, b);
    }

    /// A wall or a thing to push is solid; a paper to take and a mark to read are only seen.
    static bool IsSolid(Verb verb)
    {
        return verb != Verb::Take && verb != Verb::Read;
    }

    /// True when the thing is there at all: it has no `after`, or the thing it comes after is open (with a ! before the
    /// name: is shut, as the log paper with the noise is there while the aerial is bent).
    bool Exists(std::size_t i) const
    {
        if (i >= m_after.size())
        {
            return false;
        }
        return m_after[i] < 0 || m_open[static_cast<std::size_t>(m_after[i])] != m_afterShut[i];
    }

    /// The night's pole: straight when the day mended the aerial (scene/Ties.h AerialBent), bent when it did not.
    static constexpr const char* kNightPole = "aerial night";

    /// Which of the two nights the storm left (docs/DESIGN.md 8.8): the one of a mended aerial while its pole stands straight.
    /// What of the town is in one night only follows it: its solid (ApplyTo) and its picture (render/Models.h SetMended).
    bool Mended() const
    {
        for (std::size_t i = 0; i < m_open.size(); ++i)
        {
            if (m_town->things[i].name == kNightPole)
            {
                return m_open[i];
            }
        }
        return false;
    }

    /// The same by its name; false when the town has none.
    bool IsOpen(const std::string& name) const
    {
        for (std::size_t i = 0; m_town != nullptr && i < m_open.size(); ++i)
        {
            if (m_town->things[i].name == name)
            {
                return m_open[i];
            }
        }
        return false;
    }

    /// True when the mark has been read.
    bool IsRead(std::size_t i) const
    {
        return i < m_read.size() && m_read[i];
    }
    /// Gives `moments` the solids of the things as they are now, and what of the town is solid in this night only (all but thing `except`: a thing to push asks what stands round it).
    void ApplyTo(Moments& moments, int except = -1) const
    {
        for (int state = 0; state < scene::kStateCount; ++state)
        {
            std::vector<const TriMesh*> list;
            for (std::size_t i = 0; i < m_open.size(); ++i)
            {
                if (!Exists(i) || static_cast<int>(i) == except || static_cast<int>(i) == m_carried)
                {
                    continue;
                }
                const TriMesh& m = m_mesh[Slot(i, m_open[i] ? 1 : 0, state)];
                if (m.TriangleCount() > 0)
                {
                    list.push_back(&m);
                }
                const TriMesh& moving = m_moving[MovingSlot(i, state)];
                if (!m_open[i] && moving.TriangleCount() > 0)
                {
                    list.push_back(&moving);
                }
            }
            const TriMesh& night = m_night[Mended() ? 1 : 0];
            if (state == scene::kStateStorm && night.TriangleCount() > 0)
            {
                list.push_back(&night);
            }
            moments.SetExtra(state, list);
        }
    }

    /// The thing whose handle is nearest to the feet and in reach in the prop state on the screen, or -1: a mark is only there in
    /// a state that has a box of it, and only a mark is used in the storm night.
    int Reachable(const Vec3& feet, int state) const
    {
        return Nearest(feet, state);
    }

    /// What the camera shows: a thing outside it is not in reach, for the prompt, for E and for her eyes alike.
    void SeenFrom(const scene::Picture& picture)
    {
        m_picture = picture;
    }

    /// E: uses the thing in reach: before the storm it opens (a take or a give as its verb says), in the storm night only a mark is read.
    /// `balls` are the centres of the body's balls, `radius` their radius.
    Result Use(const Vec3& feet, const Vec3* balls, int ballCount, float radius, int state, Moments& moments,
               Traces& traces)
    {
        m_text.clear();
        const int i = Nearest(feet, state);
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
            return Result::Read;
        }
        if (def.verb == Verb::Push) // gripped and moved by hand (scene/Shove.h), open or not: it can be pulled off its goal again
        {
            return scene::IsIntact(state) ? Result::Grip : Result::OnlyInPast;
        }
        if (m_open[k])
        {
            return Result::AlreadyOpen;
        }
        if (!scene::IsIntact(state))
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
        const TriMesh& opened = m_mesh[Slot(k, 1, state)];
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

    /// The thing of this name done without a hand on it (`--done`, to look at what the storm night makes of it); its index, or -1
    /// when there is no such thing or it is only read. A thing to push stands on its goal.
    int Force(const std::string& name, Moments& moments, Traces& traces)
    {
        for (std::size_t i = 0; m_town != nullptr && i < m_town->things.size(); ++i)
        {
            const Verb verb = m_town->things[i].verb;
            if (m_town->things[i].name == name && (verb != Verb::Read || m_town->things[i].text.empty()))
            {
                if (verb == Verb::Push)
                {
                    PutAtGoal(i, moments, traces);
                    return static_cast<int>(i);
                }
                m_open[i] = true;
                if (!m_town->things[i].text.empty()) // set by the day and not by a hand: it has no trace
                {
                    traces.Changed(static_cast<int>(i));
                }
                ApplyTo(moments);
                return static_cast<int>(i);
            }
        }
        return -1;
    }

    /// Puts the thing of this name into its open or its shut state, as a condition of the day asks (the aerial: scene/Ties.h
    /// AerialBent), with no trace. It may be called every frame: a thing that is so already is left alone. A thing to push
    /// that is set open stands on its goal for good: no hand grips it again. False when there is no such thing.
    bool Set(const std::string& name, bool open, Moments& moments)
    {
        for (std::size_t i = 0; m_town != nullptr && i < m_town->things.size(); ++i)
        {
            if (m_town->things[i].name != name)
            {
                continue;
            }
            m_fixed[i] = open;
            if (m_open[i] != open)
            {
                m_open[i] = open;
                if (IsPush(i))
                {
                    m_offset[i] = open ? m_goal[i] : Vec3{};
                    BuildMoving(i);
                }
                ApplyTo(moments);
            }
            return true;
        }
        return false;
    }

    /// The thing `name` is in her arms with its middle at `at`: drawn there (null: she is not in the picture, nor is it) and solid nowhere ("": none is). What is done with it is
    /// the lines' (scene/Ties.h); here it only leaves its place.
    /// `lean`: how far its foot swings off the plumb along x and z, in radians, round the middle of its top (scene/Swing.h).
    void Carry(const std::string& name, const Vec3* at, Moments& moments, const Vec3& lean = {})
    {
        m_carriedLean = lean;
        int which = -1;
        for (std::size_t i = 0; m_town != nullptr && !name.empty() && i < m_town->things.size(); ++i)
        {
            which = m_town->things[i].name == name ? static_cast<int>(i) : which;
        }
        m_carriedSeen = at != nullptr;
        m_carriedAt = at != nullptr ? *at : m_carriedAt;
        if (which != m_carried)
        {
            m_carried = which;
            ApplyTo(moments);
        }
    }

    /// Set to open, and seen to turn on its hinge for `seconds`. What is solid is the open state at once: nobody walks in a scene.
    bool Swing(const std::string& name, float seconds, Moments& moments)
    {
        for (std::size_t i = 0; m_town != nullptr && i < m_town->things.size(); ++i)
        {
            if (m_town->things[i].name == name && !m_open[i])
            {
                m_swinging = static_cast<int>(i);
                m_swung = 0.0f;
                m_swingRate = 1.0f / std::max(seconds, 0.01f);
            }
        }
        return Set(name, true, moments);
    }

    /// Time for what turns (Swing).
    void Update(float dt)
    {
        m_swung = std::min(1.0f, m_swung + m_swingRate * dt);
        m_swinging = m_swung < 1.0f ? m_swinging : -1;
    }

    /// The leaf `share` (0 .. 1) of the way from its box `shut` to its box `open`. Two places of a stiff body on a floor and the turn
    /// between them leave one point that did not move: the hinge. It lies on the middle line between the two centres, half their
    /// distance times cot(turn / 2) off it, so the town file needs no hinge of its own.
    static ThingBox Swung(const ThingBox& shut, const ThingBox& open, float share)
    {
        ThingBox b = open;
        const float turn = std::remainder(open.yaw - shut.yaw, 6.2831853f);
        const float dx = open.centre.x - shut.centre.x;
        const float dz = open.centre.z - shut.centre.z;
        if (std::fabs(turn) < 0.01f) // no turn, no hinge: it slides
        {
            b.centre = {shut.centre.x + share * dx, shut.centre.y + share * (open.centre.y - shut.centre.y), shut.centre.z + share * dz};
            return b;
        }
        const float off = 0.5f / std::tan(0.5f * turn);
        const float hingeX = shut.centre.x + 0.5f * dx - off * dz;
        const float hingeZ = shut.centre.z + 0.5f * dz + off * dx;
        const float c = std::cos(share * turn);
        const float s = std::sin(share * turn);
        const float x = shut.centre.x - hingeX;
        const float z = shut.centre.z - hingeZ;
        b.yaw = shut.yaw + share * turn;
        b.centre = {hingeX + x * c - z * s, shut.centre.y + share * (open.centre.y - shut.centre.y), hingeZ + x * s + z * c};
        return b;
    }

    /// Every thing shut again, the hands empty: the tests begin again with it.
    void Reset(Moments& moments, Traces& traces)
    {
        m_held.clear();
        m_text.clear();
        for (std::size_t i = 0; i < m_open.size(); ++i)
        {
            m_open[i] = false;
            m_fixed[i] = false;
            m_read[i] = false;
            m_offset[i] = {};
            BuildMoving(i);
            traces.Undo(static_cast<int>(i));
        }
        ApplyTo(moments);
    }

    /// UNITS: metres. How far from the camera box `b` is drawn as its look: kLookDistance, farther for a box bigger than kLookSpan.
    static float LookDistance(const ThingBox& b)
    {
        const float extent = std::fmax(b.half.x, std::fmax(b.half.y, b.half.z));
        return kLookDistance * std::fmax(1.0f, extent / kLookSpan);
    }

    /// The things as drawn: each box of the state now, as its look within LookDistance of `eye` (every look when it
    /// is null) and else in the colour of its material; one object for the states before the storm it is in and one for the storm night, whose colours
    /// differ. The traces draw nothing: a glow on what was changed told the player where to look (docs/DESIGN.md 10.5).
    /// `shown`: the states in the picture (StateBit); what is in none of them takes no place in the table. Returns the new count.
    int AddDraw(scene::SceneObject* out, int count, int capacity, const Traces& /*traces*/, const Vec3* eye = nullptr,
                unsigned shown = scene::kIntact | scene::kStorm) const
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
            const std::uint8_t open = m_open[i] ? 1 : 0;
            for (std::size_t k = 0; k < t.boxes.size(); ++k)
            {
                if (t.boxes[k].state != open)
                {
                    continue;
                }
                // a mover where it stands now; the open state's boxes stand where the plan put them
                ThingBox b = m_mover[i][k] ? Moved(t.boxes[k], m_offset[i]) : m_swinging == static_cast<int>(i) ? OnItsWay(t, k) : t.boxes[k];
                const bool carried = static_cast<int>(i) == m_carried;
                if (carried && !m_carriedSeen)
                {
                    continue;
                }
                b.centre = carried ? m_carriedAt : b.centre;
                for (const unsigned side : {scene::kIntact, scene::kStorm})
                {
                    const unsigned states = carried && side == scene::kStorm ? 0u : b.states & side; // carried before the storm only
                    if ((states & shown) == 0u || count >= capacity)
                    {
                        continue;
                    }
                    const float dx = eye != nullptr ? b.centre.x - eye->x : 0.0f;
                    const float dy = eye != nullptr ? b.centre.y - eye->y : 0.0f;
                    const float dz = eye != nullptr ? b.centre.z - eye->z : 0.0f;
                    const float reach = LookDistance(b);
                    if (b.parts.empty() || dx * dx + dy * dy + dz * dz > reach * reach)
                    {
                        out[count++] = Box(b, states);
                        continue;
                    }
                    for (const ThingPart& part : b.parts) // its look: drawn in place of the box, which stays what is solid
                    {
                        if (count >= capacity)
                        {
                            break;
                        }
                        out[count++] = Part(b, part, states);
                        if (carried)
                        {
                            Lean(out[count - 1], {b.centre.x, b.centre.y + b.half.y, b.centre.z}, m_carriedLean);
                        }
                    }
                }
            }
        }
        return count;
    }

    /// A part of the look of a box: its place turned with the box (the turn of the model: x' = x cos - z sin,
    /// z' = x sin + z cos) and moved to the centre of the box; its own turn added to the box's. In the prop states `states`.
    static scene::SceneObject Part(const ThingBox& b, const ThingPart& p, unsigned states)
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
        o.states = states;
        o.yaw = -(b.yaw + p.yaw); // as Box: the turn of a SceneObject goes the other way round Y
        return o;
    }

    /// Turns a drawn part round `pivot` by the small angles `lean`, whose x and z the foot of what hangs there goes to. The turn is
    /// v + r x v with r = (-lean.z, 0, lean.x): right to half a percent up to 6 degrees. A SceneObject has a tilt and a yaw and no third angle,
    /// so a part keeps its axis and loses a turn round it: nothing is lost on a cylinder or a sphere, which is what a lantern is made of.
    static void Lean(scene::SceneObject& o, const Vec3& pivot, const Vec3& lean)
    {
        if (lean.x == 0.0f && lean.z == 0.0f)
        {
            return;
        }
        const auto turned = [&lean](const Vec3& v) { return Vec3{v.x - lean.x * v.y, v.y + lean.x * v.x + lean.z * v.z, v.z - lean.z * v.y}; };
        const Vec3 at = turned({o.position[0] - pivot.x, o.position[1] - pivot.y, o.position[2] - pivot.z});
        o.position[0] = pivot.x + at.x;
        o.position[1] = pivot.y + at.y;
        o.position[2] = pivot.z + at.z;
        const Vec3 axis = turned({std::sin(o.tilt) * std::sin(o.yaw), std::cos(o.tilt), std::sin(o.tilt) * std::cos(o.yaw)});
        o.tilt = std::atan2(std::hypot(axis.x, axis.z), axis.y);
        o.yaw = std::atan2(axis.x, axis.z);
    }

    /// Whether the thing has a box, so a body to be seen, in the prop state.
    bool HasBoxIn(std::size_t thing, int state) const
    {
        for (const ThingBox& b : m_town->things[thing].boxes)
        {
            if (scene::HasState(b.states, state))
            {
                return true;
            }
        }
        return false;
    }

  private:
    const TownData* m_town = nullptr;
    std::string m_held;
    std::string m_text;
    scene::Picture m_picture; ///< what the camera shows; without a camera (the tests) everything is seen
    std::vector<bool> m_open;
    std::vector<bool> m_fixed; ///< set open by the day (Set)
    std::vector<bool> m_read;
    std::vector<int> m_after; ///< the index of the thing that this one comes after, or -1
    std::vector<bool> m_afterShut; ///< it is there while that thing is shut, and not once it is open
    std::vector<TriMesh> m_mesh; ///< [thing][shut, open][prop state] (Slot), without the movers
    std::array<TriMesh, 2> m_night; ///< [broken, mended]: what of the town is solid in that night only
    std::vector<TriMesh> m_moving; ///< [thing][prop state] (MovingSlot): the movers of a thing to push, where they stand now
    int m_carried = -1;            ///< the thing in her arms (Carry); -1: none
    Vec3 m_carriedAt{};            ///< the middle of it
    bool m_carriedSeen = false;
    Vec3 m_carriedLean{};
    std::vector<Vec3> m_offset;    ///< a thing to push: where it stands from where it started
    std::vector<Vec3> m_goal;      ///< ... and from where it started to its goal
    std::vector<std::vector<bool>> m_mover; ///< [thing][box]: a box that moves with a thing to push

    int m_swinging = -1;      ///< the thing that turns on its hinge now (Swing), or -1
    float m_swung = 1.0f;     ///< 0 .. 1: how far, in time
    float m_swingRate = 1.0f; ///< UNITS: 1 / seconds

    /// Box `k` of the open state of `t`, as far as it has swung from the shut box at its height in the same moment.
    ThingBox OnItsWay(const ThingDef& t, std::size_t k) const
    {
        const ThingBox& open = t.boxes[k];
        for (const ThingBox& shut : t.boxes)
        {
            if (shut.state == 0 && (shut.states & open.states) != 0u && std::fabs(shut.centre.y - open.centre.y) < 0.01f)
            {
                return Swung(shut, open, m_swung * m_swung * (3.0f - 2.0f * m_swung));
            }
        }
        return open;
    }

    /// The movers of a thing to push: the boxes of the shut state that stand where its first box stands; its goal: its first box, shut to
    /// open (the open state's box of the same moments as the first).
    void FindMovers(std::size_t i)
    {
        const std::vector<ThingBox>& boxes = m_town->things[i].boxes;
        m_mover[i].assign(boxes.size(), false);
        if (m_town->things[i].verb != Verb::Push || boxes.empty())
        {
            return;
        }
        const ThingBox& first = boxes.front();
        for (std::size_t k = 0; k < boxes.size(); ++k)
        {
            const ThingBox& b = boxes[k];
            m_mover[i][k] = b.state == 0 && std::fabs(b.centre.x - first.centre.x) < 0.01f && std::fabs(b.centre.z - first.centre.z) < 0.01f;
        }
        for (const ThingBox& b : boxes)
        {
            if (b.state == 1 && (b.states & first.states & scene::kIntact) != 0u)
            {
                m_goal[i] = {b.centre.x - first.centre.x, b.centre.y - first.centre.y, b.centre.z - first.centre.z};
                break;
            }
        }
    }

    void BuildMoving(std::size_t i)
    {
        for (int state = 0; state < scene::kStateCount; ++state)
        {
            TriMesh& m = m_moving[MovingSlot(i, state)];
            m = TriMesh{};
            const std::vector<ThingBox>& boxes = m_town->things[i].boxes;
            for (std::size_t k = 0; k < boxes.size(); ++k)
            {
                if (m_mover[i][k] && scene::HasState(boxes[k].states, state))
                {
                    AddBox(m, Moved(boxes[k], m_offset[i]));
                }
            }
            m.Build();
        }
    }

    static ThingBox Moved(const ThingBox& b, const Vec3& d)
    {
        ThingBox m = b;
        m.centre = {b.centre.x + d.x, b.centre.y + d.y, b.centre.z + d.z};
        return m;
    }

    /// UNITS: metres on the ground from the offset `to` to the goal.
    float GoalDistance(std::size_t i, const Vec3& to) const
    {
        return std::hypot(to.x - m_goal[i].x, to.z - m_goal[i].z);
    }

    /// The offset `to` is the goal's place on the ground (x and z: the height is the floor's).
    bool AtGoal(std::size_t i, const Vec3& to) const
    {
        const Vec3& g = m_goal[i];
        return std::fabs(to.x - g.x) < 0.01f && std::fabs(to.z - g.z) < 0.01f;
    }

    /// Each mover of thing `i`, moved to the offset `to`, has a floor in each state it is in: before the storm level ground within
    /// kPushSill of its bottom (no tread up, no edge down) with nothing in its way; in the storm night ground within kPushRuin
    /// under it, or rubble round it. `rise`: how far the floor lifts the thing.
    bool FloorOfMovers(std::size_t i, const Vec3& to, const Moments& moments, float& rise) const
    {
        const std::vector<ThingBox>& boxes = m_town->things[i].boxes;
        bool carried = false; // `rise` is known
        for (std::size_t k = 0; k < boxes.size(); ++k)
        {
            if (!m_mover[i][k])
            {
                continue;
            }
            const ThingBox box = Moved(boxes[k], to);
            for (int state = 0; state < scene::kStateCount; ++state)
            {
                if (!scene::HasState(box.states, state))
                {
                    continue;
                }
                const bool intact = scene::IsIntact(state);
                const float below = intact ? kPushSill : kPushRuin;
                const float over = intact ? kPushSill : 2.0f * box.half.y;
                float r = 0.0f;
                if ((intact && !NothingInTheWay(box, moments, state, over)) || !FloorUnderBox(box, moments, state, below, over, r))
                {
                    return false;
                }
                if (intact && !carried)
                {
                    rise = r; // the floor before the storm carries the thing; that of the night only has to be there
                    carried = true;
                }
            }
        }
        return true;
    }

    /// Nothing solid before the storm stands in a mover of thing `i` moved to the offset `to`.
    bool MoversFree(std::size_t i, const Vec3& to, const Moments& moments) const
    {
        const std::vector<ThingBox>& boxes = m_town->things[i].boxes;
        for (std::size_t k = 0; k < boxes.size(); ++k)
        {
            for (int state = 0; state < scene::kStateCount; ++state)
            {
                if (m_mover[i][k] && scene::IsIntact(state) && scene::HasState(boxes[k].states, state) &&
                    !Free(Moved(boxes[k], to), moments, state))
                {
                    return false;
                }
            }
        }
        return true;
    }

    // The nine places a box is asked about the floor at, by (ku, kv) from -1 to 1: its middle, its corners and the middles of its sides,
    // as a part of the way out.
    static constexpr float kFloorPart = 0.85f; ///< for the floor: a little further in, as the ground's grid rounds the edge of a way
    static constexpr float kSidePart = 0.97f;  ///< for what it would run into
    static Vec3 PlaceUnder(const ThingBox& b, int ku, int kv, float part)
    {
        const float c = std::cos(b.yaw);
        const float s = std::sin(b.yaw);
        const float u = b.half.x * static_cast<float>(ku);
        const float v = b.half.z * static_cast<float>(kv);
        return {b.centre.x + part * (u * c - v * s), b.centre.y - b.half.y, b.centre.z + part * (u * s + v * c)};
    }

    /// Box `b` has the floor of `state` under each of its nine places, from `below` under its bottom to `over` over it.
    /// `rise`: how far the highest of them is over its bottom (it stands on that one).
    static bool FloorUnderBox(const ThingBox& b, const Moments& moments, int state, float below, float over, float& rise)
    {
        const float bottom = b.centre.y - b.half.y;
        float hi = -1.0e9f;
        for (int ku = -1; ku <= 1; ++ku)
        {
            for (int kv = -1; kv <= 1; ++kv)
            {
                const Vec3 at = PlaceUnder(b, ku, kv, kFloorPart);
                float y = 0.0f;
                if (!moments.FloorAt(at.x, at.z, bottom + over, bottom - below, state, y))
                {
                    return false;
                }
                hi = std::fmax(hi, y);
            }
        }
        rise = hi - bottom;
        return true;
    }

    /// No floor of `state` lies inside box `b` more than `over` over its bottom: a tread or a kerb it would run into, which the
    /// round balls of Free miss at the corners.
    static bool NothingInTheWay(const ThingBox& b, const Moments& moments, int state, float over)
    {
        const float bottom = b.centre.y - b.half.y;
        const float top = b.centre.y + b.half.y;
        for (int ku = -1; ku <= 1; ++ku)
        {
            for (int kv = -1; kv <= 1; ++kv)
            {
                const Vec3 at = PlaceUnder(b, ku, kv, kSidePart);
                float y = 0.0f;
                if (moments.FloorAt(at.x, at.z, top, bottom + over, state, y))
                {
                    return false;
                }
            }
        }
        return true;
    }

    static constexpr float kFreeSide = 0.01f;   ///< UNITS: metres: the balls of Free stop this short of the sides of the box,
    static constexpr float kFreeTop = 0.03f;    ///< UNITS: metres: of its top
    static constexpr float kFreeBottom = 0.08f; ///< UNITS: metres: and of its bottom, which is on the floor

    /// Nothing solid of `state` stands in box `b`: balls that fill it touch nothing.
    static bool Free(const ThingBox& b, const Moments& moments, int state)
    {
        const float r = std::fmax(0.08f, std::fmin(0.2f, std::fmin(std::fmin(b.half.x, b.half.z), b.half.y) - 0.04f));
        const float c = std::cos(b.yaw);
        const float s = std::sin(b.yaw);
        for (float u : BallRow(b.half.x, r, kFreeSide, kFreeSide))
        {
            for (float v : BallRow(b.half.z, r, kFreeSide, kFreeSide))
            {
                for (float w : BallRow(b.half.y, r, kFreeBottom, kFreeTop))
                {
                    Vec3 ball{b.centre.x + u * c - v * s, b.centre.y + w, b.centre.z + u * s + v * c};
                    if (moments.PushOut(ball, r, state) > 0.01f)
                    {
                        return false;
                    }
                }
            }
        }
        return true;
    }

    /// The centres of the balls of radius `r` along one axis of a box, no more than `r` apart, from its middle: the first and the last end
    /// `lowCut` and `highCut` inside its ends at -`half` and `half`. One in the middle when there is no room for two.
    static std::vector<float> BallRow(float half, float r, float lowCut, float highCut)
    {
        std::vector<float> out;
        const float a = -half + lowCut + r;
        const float z = half - highCut - r;
        const int n = z > a ? static_cast<int>(std::ceil((z - a) / r)) : 0;
        for (int k = 0; k <= n; ++k)
        {
            out.push_back(n == 0 ? 0.5f * (a + z) : a + (z - a) * static_cast<float>(k) / static_cast<float>(n));
        }
        return out;
    }

    /// The thing whose handle is nearest to the feet and in reach; only a thing that is used or read in the prop state
    /// `state` counts.
    int Nearest(const Vec3& feet, int state) const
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
            const Vec3 h = HandleOf(i);
            const float dx = feet.x - h.x;
            const float dz = feet.z - h.z;
            const float d2 = dx * dx + dz * dz;
            if (d2 > bestD2 || std::fabs(feet.y + 1.0f - h.y) > 1.5f || !Exists(i) || (t.verb == Verb::Read && m_read[i]))
            {
                continue; // (a mark that has been read is in the notebook: E is free again)
            }
            if (!m_picture.Holds(SeenAt(i)))
            {
                continue; // out of the picture
            }
            if (t.text.empty())
            {
                continue; // no line to say: no hand uses it, the day sets it (Set)
            }
            if (t.verb == Verb::Push && m_fixed[i])
            {
                continue; // it holds what it was pushed under
            }
            if (state == scene::kStateStorm && t.verb != Verb::Read)
            {
                continue; // nothing in the storm night is used
            }
            if (t.verb == Verb::Read && !HasBoxIn(i, state))
            {
                continue; // a mark of another state is not here
            }
            best = static_cast<int>(i);
            bestD2 = d2;
        }
        return best;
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

    /// The place in m_mesh of a thing, shut (open 0) or open (1), in a prop state.
    static std::size_t Slot(std::size_t thing, int open, int state)
    {
        return (thing * 2 + static_cast<std::size_t>(open)) * scene::kStateCount + static_cast<std::size_t>(state);
    }
    /// The place in m_moving of the movers of a thing in a prop state.
    static std::size_t MovingSlot(std::size_t thing, int state)
    {
        return thing * scene::kStateCount + static_cast<std::size_t>(state);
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

    /// The box as a cube, in the prop states `states` (some before the storm, or the storm night).
    scene::SceneObject Box(const ThingBox& b, unsigned states) const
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
            o.colorSrgb[k] = states == scene::kStorm ? m.b[k] : m.a[k];
        }
        o.shineStrength = 0.08f;
        o.shininess = 16.0f;
        o.states = states;
        // WHY minus: the model turns x toward +z by its angle (rect); a SceneObject's yaw turns the other way round Y
        // (DirectX, left-handed). All the boxes of the model so far have yaw 0; tests/test_things.cpp keeps it so.
        o.yaw = -b.yaw;
        return o;
    }
};
} // namespace dl::town
