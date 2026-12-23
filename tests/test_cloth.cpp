// test_cloth.cpp - tests of the skirt as XPBD cloth (render/Cloth.h; no window, no GPU), on a model built in code: hips,
// a thigh, an arm with a hand and a finger, and a flared skirt of 8 rings of 16 columns hung from the hips, its seam
// column drawn twice (as a UV seam splits a mesh), and the cage of 128 particles it hangs on, its top ring held by the hips and
// the rest by a skirt joint.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_cloth.cpp src/render/Cloth.cpp src/render/SkinModel.cpp
//       src/render/Material.cpp src/core/Config.cpp -o test_cloth
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only cloth
// What is checked:
//   1. the build: the skirt's part and run found, the cage's particles (128), the top ring pinned, a stretch link down each
//      column's step, a limit round each ring, no colour with a particle twice, the capsules found by their joints; a
//      model without the springs, without a cage or with nothing free is refused; RemoveSprings takes only the skirt's
//   2. at rest without gravity the cloth stays on the body, and each drawn normal is the skinned one
//   3. standing, the flared skirt keeps its shape; tipped on its side it falls toward the world's down; every edge
//      stretches little (less with more substeps), no particle is further from its anchor than the path along the cloth, nor from its
//      skinned place than max_distance
//   4. a hand pushed into the skirt: no free particle inside the hand or the forearm (radius plus thickness)
//   5. the same fall of the tipped figure at 30, 60 and 120 frames a second (fixed substeps)
//   6. inertia: starting to walk with inertia 0 the skirt hangs as standing; with 0.3 it trails behind
//   7. a jump of the model, a snap turn (not a 10 degree turn), a cut between poses, or a pose that is not a number,
//      sets the cloth on the body
//   8. the schedule for a solver on the GPU: 8 substeps in a frame of 1/60 s, 16 in 1/30 s, the last ending at the
//      frame's end; with solveHere false the particles are left as they were (the GPU's), the targets still made
//   9. the pleats: a drawn vertex under the cage is bound to it and is back at its place at rest; pulled round, a ring
//      gives until its pleats lie flat and no further, while the columns keep their length
//  10. the backstop: a body under the skirt is found for free particles only; a thigh moved out past its capsule
//      in two frames leaves the cloth over the body, which without the backstop comes through; a body thrown 30 cm
//      out throws no particle past its tether
//  11. numbers: a NaN frame time is a frame of none, a NaN setting its default (Sane), a NaN world a reset; a NaN made
//      inside a step the whole cloth on the body
//  12. a capsule: a point inside goes out along the line from the axis; one on the axis toward its side, or any way
//      square to the axis; one past an end out of the ball there
//  13. the normal's turn: a quarter turn, a zero sum (the skinned normal kept), a turn right over and nearly over
//  14. the lap: a thigh raised level draws the targets of its own side's front down it, and no pinned one; friction on
//      the rising thigh carries the hem further along it than a slippery one does
// Returns 1 when a check fails.

#include "check.h"
#include "render/Cloth.h"
#include "render/SkinModel.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include <set>
#include <string>
#include <vector>

