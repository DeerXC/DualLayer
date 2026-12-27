// HeldThings.h - the things the people of the town carry (docs/DESIGN.md 6.5): a broom, a crate of fish, a basket. data/held.tsv says of
//                which rods, boxes and balls each is made; here they become meshes that a figure holds (render/CharacterProps.h).
// Joint:   each thing gets a joint of its own on the model, at the place of the joint that holds it. So it can be hidden: its matrix is
//          set to nothing, all its corners fall together and no pixel is left, in the picture and in the shadow alike (Show).
//          Rejected: a draw of its own for every thing, a second path through Models for the same picture.
// Hands:   what both hands carry is held by no joint: it stays level half way between them and turns with them (Carry), as fish in a crate
//          would fall out of one that goes with the bent back.
// Loop:    a thing may belong to loops of the clip (choose: a fruit; drum+brace: a stick in each hand), and is seen in a part of them only.
//          Whoever does the first of them in data/rounds.tsv or data/opening.tsv has it (app/Cast.cpp Hands), so no code names a person.
// Shapes:  told in the model's own axes with the figure at rest, its arms stretched out to the sides and the palms down: what lies in
//          a fist runs along z.
// Plain C++, no Windows: tested without a window (tests/test_rounds.cpp). UNITS: metres; colours sRGB in the file, linear here.
#pragma once

#include "render/CharacterProps.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace dl::held
{

/// Which arms are laid round the thing on the way (render/HoldPose.h); at a place the loop that is played has the hands.
enum class Arms
{
    Both,
    Right,
    Loop ///< seen in a part of a loop, which has the hands
};

inline constexpr const char* kHands = "hands"; ///< in place of a joint: level between both hands
inline constexpr float kReach = 0.44f;         ///< UNITS: metres before the feet at which the hands lay a thing down. TUNE: with the loops lift and lay

struct Part
{
    std::string shape;  ///< rod: from a to b, as thick as r[0] at a and r[1] at b; box, ball: the middle a and the size b; cord: through the points of `line`, r[0] thick;
                        ///< loft: a smooth body through rings, five numbers of `line` each: the middle, half its width and half its height
    float colour[3] = {1, 1, 1};
    float a[3] = {0, 0, 0};
    float b[3] = {0, 0, 0};
    float r[2] = {0, 0};
    std::vector<float> line;
};

struct Thing
{
    std::string name;
    std::string joint; ///< that holds it
    Arms arms = Arms::Both;
    std::vector<Part> parts;
    std::vector<std::string> loops; ///< Arms::Loop: the loops, and from which to which share of them
    float from = 0.0f;
    float to = 1.0f;
    int palms[2] = {-1, -1};  ///< the joints of the left and the right hand, and the middle of each palm at rest (Attach)
    float palmAt[2][3] = {};
};

inline std::string JointOf(const std::string& thing)
{
    return "held." + thing;
}

/// Whether a shape is told by so many numbers.
inline bool Fits(const std::string& shape, std::size_t numbers)
{
    return shape == "rod" ? numbers == 8 : shape == "cord" ? numbers >= 7 && numbers % 3 == 1 : shape == "loft" ? numbers >= 10 && numbers % 5 == 0 : (shape == "box" || shape == "ball") && numbers == 6;
}

/// All the numbers of a cell; none when there is something else in it.
inline std::vector<float> NumbersOf(const std::string& cell)
{
    std::istringstream in(cell);
    std::vector<float> out;
    float x = 0.0f;
    while (in >> x)
    {
        out.push_back(x);
    }
    return in.eof() ? out : std::vector<float>{};
}

/// The third column: both, right, or a loop (several: drum+brace) and the two shares between which the thing is seen.
inline bool ReadArms(const std::string& cell, Thing& out)
{
    if (cell == "both" || cell == "right")
    {
        out.arms = cell == "both" ? Arms::Both : Arms::Right;
        return true;
    }
    std::istringstream in(cell);
    std::string names;
    std::string rest;
    out.arms = Arms::Loop;
    const bool ok = in >> names >> out.from >> out.to && !(in >> rest) && out.from < out.to;
    std::istringstream each(names);
    for (std::string name; std::getline(each, name, '+');)
    {
        out.loops.push_back(name);
    }
    return ok;
}

/// The rows of data/held.tsv, those of one thing under each other. On a fault: false, `error` names the line, and `out` is empty.
inline bool Parse(const std::string& table, std::vector<Thing>& out, std::string& error)
{
    out.clear();
    const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
    {
        Part part;
        Thing thing;
        const std::vector<float> at = cells.size() == 6 ? NumbersOf(cells[5]) : std::vector<float>{};
        if (at.empty() || cells[0].empty() || cells[1].empty() || !ReadArms(cells[2], thing) || (cells[1] == kHands && thing.arms != Arms::Both) || cells[4].size() != 6 || !Fits(cells[3], at.size()))
        {
            return tsv::Fail(error, number, "a part is a thing, a joint (hands with both alone), both, right or a loop with two shares, a shape, a colour rrggbb, and 8 numbers of a rod, 6 of a box or a ball, points and a radius of a cord, or rings of five numbers of a loft");
        }
        part.shape = cells[3];
        const long colour = std::strtol(cells[4].c_str(), nullptr, 16);
        for (int k = 0; k < 3; ++k)
        {
            part.colour[k] = std::pow(static_cast<float>((colour >> (16 - 8 * k)) & 255) / 255.0f, 2.2f);
            part.a[k] = at[static_cast<std::size_t>(k)];
            part.b[k] = at[static_cast<std::size_t>(3 + k)];
        }
        if (part.shape == "cord")
        {
            part.line.assign(at.begin(), at.end() - 1);
            part.r[0] = at.back();
        }
        else if (part.shape == "loft")
        {
            part.line = at;
        }
        else if (part.shape == "rod")
        {
            part.r[0] = at[6];
            part.r[1] = at[7];
        }
        if (out.empty() || out.back().name != cells[0])
        {
            thing.name = cells[0];
            thing.joint = cells[1];
            out.push_back(thing);
        }
        out.back().parts.push_back(part);
        return true;
    });
    if (!ok)
    {
        out.clear();
    }
    return ok;
}

