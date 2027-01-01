// test_skirt.cpp - tests of the skirt that follows the legs (render/Skirt.h; no window, no GPU), on a model built in code:
// hips, two thighs as tubes with a knee under each, and a flared skirt of 8 rings of 16 columns with its cage.
// What is checked:
//   1. the build: the skirt's run, the cage, the waistband and the body under it are found; a model without the springs,
//      without a cage or without knees is refused; RemoveSprings takes only the skirt's
//   2. at rest every point of the cage and every drawn vertex is where it was modelled, and stays there
//   3. a raised thigh: no vertex of it stands outside the skirt beside its columns, every link keeps its length, the hem on
//      that side goes out and up with it, the far side stays within 15 degrees, the waistband does not move
//   4. a swing taken in small steps is smooth: no link turns faster than a few times the thigh; let go, it falls back to rest,
//      the cloth by the waist ahead of the hem
//   5. the same after a second at 30, 60 and 144 frames a second
//   6. started into a walk, the hem lags behind; at an even speed it hangs as standing, but for the air, which holds the front in
//      and the back a little out; a hand that hangs inside it is moved out, and back when the skirt is gone
//   7. a skirt over the knees: a shin drawn up behind lifts its back and does not stand out of it; a short one lets it go by
//   8. a jump of the figure and numbers that are none set the skirt where the pose puts it
//   9. after the first frame no frame asks for memory, short skirt or long
// Returns 1 when a check fails.
#include "check.h"
#include "core/Finite.h"
#include "render/HandRoom.h"
#include "render/Skirt.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <new>
#include <string>
#include <vector>

static long g_asked = 0; ///< how often this program has asked for memory

void* operator new(std::size_t bytes)
{
    ++g_asked;
    void* const p = std::malloc(bytes);
    return p != nullptr ? p : throw std::bad_alloc();
}
void operator delete(void* p) noexcept
{
    std::free(p);
}
void operator delete(void* p, std::size_t) noexcept
{
    std::free(p);
}