namespace
{

constexpr int kRings = 8;
constexpr int kColumns = 16;
constexpr float kPi = 3.14159265f;
constexpr float kDt = 1.0f / 60.0f;
constexpr float kOpen = 1.5f; ///< the cage gives this many times its width round

enum Joint
{
    kRoot,
    kHips,
    kUpperLeg,
    kLowerLeg,
    kLowerArm,
    kHand,
    kFinger,
    kSkirt,
    kJoints
};

dl::Affine At(float x, float y, float z)
{
    dl::Affine a;
    a.m[3][0] = x;
    a.m[3][1] = y;
    a.m[3][2] = z;
    return a;
}

dl::SkinnedVertex Vertex(float x, float y, float z, float nx, float nz, int joint)
{
    dl::SkinnedVertex v{};
    v.position[0] = x;
    v.position[1] = y;
    v.position[2] = z;
    v.normal[0] = nx;
    v.normal[2] = nz;
    v.joints[0] = static_cast<std::uint8_t>(joint);
    v.weights[0] = 255;
    return v;
}

/// The figure: joints placed in the world at rest (each localBind a step from its parent); one body triangle (part 0)
/// and the skirt (part 1): ring r at height 1 - 0.05 r, radius 0.15 + 0.02 r, column C drawn again at column 0's place;
/// `pleat` scales the odd columns' radius (0.9: folds that lie under the cage, which keeps the plain rings); `body` adds a
/// cylinder of radius 0.14 under the skirt (part 2, y 1.0 to 0.75), carried by the thigh.
dl::SkinModel Figure(float pleat = 1.0f, bool body = false)
{
    dl::SkinModel model;
    const char* names[kJoints] = {"root",         "hips",     "leftUpperLeg",     "leftLowerLeg",
                                  "leftLowerArm", "leftHand", "leftMiddleDistal", "J_Sec_Skirt"};
    const int parents[kJoints] = {-1, kRoot, kHips, kUpperLeg, kHips, kLowerArm, kHand, kHips};
    const float places[kJoints][3] = {{0, 0, 0},       {0, 1.0f, 0},    {-0.03f, 0.95f, 0}, {-0.03f, 0.5f, 0},
                                      {0.4f, 1.1f, 0}, {0.4f, 0.8f, 0}, {0.4f, 0.65f, 0},   {0, 0.95f, 0}};
    model.joints.resize(kJoints);
    for (int j = 0; j < kJoints; ++j)
    {
        model.joints[j].name = names[j];
        model.joints[j].parent = parents[j];
        const float* up = parents[j] >= 0 ? places[parents[j]] : places[kRoot];
        model.joints[j].localBind = At(places[j][0] - up[0], places[j][1] - up[1], places[j][2] - up[2]);
    }
    const std::vector<dl::Affine> rest = dl::RestGlobals(model);
    for (int j = 0; j < kJoints; ++j)
    {
        model.joints[j].inverseBind = dl::Inverse(rest[j]);
    }
    model.vertices.push_back(Vertex(0, 1.2f, 0, 0, 1, kHips));
    model.vertices.push_back(Vertex(0.1f, 1.2f, 0, 0, 1, kHips));
    model.vertices.push_back(Vertex(0, 1.3f, 0, 0, 1, kHips));
    model.indices = {0, 1, 2};
    model.parts.push_back({0, 0, 3});
    const std::uint32_t first = static_cast<std::uint32_t>(model.vertices.size());
    for (int r = 0; r < kRings; ++r)
    {
        for (int c = 0; c <= kColumns; ++c)
        {
            const float radius = (0.15f + 0.02f * static_cast<float>(r)) * (c % 2 == 1 ? pleat : 1.0f);
            const float a = 2.0f * kPi * static_cast<float>(c % kColumns) / kColumns;
            model.vertices.push_back(Vertex(radius * std::cos(a), 1.0f - 0.05f * static_cast<float>(r),
                                            radius * std::sin(a), std::cos(a), std::sin(a), r == 0 ? kHips : kSkirt));
        }
    }
    const std::uint32_t start = static_cast<std::uint32_t>(model.indices.size());
    for (int r = 0; r + 1 < kRings; ++r)
    {
        for (int c = 0; c < kColumns; ++c)
        {
            const std::uint32_t a = first + static_cast<std::uint32_t>(r * (kColumns + 1) + c);
            const std::uint32_t b = a + 1;
            const std::uint32_t d = a + kColumns + 1;
            const std::uint32_t e = d + 1;
            model.indices.insert(model.indices.end(), {a, b, e, a, e, d});
        }
    }
    model.parts.push_back({1, start, static_cast<std::uint32_t>(model.indices.size()) - start});
    if (body)
    {
        constexpr int kBodyRings = 11;
        constexpr int kBodyColumns = 32;
        const std::uint32_t under = static_cast<std::uint32_t>(model.vertices.size());
        for (int r = 0; r < kBodyRings; ++r)
        {
            for (int c = 0; c < kBodyColumns; ++c)
            {
                const float a = 2.0f * kPi * static_cast<float>(c) / kBodyColumns;
                model.vertices.push_back(Vertex(0.14f * std::cos(a), 1.0f - 0.025f * static_cast<float>(r),
                                                0.14f * std::sin(a), std::cos(a), std::sin(a), kUpperLeg));
            }
        }
        const std::uint32_t bodyStart = static_cast<std::uint32_t>(model.indices.size());
        for (int r = 0; r + 1 < kBodyRings; ++r)
        {
            for (int c = 0; c < kBodyColumns; ++c)
            {
                const std::uint32_t a = under + static_cast<std::uint32_t>(r * kBodyColumns + c);
                const std::uint32_t b = under + static_cast<std::uint32_t>(r * kBodyColumns + (c + 1) % kBodyColumns);
                model.indices.insert(model.indices.end(),
                                     {a, b, b + kBodyColumns, a, b + kBodyColumns, a + kBodyColumns});
            }
        }
        model.parts.push_back({0, bodyStart, static_cast<std::uint32_t>(model.indices.size()) - bodyStart});
    }
    model.cage.firstVertex = static_cast<std::uint32_t>(model.vertices.size());
    model.cage.rows = kRings;
    model.cage.columns = kColumns;
    model.cage.open = kOpen;
    for (int r = 0; r < kRings; ++r)
    {
        for (int c = 0; c < kColumns; ++c)
        {
            const float radius = 0.15f + 0.02f * static_cast<float>(r);
            const float a = 2.0f * kPi * static_cast<float>(c) / kColumns;
            model.vertices.push_back(Vertex(radius * std::cos(a), 1.0f - 0.05f * static_cast<float>(r),
                                            radius * std::sin(a), std::cos(a), std::sin(a), r == 0 ? kHips : kSkirt));
        }
    }
    dl::SkinSpring skirt;
    skirt.name = "Skirt";
    dl::SkinSpringJoint sj;
    sj.joint = kSkirt;
    skirt.joints.push_back(sj);
    model.springs.push_back(skirt);
    dl::SkinSpring hair;
    hair.name = "Hair";
    model.springs.push_back(hair);
    return model;
}

float Distance(const float* a, const float* b)
{
    return std::sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]) + (a[2] - b[2]) * (a[2] - b[2]));
}

/// The distance from p to the segment a b.
float ToSegment(const float* p, const float* a, const float* b)
{
    float ab[3], ap[3];
    for (int k = 0; k < 3; ++k)
    {
        ab[k] = b[k] - a[k];
        ap[k] = p[k] - a[k];
    }
    const float t = std::clamp(
        (ap[0] * ab[0] + ap[1] * ab[1] + ap[2] * ab[2]) / (ab[0] * ab[0] + ab[1] * ab[1] + ab[2] * ab[2]), 0.0f, 1.0f);
    const float q[3] = {a[0] + ab[0] * t, a[1] + ab[1] * t, a[2] + ab[2] * t};
    return Distance(p, q);
}