inline SkinnedVertex Corner(const float p[3], const float n[3], const float t[3])
{
    SkinnedVertex v{};
    for (int k = 0; k < 3; ++k)
    {
        v.position[k] = p[k];
        v.normal[k] = n[k];
        v.tangent[k] = t[k];
    }
    v.tangent[3] = 1.0f;
    return v;
}

/// A cylinder from a to b, its ends of the two radii closed: rings of `sides` corners, a cap's apart from the side's, as their normals differ.
inline PropMesh Rod(const Part& part, int sides = 10)
{
    float along[3];
    float length = 0.0f;
    for (int k = 0; k < 3; ++k)
    {
        along[k] = part.b[k] - part.a[k];
        length += along[k] * along[k];
    }
    length = std::sqrt(length);
    int least = 0;
    for (int k = 0; k < 3; ++k)
    {
        along[k] /= length;
        least = std::fabs(along[k]) < std::fabs(along[least]) ? k : least;
    }
    // u and v square to the rod, u x v = along
    float axis[3] = {0, 0, 0};
    axis[least] = 1.0f;
    float u[3] = {axis[1] * along[2] - axis[2] * along[1], axis[2] * along[0] - axis[0] * along[2], axis[0] * along[1] - axis[1] * along[0]};
    const float wide = std::sqrt(u[0] * u[0] + u[1] * u[1] + u[2] * u[2]);
    for (float& x : u)
    {
        x /= wide;
    }
    const float v[3] = {along[1] * u[2] - along[2] * u[1], along[2] * u[0] - along[0] * u[2], along[0] * u[1] - along[1] * u[0]};
    PropMesh mesh;
    const auto ring = [&](const float middle[3], float radius, int cap)
    {
        for (int i = 0; i < sides; ++i)
        {
            const float turn = 6.2831853f * static_cast<float>(i) / static_cast<float>(sides);
            float p[3];
            float n[3];
            float t[3];
            for (int k = 0; k < 3; ++k)
            {
                const float out = std::cos(turn) * u[k] + std::sin(turn) * v[k];
                p[k] = middle[k] + radius * out;
                n[k] = cap == 0 ? out : static_cast<float>(cap) * along[k];
                t[k] = cap == 0 ? along[k] : u[k];
            }
            mesh.vertices.push_back(Corner(p, n, t));
        }
    };
    ring(part.a, part.r[0], 0);
    ring(part.b, part.r[1], 0);
    ring(part.a, part.r[0], -1);
    ring(part.b, part.r[1], 1);
    const std::uint32_t n = static_cast<std::uint32_t>(sides);
    for (std::uint32_t i = 0; i < n; ++i)
    {
        const std::uint32_t j = (i + 1) % n;
        // clockwise seen from outside, in the left-handed axes of the game (docs/CONVENTIONS.md)
        for (const std::uint32_t corner : {i, n + j, n + i, i, j, n + j})
        {
            mesh.indices.push_back(corner);
        }
        if (i > 0 && j > 0)
        {
            for (const std::uint32_t corner : {2u * n, 2u * n + j, 2u * n + i, 3u * n, 3u * n + i, 3u * n + j})
            {
                mesh.indices.push_back(corner);
            }
        }
    }
    return mesh;
}

