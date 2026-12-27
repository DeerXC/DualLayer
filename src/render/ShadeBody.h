// ShadeBody.h - the flat figures at the windows of the saved homes (scene/Shades.h) as skinned models of four joints: body, head, forearm, and what stands still. The pieces
//               stand in data/shade_parts.tsv, read with the reader of data/held.tsv; a piece is named after its figure and its joint: man.head.
// Plain C++, no Windows: tested without a window (tests/test_homes.cpp). UNITS: metres; the figure's own origin on the sill, y up.
#pragma once

#include "render/HeldThings.h"
#include "scene/Shades.h"

#include <algorithm>
#include <string>
#include <vector>

namespace dl::shades
{

inline constexpr float kBefore = 0.5f * home::Doors::kThick + 0.004f; ///< before the lit pane and behind the bars of the window

inline constexpr float kFlat = 0.02f; ///< the shapes are round in the table, so a slanted arm is as thick as a hanging one, and pressed flat here

struct Body
{
    std::string name;
    SkinModel model;
};

/// The models of the table. On a fault: false, `error` names the line or the piece, and `out` is empty.
inline bool MakeBodies(const std::string& table, std::vector<Body>& out, std::string& error)
{
    const std::string joints[] = {"body", "head", "arm", "still"};
    out.clear();
    std::vector<held::Thing> pieces;
    bool ok = held::Parse(table, pieces, error);
    for (std::size_t i = 0; ok && i < pieces.size(); ++i)
    {
        const std::size_t dot = pieces[i].name.find('.');
        const auto joint = std::find(std::begin(joints), std::end(joints), dot == std::string::npos ? "" : pieces[i].name.substr(dot + 1));
        if (joint == std::end(joints))
        {
            error = pieces[i].name + ": a piece is named FIGURE.body, .head, .arm or .still";
            ok = false;
            break;
        }
        const std::string name = pieces[i].name.substr(0, dot);
        auto body = std::find_if(out.begin(), out.end(), [&name](const Body& b) { return b.name == name; });
        if (body == out.end())
        {
            Body made;
            made.name = name;
            for (const std::string& j : joints)
            {
                SkinJoint bone;
                bone.parent = -1;
                bone.name = j;
                made.model.joints.push_back(bone);
            }
            out.push_back(std::move(made));
            body = out.end() - 1;
        }
        for (const held::Part& part : pieces[i].parts)
        {
            held::AddTo(body->model, held::MeshOf(part), static_cast<int>(joint - std::begin(joints)));
        }
    }
    if (!ok)
    {
        out.clear();
    }
    return ok;
}

/// The matrices of a shade in the frame of its pane: x along it, y up from its lower edge, z out of it.
inline std::vector<Affine> MatricesOf(const Shade& s, float t)
{
    constexpr float kNeck[2] = {0.01f, 0.70f};  // the head nods about it
    constexpr float kElbow[2] = {0.19f, 0.43f}; // KEEP IN SYNC: the upper arms of data/shade_parts.tsv end there
    const Pose pose = PoseAt(s.does, t);
    const auto turned = [](float angle, float x, float y)
    {
        constexpr float kZ[3] = {0, 0, 1};
        Affine m = RotationAxis(kZ, angle); // about (x, y)
        const float centre[3] = {x, y, 0.0f};
        float moved[3];
        TransformPoint(m, centre, moved);
        m.m[3][0] = x - moved[0];
        m.m[3][1] = y - moved[1];
        return m;
    };
    Affine body = turned(pose.lean, 0.0f, 0.0f);
    body.m[3][0] += pose.x;
    body.m[3][1] += pose.y;
    std::vector<Affine> out = {body, Compose(turned(-pose.nod, kNeck[0], kNeck[1]), body), Compose(turned(pose.arm, kElbow[0], kElbow[1]), body), turned(0.0f, 0.0f, 0.0f)};
    for (Affine& m : out)
    {
        for (int row = 0; row < 4; ++row)
        {
            m.m[row][0] *= s.size;
            m.m[row][1] *= s.size;
            m.m[row][2] *= kFlat;
        }
        m.m[3][0] += s.x;
        m.m[3][2] = kBefore;
    }
    return out;
}

} // namespace dl::shades