/// The mean distance of the hem's particles from the axis (the last ring).
float HemRadius(const dl::ClothMesh& mesh, const std::vector<float>& x)
{
    float sum = 0.0f;
    int count = 0;
    for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
    {
        if (mesh.rest[3 * i + 1] < 1.0f - 0.05f * (kRings - 1) + 1.0e-3f)
        {
            sum += std::sqrt(x[3 * i] * x[3 * i] + x[3 * i + 2] * x[3 * i + 2]);
            ++count;
        }
    }
    return sum / static_cast<float>(count);
}

dl::ClothMesh Mesh(const dl::SkinModel& model)
{
    dl::ClothMesh mesh;
    std::string error;
    const bool built = dl::BuildSkirt(model, "Skirt", mesh, error);
    CHECK(built);
    if (!built)
    {
        std::printf("  %s\n", error.c_str());
    }
    return mesh;
}

void TestBuild()
{
    dl::SkinModel model = Figure();
    const dl::ClothMesh mesh = Mesh(model);
    CHECK(mesh.firstVertex == 3);
    CHECK(mesh.vertexCount == kRings * (kColumns + 1));
    CHECK(mesh.skinVertex.size() == static_cast<std::size_t>(kRings * kColumns));
    int pinned = 0;
    for (float w : mesh.inverseMass)
    {
        pinned += w == 0.0f ? 1 : 0;
    }
    CHECK(pinned == kColumns);
    // down each column's step once, the first from a pinned particle; round each ring below the pinned one
    CHECK(mesh.stretch.size() == static_cast<std::size_t>((kRings - 1) * kColumns));
    CHECK(mesh.limit.size() == static_cast<std::size_t>((kRings - 1) * kColumns));
    bool apart = true;
    const std::pair<const std::vector<dl::ClothLink>*, const std::vector<std::uint32_t>*> kinds[] = {
        {&mesh.stretch, &mesh.stretchColours}, {&mesh.soft, &mesh.softColours}, {&mesh.limit, &mesh.limitColours}};
    for (const auto& [links, colours] : kinds)
    {
        const std::vector<std::uint32_t>& starts = *colours;
        CHECK(!starts.empty() && starts.back() == links->size());
        for (std::size_t c = 0; c + 1 < starts.size(); ++c)
        {
            std::set<std::uint32_t> seen;
            for (std::uint32_t i = starts[c]; i < starts[c + 1]; ++i)
            {
                apart = apart && seen.insert((*links)[i].a).second && seen.insert((*links)[i].b).second;
            }
        }
    }
    CHECK(apart);
    CHECK(mesh.stretchColours.size() - 1 == 2 && mesh.limitColours.size() - 1 == 2);
    CHECK(mesh.softColours.size() - 1 <= 32); // as many as the GPU takes
    CHECK(mesh.attach.size() == static_cast<std::size_t>((kRings - 1) * kColumns));
    CHECK(mesh.capsules.size() == 3); // the left thigh, forearm and hand; the figure has no right side
    CHECK(std::fabs(mesh.capsules[0].radius - 0.078f) < 1.0e-6f);

    dl::ClothMesh none;
    std::string error;
    CHECK(!dl::BuildSkirt(model, "Coat", none, error));
    dl::SkinModel pinnedAll = Figure();
    for (dl::SkinnedVertex& v : pinnedAll.vertices)
    {
        v.joints[0] = kHips;
    }
    CHECK(!dl::BuildSkirt(pinnedAll, "Skirt", none, error));
    dl::SkinModel bare = Figure();
    bare.cage = dl::SkinCage{};
    CHECK(!dl::BuildSkirt(bare, "Skirt", none, error));
    dl::RemoveSprings(model, "Skirt");
    CHECK(model.springs.size() == 1 && model.springs[0].name == "Hair");
}

void TestRest()
{
    const dl::SkinModel model = Figure();
    const dl::ClothMesh mesh = Mesh(model);
    dl::ClothSettings settings;
    settings.gravity = 0.0f;
    const std::vector<dl::Affine> skin = dl::SkinMatrices(model, {});
    dl::Cloth cloth;
    for (int f = 0; f < 120; ++f)
    {
        cloth.Update(mesh, model, skin, dl::Affine{}, kDt, settings);
    }
    float worst = 0.0f;
    for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
    {
        worst = std::max(worst, Distance(&cloth.Particles()[3 * i], &mesh.rest[3 * i]));
    }
    CHECK(worst < 1.0e-4f);
    float turned = 0.0f;
    for (std::uint32_t i = 0; i < mesh.vertexCount; ++i)
    {
        const dl::SkinnedVertex& v = model.vertices[mesh.firstVertex + i];
        turned = std::max(turned, Distance(&cloth.Drawn()[8 * i + 4], v.normal));
        if (i <= kColumns) // the top ring
        {
            CHECK(cloth.Drawn()[8 * i + 3] == 0.0f);
        }
    }
    CHECK(turned < 1.0e-4f);
}

/// The skirt after `seconds` of falling from rest at `fps`.
std::vector<float> Fall(const dl::SkinModel& model, const dl::ClothMesh& mesh, float seconds, float fps,
                        const dl::ClothSettings& settings, const dl::Affine& world = dl::Affine{})
{
    const std::vector<dl::Affine> skin = dl::SkinMatrices(model, {});
    dl::Cloth cloth;
    const int frames = static_cast<int>(std::lround(seconds * fps));
    for (int f = 0; f < frames; ++f)
    {
        cloth.Update(mesh, model, skin, world, 1.0f / fps, settings);
    }
    return cloth.Particles();
}

