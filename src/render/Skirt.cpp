// Skirt.cpp - a skirt whose shape follows from the pose of the legs (render/Skirt.h).
#include "render/Skirt.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <set>
#include <string>

namespace dl
{

namespace
{

struct V3
{
    float x = 0.0f, y = 0.0f, z = 0.0f;
};
V3 operator+(V3 a, V3 b)
{
    return {a.x + b.x, a.y + b.y, a.z + b.z};
}
V3 operator-(V3 a, V3 b)
{
    return {a.x - b.x, a.y - b.y, a.z - b.z};
}
V3 operator*(V3 a, float s)
{
    return {a.x * s, a.y * s, a.z * s};
}
float Dot(V3 a, V3 b)
{
    return a.x * b.x + a.y * b.y + a.z * b.z;
}
V3 Cross(V3 a, V3 b)
{
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
float Length(V3 a)
{
    return std::sqrt(Dot(a, a));
}
V3 Unit(V3 a)
{
    const float l = Length(a);
    return l > 1.0e-9f ? a * (1.0f / l) : V3{0.0f, 1.0f, 0.0f};
}
V3 Lerp(V3 a, V3 b, float t)
{
    return a + (b - a) * t;
}
V3 Get(const std::vector<float>& v, std::size_t i)
{
    return {v[3 * i], v[3 * i + 1], v[3 * i + 2]};
}
void Put(std::vector<float>& v, std::size_t i, V3 a)
{
    v[3 * i] = a.x;
    v[3 * i + 1] = a.y;
    v[3 * i + 2] = a.z;
}
V3 Place(const Affine& a, V3 p)
{
    const float in[3] = {p.x, p.y, p.z};
    float out[3];
    TransformPoint(a, in, out);
    return {out[0], out[1], out[2]};
}
V3 Turned(const Affine& a, V3 v)
{
    return Place(a, v) - Place(a, {});
}
V3 Skinned(const SkinnedVertex& v, const std::vector<Affine>& skin)
{
    float out[3];
    SkinPoint(v, skin, out);
    return {out[0], out[1], out[2]};
}
float Smooth(float from, float to, float v)
{
    const float t = std::clamp((v - from) / (to - from), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

/// A damped spring over `dt` seconds: `off` is how far it stands from its rest and `speed` how fast that changes. `w`: UNITS: radians a second,
/// the beat it would have undamped; `z`: 0 .. 1, the damping, 1 being the least with which it does not swing past its rest.
/// It is the solution of x'' = -w^2 x - 2 z w x' written out: a cosine and a sine of the beat, slowed to w sqrt(1 - z^2), under exp(-z w t), with
/// the shares of the two taken from where it stands and how fast it goes.
/// WHY not steps (speed += force * dt, off += speed * dt): their result depends on dt, so the hem would swing otherwise at 30 frames a second than
/// at 180, and a long frame throws a stiff spring out farther than it stood, more with each. This is right for any dt while the rest stands still.
void Swing(float& off, float& speed, float w, float z, float dt)
{
    const float beat = w * std::sqrt(1.0f - z * z);
    const float fade = std::exp(-z * w * dt);
    const float cosine = std::cos(beat * dt);
    const float sine = std::sin(beat * dt) / beat;
    const float from = off;
    off = fade * (from * cosine + (speed + z * w * from) * sine);
    speed = fade * (speed * cosine - (z * w * speed + w * w * from) * sine);
}

constexpr float kPi = 3.14159265f;
constexpr float kPinned = 0.02f;    ///< a skirt weight under this is the waistband
constexpr std::size_t kWide = 4;   ///< columns to each side over which the way out of the hem is taken
constexpr float kOverKnee = 0.05f; ///< UNITS: metres under the knee from which on a skirt is a long one
constexpr float kAnkles = 0.12f;   ///< UNITS: metres: the body under this is feet, which no skirt reaches
constexpr float kInside = 0.001f;  ///< UNITS: metres the body stays under the cloth where the skirt is tighter than its clearance
constexpr float kNear = 0.012f;    ///< UNITS: metres: half the way from a link of the cage to the next
constexpr float kRound = 0.07f;    ///< UNITS: metres: how round the body is across a column: a thigh's radius
constexpr float kBeside = 0.066f;  ///< UNITS: metres: a vertex further than this from a column's plane is another's
constexpr float kPast = 0.08f;     ///< UNITS: metres past the end of the cloth over which what it would lie on lets go
constexpr float kLetGo = 1.2f;     ///< UNITS: radians less that what lets go asks for
constexpr float kTouch = 0.09f;    ///< UNITS: metres from where a column hangs: a vertex nearer than this asks nothing ..
constexpr float kFull = 0.16f;     ///< .. and one further than this all it needs
constexpr std::size_t kWays = 16;  ///< places down a pleat at which SkirtMesh::way is kept
constexpr float kNone = -1.2f;     ///< UNITS: radians: the angle that asks nothing
constexpr float kSoft = 0.08f;     ///< UNITS: radians: how round a link goes from its own angle to the body's
constexpr float kFall = 0.30f;     ///< UNITS: radians a column: the steepest the cloth beside a lifted column comes down: what a fold lets out
constexpr float kLeast = 6.0f;     ///< columns: and the least way it comes down over, or a small lift is a point in the hem
constexpr int kLevel = 1;          ///< columns to each side lifted as high as the one the body lifts
constexpr float kJump = 0.6f;      ///< UNITS: metres in a frame that are no walk
constexpr float kMostPush = 6.0f;  ///< UNITS: metres a second squared: a landing shakes the hem, no more
constexpr float kWidth = 0.4f;     ///< UNITS: radians to each side of a raised thigh that it lifts whole
constexpr float kMost = 1.55f;     ///< UNITS: radians: what a thigh raised over the waist lifts the skirt to: the rest is its weight
constexpr float kLap = 0.35f;      ///< UNITS: radians more than its bone that a level thigh lifts the skirt by: its flesh lies over the bone ..
constexpr float kCalf = 0.08f;     ///< UNITS: radians: how far a calf stands behind the line from the hip to the ankle, under a long skirt
constexpr float kLapFrom = 0.9f;   ///< .. and from how far raised on
constexpr float kBend = 0.8f;      ///< UNITS: radians a link: the most the cloth bends down past what lifts it
constexpr float kFree = 0.25f;     ///< UNITS: radians the hips may turn a pleat out with no thigh raised toward it
constexpr float kAirSeconds = 0.12f; ///< UNITS: seconds over which the speed the air sees is averaged
constexpr float kCatches = 0.90f;   ///< the part of a wind that gets hold of it: the skirt stands closed and broad before it, where a sleeve is edge on. TUNE: 0.5 .. 1.2
constexpr float kLaid = 0.10f;      ///< UNITS: radians: the most the air lays a long skirt in: the room it has at rest to the shins, which only a step asks for
constexpr float kTwist = 0.30f;     ///< UNITS: radians: the most the hem of a long skirt stands behind the hips in a turn. TUNE: 0.2 .. 0.4
constexpr float kFlares = 0.12f;    ///< UNITS: radians: the most a turn throws it out
constexpr float kTurned = 1.0f;     ///< UNITS: radians in a frame that are no turn
constexpr float kTrails = 0.4f;     ///< the share of the air's press that lifts the hem behind her: the skirt is its own lee there
constexpr std::size_t kBesideColumns = 2; ///< columns to each side that draw one along
constexpr float kThrown = 0.15f;   ///< how much of the speed the body gives a pleat it keeps when it leaves: air holds the rest
constexpr float kGravity = 9.81f;  ///< UNITS: metres a second squared

/// The larger of the two, with the corner between them rounded over about `soft`.
float Larger(float a, float b, float soft)
{
    return 0.5f * (a + b + std::sqrt((a - b) * (a - b) + soft * soft));
}

/// The angles of a row as the cloth round the skirt has them when the body asks for `angle`. A pleat has cloth folded away, so
/// it opens and lets the one beside it hang: a lifted column takes along only those near it. The lift falls off as half a wave,
/// level for kLevel columns first, over as many columns as keep it under kFall; every column takes the highest it is given, and
/// then the mean over kLevel columns to each side. The mean of what is level over its whole width is not lower, so no column
/// ends under what was asked.
void Spread(float* angle, int n)
{
    std::vector<float> lifted(angle, angle + n);
    for (int from = 0; from < n; ++from)
    {
        const float lift = angle[from];
        const float over = std::max(kLeast, 0.5f * kPi * lift / kFall);
        const int wide = std::min(static_cast<int>(over) + kLevel + 1, n / 2 - 1);
        for (int k = -wide; lift > 0.0f && k <= wide; ++k)
        {
            const float past = std::min(static_cast<float>(std::max(0, std::abs(k) - kLevel)) / over, 1.0f);
            float& to = lifted[static_cast<std::size_t>((from + k + n) % n)];
            to = past < 1.0f ? std::max(to, lift * 0.5f * (1.0f + std::cos(kPi * past))) : to;
        }
    }
    for (int c = 0; c < n; ++c)
    {
        float sum = 0.0f;
        for (int k = -kLevel; k <= kLevel; ++k)
        {
            sum += lifted[static_cast<std::size_t>((c + k + n) % n)];
        }
        angle[c] = sum / static_cast<float>(2 * kLevel + 1);
    }
}

/// The surface of the cage at each of its points: the way down its column and the way out.
void Surface(const SkirtMesh& mesh, const std::vector<float>& cage, std::vector<V3>& down, std::vector<V3>& out)
{
    const std::size_t columns = mesh.columns;
    down.resize(cage.size() / 3);
    out.resize(cage.size() / 3);
    for (std::size_t r = 0; r < mesh.rows; ++r)
    {
        for (std::size_t c = 0; c < columns; ++c)
        {
            const std::size_t i = r * columns + c;
            down[i] = Unit(Get(cage, r + 1 < mesh.rows ? i + columns : i) - Get(cage, r > 0 ? i - columns : i));
            const V3 round = Get(cage, r * columns + (c + 1) % columns) - Get(cage, r * columns + (c + columns - 1) % columns);
            out[i] = Unit(Cross(round, down[i]));
        }
    }
}

/// The frame where a drawn vertex hangs: down the cloth, across it, out of it.
void BindFrame(const SkirtBind& b, const std::vector<V3>& down, const std::vector<V3>& out, V3& d, V3& a, V3& n)
{
    d = down[b.point[0]] * b.share[0] + down[b.point[1]] * b.share[1] + down[b.point[2]] * b.share[2];
    n = Unit(out[b.point[0]] * b.share[0] + out[b.point[1]] * b.share[1] + out[b.point[2]] * b.share[2]);
    d = Unit(d - n * Dot(d, n));
    a = Cross(n, d);
}

/// Binds each drawn vertex to the triangle of the cage it is over, along the blend of its corners' normals.
void BindToCage(const SkinModel& model, SkirtMesh& mesh)
{
    std::vector<V3> down;
    std::vector<V3> out;
    Surface(mesh, mesh.rest, down, out);
    std::vector<std::array<std::uint32_t, 3>> cells;
    for (std::uint32_t r = 0; r + 1 < mesh.rows; ++r)
    {
        for (std::uint32_t c = 0; c < mesh.columns; ++c)
        {
            const std::uint32_t a = r * mesh.columns + c;
            const std::uint32_t b = r * mesh.columns + (c + 1) % mesh.columns;
            cells.push_back({a, b, b + mesh.columns});
            cells.push_back({a, b + mesh.columns, a + mesh.columns});
        }
    }
    for (std::uint32_t i = 0; i < mesh.vertexCount; ++i)
    {
        const SkinnedVertex& v = model.vertices[mesh.firstVertex + i];
        const V3 p{v.position[0], v.position[1], v.position[2]};
        SkirtBind best;
        float least = std::numeric_limits<float>::max();
        for (const std::array<std::uint32_t, 3>& corner : cells)
        {
            const V3 a = Get(mesh.rest, corner[0]);
            const V3 e = Get(mesh.rest, corner[1]) - a;
            const V3 f = Get(mesh.rest, corner[2]) - a;
            const float ee = Dot(e, e);
            const float ef = Dot(e, f);
            const float ff = Dot(f, f);
            const float area = ee * ff - ef * ef;
            if (Length(p - a) > 0.12f || area <= 1.0e-16f)
            {
                continue;
            }
            float share[3] = {1.0f / 3.0f, 1.0f / 3.0f, 1.0f / 3.0f};
            float off = 0.0f;
            for (int turn = 0; turn < 6; ++turn)
            {
                const V3 normal = Unit(out[corner[0]] * share[0] + out[corner[1]] * share[1] + out[corner[2]] * share[2]);
                off = Dot(p - a - e * share[1] - f * share[2], normal);
                const V3 q = p - normal * off - a;
                share[1] = (Dot(q, e) * ff - Dot(q, f) * ef) / area;
                share[2] = (Dot(q, f) * ee - Dot(q, e) * ef) / area;
                share[0] = 1.0f - share[1] - share[2];
            }
            const float far = std::fabs(off) + std::max(0.0f, -std::min({share[0], share[1], share[2]}));
            if (far < least)
            {
                least = far;
                std::copy_n(corner.begin(), 3, best.point);
                std::copy_n(share, 3, best.share);
                best.off = off;
            }
        }
        V3 d;
        V3 a;
        V3 n;
        BindFrame(best, down, out, d, a, n);
        const V3 normal{v.normal[0], v.normal[1], v.normal[2]};
        best.normal[0] = Dot(normal, d);
        best.normal[1] = Dot(normal, a);
        best.normal[2] = Dot(normal, n);
        mesh.binds.push_back(best);
    }
}

} // namespace

bool BuildSkirt(const SkinModel& model, const char* springName, SkirtMesh& out, std::string& error)
{
    // the joints the skirt's springs move, and every joint under them (the chains' ends)
    std::vector<char> moved(model.joints.size(), 0);
    for (const SkinSpring& spring : model.springs)
    {
        for (const SkinSpringJoint& joint : spring.joints)
        {
            if (spring.name == springName)
            {
                moved[static_cast<std::size_t>(joint.joint)] = 1;
            }
        }
    }
    for (std::size_t j = 0; j < model.joints.size(); ++j) // parents come first
    {
        const int parent = model.joints[j].parent;
        if (parent >= 0 && moved[static_cast<std::size_t>(parent)] != 0)
        {
            moved[j] = 1;
        }
    }
    const auto weightOf = [&](const SkinnedVertex& v)
    {
        int sum = 0;
        for (int k = 0; k < 4; ++k)
        {
            sum += moved[v.joints[k]] != 0 ? v.weights[k] : 0;
        }
        return static_cast<float>(sum) / 255.0f;
    };
    // the part they carry most of is the skirt; its vertices are one run, which the vertex shader reads from a buffer
    std::size_t skirt = model.parts.size();
    float most = 0.0f;
    for (std::size_t p = 0; p < model.parts.size(); ++p)
    {
        const SkinPart& part = model.parts[p];
        float sum = 0.0f;
        for (std::uint32_t i = part.firstIndex; i < part.firstIndex + part.indexCount; ++i)
        {
            sum += weightOf(model.vertices[model.indices[i]]);
        }
        if (sum > most)
        {
            most = sum;
            skirt = p;
        }
    }
    if (skirt == model.parts.size())
    {
        error = std::string("no part is moved by the springs called ") + springName;
        return false;
    }
    std::set<std::uint32_t> drawn;
    std::set<std::uint32_t> others;
    for (std::size_t p = 0; p < model.parts.size(); ++p)
    {
        const SkinPart& part = model.parts[p];
        for (std::uint32_t i = part.firstIndex; i < part.firstIndex + part.indexCount; ++i)
        {
            (p == skirt ? drawn : others).insert(model.indices[i]);
        }
    }
    SkirtMesh mesh;
    mesh.firstVertex = *drawn.begin();
    mesh.vertexCount = *drawn.rbegin() - *drawn.begin() + 1;
    const auto shared = others.lower_bound(mesh.firstVertex);
    if (drawn.size() != mesh.vertexCount || (shared != others.end() && *shared < mesh.firstVertex + mesh.vertexCount))
    {
        error = "the skirt's vertices are not one run of its own";
        return false;
    }
    const SkinCage& cage = model.cage;
    if (cage.rows < 4 || cage.columns < 8)
    {
        error = "the model has no cage for the skirt (cook it with --skirt)";
        return false;
    }
    mesh.rows = cage.rows;
    mesh.columns = cage.columns;
    mesh.hips = FindJoint(model, "hips");
    if (mesh.hips < 0)
    {
        error = "the model has no hips";
        return false;
    }
    const std::size_t columns = mesh.columns;
    std::vector<V3> at;
    std::uint32_t free = cage.rows;
    for (std::uint32_t i = 0; i < cage.rows * cage.columns; ++i)
    {
        const SkinnedVertex& v = model.vertices[cage.firstVertex + i];
        mesh.cageVertex.push_back(cage.firstVertex + i);
        at.push_back({v.position[0], v.position[1], v.position[2]});
        if (weightOf(v) >= kPinned)
        {
            free = std::min(free, i / cage.columns);
        }
    }
    if (free == 0 || free + 1 >= cage.rows)
    {
        error = "the skirt's cage has no waistband, or nothing under it";
        return false;
    }
    mesh.band = free - 1;
    // each column as a chain in an upright plane
    mesh.length.assign(at.size(), 0.0f);
    mesh.angle.assign(at.size(), 0.0f);
    mesh.aside.assign(at.size(), 0.0f);
    for (std::size_t c = 0; c < columns; ++c)
    {
        // square to the hem there, over a few columns: the hem's own folds do not turn it
        const std::size_t hem = (mesh.rows - 1) * columns;
        const V3 along = at[hem + (c + kWide) % columns] - at[hem + (c + columns - kWide) % columns];
        V3 away = Unit(V3{along.z, 0.0f, -along.x});
        const V3 across = at[hem + c] - at[hem + (c + columns / 2) % columns];
        away = away * (Dot(away, across) < 0.0f ? -1.0f : 1.0f);
        mesh.away.push_back(away.x);
        mesh.away.push_back(away.z);
        for (std::size_t i = free * columns + c; i < at.size(); i += columns)
        {
            const V3 link = at[i] - at[i - columns];
            const float level = Dot(link, away);
            mesh.length[i] = std::hypot(level, link.y);
            mesh.angle[i] = std::atan2(level, -link.y);
            mesh.aside[i] = Dot(link, Cross(V3{0.0f, -1.0f, 0.0f}, away));
        }
        // its shape seen from the waistband: the way to it at each distance
        const V3 from = at[mesh.band * columns + c];
        const V3 end = at[hem + c] - from;
        mesh.reach.push_back(std::hypot(Dot(end, away), end.y));
        for (std::size_t w = 0; w < kWays; ++w)
        {
            const float far = std::max(mesh.reach[c] * static_cast<float>(w) / static_cast<float>(kWays - 1), 0.001f);
            float before = 0.0f;
            V3 there = at[free * columns + c] - from;
            for (std::size_t i = free * columns + c; i < at.size(); i += columns)
            {
                const V3 next = at[i] - from;
                const float reach = std::hypot(Dot(next, away), next.y);
                if (reach >= far || i + columns >= at.size())
                {
                    const V3 last = i >= (free + 1) * columns ? at[i - columns] - from : V3{};
                    const float t = std::clamp((far - before) / std::max(reach - before, 1.0e-6f), 0.0f, 1.0f);
                    there = last + (next - last) * t;
                    break;
                }
                before = reach;
            }
            mesh.way.push_back(std::atan2(Dot(there, away), -there.y));
        }
    }
    // the body under it: what the hips and the thighs carry
    std::vector<char> below(model.joints.size(), 0);
    float lowest = std::numeric_limits<float>::max();
    for (const V3& p : at)
    {
        lowest = std::min(lowest, p.y);
    }
    below[static_cast<std::size_t>(mesh.hips)] = 1;
    for (int side = 0; side < 2; ++side)
    {
        const std::string name = side == 0 ? "left" : "right";
        const int knee = FindJoint(model, (name + "LowerLeg").c_str());
        mesh.thighs[side] = FindJoint(model, (name + "UpperLeg").c_str());
        if (knee < 0 || mesh.thighs[side] < 0)
        {
            error = "the model has no legs";
            return false;
        }
        below[static_cast<std::size_t>(mesh.thighs[side])] = 1;
        const Affine at0 = Inverse(model.joints[static_cast<std::size_t>(mesh.thighs[side])].inverseBind);
        const Affine at1 = Inverse(model.joints[static_cast<std::size_t>(knee)].inverseBind);
        for (int k = 0; k < 3; ++k)
        {
            mesh.along.push_back(at1.m[3][k] - at0.m[3][k]);
        }
        // a shin drawn up behind goes past the hem of a short skirt, not under it
        const int foot = FindJoint(model, (name + "Foot").c_str());
        mesh.isLong = foot >= 0 && lowest < at1.m[3][1] - kOverKnee && (side == 0 || mesh.isLong);
        if (mesh.isLong)
        {
            const Affine at2 = Inverse(model.joints[static_cast<std::size_t>(foot)].inverseBind);
            mesh.shins[side] = knee;
            below[static_cast<std::size_t>(knee)] = 1;
            mesh.hip.insert(mesh.hip.end(), at0.m[3], at0.m[3] + 3);
            mesh.ankle.insert(mesh.ankle.end(), at2.m[3], at2.m[3] + 3);
        }
    }
    float top = 0.0f;
    for (std::size_t c = 0; c < columns; ++c)
    {
        top += at[mesh.band * columns + c].y / static_cast<float>(columns);
    }
    for (const std::uint32_t v : others)
    {
        const SkinnedVertex& b = model.vertices[v];
        int held = 0;
        for (int k = 0; k < 4; ++k)
        {
            held += below[b.joints[k]] != 0 ? b.weights[k] : 0;
        }
        const bool ofCage = v >= cage.firstVertex && v < cage.firstVertex + cage.rows * cage.columns;
        const V3 p{b.position[0], b.position[1], b.position[2]};
        if (ofCage || held <= 127 || p.y > top || p.y < kAnkles)
        {
            continue;
        }
        // how far inside the skirt it is at rest, where the skirt goes past it
        float gap = std::numeric_limits<float>::max();
        for (std::size_t i = (mesh.band + 1) * columns; i < at.size(); ++i)
        {
            const std::size_t c = i % columns;
            const V3 away{mesh.away[2 * c], 0.0f, mesh.away[2 * c + 1]};
            const V3 link = Unit(at[i] - at[i - columns]);
            const V3 q = p - at[i - columns];
            const float along = Dot(q, link);
            if (along > -kNear && along < mesh.length[i] + kNear && std::fabs(Dot(q, Cross(link, away))) < kNear)
            {
                gap = std::min(gap, -Dot(q, Unit(away - link * Dot(away, link))));
            }
        }
        if (gap > -kInside) // what is outside it at rest is worn over it
        {
            mesh.body.push_back(v);
            mesh.gap.push_back(gap - kInside);
        }
    }
    for (const V3& p : at)
    {
        mesh.rest.insert(mesh.rest.end(), {p.x, p.y, p.z});
    }
    BindToCage(model, mesh);
    out = std::move(mesh);
    return true;
}

void RemoveSprings(SkinModel& model, const char* springName)
{
    model.springs.erase(std::remove_if(model.springs.begin(), model.springs.end(),
                                       [springName](const SkinSpring& s) { return s.name == springName; }),
                        model.springs.end());
}

/// `values` of a ring of columns at the place `at`, counted in columns.
static float Between(const float* values, std::size_t columns, float at)
{
    const float whole = std::floor(at);
    const std::size_t a = static_cast<std::size_t>(static_cast<long long>(whole) + static_cast<long long>(columns)) % columns;
    return values[a] + (values[(a + 1) % columns] - values[a]) * (at - whole);
}

void Skirt::Update(const SkirtMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin, const Affine& world,
                   float dt, const SkirtSettings& settings)
{
    const std::size_t columns = mesh.columns;
    const std::size_t count = mesh.cageVertex.size();
    const Affine& hips = skin[static_cast<std::size_t>(mesh.hips)];

    // the body's change of speed in the world, which the cloth holds out against, in the figure's own space
    // (of the middle of the waist: taken at a point of its round, a turn on the spot drew the hem out to one side)
    V3 waist{};
    for (std::size_t c = 0; c < columns; ++c)
    {
        waist = waist + Get(mesh.rest, c) * (1.0f / static_cast<float>(columns));
    }
    const V3 place = Place(world, Place(hips, waist));
    const V3 way = place - V3{m_lastPlace[0], m_lastPlace[1], m_lastPlace[2]};
    const bool fresh = m_angle.size() != count || !(dt > 0.0f) || !(Length(way) < kJump);
    const V3 speed = fresh ? V3{} : way * (1.0f / dt);
    V3 push = fresh ? V3{} : (speed - V3{m_lastSpeed[0], m_lastSpeed[1], m_lastSpeed[2]}) * (-settings.inertia / dt);
    push = push * std::min(1.0f, kMostPush / std::max(Length(push), 1.0e-6f));
    push = {Dot(push, Turned(world, {1.0f, 0.0f, 0.0f})), Dot(push, Turned(world, {0.0f, 1.0f, 0.0f})),
            Dot(push, Turned(world, {0.0f, 0.0f, 1.0f}))};
    // the air she runs into: it lays the front on the thighs, which otherwise stands open over a leg that has gone down
    const float follow = fresh ? 1.0f : 1.0f - std::exp(-dt / kAirSeconds);
    m_air[0] += (speed.x - m_air[0]) * follow;
    m_air[2] += (speed.z - m_air[2]) * follow;
    const V3 blown{wind[0] * kCatches - m_air[0], 0.0f, wind[2] * kCatches - m_air[2]};
    const V3 air = V3{Dot(blown, Turned(world, {1.0f, 0.0f, 0.0f})), 0.0f, Dot(blown, Turned(world, {0.0f, 0.0f, 1.0f}))} * settings.air;
    m_lastPlace[0] = place.x;
    m_lastPlace[1] = place.y;
    m_lastPlace[2] = place.z;
    m_lastSpeed[0] = speed.x;
    m_lastSpeed[1] = speed.y;
    m_lastSpeed[2] = speed.z;
    m_angle.resize(count, 0.0f);
    m_speed.resize(count, 0.0f);

    // the band as the bones have it, and the plane each column hangs in from there
    m_cage.resize(3 * count);
    for (std::size_t i = 0; i < (mesh.band + 1) * columns; ++i)
    {
        Put(m_cage, i, Skinned(model.vertices[mesh.cageVertex[i]], skin));
    }
    const V3 plumb = Unit(Lerp(Unit(Turned(hips, {0.0f, -1.0f, 0.0f})), {0.0f, -1.0f, 0.0f}, settings.hang));
    std::vector<V3> body(mesh.body.size());
    std::vector<V3> facing(mesh.body.size());
    for (std::size_t k = 0; k < body.size(); ++k)
    {
        const SkinnedVertex& v = model.vertices[mesh.body[k]];
        body[k] = Skinned(v, skin);
        const V3 tip{v.position[0] + v.normal[0], v.position[1] + v.normal[1], v.position[2] + v.normal[2]};
        SkinnedVertex moved = v;
        moved.position[0] = tip.x;
        moved.position[1] = tip.y;
        moved.position[2] = tip.z;
        facing[k] = Unit(Skinned(moved, skin) - body[k]);
    }

    // How far the body turns each link of a column out. A vertex asks the cloth that far from the waistband, seen from there, to
    // be as far out as it is. Each link takes the most that is asked at its own distance or further on: the way to a place is the
    // mean of the links before it, all of them turned at least that far, so the place is far enough out. Past the last place the
    // leg asks for, the cloth bends down over it as much as it can (kBend) and hangs: turned whole, a side that the hip
    // touched under the waistband stood out level like a board.
    const std::size_t links = mesh.rows - 1 - mesh.band;
    std::vector<V3> away(columns);
    std::vector<V3> aside(columns);
    std::vector<float> lift(links * columns, kNone);
    std::vector<float> asks(links);
    const float behind = -kRound - settings.clearance; // a vertex so far behind a column cannot ask it to go out: less than this is added to it below
    V3 thigh[2];
    std::vector<V3> legs; // straight from the hip to the ankle, under a long skirt
    for (int side = 0; side < 2; ++side)
    {
        const std::size_t s = static_cast<std::size_t>(side);
        thigh[side] = Unit(Turned(skin[static_cast<std::size_t>(mesh.thighs[side])], Get(mesh.along, s)));
        if (mesh.isLong)
        {
            legs.push_back(Unit(Place(skin[static_cast<std::size_t>(mesh.shins[side])], Get(mesh.ankle, s)) - Place(skin[static_cast<std::size_t>(mesh.thighs[side])], Get(mesh.hip, s))));
        }
    }
    std::vector<V3> ways(thigh, thigh + 2);
    ways.insert(ways.end(), legs.begin(), legs.end());
    for (std::size_t c = 0; c < columns; ++c)
    {
        const V3 level = Turned(hips, {mesh.away[2 * c], 0.0f, mesh.away[2 * c + 1]});
        away[c] = Unit(level - plumb * Dot(level, plumb));
        aside[c] = Cross(plumb, away[c]);
        const V3 from = Get(m_cage, mesh.band * columns + c);
        const float* shape = &mesh.way[c * kWays];
        const float whole = mesh.reach[c];
        std::fill(asks.begin(), asks.end(), kNone);
        for (std::size_t k = 0; k < body.size(); ++k)
        {
            const V3 q = body[k] - from;
            const float off = std::fabs(Dot(q, aside[c]));
            if (off >= kBeside || Dot(q, away[c]) < behind)
            {
                continue;
            }
            const float far = Length(q);
            if (far >= whole + kPast || far <= kTouch)
            {
                continue;
            }
            // out by the clearance, in by what the round of the leg falls off to the side
            // (square to the way there: beside a level thigh the cloth is lower, beside a hanging one further in)
            const V3 there = Unit(q - aside[c] * Dot(q, aside[c]));
            const V3 over = away[c] * Dot(there, plumb) - plumb * Dot(there, away[c]);
            const V3 p = q + facing[k] * std::min(settings.clearance, mesh.gap[k]) -
                         over * (kRound - std::sqrt(kRound * kRound - off * off));
            const float out = Dot(p, away[c]);
            if (out <= 0.0f)
            {
                continue;
            }
            // against the pleat at rest at the same distance; near the waistband and past the hem it asks for less and less
            const float at = std::min(far / whole, 1.0f) * static_cast<float>(kWays - 1);
            const std::size_t a = std::min(static_cast<std::size_t>(at), kWays - 2);
            const float rest = shape[a] + (shape[a + 1] - shape[a]) * (at - static_cast<float>(a));
            const float letGo = std::max(Smooth(whole, whole + kPast, far), 1.0f - Smooth(kTouch, kFull, far));
            std::size_t link = 0;
            for (float end = mesh.length[(mesh.band + 1) * columns + c]; link + 1 < links && end < far; ++link)
            {
                end += mesh.length[(mesh.band + 2 + link) * columns + c];
            }
            asks[link] = std::max(asks[link], std::atan2(out, Dot(p, plumb)) - rest - kLetGo * letGo);
        }
        // no more than the thigh itself is raised toward this side: in the fold of the hip, close to the waistband or over
        // it, the way to a vertex is no longer a way out
        float most = 0.0f;
        for (const V3& t : ways)
        {
            const float raised = std::acos(std::clamp(Dot(t, plumb), -1.0f, 1.0f)) + (mesh.isLong ? kCalf : 0.0f);
            const float toward = std::acos(std::clamp(Dot(Unit(t - plumb * Dot(t, plumb)), away[c]), -1.0f, 1.0f));
            const float over = kLap * Smooth(kLapFrom, kMost, raised); // the lap of a thigh near level lies over its bone
            most = std::max(most, std::min(raised + over, kMost + kLap) * std::cos(std::max(0.0f, toward - kWidth)));
        }
        for (std::size_t k = links - 1; k > 0; --k)
        {
            asks[k - 1] = std::max(asks[k - 1], asks[k]);
        }
        for (std::size_t k = 0; k < links; ++k)
        {
            lift[k * columns + c] = -Larger(-asks[k], -std::max(most, kFree), kSoft);
            if (k > 0)
            {
                lift[k * columns + c] = std::max(lift[k * columns + c], lift[(k - 1) * columns + c] - kBend);
            }
        }
    }
    for (std::size_t k = 0; k < links; ++k)
    {
        Spread(&lift[k * columns], static_cast<int>(columns));
    }

    // each link: toward its own angle, and never under the body's. The links by the waist are held short and fall first, those of
    // the hem last, so a pleat let go bends on its way down and does not come down as a board
    const float w0 = 2.0f * kPi * std::max(settings.swing, 0.1f);
    const float z = std::clamp(settings.damping, 0.05f, 0.99f);
    const float trail = std::clamp(settings.trail, 0.0f, 0.8f);
    const float level = fresh ? 0.0f : 1.0f - std::exp(-std::max(settings.even, 0.0f) * dt);

    // A turn of a long skirt: each ring is a spring about the plumb line and follows the hips late, the hem last. WHY: a pleat only swings in
    // its own plane, which turns with the hips, so a turn on the spot left the whole cloth a rigid cone.
    std::vector<float> twist(links, 0.0f);
    std::vector<float> flare(links, 0.0f);
    if (mesh.isLong)
    {
        const V3 ahead = Turned(world, Turned(hips, {0.0f, 0.0f, 1.0f}));
        const float yaw = std::atan2(ahead.x, ahead.z);
        const float turned = std::remainder(yaw - m_lastYaw, 2.0f * kPi);
        m_lastYaw = yaw;
        if (fresh || m_twist.size() != links || std::fabs(turned) > kTurned)
        {
            m_twist.assign(links, 0.0f);
            m_spin.assign(links, 0.0f);
        }
        else
        {
            for (std::size_t r = 0; r < links; ++r)
            {
                const float hangs = static_cast<float>(r + 1) / static_cast<float>(links);
                const float w = w0 * (1.0f + trail * (1.0f - 2.0f * hangs));
                m_twist[r] -= turned; // the ring stays where it is in the world as the hips turn
                Swing(m_twist[r], m_spin[r], w, z, dt);
                // tanh(x) is nearly x for a small turn and never over 1: a spin on the spot winds the skirt up to kTwist and no farther
                twist[r] = kTwist * std::tanh(m_twist[r] / kTwist) * hangs;
                // what turns is thrown out by the square of its speed, against its weight: tan of the angle = spin^2 * radius / gravity
                flare[r] = kFlares * std::tanh(m_spin[r] * m_spin[r] * Length(Get(mesh.rest, (mesh.band + 1 + r) * columns) - waist) / kGravity / kFlares);
            }
        }
    }
    const float step = 2.0f * kPi / static_cast<float>(columns); // the columns stand close to even
    const V3 first{mesh.away[0], 0.0f, mesh.away[1]};
    const V3 second{mesh.away[2], 0.0f, mesh.away[3]};
    const float order = Cross(first, second).y > 0.0f ? 1.0f : -1.0f;
    std::vector<float> over(columns); // the row's angles over those at rest
    std::vector<float> speeds(columns);
    for (std::size_t r = 0; r < links; ++r)
    {
        const float hangs = static_cast<float>(r + 1) / static_cast<float>(links);
        const float w = w0 * (1.0f + trail * (1.0f - 2.0f * hangs));
        const std::size_t row = (mesh.band + 1 + r) * columns;
        if (twist[r] != 0.0f) // a pleat is over the leg of the place it is turned to
        {
            const std::vector<float> own(&lift[r * columns], &lift[r * columns] + columns);
            for (std::size_t c = 0; c < columns; ++c)
            {
                const float at = static_cast<float>(c) + order * twist[r] / step;
                lift[r * columns + c] = Between(own.data(), columns, at) + Between(&mesh.angle[row], columns, at) - mesh.angle[row + c];
            }
        }
        for (std::size_t c = 0; c < columns; ++c)
        {
            const std::size_t i = row + c;
            const float inward = std::min(Dot(air, away[c]), 0.0f);
            const float pressed = std::max(Dot(air, away[c]), 0.0f) * kTrails + (mesh.isLong ? std::max(inward, -kLaid) : inward) + flare[r];
            const float to = (Dot(push, away[c]) / kGravity + pressed) * hangs;
            float now = std::max(to, lift[r * columns + c]);
            float then = 0.0f;
            if (!fresh && std::isfinite(m_angle[i]) && std::isfinite(m_speed[i]))
            {
                float off = m_angle[i] - to;
                then = m_speed[i];
                Swing(off, then, w, z, dt);
                now = to + off;
            }
            over[c] = now;
            speeds[c] = then;
        }
        for (std::size_t c = 0; c < columns; ++c)
        {
            // the cloth beside it draws a column along: one that a leg let go a moment after the next stood out of the hem as a point
            float mean = 0.0f;
            float drift = 0.0f;
            for (std::size_t k = 0; k <= 2 * kBesideColumns; ++k)
            {
                const std::size_t n = (c + columns + k - kBesideColumns) % columns;
                mean += over[n] / static_cast<float>(2 * kBesideColumns + 1);
                drift += speeds[n] / static_cast<float>(2 * kBesideColumns + 1);
            }
            const std::size_t i = row + c;
            float now = over[c] + (mean - over[c]) * level;
            float then = speeds[c] + (drift - speeds[c]) * level;
            if (now < lift[r * columns + c]) // the body carries it
            {
                const float carried = fresh ? 0.0f : (lift[r * columns + c] - m_angle[i]) / dt;
                then = carried > 0.0f ? carried * kThrown : carried;
                now = lift[r * columns + c];
            }
            m_angle[i] = now;
            m_speed[i] = then;
            const float angle = mesh.angle[i] + now;
            const V3 link = away[c] * std::sin(angle) + plumb * std::cos(angle);
            Put(m_cage, i, Get(m_cage, i - columns) + link * mesh.length[i] + aside[c] * mesh.aside[i]);
        }
    }
    for (std::size_t r = 0; r < links && mesh.isLong; ++r)
    {
        const float axis[3] = {-plumb.x, -plumb.y, -plumb.z};
        const Affine turn = RotationAxis(axis, twist[r]);
        const V3 middle = Place(hips, waist);
        for (std::size_t i = (mesh.band + 1 + r) * columns; i < (mesh.band + 2 + r) * columns; ++i)
        {
            Put(m_cage, i, middle + Turned(turn, Get(m_cage, i) - middle));
        }
    }

    std::vector<V3> down;
    std::vector<V3> out;
    Surface(mesh, m_cage, down, out);
    m_drawn.resize(8 * mesh.binds.size());
    for (std::size_t i = 0; i < mesh.binds.size(); ++i)
    {
        const SkirtBind& b = mesh.binds[i];
        V3 d;
        V3 a;
        V3 n;
        BindFrame(b, down, out, d, a, n);
        const V3 p = Get(m_cage, b.point[0]) * b.share[0] + Get(m_cage, b.point[1]) * b.share[1] +
                     Get(m_cage, b.point[2]) * b.share[2] + n * b.off;
        const V3 normal = Unit(d * b.normal[0] + a * b.normal[1] + n * b.normal[2]);
        const float v[8] = {p.x, p.y, p.z, 1.0f, normal.x, normal.y, normal.z, 0.0f};
        std::copy_n(v, 8, &m_drawn[8 * i]);
    }
}

} // namespace dl
