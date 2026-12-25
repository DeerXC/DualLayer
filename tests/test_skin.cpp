// test_skin.cpp - tests of the skinned model's file and pose maths (src/render/SkinModel.h; no window, no GPU).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_skin.cpp src/render/SkinModel.cpp src/render/Material.cpp
//       src/core/Config.cpp -o test_skin
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only skin
// What is checked: Compose and RotationAxis follow DirectXMath (row vectors; x turns toward y round +z); the cooked
// test figure (data/test/figure.dls, tools/skin/figure.py) reads, its joints come parents first with their humanoid
// names, the weights of every vertex sum to exactly 255; the bind pose (no turns, or turns of zero) skins with the
// identity, so every vertex stays where it was modelled; a turned arm carries the vertices on it round its shoulder
// (their distance to it kept) and leaves a vertex of the hips alone; the sway leaves the root still; the face is the
// third material, on the head, and its sphere's centre moves with the head as one solid; what VRM 1.0 adds reads as
// the cooker wrote it (the MToon part of each material, unit tangents, the two expressions moving the nose tip, the
// tail's spring with its two colliders, the look-at); a file with a wrong mark, cut short, with counts that ask for
// more bytes than it has, with a joint before its parent, or with a move, spring, spring joint, collider or touched
// collider out of range or a spring that is no chain is refused and leaves the model as it was; the relaxed base pose
// turns an arm by the model's axes whatever the axes of its joints (the upper arm down by its angle, the forearm
// forward by its own) and JointPlace finds the joints where it put them. Returns 1 when a check fails.
#include "check.h"
#include "render/OutlineHull.h"
#include "render/ShadowShape.h"
#include "render/SkinModel.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iterator>

