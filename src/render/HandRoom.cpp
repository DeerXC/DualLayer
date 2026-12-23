// HandRoom.cpp - the hands kept outside the skirt (HandRoom.h).
#include "render/HandRoom.h"

#include "render/FootIk.h"

#include <algorithm>
#include <cmath>
#include <limits>
#include <string>

namespace dl
{

namespace
{

constexpr float kMost = 0.12f;       ///< UNITS: metres a hand is moved at most: one further in is a pose the skirt was not made for
constexpr float kOutSeconds = 0.03f; ///< UNITS: seconds: how soon a hand goes out ..
constexpr float kBackSeconds = 0.25f; ///< .. and comes back
constexpr float kPastEdge = 0.04f;   ///< UNITS: metres past the hem or the waistband over which the skirt lets a hand be

float Dot(const float a[3], const float b[3])
{
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

/// The metres point `p` has to go along `normal` (set by it) to have HandRoom::kRoom to the skirt; 0: none.
float Wanted(const SkirtMesh& mesh, const std::vector<float>& cage, const float p[3], float normal[3])
{
    const std::size_t columns = mesh.columns;
    const auto at = [&cage, columns](std::size_t r, std::size_t c) { return &cage[3 * (r * columns + c % columns)]; };
    float nearest = std::numeric_limits<float>::max();
    float wanted = 0.0f;
    for (std::size_t r = 0; r + 1 < mesh.rows; ++r)
    {
        for (std::size_t c = 0; c < columns; ++c)
        {
            const float* a = at(r, c);
            const float* b = at(r + 1, c);
            const float link[3] = {b[0] - a[0], b[1] - a[1], b[2] - a[2]};
            const float from[3] = {p[0] - a[0], p[1] - a[1], p[2] - a[2]};
            const float length = std::sqrt(std::max(Dot(link, link), 1.0e-10f));
            const float along = Dot(from, link) / length;
            const float held = std::clamp(along, 0.0f, length);
            const float off[3] = {from[0] - link[0] / length * held, from[1] - link[1] / length * held,
                                  from[2] - link[2] / length * held};
            const float distance = Dot(off, off);
            if (distance >= nearest)
            {
                continue;
            }
            nearest = distance;
            // square to the link and to the way round the skirt there, out from the axis
            const float* left = at(r + 1, c + columns - 1);
            const float* right = at(r + 1, c + 1);
            const float round[3] = {right[0] - left[0], right[1] - left[1], right[2] - left[2]};
            float n[3] = {link[1] * round[2] - link[2] * round[1], link[2] * round[0] - link[0] * round[2],
                          link[0] * round[1] - link[1] * round[0]};
            const float* across = at(r + 1, c + columns / 2);
            const float outward[3] = {b[0] - across[0], b[1] - across[1], b[2] - across[2]};
            const float size = std::sqrt(std::max(Dot(n, n), 1.0e-16f)) * (Dot(n, outward) < 0.0f ? -1.0f : 1.0f);
            for (int k = 0; k < 3; ++k)
            {
                normal[k] = n[k] / size;
            }
            const bool edge = (r == 0 && along < 0.0f) || (r + 2 == mesh.rows && along > length);
            const float lets = edge ? std::clamp(1.0f - std::fabs(along - held) / kPastEdge, 0.0f, 1.0f) : 1.0f;
            wanted = lets * std::clamp(HandRoom::kRoom - Dot(off, normal), 0.0f, kMost);
        }
    }
    return wanted;
}

} // namespace

bool HandRoom::Set(const SkinModel& model)
{
    for (int side = 0; side < 2; ++side)
    {
        const std::string s = side == 0 ? "left" : "right";
        Arm arm;
        arm.upper = FindJoint(model, (s + "UpperArm").c_str());
        arm.hand = FindJoint(model, (s + "Hand").c_str());
        const char* points[kPoints] = {"Hand", "MiddleProximal", "LittleProximal", "MiddleDistal", "IndexDistal"};
        for (int k = 0; k < kPoints; ++k)
        {
            arm.points[k] = FindJoint(model, (s + points[k]).c_str());
        }
        m_arms[side] = arm;
    }
    return m_arms[0].upper >= 0 && m_arms[0].hand >= 0 && m_arms[1].upper >= 0 && m_arms[1].hand >= 0;
}

bool HandRoom::Apply(const SkirtMesh& mesh, const std::vector<float>& cage, const SkinModel& model,
                     std::vector<Affine>& turns, float dt)
{
    if (cage.size() != 3 * static_cast<std::size_t>(mesh.rows) * mesh.columns || cage.empty())
    {
        return false;
    }
    const std::vector<Affine> globals = PoseGlobals(model, turns);
    const auto at = [&globals](int j) { return globals[static_cast<std::size_t>(j)].m[3]; };
    bool turned = false;
    for (Arm& arm : m_arms)
    {
        if (arm.upper < 0 || arm.hand < 0)
        {
            continue;
        }
        float most = 0.0f;
        float target[3] = {};
        for (const int point : arm.points)
        {
            float normal[3] = {};
            const float wanted = point >= 0 ? Wanted(mesh, cage, at(point), normal) : 0.0f;
            if (wanted > most)
            {
                most = wanted;
                target[0] = normal[0] * wanted, target[1] = normal[1] * wanted, target[2] = normal[2] * wanted;
            }
        }
        const bool out = Dot(target, target) > Dot(arm.move, arm.move);
        const float follow = 1.0f - std::exp(-std::max(dt, 0.0f) / (out ? kOutSeconds : kBackSeconds));
        for (int k = 0; k < 3; ++k)
        {
            arm.move[k] += (target[k] - arm.move[k]) * follow;
        }
        if (Dot(arm.move, arm.move) < 1.0e-8f)
        {
            continue;
        }
        // the upper arm round the shoulder, from the way to the hand to the way to where it is to be
        const float* shoulder = at(arm.upper);
        const float* hand = at(arm.hand);
        const float from[3] = {hand[0] - shoulder[0], hand[1] - shoulder[1], hand[2] - shoulder[2]};
        const float to[3] = {from[0] + arm.move[0], from[1] + arm.move[1], from[2] + arm.move[2]};
        const std::size_t j = static_cast<std::size_t>(arm.upper);
        Affine placed = Compose(globals[j], TurnFromTo(from, to));
        for (int k = 0; k < 3; ++k)
        {
            placed.m[3][k] = shoulder[k];
        }
        const int parent = model.joints[j].parent;
        const Affine local = parent < 0 ? placed : Compose(placed, Inverse(globals[static_cast<std::size_t>(parent)]));
        turns[j] = Compose(local, Inverse(model.joints[j].localBind));
        turned = true;
    }
    return turned;
}

} // namespace dl
