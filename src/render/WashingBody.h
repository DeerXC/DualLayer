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

inline constexpr float kHinge[kStrips] = {-0.01f, -0.34f, -0.66f}; ///< where the strips are hinged
inline constexpr float kSoft = 0.13f;                              ///< so far round a hinge the bend is spread
inline constexpr float kBelow = 1.6f;                              ///< the model's feet lie so far under the line, so that the ball of the culling is round the cloth

struct Row
{
    float y;
    float left;
    float right;
};
using Panel = std::vector<Row>;

/// The panels of a kind; none: there is no such kind.
inline std::vector<Panel> PanelsOf(const std::string& kind)
{
    if (kind == "sheet")
    {
        return {{{0.0f, -0.62f, 0.62f}, {-1.05f, -0.60f, 0.60f}}};
    }
    if (kind == "towel")
    {
        return {{{0.0f, -0.24f, 0.24f}, {-0.80f, -0.23f, 0.23f}}};
    }
    if (kind == "shirt") // by its hem, the sleeves down
    {
        return {{{0.0f, -0.27f, 0.27f}, {-0.50f, -0.26f, 0.26f}, {-0.64f, -0.20f, 0.20f}, {-0.67f, -0.10f, 0.10f}},
                {{-0.40f, 0.22f, 0.27f}, {-0.60f, 0.20f, 0.36f}, {-0.86f, 0.25f, 0.38f}},
                {{-0.40f, -0.27f, -0.22f}, {-0.60f, -0.36f, -0.20f}, {-0.86f, -0.38f, -0.25f}}};
    }
    if (kind == "trousers")
    {
        return {{{0.0f, -0.21f, 0.21f}, {-0.27f, -0.24f, 0.24f}}, {{-0.25f, 0.005f, 0.24f}, {-0.95f, 0.05f, 0.21f}}, {{-0.25f, -0.24f, -0.005f}, {-0.95f, -0.21f, -0.05f}}};
    }
    if (kind == "dress")
    {
        return {{{0.0f, -0.17f, 0.17f}, {-0.10f, -0.20f, 0.20f}, {-0.30f, -0.17f, 0.17f}, {-0.92f, -0.36f, 0.36f}}};
    }
    if (kind == "socks")
    {
        return {{{0.0f, 0.04f, 0.12f}, {-0.20f, 0.04f, 0.12f}, {-0.28f, 0.04f, 0.20f}}, {{0.0f, -0.14f, -0.06f}, {-0.20f, -0.14f, -0.06f}, {-0.28f, -0.14f, 0.02f}}};
    }
    return {};
}

/// The strips that hold a corner: two below one another, of the left and of the right side.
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
    const float right = std::clamp(0.5f + 0.5f * x / kHalf, 0.0f, 1.0f);
    int left = 255; // the four shares are 255 together
    for (int side = kSides - 1; side >= 0; --side)
    {
        for (int below = 1; below >= 0; --below)
        {
            const std::size_t k = static_cast<std::size_t>(2 * side + below);
            const float share = (side == 1 ? right : 1.0f - right) * (below == 1 ? next : 1.0f - next);
            v.joints[k] = static_cast<std::uint8_t>(1 + side * kStrips + std::min(strip + below, kStrips - 1));
            v.weights[k] = static_cast<std::uint8_t>(k == 0 ? left : std::min(left, static_cast<int>(std::lround(255.0f * share))));
            left -= v.weights[k];
        }
    }
}

/// Adds a panel to `mesh`: a grid with shallow folds that open toward the hem, its front and its back.
inline void AddPanel(const Panel& panel, PropMesh& mesh)
{
    constexpr int kAcross = 8;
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
            for (int c = 0; c <= kAcross; ++c)
            {
                const float x = std::lerp(side(y, &Row::left), side(y, &Row::right), static_cast<float>(c) / kAcross);
                const float slope = (fold(x + 0.01f, y) - fold(x - 0.01f, y)) / 0.02f;
                const float size = std::hypot(slope, 1.0f);
                const float p[3] = {x, y, fold(x, y) + 0.003f * out};
                const float n[3] = {-out * slope / size, 0.0f, out / size};
                const float t[3] = {1.0f / size, 0.0f, slope / size};
                SkinnedVertex v = held::Corner(p, n, t);
                HoldCorner(x, y, v);
                mesh.vertices.push_back(v);
            }
        }
        for (int r = 0; r < down; ++r)
        {
            for (int c = 0; c < kAcross; ++c)
            {
                const std::uint32_t a = base + static_cast<std::uint32_t>(r * (kAcross + 1) + c);
                const std::uint32_t b = a + 1;
                const std::uint32_t d = a + kAcross + 1;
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

/// Where the model of cloth `i` stands.
inline Vec3 FeetOf(const Line& line, std::size_t i)
{
    const Vec3 at = line.At(line.ShareOf(i));
    return {at.x, at.y - kBelow, at.z};
}

/// The model of cloth `i` of `line`: joint 0 holds the line, then the strips of the left side and of the right. False: there is no such kind of cloth.
inline bool MakeCloth(const Line& line, std::size_t i, SkinModel& out)
{
    out = SkinModel{};
    const std::vector<Panel> panels = PanelsOf(line.cloths[i].kind);
    if (panels.empty())
    {
        return false;
    }
    for (int j = 0; j <= kSides * kStrips; ++j)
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
    PropMesh cloth;
    for (const Panel& panel : panels)
    {
        AddPanel(panel, cloth);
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
        held::Part peg;
        peg.shape = "box";
        peg.a[0] = std::lerp(left, right, share);
        peg.a[1] = -0.005f;
        for (int k = 0; k < 3; ++k)
        {
            peg.b[k] = k == 1 ? 0.07f : 0.022f;
        }
        held::Append(cord, held::MeshOf(peg));
    }
    for (SkinnedVertex& v : cord.vertices)
    {
        v.weights[0] = 255;
    }
    const float grey[3] = {0.30f, 0.21f, 0.12f};
    for (const PropMesh* mesh : {&cloth, &cord})
    {
        const float* colour = mesh == &cloth ? line.cloths[i].colour : grey;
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
inline std::vector<Affine> MatricesOf(const SkinModel& model, const Line& line, std::size_t i, float t, float wind)
{
    constexpr float kX[3] = {1, 0, 0};
    std::vector<Affine> turns(model.joints.size());
    for (int side = 0; side < kSides; ++side)
    {
        const std::array<float, kStrips> hangs = Hanging(t, line.ShareOf(i) * line.Long() + (side == 0 ? -kHalf : kHalf), line.Yaw(), wind);
        for (int k = 0; k < kStrips; ++k)
        {
            turns[static_cast<std::size_t>(1 + side * kStrips + k)] = RotationAxis(kX, hangs[static_cast<std::size_t>(k)]);
        }
    }
    return SkinMatrices(model, turns);
}

} // namespace dl::washing