void TestGravity()
{
    const dl::SkinModel model = Figure();
    const dl::ClothMesh mesh = Mesh(model);
    const dl::ClothSettings settings;
    // standing, the flared skirt already hangs as far as its inextensible rings let it: it stays
    const std::vector<float> standing = Fall(model, mesh, 2.0f, 60.0f, settings);
    CHECK(std::fabs(HemRadius(mesh, standing) - HemRadius(mesh, mesh.rest)) < 0.01f);
    // the figure tipped on its side (a quarter turn round its forward axis): the world's down pulls across the skirt,
    // which falls that way as far as the tether lets it
    const float forward[3] = {0.0f, 0.0f, 1.0f};
    const dl::Affine tipped = dl::RotationAxis(forward, kPi / 2.0f);
    const std::vector<dl::Affine> skin = dl::SkinMatrices(model, {});
    const auto tip = [&](int substeps)
    {
        dl::ClothSettings tuned = settings;
        tuned.substeps = substeps;
        dl::Cloth cloth;
        for (int f = 0; f < 120; ++f)
        {
            cloth.Update(mesh, model, skin, tipped, kDt, tuned);
        }
        return cloth.Particles();
    };
    const auto stretched = [&mesh](const std::vector<float>& x)
    {
        float most = 0.0f;
        for (const dl::ClothLink& link : mesh.stretch)
        {
            most = std::max(most, Distance(&x[3 * link.a], &x[3 * link.b]) / link.rest - 1.0f);
        }
        return most;
    };
    const std::vector<float> x = tip(settings.substeps);
    float pull[3];
    const float down[3] = {0.0f, -1.0f, 0.0f};
    dl::TransformPoint(dl::Inverse(tipped), down, pull); // the world's down in model space (a turn: the origin stays)
    float along = 0.0f;
    for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
    {
        for (int k = 0; k < 3; ++k)
        {
            along += (x[3 * i + k] - mesh.rest[3 * i + k]) * pull[k];
        }
    }
    CHECK(along / static_cast<float>(mesh.skinVertex.size()) > 0.01f);
    // one iteration a substep leaves the edges a little long under a pull; the error falls with the step squared, so
    // twice the substeps leave much less: standing it is under 1 %, a whole g across under 5 %, under 2 % at 16
    CHECK(stretched(standing) < 0.01f);
    CHECK(stretched(x) < 0.05f);
    CHECK(stretched(tip(16)) < 0.02f);
    bool held = true;
    for (const dl::ClothLink& link : mesh.attach)
    {
        held = held && Distance(&x[3 * link.a], &x[3 * link.b]) <= link.rest + 1.0e-3f;
    }
    CHECK(held);
    bool tethered = true;
    for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
    {
        tethered =
            tethered && Distance(&x[3 * i], &mesh.rest[3 * i]) <= settings.maxDistance * mesh.maxDistance[i] + 1.0e-3f;
    }
    CHECK(tethered);
}

void TestHand()
{
    const dl::SkinModel model = Figure();
    const dl::ClothMesh mesh = Mesh(model);
    const dl::ClothSettings settings;
    dl::Cloth cloth;
    float worst = std::numeric_limits<float>::max();
    for (int f = 0; f <= 90; ++f)
    {
        // the forearm slides in toward the axis over a second, from x 0.4 to 0.28: the hand into the skirt, no deeper than
        // the tether lets the cloth give (max_distance; past that the tether wins)
        std::vector<dl::Affine> turns(kJoints);
        turns[kLowerArm] = At(-0.12f * std::min(static_cast<float>(f) / 60.0f, 1.0f), 0.0f, 0.0f);
        const std::vector<dl::Affine> skin = dl::SkinMatrices(model, turns);
        cloth.Update(mesh, model, skin, dl::Affine{}, kDt, settings);
        for (std::size_t c = 1; c < mesh.capsules.size(); ++c)
        {
            float a[3], b[3];
            dl::JointPlace(model, skin, mesh.capsules[c].from, a);
            dl::JointPlace(model, skin, mesh.capsules[c].to, b);
            for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
            {
                if (mesh.inverseMass[i] > 0.0f)
                {
                    worst = std::min(worst, ToSegment(&cloth.Particles()[3 * i], a, b) - mesh.capsules[c].radius);
                }
            }
        }
    }
    CHECK(worst > settings.thickness - 2.0e-3f);
    // and the hand did push: the skinned skirt has particles inside it
    std::vector<dl::Affine> turns(kJoints);
    turns[kLowerArm] = At(-0.12f, 0.0f, 0.0f);
    const std::vector<dl::Affine> skin = dl::SkinMatrices(model, turns);
    float a[3], b[3];
    dl::JointPlace(model, skin, kHand, a);
    dl::JointPlace(model, skin, kFinger, b);
    int inside = 0;
    for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
    {
        inside += ToSegment(&cloth.Targets()[3 * i], a, b) < 0.029f ? 1 : 0;
    }
    CHECK(inside > 0);
}

void TestFrameRate()
{
    const dl::SkinModel model = Figure();
    const dl::ClothMesh mesh = Mesh(model);
    const dl::ClothSettings settings;
    // the tipped figure, half a second in: the skirt still falling across, where the frame time counts (standing, the
    // skirt hardly moves and any handling of the frame time would pass)
    const float forward[3] = {0.0f, 0.0f, 1.0f};
    const dl::Affine tipped = dl::RotationAxis(forward, kPi / 2.0f);
    const std::vector<float> at60 = Fall(model, mesh, 0.5f, 60.0f, settings, tipped);
    float moved = 0.0f;
    for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
    {
        moved = std::max(moved, Distance(&at60[3 * i], &mesh.rest[3 * i]));
    }
    CHECK(moved > 0.03f);
    for (float fps : {30.0f, 120.0f})
    {
        const std::vector<float> other = Fall(model, mesh, 0.5f, fps, settings, tipped);
        float worst = 0.0f;
        for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
        {
            worst = std::max(worst, Distance(&other[3 * i], &at60[3 * i]));
        }
        CHECK(worst < 2.0e-3f);
    }
}