namespace
{

using dl::Affine;

constexpr char kFigure[] = "data/test/figure.dls";

bool Near(float a, float b, float tolerance = 1.0e-4f)
{
    return std::fabs(a - b) <= tolerance;
}

bool IsIdentity(const Affine& a, float tolerance = 1.0e-4f)
{
    const Affine id;
    for (int r = 0; r < 4; ++r)
    {
        for (int c = 0; c < 3; ++c)
        {
            if (!Near(a.m[r][c], id.m[r][c], tolerance))
            {
                return false;
            }
        }
    }
    return true;
}

void TestMaths()
{
    const float z[3] = {0, 0, 1};
    const Affine turn = dl::RotationAxis(z, 0.3f);
    // XMMatrixRotationZ: rows (cos, sin, 0), (-sin, cos, 0), (0, 0, 1)
    CHECK(Near(turn.m[0][0], std::cos(0.3f)) && Near(turn.m[0][1], std::sin(0.3f)) &&
          Near(turn.m[1][0], -std::sin(0.3f)));
    const float x[3] = {1, 0, 0};
    float moved[3];
    dl::TransformPoint(dl::RotationAxis(z, 1.5707963f), x, moved);
    CHECK(Near(moved[0], 0) && Near(moved[1], 1) && Near(moved[2], 0));
    // a turn then its opposite is nothing; a place is added after the turn
    const float axis[3] = {0.48f, 0.6f, 0.64f}; // a unit vector
    CHECK(IsIdentity(dl::Compose(dl::RotationAxis(axis, 0.8f), dl::RotationAxis(axis, -0.8f))));
    Affine move;
    move.m[3][0] = 2.0f;
    dl::TransformPoint(dl::Compose(dl::RotationAxis(z, 1.5707963f), move), x, moved);
    CHECK(Near(moved[0], 2) && Near(moved[1], 1));
}

void TestFigure()
{
    dl::SkinModel model;
    std::string error;
    const bool read = dl::ReadSkinModel(kFigure, model, error);
    CHECK(read);
    if (!read)
    {
        std::printf("  %s\n", error.c_str());
        return;
    }
    CHECK(model.joints.size() == 8 && model.joints[0].name == "hips" && model.joints[3].name == "leftUpperArm" &&
          model.joints[6].name == "tail1");
    for (std::size_t j = 0; j < model.joints.size(); ++j)
    {
        CHECK(model.joints[j].parent < static_cast<int>(j));
    }
    CHECK(model.materials.size() == 3 && model.parts.size() == 3);
    CHECK(model.materials[1].alphaMode == dl::AlphaMode::Cutout && model.materials[1].doubleSided);
    CHECK(model.materials[0].shading == dl::Shading::Character && model.materials[2].shading == dl::Shading::Face);
    CHECK(model.face.joint >= 0 && model.joints[static_cast<std::size_t>(model.face.joint)].name == "head");
    CHECK(model.materials[0].baseColorTexture == "data/test/figure_0.png");
    bool weightsOk = true;
    for (const dl::SkinnedVertex& v : model.vertices)
    {
        weightsOk = weightsOk && v.weights[0] + v.weights[1] + v.weights[2] + v.weights[3] == 255;
    }
    CHECK(weightsOk);
    bool tangentsOk = true;
    for (const dl::SkinnedVertex& v : model.vertices)
    {
        const float* t = v.tangent;
        tangentsOk = tangentsOk && Near(t[0] * t[0] + t[1] * t[1] + t[2] * t[2], 1.0f) &&
                     Near(t[0] * v.normal[0] + t[1] * v.normal[1] + t[2] * v.normal[2], 0.0f) &&
                     (t[3] == 1.0f || t[3] == -1.0f);
    }
    CHECK(tangentsOk);

    // what VRM 1.0 adds: the MToon of the cloth and the face (the flag is plain glTF), the expressions, the spring of
    // the tail with its colliders, the look-at (tools/skin/figure.py)
    CHECK(model.toons.size() == 3 && model.toons[0].mtoon && !model.toons[1].mtoon && model.toons[2].mtoon);
    CHECK(Near(model.toons[0].shadeColour[2], 0.93f) && Near(model.toons[0].shadingToony, 0.95f) &&
          model.toons[0].outlineWidthMode == 1 && model.toons[2].renderQueueOffset == -1 &&
          model.toons[2].shadeTexture == "data/test/figure_2.png" && Near(model.toons[1].shadingToony, 0.9f));
    CHECK(model.expressions.size() == 2 && model.expressions[0].name == "surprised" &&
          model.expressions[1].name == "nose" && model.expressions[1].binary &&
          model.expressions[1].overrideBlink == dl::ExpressionOverride::Block &&
          model.expressions[0].overrideBlink == dl::ExpressionOverride::None);
    bool nose = model.expressions.size() == 2 && model.expressions[0].moves.size() == 4;
    for (const dl::SkinMove& move : nose ? model.expressions[0].moves : std::vector<dl::SkinMove>{})
    {
        nose = nose && Near(move.delta[2], 0.02f) && model.vertices[move.vertex].position[2] > 0.15f;
    }
    CHECK(nose);
    CHECK(model.springs.size() == 1 && model.springs[0].centre == 0 && model.springs[0].joints.size() == 2 &&
          model.springs[0].joints[0].joint == 6 && model.springs[0].joints[1].joint == 7 &&
          Near(model.springs[0].joints[0].tail[1], 0.2f) && Near(model.springs[0].joints[0].gravityDir[0], -0.6f) &&
          model.springs[0].colliders == std::vector<int>({0, 1}));
    CHECK(model.colliders.size() == 2 && !model.colliders[0].capsule && model.colliders[0].joint == 5 &&
          Near(model.colliders[0].radius, 0.15f) && model.colliders[1].capsule && model.colliders[1].joint == 2 &&
          Near(model.colliders[1].offset[0], -0.01f) && Near(model.colliders[1].tail[1], 0.4f));
    CHECK(model.lookAt.type == dl::LookAtType::Bone && Near(model.lookAt.offset[0], -0.01f) &&
          Near(model.lookAt.horizontalOuter.outputScale, 12.0f) && Near(model.lookAt.verticalUp.inputMax, 60.0f));

    // the bind pose: no turns, or turns of nothing, skin with the identity and leave every vertex in place
    const std::vector<Affine> rest = dl::SkinMatrices(model, {});
    const std::vector<Affine> still = dl::SkinMatrices(model, std::vector<Affine>(model.joints.size()));
    bool identity = true;
    for (std::size_t j = 0; j < rest.size(); ++j)
    {
        identity = identity && IsIdentity(rest[j]) && IsIdentity(still[j]);
    }
    CHECK(identity);
    bool inPlace = true;
    for (const dl::SkinnedVertex& v : model.vertices)
    {
        float p[3];
        dl::SkinPoint(v, rest, p);
        inPlace = inPlace && Near(p[0], v.position[0]) && Near(p[1], v.position[1]) && Near(p[2], v.position[2]);
    }
    CHECK(inPlace);

    // the left arm turned a quarter round its own z: a vertex only on it turns round the shoulder, a vertex only on
    // the hips does not move
    Affine shoulder = model.joints[0].localBind; // the arm's place in model space at rest: its chain of local binds
    for (int j : {1, 2, 3})
    {
        shoulder = dl::Compose(model.joints[static_cast<std::size_t>(j)].localBind, shoulder);
    }
    const float* centre = shoulder.m[3];
    std::vector<Affine> turns(model.joints.size());
    const float z[3] = {0, 0, 1};
    turns[3] = dl::RotationAxis(z, 1.5707963f);
    const std::vector<Affine> posed = dl::SkinMatrices(model, turns);
    int armVertices = 0;
    bool armOk = true;
    bool hipsOk = true;
    for (const dl::SkinnedVertex& v : model.vertices)
    {
        float p[3];
        dl::SkinPoint(v, posed, p);
        if (v.weights[0] == 255 && v.joints[0] == 3)
        {
            const float before =
                std::hypot(v.position[0] - centre[0], v.position[1] - centre[1], v.position[2] - centre[2]);
            const float after = std::hypot(p[0] - centre[0], p[1] - centre[1], p[2] - centre[2]);
            const bool moved = !Near(p[0], v.position[0], 0.01f) || !Near(p[1], v.position[1], 0.01f);
            armOk = armOk && Near(before, after) && (moved || before < 0.06f);
            ++armVertices;
        }
        if (v.weights[0] == 255 && v.joints[0] == 0)
        {
            hipsOk = hipsOk && Near(p[0], v.position[0]) && Near(p[1], v.position[1]) && Near(p[2], v.position[2]);
        }
    }
    CHECK(armVertices > 20 && armOk && hipsOk);

    // the sway: the root keeps still, and a sway of nothing is the bind pose
    const std::vector<Affine> sway = dl::SwayPose(model, 0.7f, 0.3f);
    CHECK(sway.size() == model.joints.size() && IsIdentity(sway[0]) && !IsIdentity(sway[1]));
    const std::vector<Affine> calm = dl::SkinMatrices(model, dl::SwayPose(model, 0.7f, 0.0f));
    CHECK(IsIdentity(calm[5]));

    // the centre of the face's sphere moves with the head: at rest it is where the cooker put it, and in a sway every
    // vertex of the face keeps its distance from it (the head moves them all as one solid)
    float atRest[3];
    CHECK(dl::FaceCentre(model.face, rest, atRest) && Near(atRest[0], model.face.centre[0]) &&
          Near(atRest[1], model.face.centre[1]) && Near(atRest[2], model.face.centre[2]));
    const std::vector<Affine> swayed = dl::SkinMatrices(model, sway);
    float moved[3];
    CHECK(dl::FaceCentre(model.face, swayed, moved) && !Near(moved[0], atRest[0]));
    const dl::SkinPart& face = model.parts[2];
    bool rigid = true;
    for (std::uint32_t i = face.firstIndex; i < face.firstIndex + face.indexCount; ++i)
    {
        const dl::SkinnedVertex& v = model.vertices[model.indices[i]];
        float before[3];
        float after[3];
        dl::SkinPoint(v, rest, before);
        dl::SkinPoint(v, swayed, after);
        float d0 = 0.0f;
        float d1 = 0.0f;
        for (int c = 0; c < 3; ++c)
        {
            d0 += (before[c] - atRest[c]) * (before[c] - atRest[c]);
            d1 += (after[c] - moved[c]) * (after[c] - moved[c]);
        }
        rigid = rigid && Near(std::sqrt(d0), std::sqrt(d1));
    }
    CHECK(face.indexCount > 0 && rigid);
    const dl::SkinFace none;
    CHECK(!dl::FaceCentre(none, rest, moved)); // no face: false
}

// `bytes` with the little-endian u32 at `at` set to `value`.
std::vector<std::uint8_t> WithU32(std::vector<std::uint8_t> bytes, std::size_t at, std::uint32_t value)
{
    for (int k = 0; k < 4; ++k)
    {
        bytes[at + static_cast<std::size_t>(k)] = static_cast<std::uint8_t>(value >> (8 * k));
    }
    return bytes;
}

// A sentinel model: one joint named "kept", nothing else; no file of the tests reads into that.
dl::SkinModel Sentinel()
{
    dl::SkinModel model;
    model.joints.resize(1);
    model.joints[0].name = "kept";
    return model;
}

// Whether `model` is still the sentinel.
bool IsSentinel(const dl::SkinModel& model)
{
    return model.joints.size() == 1 && model.joints[0].name == "kept" && model.vertices.empty() &&
           model.materials.empty() && model.expressions.empty() && model.springs.empty();
}

// A refused file: ParseSkinModel says no, gives a reason, and leaves the model it was handed as it was.
bool Refused(const std::vector<std::uint8_t>& bytes)
{
    dl::SkinModel model = Sentinel();
    std::string error;
    const bool parsed = dl::ParseSkinModel(bytes, model, error);
    return !parsed && !error.empty() && IsSentinel(model);
}

void TestRefused()
{
    std::ifstream file(kFigure, std::ios::binary);
    const std::vector<std::uint8_t> good((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
    dl::SkinModel model;
    std::string error;
    CHECK(dl::ParseSkinModel(good, model, error));

    std::vector<std::uint8_t> bad = good;
    bad[0] = 'X'; // the mark
    CHECK(Refused(bad));
    bad = good;
    bad.pop_back(); // cut short
    CHECK(Refused(bad));
    bad = good;
    bad[24] = 0xFF; // the index count: far more bytes than the file has
    CHECK(Refused(bad));
    CHECK(Refused(WithU32(good, 68, 100000))); // a cage that starts past the vertices
    // the first joint's parent (after the 84 bytes of the header and the 48 of the look-at): a joint after it
    CHECK(Refused(WithU32(good, 132, 3)));
    // the face on a joint the figure does not have (it has eight)
    CHECK(Refused(WithU32(good, 28, 8)));
    // the sections at the end, counted back from it (tools/skin/figure.py: 2 expressions of 4 moves each, a spring of
    // 2 joints touching 2 colliders): the touched colliders are the last 8 bytes, the 2 colliders of 36 bytes before
    // them, the 2 spring joints of 44 before those, the spring of 52, the 8 moves of 16, the 2 expressions of 56
    const std::size_t end = good.size();
    const std::size_t colliders = end - 8 - 2 * 36;
    const std::size_t springJoints = colliders - 2 * 44;
    const std::size_t spring = springJoints - 52;
    const std::size_t moves = spring - 8 * 16;
    const std::size_t expressions = moves - 2 * 56;
    CHECK(dl::ParseSkinModel(WithU32(good, end - 8, 1), model, error)); // the capsule twice: fine
    CHECK(Refused(WithU32(good, end - 4, 2)));                          // a collider it does not have
    CHECK(Refused(WithU32(good, colliders + 36 + 4, 2)));               // a shape of 2
    CHECK(Refused(WithU32(good, springJoints, 99)));                    // a spring on joint 99
    CHECK(Refused(WithU32(good, springJoints + 44, 0)));                // tail2 -> hips: no chain
    CHECK(Refused(WithU32(good, spring + 32, 50)));                     // the centre on joint 50
    CHECK(Refused(WithU32(good, moves, 100000)));                       // a move past the vertices
    CHECK(Refused(WithU32(good, expressions + 36, 100)));               // moves past the file's
    model = Sentinel();
    CHECK(!dl::ReadSkinModel("data/test/no_such_file.dls", model, error) && IsSentinel(model));
}

// A rigid joint at rest: turned `radians` round `axis`, at `place` (model space).
Affine Rigid(const float axis[3], float radians, float x, float y, float z)
{
    Affine a = dl::RotationAxis(axis, radians);
    a.m[3][0] = x;
    a.m[3][1] = y;
    a.m[3][2] = z;
    return a;
}

// The inverse of a rigid affine: the turn transposed, the place turned back and negated.
Affine InverseRigid(const Affine& a)
{
    Affine out;
    for (int r = 0; r < 3; ++r)
    {
        for (int c = 0; c < 3; ++c)
        {
            out.m[r][c] = a.m[c][r];
        }
    }
    for (int c = 0; c < 3; ++c)
    {
        out.m[3][c] = -(a.m[3][0] * out.m[0][c] + a.m[3][1] * out.m[1][c] + a.m[3][2] * out.m[2][c]);
    }
    return out;
}

void TestRelaxedPose()
{
    // hips, a left arm along -x as in a T-pose, and joint axes that are not the model's (the hips lean, the upper arm
    // is rolled), as VRoid's are: the pose must still turn the arm round the model's axes
    const float x[3] = {1, 0, 0};
    const float y[3] = {0, 1, 0};
    const char* names[4] = {"hips", "leftUpperArm", "leftLowerArm", "leftHand"};
    const Affine global[4] = {Rigid(x, 0.13f, 0.0f, 1.0f, 0.0f), Rigid(y, 0.7f, -0.10f, 1.4f, 0.0f),
                              Rigid(x, -0.4f, -0.35f, 1.4f, 0.0f), Rigid(x, 0.0f, -0.60f, 1.4f, 0.0f)};
    dl::SkinModel model;
    for (int j = 0; j < 4; ++j)
    {
        dl::SkinJoint joint;
        joint.parent = j - 1;
        joint.name = names[j];
        joint.localBind = j == 0 ? global[0] : dl::Compose(global[j], InverseRigid(global[j - 1]));
        joint.inverseBind = InverseRigid(global[j]);
        model.joints.push_back(joint);
    }
    CHECK(dl::FindJoint(model, "leftLowerArm") == 2 && dl::FindJoint(model, "tail") == -1);
    // a part is found by a joint that moves one of its vertices, a weight of 0 moves nothing
    dl::SkinModel worn;
    worn.vertices.resize(6);
    for (std::size_t i = 0; i < 6; ++i)
    {
        worn.vertices[i] = {};
        worn.vertices[i].weights[0] = 255;
        worn.vertices[i].joints[1] = 9;
        worn.indices.push_back(static_cast<std::uint32_t>(i));
    }
    worn.vertices[4].joints[0] = 3;
    worn.parts = {{0, 0, 3}, {1, 3, 3}};
    CHECK(dl::FindPart(worn, 0) == 0 && dl::FindPart(worn, 3) == 1 && dl::FindPart(worn, 9) == -1 && dl::FindPart(worn, -1) == -1);
    const float down = 70.0f * 3.14159265f / 180.0f;
    const float bend = 0.3f;
    const std::vector<Affine> skin = dl::SkinMatrices(model, dl::RelaxedPose(model, down, bend));
    float shoulder[3];
    float elbow[3];
    float wrist[3];
    CHECK(dl::JointPlace(model, skin, 1, shoulder) && dl::JointPlace(model, skin, 2, elbow) &&
          dl::JointPlace(model, skin, 3, wrist));
    // the shoulder stays; the elbow is 0.25 m from it, 70 degrees below the level, still in the plane of the T-pose
    CHECK(Near(shoulder[0], -0.10f) && Near(shoulder[1], 1.4f) && Near(shoulder[2], 0.0f));
    CHECK(Near(elbow[0], -0.10f - 0.25f * std::cos(down)) && Near(elbow[1], 1.4f - 0.25f * std::sin(down)) &&
          Near(elbow[2], 0.0f));
    // the forearm (0.25 m) leaves the line of the upper arm by the bend, toward the front (+z)
    const float d[3] = {-std::cos(down), -std::sin(down), 0.0f};
    for (int k = 0; k < 3; ++k)
    {
        const float expected = elbow[k] + 0.25f * (d[k] * std::cos(bend) + (k == 2 ? std::sin(bend) : 0.0f));
        CHECK(Near(wrist[k], expected));
    }
    // the hips are not turned, and a joint out of range has no place
    CHECK(IsIdentity(skin[0]));
    CHECK(!dl::JointPlace(model, skin, 4, wrist));
}
} // namespace

// A flat lock: a front and a back that share the places of their rim and nothing else. Every place goes one way, the rim outward,
// and what is not at the rim keeps its normal.
void TestOutlineHull()
{
    dl::SkinModel lock;
    lock.materials.resize(1);
    for (const float side : {1.0f, -1.0f})
    {
        const std::uint32_t first = static_cast<std::uint32_t>(lock.vertices.size());
        const float places[5][2] = {{0.0f, 0.0f}, {-0.01f, -0.01f}, {0.01f, -0.01f}, {0.01f, 0.01f}, {-0.01f, 0.01f}};
        for (std::size_t p = 0; p < 5; ++p)
        {
            dl::SkinnedVertex v{};
            v.position[0] = places[p][0];
            v.position[1] = places[p][1];
            v.position[2] = p == 0 ? 0.002f * side : 0.0f; // the middle stands off, the rim is shared
            v.normal[2] = side;
            lock.vertices.push_back(v);
        }
        for (std::uint32_t k = 0; k < 4; ++k)
        {
            lock.indices.insert(lock.indices.end(), {first, first + 1 + k, first + 1 + (k + 1) % 4});
        }
    }
    lock.parts.push_back({0, 0, static_cast<std::uint32_t>(lock.indices.size())});
    const std::vector<dl::HullWay> ways = dl::OutlineWays(lock);
    CHECK(ways.size() == 10);
    CHECK(std::fabs(ways[0][2] - 1.0f) < 1.0e-4f && std::fabs(ways[5][2] + 1.0f) < 1.0e-4f);
    for (std::size_t p = 1; p < 5; ++p)
    {
        const float* at = lock.vertices[p].position;
        CHECK(ways[p] == ways[p + 5]);
        CHECK(ways[p][0] * at[0] > 0.0f && ways[p][1] * at[1] > 0.0f && std::fabs(ways[p][2]) < 1.0e-4f);
    }
    lock.parts.clear();
    CHECK(dl::OutlineWays(lock)[1][2] == 1.0f); // no triangle names it
}

/// The shadow's triangles: a flat grid of 1 cm squares becomes one of about a cube's side that covers the same place; a cut-out part keeps apart
/// what lies apart on the texture; the figure's parts keep their order and their own vertices.
void TestBarePath()
{
    CHECK(dl::BarePath("build/skin/player_3.png") == "build/skin/player_3_bare.png");
    CHECK(dl::BarePath("").empty()); // a material without a picture
}

void TestShadowShape()
{
    constexpr std::uint32_t kSide = 41; // vertices along a side: 40 cm
    dl::SkinModel sheet;
    sheet.materials.resize(1);
    for (std::uint32_t y = 0; y < kSide; ++y)
    {
        for (std::uint32_t x = 0; x < kSide; ++x)
        {
            dl::SkinnedVertex v{};
            v.position[0] = 0.01f * static_cast<float>(x) + 0.001f;
            v.position[1] = 0.01f * static_cast<float>(y) + 0.001f;
            v.uv[0] = x % 2 == 0 ? 0.1f : 0.9f; // neighbours far apart on the texture
            sheet.vertices.push_back(v);
            if (x + 1 < kSide && y + 1 < kSide)
            {
                const std::uint32_t a = y * kSide + x;
                sheet.indices.insert(sheet.indices.end(), {a, a + 1, a + kSide, a + 1, a + kSide + 1, a + kSide});
            }
        }
    }
    sheet.parts.push_back({0, 0, static_cast<std::uint32_t>(sheet.indices.size())});
    const dl::ShadowShape coarse = dl::MakeShadowShape(sheet);
    CHECK(coarse.parts.size() == 1 && coarse.indices.size() * 4 < sheet.indices.size());
    float area = 0.0f;
    for (std::size_t i = 0; i + 2 < coarse.indices.size(); i += 3)
    {
        const float* a = sheet.vertices[coarse.indices[i]].position;
        const float* b = sheet.vertices[coarse.indices[i + 1]].position;
        const float* c = sheet.vertices[coarse.indices[i + 2]].position;
        area += 0.5f * ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]));
    }
    CHECK(area > 0.9f * 0.16f && area < 1.01f * 0.16f);
    sheet.materials[0].alphaMode = dl::AlphaMode::Cutout;
    CHECK(dl::MakeShadowShape(sheet).indices.size() > coarse.indices.size());

    dl::SkinModel figure;
    std::string error;
    CHECK(dl::ReadSkinModel(kFigure, figure, error));
    const dl::ShadowShape shadow = dl::MakeShadowShape(figure);
    CHECK(shadow.parts.size() == figure.parts.size() && shadow.indices.size() <= figure.indices.size());
    for (std::size_t p = 0; p < shadow.parts.size(); ++p)
    {
        const auto own = figure.indices.begin() + figure.parts[p].firstIndex;
        const auto end = own + figure.parts[p].indexCount;
        bool all = shadow.parts[p].material == figure.parts[p].material;
        for (std::uint32_t i = 0; i < shadow.parts[p].indexCount; ++i)
        {
            all = all && std::find(own, end, shadow.indices[shadow.parts[p].firstIndex + i]) != end;
        }
        CHECK(all);
    }
}

int main()
{
    TestMaths();
    TestFigure();
    TestRefused();
    TestRelaxedPose();
    TestShadowShape();
    TestBarePath();
    TestOutlineHull();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
