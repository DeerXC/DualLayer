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
#include "render/VectorMath.h"

#include <cstdint>
#include <string>
#include <vector>

namespace dl
{

/// A vertex of a skinned model: TexturedVertex with its tangent, and the four joints that move it with their weights.
/// Read straight from the file. 56 bytes; the input layout reads joints as R8G8B8A8_UINT and weights as
/// R8G8B8A8_UNORM (0 .. 1).
struct SkinnedVertex
{
    float position[3];
    float normal[3];
    float tangent[4];        ///< xyz: the unit direction of growing u, square to the normal; w +1 or -1: the
                             ///< bitangent, toward the texture's up, is cross(normal, xyz) * w (the cooker's Tangents)
    float uv[2];
    std::uint8_t joints[4];  ///< indices into the joint palette
    std::uint8_t weights[4]; ///< / 255; they sum to exactly 255 (the cooker makes sure)
};
static_assert(sizeof(SkinnedVertex) == 56, "SkinnedVertex is the cooker's 56-byte vertex (tools/skin/cook.py)");

/// The joints of the palette: the size of cbuffer Joints in shaders/character_pass.hlsli and the cooker's MAX_JOINTS.
/// VRoid figures have about 50 to 150; 256 keep the joint index a byte.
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

/// The same on a V3.
inline V3 Place(const Affine& a, V3 p)
{
    const float in[3] = {p.x, p.y, p.z};
    float out[3];
    TransformPoint(a, in, out);
    return Of(out);
}

/// v * a, with v a way (w = 0).
inline V3 Turned(const Affine& a, V3 v)
{
    return Place(a, v) - Place(a, {});
}

/// Where `a` puts the origin.
inline V3 Origin(const Affine& a)
{
    return Of(a.m[3]);
}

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

/// The sphere whose normals light the face (shaders/character_pass.hlsli CharacterNormal): the cooker puts its centre
/// in the middle of the face's vertices at rest and hangs it on the joint that carries most of their weight.
struct SkinFace
{
    int joint = -1;                  ///< the joint that carries the face (the head); -1: no face material
    float centre[3] = {0, 0, 0};     ///< model space at rest
};

/// The picture of a figure that does not wear its removable part (Nagi without the camera): NAME_bare.png beside NAME.png,
/// without the shade that the part throws on the cloth. tools/skin/cook.py writes it for the pictures that have such a shade.
inline std::string BarePath(const std::string& path)
{
    const std::size_t dot = path.rfind('.');
    return dot == std::string::npos ? std::string() : path.substr(0, dot) + "_bare" + path.substr(dot);
}

/// The MToon part of a material (VRM 1.0 VRMC_materials_mtoon, as VRoid exports it; tools/skin/cook.py File): what
/// the character shader needs besides the base colour of Material. Textures are paths from the project root; empty:
/// none (white, a flat normal). Colours are linear.
struct SkinToon
{
    bool mtoon = false;              ///< false: a plain glTF material; the fields keep the schema's defaults
    bool blend = false;              ///< the file blends it (glTF BLEND): the eyes, the brows; no outline is drawn round it
    std::string shadeTexture;        ///< sRGB, times shadeColour: the colour where the light does not reach
    float shadeColour[3] = {1, 1, 1};
    float shadingShift = 0.0f;       ///< added to N.L before the step: moves the line between light and shade
    float shadingToony = 0.9f;       ///< 0 .. 1: how hard that line is (1: a cut)
    float giEqualization = 0.9f;     ///< 0 .. 1: how much the sky's light is made the same in every direction
    std::string normalTexture;       ///< linear, in tangent space (+Y the texture's up)
    float normalScale = 1.0f;        ///< multiplies the normal map's x and y
    std::string emissiveTexture;     ///< sRGB, times emissive (VRoid paints the hair's highlight here)
    float emissive[3] = {0, 0, 0};
    std::string matcapTexture;       ///< sRGB, looked up by the normal seen from the eye
    float matcap[3] = {1, 1, 1};
    float rimColour[3] = {0, 0, 0};  ///< the parametric rim: (1 - N.V + rimLift) ^ rimFresnelPower times this
    float rimFresnelPower = 5.0f;
    float rimLift = 0.0f;
    float rimLightingMix = 1.0f;     ///< 0: the rim as it is; 1: the rim times the light that falls there
    std::string outlineWidthTexture; ///< linear, its G: a multiplier of the outline's width (the game draws its own)
    int outlineWidthMode = 0;        ///< the file's: 0 none, 1 world (metres), 2 screen (a share of the height)
    float outlineWidth = 0.0f;
    float outlineColour[3] = {0, 0, 0};
    float outlineLightingMix = 1.0f;
    int renderQueueOffset = 0;       ///< -9 .. 9: VRoid's order among the blended materials; read, not used: the parts are drawn in the order of the file
    /// linear; empty: none. On the body the tights' mask (tools/skin/tights.py: R where the tights are, G their thinning
    /// by stretch); on the face its drawn shade (tools/skin/faceshade.py: R the light's turn round the head, in shares of
    /// 180 degrees, at which a texel falls into the shade). docs/DESIGN.md 6.7
    std::string maskTexture;
};

/// How an expression treats the blink, the look-at or the mouth expressions while it shows (VRM 1.0): not at all, it
/// holds them at 0, or it weakens them by its own weight.
enum class ExpressionOverride
{
    None,
    Block,
    Blend,
};

/// One vertex an expression moves: where to, at weight 1, in model space at rest.
struct SkinMove
{
    std::uint32_t vertex = 0;
    float delta[3] = {0, 0, 0};
};

/// An expression of VRM 1.0 (a preset such as "blink" or "aa", or a custom one): the sum of the morph targets it binds,
/// each times its weight, as the vertices they move.
struct SkinExpression
{
    std::string name;
    bool binary = false;             ///< its weight is 0 or 1 (over 0.5 is 1)
    ExpressionOverride overrideBlink = ExpressionOverride::None;
    ExpressionOverride overrideLookAt = ExpressionOverride::None;
    ExpressionOverride overrideMouth = ExpressionOverride::None;
    std::vector<SkinMove> moves;
};

/// A joint of a spring (VRM 1.0 VRMC_springBone): it swings so that its bone, from it to `tail`, follows inertia,
/// stiffness and gravity. A chain's last node is only the tail of the one before it and has no record.
struct SkinSpringJoint
{
    int joint = 0;
    float tail[3] = {0, 0, 0};       ///< the next node of the chain in this joint's space at rest: the bone
    float hitRadius = 0.0f;          ///< metres: the tail is a sphere this big against the colliders
    float stiffness = 1.0f;          ///< metres a second (for a bone of 1 m): how fast it returns to its rest
    float gravityPower = 0.0f;       ///< metres a second
    float gravityDir[3] = {0, -1, 0}; ///< the world's axes (it does not turn with the figure), unit
    float drag = 0.5f;               ///< 0 .. 1: how much of last frame's motion is lost
    float swingMost = 3.15f;         ///< radians: the bone stays within this of its rest direction (not in the file)
};

/// A shape a spring's tail is kept out of: a sphere round `offset`, or a capsule from `offset` to `tail`, both in the
/// joint's space.
struct SkinCollider
{
    int joint = 0;
    bool capsule = false;
    float offset[3] = {0, 0, 0};
    float tail[3] = {0, 0, 0};
    float radius = 0.0f;
};

struct SkinSpring
{
    std::string name;
    int centre = -1;                 ///< the joint whose space it swings in; -1: the world
    std::vector<SkinSpringJoint> joints; ///< parent to child
    std::vector<int> colliders;      ///< indices into SkinModel::colliders
    float carried = 0.0f;            ///< 0 .. 1: the share of the body's own starts, stops and turns it feels (SpringBones.h; not in the file)
    float air = 0.0f;                ///< how much the air pushes it (the same)
};

enum class LookAtType
{
    None,
    Bone,       ///< the eye joints (leftEye, rightEye) turn
    Expression, ///< the expressions lookUp, lookDown, lookLeft and lookRight show
};

/// How far the eyes turn for an angle to the target (VRM 1.0 range map): the angle in degrees, clamped to inputMax,
/// scaled to 0 .. outputScale.
struct SkinRangeMap
{
    float inputMax = 90.0f;
    float outputScale = 10.0f;
};

/// The look-at of VRM 1.0: where the eyes look from, and how far they turn each way.
struct SkinLookAt
{
    LookAtType type = LookAtType::None;
    float offset[3] = {0, 0, 0};     ///< from the head joint, in its space at rest
    SkinRangeMap horizontalInner;    ///< an eye turning toward the nose
    SkinRangeMap horizontalOuter;    ///< an eye turning away from it
    SkinRangeMap verticalDown;
    SkinRangeMap verticalUp;
};

/// The cage of the skirt (tools/skin/skirt.py, render/Skirt.h): a closed grid of vertices no triangle draws, which the pleats hang on.
/// Row by row from the top, each row once round.
struct SkinCage
{
    std::uint32_t firstVertex = 0;
    std::uint32_t rows = 0; ///< 0: the model has none
    std::uint32_t columns = 0;
    float open = 1.0f; ///< how many times its width at rest the cloth reaches round when its pleats lie flat
};

struct SkinModel
{
    std::vector<SkinJoint> joints;
    SkinFace face;
    std::vector<Material> materials; ///< glTF's fields, as render/Material.h
    std::vector<SkinToon> toons;     ///< the MToon part of each material, in the same order
    std::vector<SkinPart> parts;
    std::vector<SkinnedVertex> vertices;
    std::vector<std::uint32_t> indices;
    std::vector<SkinExpression> expressions;
    std::vector<SkinSpring> springs;
    std::vector<SkinCollider> colliders;
    SkinLookAt lookAt;
    SkinCage cage;
};

/// The .dls file at `path` into `out`. False, with `error` saying why, when it cannot be read, is not a skin file of
/// version 6, has more than kMaxJoints joints, a joint before its parent, a part, index, move, spring joint or collider
/// out of range, a spring that is not a chain of parent and child, or bytes left over; `out` is then unchanged.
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

/// The first of the model's parts with a vertex that `joint` moves; -1 when it moves none. The file keeps no names of its
/// materials, so a thing that is worn is told from the body by the joint it hangs on.
int FindPart(const SkinModel& model, int joint);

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

/// Where vertex `v` goes under the skinning matrices (the vertex shader's sum, on the CPU).
void SkinPoint(const SkinnedVertex& v, const std::vector<Affine>& skin, float out[3]);

/// The same as a V3.
inline V3 Skinned(const SkinnedVertex& v, const std::vector<Affine>& skin)
{
    float out[3];
    SkinPoint(v, skin, out);
    return Of(out);
}

} // namespace dl