void TestInertia()
{
    const dl::SkinModel model = Figure();
    const dl::ClothMesh mesh = Mesh(model);
    const std::vector<dl::Affine> skin = dl::SkinMatrices(model, {});
    dl::ClothSettings settings;
    settings.gravity = 0.0f;
    const auto walk = [&](float inertia)
    {
        settings.inertia = inertia;
        dl::Cloth cloth;
        for (int f = 0; f < 3; ++f) // starting off: 2 m/s along +x for three frames
        {
            cloth.Update(mesh, model, skin, At(2.0f * kDt * static_cast<float>(f), 0, 0), kDt, settings);
        }
        float sum = 0.0f;
        for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
        {
            sum += cloth.Particles()[3 * i] - mesh.rest[3 * i];
        }
        return sum / static_cast<float>(mesh.skinVertex.size());
    };
    CHECK(std::fabs(walk(0.0f)) < 1.0e-5f);
    CHECK(walk(0.3f) < -0.005f);
}

void TestReset()
{
    const dl::SkinModel model = Figure();
    const dl::ClothMesh mesh = Mesh(model);
    const dl::ClothSettings settings;
    const std::vector<dl::Affine> skin = dl::SkinMatrices(model, {});
    dl::Cloth cloth;
    for (int f = 0; f < 60; ++f)
    {
        cloth.Update(mesh, model, skin, dl::Affine{}, kDt, settings);
    }
    cloth.Update(mesh, model, skin, At(5.0f, 0, 0), kDt, settings);
    float worst = 0.0f;
    for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
    {
        worst = std::max(worst, Distance(&cloth.Particles()[3 * i], &mesh.rest[3 * i]));
    }
    CHECK(worst < 1.0e-3f); // one substep of fall at most
    std::vector<dl::Affine> broken(kJoints);
    broken[kHips].m[0][0] = std::numeric_limits<float>::quiet_NaN();
    cloth.Update(mesh, model, dl::SkinMatrices(model, broken), At(5.0f, 0, 0), kDt, settings);
    CHECK(cloth.Particles().empty());
    CHECK(cloth.Targets().empty() && cloth.LastTargets().empty()); // no NaN left for the GPU to take
    cloth.Update(mesh, model, skin, At(5.0f, 0, 0), kDt, settings);
    CHECK(cloth.Particles().size() == 3 * mesh.skinVertex.size());
    // a turn on the spot: 10 degrees in a frame is a turn, 90 a snap that sets the cloth on the body
    const float up[3] = {0.0f, 1.0f, 0.0f};
    const auto turned = [&](float degrees)
    {
        dl::Cloth spun;
        for (int f = 0; f < 60; ++f)
        {
            spun.Update(mesh, model, skin, dl::Affine{}, kDt, settings);
        }
        spun.Update(mesh, model, skin, dl::RotationAxis(up, degrees * kPi / 180.0f), kDt, settings);
        return spun.Schedule().fresh;
    };
    CHECK(!turned(10.0f));
    CHECK(turned(90.0f));
    // a cut between poses: the hips (the skirt, its waist and the thigh with them) 0.5 m away in one frame
    dl::Cloth cut;
    for (int f = 0; f < 60; ++f)
    {
        cut.Update(mesh, model, skin, dl::Affine{}, kDt, settings);
    }
    std::vector<dl::Affine> moved(kJoints);
    moved[kHips] = At(0.0f, 0.0f, 0.5f);
    cut.Update(mesh, model, dl::SkinMatrices(model, moved), dl::Affine{}, kDt, settings);
    CHECK(cut.Schedule().fresh);
    float off = 0.0f;
    for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
    {
        off = std::max(off, Distance(&cut.Particles()[3 * i], &cut.Targets()[3 * i]));
    }
    CHECK(off < 1.0e-3f); // on the body, a frame of fall at most
}

void TestTurn()
{
    const auto turn = [](std::vector<float> from, std::vector<float> to, std::vector<float> v)
    {
        std::vector<float> out(3);
        dl::TurnNormal(from.data(), to.data(), v.data(), out.data());
        return out;
    };
    const auto near = [](const std::vector<float>& p, float x, float y, float z)
    { return std::fabs(p[0] - x) < 1.0e-4f && std::fabs(p[1] - y) < 1.0e-4f && std::fabs(p[2] - z) < 1.0e-4f; };
    // a quarter turn round z takes y to -x and leaves z
    CHECK(near(turn({0, 1, 0}, {-1, 0, 0}, {0, 1, 0}), -1.0f, 0.0f, 0.0f));
    CHECK(near(turn({0, 1, 0}, {-1, 0, 0}, {0, 0, 1}), 0.0f, 0.0f, 1.0f));
    // no area under the fan (a zero sum): the skinned normal as it is, never a zero normal
    CHECK(near(turn({0, 0, 0}, {1, 0, 0}, {0, 0, 1}), 0.0f, 0.0f, 1.0f));
    CHECK(near(turn({0, 1, 0}, {0, 0, 0}, {0, 0, 1}), 0.0f, 0.0f, 1.0f));
    // turned right over: the normal turns over too, its part square to the turn kept
    CHECK(near(turn({0, 1, 0}, {0, -1, 0}, {0, 1, 0}), 0.0f, -1.0f, 0.0f));
    const float r = std::sqrt(0.5f);
    CHECK(near(turn({0, 1, 0}, {0, -1, 0}, {r, r, 0}), r, -r, 0.0f));
    // nearly over (174 degrees round z): `from` lands on `to`, as on the Rodrigues side of the edge
    const float a = 174.0f * kPi / 180.0f;
    const std::vector<float> to = {-std::sin(a), std::cos(a), 0.0f};
    CHECK(near(turn({0, 1, 0}, to, {0, 1, 0}), to[0], to[1], to[2]));
    const float b = 177.0f * kPi / 180.0f;
    const std::vector<float> further = {-std::sin(b), std::cos(b), 0.0f};
    CHECK(near(turn({0, 1, 0}, further, {0, 1, 0}), further[0], further[1], further[2]));
}

