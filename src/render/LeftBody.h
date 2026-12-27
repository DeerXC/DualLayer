// LeftBody.h - the things of scene/LeftThings.h as skinned models of one joint: a draw for each colour (data/left_things.tsv, read with the reader of
//              data/held.tsv, whose shapes these are).
// Plain C++, no Windows: tested without a window (tests/test_left.cpp). UNITS: metres, the thing on the ground at the origin, its front to +z.
#pragma once

#include "render/HeldThings.h"
#include "scene/LeftThings.h"

#include <string>
#include <vector>

namespace dl::left
{

struct Body
{
    std::string name;
    SkinModel model;
};

/// The models of the table. On a fault: false, `error` names the line, and `out` is empty.
inline bool MakeBodies(const std::string& table, std::vector<Body>& out, std::string& error)
{
    out.clear();
    std::vector<held::Thing> things;
    if (!held::Parse(table, things, error))
    {
        return false;
    }
    for (const held::Thing& thing : things)
    {
        Body body;
        body.name = thing.name;
        SkinJoint joint;
        joint.parent = -1;
        joint.name = "thing";
        body.model.joints.push_back(joint);
        for (const held::Part& part : thing.parts)
        {
            held::AddTo(body.model, held::MeshOf(part), 0);
        }
        out.push_back(std::move(body));
    }
    return true;
}

/// The matrix of a thing: leaned first, then turned, as its row says; the wind on top.
inline std::vector<Affine> MatricesOf(const Left& l, float t, float wind)
{
    constexpr float kX[3] = {1, 0, 0};
    constexpr float kY[3] = {0, 1, 0};
    constexpr float kZ[3] = {0, 0, 1};
    const Vec3 rocked = Rocked(l, t, wind);
    return {Compose(Compose(RotationAxis(kY, rocked.y), Compose(RotationAxis(kZ, l.roll + rocked.z), RotationAxis(kX, l.pitch + rocked.x))), RotationAxis(kY, l.yaw))};
}

} // namespace dl::left
