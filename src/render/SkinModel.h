#pragma once

// SkinModel.h - a skinned character as the cooker writes it (tools/skin/cook.py, a .dls file), and the pose maths that
//               turn its joints into the matrices of the vertex shader's joint palette. Plain data and maths: no
//               Direct3D, so the maths is tested without a window (tests/test_skin.cpp); render/Models draws it.
// Space:  the game's (left-handed, +Y up, clockwise front, metres); the cooker has already mirrored the file.
// Matrices: row vectors, as DirectXMath (p' = p A); an Affine is the 4 x 3 top of a 4 x 4 whose last column is
//           (0, 0, 0, 1): rows 0 .. 2 are the x, y and z axes, row 3 the place. A then B is Compose(A, B) = A * B.
// The pose: every joint has its place in its parent at rest (localBind) and a turn on top of it (the pose, in the
//           joint's own axes). Its matrix in model space is
//             global(j) = turn(j) * localBind(j) * global(parent(j))
//           and the matrix that skins a vertex from where it was bound to where the joint has taken it is
//             skin(j) = inverseBind(j) * global(j)
//           At rest (no turn) global is the joint's bind matrix and inverseBind its inverse, so skin is the identity:
//           the mesh stands as it was modelled. A vertex is moved by the sum of skin(j) * weight over its four joints.
#include "render/Material.h"

#include <cstdint>
#include <string>
#include <vector>

namespace dl
{

/// A vertex of a skinned model: TexturedVertex and the four joints that move it with their weights. Read straight
/// from the file. 40 bytes; the input layout reads joints as R8G8B8A8_UINT and weights as R8G8B8A8_UNORM (0 .. 1).
struct SkinnedVertex
{
    float position[3];
    float normal[3];
    float uv[2];
    std::uint8_t joints[4];  ///< indices into the joint palette
    std::uint8_t weights[4]; ///< / 255; they sum to exactly 255 (the cooker makes sure)
};
static_assert(sizeof(SkinnedVertex) == 40, "SkinnedVertex is the cooker's 40-byte vertex (tools/skin/cook.py)");

/// The joints of the palette: the size of cbuffer Joints in shaders/models.hlsl and the cooker's MAX_JOINTS. VRoid
/// figures have about 50 to 150; 256 keep the joint index a byte.
constexpr int kMaxJoints = 256;

struct Affine
{
    float m[4][3] = {{1, 0, 0}, {0, 1, 0}, {0, 0, 1}, {0, 0, 0}};
};

/// a then b: p * a * b.
Affine Compose(const Affine& a, const Affine& b);

/// A turn of `radians` round the unit `axis`, as DirectXMath's XMMatrixRotationAxis (row vectors, left-handed: seen
/// along the axis toward the origin, a positive angle turns clockwise).
Affine RotationAxis(const float axis[3], float radians);

/// p * a, with p a point (w = 1).
void TransformPoint(const Affine& a, const float p[3], float out[3]);

/// The inverse of `a` (p * a * Inverse(a) = p): the 3 x 3 part inverted by its cofactors, the place row moved back
/// through it. `a` must not flatten space (a determinant near 0 gives the identity).
Affine Inverse(const Affine& a);

struct SkinJoint
{
    int parent = -1;        ///< -1: a root; always smaller than the joint's own index
    std::string name;       ///< the VRM humanoid name (hips, leftUpperArm, ...) or the node's
    Affine localBind;       ///< the joint in its parent at rest
    Affine inverseBind;     ///< model space to the joint's space at rest
};

/// One draw: a run of indices with one material.
struct SkinPart
{
    int material = 0;
    std::uint32_t firstIndex = 0;
    std::uint32_t indexCount = 0;
};

/// The sphere whose normals light the face (shaders/models.hlsl PSCharacter): the cooker puts its centre in the middle
/// of the face's vertices at rest and hangs it on the joint that carries most of their weight.
struct SkinFace
{
    int joint = -1;                  ///< the joint that carries the face (the head); -1: no face material
    float centre[3] = {0, 0, 0};     ///< model space at rest
};

struct SkinModel
{
    std::vector<SkinJoint> joints;
    SkinFace face;
    std::vector<Material> materials; ///< glTF's fields, as render/Material.h
    std::vector<SkinPart> parts;
    std::vector<SkinnedVertex> vertices;
    std::vector<std::uint32_t> indices;
};

/// The .dls file at `path` into `out`. False, with `error` saying why, when it cannot be read, is not a skin file of
/// version 2, has more than kMaxJoints joints, a joint before its parent, a part or index out of range or bytes left
/// over; `out` is then unchanged.
bool ReadSkinModel(const std::string& path, SkinModel& out, std::string& error);

/// The same from bytes already in memory (the tests build files in memory).
bool ParseSkinModel(const std::vector<std::uint8_t>& bytes, SkinModel& out, std::string& error);

/// Every joint in model space for a pose: global(j) = turn(j) * localBind(j) * global(parent), parents first; the
/// turns as SkinMatrices takes them.
std::vector<Affine> PoseGlobals(const SkinModel& model, const std::vector<Affine>& turns);

/// The skinning matrix of every joint (see the header comment) for a pose: `turns[j]` turns joint j in its own axes;
/// a pose shorter than the joints leaves the rest at rest, and an empty pose is the bind pose.
std::vector<Affine> SkinMatrices(const SkinModel& model, const std::vector<Affine>& turns);

/// The test motion of --skin-test (app/Gpu.cpp): every joint below the root sways round its own z by up to
/// `amplitude` radians, each a little after its parent, so a chain bends like a reed in the wind.
std::vector<Affine> SwayPose(const SkinModel& model, float seconds, float amplitude);

/// The joint called `name` (a VRM humanoid name such as "leftUpperArm"); -1 when the model has none.
int FindJoint(const SkinModel& model, const char* name);

/// Every joint at rest in model space: global(j) with no turns (the inverse of its inverseBind).
std::vector<Affine> RestGlobals(const SkinModel& model);

/// The turn of joint `joint` that turns it by `radians` round `axis` given in MODEL space (unit length). A pose turns a
/// joint in its own axes, which are not the model's (a VRoid hips lean, a thumb is rolled): the axis is first said in
/// the joint's own axes, by the turning rows of its inverseBind (model space to the joint's space at rest).
Affine TurnInModelSpace(const SkinModel& model, int joint, const float axis[3], float radians);

/// The base pose of a VRM humanoid (the traveller stands in it until clips come): both upper arms turned down by
/// `armDown` radians from the T-pose, toward model -Y, and both forearms bent forward (toward model +Z, the figure's
/// front) by `elbowBend`. Turns for SkinMatrices; a model without the arm joints is left at rest.
std::vector<Affine> RelaxedPose(const SkinModel& model, float armDown, float elbowBend);

/// Where joint `joint` is under the skinning matrices (model space): its place at rest moved by its own skin matrix.
/// False, `out` unchanged, for a joint out of range.
bool JointPlace(const SkinModel& model, const std::vector<Affine>& skin, int joint, float out[3]);

/// Where the centre of the face's sphere is under the skinning matrices (model space): moved by its joint alone, as a
/// vertex weighted all to the head, so the sphere turns with the head. False, `out` unchanged, without a face.
bool FaceCentre(const SkinFace& face, const std::vector<Affine>& skin, float out[3]);

/// Where vertex `v` goes under the skinning matrices (the vertex shader's sum, on the CPU, for the tests).
void SkinPoint(const SkinnedVertex& v, const std::vector<Affine>& skin, float out[3]);

} // namespace dl