void TestCapsule()
{
    const float a[3] = {0.0f, 0.0f, 0.0f};
    const float b[3] = {0.0f, 1.0f, 0.0f};
    const float none[3] = {0.0f, 0.5f, 0.0f};
    const auto from = [&](float x, float y, float z, const float* side)
    {
        float p[3] = {x, y, z};
        dl::PushOutOfCapsule(p, a, b, 0.1f, side);
        return std::vector<float>{p[0], p[1], p[2]};
    };
    const auto near = [](const std::vector<float>& p, float x, float y, float z)
    { return std::fabs(p[0] - x) < 1.0e-5f && std::fabs(p[1] - y) < 1.0e-5f && std::fabs(p[2] - z) < 1.0e-5f; };
    // inside: out along the line from the axis; outside: left as it is
    const float side[3] = {0.0f, 0.5f, 1.0f};
    CHECK(near(from(0.05f, 0.5f, 0.0f, side), 0.1f, 0.5f, 0.0f));
    CHECK(near(from(0.2f, 0.5f, 0.0f, side), 0.2f, 0.5f, 0.0f));
    // on the axis: toward the side (its part square to the axis), not left inside
    CHECK(near(from(0.0f, 0.5f, 0.0f, side), 0.0f, 0.5f, 0.1f));
    const float sideAbove[3] = {0.0f, 0.9f, -2.0f};
    CHECK(near(from(0.0f, 0.5f, 0.0f, sideAbove), 0.0f, 0.5f, -0.1f));
    // the side on the axis too: some way square to the axis, at the keep-out distance
    const std::vector<float> any = from(0.0f, 0.5f, 0.0f, none);
    CHECK(std::fabs(std::sqrt(any[0] * any[0] + any[2] * any[2]) - 0.1f) < 1.0e-5f);
    CHECK(std::fabs(any[1] - 0.5f) < 1.0e-5f);
    // past an end: out of the ball round it
    CHECK(near(from(0.0f, 1.05f, 0.0f, side), 0.0f, 1.1f, 0.0f));
}

void TestNumbers()
{
    const dl::SkinModel model = Figure();
    const dl::ClothMesh mesh = Mesh(model);
    const std::vector<dl::Affine> skin = dl::SkinMatrices(model, {});
    const float forward[3] = {0.0f, 0.0f, 1.0f};
    const dl::Affine tipped = dl::RotationAxis(forward, kPi / 2.0f);
    const float nan = std::numeric_limits<float>::quiet_NaN();
    const auto fall = [&](const dl::ClothSettings& settings, int nanFrame)
    {
        dl::Cloth cloth;
        for (int f = 0; f < 60; ++f)
        {
            cloth.Update(mesh, model, skin, tipped, f == nanFrame ? nan : kDt, settings);
        }
        return cloth;
    };
    const dl::Cloth reference = fall(dl::ClothSettings{}, -1);
    // a frame of NaN seconds is a frame of none: the leftover stays a number and the cloth goes on falling
    const dl::Cloth skipped = fall(dl::ClothSettings{}, 30);
    CHECK(std::isfinite(skipped.Schedule().startLeftover) && skipped.Schedule().steps > 0);
    float apart = 0.0f;
    for (std::size_t i = 0; i < reference.Particles().size(); ++i)
    {
        apart = std::max(apart, std::fabs(skipped.Particles()[i] - reference.Particles()[i]));
    }
    CHECK(apart < 0.02f); // one frame of 60 later
    // a setting that is not a number is its default: the same fall to the bit
    dl::ClothSettings broken;
    broken.damping = nan;
    broken.bendCompliance = std::numeric_limits<float>::infinity();
    CHECK(fall(broken, -1).Particles() == reference.Particles());
    CHECK(dl::Sane(broken).damping == dl::ClothSettings{}.damping);
    // a world that is not a number sets the cloth aside, the next good frame on the body
    dl::Cloth cloth = fall(dl::ClothSettings{}, -1);
    dl::Affine lost = tipped;
    lost.m[3][0] = nan;
    cloth.Update(mesh, model, skin, lost, kDt, dl::ClothSettings{});
    CHECK(cloth.Particles().empty());
    // a NaN that no guard before the step catches (here a rest length that is not a number): the step that made it
    // sets the whole cloth on the body, still, and the next frames go on from there in numbers
    dl::ClothMesh spoilt = mesh;
    spoilt.stretch[0].rest = nan;
    dl::Cloth hit = fall(dl::ClothSettings{}, -1);
    hit.Update(spoilt, model, skin, tipped, kDt, dl::ClothSettings{});
    CHECK(hit.Particles() == hit.Targets());
    for (int f = 0; f < 3; ++f)
    {
        hit.Update(mesh, model, skin, tipped, kDt, dl::ClothSettings{});
    }
    CHECK(std::all_of(hit.Particles().begin(), hit.Particles().end(), [](float v) { return std::isfinite(v); }));
}

