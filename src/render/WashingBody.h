// WashingBody.h - the cloths of scene/Washing.h as skinned models: each with its stretch of the line, which goes half way to its neighbours.
// Why so:  a figure is left out of the picture by a ball round its feet (render/Culling.h FigureOutside); a whole line in one model would vanish
//          when its middle leaves the picture.
// Shapes:  a cloth is one or more panels, each told by a few rows of a height and two sides; it has a front and a back, a hair's breadth apart.
// Plain C++, no Windows: tested without a window (tests/test_washing.cpp). UNITS: metres, y down from the line.
#pragma once

#include "render/HeldThings.h"
#include "scene/Washing.h"

#include <algorithm>
#include <cmath>
#include <string>
#include <vector>

namespace dl::washing
{

inline constexpr float kHinge[kStrips] = {-0.01f, -0.22f, -0.45f, -0.70f}; ///< where the strips are hinged
inline constexpr float kSoft = 0.11f;                              ///< so far round a hinge the bend is spread
inline constexpr float kBelow = 1.6f;                              ///< the model's feet lie so far under the line, so that the ball of the culling is round the cloth

struct Row
{
    float y;
    float left;
    float right;
};
using Panel = std::vector<Row>;

/// A kind of cloth: its panels, and what is painted on them a shade darker: folds that open toward the hem, and the neck, where the inside shows.
struct Cut
{
    std::vector<Panel> panels;
    std::vector<Panel> shades;
};

/// A fold at x, from height `y0` down to `y1`, there `wide` metres and leaning by `lean`.
inline Panel Fold(float x, float y0, float y1, float wide, float lean = 0.0f)
{
    return {{y0, x - 0.002f, x + 0.002f}, {y1, x + lean - 0.5f * wide, x + lean + 0.5f * wide}};
}

/// The cut of a kind; without panels: there is no such kind.
inline Cut CutOf(const std::string& kind)
{
    if (kind == "sheet")
    {
        return {{{{0.0f, -0.62f, 0.62f}, {-1.05f, -0.60f, 0.60f}}},
                {Fold(-0.47f, -0.02f, -1.05f, 0.09f, 0.03f), Fold(-0.16f, -0.30f, -1.05f, 0.11f, -0.04f), Fold(0.14f, -0.14f, -1.05f, 0.07f, 0.03f), Fold(0.47f, -0.02f, -1.05f, 0.10f, -0.05f)}};
    }
    if (kind == "towel")
    {
        return {{{{0.0f, -0.24f, 0.24f}, {-0.80f, -0.23f, 0.23f}}},
                {{{-0.66f, -0.231f, 0.231f}, {-0.70f, -0.231f, 0.231f}}, Fold(-0.10f, -0.12f, -0.64f, 0.05f, 0.02f)}}; // a stripe near the hem
    }
    if (kind == "shirt") // by the shoulders
    {
        return {{{{0.0f, -0.20f, 0.20f}, {-0.05f, -0.25f, 0.25f}, {-0.28f, -0.235f, 0.235f}, {-0.70f, -0.26f, 0.26f}},
                 {{-0.01f, 0.18f, 0.22f}, {-0.09f, 0.22f, 0.33f}, {-0.38f, 0.27f, 0.41f}},
                 {{-0.01f, -0.22f, -0.18f}, {-0.09f, -0.33f, -0.22f}, {-0.38f, -0.41f, -0.27f}}},
                {{{0.0f, -0.10f, 0.10f}, {-0.05f, -0.085f, 0.085f}, {-0.085f, -0.045f, 0.045f}, {-0.095f, -0.01f, 0.01f}},
                 {{-0.10f, 0.215f, 0.225f}, {-0.30f, 0.215f, 0.24f}}, {{-0.10f, -0.225f, -0.215f}, {-0.30f, -0.24f, -0.215f}}, // under the arms
                 Fold(-0.12f, -0.32f, -0.70f, 0.06f, 0.02f), Fold(0.13f, -0.22f, -0.70f, 0.07f, -0.03f)}};
    }
    if (kind == "trousers")
    {
        return {{{{0.0f, -0.21f, 0.21f}, {-0.27f, -0.24f, 0.24f}}, {{-0.25f, 0.005f, 0.24f}, {-0.95f, 0.05f, 0.21f}}, {{-0.25f, -0.24f, -0.005f}, {-0.95f, -0.21f, -0.05f}}},
                {{{0.0f, -0.21f, 0.21f}, {-0.035f, -0.213f, 0.213f}}, Fold(0.12f, -0.30f, -0.95f, 0.045f), Fold(-0.12f, -0.18f, -0.95f, 0.045f)}}; // the band
    }
    if (kind == "dress")
    {
        return {{{{0.0f, -0.17f, 0.17f}, {-0.10f, -0.20f, 0.20f}, {-0.30f, -0.17f, 0.17f}, {-0.92f, -0.36f, 0.36f}}},
                {{{0.0f, -0.09f, 0.09f}, {-0.06f, -0.07f, 0.07f}, {-0.09f, -0.02f, 0.02f}}, Fold(-0.10f, -0.31f, -0.92f, 0.08f, -0.10f), Fold(0.02f, -0.40f, -0.92f, 0.07f), Fold(0.11f, -0.31f, -0.92f, 0.08f, 0.11f)}};
    }
    if (kind == "flag")
    {
        return {{{{0.0f, -0.17f, 0.17f}, {-0.40f, -0.008f, 0.008f}}}, {{{0.0f, -0.17f, 0.17f}, {-0.035f, -0.155f, 0.155f}}}}; // the seam over the line
    }
    if (kind == "socks")
    {
        Cut cut;
        for (const float x : {-0.13f, 0.05f})
        {
            cut.panels.push_back({{0.0f, x, x + 0.075f}, {-0.18f, x + 0.008f, x + 0.068f}, {-0.235f, x + 0.006f, x + 0.095f}, {-0.275f, x + 0.03f, x + 0.13f}, {-0.295f, x + 0.065f, x + 0.115f}});
            cut.shades.push_back({{0.0f, x, x + 0.075f}, {-0.04f, x + 0.002f, x + 0.073f}}); // the cuff, and the toe
            cut.shades.push_back({{-0.245f, x + 0.095f, x + 0.102f}, {-0.275f, x + 0.09f, x + 0.13f}, {-0.295f, x + 0.08f, x + 0.115f}});
        }
        return cut;
    }
    return {};
}

/// The strips that hold a corner: two below one another, in the two columns beside it.
inline void HoldCorner(float x, float y, SkinnedVertex& v)
{
    int strip = 0;
    float next = 0.0f;
    for (int k = 1; k < kStrips; ++k)
    {
        const float into = std::clamp((kHinge[k] + kSoft - y) / (2.0f * kSoft), 0.0f, 1.0f);
        if (into > 0.0f)
        {
            strip = k - 1;
            next = into;
        }
    }
    const float place = std::clamp((x - ColumnAt(0)) / kApart, 0.0f, static_cast<float>(kColumns - 1) - 0.001f);
    const int column = static_cast<int>(place);
    const float right = place - static_cast<float>(column);
    int left = 255; // the four shares are 255 together
    for (int side = 1; side >= 0; --side)
    {
        for (int below = 1; below >= 0; --below)
        {
            const std::size_t k = static_cast<std::size_t>(2 * side + below);
            const float share = (side == 1 ? right : 1.0f - right) * (below == 1 ? next : 1.0f - next);
            v.joints[k] = static_cast<std::uint8_t>(1 + (column + side) * kStrips + std::min(strip + below, kStrips - 1));
            v.weights[k] = static_cast<std::uint8_t>(k == 0 ? left : std::min(left, static_cast<int>(std::lround(255.0f * share))));
            left -= v.weights[k];
        }
    }
}

/// Adds a panel to `mesh`: a grid of `across` squares with shallow folds that open toward the hem, its front and its back, each `off` metres from the middle.
inline void AddPanel(const Panel& panel, int across, float off, PropMesh& mesh)
{
    const float high = panel.front().y - panel.back().y;
    const int down = std::max(2, static_cast<int>(std::ceil(high / 0.07f)));
    const auto side = [&panel](float y, float Row::* which)
    {
        std::size_t i = 0;
        while (i + 2 < panel.size() && y < panel[i + 1].y)
        {
            ++i;
        }
        const float t = std::clamp((panel[i].y - y) / (panel[i].y - panel[i + 1].y), 0.0f, 1.0f);
        return std::lerp(panel[i].*which, panel[i + 1].*which, t);
    };
    const auto fold = [](float x, float y) { return 0.024f * std::min(1.0f, 0.35f - y) * std::sin(17.0f * x + 1.5f * y); };
    for (int face = 0; face < 2; ++face)
    {
        const float out = face == 0 ? 1.0f : -1.0f;
        const std::uint32_t base = static_cast<std::uint32_t>(mesh.vertices.size());
        for (int r = 0; r <= down; ++r)
        {
            const float y = panel.front().y - high * static_cast<float>(r) / static_cast<float>(down);
            for (int c = 0; c <= across; ++c)
            {
                const float x = std::lerp(side(y, &Row::left), side(y, &Row::right), static_cast<float>(c) / static_cast<float>(across));
                const float slope = (fold(x + 0.01f, y) - fold(x - 0.01f, y)) / 0.02f;
                const float size = std::hypot(slope, 1.0f);
                const float p[3] = {x, y, fold(x, y) + off * out};
                const float n[3] = {-out * slope / size, 0.0f, out / size};
                const float t[3] = {1.0f / size, 0.0f, slope / size};
                SkinnedVertex v = held::Corner(p, n, t);
                HoldCorner(x, y, v);
                mesh.vertices.push_back(v);
            }
        }
        for (int r = 0; r < down; ++r)
        {
            for (int c = 0; c < across; ++c)
            {
                const std::uint32_t a = base + static_cast<std::uint32_t>(r * (across + 1) + c);
                const std::uint32_t b = a + 1;
                const std::uint32_t d = a + across + 1;
                const std::uint32_t e = d + 1;
                // clockwise seen from outside, in the left-handed axes of the game (docs/CONVENTIONS.md)
                for (const std::uint32_t i : face == 0 ? std::array<std::uint32_t, 6>{a, d, e, a, e, b} : std::array<std::uint32_t, 6>{a, e, d, a, b, e})
                {
                    mesh.indices.push_back(i);
                }
            }
        }
    }
}

inline constexpr int kWall = 1 + kColumns * kStrips; ///< the joint of the wall; the next one is the middle of the line

/// How much of the push of its middle a line has at a share of its length.
inline float GivesAt(float share) { return 4.0f * share * (1.0f - share); }

/// Where the model of cloth `i` stands.
inline Vec3 FeetOf(const Line& line, std::size_t i)
{
    const Vec3 at = line.At(line.ShareOf(i));
    return {at.x, at.y - kBelow, at.z};
}

/// The model of cloth `i` of `line`: joint 0 holds the line, then the strips, column by column, then the wall and the
/// middle of the line, between which the line gives. False: there is no such kind of cloth.
inline bool MakeCloth(const Line& line, std::size_t i, SkinModel& out)
{
    out = SkinModel{};
    const Cut cut = CutOf(line.cloths[i].kind);
    const std::vector<Panel>& panels = cut.panels;
    if (panels.empty())
    {
        return false;
    }
    for (int j = 0; j <= kColumns * kStrips; ++j)
    {
        const int strip = (j + kStrips - 1) % kStrips; // of its side, from the top
        SkinJoint joint;
        joint.parent = j == 0 ? -1 : strip == 0 ? 0 : j - 1;
        joint.name = j == 0 ? "line" : "strip" + std::to_string(j);
        const float y = j == 0 ? 0.0f : kBelow + kHinge[strip];
        joint.localBind.m[3][1] = y - (j == 0 || strip == 0 ? 0.0f : kBelow + kHinge[strip - 1]);
        joint.inverseBind.m[3][1] = -y;
        out.joints.push_back(joint);
    }
    for (const char* name : {"wall", "middle"})
    {
        SkinJoint joint;
        joint.parent = -1;
        joint.name = name;
        out.joints.push_back(joint);
    }
    PropMesh cloth;
    PropMesh shades;
    for (const Panel& panel : panels)
    {
        AddPanel(panel, 8, 0.003f, cloth);
    }
    for (const Panel& panel : cut.shades)
    {
        AddPanel(panel, 8, 0.012f, shades);
    }
    // the stretch of the line, in the axes of the model: x along it
    const std::size_t count = line.cloths.size();
    const float mine = line.ShareOf(i);
    const float from = i == 0 ? 0.0f : 0.5f * (mine + line.ShareOf(i - 1));
    const float to = i + 1 == count ? 1.0f : 0.5f * (mine + line.ShareOf(i + 1));
    held::Part rope;
    rope.shape = "cord";
    rope.r[0] = 0.009f;
    constexpr int kPieces = 4;
    for (int k = 0; k <= kPieces; ++k)
    {
        const float share = std::lerp(from, to, static_cast<float>(k) / kPieces);
        rope.line.insert(rope.line.end(), {(share - mine) * line.Long(), line.At(share).y - line.At(mine).y, 0.0f});
    }
    PropMesh cord = held::Cord(rope);
    for (SkinnedVertex& v : cord.vertices)
    {
        const float share = mine + v.position[0] / line.Long();
        v.joints[0] = static_cast<std::uint8_t>(kWall);
        v.joints[1] = static_cast<std::uint8_t>(kWall + 1);
        v.weights[1] = static_cast<std::uint8_t>(std::lround(255.0f * std::clamp(GivesAt(share), 0.0f, 1.0f)));
        v.weights[0] = static_cast<std::uint8_t>(255 - v.weights[1]);
    }
    // the hooks in the walls
    PropMesh pegs;
    const auto box = [&pegs](float x, float y, float wide, float high)
    {
        held::Part part;
        part.shape = "box";
        part.a[0] = x;
        part.a[1] = y;
        part.b[0] = wide;
        part.b[1] = high;
        part.b[2] = wide;
        held::Append(pegs, held::MeshOf(part));
    };
    for (const float end : {0.0f, 1.0f})
    {
        if ((end == 0.0f && i == 0) || (end == 1.0f && i + 1 == count))
        {
            box((end - mine) * line.Long(), line.At(end).y - line.At(mine).y, 0.05f, 0.09f);
        }
    }
    for (SkinnedVertex& v : pegs.vertices)
    {
        v.joints[0] = static_cast<std::uint8_t>(kWall);
        v.weights[0] = 255;
    }
    held::Append(cord, pegs);
    pegs = {};
    // the pegs, near the two upper corners
    for (const float share : {0.12f, 0.88f})
    {
        float left = 10.0f;
        float right = -10.0f;
        for (const Panel& panel : panels)
        {
            left = panel.front().y == 0.0f ? std::min(left, panel.front().left) : left;
            right = panel.front().y == 0.0f ? std::max(right, panel.front().right) : right;
        }
        box(std::lerp(left, right, share), -0.005f, 0.022f, 0.07f);
    }
    for (SkinnedVertex& v : pegs.vertices)
    {
        v.weights[0] = 255;
    }
    held::Append(cord, pegs);
    const float grey[3] = {0.30f, 0.21f, 0.12f};
    for (const PropMesh* mesh : {&cloth, &shades, &cord})
    {
        float colour[3];
        for (int k = 0; k < 3; ++k)
        {
            colour[k] = mesh == &cord ? grey[k] : line.cloths[i].colour[k] * (mesh == &cloth ? 1.0f : 0.62f);
        }
        const float unit[3] = {1, 1, 1};
        PropMesh paint = PropBox(unit, colour); // the material of a figure
        for (int k = 0; k < 3; ++k)
        {
            paint.toon.shadeColour[k] = 0.62f * colour[k];
        }
        const std::uint32_t base = static_cast<std::uint32_t>(out.vertices.size());
        out.parts.push_back({static_cast<int>(out.materials.size()), static_cast<std::uint32_t>(out.indices.size()), static_cast<std::uint32_t>(mesh->indices.size())});
        out.materials.push_back(paint.material);
        out.toons.push_back(paint.toon);
        for (SkinnedVertex v : mesh->vertices)
        {
            v.position[1] += kBelow;
            out.vertices.push_back(v);
        }
        for (const std::uint32_t k : mesh->indices)
        {
            out.indices.push_back(base + k);
        }
    }
    return true;
}

/// The matrices of cloth `i` of `line` at the second `t`.
inline std::vector<Affine> MatricesOf(const SkinModel& model, const Line& line, std::size_t i, const wind::Air& air)
{
    constexpr float kX[3] = {1, 0, 0};
    std::vector<Affine> turns(model.joints.size());
    const float gives = Gives(air, line.Yaw(), BlowsAt(air, line, 0.5f * line.Long()));
    turns[0].m[3][2] = gives * GivesAt(line.ShareOf(i));
    turns[kWall + 1].m[3][2] = gives;
    constexpr float kZ[3] = {0, 0, 1};
    for (int column = 0; column < kColumns; ++column)
    {
        const float along = line.ShareOf(i) * line.Long() + ColumnAt(column);
        const float blows = BlowsAt(air, line, along);
        const std::array<float, kStrips> hangs = Hanging(air, along, line.Yaw(), blows);
        const Affine drag = RotationAxis(kZ, Drags(air, along, line.Yaw(), blows));
        for (int k = 0; k < kStrips; ++k)
        {
            turns[static_cast<std::size_t>(1 + column * kStrips + k)] = Compose(RotationAxis(kX, hangs[static_cast<std::size_t>(k)]), drag);
        }
    }
    return SkinMatrices(model, turns);
}

} // namespace dl::washing