namespace
{

constexpr int kRings = 8;
constexpr int kColumns = 16;
constexpr float kPi = 3.14159265f;
constexpr float kDt = 1.0f / 60.0f;
constexpr float kHip = 0.95f;
constexpr float kLeg = 0.065f; ///< a thigh's radius

enum Joint
{
    kRoot,
    kHips,
    kLeftThigh,
    kLeftKnee,
    kRightThigh,
    kRightKnee,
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

dl::SkinModel Figure()
{
    dl::SkinModel model;
    const char* names[kJoints] = {"root", "hips", "leftUpperLeg", "leftLowerLeg", "rightUpperLeg", "rightLowerLeg", "J_Sec_Skirt"};
    const int parents[kJoints] = {-1, kRoot, kHips, kLeftThigh, kHips, kRightThigh, kHips};
    const float places[kJoints][3] = {{0, 0, 0}, {0, 1.0f, 0}, {0.075f, kHip, 0}, {0.075f, 0.5f, 0}, {-0.075f, kHip, 0}, {-0.075f, 0.5f, 0}, {0, kHip, 0}};
    model.joints.resize(kJoints);
    for (int j = 0; j < kJoints; ++j)
    {
        const float* up = parents[j] >= 0 ? places[parents[j]] : places[kRoot];
        model.joints[j].name = names[j];
        model.joints[j].parent = parents[j];
        model.joints[j].localBind = At(places[j][0] - up[0], places[j][1] - up[1], places[j][2] - up[2]);
    }
    const std::vector<dl::Affine> rest = dl::RestGlobals(model);
    for (int j = 0; j < kJoints; ++j)
    {
        model.joints[j].inverseBind = dl::Inverse(rest[j]);
    }
    // the thighs, one part
    for (const int joint : {kLeftThigh, kRightThigh})
    {
        const std::uint32_t first = static_cast<std::uint32_t>(model.vertices.size());
        for (int r = 0; r < 18; ++r)
        {
            for (int c = 0; c < 16; ++c)
            {
                const float a = 2.0f * kPi * static_cast<float>(c) / 16.0f;
                model.vertices.push_back(Vertex(places[joint][0] + kLeg * std::cos(a), kHip - 0.025f * static_cast<float>(r),
                                                kLeg * std::sin(a), std::cos(a), std::sin(a), joint));
            }
        }
        for (std::uint32_t r = 0; r + 1 < 18; ++r)
        {
            for (std::uint32_t c = 0; c < 16; ++c)
            {
                const std::uint32_t a = first + r * 16 + c;
                const std::uint32_t b = first + r * 16 + (c + 1) % 16;
                model.indices.insert(model.indices.end(), {a, b, b + 16, a, b + 16, a + 16});
            }
        }
    }
    model.parts.push_back({0, 0, static_cast<std::uint32_t>(model.indices.size())});
    // the skirt, then the cage: the same rings, the cage's with no seam and drawn by no part
    const std::uint32_t start = static_cast<std::uint32_t>(model.indices.size());
    for (int turn = 0; turn < 2; ++turn)
    {
        const std::uint32_t first = static_cast<std::uint32_t>(model.vertices.size());
        const int columns = turn == 0 ? kColumns + 1 : kColumns;
        for (int r = 0; r < kRings; ++r)
        {
            for (int c = 0; c < columns; ++c)
            {
                const float radius = 0.155f + 0.012f * static_cast<float>(r);
                const float a = 2.0f * kPi * static_cast<float>(c % kColumns) / kColumns;
                model.vertices.push_back(Vertex(radius * std::cos(a), 1.0f - 0.05f * static_cast<float>(r), radius * std::sin(a),
                                                std::cos(a), std::sin(a), r == 0 ? kHips : kSkirt));
            }
        }
        if (turn == 1)
        {
            model.cage.firstVertex = first;
            model.cage.rows = kRings;
            model.cage.columns = kColumns;
            break;
        }
        for (std::uint32_t r = 0; r + 1 < kRings; ++r)
        {
            for (std::uint32_t c = 0; c < kColumns; ++c)
            {
                const std::uint32_t a = first + r * (kColumns + 1) + c;
                const std::uint32_t d = a + kColumns + 1;
                model.indices.insert(model.indices.end(), {a, a + 1, d + 1, a, d + 1, d});
            }
        }
    }
    model.parts.push_back({1, start, static_cast<std::uint32_t>(model.indices.size()) - start});
    for (const char* name : {"Skirt", "Hair"})
    {
        dl::SkinSpring spring;
        spring.name = name;
        dl::SkinSpringJoint joint;
        joint.joint = kSkirt;
        spring.joints.push_back(joint);
        model.springs.push_back(spring);
    }
    return model;
}

/// The left thigh raised ahead (toward +z) by `angle` radians, about its joint.
std::vector<dl::Affine> Raised(const dl::SkinModel& model, float angle)
{
    dl::Affine about; // down (0, -1, 0) goes to (0, -cos, sin)
    about.m[1][1] = std::cos(angle);
    about.m[1][2] = -std::sin(angle);
    about.m[2][1] = std::sin(angle);
    about.m[2][2] = std::cos(angle);
    about.m[3][1] = kHip - kHip * std::cos(angle);
    about.m[3][2] = kHip * std::sin(angle);
    std::vector<dl::Affine> skin(model.joints.size());
    skin[kLeftThigh] = about;
    skin[kLeftKnee] = about;
    return skin;
}

dl::SkirtMesh Mesh(const dl::SkinModel& model)
{
    dl::SkirtMesh mesh;
    std::string error;
    CHECK(dl::BuildSkirt(model, "Skirt", mesh, error));
    if (!error.empty())
    {
        std::printf("  %s\n", error.c_str());
    }
    return mesh;
}

float Apart(const std::vector<float>& a, const std::vector<float>& b)
{
    float most = 0.0f;
    for (std::size_t i = 0; i < a.size(); ++i)
    {
        most = std::max(most, std::fabs(a[i] - b[i]));
    }
    return most;
}

/// The angle from straight down of the line from the band to the hem of column c, in degrees.
float Hangs(const dl::SkirtMesh& mesh, const std::vector<float>& cage, std::size_t c)
{
    const std::size_t top = 3 * (mesh.band * mesh.columns + c);
    const std::size_t hem = 3 * ((mesh.rows - 1) * mesh.columns + c);
    const float out = (cage[hem] - cage[top]) * mesh.away[2 * c] + (cage[hem + 2] - cage[top + 2]) * mesh.away[2 * c + 1];
    return std::atan2(out, cage[top + 1] - cage[hem + 1]) * 180.0f / kPi;
}

void TestBuild()
{
    dl::SkinModel model = Figure();
    const dl::SkirtMesh mesh = Mesh(model);
    CHECK(mesh.firstVertex == 2 * 18 * 16);
    CHECK(mesh.vertexCount == kRings * (kColumns + 1));
    CHECK(mesh.rows == kRings && mesh.columns == kColumns && mesh.band == 0);
    CHECK(mesh.binds.size() == mesh.vertexCount);
    CHECK(mesh.body.size() == 2 * 18 * 16);
    dl::SkirtMesh none;
    std::string error;
    CHECK(!dl::BuildSkirt(model, "Cape", none, error));
    dl::SkinModel bare = model;
    bare.cage.rows = 0;
    CHECK(!dl::BuildSkirt(bare, "Skirt", none, error));
    dl::SkinModel stiff = model;
    stiff.joints[kRightKnee].name = "shin";
    CHECK(!dl::BuildSkirt(stiff, "Skirt", none, error));
    dl::RemoveSprings(model, "Skirt");
    CHECK(model.springs.size() == 1 && model.springs[0].name == "Hair");
}

void TestRest()
{
    const dl::SkinModel model = Figure();
    const dl::SkirtMesh mesh = Mesh(model);
    dl::Skirt skirt;
    const std::vector<dl::Affine> skin(model.joints.size());
    for (int f = 0; f < 60; ++f)
    {
        skirt.Update(mesh, model, skin, dl::Affine{}, kDt, dl::SkirtSettings{});
    }
    CHECK(Apart(skirt.Cage(), mesh.rest) < 0.004f);
    float most = 0.0f;
    for (std::uint32_t i = 0; i < mesh.vertexCount; ++i)
    {
        for (std::size_t k = 0; k < 3; ++k)
        {
            most = std::max(most, std::fabs(skirt.Drawn()[8 * i + k] - model.vertices[mesh.firstVertex + i].position[k]));
        }
    }
    CHECK(most < 0.004f);
}

void TestRaised()
{
    const dl::SkinModel model = Figure();
    const dl::SkirtMesh mesh = Mesh(model);
    dl::Skirt still;
    still.Update(mesh, model, std::vector<dl::Affine>(model.joints.size()), dl::Affine{}, kDt, dl::SkirtSettings{});
    for (const float degrees : {20.0f, 40.0f, 60.0f, 80.0f})
    {
        const std::vector<dl::Affine> skin = Raised(model, degrees * kPi / 180.0f);
        dl::Skirt skirt;
        skirt.Update(mesh, model, skin, dl::Affine{}, kDt, dl::SkirtSettings{});
        const std::vector<float>& cage = skirt.Cage();
        float through = 0.0f;
        for (const std::uint32_t v : mesh.body)
        {
            float p[3];
            dl::SkinPoint(model.vertices[v], skin, p);
            for (std::size_t c = 0; c < kColumns; ++c)
            {
                const float ax = mesh.away[2 * c];
                const float az = mesh.away[2 * c + 1];
                for (std::size_t r = 3; r < kRings; ++r) // the first two rows are the fold of the hip
                {
                    const float* a = &cage[3 * ((r - 1) * kColumns + c)];
                    const float* b = &cage[3 * (r * kColumns + c)];
                    if (std::fabs((p[0] - a[0]) * az - (p[2] - a[2]) * ax) > 0.01f)
                    {
                        continue;
                    }
                    const float lx = (b[0] - a[0]) * ax + (b[2] - a[2]) * az;
                    const float ly = b[1] - a[1];
                    const float qx = (p[0] - a[0]) * ax + (p[2] - a[2]) * az;
                    const float qy = p[1] - a[1];
                    const float length = std::hypot(lx, ly);
                    const float along = (qx * lx + qy * ly) / length;
                    if (along >= 0.0f && along <= length)
                    {
                        through = std::max(through, (qy * lx - qx * ly) / length); // out of the link, away from the axis
                    }
                }
            }
        }
        if (through > 0.004f)
        {
            std::printf("  raised %.0f: the thigh stands %.1f mm out\n", static_cast<double>(degrees), static_cast<double>(through) * 1000.0);
        }
        CHECK(through <= 0.004f);
        for (std::size_t i = kColumns; i < cage.size() / 3; ++i)
        {
            const float* a = &cage[3 * (i - kColumns)];
            const float* b = &cage[3 * i];
            CHECK(std::fabs(std::hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) - std::hypot(mesh.length[i], mesh.aside[i])) < 1.0e-4f);
        }
        // column 3 is ahead on the raised side (x = r cos, z = r sin), column 11 behind on the other
        CHECK(Hangs(mesh, cage, 3) > Hangs(mesh, still.Cage(), 3) + 0.7f * (degrees - 25.0f)); // it hangs clear of her by about 25 degrees
        CHECK(Hangs(mesh, cage, 3) < degrees + 15.0f);
        CHECK(std::fabs(Hangs(mesh, cage, 11) - Hangs(mesh, still.Cage(), 11)) < 15.0f);
        for (std::size_t i = 0; i < 3 * kColumns; ++i)
        {
            CHECK(std::fabs(cage[i] - mesh.rest[i]) < 1.0e-4f);
        }
    }
}

void TestSmooth()
{
    const dl::SkinModel model = Figure();
    const dl::SkirtMesh mesh = Mesh(model);
    dl::Skirt skirt;
    std::vector<float> last;
    float most = 0.0f;
    float thigh = 0.0f;
    float before = 0.0f;
    for (int f = 0; f < 240; ++f)
    {
        const float angle = 0.7f * std::sin(2.0f * kPi * 1.5f * static_cast<float>(f) * kDt);
        skirt.Update(mesh, model, Raised(model, angle), dl::Affine{}, kDt, dl::SkirtSettings{});
        if (!last.empty())
        {
            for (std::size_t c = 0; c < kColumns; ++c)
            {
                most = std::max(most, std::fabs(Hangs(mesh, skirt.Cage(), c) - Hangs(mesh, last, c)));
            }
            thigh = std::max(thigh, std::fabs(angle - before) * 180.0f / kPi);
        }
        last = skirt.Cage();
        before = angle;
    }
    CHECK(most < 3.0f * thigh);
    for (int f = 0; f < 240; ++f)
    {
        skirt.Update(mesh, model, std::vector<dl::Affine>(model.joints.size()), dl::Affine{}, kDt, dl::SkirtSettings{});
    }
    CHECK(Apart(skirt.Cage(), mesh.rest) < 0.005f);
}

/// The angle of the link that ends in `row` from straight down, in degrees.
float Turned(const dl::SkirtMesh& mesh, const std::vector<float>& cage, std::size_t row, std::size_t c)
{
    const float* a = &cage[3 * ((row - 1) * kColumns + c)];
    const float* b = &cage[3 * (row * kColumns + c)];
    const float out = (b[0] - a[0]) * mesh.away[2 * c] + (b[2] - a[2]) * mesh.away[2 * c + 1];
    return std::atan2(out, a[1] - b[1]) * 180.0f / kPi;
}

void TestFalls()
{
    const dl::SkinModel model = Figure();
    const dl::SkirtMesh mesh = Mesh(model);
    const std::vector<dl::Affine> rest(model.joints.size());
    const std::size_t first = mesh.band + 1;
    const std::size_t hem = kRings - 1;
    // the share of the lift that is left a tenth of a second after the leg has gone, by the waist and at the hem
    const auto left = [&](float trail, float& waist, float& low)
    {
        dl::SkirtSettings settings;
        settings.trail = trail;
        dl::Skirt skirt;
        skirt.Update(mesh, model, Raised(model, 0.9f), dl::Affine{}, kDt, settings);
        const std::vector<float> up = skirt.Cage();
        for (int f = 0; f < 6; ++f)
        {
            skirt.Update(mesh, model, rest, dl::Affine{}, kDt, settings);
        }
        const auto share = [&](std::size_t row)
        {
            const float still = Turned(mesh, mesh.rest, row, 3);
            return (Turned(mesh, skirt.Cage(), row, 3) - still) / (Turned(mesh, up, row, 3) - still);
        };
        waist = share(first);
        low = share(hem);
    };
    float waist = 0.0f;
    float low = 0.0f;
    left(0.4f, waist, low);
    CHECK(waist < low - 0.2f);
    CHECK(low < 1.0f);
    left(0.0f, waist, low); // one rate for all of it: a board
    CHECK(std::fabs(waist - low) < 0.1f);
}

void TestRates()
{
    const dl::SkinModel model = Figure();
    const dl::SkirtMesh mesh = Mesh(model);
    std::vector<float> at[3];
    const int rates[3] = {30, 60, 144};
    for (int k = 0; k < 3; ++k)
    {
        // lifted, then let go: a quarter of a second into the fall
        dl::Skirt skirt;
        const float dt = 1.0f / static_cast<float>(rates[k]);
        skirt.Update(mesh, model, Raised(model, 0.9f), dl::Affine{}, dt, dl::SkirtSettings{});
        for (int f = 0; f < rates[k] / 2; ++f)
        {
            skirt.Update(mesh, model, std::vector<dl::Affine>(model.joints.size()), dl::Affine{}, dt, dl::SkirtSettings{});
        }
        at[k] = skirt.Cage();
    }
    CHECK(Apart(at[0], at[1]) < 0.002f);
    CHECK(Apart(at[1], at[2]) < 0.002f);
}

void TestInertia()
{
    const dl::SkinModel model = Figure();
    const dl::SkirtMesh mesh = Mesh(model);
    const std::vector<dl::Affine> skin(model.joints.size());
    dl::SkirtSettings still;
    still.air = 0.0f;
    dl::Skirt skirt;
    float z = 0.0f;
    float speed = 0.0f;
    float back = 0.0f;
    for (int f = 0; f < 240; ++f)
    {
        speed = std::min(3.0f, speed + 6.0f * kDt);
        z += speed * kDt;
        skirt.Update(mesh, model, skin, At(0, 0, z), kDt, still);
        back = std::max(back, Hangs(mesh, skirt.Cage(), 12) - Hangs(mesh, mesh.rest, 12)); // column 12 is straight behind
    }
    CHECK(back > 1.0f);
    CHECK(Apart(skirt.Cage(), mesh.rest) < 0.005f);
}

// A turn on the spot moves the body nowhere: the hem is not drawn out to one side.
void TestTurn()
{
    const dl::SkinModel model = Figure();
    const dl::SkirtMesh mesh = Mesh(model);
    const std::vector<dl::Affine> skin(model.joints.size());
    const float up[3] = {0.0f, 1.0f, 0.0f};
    dl::SkirtSettings still;
    still.air = 0.0f;
    dl::Skirt skirt;
    float most = 0.0f;
    for (int f = 0; f < 40; ++f)
    {
        skirt.Update(mesh, model, skin, dl::RotationAxis(up, 12.6f * kDt * static_cast<float>(std::min(f, 15))), kDt, still);
        most = f > 0 ? std::max(most, Apart(skirt.Cage(), mesh.rest)) : most;
    }
    CHECK(most < 0.003f);
}

// A steady run: the air she runs into holds the front in, against the body, and the back a little out.
void TestAir()
{
    const dl::SkinModel model = Figure();
    const dl::SkirtMesh mesh = Mesh(model);
    const std::vector<dl::Affine> skin(model.joints.size());
    dl::Skirt skirt;
    for (int f = 0; f < 240; ++f)
    {
        skirt.Update(mesh, model, skin, At(0, 0, 6.0f * kDt * static_cast<float>(f)), kDt, dl::SkirtSettings{});
    }
    const float front = Hangs(mesh, skirt.Cage(), 4) - Hangs(mesh, mesh.rest, 4); // column 4 is straight ahead
    const float back = Hangs(mesh, skirt.Cage(), 12) - Hangs(mesh, mesh.rest, 12);
    CHECK(front <= 0.1f);
    CHECK(back > 3.0f && back < 20.0f);

    // a wind from behind on one who stands lifts the hem before her; the same wind on one who goes along with it as fast does nothing
    dl::Skirt blown;
    blown.wind[2] = 6.0f;
    for (int f = 0; f < 240; ++f)
    {
        blown.Update(mesh, model, skin, dl::Affine{}, kDt, dl::SkirtSettings{});
    }
    CHECK(Hangs(mesh, blown.Cage(), 4) - Hangs(mesh, mesh.rest, 4) > 1.0f);
    CHECK(Hangs(mesh, blown.Cage(), 12) - Hangs(mesh, mesh.rest, 12) <= 0.1f);
}

// An arm that hangs with its hand inside the skirt is turned out until the hand has its room, and comes back after; one
// that hangs clear of it is left alone.
void TestHands()
{
    dl::SkinModel model = Figure();
    const dl::SkirtMesh mesh = Mesh(model);
    const char* names[4] = {"leftUpperArm", "leftHand", "rightUpperArm", "rightHand"};
    const float places[4][3] = {{0.16f, 1.35f, 0.0f}, {0.05f, 0.80f, 0.0f}, {-0.16f, 1.35f, 0.0f}, {-0.60f, 0.80f, 0.0f}};
    const std::size_t first = model.joints.size();
    for (int k = 0; k < 4; ++k)
    {
        dl::SkinJoint j;
        const bool hand = k % 2 == 1;
        j.name = names[k];
        j.parent = hand ? static_cast<int>(first) + k - 1 : 0;
        const float from[3] = {hand ? places[k - 1][0] : 0.0f, hand ? places[k - 1][1] : 0.0f, 0.0f};
        j.localBind = At(places[k][0] - from[0], places[k][1] - from[1], places[k][2]);
        j.inverseBind = At(-places[k][0], -places[k][1], -places[k][2]);
        model.joints.push_back(j);
    }
    dl::HandRoom hands;
    CHECK(hands.Set(model));
    const std::vector<dl::Affine> pose(model.joints.size());
    // the skirt at the height of the hand, on the hand's side
    float wall = 0.0f;
    for (std::size_t i = 0; i < mesh.rest.size() / 3; ++i)
    {
        if (std::fabs(mesh.rest[3 * i + 1] - 0.80f) < 0.04f)
        {
            wall = std::max(wall, mesh.rest[3 * i]);
        }
    }
    CHECK(wall > 0.06f && wall < 0.3f); // the hand hangs inside it
    std::vector<dl::Affine> turns;
    float before = places[1][0];
    float jump = 0.0f;
    for (int f = 0; f < 60; ++f)
    {
        turns = pose;
        CHECK(hands.Apply(mesh, mesh.rest, model, turns, kDt));
        const float x = dl::PoseGlobals(model, turns)[first + 1].m[3][0];
        jump = std::max(jump, std::fabs(x - before));
        before = x;
    }
    const std::vector<dl::Affine> posed = dl::PoseGlobals(model, turns);
    CHECK(posed[first + 1].m[3][0] > std::min(wall, places[1][0] + 0.10f)); // out of it, or as far as an arm is moved
    CHECK(jump < 0.07f);
    CHECK(std::fabs(posed[first + 3].m[3][0] - places[3][0]) < 1.0e-5f); // the other hand hangs beside it
    // the skirt gone up: the arm is back in its pose after a while
    std::vector<float> high = mesh.rest;
    for (std::size_t i = 0; i < high.size() / 3; ++i)
    {
        high[3 * i + 1] += 1.0f;
    }
    for (int f = 0; f < 120; ++f)
    {
        turns = pose;
        hands.Apply(mesh, high, model, turns, kDt);
    }
    CHECK(std::fabs(dl::PoseGlobals(model, turns)[first + 1].m[3][0] - places[1][0]) < 1.0e-3f);
}

/// The figure with feet, tubes for shins and the skirt let down to a hand over the ankles.
dl::SkinModel Long()
{
    dl::SkinModel model = Figure();
    for (int side = 0; side < 2; ++side)
    {
        const int knee = side == 0 ? kLeftKnee : kRightKnee;
        dl::SkinJoint foot = model.joints[static_cast<std::size_t>(knee)];
        foot.name = side == 0 ? "leftFoot" : "rightFoot";
        foot.parent = knee;
        foot.localBind = At(0.0f, -0.42f, 0.0f);
        foot.inverseBind = At(side == 0 ? -0.075f : 0.075f, -0.08f, 0.0f);
        model.joints.push_back(foot);
        for (int i = 0; i < 16 * 16; ++i)
        {
            const float a = 2.0f * kPi * static_cast<float>(i % 16) / 16.0f;
            model.vertices.push_back(Vertex((side == 0 ? 0.075f : -0.075f) + 0.05f * std::cos(a), 0.5f - 0.026f * static_cast<float>(i / 16), 0.05f * std::sin(a), std::cos(a), std::sin(a), knee));
        }
    }
    const std::uint32_t from = static_cast<std::uint32_t>(model.indices.size());
    for (std::uint32_t v = static_cast<std::uint32_t>(model.vertices.size()) - 2 * 16 * 16; v + 2 < model.vertices.size(); v += 2)
    {
        model.indices.insert(model.indices.end(), {v, v + 1, v + 2}); // some part draws them all
    }
    model.indices.push_back(static_cast<std::uint32_t>(model.vertices.size()) - 1);
    model.indices.resize(model.indices.size() + 2, model.indices.back());
    model.parts.push_back({0, from, static_cast<std::uint32_t>(model.indices.size()) - from});
    for (std::size_t i = 2 * 18 * 16; i < model.cage.firstVertex + kRings * kColumns; ++i)
    {
        float& y = model.vertices[i].position[1];
        y = 1.0f - (1.0f - y) * 0.82f / 0.35f; // the hem from 0.65 down to 0.18
    }
    return model;
}

void TestLong()
{
    CHECK(!Mesh(Figure()).isLong);
    const dl::SkinModel model = Long();
    const dl::SkirtMesh mesh = Mesh(model);
    CHECK(mesh.isLong && mesh.shins[0] == kLeftKnee && mesh.shins[1] == kRightKnee);
    CHECK(mesh.body.size() == 2 * 18 * 16 + 2 * 15 * 16); // all but the lowest ring, which is by the ankle
    // the left leg behind in a step: the thigh 0.2 radians back, the shin 0.6 more
    std::vector<dl::Affine> skin = Raised(model, -0.2f);
    const dl::Affine thigh = skin[kLeftThigh];
    skin = Raised(model, -0.6f);
    dl::Affine shin = skin[kLeftThigh]; // about the hip: brought to turn about the knee
    shin.m[3][1] = 0.5f - 0.5f * shin.m[1][1];
    shin.m[3][2] = -0.5f * shin.m[1][2];
    skin.assign(model.joints.size(), dl::Affine{});
    skin[kLeftThigh] = thigh;
    skin[kLeftKnee] = skin[kJoints] = dl::Compose(shin, thigh);
    dl::Skirt still;
    still.Update(mesh, model, std::vector<dl::Affine>(model.joints.size()), dl::Affine{}, kDt, dl::SkirtSettings{});
    dl::Skirt skirt;
    skirt.Update(mesh, model, skin, dl::Affine{}, kDt, dl::SkirtSettings{});
    CHECK(Hangs(mesh, skirt.Cage(), 13) > Hangs(mesh, still.Cage(), 13) + 3.0f); // behind her left
    CHECK(std::fabs(Hangs(mesh, skirt.Cage(), 4) - Hangs(mesh, still.Cage(), 4)) < 6.0f);
    // the back of the shin, over the hem, is ahead of the cloth behind it
    float most = -1.0f;
    for (const std::uint32_t v : mesh.body)
    {
        float p[3];
        dl::SkinPoint(model.vertices[v], skin, p);
        const std::size_t c = static_cast<std::size_t>(std::lround((std::atan2(p[2], p[0]) / (2.0f * kPi) + 1.0f) * kColumns)) % kColumns;
        for (std::size_t r = 1; r < kRings && model.vertices[v].joints[0] == kLeftKnee; ++r)
        {
            const float* a = &skirt.Cage()[3 * ((r - 1) * kColumns + c)];
            const float* b = &skirt.Cage()[3 * (r * kColumns + c)];
            if (p[1] <= a[1] && p[1] > b[1] && p[2] < -0.05f)
            {
                const float t = (a[1] - p[1]) / (a[1] - b[1]);
                most = std::max(most, std::hypot(p[0], p[2]) - std::hypot(a[0] + (b[0] - a[0]) * t, a[2] + (b[2] - a[2]) * t));
            }
        }
    }
    CHECK(most > -1.0f && most < 0.025f); // sixteen columns lie flat between them, and the leg goes out between two

    // a turn on the spot: the hem stands behind the hips on the way, is thrown out a little, and comes to rest where it hung
    const std::vector<dl::Affine> rest(model.joints.size());
    const float up[3] = {0.0f, 1.0f, 0.0f};
    dl::Skirt turned;
    float behind = 0.0f;
    float out = 0.0f;
    for (int f = 0; f < 240; ++f)
    {
        turned.Update(mesh, model, rest, dl::RotationAxis(up, 3.0f * kDt * static_cast<float>(std::min(f, 30))), kDt, dl::SkirtSettings{});
        const std::size_t hem = (kRings - 1) * kColumns + 4; // straight ahead
        const float* at = &turned.Cage()[3 * hem];
        behind = std::min(behind, std::atan2(at[0], at[2]) - std::atan2(mesh.rest[3 * hem], mesh.rest[3 * hem + 2]));
        out = std::max(out, Hangs(mesh, turned.Cage(), 4) - Hangs(mesh, still.Cage(), 4));
    }
    CHECK(behind < -0.08f && behind > -0.31f);
    CHECK(out > 1.0f && out < 9.0f);
    CHECK(Apart(turned.Cage(), still.Cage()) < 0.003f);
}

void TestResets()
{
    const dl::SkinModel model = Figure();
    const dl::SkirtMesh mesh = Mesh(model);
    const std::vector<dl::Affine> rest(model.joints.size());
    dl::Skirt fresh;
    fresh.Update(mesh, model, rest, dl::Affine{}, kDt, dl::SkirtSettings{});
    dl::Skirt skirt;
    skirt.Update(mesh, model, Raised(model, 0.9f), dl::Affine{}, kDt, dl::SkirtSettings{});
    skirt.Update(mesh, model, rest, At(5.0f, 0, 0), kDt, dl::SkirtSettings{}); // across the island in a frame
    CHECK(Apart(skirt.Cage(), fresh.Cage()) < 1.0e-5f);
    std::vector<dl::Affine> broken = rest;
    broken[kHips].m[3][0] = std::numeric_limits<float>::quiet_NaN();
    skirt.Update(mesh, model, broken, dl::Affine{}, kDt, dl::SkirtSettings{});
    skirt.Update(mesh, model, rest, dl::Affine{}, std::numeric_limits<float>::quiet_NaN(), dl::SkirtSettings{});
    skirt.Update(mesh, model, rest, dl::Affine{}, kDt, dl::SkirtSettings{});
    CHECK(Apart(skirt.Cage(), fresh.Cage()) < 0.005f);
    CHECK(std::all_of(skirt.Drawn().begin(), skirt.Drawn().end(), [](float v) { return std::isfinite(v); }));
}

// The time of the world stands still at the shutter and comes back over a step that begins with next to nothing (render/LayerRipple.h TargetPace).
void TestStoppedTime()
{
    for (const dl::SkinModel& model : {Figure(), Long()})
    {
        const dl::SkirtMesh mesh = Mesh(model);
        for (const float step : {0.0f, 1.0e-12f, 1.0e-8f, 1.0e-5f, 1.0e-3f})
        {
            dl::Skirt skirt;
            const float times[] = {kDt, kDt, step, step, kDt, 0.0f, step, kDt, kDt};
            float at = 0.0f;
            for (const float dt : times)
            {
                at += 0.1f; // she walks on and the legs go on, whatever the time does
                skirt.Update(mesh, model, Raised(model, at), At(0.3f * at, 0.0f, at), dt, dl::SkirtSettings{});
                CHECK(dl::FitToDraw(skirt.Drawn().data(), skirt.Drawn().size()));
            }
        }
    }
}

void TestMemory()
{
    for (const dl::SkinModel& model : {Figure(), Long()})
    {
        const dl::SkirtMesh mesh = Mesh(model);
        const std::vector<dl::Affine> skin = Raised(model, 0.5f);
        dl::Skirt skirt;
        skirt.Update(mesh, model, skin, dl::Affine{}, kDt, dl::SkirtSettings{});
        const float up[3] = {0.0f, 1.0f, 0.0f};
        const long before = g_asked;
        for (int f = 1; f <= 60; ++f) // turning, as a long skirt that winds up has the most to do
        {
            skirt.Update(mesh, model, skin, dl::RotationAxis(up, 0.05f * static_cast<float>(f)), kDt, dl::SkirtSettings{});
        }
        CHECK(g_asked == before);
    }
}

} // namespace

int main()
{
    TestBuild();
    TestRest();
    TestRaised();
    TestSmooth();
    TestFalls();
    TestRates();
    TestInertia();
    TestTurn();
    TestAir();
    TestHands();
    TestLong();
    TestResets();
    TestStoppedTime();
    TestMemory();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
