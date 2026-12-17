// test_prop.cpp - tests of a prop held by a joint (render/CharacterProps.h; no window, no GPU), on an arm built in
// code: a root, an upper arm 1 m up, a hand 0.5 m along +X from it.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_prop.cpp src/render/SkinModel.cpp src/render/Material.cpp
//       src/core/Config.cpp -o test_prop
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only prop
// What is checked:
//   1. the box: 24 vertices and 36 indices, every face's normal outward and its triangles clockwise seen from outside
//      (front faces, docs/CONVENTIONS.md), its tangents along the faces, its size
//   2. attached: the model's own vertices, indices and parts kept; the prop's vertices held by the joint alone, its
//      indices moved past the model's vertices, a part, a material and a toon of its own
//   3. at rest the prop sits where the offset puts it from the joint; a turned offset turns its normals; a mesh bound
//      in a pose other than the rest still has the prop there at rest
//   4. posed: with the upper arm and the hand turned, every vertex of the prop where the two turns take the box's own,
//      its normals too, for a mesh bound at rest and one bound in a turned pose
//   5. no such joint, or an index outside the prop: refused, the model unchanged
// Returns 1 when a check fails.

#include "check.h"
#include "render/CharacterProps.h"
#include "render/SkinModel.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

namespace
{

bool Near(float a, float b, float tolerance = 1.0e-4f)
{
    return std::fabs(a - b) <= tolerance;
}

dl::Affine At(float x, float y, float z)
{
    dl::Affine a;
    a.m[3][0] = x;
    a.m[3][1] = y;
    a.m[3][2] = z;
    return a;
}

/// A root, "upperArm" at (0, 1, 0) and "rightHand" at (0.5, 1, 0), with one triangle of the model's own held by the
/// root. The mesh is bound with the joints turned by `bindTurns` (none: bound at rest), as a glTF file may be.
dl::SkinModel Arm(const std::vector<dl::Affine>& bindTurns = {})
{
    dl::SkinModel model;
    model.joints.resize(3);
    model.joints[0].name = "root";
    model.joints[1].name = "upperArm";
    model.joints[1].parent = 0;
    model.joints[1].localBind = At(0.0f, 1.0f, 0.0f);
    model.joints[2].name = "rightHand";
    model.joints[2].parent = 1;
    model.joints[2].localBind = At(0.5f, 0.0f, 0.0f);
    const std::vector<dl::Affine> bound = dl::PoseGlobals(model, bindTurns);
    for (std::size_t j = 0; j < bound.size(); ++j)
    {
        model.joints[j].inverseBind = dl::Inverse(bound[j]);
    }
    model.vertices.resize(3);
    for (dl::SkinnedVertex& v : model.vertices)
    {
        v.weights[0] = 255;
    }
    model.vertices[1].position[0] = 1.0f;
    model.vertices[2].position[1] = 1.0f;
    model.indices = {0, 1, 2};
    model.parts.push_back(dl::SkinPart{0, 0, 3});
    model.materials.resize(1);
    model.toons.resize(1);
    return model;
}

dl::PropMesh Box()
{
    const float size[3] = {0.1f, 0.2f, 0.3f};
    const float colour[3] = {0.4f, 0.2f, 0.1f};
    return dl::PropBox(size, colour);
}

float Dot(const float a[3], const float b[3])
{
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

void Cross(const float a[3], const float b[3], float out[3])
{
    out[0] = a[1] * b[2] - a[2] * b[1];
    out[1] = a[2] * b[0] - a[0] * b[2];
    out[2] = a[0] * b[1] - a[1] * b[0];
}

/// A direction through the turning rows of `m` (w = 0).
void Turn(const dl::Affine& m, const float in[3], float out[3])
{
    for (int c = 0; c < 3; ++c)
    {
        out[c] = in[0] * m.m[0][c] + in[1] * m.m[1][c] + in[2] * m.m[2][c];
    }
}

void TestBox()
{
    const dl::PropMesh box = Box();
    CHECK(box.vertices.size() == 24 && box.indices.size() == 36);
    bool outward = true;
    bool clockwise = true;
    bool along = true;
    float extent[3] = {0, 0, 0};
    for (std::size_t t = 0; t < box.indices.size(); t += 3)
    {
        const dl::SkinnedVertex& p0 = box.vertices[box.indices[t]];
        const dl::SkinnedVertex& p1 = box.vertices[box.indices[t + 1]];
        const dl::SkinnedVertex& p2 = box.vertices[box.indices[t + 2]];
        // clockwise seen from outside, in left-handed axes: (p1 - p0) x (p2 - p0) points out, along the normal
        const float e1[3] = {p1.position[0] - p0.position[0], p1.position[1] - p0.position[1],
                             p1.position[2] - p0.position[2]};
        const float e2[3] = {p2.position[0] - p0.position[0], p2.position[1] - p0.position[1],
                             p2.position[2] - p0.position[2]};
        float face[3];
        Cross(e1, e2, face);
        clockwise = clockwise && Dot(face, p0.normal) > 0.0f;
        const float centre[3] = {(p0.position[0] + p2.position[0]) * 0.5f, (p0.position[1] + p2.position[1]) * 0.5f,
                                 (p0.position[2] + p2.position[2]) * 0.5f};
        outward = outward && Dot(centre, p0.normal) > 0.0f;
    }
    for (const dl::SkinnedVertex& v : box.vertices)
    {
        along = along && Near(Dot(v.normal, v.tangent), 0.0f) && Near(Dot(v.tangent, v.tangent), 1.0f);
        for (int k = 0; k < 3; ++k)
        {
            extent[k] = std::max(extent[k], std::fabs(v.position[k]));
        }
    }
    CHECK(outward && clockwise && along);
    CHECK(Near(extent[0], 0.05f) && Near(extent[1], 0.1f) && Near(extent[2], 0.15f));
    CHECK(box.toon.mtoon && box.material.shading == dl::Shading::Character &&
          Near(box.material.baseColorFactor[0], 0.4f));
}

void TestAttach()
{
    dl::SkinModel model = Arm();
    const dl::PropMesh box = Box();
    std::string error;
    CHECK(dl::AttachProp(model, "rightHand", box, At(0.0f, -0.1f, 0.0f), error));
    CHECK(model.vertices.size() == 27 && model.indices.size() == 39 && model.parts.size() == 2);
    CHECK(model.materials.size() == 2 && model.toons.size() == 2 && model.toons[1].mtoon);
    CHECK(model.indices[0] == 0 && model.indices[2] == 2 && model.vertices[1].position[0] == 1.0f);
    CHECK(model.parts[1].material == 1 && model.parts[1].firstIndex == 3 && model.parts[1].indexCount == 36);
    bool held = true;
    bool past = true;
    for (std::size_t i = 3; i < model.vertices.size(); ++i)
    {
        const dl::SkinnedVertex& v = model.vertices[i];
        held = held && v.joints[0] == 2 && v.weights[0] == 255 && v.weights[1] == 0 && v.weights[2] == 0 &&
               v.weights[3] == 0;
    }
    for (std::size_t i = 3; i < model.indices.size(); ++i)
    {
        past = past && model.indices[i] >= 3 && model.indices[i] < model.vertices.size();
    }
    CHECK(held && past);
    // at rest: each vertex is the box's own moved 0.1 m under the hand at (0.5, 1, 0)
    bool placed = true;
    for (std::size_t i = 0; i < box.vertices.size(); ++i)
    {
        const float* p = model.vertices[3 + i].position;
        const float* q = box.vertices[i].position;
        placed = placed && Near(p[0], q[0] + 0.5f) && Near(p[1], q[1] + 0.9f) && Near(p[2], q[2]);
    }
    CHECK(placed);
    // an offset turned 90 degrees round +Y: every vertex of the box's +Z face (four) looks along +X
    dl::SkinModel turned = Arm();
    const float up[3] = {0.0f, 1.0f, 0.0f};
    CHECK(dl::AttachProp(turned, "rightHand", box, dl::RotationAxis(up, 1.5707963f), error));
    bool turnedRound = true;
    int onFace = 0;
    for (std::size_t i = 0; i < box.vertices.size(); ++i)
    {
        const float* n = turned.vertices[3 + i].normal;
        if (box.vertices[i].normal[2] == 1.0f)
        {
            turnedRound = turnedRound && Near(n[0], 1.0f) && Near(n[1], 0.0f) && Near(n[2], 0.0f);
            ++onFace;
        }
    }
    CHECK(turnedRound && onFace == 4);
}

// a mesh bound with the upper arm turned 0.7 rad round +Z and the hand 0.4 rad round +Y (glTF allows it; cook.py
// warns): at rest the skinning still puts every vertex of the prop 0.1 m under the hand at (0.5, 1, 0), and its
// normals face as the box's own
void TestBoundElsewhere()
{
    const float z[3] = {0.0f, 0.0f, 1.0f};
    const float up[3] = {0.0f, 1.0f, 0.0f};
    std::vector<dl::Affine> bindTurns(3);
    bindTurns[1] = dl::RotationAxis(z, 0.7f);
    bindTurns[2] = dl::RotationAxis(up, 0.4f);
    dl::SkinModel model = Arm(bindTurns);
    const dl::PropMesh box = Box();
    std::string error;
    CHECK(dl::AttachProp(model, "rightHand", box, At(0.0f, -0.1f, 0.0f), error));
    const std::vector<dl::Affine> skin = dl::SkinMatrices(model, {});
    bool placed = true;
    bool normals = true;
    for (std::size_t i = 0; i < box.vertices.size(); ++i)
    {
        const dl::SkinnedVertex& v = model.vertices[3 + i];
        const float* q = box.vertices[i].position;
        const float* m = box.vertices[i].normal;
        float p[3];
        dl::TransformPoint(skin[v.joints[0]], v.position, p);
        placed = placed && Near(p[0], q[0] + 0.5f) && Near(p[1], q[1] + 0.9f) && Near(p[2], q[2]);
        float n[3];
        Turn(skin[v.joints[0]], v.normal, n);
        normals = normals && Near(n[0], m[0]) && Near(n[1], m[1]) && Near(n[2], m[2]);
    }
    CHECK(placed && normals);
}

// posed: the upper arm turned 90 degrees round +Z (+X goes to +Y) and the hand 90 degrees round +X (+Y goes to +Z;
// both joints' own axes are the model's at rest). A vertex q of the box is the point r = q + (0, -0.1, 0) of the hand;
// the hand's turn takes it to (r.x, -r.z, r.y), the hand's place 0.5 m along +X, the shoulder's turn (x, y) to (-y, x)
// and its place 1 m up: (q.z, 1.5 + q.x, q.y - 0.1). A normal n goes to (n.z, n.x, n.y). The same with the mesh bound
// at rest and in a turned pose
void TestPosed()
{
    const float x[3] = {1.0f, 0.0f, 0.0f};
    const float up[3] = {0.0f, 1.0f, 0.0f};
    const float z[3] = {0.0f, 0.0f, 1.0f};
    std::vector<dl::Affine> turnedBind(3);
    turnedBind[1] = dl::RotationAxis(z, 0.7f);
    turnedBind[2] = dl::RotationAxis(up, 0.4f);
    const std::vector<dl::Affine> binds[2] = {{}, turnedBind};
    const dl::PropMesh box = Box();
    for (const std::vector<dl::Affine>& bindTurns : binds)
    {
        dl::SkinModel model = Arm(bindTurns);
        std::string error;
        CHECK(dl::AttachProp(model, "rightHand", box, At(0.0f, -0.1f, 0.0f), error));
        std::vector<dl::Affine> turns(model.joints.size());
        turns[1] = dl::RotationAxis(z, 1.5707963f);
        turns[2] = dl::RotationAxis(x, 1.5707963f);
        const std::vector<dl::Affine> skin = dl::SkinMatrices(model, turns);
        bool follows = true;
        bool normals = true;
        for (std::size_t i = 0; i < box.vertices.size(); ++i)
        {
            const dl::SkinnedVertex& v = model.vertices[3 + i];
            const float* q = box.vertices[i].position;
            const float* m = box.vertices[i].normal;
            float p[3];
            dl::TransformPoint(skin[v.joints[0]], v.position, p);
            follows = follows && Near(p[0], q[2]) && Near(p[1], 1.5f + q[0]) && Near(p[2], q[1] - 0.1f);
            float n[3];
            Turn(skin[v.joints[0]], v.normal, n);
            normals = normals && Near(n[0], m[2]) && Near(n[1], m[0]) && Near(n[2], m[1]);
        }
        CHECK(follows && normals);
    }
}

void TestRefused()
{
    dl::SkinModel model = Arm();
    std::string error;
    CHECK(!dl::AttachProp(model, "leftHand", Box(), dl::Affine{}, error) && !error.empty());
    dl::PropMesh broken = Box();
    broken.indices.push_back(24);
    error.clear();
    CHECK(!dl::AttachProp(model, "rightHand", broken, dl::Affine{}, error) && !error.empty());
    CHECK(model.vertices.size() == 3 && model.indices.size() == 3 && model.parts.size() == 1 &&
          model.materials.size() == 1);
}

} // namespace

int main()
{
    TestBox();
    TestAttach();
    TestBoundElsewhere();
    TestPosed();
    TestRefused();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