void TestSchedule()
{
    const dl::SkinModel model = Figure();
    const dl::ClothMesh mesh = Mesh(model);
    const dl::ClothSettings settings;
    const std::vector<dl::Affine> skin = dl::SkinMatrices(model, {});
    dl::Cloth cloth;
    cloth.Update(mesh, model, skin, dl::Affine{}, kDt, settings, false);
    CHECK(cloth.Schedule().fresh);
    CHECK(cloth.Schedule().steps == 8);
    CHECK(std::fabs(dl::SubstepAlong(cloth.Schedule(), 8) - 1.0f) < 1.0e-4f);
    CHECK(std::fabs(dl::SubstepAlong(cloth.Schedule(), 4) - 0.5f) < 1.0e-4f);
    cloth.Update(mesh, model, skin, dl::Affine{}, 2.0f * kDt, settings, false);
    CHECK(!cloth.Schedule().fresh);
    CHECK(cloth.Schedule().steps == 16);
    CHECK(cloth.LastTargets() == cloth.Targets()); // the body stood still
    CHECK(cloth.SkinnedNormals().size() == 3u * mesh.vertexCount);
    float moved = 0.0f;
    for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
    {
        moved = std::max(moved, Distance(&cloth.Particles()[3 * i], &mesh.rest[3 * i]));
    }
    CHECK(moved == 0.0f); // not stepped here: gravity has not pulled it
}

} // namespace

void TestPleats()
{
    // the folds of the pleated skirt lie under the plain cage: bound to it, and back in their places at rest
    const dl::SkinModel model = Figure(0.9f);
    const dl::ClothMesh mesh = Mesh(model);
    CHECK(mesh.binds.size() == mesh.vertexCount);
    dl::ClothSettings settings;
    settings.gravity = 0.0f;
    const std::vector<dl::Affine> skin = dl::SkinMatrices(model, {});
    dl::Cloth cloth;
    cloth.Update(mesh, model, skin, dl::Affine{}, kDt, settings);
    float away = 0.0f, deepest = 0.0f;
    for (std::uint32_t i = 0; i < mesh.vertexCount; ++i)
    {
        away = std::max(away, Distance(&cloth.Drawn()[8 * i], model.vertices[mesh.firstVertex + i].position));
        deepest = std::min(deepest, mesh.binds[i].off);
    }
    CHECK(away < 1.0e-3f);
    CHECK(deepest < -0.01f);
    // the skirt's joint takes the rings twice as wide: the limits hold them at kOpen, and the columns keep their length
    const auto widest = [&](float wide)
    {
        std::vector<dl::Affine> turns(kJoints);
        turns[kSkirt].m[0][0] = turns[kSkirt].m[2][2] = wide;
        const std::vector<dl::Affine> pulled = dl::SkinMatrices(model, turns);
        dl::ClothSettings tight = settings;
        tight.maxDistance = 0.5f;
        dl::Cloth wideCloth;
        for (int f = 0; f < 120; ++f)
        {
            wideCloth.Update(mesh, model, pulled, dl::Affine{}, kDt, tight);
        }
        float most = 0.0f, longest = 0.0f;
        for (const dl::ClothLink& link : mesh.limit)
        {
            const std::vector<float>& x = wideCloth.Particles();
            most = std::max(most, Distance(&x[3 * link.a], &x[3 * link.b]) / (link.rest / kOpen));
        }
        for (const dl::ClothLink& link : mesh.stretch)
        {
            const std::vector<float>& x = wideCloth.Particles();
            longest = std::max(longest, Distance(&x[3 * link.a], &x[3 * link.b]) / link.rest);
        }
        return std::pair<float, float>{most, longest};
    };
    // and pressed to a third of its width the pleats close no further than they may
    dl::ClothSettings tight = settings;
    tight.maxDistance = 0.5f;
    std::vector<dl::Affine> turns(kJoints);
    turns[kSkirt].m[0][0] = turns[kSkirt].m[2][2] = 0.3f;
    const std::vector<dl::Affine> pressed = dl::SkinMatrices(model, turns);
    dl::Cloth narrow;
    float nearest = 1.0f;
    for (int f = 0; f < 120; ++f)
    {
        narrow.Update(mesh, model, pressed, dl::Affine{}, kDt, tight);
    }
    for (const dl::ClothLink& link : mesh.limit)
    {
        const std::vector<float>& x = narrow.Particles();
        nearest = std::min(nearest, Distance(&x[3 * link.a], &x[3 * link.b]) / (link.rest / kOpen));
    }
    CHECK(nearest > 0.55f);
    const auto [most, longest] = widest(2.0f);
    std::printf("  a ring pulled wide: %.2f of its width at most, a column %.3f of its length\n", most, longest);
    CHECK(most < kOpen * 1.02f);
    CHECK(longest < 1.03f);
}