/// Adds `more` behind `to`, of which it takes the material.
inline void Append(PropMesh& to, const PropMesh& more)
{
    const std::uint32_t base = static_cast<std::uint32_t>(to.vertices.size());
    to.vertices.insert(to.vertices.end(), more.vertices.begin(), more.vertices.end());
    for (const std::uint32_t i : more.indices)
    {
        to.indices.push_back(base + i);
    }
}

/// A rod of three sides from each point to the next: thin enough that nobody counts them.
inline PropMesh Cord(const Part& part)
{
    PropMesh mesh;
    for (std::size_t i = 0; i + 5 < part.line.size(); i += 3)
    {
        Part piece = part;
        std::copy_n(part.line.begin() + static_cast<std::ptrdiff_t>(i), 3, piece.a);
        std::copy_n(part.line.begin() + static_cast<std::ptrdiff_t>(i + 3), 3, piece.b);
        piece.r[1] = part.r[0];
        Append(mesh, Rod(piece, 3));
    }
    return mesh;
}

/// Two rings more between each two of a loft, on the curve through all of them (Catmull-Rom), so that a few numbers tell a smooth body.
inline std::vector<float> Finer(const std::vector<float>& line)
{
    constexpr int kBetween = 3;
    const int rings = static_cast<int>(line.size() / 5);
    std::vector<float> out;
    const auto at = [&](int ring, int k) { return line[static_cast<std::size_t>(5 * std::clamp(ring, 0, rings - 1) + k)]; };
    for (int i = 0; i < rings; ++i)
    {
        for (int step = 0; step < (i + 1 < rings ? kBetween : 1); ++step)
        {
            const float t = static_cast<float>(step) / kBetween;
            for (int k = 0; k < 5; ++k)
            {
                const float a = at(i - 1, k);
                const float b = at(i, k);
                const float c = at(i + 1, k);
                const float d = at(i + 2, k);
                const float curve = 0.5f * (2.0f * b + (c - a) * t + (2.0f * a - 5.0f * b + 4.0f * c - d) * t * t + (3.0f * b - a - 3.0f * c + d) * t * t * t);
                out.push_back(k < 3 ? curve : std::clamp(curve, 0.6f * std::min(b, c), 1.15f * std::max(b, c))); // a size never goes through nothing
            }
        }
    }
    return out;
}

