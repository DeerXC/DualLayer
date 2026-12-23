// Cloth.cpp - the skirt as XPBD cloth (see Cloth.h for the step and the constraints).

#include "render/Cloth.h"

#include <algorithm>
#include <cmath>
#include <functional>
#include <limits>
#include <map>
#include <queue>
#include <set>
#include <tuple>
#include <utility>

namespace dl
{
namespace
{

struct V3
{
    float x = 0.0f;
    float y = 0.0f;
    float z = 0.0f;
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

V3 Get(const std::vector<float>& v, std::size_t i)
{
    return {v[3 * i], v[3 * i + 1], v[3 * i + 2]};
}

void Put(std::vector<float>& v, std::size_t i, V3 p)
{
    v[3 * i] = p.x;
    v[3 * i + 1] = p.y;
    v[3 * i + 2] = p.z;
}

V3 Lerp(V3 a, V3 b, float t)
{
    return a + (b - a) * t;
}

/// p * a for a point (w = 1) and for a direction (w = 0).
V3 PointBy(const Affine& a, V3 p)
{
    const float in[3] = {p.x, p.y, p.z};
    float out[3];
    TransformPoint(a, in, out);
    return {out[0], out[1], out[2]};
}

V3 DirectionBy(const Affine& a, V3 d)
{
    return {d.x * a.m[0][0] + d.y * a.m[1][0] + d.z * a.m[2][0], d.x * a.m[0][1] + d.y * a.m[1][1] + d.z * a.m[2][1],
            d.x * a.m[0][2] + d.y * a.m[1][2] + d.z * a.m[2][2]};
}

constexpr float kUnderDepth = 0.05f;   ///< metres: how deep under a particle a body vertex is looked for
constexpr float kUnderAbove = 0.01f;   ///< metres: or how far over it, where the body already pokes out at rest
constexpr float kUnderAside = 0.015f;  ///< metres: how far from the particle's inward line
constexpr float kUnderFacing = 0.3f;   ///< the least cosine between the body's normal and the particle's
constexpr float kPinnedWeight = 0.02f;        ///< a particle with less skirt weight is the waist band: pinned
constexpr float kCeiling = 0.01f;            ///< metres over the waist the cloth may lie, as a lap does ..
constexpr float kCeilingPull = 0.6f;         ///< .. and how much of what is over that a substep takes back
constexpr float kPressed = 0.6f;              ///< of its width at rest: the closest the pleats press together
constexpr float kLapSlide = 0.10f;            ///< UNITS: metres the lap's cloth is drawn down a thigh raised level
constexpr float kLapHangs = -0.8f;            ///< the thigh's way up (its sine) from which it counts as raised
constexpr float kLapSide = 0.05f;             ///< UNITS: metres each way of the middle where one leg's share fades
constexpr float kLapFront = 0.08f;            ///< UNITS: metres before and behind the hips where the lap's share fades
constexpr float kFrameSeconds = 1.0f / 60.0f; ///< the substeps count in this time ([cloth] substeps)

/// The capsules: (from joint, to joint, the joint whose VRM colliders give the radius, the radius without them).
/// The thighs as VRoid's leg colliders (three balls of 7.8 cm along the upper leg); the forearm and the hand by their
/// largest ball (3.4 and 2.9 cm), stretched to the next joint so that the fingers are covered too.
struct CapsuleOf
{
    const char* from;
    const char* to;
    const char* sized;
    float radius;
    float lap = 0.0f; // a thigh: the side of the lap it lifts, -1 the left (at -x), 1 the right
};
constexpr CapsuleOf kCapsules[] = {
    {"leftUpperLeg", "leftLowerLeg", "leftUpperLeg", 0.078f, -1.0f},
    {"rightUpperLeg", "rightLowerLeg", "rightUpperLeg", 0.078f, 1.0f},
    {"leftLowerArm", "leftHand", "leftLowerArm", 0.034f},
    {"rightLowerArm", "rightHand", "rightLowerArm", 0.034f},
    {"leftHand", "leftMiddleDistal", "leftHand", 0.029f},
    {"rightHand", "rightMiddleDistal", "rightHand", 0.029f},
    {"camera", "cameraFoot", "camera", 0.036f}, // what she carries at the hip (tools/skin/carry.py)
};

/// One XPBD distance constraint, |x_a - x_b| = rest (or from `least` to `rest` when `atMost`), one pass with lambda 0.
void SolveLink(std::vector<float>& x, const std::vector<float>& w, const ClothLink& link, float alphaTilde, bool atMost)
{
    const V3 a = Get(x, link.a);
    const V3 b = Get(x, link.b);
    const V3 d = a - b;
    const float length = Length(d);
    const float wa = w[link.a];
    const float wb = w[link.b];
    if (length < 1.0e-9f || wa + wb <= 0.0f)
    {
        return;
    }
    float c = length - link.rest;
    if (atMost && c <= 0.0f)
    {
        c = length - link.least;
        if (c >= 0.0f)
        {
            return;
        }
    }
    const float dlambda = -c / (wa + wb + alphaTilde);
    const V3 n = d * (1.0f / length);
    if (wa > 0.0f) // a pinned end is never written (the GPU's attachments share their anchors)
    {
        Put(x, link.a, a + n * (wa * dlambda));
    }
    if (wb > 0.0f)
    {
        Put(x, link.b, b - n * (wb * dlambda));
    }
}

V3 Unit(V3 a)
{
    const float l = Length(a);
    return l > 1.0e-12f ? a * (1.0f / l) : V3{0.0f, 0.0f, 0.0f};
}

/// The turn that takes unit `from` to unit `to`, applied to `v` (TurnNormal). Rodrigues with k = from x to and
/// c = from . to: v c + k x v + k (k . v) / (1 + c). Nearly opposite, k is too short to say the axis: the axis is then
/// the unit one square to `from` (v's part square to it, or any), turned by the angle of c: v c + (u x v) s + u (u . v)
/// (1 - c), s = sqrt(1 - c c). A zero `from` or `to` (a fan of triangles with no area) leaves `v` as it is.
V3 TurnLike(V3 from, V3 to, V3 v)
{
    if (Dot(from, from) < 0.25f || Dot(to, to) < 0.25f)
    {
        return v;
    }
    const float c = Dot(from, to);
    if (c >= -0.99f)
    {
        const V3 k = Cross(from, to);
        return v * c + Cross(k, v) + k * (Dot(k, v) / (1.0f + c));
    }
    V3 axis = Cross(from, to);
    if (Length(axis) < 1.0e-4f)
    {
        axis = v - from * Dot(v, from);
    }
    if (Length(axis) < 1.0e-4f)
    {
        axis = Cross(from, std::fabs(from.x) < 0.9f ? V3{1.0f, 0.0f, 0.0f} : V3{0.0f, 1.0f, 0.0f});
    }
    const V3 u = Unit(axis);
    const float s = std::sqrt(std::max(0.0f, 1.0f - c * c));
    return v * c + Cross(u, v) * s + u * (Dot(u, v) * (1.0f - c));
}

/// A vertex's normal as the bones turn it: the blend of its four turns, as the vertex shader makes it.
V3 SkinNormal(const SkinnedVertex& vertex, const std::vector<Affine>& skin)
{
    float blend[3][3] = {};
    for (int k = 0; k < 4; ++k)
    {
        const float w = static_cast<float>(vertex.weights[k]) / 255.0f;
        const Affine& s = skin[vertex.joints[k]];
        for (int r = 0; r < 3; ++r)
        {
            for (int c = 0; c < 3; ++c)
            {
                blend[r][c] += s.m[r][c] * w;
            }
        }
    }
    const float* n = vertex.normal;
    return Unit(V3{n[0] * blend[0][0] + n[1] * blend[1][0] + n[2] * blend[2][0],
                   n[0] * blend[0][1] + n[1] * blend[1][1] + n[2] * blend[2][1],
                   n[0] * blend[0][2] + n[1] * blend[1][2] + n[2] * blend[2][2]});
}

/// Per particle the unit normal of the surface: the sum of its triangles', each as long as its area is large.
std::vector<V3> SurfaceNormals(const std::vector<std::uint32_t>& triangles, const std::vector<float>& x, std::size_t n)
{
    std::vector<V3> sum(n);
    for (std::size_t t = 0; t + 2 < triangles.size(); t += 3)
    {
        const V3 a = Get(x, triangles[t]);
        const V3 normal = Cross(Get(x, triangles[t + 1]) - a, Get(x, triangles[t + 2]) - a);
        for (int k = 0; k < 3; ++k)
        {
            sum[triangles[t + k]] = sum[triangles[t + k]] + normal;
        }
    }
    for (V3& normal : sum)
    {
        normal = Unit(normal);
    }
    return sum;
}

/// Hangs every drawn vertex on the cage: on the triangle that has it on a normal blended by the same weights as the place that
/// normal starts from (found in a few turns: the weights of the foot, the normal there, the foot again), the nearest such.
void BindToCage(const SkinModel& model, ClothMesh& mesh)
{
    const std::vector<float> rest = SmoothCage(mesh, mesh.rest);
    const std::vector<V3> normals = SurfaceNormals(mesh.triangles, rest, mesh.skinVertex.size());
    for (std::uint32_t i = 0; i < mesh.vertexCount; ++i)
    {
        const float* place = model.vertices[mesh.firstVertex + i].position;
        const V3 p{place[0], place[1], place[2]};
        ClothBind best;
        float least = std::numeric_limits<float>::max();
        for (std::size_t t = 0; t + 2 < mesh.triangles.size(); t += 3)
        {
            const std::uint32_t* corner = &mesh.triangles[t];
            const V3 a = Get(rest, corner[0]);
            const V3 e = Get(rest, corner[1]) - a;
            const V3 f = Get(rest, corner[2]) - a;
            if (Length(p - a) > 3.0f * std::max(Length(e), Length(f)))
            {
                continue;
            }
            const float ee = Dot(e, e), ef = Dot(e, f), ff = Dot(f, f);
            const float area = ee * ff - ef * ef;
            if (area <= 1.0e-16f)
            {
                continue;
            }
            float share[3] = {1.0f / 3.0f, 1.0f / 3.0f, 1.0f / 3.0f};
            float off = 0.0f;
            for (int turn = 0; turn < 6; ++turn)
            {
                const V3 normal = Unit(normals[corner[0]] * share[0] + normals[corner[1]] * share[1] +
                                       normals[corner[2]] * share[2]);
                off = Dot(p - a - e * share[1] - f * share[2], normal);
                const V3 q = p - normal * off - a;
                share[1] = (Dot(q, e) * ff - Dot(q, f) * ef) / area;
                share[2] = (Dot(q, f) * ee - Dot(q, e) * ef) / area;
                share[0] = 1.0f - share[1] - share[2];
            }
            const float outside = std::max(0.0f, -std::min({share[0], share[1], share[2]}));
            const float far = std::fabs(off) + outside;
            if (far < least)
            {
                least = far;
                for (int k = 0; k < 3; ++k)
                {
                    best.particle[k] = corner[k];
                    best.share[k] = share[k];
                }
                best.off = off;
            }
        }
        mesh.binds.push_back(best);
    }
}

} // namespace

std::vector<float> SmoothCage(const ClothMesh& mesh, const std::vector<float>& x)
{
    const std::size_t n = mesh.skinVertex.size();
    const std::size_t columns = mesh.columns;
    std::vector<float> now = x;
    std::vector<float> before;
    for (int pass = 0; pass < kSmoothPasses; ++pass)
    {
        before = now;
        for (std::size_t i = 0; i < n; ++i)
        {
            if (mesh.inverseMass[i] <= 0.0f)
            {
                continue;
            }
            const std::size_t row = i / columns * columns;
            const std::size_t c = i - row;
            V3 middle = (Get(before, row + (c + 1) % columns) + Get(before, row + (c + columns - 1) % columns)) * 0.5f;
            if (row > 0 && i + columns < n)
            {
                middle = (middle + (Get(before, i - columns) + Get(before, i + columns)) * 0.5f) * 0.5f;
            }
            Put(now, i, Lerp(Get(before, i), middle, 0.5f));
        }
    }
    return now;
}

void ColourLinks(std::vector<ClothLink>& links, std::vector<std::uint32_t>& starts)
{
    std::vector<std::vector<ClothLink>> colours;
    std::vector<std::set<std::uint32_t>> used;
    for (const ClothLink& link : links)
    {
        std::size_t c = 0;
        while (c < colours.size() && (used[c].count(link.a) != 0 || used[c].count(link.b) != 0))
        {
            ++c;
        }
        if (c == colours.size())
        {
            colours.emplace_back();
            used.emplace_back();
        }
        colours[c].push_back(link);
        used[c].insert(link.a);
        used[c].insert(link.b);
    }
    links.clear();
    starts.clear();
    for (const std::vector<ClothLink>& colour : colours)
    {
        starts.push_back(static_cast<std::uint32_t>(links.size()));
        links.insert(links.end(), colour.begin(), colour.end());
    }
    starts.push_back(static_cast<std::uint32_t>(links.size()));
}

bool BuildSkirt(const SkinModel& model, const char* springName, ClothMesh& out, std::string& error)
{
    // the joints the skirt's springs move, and every joint under them (the chains' ends)
    std::vector<char> skirtJoint(model.joints.size(), 0);
    for (const SkinSpring& spring : model.springs)
    {
        if (spring.name != springName)
        {
            continue;
        }
        for (const SkinSpringJoint& sj : spring.joints)
        {
            skirtJoint[static_cast<std::size_t>(sj.joint)] = 1;
        }
    }
    for (std::size_t j = 0; j < model.joints.size(); ++j) // parents come first
    {
        const int parent = model.joints[j].parent;
        if (parent >= 0 && skirtJoint[static_cast<std::size_t>(parent)] != 0)
        {
            skirtJoint[j] = 1;
        }
    }
    const auto weightOf = [&](const SkinnedVertex& v)
    {
        int sum = 0;
        for (int k = 0; k < 4; ++k)
        {
            sum += skirtJoint[v.joints[k]] != 0 ? v.weights[k] : 0;
        }
        return static_cast<float>(sum) / 255.0f;
    };
    // the part the skirt's joints carry most of
    int best = -1;
    float bestWeight = 0.0f;
    for (std::size_t p = 0; p < model.parts.size(); ++p)
    {
        const SkinPart& part = model.parts[p];
        float sum = 0.0f;
        for (std::uint32_t i = part.firstIndex; i < part.firstIndex + part.indexCount; ++i)
        {
            sum += weightOf(model.vertices[model.indices[i]]);
        }
        if (sum > bestWeight)
        {
            bestWeight = sum;
            best = static_cast<int>(p);
        }
    }
    if (best < 0)
    {
        error = std::string("no part is moved by the springs called ") + springName;
        return false;
    }
    const SkinPart& part = model.parts[static_cast<std::size_t>(best)];
    std::uint32_t low = std::numeric_limits<std::uint32_t>::max();
    std::uint32_t high = 0;
    std::set<std::uint32_t> usedVertices;
    for (std::uint32_t i = part.firstIndex; i < part.firstIndex + part.indexCount; ++i)
    {
        low = std::min(low, model.indices[i]);
        high = std::max(high, model.indices[i]);
        usedVertices.insert(model.indices[i]);
    }
    if (usedVertices.size() != high - low + 1)
    {
        error = "the skirt's vertices are not one run";
        return false;
    }
    for (std::size_t p = 0; p < model.parts.size(); ++p)
    {
        const SkinPart& other = model.parts[p];
        for (std::uint32_t i = other.firstIndex; i < other.firstIndex + other.indexCount && p != std::size_t(best); ++i)
        {
            if (model.indices[i] >= low && model.indices[i] <= high)
            {
                error = "another part draws the skirt's vertices";
                return false;
            }
        }
    }
    const SkinCage& cage = model.cage;
    if (cage.rows < 3 || cage.columns < 3)
    {
        error = "the model has no cage for the cloth (cook it with --skirt)";
        return false;
    }
    ClothMesh mesh;
    mesh.firstVertex = low;
    mesh.vertexCount = high - low + 1;
    mesh.columns = cage.columns;
    const std::uint32_t n = cage.rows * cage.columns;
    for (std::uint32_t i = 0; i < n; ++i)
    {
        const SkinnedVertex& v = model.vertices[cage.firstVertex + i];
        const float weight = weightOf(v);
        mesh.skinVertex.push_back(cage.firstVertex + i);
        mesh.rest.insert(mesh.rest.end(), {v.position[0], v.position[1], v.position[2]});
        mesh.inverseMass.push_back(weight < kPinnedWeight ? 0.0f : 1.0f);
        mesh.maxDistance.push_back(weight);
    }
    const auto freeRow = std::find(mesh.inverseMass.begin(), mesh.inverseMass.end(), 1.0f) - mesh.inverseMass.begin();
    mesh.band = std::max(1u, static_cast<std::uint32_t>(freeRow) / cage.columns) - 1;
    const auto restBetween = [&mesh](std::uint32_t a, std::uint32_t b)
    { return Length(Get(mesh.rest, a) - Get(mesh.rest, b)); };
    const auto free = [&mesh](std::uint32_t a) { return mesh.inverseMass[a] > 0.0f; };
    // the cage's links: `next` keeps every one along the grid, for the attachments
    std::vector<std::vector<std::pair<std::uint32_t, float>>> next(n);
    const auto link = [&](std::vector<ClothLink>& into, std::uint32_t a, std::uint32_t b, float share)
    {
        if (free(a) || free(b))
        {
            into.push_back({a, b, restBetween(a, b) * share});
        }
    };
    for (std::uint32_t r = 0; r < cage.rows; ++r)
    {
        for (std::uint32_t c = 0; c < cage.columns; ++c)
        {
            const auto at = [&](std::uint32_t down, std::uint32_t round)
            { return (r + down) * cage.columns + (c + round) % cage.columns; };
            const std::uint32_t a = at(0, 0);
            link(mesh.soft, a, at(0, 1), 1.0f);
            link(mesh.soft, a, at(0, 2), 1.0f);
            link(mesh.limit, a, at(0, 1), cage.open);
            if (!mesh.limit.empty() && mesh.limit.back().a == a)
            {
                mesh.limit.back().least = restBetween(a, at(0, 1)) * kPressed;
            }
            if (r + 2 < cage.rows)
            {
                link(mesh.soft, a, at(2, 0), 1.0f);
            }
            if (r + 1 < cage.rows)
            {
                const std::uint32_t under = at(1, 0);
                link(mesh.stretch, a, under, 1.0f);
                link(mesh.soft, a, at(1, 1), 1.0f);
                link(mesh.soft, at(0, 1), under, 1.0f);
                next[a].push_back({under, restBetween(a, under)});
                next[under].push_back({a, restBetween(a, under)});
                mesh.triangles.insert(mesh.triangles.end(), {a, at(0, 1), at(1, 1), a, at(1, 1), under});
            }
        }
    }
    // the front of the cage outward, whichever way its rows run round
    const std::vector<V3> normals = SurfaceNormals(mesh.triangles, mesh.rest, n);
    float outward = 0.0f;
    for (std::uint32_t i = 0; i < n; ++i)
    {
        const float* v = model.vertices[cage.firstVertex + i].normal;
        outward += Dot(normals[i], {v[0], v[1], v[2]});
    }
    for (std::size_t t = 0; t < mesh.triangles.size() && outward < 0.0f; t += 3)
    {
        std::swap(mesh.triangles[t + 1], mesh.triangles[t + 2]);
    }
    ColourLinks(mesh.stretch, mesh.stretchColours);
    ColourLinks(mesh.soft, mesh.softColours);
    ColourLinks(mesh.limit, mesh.limitColours);
    BindToCage(model, mesh);
    // the long-range attachments: the shortest path along the edges from the pinned particles (Dijkstra)
    std::vector<float> path(n, std::numeric_limits<float>::infinity());
    std::vector<std::uint32_t> anchor(n, 0);
    using Entry = std::pair<float, std::uint32_t>;
    std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> queue;
    for (std::uint32_t i = 0; i < n; ++i)
    {
        if (!free(i))
        {
            path[i] = 0.0f;
            anchor[i] = i;
            queue.push({0.0f, i});
        }
    }
    while (!queue.empty())
    {
        const auto [d, i] = queue.top();
        queue.pop();
        if (d > path[i])
        {
            continue;
        }
        for (const auto& [j, step] : next[i])
        {
            if (d + step < path[j])
            {
                path[j] = d + step;
                anchor[j] = anchor[i];
                queue.push({path[j], j});
            }
        }
    }
    bool anyFree = false;
    for (std::uint32_t i = 0; i < n; ++i)
    {
        if (free(i) && std::isfinite(path[i]))
        {
            mesh.attach.push_back({i, anchor[i], path[i]});
            anyFree = true;
        }
    }
    if (!anyFree)
    {
        error = "no particle of the skirt is free to move";
        return false;
    }
    // the backstop: under each free particle, along its inward normal, the outermost vertex of any other part that
    // faces the same way (the body; its back faces and the far side are left out)
    float lowest = std::numeric_limits<float>::max();
    float highest = -std::numeric_limits<float>::max();
    for (std::uint32_t i = 0; i < n; ++i)
    {
        lowest = std::min(lowest, mesh.rest[3 * i + 1]);
        highest = std::max(highest, mesh.rest[3 * i + 1]);
    }
    std::vector<std::uint32_t> body;
    for (std::size_t p = 0; p < model.parts.size(); ++p)
    {
        const SkinPart& other = model.parts[p];
        for (std::uint32_t i = other.firstIndex; i < other.firstIndex + other.indexCount && p != std::size_t(best); ++i)
        {
            const float y = model.vertices[model.indices[i]].position[1];
            if (y > lowest - kUnderDepth && y < highest + kUnderDepth)
            {
                body.push_back(model.indices[i]);
            }
        }
    }
    std::sort(body.begin(), body.end());
    body.erase(std::unique(body.begin(), body.end()), body.end());
    mesh.under.assign(n, kNoUnder);
    mesh.underGap.assign(n, 0.0f);
    for (std::uint32_t i = 0; i < n; ++i)
    {
        if (!free(i))
        {
            continue;
        }
        const V3 p = Get(mesh.rest, i);
        const float* nn = model.vertices[mesh.skinVertex[i]].normal;
        const V3 normal = Unit(V3{nn[0], nn[1], nn[2]});
        float outermost = std::numeric_limits<float>::max();
        for (std::uint32_t b : body)
        {
            const SkinnedVertex& v = model.vertices[b];
            const V3 off = V3{v.position[0], v.position[1], v.position[2]} - p;
            const float depth = -Dot(off, normal);
            const V3 aside = off + normal * depth;
            const V3 facing = Unit(V3{v.normal[0], v.normal[1], v.normal[2]});
            if (depth < kUnderDepth && depth > -kUnderAbove && Length(aside) < kUnderAside &&
                Dot(facing, normal) > kUnderFacing && depth < outermost)
            {
                outermost = depth;
                mesh.under[i] = b;
                mesh.underGap[i] = Dot(facing, p - V3{v.position[0], v.position[1], v.position[2]});
            }
        }
    }
    for (const CapsuleOf& c : kCapsules)
    {
        const int from = FindJoint(model, c.from);
        const int to = FindJoint(model, c.to);
        if (from < 0 || to < 0)
        {
            continue; // a figure without fingers has no hand capsule
        }
        float radius = 0.0f;
        const int sized = FindJoint(model, c.sized);
        for (const SkinCollider& collider : model.colliders)
        {
            if (collider.joint == sized)
            {
                radius = std::max(radius, collider.radius);
            }
        }
        mesh.capsules.push_back({from, to, radius > 0.0f ? radius : c.radius, c.lap});
    }
    out = std::move(mesh);
    return true;
}

void RemoveSprings(SkinModel& model, const char* springName)
{
    model.springs.erase(std::remove_if(model.springs.begin(), model.springs.end(),
                                       [springName](const SkinSpring& s) { return s.name == springName; }),
                        model.springs.end());
}

void Cloth::DrawOverThighs(const ClothMesh& mesh)
{
    for (std::size_t c = 0; c < mesh.capsules.size(); ++c)
    {
        const float outward = mesh.capsules[c].lap;
        if (outward == 0.0f)
        {
            continue;
        }
        const V3 along = Unit(Get(m_caps, 2 * c + 1) - Get(m_caps, 2 * c));
        const float raised = std::clamp((along.y - kLapHangs) / -kLapHangs, 0.0f, 1.0f);
        for (std::size_t i = 0; i < mesh.skinVertex.size() && raised > 0.0f; ++i)
        {
            const float side = std::clamp(0.5f + outward * mesh.rest[3 * i] / (2.0f * kLapSide), 0.0f, 1.0f);
            const float front = std::clamp(0.5f + mesh.rest[3 * i + 2] / (2.0f * kLapFront), 0.0f, 1.0f);
            const float share = mesh.inverseMass[i] > 0.0f ? raised * side * front * mesh.maxDistance[i] : 0.0f;
            Put(m_target, i, Get(m_target, i) + along * (kLapSlide * share));
        }
    }
}

void Cloth::Update(const ClothMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin, const Affine& world,
                   float dt, const ClothSettings& given, bool solveHere)
{
    const std::size_t n = mesh.skinVertex.size();
    if (n == 0)
    {
        return;
    }
    const ClothSettings settings = Sane(given);
    dt = std::isfinite(dt) ? std::clamp(dt, 0.0f, 1.0f / 30.0f) : 0.0f; // a NaN would stay in m_leftover for good
    bool worldNumber = true;
    for (const auto& row : world.m)
    {
        for (float v : row)
        {
            worldNumber = worldNumber && std::isfinite(v);
        }
    }
    // the last frame's body becomes "last"; where the bones put each particle, and the capsules, this frame
    m_lastTarget.swap(m_target);
    m_lastCaps.swap(m_caps);
    m_target.resize(3 * n);
    bool number = true;
    for (std::size_t i = 0; i < n; ++i)
    {
        float p[3];
        SkinPoint(model.vertices[mesh.skinVertex[i]], skin, p);
        number = number && std::isfinite(p[0]) && std::isfinite(p[1]) && std::isfinite(p[2]);
        Put(m_target, i, {p[0], p[1], p[2]});
    }
    m_caps.resize(6 * mesh.capsules.size());
    for (std::size_t c = 0; c < mesh.capsules.size(); ++c)
    {
        JointPlace(model, skin, mesh.capsules[c].from, &m_caps[6 * c]);
        JointPlace(model, skin, mesh.capsules[c].to, &m_caps[6 * c + 3]);
    }
    if (!number || !worldNumber)
    {
        // nothing of this frame is kept: a solver on the GPU finds no targets (its size check) and draws the last
        // frame's cloth; the next good frame starts fresh
        Reset();
        m_target.clear();
        m_lastTarget.clear();
        return;
    }
    DrawOverThighs(mesh);
    SkinNormals(mesh, model, skin, m_skinned);
    const std::vector<V3> bodyNormals = SurfaceNormals(mesh.triangles, SmoothCage(mesh, m_target), n);
    m_bodyNormals.resize(3 * n);
    for (std::size_t i = 0; i < n; ++i)
    {
        Put(m_bodyNormals, i, bodyNormals[i]);
    }
    m_lastUnder.swap(m_under);
    m_under.assign(6 * n, 0.0f);
    for (std::size_t i = 0; i < n && i < mesh.under.size(); ++i)
    {
        if (mesh.under[i] != kNoUnder)
        {
            const SkinnedVertex& vertex = model.vertices[mesh.under[i]];
            SkinPoint(vertex, skin, &m_under[6 * i]);
            const V3 normal = SkinNormal(vertex, skin);
            m_under[6 * i + 3] = normal.x;
            m_under[6 * i + 4] = normal.y;
            m_under[6 * i + 5] = normal.z;
        }
    }
    const V3 place{world.m[3][0], world.m[3][1], world.m[3][2]};
    const V3 lastPlace{m_lastWorld.m[3][0], m_lastWorld.m[3][1], m_lastWorld.m[3][2]};
    // a jump: far in the world, a snap turn (the turn between the two frames by its trace: cos a = (tr - 1) / 2), or
    // a cut between poses that moves the skinned skirt more than it moves in a frame; the inertia would carry the
    // free particles straight across, toward the axis, and the tether would fling them back
    bool jumped = Length(place - lastPlace) > teleportMetres;
    if (m_x.size() == 3 * n && m_lastTarget.size() == m_target.size())
    {
        const Affine turn = Compose(m_lastWorld, Inverse(world));
        const float cosine = std::clamp((turn.m[0][0] + turn.m[1][1] + turn.m[2][2] - 1.0f) * 0.5f, -1.0f, 1.0f);
        jumped = jumped || std::acos(cosine) > teleportDegrees * 0.0174532925f;
        for (std::size_t i = 0; i < n && !jumped; ++i)
        {
            jumped = Length(Get(m_target, i) - Get(m_lastTarget, i)) > cutMetres;
        }
    }
    const bool fresh =
        m_x.size() != 3 * n || m_lastTarget.size() != m_target.size() || m_lastCaps.size() != m_caps.size() ||
        m_lastUnder.size() != m_under.size() || jumped;
    if (fresh)
    {
        m_x = m_target;
        m_v.assign(3 * n, 0.0f);
        m_lastTarget = m_target;
        m_lastCaps = m_caps;
        m_lastUnder = m_under;
        m_lastWorld = world;
        m_leftover = 0.0f;
    }
    // the body's move in the world since the last frame, said in this frame's model space: a point that stood still
    // in the world moves by `move`. The free particles take `inertia` of it, place and velocity
    ClothSchedule& plan = m_schedule;
    plan.fresh = fresh;
    plan.move = Compose(m_lastWorld, Inverse(world));
    plan.inertia = std::clamp(settings.inertia, 0.0f, 1.0f);
    const V3 gravity = Unit(DirectionBy(Inverse(world), {0.0f, -1.0f, 0.0f})) * settings.gravity;
    m_gravity[0] = plan.gravity[0] = gravity.x;
    m_gravity[1] = plan.gravity[1] = gravity.y;
    m_gravity[2] = plan.gravity[2] = gravity.z;
    m_lastWorld = world;
    // substeps of a fixed length, as many as the frame holds, the rest carried on; step k reads the body at its time
    const int substeps = std::clamp(settings.substeps, 1, 64);
    plan.h = kFrameSeconds / static_cast<float>(substeps);
    plan.dt = dt;
    plan.startLeftover = m_leftover;
    m_leftover += dt;
    plan.steps = 0;
    while (m_leftover > plan.h - 1.0e-7f)
    {
        ++plan.steps;
        m_leftover -= plan.h;
    }
    m_leftover = std::max(m_leftover, 0.0f);
    if (!solveHere)
    {
        return;
    }
    for (std::size_t i = 0; i < n && !fresh; ++i)
    {
        if (mesh.inverseMass[i] > 0.0f)
        {
            const V3 x = Get(m_x, i);
            const V3 v = Get(m_v, i);
            Put(m_x, i, Lerp(x, PointBy(plan.move, x), plan.inertia));
            Put(m_v, i, Lerp(v, DirectionBy(plan.move, v), plan.inertia));
        }
    }
    for (int k = 1; k <= plan.steps; ++k)
    {
        Substep(mesh, settings, plan.h, SubstepAlong(plan, k), SubstepAlong(plan, k - 1));
    }
    for (std::size_t i = 0; i < n; ++i) // the waist band is where the bones put it now, so the body shows no seam
    {
        if (mesh.inverseMass[i] <= 0.0f)
        {
            Put(m_x, i, Get(m_target, i));
        }
    }
    if (!std::all_of(m_x.begin(), m_x.end(), [](float v) { return std::isfinite(v); }) ||
        !std::all_of(m_v.begin(), m_v.end(), [](float v) { return std::isfinite(v); }))
    {
        m_x = m_target; // a step that went wrong: on the body, still
        m_v.assign(3 * n, 0.0f);
    }
    MakeDrawn(mesh);
}

void Cloth::Substep(const ClothMesh& mesh, const ClothSettings& settings, float h, float along, float alongBefore)
{
    const std::size_t n = mesh.skinVertex.size();
    m_now.resize(3 * n);
    m_before.resize(3 * n);
    // predict: the free particles by their velocity and gravity, the pinned ones onto the body at this time
    const float keep = std::max(0.0f, 1.0f - settings.damping * h);
    const V3 gravity{m_gravity[0], m_gravity[1], m_gravity[2]};
    for (std::size_t i = 0; i < n; ++i)
    {
        const V3 target = Lerp(Get(m_lastTarget, i), Get(m_target, i), along);
        Put(m_now, i, target);
        const V3 x = Get(m_x, i);
        Put(m_before, i, x);
        if (mesh.inverseMass[i] > 0.0f)
        {
            const V3 v = (Get(m_v, i) + gravity * h) * keep;
            Put(m_v, i, v);
            Put(m_x, i, x + v * h);
        }
        else
        {
            Put(m_x, i, target);
        }
    }
    // the constraints, one pass each, colour by colour
    const float alphaStretch = std::max(settings.stretchCompliance, 0.0f) / (h * h);
    const float alphaBend = std::max(settings.bendCompliance, 0.0f) / (h * h);
    for (const ClothLink& link : mesh.stretch)
    {
        SolveLink(m_x, mesh.inverseMass, link, alphaStretch, false);
    }
    for (const ClothLink& link : mesh.soft)
    {
        SolveLink(m_x, mesh.inverseMass, link, alphaBend, false);
    }
    for (const ClothLink& link : mesh.limit)
    {
        SolveLink(m_x, mesh.inverseMass, link, 0.0f, true);
    }
    for (const ClothLink& link : mesh.attach) // the anchor is pinned (inverse mass 0): only the particle moves
    {
        SolveLink(m_x, mesh.inverseMass, link, 0.0f, true);
    }
    for (std::size_t i = 0; i < n; ++i)
    {
        if (mesh.inverseMass[i] <= 0.0f)
        {
            continue;
        }
        const V3 target = Get(m_now, i);
        V3 x = Get(m_x, i);
        // the backstop: over the plane of the body vertex under the particle
        if (i < mesh.under.size() && mesh.under[i] != kNoUnder)
        {
            const V3 q = Lerp(Get(m_lastUnder, 2 * i), Get(m_under, 2 * i), along);
            const V3 up = Unit(Lerp(Get(m_lastUnder, 2 * i + 1), Get(m_under, 2 * i + 1), along));
            const float keepOver = std::min(settings.thickness, mesh.underGap[i]);
            const float over = Dot(up, x - q);
            if (over < keepOver && over > keepOver - kBackstopReach)
            {
                x = x + up * (keepOver - over);
            }
        }
        // the capsules: out to the radius plus the thickness, along the line from the nearest point of the axis
        for (std::size_t c = 0; c < mesh.capsules.size(); ++c)
        {
            const V3 a = Lerp(Get(m_lastCaps, 2 * c), Get(m_caps, 2 * c), along);
            const V3 b = Lerp(Get(m_lastCaps, 2 * c + 1), Get(m_caps, 2 * c + 1), along);
            float place[3] = {x.x, x.y, x.z};
            const float from[3] = {a.x, a.y, a.z};
            const float to[3] = {b.x, b.y, b.z};
            const float side[3] = {target.x, target.y, target.z};
            PushOutOfCapsule(place, from, to, mesh.capsules[c].radius + settings.thickness, side);
            const V3 pushed{place[0], place[1], place[2]};
            const float depth = Length(pushed - x);
            if (depth > 0.0f)
            {
                // friction: what the particle slid along the capsule in this step, against the capsule's own move at
                // that place, is taken back by up to `friction` times the depth it was pushed out by
                const V3 lastA = Lerp(Get(m_lastCaps, 2 * c), Get(m_caps, 2 * c), alongBefore);
                const V3 lastB = Lerp(Get(m_lastCaps, 2 * c + 1), Get(m_caps, 2 * c + 1), alongBefore);
                const float t = std::clamp(Dot(pushed - a, b - a) / std::max(Dot(b - a, b - a), 1.0e-12f), 0.0f, 1.0f);
                const V3 carried = Lerp(a - lastA, b - lastB, t);
                const V3 normal = (pushed - x) * (1.0f / depth);
                V3 slip = pushed - Get(m_before, i) - carried;
                slip = slip - normal * Dot(slip, normal);
                const float slid = Length(slip);
                x = pushed - slip * (slid > 1.0e-9f ? std::min(1.0f, settings.friction * depth / slid) : 0.0f);
            }
        }
        // the ceiling: the cloth hangs from the waist, so no hem turns up over it; the way up is the band's own
        if (mesh.band > 0)
        {
            const std::size_t column = i % mesh.columns;
            const V3 waist = Get(m_now, column + mesh.band * mesh.columns);
            const std::size_t across = (column + mesh.columns / 2) % mesh.columns;
            const V3 up = Unit(Get(m_now, column) - waist + Get(m_now, across) -
                               Get(m_now, across + mesh.band * mesh.columns)); // of both sides: a band is a cone
            const float over = Dot(x - waist, up);
            x = x - up * (kCeilingPull * std::max(over - kCeiling, 0.0f));
        }
        // the tether, last: no further from the skinned place than its share of max_distance. Near the waist that is a
        // centimetre or two, so a raised thigh's capsule cannot throw the cloth of the lap to either side of the leg
        const float reach = settings.maxDistance * mesh.maxDistance[i];
        const V3 off = x - target;
        const float far = Length(off);
        if (far > reach && far > 1.0e-9f)
        {
            x = target + off * (reach / far);
        }
        Put(m_x, i, x);
        // the velocity is what the step did
        Put(m_v, i, (x - Get(m_before, i)) * (1.0f / h));
    }
}

void Cloth::MakeDrawn(const ClothMesh& mesh)
{
    // each drawn vertex at its place on the cage, and its skinned normal turned by the turn between the cage's normal as
    // the bones have it and as the cloth has it, so the modelled normals (hard along the pleats) are kept. A vertex on pinned
    // particles alone is written with place w 0, and the vertex shader skins it as it is, its own normal too
    const std::size_t n = mesh.skinVertex.size();
    const std::vector<float> cage = SmoothCage(mesh, m_x);
    const std::vector<V3> cloth = SurfaceNormals(mesh.triangles, cage, n);
    m_drawn.assign(8 * std::size_t{mesh.vertexCount}, 0.0f);
    for (std::size_t i = 0; i < mesh.vertexCount; ++i)
    {
        const ClothBind& bind = mesh.binds[i];
        V3 place, onCloth, onBody;
        float moved = 0.0f;
        for (int k = 0; k < 3; ++k)
        {
            const std::uint32_t p = bind.particle[k];
            place = place + Get(cage, p) * bind.share[k];
            onCloth = onCloth + cloth[p] * bind.share[k];
            onBody = onBody + Get(m_bodyNormals, p) * bind.share[k];
            moved += mesh.inverseMass[p] * std::fabs(bind.share[k]);
        }
        onCloth = Unit(onCloth);
        place = place + onCloth * bind.off;
        const V3 normal = Unit(TurnLike(Unit(onBody), onCloth, Get(m_skinned, i)));
        float* out = &m_drawn[8 * i];
        out[0] = place.x;
        out[1] = place.y;
        out[2] = place.z;
        out[3] = moved > 1.0e-3f ? 1.0f : 0.0f;
        out[4] = normal.x;
        out[5] = normal.y;
        out[6] = normal.z;
    }
}

ClothSettings Sane(const ClothSettings& settings)
{
    const ClothSettings d;
    const auto pick = [](float v, float fallback, float lo, float hi)
    { return std::isfinite(v) ? std::clamp(v, lo, hi) : fallback; };
    ClothSettings s;
    s.substeps = std::clamp(settings.substeps, 1, 64);
    s.stretchCompliance = pick(settings.stretchCompliance, d.stretchCompliance, 0.0f, 1.0f);
    s.bendCompliance = pick(settings.bendCompliance, d.bendCompliance, 0.0f, 1.0f);
    s.damping = pick(settings.damping, d.damping, 0.0f, 1000.0f);
    s.inertia = pick(settings.inertia, d.inertia, 0.0f, 1.0f);
    s.maxDistance = pick(settings.maxDistance, d.maxDistance, 0.0f, 10.0f);
    s.thickness = pick(settings.thickness, d.thickness, 0.0f, 1.0f);
    s.friction = pick(settings.friction, d.friction, 0.0f, 10.0f);
    s.gravity = pick(settings.gravity, d.gravity, -100.0f, 100.0f);
    return s;
}

void PushOutOfCapsule(float x[3], const float a[3], const float b[3], float keepOut, const float side[3])
{
    const V3 p{x[0], x[1], x[2]};
    const V3 from{a[0], a[1], a[2]};
    const V3 ab = V3{b[0], b[1], b[2]} - from;
    const float t = std::clamp(Dot(p - from, ab) / std::max(Dot(ab, ab), 1.0e-12f), 0.0f, 1.0f);
    const V3 nearest = from + ab * t;
    const float d = Length(p - nearest);
    if (d >= keepOut)
    {
        return;
    }
    V3 out = p - nearest;
    if (d <= 1.0e-6f) // on the axis: toward `side`, square to the axis; failing that, any way square to it
    {
        const V3 toSide = V3{side[0], side[1], side[2]} - nearest;
        out = toSide - ab * (Dot(toSide, ab) / std::max(Dot(ab, ab), 1.0e-12f));
        if (Length(out) <= 1.0e-6f)
        {
            out = Cross(ab, std::fabs(ab.x) < 0.9f * Length(ab) ? V3{1.0f, 0.0f, 0.0f} : V3{0.0f, 1.0f, 0.0f});
        }
        if (Length(out) <= 1.0e-6f) // a capsule of no length: a ball
        {
            out = {1.0f, 0.0f, 0.0f};
        }
    }
    const V3 pushed = nearest + Unit(out) * keepOut;
    x[0] = pushed.x;
    x[1] = pushed.y;
    x[2] = pushed.z;
}

void TurnNormal(const float from[3], const float to[3], const float v[3], float out[3])
{
    const V3 turned = TurnLike({from[0], from[1], from[2]}, {to[0], to[1], to[2]}, {v[0], v[1], v[2]});
    out[0] = turned.x;
    out[1] = turned.y;
    out[2] = turned.z;
}

float SubstepAlong(const ClothSchedule& plan, int k)
{
    return plan.dt > 0.0f ? std::clamp((static_cast<float>(k) * plan.h - plan.startLeftover) / plan.dt, 0.0f, 1.0f)
                          : 1.0f;
}

void SkinNormals(const ClothMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin,
                 std::vector<float>& out)
{
    out.assign(3 * mesh.vertexCount, 0.0f);
    for (std::size_t i = 0; i < mesh.vertexCount; ++i)
    {
        Put(out, i, SkinNormal(model.vertices[mesh.firstVertex + i], skin));
    }
}

} // namespace dl
