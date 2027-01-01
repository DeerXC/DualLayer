// test_sleeve.cpp - tests of the wide sleeves that hang from the arms (render/Sleeve.h; no window, no GPU), on a model built in code:
// a trunk as a tube, two arms held out to the sides as tubes, and round each forearm a flat bag of cloth that lies behind it.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_sleeve.cpp src/render/Sleeve.cpp src/render/SkinModel.cpp
//       src/render/Material.cpp src/core/Config.cpp -o test_sleeve
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only sleeve
// What is checked:
//   1. the build: the run of vertices, the arms, the trunk; a model without the springs has no sleeves and no error
//   2. from arms held level the bags hang plumb, at their own depth, and stay quiet
//   3. a forearm turned about itself leaves the bag hanging: the hand twists in the sleeve
//   4. a hand in the trunk is brought out and no farther than that; a hand clear of it is not touched; one that goes from the back to
//      the front through the middle goes round by its own side
//   5. nothing that is drawn of a sleeve lies in the trunk, however the arm is laid on it
//   6. a sweep of the arm ends in the same place at 30, 60 and 144 frames a second, and the bag lags behind it on the way
//   7. a jump of the figure and numbers that are none set the sleeves hanging anew
//   8. hair that would hang into a sleeve comes to lie on its outside, with all that hangs on it; hair clear of the sleeves is not touched
// Returns 1 when a check fails.
#include "check.h"
#include "core/Finite.h"
#include "render/Sleeve.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include <string>
#include <vector>