/// The skin through the rings of a loft, closed to a point at both ends. A ring stands across the way from the ring before to the ring
/// after; its width lies level. The normals are those of the ellipse, leaned by how fast the rings grow along the way.
inline PropMesh Loft(const Part& part)
{
    constexpr int kSides = 12;
    const std::vector<float> line = Finer(part.line);
    const std::size_t rings = line.size() / 5;
    PropMesh mesh;
    const auto ring = [&](std::size_t i) { return line.data() + 5 * i; };
    for (std::size_t i = 0; i < rings; ++i)
    {
        const float* const before = ring(i > 0 ? i - 1 : 0);
        const float* const after = ring(std::min(i + 1, rings - 1));
        float way[3] = {after[0] - before[0], after[1] - before[1], after[2] - before[2]};
        const float length = std::max(1e-6f, std::hypot(way[0], way[1], way[2]));
        const float grows = 0.5f * (after[3] + after[4] - before[3] - before[4]) / length;
        for (float& w : way)
        {
            w /= length;
        }
        const float level = std::hypot(way[0], way[2]);
        const float side[3] = {level > 0.05f ? way[2] / level : 1.0f, 0.0f, level > 0.05f ? -way[0] / level : 0.0f};
        const float up[3] = {way[1] * side[2] - way[2] * side[1], way[2] * side[0] - way[0] * side[2], way[0] * side[1] - way[1] * side[0]};
        for (int k = 0; k < kSides; ++k)
        {
            const float turn = 6.2831853f * static_cast<float>(k) / kSides;
            const float c = std::cos(turn);
            const float s = std::sin(turn);
            const float wide = std::max(1e-4f, ring(i)[3]);
            const float high = std::max(1e-4f, ring(i)[4]);
            float p[3];
            float n[3];
            float t[3];
            const float across = std::hypot(c / wide, s / high);
            float size = 0.0f;
            for (int a = 0; a < 3; ++a)
            {
                p[a] = ring(i)[a] + side[a] * c * wide + up[a] * s * high;
                n[a] = (side[a] * c / wide + up[a] * s / high) / across - way[a] * std::clamp(grows, -2.0f, 2.0f);
                t[a] = up[a] * c - side[a] * s;
                size += n[a] * n[a];
            }
            for (float& a : n)
            {
                a /= std::sqrt(size);
            }
            mesh.vertices.push_back(Corner(p, n, t));
        }
    }
    const std::uint32_t last = static_cast<std::uint32_t>(rings - 1) * kSides;
    for (std::uint32_t k = 0; k < kSides; ++k)
    {
        const std::uint32_t j = (k + 1) % kSides;
        for (std::uint32_t r = 0; r < last; r += kSides)
        {
            for (const std::uint32_t corner : {r + k, r + kSides + j, r + kSides + k, r + k, r + j, r + kSides + j})
            {
                mesh.indices.push_back(corner);
            }
        }
        if (k > 0 && j > 0) // the ends: a ring is small there, so a flat face does
        {
            for (const std::uint32_t corner : {0u, j, k, last, last + k, last + j})
            {
                mesh.indices.push_back(corner);
            }
        }
    }
    return mesh;
}

/// A ball stretched to the size b.
inline PropMesh Ball(const Part& part)
{
    constexpr int kSides = 10;
    constexpr int kRings = 6;
    PropMesh mesh;
    for (int r = 0; r <= kRings; ++r)
    {
        const float high = 3.14159265f * static_cast<float>(r) / kRings;
        for (int i = 0; i < kSides; ++i)
        {
            const float turn = 6.2831853f * static_cast<float>(i) / kSides;
            const float d[3] = {std::sin(high) * std::cos(turn), std::cos(high), std::sin(high) * std::sin(turn)};
            float p[3];
            float n[3];
            float length = 0.0f;
            for (int k = 0; k < 3; ++k)
            {
                p[k] = part.a[k] + 0.5f * part.b[k] * d[k];
                n[k] = d[k] / part.b[k];
                length += n[k] * n[k];
            }
            for (float& x : n)
            {
                x /= std::sqrt(length);
            }
            const float t[3] = {-std::sin(turn), 0.0f, std::cos(turn)};
            mesh.vertices.push_back(Corner(p, n, t));
        }
    }
    for (std::uint32_t r = 0; r < kRings; ++r)
    {
        for (std::uint32_t i = 0; i < kSides; ++i)
        {
            const std::uint32_t j = (i + 1) % kSides;
            const std::uint32_t top = r * kSides;
            const std::uint32_t low = top + kSides;
            for (const std::uint32_t corner : {top + i, top + j, low + j, top + i, low + j, low + i})
            {
                mesh.indices.push_back(corner);
            }
        }
    }
    return mesh;
}

