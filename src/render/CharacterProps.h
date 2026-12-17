// CharacterProps.h - a rigid prop held by a joint (a lantern in the hand, a bag on the hip; docs/DESIGN.md 6.7). Its
// mesh is added to the character's own, every vertex held by that one joint at full weight, so the GPU skinning carries
// it with the joint and the character's draw gives it the figure's light, shadow and outline, with no draw of its own.
// Done once after the model is read and before the GPU has it (Models::AddSkinnedModel); the test prop is a box.
// Header-only and with no Windows, so tests/test_prop.cpp checks it as it is.
#pragma once

#include "render/Material.h"
#include "render/SkinModel.h"

#include <cmath>
#include <cstdint>
#include <string>
#include <utility>
#include <vector>

namespace dl
{

/// A prop's mesh in its own axes (metres, its origin the point that `offset` of AttachProp places), with its one
/// material. The vertices' joints and weights are ignored: AttachProp sets them.
struct PropMesh
{
    std::vector<SkinnedVertex> vertices;
    std::vector<std::uint32_t> indices; ///< three a triangle, clockwise seen from outside (docs/CONVENTIONS.md)
    Material material;
    SkinToon toon;
};

/// A box `size` metres (x, y, z) round its origin, in the linear colour `colour`, lit as a figure is (MToon, its
/// shade a darker share of the colour): four vertices a face, so each face keeps its own normal.
inline PropMesh PropBox(const float size[3], const float colour[3])
{
    PropMesh box;
    for (int axis = 0; axis < 3; ++axis)
    {
        for (int sign = 1; sign >= -1; sign -= 2)
        {
            // the face's normal n and two axes a, b along it with a x b = n, so that the corners below, in the order
            // -a-b, +a-b, +a+b, -a+b, run clockwise seen from outside
            float n[3] = {0, 0, 0};
            float a[3] = {0, 0, 0};
            float b[3] = {0, 0, 0};
            n[axis] = static_cast<float>(sign);
            a[(axis + 1) % 3] = 1.0f;
            b[(axis + 2) % 3] = 1.0f;
            if (sign < 0)
            {
                std::swap(a, b);
            }
            const std::uint32_t first = static_cast<std::uint32_t>(box.vertices.size());
            const float corners[4][2] = {{-1, -1}, {1, -1}, {1, 1}, {-1, 1}};
            for (const auto& c : corners)
            {
                SkinnedVertex v{};
                for (int k = 0; k < 3; ++k)
                {
                    v.position[k] = 0.5f * size[k] * (n[k] + c[0] * a[k] + c[1] * b[k]);
                    v.normal[k] = n[k];
                    v.tangent[k] = a[k]; // u grows along a; the texture's up is +b = n x a, hence w = +1
                }
                v.tangent[3] = 1.0f;
                v.uv[0] = 0.5f * (c[0] + 1.0f);
                v.uv[1] = 0.5f * (1.0f - c[1]);
                box.vertices.push_back(v);
            }
            for (std::uint32_t i : {0u, 1u, 2u, 0u, 2u, 3u})
            {
                box.indices.push_back(first + i);
            }
        }
    }
    box.material.shading = Shading::Character;
    box.toon.mtoon = true;
    for (int k = 0; k < 3; ++k)
    {
        box.material.baseColorFactor[k] = colour[k];
        box.toon.shadeColour[k] = 0.55f * colour[k];
    }
    return box;
}

/// Adds `prop` to `model`, held by the joint named `joint`: placed by `offset` (a turn and a move, in the model's axes
/// with the figure at rest, facing +Z) from where that joint is at rest, every vertex held by that joint alone, with a
/// part and a material of its own. False, with `error` saying why, when the model has no such joint or the prop's
/// indices leave its vertices; the model is then unchanged.
inline bool AttachProp(SkinModel& model, const char* joint, const PropMesh& prop, const Affine& offset,
                       std::string& error)
{
    const int j = FindJoint(model, joint);
    if (j < 0 || j >= kMaxJoints)
    {
        error = std::string("no joint ") + joint + " to hold the prop";
        return false;
    }
    for (std::uint32_t i : prop.indices)
    {
        if (i >= prop.vertices.size())
        {
            error = "a prop's index leaves its vertices";
            return false;
        }
    }
    // the prop at rest in model space: its own axes turned and moved by offset, then moved to the joint
    Affine atRest = offset;
    const Affine rest = RestGlobals(model)[static_cast<std::size_t>(j)];
    for (int k = 0; k < 3; ++k)
    {
        atRest.m[3][k] += rest.m[3][k];
    }
    // then into the space the mesh is bound in. The skinning moves a vertex by inverseBind * global, at rest by
    // inverseBind * rest, so a vertex put at atRest * Inverse(rest) * Inverse(inverseBind) is at atRest at rest and
    // turns with the joint in every pose. A file bound at rest has inverseBind = Inverse(rest) and the place is atRest
    // itself; one bound in another pose (cook.py warns of it) would carry atRest alone off the joint.
    const Affine& bound = model.joints[static_cast<std::size_t>(j)].inverseBind;
    const Affine place = Compose(Compose(atRest, Inverse(rest)), Inverse(bound));
    const auto turn = [&place](const float in[3], float out[3])
    {
        for (int c = 0; c < 3; ++c)
        {
            out[c] = in[0] * place.m[0][c] + in[1] * place.m[1][c] + in[2] * place.m[2][c];
        }
        const float length = std::sqrt(out[0] * out[0] + out[1] * out[1] + out[2] * out[2]);
        for (int c = 0; c < 3 && length > 0.0f; ++c)
        {
            out[c] /= length;
        }
    };
    const std::uint32_t base = static_cast<std::uint32_t>(model.vertices.size());
    for (SkinnedVertex v : prop.vertices)
    {
        const float position[3] = {v.position[0], v.position[1], v.position[2]};
        TransformPoint(place, position, v.position);
        const float normal[3] = {v.normal[0], v.normal[1], v.normal[2]};
        turn(normal, v.normal);
        const float tangent[3] = {v.tangent[0], v.tangent[1], v.tangent[2]};
        turn(tangent, v.tangent);
        v.joints[0] = static_cast<std::uint8_t>(j);
        v.joints[1] = v.joints[2] = v.joints[3] = 0;
        v.weights[0] = 255;
        v.weights[1] = v.weights[2] = v.weights[3] = 0;
        model.vertices.push_back(v);
    }
    SkinPart part;
    part.material = static_cast<int>(model.materials.size());
    part.firstIndex = static_cast<std::uint32_t>(model.indices.size());
    part.indexCount = static_cast<std::uint32_t>(prop.indices.size());
    for (std::uint32_t i : prop.indices)
    {
        model.indices.push_back(base + i);
    }
    model.parts.push_back(part);
    model.materials.push_back(prop.material);
    model.toons.push_back(prop.toon);
    return true;
}

} // namespace dl
