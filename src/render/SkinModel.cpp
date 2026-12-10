// SkinModel.cpp - reads the cooker's skin file and works out the pose (render/SkinModel.h).
#include "render/SkinModel.h"

#include "render/ByteReader.h"

#include <cmath>
#include <cstring>
#include <fstream>
#include <iterator>

namespace dl
{

Affine Compose(const Affine& a, const Affine& b)
{
    Affine out;
    for (int r = 0; r < 4; ++r)
    {
        for (int c = 0; c < 3; ++c)
        {
            // the hidden fourth column of a is (0, 0, 0, 1): only its place row picks up b's place
            out.m[r][c] = a.m[r][0] * b.m[0][c] + a.m[r][1] * b.m[1][c] + a.m[r][2] * b.m[2][c] + (r == 3 ? b.m[3][c] : 0.0f);
        }
    }
    return out;
}

Affine Inverse(const Affine& a)
{
    // the inverse of the 3 x 3 part: its cofactors, transposed, over the determinant
    const float(&m)[4][3] = a.m;
    Affine out;
    out.m[0][0] = m[1][1] * m[2][2] - m[1][2] * m[2][1];
    out.m[0][1] = m[0][2] * m[2][1] - m[0][1] * m[2][2];
    out.m[0][2] = m[0][1] * m[1][2] - m[0][2] * m[1][1];
    out.m[1][0] = m[1][2] * m[2][0] - m[1][0] * m[2][2];
    out.m[1][1] = m[0][0] * m[2][2] - m[0][2] * m[2][0];
    out.m[1][2] = m[0][2] * m[1][0] - m[0][0] * m[1][2];
    out.m[2][0] = m[1][0] * m[2][1] - m[1][1] * m[2][0];
    out.m[2][1] = m[0][1] * m[2][0] - m[0][0] * m[2][1];
    out.m[2][2] = m[0][0] * m[1][1] - m[0][1] * m[1][0];
    const float det = m[0][0] * out.m[0][0] + m[0][1] * out.m[1][0] + m[0][2] * out.m[2][0];
    if (std::fabs(det) < 1.0e-12f)
    {
        return Affine{};
    }
    for (int r = 0; r < 3; ++r)
    {
        for (int c = 0; c < 3; ++c)
        {
            out.m[r][c] /= det;
        }
    }
    // p a = q  =>  p = (q - place) A^-1 = q A^-1 - place A^-1: the new place row is -place times the inverse
    for (int c = 0; c < 3; ++c)
    {
        out.m[3][c] = -(m[3][0] * out.m[0][c] + m[3][1] * out.m[1][c] + m[3][2] * out.m[2][c]);
    }
    return out;
}

Affine RotationAxis(const float axis[3], float radians)
{
    // Rodrigues' formula, written for row vectors: m[r][c] = cos d(rc) + (1 - cos) k(r) k(c) + sin e(rcl) k(l), the
    // transpose of the usual column-vector matrix, so that x turns toward y for a positive turn round z, as DirectXMath
    const float c = std::cos(radians);
    const float s = std::sin(radians);
    const float x = axis[0];
    const float y = axis[1];
    const float z = axis[2];
    Affine out;
    out.m[0][0] = c + (1 - c) * x * x;
    out.m[0][1] = (1 - c) * x * y + s * z;
    out.m[0][2] = (1 - c) * x * z - s * y;
    out.m[1][0] = (1 - c) * y * x - s * z;
    out.m[1][1] = c + (1 - c) * y * y;
    out.m[1][2] = (1 - c) * y * z + s * x;
    out.m[2][0] = (1 - c) * z * x + s * y;
    out.m[2][1] = (1 - c) * z * y - s * x;
    out.m[2][2] = c + (1 - c) * z * z;
    return out;
}

void TransformPoint(const Affine& a, const float p[3], float out[3])
{
    for (int c = 0; c < 3; ++c)
    {
        out[c] = p[0] * a.m[0][c] + p[1] * a.m[1][c] + p[2] * a.m[2][c] + a.m[3][c];
    }
}

namespace
{

constexpr std::uint32_t kVersion = 2;
constexpr std::size_t kHeaderBytes = 44;  // tools/skin/cook.py HEADER
constexpr std::size_t kMaterialBytes = 32; // after the texture: factor, alpha, cutoff, two sides, shading
static_assert(static_cast<int>(Shading::Town) == 0 && static_cast<int>(Shading::Character) == 1 &&
                  static_cast<int>(Shading::Face) == 2,
              "Shading is numbered as the cooker writes it (tools/skin/cook.py TOWN, CHARACTER, FACE)");
constexpr std::size_t kNameBytes = 32;    // tools/skin/cook.py NAME_BYTES
constexpr std::size_t kTextureBytes = 96; // TEXTURE_BYTES

} // namespace

bool ParseSkinModel(const std::vector<std::uint8_t>& bytes, SkinModel& out, std::string& error)
{
    ByteReader read{bytes};
    char magic[4] = {};
    read.Raw(magic, sizeof(magic));
    const std::uint32_t version = read.U32();
    const std::uint32_t jointCount = read.U32();
    const std::uint32_t materialCount = read.U32();
    const std::uint32_t partCount = read.U32();
    const std::uint32_t vertexCount = read.U32();
    const std::uint32_t indexCount = read.U32();
    const int faceJoint = static_cast<int>(read.U32());
    float faceCentre[3];
    for (float& f : faceCentre)
    {
        f = read.F32();
    }
    if (!read.ok || std::memcmp(magic, "DLSK", 4) != 0 || version != kVersion)
    {
        error = "not a skin file of version 2";
        return false;
    }
    if (jointCount == 0 || jointCount > static_cast<std::uint32_t>(kMaxJoints))
    {
        error = "joints: " + std::to_string(jointCount) + " (1 .. " + std::to_string(kMaxJoints) + ")";
        return false;
    }
    // the counts must fit the bytes before anything is allocated (a broken file must not ask for gigabytes)
    if (faceJoint < -1 || faceJoint >= static_cast<int>(jointCount))
    {
        error = "the face on joint " + std::to_string(faceJoint) + " of " + std::to_string(jointCount);
        return false;
    }
    const std::uint64_t need = kHeaderBytes + jointCount * (4ull + kNameBytes + 96) +
                               materialCount * static_cast<std::uint64_t>(kTextureBytes + kMaterialBytes) +
                               partCount * 12ull + vertexCount * sizeof(SkinnedVertex) + indexCount * 4ull;
    if (need != bytes.size())
    {
        error = "the counts ask for " + std::to_string(need) + " bytes, the file has " + std::to_string(bytes.size());
        return false;
    }
    SkinModel model;
    model.face.joint = faceJoint;
    std::memcpy(model.face.centre, faceCentre, sizeof(faceCentre));
    model.joints.resize(jointCount);
    for (std::uint32_t j = 0; j < jointCount; ++j)
    {
        SkinJoint& joint = model.joints[j];
        joint.parent = static_cast<int>(read.U32());
        joint.name = read.Text(kNameBytes);
        joint.localBind = read.Matrix();
        joint.inverseBind = read.Matrix();
        if (joint.parent < -1 || joint.parent >= static_cast<int>(j))
        {
            error = "joint " + std::to_string(j) + " comes before its parent";
            return false;
        }
    }
    model.materials.resize(materialCount);
    for (Material& material : model.materials)
    {
        material.baseColorTexture = read.Text(kTextureBytes);
        for (float& f : material.baseColorFactor)
        {
            f = read.F32();
        }
        const std::uint32_t alpha = read.U32();
        material.alphaMode = alpha == 1 ? AlphaMode::Cutout : AlphaMode::Opaque;
        material.alphaCutoff = read.F32();
        material.doubleSided = read.U32() != 0;
        const std::uint32_t shading = read.U32();
        if (alpha > 1 || shading > 2)
        {
            error = "an alpha mode of " + std::to_string(alpha) + " or a shading of " + std::to_string(shading);
            return false;
        }
        material.shading = static_cast<Shading>(shading); // Town 0, Character 1, Face 2: the cooker's numbers
    }
    model.parts.resize(partCount);
    for (SkinPart& part : model.parts)
    {
        part.material = static_cast<int>(read.U32());
        part.firstIndex = read.U32();
        part.indexCount = read.U32();
        if (part.material < 0 || part.material >= static_cast<int>(materialCount) || part.firstIndex > indexCount ||
            part.indexCount > indexCount - part.firstIndex)
        {
            error = "a part outside the materials or the indices";
            return false;
        }
    }
    model.vertices.resize(vertexCount);
    read.Raw(model.vertices.data(), vertexCount * sizeof(SkinnedVertex));
    model.indices.resize(indexCount);
    read.Raw(model.indices.data(), indexCount * sizeof(std::uint32_t));
    if (!read.ok)
    {
        error = "the file ends early";
        return false;
    }
    for (const SkinnedVertex& v : model.vertices)
    {
        for (int k = 0; k < 4; ++k)
        {
            if (v.joints[k] >= jointCount)
            {
                error = "a vertex on joint " + std::to_string(v.joints[k]) + " of " + std::to_string(jointCount);
                return false;
            }
        }
    }
    for (std::uint32_t index : model.indices)
    {
        if (index >= vertexCount)
        {
            error = "an index past the vertices";
            return false;
        }
    }
    out = std::move(model);
    return true;
}

bool ReadSkinModel(const std::string& path, SkinModel& out, std::string& error)
{
    std::ifstream file(path, std::ios::binary);
    if (!file)
    {
        error = path + ": cannot be opened";
        return false;
    }
    const std::vector<std::uint8_t> bytes((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
    if (!ParseSkinModel(bytes, out, error))
    {
        error = path + ": " + error;
        return false;
    }
    return true;
}

std::vector<Affine> PoseGlobals(const SkinModel& model, const std::vector<Affine>& turns)
{
    const std::size_t count = model.joints.size();
    std::vector<Affine> global(count);
    for (std::size_t j = 0; j < count; ++j) // parents come first, so global(parent) is ready
    {
        const SkinJoint& joint = model.joints[j];
        const Affine local = j < turns.size() ? Compose(turns[j], joint.localBind) : joint.localBind;
        global[j] = joint.parent < 0 ? local : Compose(local, global[static_cast<std::size_t>(joint.parent)]);
    }
    return global;
}

std::vector<Affine> SkinMatrices(const SkinModel& model, const std::vector<Affine>& turns)
{
    const std::vector<Affine> global = PoseGlobals(model, turns);
    std::vector<Affine> skin(global.size());
    for (std::size_t j = 0; j < global.size(); ++j)
    {
        skin[j] = Compose(model.joints[j].inverseBind, global[j]);
    }
    return skin;
}

std::vector<Affine> SwayPose(const SkinModel& model, float seconds, float amplitude)
{
    constexpr float kPi = 3.14159265f;
    constexpr float kPeriod = 2.0f; // seconds of one sway
    constexpr float kLag = 0.6f;    // radians of the sway a joint is behind its parent
    const float axis[3] = {0.0f, 0.0f, 1.0f};
    std::vector<Affine> turns(model.joints.size());
    std::vector<int> depth(model.joints.size(), 0);
    for (std::size_t j = 0; j < model.joints.size(); ++j)
    {
        const int parent = model.joints[j].parent;
        if (parent < 0)
        {
            continue; // the root stays: the model's place is its world matrix
        }
        depth[j] = depth[static_cast<std::size_t>(parent)] + 1;
        turns[j] = RotationAxis(axis, amplitude * std::sin(2.0f * kPi * seconds / kPeriod - kLag * static_cast<float>(depth[j])));
    }
    return turns;
}

int FindJoint(const SkinModel& model, const char* name)
{
    for (std::size_t j = 0; j < model.joints.size(); ++j)
    {
        if (model.joints[j].name == name)
        {
            return static_cast<int>(j);
        }
    }
    return -1;
}

std::vector<Affine> RestGlobals(const SkinModel& model)
{
    std::vector<Affine> global(model.joints.size());
    for (std::size_t j = 0; j < model.joints.size(); ++j) // parents first, as in SkinMatrices
    {
        const SkinJoint& joint = model.joints[j];
        global[j] = joint.parent < 0 ? joint.localBind
                                     : Compose(joint.localBind, global[static_cast<std::size_t>(joint.parent)]);
    }
    return global;
}

Affine TurnInModelSpace(const SkinModel& model, int joint, const float axis[3], float radians)
{
    if (joint < 0 || static_cast<std::size_t>(joint) >= model.joints.size())
    {
        return Affine{};
    }
    // a direction (w = 0) from model space into the joint's: the axis times the three turning rows of inverseBind
    const Affine& toJoint = model.joints[static_cast<std::size_t>(joint)].inverseBind;
    float local[3];
    for (int c = 0; c < 3; ++c)
    {
        local[c] = axis[0] * toJoint.m[0][c] + axis[1] * toJoint.m[1][c] + axis[2] * toJoint.m[2][c];
    }
    // a scale in the bind (a figure cooked with --scale) changes the length, never the direction
    const float length = std::sqrt(local[0] * local[0] + local[1] * local[1] + local[2] * local[2]);
    if (length < 1.0e-6f)
    {
        return Affine{};
    }
    for (float& v : local)
    {
        v /= length;
    }
    return RotationAxis(local, radians);
}

namespace
{

// The unit axis that turns direction `from` toward direction `to` for a positive angle (their cross product): false
// when they are parallel and no axis is defined.
bool AxisToward(const float from[3], const float to[3], float axis[3])
{
    axis[0] = from[1] * to[2] - from[2] * to[1];
    axis[1] = from[2] * to[0] - from[0] * to[2];
    axis[2] = from[0] * to[1] - from[1] * to[0];
    const float length = std::sqrt(axis[0] * axis[0] + axis[1] * axis[1] + axis[2] * axis[2]);
    if (length < 1.0e-6f)
    {
        return false;
    }
    for (int k = 0; k < 3; ++k)
    {
        axis[k] /= length;
    }
    return true;
}

// One arm of RelaxedPose: the upper arm down, the forearm bent forward. The bone's direction at rest is from the joint
// to the next one down the arm, so the turn needs no knowledge of which side the arm is on or of its joint's axes.
void RelaxArm(const SkinModel& model, const std::vector<Affine>& rest, const char* upperName, const char* lowerName,
              const char* handName, float armDown, float elbowBend, std::vector<Affine>& turns)
{
    const int upper = FindJoint(model, upperName);
    const int lower = FindJoint(model, lowerName);
    const int hand = FindJoint(model, handName);
    if (upper < 0 || lower < 0 || hand < 0)
    {
        return;
    }
    const auto direction = [&rest](int a, int b, float out[3]) {
        for (int k = 0; k < 3; ++k)
        {
            out[k] = rest[static_cast<std::size_t>(b)].m[3][k] - rest[static_cast<std::size_t>(a)].m[3][k];
        }
    };
    const float down[3] = {0.0f, -1.0f, 0.0f};
    const float front[3] = {0.0f, 0.0f, 1.0f};
    float bone[3];
    float axis[3];
    direction(upper, lower, bone);
    if (AxisToward(bone, down, axis))
    {
        turns[static_cast<std::size_t>(upper)] = TurnInModelSpace(model, upper, axis, armDown);
    }
    // the forearm's axis is taken at rest too: the turn is in the joint's own axes, which its parent carries down
    direction(lower, hand, bone);
    if (AxisToward(bone, front, axis))
    {
        turns[static_cast<std::size_t>(lower)] = TurnInModelSpace(model, lower, axis, elbowBend);
    }
}

} // namespace

std::vector<Affine> RelaxedPose(const SkinModel& model, float armDown, float elbowBend)
{
    std::vector<Affine> turns(model.joints.size());
    const std::vector<Affine> rest = RestGlobals(model);
    RelaxArm(model, rest, "leftUpperArm", "leftLowerArm", "leftHand", armDown, elbowBend, turns);
    RelaxArm(model, rest, "rightUpperArm", "rightLowerArm", "rightHand", armDown, elbowBend, turns);
    return turns;
}

bool JointPlace(const SkinModel& model, const std::vector<Affine>& skin, int joint, float out[3])
{
    if (joint < 0 || static_cast<std::size_t>(joint) >= model.joints.size() ||
        static_cast<std::size_t>(joint) >= skin.size())
    {
        return false;
    }
    // the place at rest times skin = place * inverseBind * global = the joint's origin times global: global's place row
    const std::vector<Affine> rest = RestGlobals(model);
    TransformPoint(skin[static_cast<std::size_t>(joint)], rest[static_cast<std::size_t>(joint)].m[3], out);
    return true;
}

bool FaceCentre(const SkinFace& face, const std::vector<Affine>& skin, float out[3])
{
    if (face.joint < 0 || static_cast<std::size_t>(face.joint) >= skin.size())
    {
        return false;
    }
    TransformPoint(skin[static_cast<std::size_t>(face.joint)], face.centre, out);
    return true;
}

void SkinPoint(const SkinnedVertex& v, const std::vector<Affine>& skin, float out[3])
{
    out[0] = out[1] = out[2] = 0.0f;
    for (int k = 0; k < 4; ++k)
    {
        if (v.weights[k] == 0)
        {
            continue;
        }
        float moved[3];
        TransformPoint(skin[v.joints[k]], v.position, moved);
        const float w = static_cast<float>(v.weights[k]) / 255.0f;
        for (int c = 0; c < 3; ++c)
        {
            out[c] += moved[c] * w;
        }
    }
}

} // namespace dl
