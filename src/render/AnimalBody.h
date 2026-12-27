// AnimalBody.h - the bodies of the cats and gulls (docs/DESIGN.md 6.5): the files of data/animals, and a pose of scene/Animals.h into their matrices.
// Method:  a body is a skin file as the people have one (render/SkinModel.h), baked by tools/art/animals.py. So an animal goes through the draw of the
//          people (render/ModelsSkinned.cpp) with its light, its shadow and its wetness, and there is no second path.
// Colours: the skin is cut along the edges of the coat, and each colour is a draw: no texture, and an edge as clean as the outline.
// Wings:   a gull has its wings twice, folded and spread; those that are not seen are drawn together to a point, as a thing that nobody holds.
// Plain C++, no Windows: tested without a window (tests/test_animals.cpp).
#pragma once

#include "render/SkinModel.h"
#include "scene/Animals.h"

#include <algorithm>
#include <cmath>
#include <string>
#include <vector>

namespace dl::animals
{

/// One body of data/animals.
struct BodyModel
{
    std::string name;
    SkinModel model;
};

/// Reads the body `name`. On a fault: false, and `error` says which.
inline bool ReadBody(const std::string& name, BodyModel& out, std::string& error)
{
    const std::string path = "data/animals/" + name + ".dls";
    out.name = name;
    if (!ReadSkinModel(path, out.model, error))
    {
        return false;
    }
    for (std::size_t j = 0; j < JointCount; ++j)
    {
        if (out.model.joints.size() != JointCount || out.model.joints[j].name != kJointNames[j])
        {
            error = path + ": its joints are not those of scene/Animals.h (python tools/art/animals.py makes it anew)";
            return false;
        }
    }
    return true;
}

/// Where a joint is with the animal at rest. The bodies stand without a turn there, so it is what the bind takes away. UNITS: metres.
inline Vec3 RestOf(const SkinModel& model, int joint)
{
    const Affine& bind = model.joints[static_cast<std::size_t>(joint)].inverseBind;
    return {-bind.m[3][0], -bind.m[3][1], -bind.m[3][2]};
}

/// What `part` moves comes out `size` times as large, measured from the point that is `at` in the body at rest: p' = c + size * (p - c).
inline void SizeAbout(Affine& part, const Vec3& at, const Affine& body, float size)
{
    const float rest[3] = {at.x, at.y, at.z};
    float centre[3];
    TransformPoint(body, rest, centre);
    for (int axis = 0; axis < 3; ++axis)
    {
        for (int row = 0; row < 4; ++row)
        {
            part.m[row][axis] *= size;
        }
        part.m[3][axis] += (1.0f - size) * centre[axis];
    }
}

/// The matrices of `pose`, a joint each.
inline std::vector<Affine> MatricesOf(const SkinModel& model, const Pose& pose)
{
    constexpr float kX[3] = {1, 0, 0};
    constexpr float kY[3] = {0, 1, 0};
    constexpr float kZ[3] = {0, 0, 1};
    std::vector<Affine> turns(model.joints.size());
    for (int j = 0; j < JointCount; ++j)
    {
        const Turn& t = pose.turns[static_cast<std::size_t>(j)];
        turns[static_cast<std::size_t>(j)] = Compose(Compose(RotationAxis(kZ, t.roll), RotationAxis(kX, t.pitch)), RotationAxis(kY, t.yaw));
    }
    std::vector<Affine> skin = SkinMatrices(model, turns);
    for (Affine& part : skin) // the breath and the lean of a cat: a shear from the ground up, where a turn would push the paws over the floor
    {
        for (auto& row : part.m)
        {
            row[0] += pose.leans[0] * row[1];
            row[2] += pose.leans[1] * row[1];
            row[1] *= pose.rises;
        }
    }
    const auto hide = [&skin](int joint) { skin[static_cast<std::size_t>(joint)] = Affine{{{0, 0, 0}, {0, 0, 0}, {0, 0, 0}, {0, 0, 0}}}; };
    if (pose.crouch > 0.0f) // the legs of a gull are one part: drawn in to the body, for a knee that is not seen
    {
        const Vec3 hip = RestOf(model, Legs);
        SizeAbout(skin[Legs], hip, skin[Body], 1.0f - pose.crouch / hip.y);
    }
    // the lids lie on the skin round the eye when they are shut; open, they are drawn in to stay under the cheek
    constexpr float kDrawnIn = 0.84f;
    constexpr float kUnder = 0.10f, kAtTheEye = 0.60f; // of the way: still under the cheek, and well over the ball of the eye
    const float shut = (kLidsOpen - pose.turns[Lids].pitch) / (kLidsOpen - kLidsShut);
    SizeAbout(skin[Lids], RestOf(model, Lids), skin[Head], std::lerp(kDrawnIn, 1.0f, std::clamp((shut - kUnder) / (kAtTheEye - kUnder), 0.0f, 1.0f)));
    if (pose.spread)
    {
        SizeAbout(skin[Folded], RestOf(model, Folded), skin[Body], pose.folded);
        for (const int wing : {LeftInner, LeftOuter, RightInner, RightOuter})
        {
            SizeAbout(skin[static_cast<std::size_t>(wing)], RestOf(model, wing < RightInner ? LeftInner : RightInner), skin[Body], pose.open);
        }
    }
    else
    {
        for (const int wing : {LeftInner, LeftOuter, RightInner, RightOuter})
        {
            hide(wing);
        }
    }
    return skin;
}

} // namespace dl::animals
