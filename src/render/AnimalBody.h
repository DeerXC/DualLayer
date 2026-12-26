// AnimalBody.h - the bodies of the cats and gulls (docs/DESIGN.md 6.5): data/animal_parts.tsv made into skinned models, and a pose of
//                scene/Animals.h into their matrices.
// Method:  the parts are the shapes of render/HeldThings.h; each hangs on one joint with its whole weight. So an animal goes through the draw of
//          the people (render/ModelsSkinned.cpp) with its light, its shadow and its wetness, and there is no second path.
// Colours: all parts of one colour are one draw, whatever joint they hang on: a gull is five draws.
// Wings:   a gull has its wings twice, folded and spread; those that are not seen are drawn together to a point, as a thing that nobody holds.
// Plain C++, no Windows: tested without a window (tests/test_animals.cpp).
#pragma once

#include "render/HeldThings.h"
#include "scene/Animals.h"

#include <algorithm>
#include <string>
#include <vector>

namespace dl::animals
{

struct JointRest
{
    int parent;
    float at[3]; ///< UNITS: metres: where it turns, in the animal at rest
};

/// Where the joints of a kind are; one that the kind has no part for does no harm.
inline JointRest RestOf(bool cat, int joint)
{
    static constexpr JointRest kGull[JointCount] = {{-1, {0, 0.17f, 0}}, {Body, {0, 0.225f, 0.12f}}, {Body, {0, 0.2f, 0}}, {Body, {0, 0.13f, 0}}, {Body, {-0.035f, 0.225f, 0.03f}}, {LeftInner, {-0.31f, 0.236f, 0.04f}},
                                                    {Body, {0.035f, 0.225f, 0.03f}}, {RightInner, {0.31f, 0.236f, 0.04f}}, {Body, {0, 0, 0}}, {Tail1, {0, 0, 0}}, {Tail2, {0, 0, 0}}, {Tail3, {0, 0, 0}}};
    static constexpr JointRest kCat[JointCount] = {{-1, {0, 0, 0}}, {Body, {0, 0.295f, 0.04f}}, {Body, {0, 0, 0}}, {Body, {0, 0, 0}}, {Body, {0, 0, 0}}, {LeftInner, {0, 0, 0}},
                                                   {Body, {0, 0, 0}}, {RightInner, {0, 0, 0}}, {Body, {0, 0.045f, -0.165f}}, {Tail1, {0.055f, 0.022f, -0.215f}}, {Tail2, {0.125f, 0.02f, -0.2f}}, {Tail3, {0.165f, 0.019f, -0.13f}}};
    return cat ? kCat[joint] : kGull[joint];
}

/// One body of data/animal_parts.tsv.
struct BodyModel
{
    std::string name;
    SkinModel model;
};

/// Makes the bodies of `table`. On a fault: false, `error` names it, and `out` is empty.
inline bool MakeBodies(const std::string& table, std::vector<BodyModel>& out, std::string& error)
{
    out.clear();
    std::vector<held::Thing> rows;
    // held::Parse keeps the parts of one name together under its first joint, so each joint of an animal is read as a thing of its own
    std::string text;
    const bool named = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
    {
        const bool known = cells.size() == 6 && std::any_of(std::begin(kJointNames), std::end(kJointNames), [&](const char* j) { return cells[1] == j; });
        if (!known)
        {
            return tsv::Fail(error, number, "a part of an animal hangs on one of the joints of scene/Animals.h");
        }
        text += cells[0] + "/" + cells[1];
        for (std::size_t i = 1; i < cells.size(); ++i)
        {
            text += "\t" + cells[i];
        }
        text += "\n";
        return true;
    });
    if (!named || !held::Parse(text, rows, error))
    {
        return false;
    }
    for (const held::Thing& row : rows)
    {
        const std::string name = row.name.substr(0, row.name.find('/'));
        if (out.empty() || out.back().name != name)
        {
            out.push_back({name, {}});
            for (int j = 0; j < JointCount; ++j)
            {
                const JointRest rest = RestOf(name.rfind("cat", 0) == 0, j);
                SkinJoint joint;
                joint.parent = rest.parent;
                joint.name = kJointNames[j];
                for (int k = 0; k < 3; ++k)
                {
                    joint.localBind.m[3][k] = rest.at[k] - (rest.parent < 0 ? 0.0f : RestOf(name.rfind("cat", 0) == 0, rest.parent).at[k]);
                    joint.inverseBind.m[3][k] = -rest.at[k];
                }
                out.back().model.joints.push_back(joint);
            }
        }
        const int joint = FindJoint(out.back().model, row.joint.c_str());
        for (const held::Part& part : row.parts)
        {
            SkinModel& model = out.back().model;
            const PropMesh mesh = held::MeshOf(part);
            // the draw of this colour, or a new one; its indices are put in before those of the draws after it
            std::size_t p = 0;
            while (p < model.parts.size() && !std::equal(part.colour, part.colour + 3, model.materials[static_cast<std::size_t>(model.parts[p].material)].baseColorFactor))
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
    }
    return true;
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
    for (int row = 0; row < 3 && pose.breath != 1.0f; ++row) // after the joints: the head and the tail keep their size
    {
        for (int axis : {0, 2})
        {
            skin[Body].m[axis][row] *= pose.breath;
        }
    }
    const auto hide = [&skin](int joint) { skin[static_cast<std::size_t>(joint)] = Affine{{{0, 0, 0}, {0, 0, 0}, {0, 0, 0}, {0, 0, 0}}}; };
    if (pose.spread)
    {
        hide(Folded);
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