inline PropMesh MeshOf(const Part& part)
{
    const float white[3] = {1, 1, 1};
    PropMesh mesh = PropBox(part.b, white); // the material of a figure comes with it
    if (part.shape == "box")
    {
        for (SkinnedVertex& v : mesh.vertices)
        {
            for (int k = 0; k < 3; ++k)
            {
                v.position[k] += part.a[k];
            }
        }
    }
    else
    {
        PropMesh shape = part.shape == "rod" ? Rod(part) : part.shape == "cord" ? Cord(part) : part.shape == "loft" ? Loft(part) : Ball(part);
        mesh.vertices = std::move(shape.vertices);
        mesh.indices = std::move(shape.indices);
    }
    for (int k = 0; k < 3; ++k)
    {
        mesh.material.baseColorFactor[k] = part.colour[k];
        mesh.toon.shadeColour[k] = 0.6f * part.colour[k];
    }
    return mesh;
}

/// Adds `mesh` to `model`, held by `joint` alone, in one draw with all that has its colour.
inline void AddTo(SkinModel& model, const PropMesh& mesh, int joint)
{
    // the draw of this colour, or a new one; its indices are put in before those of the draws after it
    std::size_t p = 0;
    while (p < model.parts.size() && !std::equal(mesh.material.baseColorFactor, mesh.material.baseColorFactor + 3, model.materials[static_cast<std::size_t>(model.parts[p].material)].baseColorFactor))
    {
        ++p;
    }
    if (p == model.parts.size())
    {
        model.parts.push_back({static_cast<int>(model.materials.size()), static_cast<std::uint32_t>(model.indices.size()), 0});
        model.materials.push_back(mesh.material);
        model.toons.push_back(mesh.toon);
    }
    const std::uint32_t base = static_cast<std::uint32_t>(model.vertices.size());
    for (SkinnedVertex v : mesh.vertices)
    {
        v.joints[0] = static_cast<std::uint8_t>(joint);
        v.weights[0] = 255;
        v.weights[1] = v.weights[2] = v.weights[3] = 0;
        model.vertices.push_back(v);
    }
    std::vector<std::uint32_t> more;
    for (const std::uint32_t i : mesh.indices)
    {
        more.push_back(base + i);
    }
    SkinPart& of = model.parts[p];
    model.indices.insert(model.indices.begin() + of.firstIndex + of.indexCount, more.begin(), more.end());
    of.indexCount += static_cast<std::uint32_t>(more.size());
    for (std::size_t later = p + 1; later < model.parts.size(); ++later)
    {
        model.parts[later].firstIndex += static_cast<std::uint32_t>(more.size());
    }
}

/// Gives `model` the thing and a joint for it. Call it before the clips are read, as they count the joints. False: no such joint, or no room.
inline bool Attach(SkinModel& model, Thing& thing, std::string& error)
{
    const bool hands = thing.joint == kHands;
    const int holder = FindJoint(model, hands ? "hips" : thing.joint.c_str());
    const std::vector<Affine> globals = RestGlobals(model);
    bool palms = true;
    for (int side = 0; hands && side < 2; ++side)
    {
        const std::string of = side == 0 ? "left" : "right";
        const int hand = FindJoint(model, (of + "Hand").c_str());
        const int finger = FindJoint(model, (of + "MiddleProximal").c_str());
        palms = palms && hand >= 0 && finger >= 0;
        thing.palms[side] = hand;
        for (int k = 0; k < 3 && palms; ++k)
        {
            thing.palmAt[side][k] = 0.5f * (globals[static_cast<std::size_t>(hand)].m[3][k] + globals[static_cast<std::size_t>(finger)].m[3][k]);
        }
    }
    if (holder < 0 || !palms || model.joints.size() >= static_cast<std::size_t>(kMaxJoints))
    {
        error = "no joint " + thing.joint + " to hold the " + thing.name + ", or no room for one more";
        return false;
    }
    SkinJoint joint = model.joints[static_cast<std::size_t>(holder)];
    joint.parent = holder;
    joint.name = JointOf(thing.name);
    joint.localBind = Affine{};
    model.joints.push_back(joint);
    // the parts of one colour that follow each other are one draw
    std::vector<PropMesh> meshes;
    for (const Part& part : thing.parts)
    {
        PropMesh mesh = MeshOf(part);
        if (!meshes.empty() && std::equal(part.colour, part.colour + 3, meshes.back().material.baseColorFactor))
        {
            Append(meshes.back(), mesh);
            continue;
        }
        meshes.push_back(std::move(mesh));
    }
    const Affine rest = RestGlobals(model).back();
    Affine from{}; // AttachProp counts from the joint, the file from the ground under the model
    for (int k = 0; k < 3; ++k)
    {
        from.m[3][k] = -rest.m[3][k];
    }
    for (const PropMesh& mesh : meshes)
    {
        if (!AttachProp(model, joint.name.c_str(), mesh, from, error))
        {
            return false;
        }
    }
    return true;
}