namespace
{

using Skin = std::vector<dl::Affine>;
using dl::V3;
constexpr float kPi = 3.14159265f;
constexpr float kDt = 1.0f / 60.0f;
constexpr float kHigh = 1.3f;   ///< of the arms
constexpr float kTrunk = 0.13f; ///< the radius of the trunk
constexpr float kDeep = 0.35f;  ///< of the bags
constexpr float kCalm[3] = {0.0f, 0.0f, 0.0f};

enum Joint
{
    kHips,
    kLeftUpper,
    kLeftLower,
    kLeftHand,
    kRightUpper,
    kRightLower,
    kRightHand,
    kLeftSleeve,
    kRightSleeve,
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

/// The turn by `angle` about the axis `k` (0 x, 1 y, 2 z) through `c`.
dl::Affine About(int k, float angle, const V3& c)
{
    dl::Affine a;
    const int i = (k + 1) % 3;
    const int j = (k + 2) % 3;
    a.m[i][i] = a.m[j][j] = std::cos(angle);
    a.m[i][j] = std::sin(angle);
    a.m[j][i] = -std::sin(angle);
    return dl::Compose(dl::Compose(At(-c.x, -c.y, -c.z), a), At(c.x, c.y, c.z));
}

/// A tube of `rings` rings of 24 from `from` to `to`, along y or along x.
void Tube(dl::SkinModel& model, int joint, bool up, float from, float to, int rings, float radius)
{
    const std::uint32_t first = static_cast<std::uint32_t>(model.vertices.size());
    for (int r = 0; r < rings; ++r)
    {
        for (int c = 0; c < 24; ++c)
        {
            const float a = 2.0f * kPi * static_cast<float>(c) / 24.0f;
            const float s = from + (to - from) * static_cast<float>(r) / static_cast<float>(rings - 1);
            dl::SkinnedVertex v{};
            v.position[0] = up ? radius * std::sin(a) : s;
            v.position[1] = up ? s : kHigh + radius * std::sin(a);
            v.position[2] = radius * std::cos(a);
            v.joints[0] = static_cast<std::uint8_t>(joint);
            v.weights[0] = 255;
            model.vertices.push_back(v);
        }
    }
    for (std::uint32_t r = 0; r + 1 < static_cast<std::uint32_t>(rings); ++r)
    {
        for (std::uint32_t c = 0; c < 24; ++c)
        {
            const std::uint32_t a = first + r * 24 + c;
            const std::uint32_t b = first + r * 24 + (c + 1) % 24;
            model.indices.insert(model.indices.end(), {a, b, b + 24, a, b + 24, a + 24});
        }
    }
}

dl::SkinModel Figure()
{
    dl::SkinModel model;
    const char* names[kJoints] = {"hips", "leftUpperArm", "leftLowerArm", "leftHand", "rightUpperArm", "rightLowerArm", "rightHand", "Sleeve_left", "Sleeve_right"};
    const int parents[kJoints] = {-1, kHips, kLeftUpper, kLeftLower, kHips, kRightUpper, kRightLower, kLeftLower, kRightLower};
    const float x[kJoints] = {0.0f, -0.12f, -0.33f, -0.54f, 0.12f, 0.33f, 0.54f, -0.33f, 0.33f};
    model.joints.resize(kJoints);
    for (int j = 0; j < kJoints; ++j)
    {
        const std::size_t k = static_cast<std::size_t>(j);
        model.joints[k].name = names[j];
        model.joints[k].parent = parents[j];
        const float up = parents[j] < 0 ? 0.0f : parents[j] == kHips ? 1.0f : kHigh;
        model.joints[k].localBind = At(x[j] - (parents[j] < 0 ? 0.0f : x[parents[j]]), (j == kHips ? 1.0f : kHigh) - up, 0.0f);
        model.joints[k].inverseBind = At(-x[j], j == kHips ? -1.0f : -kHigh, 0.0f);
    }
    Tube(model, kHips, true, 0.7f, 1.2f, 24, kTrunk);
    for (const float side : {-1.0f, 1.0f})
    {
        Tube(model, side < 0.0f ? kLeftUpper : kRightUpper, false, side * 0.14f, side * 0.33f, 8, 0.035f);
        Tube(model, side < 0.0f ? kLeftLower : kRightLower, false, side * 0.33f, side * 0.54f, 8, 0.03f);
        Tube(model, side < 0.0f ? kLeftHand : kRightHand, false, side * 0.54f, side * 0.68f, 6, 0.02f);
    }
    // the bags: two layers of 9 by 9, from 0.04 over the arm down to the lower edge, which lies behind at rest
    for (int s = 0; s < 2; ++s)
    {
        for (int i = 0; i < 2 * 81; ++i)
        {
            const float down = static_cast<float>(i % 81 / 9) / 8.0f;
            dl::SkinnedVertex v{};
            v.position[0] = (s == 0 ? -1.0f : 1.0f) * (0.30f + 0.26f * static_cast<float>(i % 9) / 8.0f);
            v.position[1] = kHigh + (i < 81 ? 1.0f : -1.0f) * (0.04f - 0.03f * down);
            v.position[2] = 0.04f - (kDeep + 0.04f) * down;
            v.normal[1] = i < 81 ? 1.0f : -1.0f;
            v.joints[0] = static_cast<std::uint8_t>(s == 0 ? kLeftSleeve : kRightSleeve);
            v.weights[0] = 255;
            model.vertices.push_back(v);
        }
        dl::SkinSpring spring;
        spring.name = s == 0 ? "SleeveLeft" : "SleeveRight";
        dl::SkinSpringJoint joint;
        joint.joint = s == 0 ? kLeftSleeve : kRightSleeve;
        joint.tail[2] = -kDeep;
        spring.joints.push_back(joint);
        model.springs.push_back(spring);
    }
    return model;
}

dl::SleeveMesh Mesh(const dl::SkinModel& model)
{
    dl::SleeveMesh mesh;
    std::string error;
    CHECK(dl::BuildSleeves(model, mesh, error));
    CHECK(error.empty());
    return mesh;
}

/// `turn` on the joints from `from` to `to`, and on the sleeve of that side.
void Put(Skin& skin, int from, int to, const dl::Affine& turn)
{
    for (int j = from; j <= to; ++j)
    {
        skin[static_cast<std::size_t>(j)] = turn;
    }
    skin[static_cast<std::size_t>(to == kLeftHand ? kLeftSleeve : kRightSleeve)] = turn;
}

/// The figure with its upper arms by its sides a little and the forearms laid across before it, `ahead` metres from its middle.
Skin Folded(float ahead)
{
    Skin skin(kJoints);
    for (int s = 0; s < 2; ++s)
    {
        const float side = s == 0 ? -1.0f : 1.0f;
        // the upper arm swung ahead about y, the elbow bent on until the forearm runs across
        const float swing = std::asin(std::min(ahead / 0.21f, 1.0f));
        const dl::Affine upper = dl::Compose(About(1, -side * swing, {side * 0.12f, kHigh, 0.0f}), At(0.0f, -0.25f, 0.0f));
        const dl::Affine lower = dl::Compose(About(1, -side * (kPi - swing), {side * 0.33f, kHigh, 0.0f}), upper);
        Put(skin, s == 0 ? kLeftUpper : kRightUpper, s == 0 ? kLeftHand : kRightHand, lower);
        skin[static_cast<std::size_t>(s == 0 ? kLeftUpper : kRightUpper)] = upper;
    }
    return skin;
}

float Apart(const dl::Sleeves& a, const dl::Sleeves& b)
{
    float most = 0.0f;
    for (std::size_t i = 0; i < a.Drawn().size(); ++i)
    {
        most = std::max(most, std::fabs(a.Drawn()[i] - b.Drawn()[i]));
    }
    return most;
}

/// Degrees between straight down and the way from the held row to the lower edge, in the middle of the sleeve.
float Leans(const dl::Sleeves& sleeves, int side)
{
    const auto& sheet = sleeves.Sheet(side);
    const V3& a = sheet[dl::SleeveMesh::kColumns / 2];
    const V3& b = sheet[dl::SleeveMesh::kColumns * (dl::SleeveMesh::kRows - 1) + dl::SleeveMesh::kColumns / 2];
    return std::atan2(std::hypot(b.x - a.x, b.z - a.z), a.y - b.y) * 180.0f / kPi;
}

void Run(dl::Sleeves& sleeves, const dl::SleeveMesh& mesh, const dl::SkinModel& model, Skin skin, float seconds, float dt = kDt)
{
    sleeves.MakeRoom(mesh, model, skin, {}, 0);
    for (int f = 0; f < static_cast<int>(seconds / dt + 0.5f); ++f)
    {
        sleeves.Update(mesh, model, skin, dl::Affine{}, kCalm, dt);
    }
}

void TestBuild()
{
    dl::SkinModel model = Figure();
    const dl::SleeveMesh mesh = Mesh(model);
    CHECK(mesh.vertexCount == 4 * 81);
    CHECK(mesh.firstVertex + mesh.vertexCount == model.vertices.size());
    CHECK(mesh.trunk.size() == 24 * 24);
    CHECK(std::fabs(mesh.sides[0].deep[4] - kDeep) < 1.0e-4f && std::fabs(mesh.sides[1].deep[4] - kDeep) < 1.0e-4f);
    CHECK(std::fabs(mesh.sides[0].down.z + 1.0f) < 1.0e-4f);
    CHECK(!mesh.forearms[0].empty() && !mesh.forearms[1].empty());
    model.springs.erase(model.springs.begin());
    dl::SleeveMesh none;
    std::string error;
    CHECK(!dl::BuildSleeves(model, none, error));
    CHECK(error.empty() && none.vertexCount == 0);
}

void TestHangs()
{
    const dl::SkinModel model = Figure();
    const dl::SleeveMesh mesh = Mesh(model);
    dl::Sleeves sleeves;
    Run(sleeves, mesh, model, Skin(kJoints), 3.0f);
    for (int side = 0; side < 2; ++side)
    {
        CHECK(Leans(sleeves, side) < 5.0f);
        const auto& sheet = sleeves.Sheet(side);
        for (int c = 0; c < dl::SleeveMesh::kColumns; ++c)
        {
            const float fall = sheet[static_cast<std::size_t>(c)].y - sheet[static_cast<std::size_t>(dl::SleeveMesh::kColumns * (dl::SleeveMesh::kRows - 1) + c)].y;
            CHECK(fall > 0.95f * kDeep && fall < 1.03f * kDeep);
        }
    }
    const dl::Sleeves before = sleeves;
    Run(sleeves, mesh, model, Skin(kJoints), 0.5f);
    CHECK(Apart(before, sleeves) < 0.002f);
}

void TestTwist()
{
    const dl::SkinModel model = Figure();
    const dl::SleeveMesh mesh = Mesh(model);
    Skin twisted(kJoints);
    const dl::Affine turn = About(0, 1.4f, {0.0f, kHigh, 0.0f});
    for (const int j : {kLeftLower, kLeftHand, kLeftSleeve, kRightLower, kRightHand, kRightSleeve})
    {
        twisted[static_cast<std::size_t>(j)] = turn;
    }
    dl::Sleeves sleeves;
    Run(sleeves, mesh, model, twisted, 3.0f);
    CHECK(Leans(sleeves, 0) < 15.0f && Leans(sleeves, 1) < 15.0f);
}

/// How deep the hands of `skin` are in the trunk, metres.
float Deep(const dl::SkinModel& model, const dl::SleeveMesh& mesh, const Skin& skin, int side)
{
    float most = -1.0f;
    for (const std::uint32_t i : mesh.forearms[static_cast<std::size_t>(side)])
    {
        float p[3];
        dl::SkinPoint(model.vertices[i], skin, p);
        most = p[1] > 0.7f && p[1] < 1.2f ? std::max(most, kTrunk - std::hypot(p[0], p[2])) : most;
    }
    return most;
}

void TestHands()
{
    const dl::SkinModel model = Figure();
    const dl::SleeveMesh mesh = Mesh(model);
    for (const float ahead : {0.05f, 0.09f, 0.12f})
    {
        Skin skin = Folded(ahead);
        CHECK(Deep(model, mesh, skin, 0) > 0.01f);
        dl::Sleeves sleeves;
        sleeves.MakeRoom(mesh, model, skin, {}, 0);
        for (int side = 0; side < 2; ++side)
        {
            CHECK(Deep(model, mesh, skin, side) < 0.0f);
            CHECK(ahead < 0.1f || Deep(model, mesh, skin, side) > -0.02f);
        }
    }
    const Skin clear(kJoints);
    Skin skin = clear;
    dl::Sleeves sleeves;
    sleeves.MakeRoom(mesh, model, skin, {}, 0);
    bool same = true;
    for (std::size_t j = 0; j < skin.size(); ++j)
    {
        same = same && std::equal(&clear[j].m[0][0], &clear[j].m[0][0] + 12, &skin[j].m[0][0]);
    }
    CHECK(same);
}

void TestDrawn()
{
    const dl::SkinModel model = Figure();
    const dl::SleeveMesh mesh = Mesh(model);
    for (const float ahead : {0.06f, 0.12f, 0.16f, 0.20f})
    {
        dl::Sleeves sleeves;
        Run(sleeves, mesh, model, Folded(ahead), 1.0f);
        float most = 0.0f;
        for (std::size_t i = 0; i < mesh.binds.size(); ++i)
        {
            const float* p = &sleeves.Drawn()[8 * i];
            most = p[1] > 0.7f && p[1] < 1.2f ? std::max(most, kTrunk * std::cos(kPi / 24.0f) - std::hypot(p[0], p[2])) : most;
        }
        CHECK(most < 0.001f);
    }
}

void TestSweep()
{
    const dl::SkinModel model = Figure();
    const dl::SleeveMesh mesh = Mesh(model);
    std::vector<dl::Sleeves> ends;
    for (const float rate : {30.0f, 60.0f, 144.0f})
    {
        dl::Sleeves sleeves;
        const int frames = static_cast<int>(3.0f * rate);
        float lag = 0.0f;
        for (int f = 0; f <= frames; ++f)
        {
            const float t = std::min(static_cast<float>(f) / rate / 0.5f, 1.0f); // half a second from the side to ahead
            Skin skin(kJoints);
            Put(skin, kLeftUpper, kLeftHand, About(1, 1.2f * t * t * (3.0f - 2.0f * t), {-0.12f, kHigh, 0.0f}));
            sleeves.MakeRoom(mesh, model, skin, {}, 0);
            sleeves.Update(mesh, model, skin, dl::Affine{}, kCalm, 1.0f / rate);
            lag = std::max(lag, Leans(sleeves, 0));
        }
        CHECK(lag > 15.0f && lag < 80.0f);
        ends.push_back(sleeves);
    }
    CHECK(Apart(ends[0], ends[1]) < 0.02f);
    CHECK(Apart(ends[2], ends[1]) < 0.02f);
}

void TestResets()
{
    const dl::SkinModel model = Figure();
    const dl::SleeveMesh mesh = Mesh(model);
    Skin rest(kJoints);
    dl::Sleeves fresh;
    fresh.MakeRoom(mesh, model, rest, {}, 0);
    fresh.Update(mesh, model, rest, dl::Affine{}, kCalm, kDt);
    dl::Sleeves sleeves;
    Run(sleeves, mesh, model, Folded(0.16f), 0.5f);
    sleeves.MakeRoom(mesh, model, rest, {}, 0);
    sleeves.Update(mesh, model, rest, At(5.0f, 0.0f, 0.0f), kCalm, kDt); // across the island in a frame
    CHECK(Apart(sleeves, fresh) < 1.0e-5f);
    // over several calls they come to hang as they do at once, and nothing is shown before
    dl::Sleeves slow;
    int calls = 0;
    while (!slow.Settled() && calls < 100)
    {
        CHECK(slow.Drawn().empty());
        slow.MakeRoom(mesh, model, rest, {}, 0);
        slow.Update(mesh, model, rest, dl::Affine{}, kCalm, kDt, true);
        ++calls;
    }
    CHECK(calls > 4 && calls < 20 && fresh.Settled() && Apart(slow, fresh) < 1.0e-6f);
    slow.Reset();
    CHECK(!slow.Settled());
    const float none = std::numeric_limits<float>::quiet_NaN();
    CHECK(fresh.Reach(none, 0.0f) == 0.0f && fresh.Reach(1.0f, none) == 0.0f); // asked of a broken pose: nothing is read beside the table
    Skin broken = rest;
    broken[kLeftLower].m[3][0] = broken[kHips].m[3][1] = std::numeric_limits<float>::quiet_NaN();
    sleeves.MakeRoom(mesh, model, broken, {}, 0);
    sleeves.Update(mesh, model, broken, dl::Affine{}, kCalm, kDt);
    sleeves.MakeRoom(mesh, model, rest, {}, 0);
    sleeves.Update(mesh, model, rest, dl::Affine{}, kCalm, std::numeric_limits<float>::quiet_NaN());
    sleeves.Update(mesh, model, rest, dl::Affine{}, kCalm, kDt);
    CHECK(Apart(sleeves, fresh) < 0.01f);
    CHECK(std::all_of(sleeves.Drawn().begin(), sleeves.Drawn().end(), [](float v) { return std::isfinite(v); }));
}

void TestStoppedTime()
{
    const dl::SkinModel model = Figure();
    const dl::SleeveMesh mesh = Mesh(model);
    for (const float step : {0.0f, 1.0e-12f, 1.0e-8f, 1.0e-5f, 1.0e-3f})
    {
        dl::Sleeves sleeves;
        const float times[] = {kDt, kDt, step, step, kDt, 0.0f, step, kDt, kDt};
        float at = 0.0f;
        for (const float dt : times)
        {
            at += 0.02f; // the arm goes on, whatever the time does
            Skin skin = Folded(at);
            sleeves.MakeRoom(mesh, model, skin, {}, 0);
            sleeves.Update(mesh, model, skin, At(0.3f * at, 0.0f, at), kCalm, dt);
            CHECK(dl::FitToDraw(sleeves.Drawn().data(), sleeves.Drawn().size()));
        }
    }
}

void TestHair()
{
    dl::SkinModel model = Figure();
    const float high[2] = {1.42f, 1.05f}; // a lock of two joints before the chest; the lower one ends where the sleeves of folded arms hang
    dl::SkinSpring hair;
    hair.name = "Hair";
    for (int k = 0; k < 2; ++k)
    {
        dl::SkinJoint joint;
        joint.name = k == 0 ? "lock" : "tip";
        joint.parent = k == 0 ? kHips : kJoints;
        joint.inverseBind = At(0.05f, -high[k], -0.14f);
        model.joints.push_back(joint);
        dl::SkinSpringJoint one;
        one.joint = kJoints + k;
        one.tail[1] = -0.1f;
        one.hitRadius = 0.02f;
        hair.joints.push_back(one);
    }
    model.springs.push_back(hair);
    const dl::SleeveMesh mesh = Mesh(model);
    CHECK(mesh.locks.size() == 1 && mesh.locks[0].joints == std::vector<std::size_t>{kJoints + 1}); // the upper one ends over the arms

    Skin skin(kJoints + 2);
    dl::Sleeves sleeves;
    Run(sleeves, mesh, model, skin, 0.1f);
    sleeves.LayHair(mesh, model, skin, kDt);
    const dl::Affine still;
    CHECK(std::equal(&skin[kJoints + 1].m[0][0], &skin[kJoints + 1].m[0][0] + 12, &still.m[0][0]));

    Skin folded = Folded(0.16f);
    folded.resize(kJoints + 2);
    const V3 tip{-0.05f, 0.95f, 0.14f};
    V3 end{};
    float leap = 0.0f;
    for (int f = 0; f < 60; ++f)
    {
        Skin now = folded;
        sleeves.MakeRoom(mesh, model, now, {}, 0);
        sleeves.Update(mesh, model, now, dl::Affine{}, kCalm, kDt);
        sleeves.LayHair(mesh, model, now, kDt);
        const V3 at = dl::Place(now[kJoints + 1], tip);
        leap = f == 0 ? 0.0f : std::max(leap, std::hypot(at.y - end.y, at.z - end.z));
        end = at;
        CHECK(std::equal(&now[kJoints].m[0][0], &now[kJoints].m[0][0] + 12, &still.m[0][0]));
    }
    float sheet = 0.0f;
    for (int s = 0; s < 2; ++s)
    {
        for (const V3& p : sleeves.Sheet(s))
        {
            sheet = std::hypot(p.x - end.x, p.y - end.y) < 0.04f ? std::max(sheet, p.z) : sheet;
        }
    }
    CHECK(sheet > 0.14f);
    CHECK(end.z > sheet + 0.01f);
    CHECK(leap < 0.03f);
}

} // namespace

int main()
{
    TestBuild();
    TestHangs();
    TestTwist();
    TestHands();
    TestDrawn();
    TestSweep();
    TestResets();
    TestStoppedTime();
    TestHair();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
