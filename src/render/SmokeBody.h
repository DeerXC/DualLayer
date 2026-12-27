// SmokeBody.h - the puffs of scene/Smoke.h as one skinned model: a joint a puff, each puff three balls that lean into one another.
// Plain C++, no Windows: tested without a window (tests/test_smoke.cpp). UNITS: metres.
#pragma once

#include "render/HeldThings.h"
#include "scene/Smoke.h"

#include <cmath>
#include <string>
#include <vector>

namespace dl::smoke
{

/// The model of a chimney's smoke, of puffs of 1 m round the origin; every chimney uses the same one. `steam`: of a pot, in the light of the dusk.
inline SkinModel MakeSmoke(bool steam = false)
{
    PropMesh puff;
    // a wisp is one long drop, so its balls stand on each other, left and right: an S
    constexpr float kDrops[3][4] = {{-0.35f, -0.22f, 0.0f, 0.62f}, {0.35f, 0.05f, 0.0f, 0.66f}, {-0.25f, 0.34f, 0.0f, 0.44f}};
    constexpr float kBalls[3][4] = {{0.0f, 0.0f, 0.0f, 0.72f}, {0.24f, 0.10f, 0.08f, 0.50f}, {-0.22f, 0.07f, -0.10f, 0.54f}}; // x y z across
    for (const auto& b : steam ? kDrops : kBalls)
    {
        held::Part ball;
        ball.shape = "ball";
        for (int k = 0; k < 3; ++k)
        {
            ball.a[k] = b[k];
            ball.b[k] = b[3] * (k == 1 ? 0.85f : 1.0f);
        }
        held::Append(puff, held::Ball(ball));
    }
    const float unit[3] = {1, 1, 1};
    const float white[3] = {0.80f, 0.80f, 0.82f};
    const float thin[3] = {0.60f, 0.55f, 0.62f}; // what is behind it shows in the colour
    PropMesh paint = PropBox(unit, steam ? thin : white); // the material of a figure
    paint.toon.shadeColour[0] = 0.46f;     // the shade of the clouds: blue-grey
    paint.toon.shadeColour[1] = 0.54f;
    paint.toon.shadeColour[2] = 0.68f;
    SkinModel model;
    for (int i = 0; i < kPuffs; ++i)
    {
        SkinJoint joint;
        joint.parent = -1;
        joint.name = "puff" + std::to_string(i);
        model.joints.push_back(joint);
        const std::uint32_t base = static_cast<std::uint32_t>(model.vertices.size());
        for (SkinnedVertex v : puff.vertices)
        {
            v.joints[0] = static_cast<std::uint8_t>(i);
            v.weights[0] = 255;
            model.vertices.push_back(v);
        }
        for (const std::uint32_t k : puff.indices)
        {
            model.indices.push_back(base + k);
        }
    }
    model.parts.push_back({0, 0, static_cast<std::uint32_t>(model.indices.size())});
    model.materials.push_back(paint.material);
    model.toons.push_back(paint.toon);
    return model;
}

/// The matrices of the smoke of `size` at the second `t`; `steam` as of a pot.
inline std::vector<Affine> MatricesOf(float t, float size, bool steam = false)
{
    constexpr float kY[3] = {0, 1, 0};
    std::vector<Affine> skin(static_cast<std::size_t>(kPuffs));
    for (int i = 0; i < kPuffs; ++i)
    {
        const Puff puff = steam ? WispAt(t, i) : PuffAt(t, i);
        Affine& m = skin[static_cast<std::size_t>(i)];
        m = RotationAxis(kY, puff.turn);
        for (int row = 0; row < 3; ++row)
        {
            for (int k = 0; k < 3; ++k)
            {
                m.m[row][k] *= size * (row == 1 ? puff.tall : puff.wide);
            }
        }
        m.m[3][0] = size * puff.from.x;
        m.m[3][1] = size * puff.from.y;
        m.m[3][2] = size * puff.from.z;
    }
    return skin;
}

} // namespace dl::smoke