void TestBackstop()
{
    // the plain figure has nothing under its skirt
    const dl::ClothMesh bare = Mesh(Figure());
    CHECK(std::count(bare.under.begin(), bare.under.end(), dl::kNoUnder) == static_cast<long long>(bare.under.size()));
    // with the body: the free particles of the rings over it find it, pinned ones never
    const dl::SkinModel model = Figure(1.0f, true);
    const dl::ClothMesh mesh = Mesh(model);
    int found = 0;
    bool pinnedNone = true;
    for (std::size_t i = 0; i < mesh.under.size(); ++i)
    {
        found += mesh.under[i] != dl::kNoUnder ? 1 : 0;
        pinnedNone = pinnedNone && (mesh.inverseMass[i] > 0.0f || mesh.under[i] == dl::kNoUnder);
    }
    CHECK(found >= kColumns);
    CHECK(pinnedNone);
    // the thigh moves 6 cm out in two frames (1.8 m/s, a frame's move past the backstop's reach, so its plane must move
    // across the substeps), past what its capsule covers: the body pokes through the skinned
    // skirt, the cloth stays over it by the thickness (or its gap at rest); without the backstop it does not
    const auto thigh = [&model](float out)
    {
        std::vector<dl::Affine> turns(kJoints);
        turns[kUpperLeg] = At(out, 0.0f, 0.0f);
        return dl::SkinMatrices(model, turns);
    };
    const auto deepest = [&model, &thigh](const dl::ClothMesh& cloth, const dl::ClothMesh& with)
    {
        const dl::ClothSettings settings;
        dl::Cloth sim;
        for (int f = 0; f < 60; ++f)
        {
            sim.Update(cloth, model, thigh(0.06f * std::min(static_cast<float>(f) / 2.0f, 1.0f)), dl::Affine{}, kDt,
                       settings);
        }
        const std::vector<dl::Affine> skin = thigh(0.06f);
        float worst = std::numeric_limits<float>::max();
        for (std::size_t i = 0; i < with.under.size(); ++i)
        {
            if (with.under[i] == dl::kNoUnder)
            {
                continue;
            }
            float q[3];
            dl::SkinPoint(model.vertices[with.under[i]], skin, q);
            const float* n = model.vertices[with.under[i]].normal; // the turn moves, it does not turn
            const float* x = &sim.Particles()[3 * i];
            const float over = n[0] * (x[0] - q[0]) + n[1] * (x[1] - q[1]) + n[2] * (x[2] - q[2]);
            worst = std::min(worst, over - std::min(settings.thickness, with.underGap[i]));
        }
        return worst;
    };
    dl::ClothMesh loose = mesh;
    loose.under.assign(loose.under.size(), dl::kNoUnder);
    const float held = deepest(mesh, mesh);
    const float through = deepest(loose, mesh);
    std::printf("  the body 6 cm out: the cloth %.4f m over its keep with the backstop, %.4f without\n", held, through);
    CHECK(held > -1.0e-4f);
    CHECK(through < -0.01f);
    // the body jumps 30 cm out in one frame (a limb swung through): the particles left deep under its planes are not
    // thrown across it, and the tether holds every one (the thigh's capsule left out: it is the backstop's test)
    const dl::ClothSettings settings;
    dl::ClothMesh noCapsules = mesh;
    noCapsules.capsules.clear();
    dl::Cloth sim;
    for (int f = 0; f < 30; ++f)
    {
        sim.Update(noCapsules, model, thigh(0.0f), dl::Affine{}, kDt, settings);
    }
    for (int f = 0; f < 5; ++f)
    {
        sim.Update(noCapsules, model, thigh(0.3f), dl::Affine{}, kDt, settings);
    }
    bool tethered = true;
    for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
    {
        tethered = tethered && Distance(&sim.Particles()[3 * i], &sim.Targets()[3 * i]) <=
                                   settings.maxDistance * mesh.maxDistance[i] + 1.0e-3f;
    }
    CHECK(tethered);
}

void TestLap()
{
    const dl::SkinModel model = Figure();
    const dl::ClothMesh mesh = Mesh(model);
    // the thigh turned forward about x by `degrees`: what hung down points to +z at 90
    const auto raised = [&model](float degrees)
    {
        const float a = degrees * kPi / 180.0f;
        std::vector<dl::Affine> turns(kJoints);
        dl::Affine& t = turns[kUpperLeg];
        t.m[1][1] = std::cos(a);
        t.m[1][2] = -std::sin(a);
        t.m[2][1] = std::sin(a);
        t.m[2][2] = std::cos(a);
        return dl::SkinMatrices(model, turns);
    };
    dl::Cloth still;
    still.Update(mesh, model, raised(90.0f), dl::Affine{}, kDt, dl::ClothSettings{});
    float most = 0.0f;
    bool others = true;
    for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
    {
        const float moved = Distance(&still.Targets()[3 * i], &mesh.rest[3 * i]); // the skirt hangs on the hips here
        most = std::max(most, moved);
        others = others && (moved < 1.0e-6f || (mesh.inverseMass[i] > 0.0f && mesh.rest[3 * i] < 0.06f));
    }
    CHECK(most > 0.08f && most < 0.12f);
    CHECK(others);
    const auto carried = [&](float friction)
    {
        dl::ClothSettings settings;
        settings.friction = friction;
        dl::Cloth cloth;
        for (int f = 0; f < 40; ++f)
        {
            cloth.Update(mesh, model, raised(std::min(3.0f * static_cast<float>(f), 90.0f)), dl::Affine{}, kDt, settings);
        }
        float furthest = 0.0f;
        for (std::size_t i = 0; i < mesh.skinVertex.size(); ++i)
        {
            furthest = std::max(furthest, cloth.Particles()[3 * i + 2]);
        }
        return furthest;
    };
    const float slippery = carried(0.0f);
    const float held = carried(1.0f);
    std::printf("  the hem on the raised thigh: %.4f m ahead slippery, %.4f with friction\n", slippery, held);
    CHECK(held > slippery + 1.0e-3f);
}

int main()
{
    TestLap();
    TestBuild();
    TestRest();
    TestGravity();
    TestHand();
    TestFrameRate();
    TestInertia();
    TestReset();
    TestSchedule();
    TestPleats();
    TestBackstop();
    TestNumbers();
    TestCapsule();
    TestTurn();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
