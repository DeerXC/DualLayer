// ThingLooks.h - how one box of a thing is drawn (docs/DESIGN.md 8, scene/Town.h ThingBox): near the camera as its look, the parts the town
//                 file gives it; farther off as a cube in the colour of its material.
// Who asks:       scene/Things.h AddDraw, which knows the boxes there are now.
// Turn:           the model turns x toward +z; the yaw of a SceneObject turns the other way round Y, so the sign changes here.
// Plain maths, no Windows, no Direct3D: tested without a window (tests/test_things.cpp).
// UNITS: metres. Space: left-handed, +Y up.
#pragma once

#include "scene/SceneData.h"
#include "scene/Town.h"

#include <cmath>

namespace dl::town
{
/// A part's shape in the town file: 0 cube, 1 sphere, 2 cylinder, from here on the meshes of data/close.dlc in its order (docs/DESIGN.md 6.14).
/// KEEP IN SYNC: tools/map/island/parts/pieces.py FIRST.
inline constexpr int kFirstPiece = 3;
/// UNITS: metres from the camera beyond which a thing is drawn as its box and not as its look: a part of a look is a few
/// centimetres (a stroke of chalk is 5 cm), a pixel or less out there, and the looks of the whole island at once fill
/// the table of what is drawn one by one (app/TownSession.h kDrawCapacity) before the figure is put in it
inline constexpr float kLookDistance = 30.0f;
/// UNITS: metres of a box's largest half extent up to which kLookDistance holds; a bigger box keeps its look farther, in
/// proportion (LookDistance): the bars of a portcullis 5 m high are seen across the harbour, and its box there is a wall
inline constexpr float kLookSpan = 0.5f;

/// UNITS: metres. How far from the camera box `b` is drawn as its look: kLookDistance, farther for a box bigger than kLookSpan.
inline float LookDistance(const ThingBox& b)
{
    const float extent = std::fmax(b.half.x, std::fmax(b.half.y, b.half.z));
    return kLookDistance * std::fmax(1.0f, extent / kLookSpan);
}

/// A part of the look of a box: its place turned with the box (the turn of the model: x' = x cos - z sin,
/// z' = x sin + z cos) and moved to the centre of the box; its own turn added to the box's. In the prop states `states`.
inline scene::SceneObject LookPart(const ThingBox& b, const ThingPart& p, unsigned states)
{
    scene::SceneObject o{};
    o.shape = p.shape == 1 ? scene::ShapeKind::Sphere : p.shape == 2 ? scene::ShapeKind::Cylinder : scene::ShapeKind::Cube;
    o.piece = p.shape >= kFirstPiece ? p.shape - kFirstPiece : -1;
    const float c = std::cos(b.yaw);
    const float s = std::sin(b.yaw);
    o.position[0] = b.centre.x + p.at.x * c - p.at.z * s;
    o.position[1] = b.centre.y + p.at.y;
    o.position[2] = b.centre.z + p.at.x * s + p.at.z * c;
    o.scale[0] = p.size.x;
    o.scale[1] = p.size.y;
    o.scale[2] = p.size.z;
    o.tilt = p.tilt;
    for (int k = 0; k < 3; ++k)
    {
        o.colorSrgb[k] = p.colour[k];
    }
    o.glow = p.glow;
    o.shineStrength = 0.08f;
    o.shininess = 16.0f;
    o.states = states;
    o.yaw = -(b.yaw + p.yaw); // as LookBox: the turn of a SceneObject goes the other way round Y
    return o;
}

/// Turns a drawn part round `pivot` by the small angles `lean`, whose x and z the foot of what hangs there goes to. The turn is
/// v + r x v with r = (-lean.z, 0, lean.x): right to half a percent up to 6 degrees. A SceneObject has a tilt and a yaw and no third angle,
/// so a part keeps its axis and loses a turn round it: nothing is lost on a cylinder or a sphere, which is what a lantern is made of.
inline void Lean(scene::SceneObject& o, const Vec3& pivot, const Vec3& lean)
{
    if (lean.x == 0.0f && lean.z == 0.0f)
    {
        return;
    }
    const auto turned = [&lean](const Vec3& v) { return Vec3{v.x - lean.x * v.y, v.y + lean.x * v.x + lean.z * v.z, v.z - lean.z * v.y}; };
    const Vec3 at = turned({o.position[0] - pivot.x, o.position[1] - pivot.y, o.position[2] - pivot.z});
    o.position[0] = pivot.x + at.x;
    o.position[1] = pivot.y + at.y;
    o.position[2] = pivot.z + at.z;
    const Vec3 axis = turned({std::sin(o.tilt) * std::sin(o.yaw), std::cos(o.tilt), std::sin(o.tilt) * std::cos(o.yaw)});
    o.tilt = std::atan2(std::hypot(axis.x, axis.z), axis.y);
    o.yaw = std::atan2(axis.x, axis.z);
}

/// The box as a cube in the colours of its material `m`, in the prop states `states` (some before the storm, or the storm night).
inline scene::SceneObject LookBox(const ThingBox& b, const Material& m, unsigned states)
{
    scene::SceneObject o{};
    o.shape = scene::ShapeKind::Cube;
    o.position[0] = b.centre.x;
    o.position[1] = b.centre.y;
    o.position[2] = b.centre.z;
    o.scale[0] = 2.0f * b.half.x;
    o.scale[1] = 2.0f * b.half.y;
    o.scale[2] = 2.0f * b.half.z;
    for (int k = 0; k < 3; ++k)
    {
        o.colorSrgb[k] = states == scene::kStorm ? m.b[k] : m.a[k];
    }
    o.shineStrength = 0.08f;
    o.shininess = 16.0f;
    o.states = states;
    // WHY minus: the model turns x toward +z by its angle (rect); a SceneObject's yaw turns the other way round Y
    // (DirectX, left-handed). All the boxes of the model so far have yaw 0; tests/test_things.cpp keeps it so.
    o.yaw = -b.yaw;
    return o;
}
} // namespace dl::town