/// Puts what both hands carry level between them; `skin` has the hands of this frame. What a joint holds is where it is.
inline void Carry(const SkinModel& model, const Thing& thing, std::vector<Affine>& skin)
{
    const int joint = FindJoint(model, JointOf(thing.name).c_str());
    if (thing.joint != kHands || joint < 0 || static_cast<std::size_t>(joint) >= skin.size() || thing.palms[0] < 0 || thing.palms[1] < 0)
    {
        return;
    }
    float palm[2][3];
    for (int side = 0; side < 2; ++side)
    {
        TransformPoint(skin[static_cast<std::size_t>(thing.palms[side])], thing.palmAt[side], palm[side]);
    }
    const float up[3] = {0.0f, 1.0f, 0.0f};
    Affine level = RotationAxis(up, std::atan2(palm[0][2] - palm[1][2], palm[1][0] - palm[0][0])); // the left hand is at -x
    for (int k = 0; k < 3; ++k)
    {
        level.m[3][k] = 0.5f * (palm[0][k] + palm[1][k]);
    }
    skin[static_cast<std::size_t>(joint)] = level;
}

/// UNITS: metres: how high the lowest point of the thing is in the axes of its file.
inline float Bottom(const Thing& thing)
{
    float low = 1e9f;
    for (const Part& p : thing.parts)
    {
        if (p.shape == "box" || p.shape == "ball")
        {
            low = std::min(low, p.a[1] - 0.5f * p.b[1]);
        }
        else if (p.shape == "rod")
        {
            const float length = std::max(1e-6f, std::hypot(p.b[0] - p.a[0], p.b[1] - p.a[1], p.b[2] - p.a[2]));
            const float across = std::hypot(p.b[0] - p.a[0], p.b[2] - p.a[2]) / length; // a rod that stands ends in a flat face
            low = std::min({low, p.a[1] - across * p.r[0], p.b[1] - across * p.r[1]});
        }
        for (std::size_t i = 1; p.shape == "cord" && i + 1 < p.line.size(); i += 3)
        {
            low = std::min(low, p.line[i] - p.r[0]);
        }
    }
    return low;
}

/// Brings `thing` of both hands from them to the ground by `share`: it lies kReach before the figure, whose place was `stood`.
/// `placed`: where the figure is now. Call it after Carry and before Show, which hides the rest.
inline void Lay(const SkinModel& model, const Thing& thing, const Affine& stood, const Affine& placed, float share, std::vector<Affine>& skin)
{
    const int joint = FindJoint(model, JointOf(thing.name).c_str());
    if (thing.joint != kHands || joint < 0 || static_cast<std::size_t>(joint) >= skin.size())
    {
        return;
    }
    Affine down{};
    down.m[3][1] = -Bottom(thing);
    down.m[3][2] = kReach;
    const Affine lies = Compose(Compose(down, stood), Inverse(placed)); // the palette is counted from the figure
    Affine& held = skin[static_cast<std::size_t>(joint)];
    for (int r = 0; r < 4; ++r)
    {
        for (int c = 0; c < 3; ++c)
        {
            held.m[r][c] += (lies.m[r][c] - held.m[r][c]) * share; // level in both, so it only sinks and turns a little
        }
    }
}

/// Of the things on `model` only those named in `seen` are: the joints of the others are nothing in `skin` (SkinMatrices).
inline void Show(const SkinModel& model, const std::vector<std::string>& seen, std::vector<Affine>& skin)
{
    for (std::size_t j = model.joints.size(); j-- > 0 && model.joints[j].name.starts_with("held.");)
    {
        if (j < skin.size() && std::none_of(seen.begin(), seen.end(), [&](const std::string& thing) { return model.joints[j].name == JointOf(thing); }))
        {
            skin[j] = Affine{{{0, 0, 0}, {0, 0, 0}, {0, 0, 0}, {0, 0, 0}}};
        }
    }
}

} // namespace dl::held
