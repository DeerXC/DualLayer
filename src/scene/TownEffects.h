// TownEffects.h - what the town loop draws as objects of its own: the sea round the eye, a line of bunting with its knot and the placeholder of a person.
// Sea:       one grid before the storm and one after it (render/MeshData.h MakeSeaGrid, finer near its middle), centred under the eye and wider
//            than the far plane; past its square and the far plane the sky's pass draws the sea on to the horizon with the
//            grid's own shading (shaders/seawaves.hlsli SeaGridHolds, water.hlsli SeaShade), so the sea has no edge. The
//            waves move its vertices (shaders/seawaves.hlsli, scene::kMatSea). The waves are a function of the place in the world, so the grid moving under the eye (in
//            steps of kSeaSnap) does not slide them.
// Bunting:   a line of flags between two ends (scene/Ties.h), built every frame.
// Person:    a cloak, a head and a nose: the placeholder of a person who talks, until the characters are made.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_effects.cpp).
// UNITS: metres, seconds.
#pragma once

#include "scene/Camera.h" // Vec3
#include "scene/SceneData.h"
#include "scene/Wind.h"

#include <algorithm>
#include <cmath>
#include <iterator>
#include <vector>

namespace dl::town
{

inline constexpr float kViewDistance =
    300.0f; ///< UNITS: metres: the far plane (render/Projection.h) must not be beyond it
/// UNITS: metres: half the side of the sea plane. KEEP IN SYNC: shaders/seawaves.hlsli SEA_HALF (tests/test_sea.cpp)
inline constexpr float kSeaHalf = kViewDistance + 60.0f;
/// UNITS: metres: the plane moves in steps of this. KEEP IN SYNC: shaders/seawaves.hlsli SEA_SNAP
inline constexpr float kSeaSnap = 20.0f;
inline constexpr float kSinkSeconds = 0.55f;             ///< UNITS: seconds a body sinks in water before it comes back

/// Adds the sea at `level` (metres), as far as the eye can see on every side (the island has sea all round), to
/// out[count ..). Returns the new count. Its colours are the set of light's (shaders/reflect.hlsli SeaBody).
inline int AddSea(const Vec3& eye, scene::SceneObject* out, int count, int capacity, float level)
{
    const float cx = kSeaSnap * std::floor(eye.x / kSeaSnap + 0.5f);
    const float cz = kSeaSnap * std::floor(eye.z / kSeaSnap + 0.5f);
    const unsigned masks[2] = {scene::kIntact, scene::kStorm};
    for (int k = 0; k < 2 && out != nullptr && count >= 0 && count < capacity; ++k)
    {
        scene::SceneObject o{};
        o.shape = scene::ShapeKind::SeaGrid; // in metres: the world matrix only moves it
        o.position[0] = cx;
        o.position[1] = level;
        o.position[2] = cz;
        o.scale[0] = 1.0f;
        o.scale[1] = 1.0f;
        o.scale[2] = 1.0f;
        o.shineStrength = 0.6f;
        o.shininess = 60.0f;
        o.checker = scene::kMatSea; // drawn as the sea: swells, the sky in it
        o.glow = 1.0f;              // (water: how opaque)
        o.states = masks[k];
        out[count++] = o;
    }
    return count;
}

/// The placeholder of a person at `feet`, the head turned to `headYaw` (the nose shows where), `height` metres tall, in the prop
/// states `states`. Returns the new count.
inline int AddPerson(const Vec3& feet, float headYaw, float height, const float (&color)[3], unsigned states,
                     scene::SceneObject* out, int count, int capacity)
{
    constexpr float kHead = 0.24f; // UNITS: metres
    if (count + 3 > capacity)
    {
        return count;
    }
    const float body = height - kHead;
    scene::SceneObject cloak{};
    cloak.shape = scene::ShapeKind::Cylinder;
    cloak.position[0] = feet.x;
    cloak.position[1] = feet.y + 0.5f * body;
    cloak.position[2] = feet.z;
    cloak.scale[0] = cloak.scale[2] = 0.42f;
    cloak.scale[1] = body;
    std::copy(std::begin(color), std::end(color), cloak.colorSrgb);
    cloak.states = states;
    scene::SceneObject head = cloak;
    head.shape = scene::ShapeKind::Sphere;
    head.position[1] = feet.y + body + 0.5f * kHead;
    head.scale[0] = head.scale[1] = head.scale[2] = kHead;
    head.colorSrgb[0] = 0.86f;
    head.colorSrgb[1] = 0.70f;
    head.colorSrgb[2] = 0.58f;
    scene::SceneObject nose = head;
    nose.shape = scene::ShapeKind::Cube;
    nose.position[0] += 0.5f * kHead * std::sin(headYaw);
    nose.position[2] += 0.5f * kHead * std::cos(headYaw);
    nose.scale[0] = nose.scale[1] = 0.035f;
    nose.scale[2] = 0.06f;
    nose.yaw = headYaw;
    out[count++] = cloak;
    out[count++] = head;
    out[count++] = nose;
    return count;
}

/// The tied end of a line that comes from `from`: three turns of the rope round a post of radius `post` at `at`, a knot on the side
/// the line comes from and a loose tail that stirs a little at `seconds`. The clue of the aerial is where a line is tied, so
/// it has to be seen (docs/DESIGN.md 8.8). `made` below 1: half way, the turns come one by one out of
/// the post, the knot and its tail last. Returns the new count.
inline int AddKnot(const Vec3& at, const Vec3& from, float post, unsigned states, float seconds, scene::SceneObject* out, int count,
                   int capacity, float made = 1.0f)
{
    constexpr int kTurns = 3;
    constexpr float kTurnsMade = 0.8f; // the part of `made` in which the turns come
    constexpr float kRope = 0.03f; // UNITS: metres: thicker than the line, as the turns are seen from the quay
    if (count + kTurns + 3 > capacity || !(post > 0.0f))
    {
        return count;
    }
    scene::SceneObject rope{};
    rope.colorSrgb[0] = 0.62f;
    rope.colorSrgb[1] = 0.54f;
    rope.colorSrgb[2] = 0.42f;
    rope.states = states;
    rope.shape = scene::ShapeKind::Cylinder;
    rope.scale[0] = rope.scale[2] = 2.0f * (post + kRope);
    rope.scale[1] = kRope;
    rope.position[0] = at.x;
    rope.position[2] = at.z;
    // drawn down on the side of the pull, as a wound rope lies: square to the pole that leans that way too (about 11 degrees)
    const float side = std::atan2(from.x - at.x, from.z - at.z);
    rope.yaw = side;
    rope.tilt = 0.17f;
    for (int k = 0; k < kTurns; ++k)
    {
        const float round = std::clamp(made / kTurnsMade * static_cast<float>(kTurns) - static_cast<float>(k), 0.0f, 1.0f);
        if (round <= 0.0f)
        {
            break;
        }
        rope.scale[0] = rope.scale[2] = 2.0f * (post + kRope * round);
        rope.position[1] = at.y + 1.15f * kRope * static_cast<float>(k - 1); // a line of shade between two turns
        out[count++] = rope;
    }
    const float grown = std::clamp((made - kTurnsMade) / (1.0f - kTurnsMade), 0.0f, 1.0f);
    if (grown <= 0.0f)
    {
        return count;
    }
    const float off = post + 1.2f * kRope;
    scene::SceneObject knot = rope;
    knot.shape = scene::ShapeKind::Sphere;
    knot.position[0] = at.x + off * std::sin(side);
    knot.position[1] = at.y;
    knot.position[2] = at.z + off * std::cos(side);
    knot.scale[0] = knot.scale[1] = knot.scale[2] = 2.6f * kRope * grown;
    out[count++] = knot;
    for (const float lean : {0.25f, -0.35f}) // the tail: two ends that hang apart
    {
        const float hangs = 0.24f * grown; // UNITS: metres
        const float tilt = lean + 0.08f * std::sin(2.1f * seconds + 5.0f * lean);
        scene::SceneObject tail = knot;
        tail.shape = scene::ShapeKind::Cube;
        tail.scale[0] = tail.scale[2] = 0.6f * kRope;
        tail.scale[1] = hangs;
        tail.yaw = side + 1.5707963f; // they part across the line, where they are seen from beside it
        tail.tilt = tilt;
        // the upper end stays in the knot: a tilt about its own x moves it along the turned z
        tail.position[0] = knot.position[0] - 0.5f * hangs * std::sin(tilt) * std::sin(tail.yaw);
        tail.position[1] = at.y - 0.5f * hangs * std::cos(tilt);
        tail.position[2] = knot.position[2] - 0.5f * hangs * std::sin(tilt) * std::cos(tail.yaw);
        out[count++] = tail;
    }
    return count;
}

inline constexpr float kFlagGap = 0.45f; ///< UNITS: metres of the rope from flag to flag
inline constexpr float kFlagBare = 0.9f; ///< UNITS: metres of its loose end that are cord alone, to tie with
inline constexpr float kFlagColours[3][3] = {{0.78f, 0.22f, 0.20f}, {0.86f, 0.66f, 0.24f}, {0.30f, 0.46f, 0.68f}}; // art/market/hall.py FLAGS

/// A straight piece of the bunting's rope from `a` to `b`.
inline scene::SceneObject RopePiece(const Vec3& a, const Vec3& b, unsigned states)
{
    const float x = b.x - a.x;
    const float y = b.y - a.y;
    const float z = b.z - a.z;
    const float piece = std::max(std::sqrt(x * x + y * y + z * z), 1.0e-4f);
    scene::SceneObject rope{};
    rope.shape = scene::ShapeKind::Cube;
    rope.position[0] = 0.5f * (a.x + b.x);
    rope.position[1] = 0.5f * (a.y + b.y);
    rope.position[2] = 0.5f * (a.z + b.z);
    rope.scale[0] = rope.scale[1] = 0.018f;
    rope.scale[2] = piece;
    rope.tilt = -std::asin(std::clamp(y / piece, -1.0f, 1.0f)); // a positive tilt turns +z down
    rope.yaw = std::atan2(x, z);
    rope.colorSrgb[0] = 0.62f;
    rope.colorSrgb[1] = 0.54f;
    rope.colorSrgb[2] = 0.42f;
    rope.states = states;
    return rope;
}

/// The same line let go of (docs/DESIGN.md 8.8): by its own weight straight down from `from`, along the wall behind it, and then over the ground
/// by the points of `way`. On the wall its flags droop beside it and stir a little, on the ground they lie flat, to one side and the other in turn.
/// Returns the new count.
inline int AddFallen(const Vec3& from, const std::vector<Vec3>& way, unsigned states, float seconds, scene::SceneObject* out, int count, int capacity,
                     bool flags = true)
{
    constexpr float kHalfRope = 0.009f; // UNITS: metres
    constexpr float kClear = 0.35f;     // UNITS: metres from the corner at the foot of the wall in which no flag is: it would be in both
    std::vector<Vec3> points{from};
    for (const Vec3& p : way)
    {
        points.push_back({p.x, p.y + kHalfRope, p.z});
    }
    const auto apart = [](const Vec3& a, const Vec3& b) { return std::max(std::sqrt((b.x - a.x) * (b.x - a.x) + (b.y - a.y) * (b.y - a.y) + (b.z - a.z) * (b.z - a.z)), 1.0e-4f); };
    float whole = 0.0f;
    for (std::size_t i = 1; i < points.size(); ++i)
    {
        whole += apart(points[i - 1], points[i]);
    }
    float before = 0.0f; // the length of the rope up to this piece
    int k = 0;           // the flag that comes next: they keep their places and colours from `from` on, as on the tied line
    for (std::size_t i = 1; i < points.size() && count < capacity; ++i)
    {
        const Vec3 a = points[i - 1];
        const Vec3 b = points[i];
        const float piece = apart(a, b);
        const bool hangs = i == 1;
        out[count++] = RopePiece(a, b, states);
        for (; flags && count < capacity && kFlagGap * (static_cast<float>(k) + 0.5f) < std::min(before + piece, whole - kFlagBare); ++k)
        {
            const float s = kFlagGap * (static_cast<float>(k) + 0.5f) - before;
            if (hangs ? piece - s < kClear : i == 2 && s < 0.5f * kClear)
            {
                continue;
            }
            const float t = s / piece;
            const Vec3 at{a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t};
            const float side = k % 2 == 0 ? 1.0f : -1.0f;
            scene::SceneObject flag = RopePiece(a, b, states);
            if (hangs)
            {
                flag.yaw = 0.5f * 3.14159265f + 0.08f * std::sin(2.6f * seconds + 1.7f * static_cast<float>(k)); // flat before the wall, which runs along x
                flag.tilt = side * 1.05f;
                flag.position[0] = at.x + side * 0.09f;
                flag.position[1] = at.y - 0.10f;
                flag.position[2] = at.z;
                flag.scale[0] = 0.012f;
                flag.scale[1] = 0.22f;
                flag.scale[2] = 0.24f;
            }
            else
            {
                const float x = (b.z - a.z) / piece;
                const float z = -(b.x - a.x) / piece;
                flag.yaw += 0.5f * side * std::sin(1.9f * static_cast<float>(k)); // as it fell
                flag.tilt = 0.0f;
                flag.position[0] = at.x + side * 0.12f * x;
                flag.position[1] = at.y - kHalfRope + 0.004f;
                flag.position[2] = at.z + side * 0.12f * z;
                flag.scale[0] = 0.24f;
                flag.scale[1] = 0.006f;
                flag.scale[2] = 0.21f;
            }
            std::copy(std::begin(kFlagColours[k % 3]), std::end(kFlagColours[k % 3]), flag.colorSrgb);
            out[count++] = flag;
        }
        before += piece;
    }
    return count;
}

/// A line of bunting from `from` to `to`: a rope that sags, with a flag every kFlagGap metres that turns in the gusts of `air`;
/// drawn in the prop states `states`. Built every frame from its two ends, as `to` can be in her hand. The flags keep
/// their places from `from` on, so none changes its colour as the line grows; the last kFlagBare metres are cord alone, to tie with.
/// `flags`: false: the bare rope. Returns the new count.
inline int AddBunting(const Vec3& from, const Vec3& to, unsigned states, const wind::Air& air, scene::SceneObject* out, int count, int capacity,
                      bool flags = true)
{
    constexpr float kSag = 0.07f;     // the dip in the middle, a part of the length
    const float dx = to.x - from.x;
    const float dy = to.y - from.y;
    const float dz = to.z - from.z;
    const float length = std::sqrt(dx * dx + dy * dy + dz * dz);
    const int pieces = std::clamp(static_cast<int>(std::ceil(length / kFlagGap)), 1, 60);
    const auto at = [&](int k) // a parabola: for a small sag the same curve as a hanging rope
    {
        const float t = k == pieces ? 1.0f : kFlagGap * static_cast<float>(k) / length;
        return Vec3{from.x + dx * t, from.y + dy * t - 4.0f * kSag * length * t * (1.0f - t), from.z + dz * t};
    };
    for (int k = 0; k < pieces && count + 2 <= capacity; ++k)
    {
        const Vec3 a = k == 0 ? from : at(k);
        const Vec3 b = at(k + 1);
        const scene::SceneObject rope = RopePiece(a, b, states);
        out[count++] = rope;
        // a flag that comes into the bare part grows small on the way
        const float whole = std::clamp((length - kFlagGap * (static_cast<float>(k) + 0.5f) - kFlagBare) / 0.2f, 0.0f, 1.0f);
        if (!flags || whole <= 0.0f)
        {
            continue;
        }

        scene::SceneObject flag = rope;
        flag.position[1] -= 0.01f + 0.13f * whole;
        flag.scale[0] = 0.012f;
        flag.scale[1] = 0.26f * whole;
        flag.scale[2] = 0.22f * whole;
        flag.tilt = 0.0f;
        flag.yaw += (0.08f + 0.9f * air.At(a.x, a.z)) * std::sin(2.6f * air.seconds + 1.7f * static_cast<float>(k));
        std::copy(std::begin(kFlagColours[k % 3]), std::end(kFlagColours[k % 3]), flag.colorSrgb);
        out[count++] = flag;
    }
    return count;
}

} // namespace dl::town
