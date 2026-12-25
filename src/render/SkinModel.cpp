// SkinModel.cpp - reads the cooker's skin file and works out the pose (render/SkinModel.h).
#include "render/SkinModel.h"

#include "render/ByteReader.h"

#include <algorithm>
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
            out.m[r][c] = a.m[r][0] * b.m[0][c] + a.m[r][1] * b.m[1][c] + a.m[r][2] * b.m[2][c] +
                          (r == 3 ? b.m[3][c] : 0.0f);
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

constexpr std::uint32_t kVersion = 5;
constexpr std::size_t kHeaderBytes = 84;  // tools/skin/cook.py HEADER
constexpr std::size_t kLookBytes = 48;    // LOOK
constexpr std::size_t kMaterialBytes = 32; // after the texture: factor, alpha, cutoff, two sides, shading
constexpr std::size_t kExpressionBytes = 56;
constexpr std::size_t kMoveBytes = 16;
constexpr std::size_t kSpringBytes = 52;
constexpr std::size_t kSpringJointBytes = 44;
constexpr std::size_t kColliderBytes = 36;
static_assert(static_cast<int>(Shading::Town) == 0 && static_cast<int>(Shading::Character) == 1 &&
                  static_cast<int>(Shading::Face) == 2,
              "Shading is numbered as the cooker writes it (tools/skin/cook.py TOWN, CHARACTER, FACE)");
constexpr std::size_t kNameBytes = 32;    // tools/skin/cook.py NAME_BYTES
constexpr std::size_t kTextureBytes = 96; // TEXTURE_BYTES
constexpr std::size_t kToonBytes = 6 * kTextureBytes + 27 * 4; // TOON_BYTES: six texture paths, 27 numbers (ReadToon)

void ReadFloats(ByteReader& read, float* out, int count)
{
    for (int k = 0; k < count; ++k)
    {
        out[k] = read.F32();
    }
}

// The MToon part of a material, in the order of tools/skin/cook.py write_toon.
void ReadToon(ByteReader& read, SkinToon& toon)
{
    toon.mtoon = read.U32() != 0;
    toon.shadeTexture = read.Text(kTextureBytes);
    ReadFloats(read, toon.shadeColour, 3);
    toon.shadingShift = read.F32();
    toon.shadingToony = read.F32();
    toon.giEqualization = read.F32();
    toon.normalTexture = read.Text(kTextureBytes);
    toon.normalScale = read.F32();
    toon.emissiveTexture = read.Text(kTextureBytes);
    ReadFloats(read, toon.emissive, 3);
    toon.matcapTexture = read.Text(kTextureBytes);
    ReadFloats(read, toon.matcap, 3);
    ReadFloats(read, toon.rimColour, 3);
    toon.rimFresnelPower = read.F32();
    toon.rimLift = read.F32();
    toon.rimLightingMix = read.F32();
    toon.outlineWidthTexture = read.Text(kTextureBytes);
    toon.outlineWidthMode = static_cast<int>(read.U32());
    toon.outlineWidth = read.F32();
    ReadFloats(read, toon.outlineColour, 3);
    toon.outlineLightingMix = read.F32();
    toon.renderQueueOffset = static_cast<int>(read.U32());
    toon.maskTexture = read.Text(kTextureBytes);
}

// A first and a count that must lie inside `total` (the moves of an expression, the joints of a spring, ...).
bool RunInside(std::uint32_t first, std::uint32_t count, std::uint32_t total)
{
    return first <= total && count <= total - first;
}

// The counts of the header (tools/skin/cook.py HEADER), in its order.
struct Header
{
    std::uint32_t joints = 0;
    std::uint32_t materials = 0;
    std::uint32_t parts = 0;
    std::uint32_t vertices = 0;
    std::uint32_t indices = 0;
    std::uint32_t expressions = 0;
    std::uint32_t moves = 0;
    std::uint32_t springs = 0;
    std::uint32_t springJoints = 0;
    std::uint32_t colliders = 0;
    std::uint32_t touched = 0; ///< the colliders the springs touch, a list of collider numbers
};

// The expressions: their heads, then all their moves in one run, which each head points into.
bool ReadExpressions(ByteReader& read, const Header& h, SkinModel& model, std::string& error)
{
    std::vector<std::uint32_t> firstMove(h.expressions);
    model.expressions.resize(h.expressions);
    for (std::uint32_t e = 0; e < h.expressions; ++e)
    {
        SkinExpression& expression = model.expressions[e];
        expression.name = read.Text(kNameBytes);
        firstMove[e] = read.U32();
        const std::uint32_t count = read.U32();
        expression.binary = read.U32() != 0;
        std::uint32_t overrides[3];
        for (std::uint32_t& o : overrides)
        {
            o = read.U32();
        }
        if (!RunInside(firstMove[e], count, h.moves) || overrides[0] > 2 || overrides[1] > 2 || overrides[2] > 2)
        {
            error = "expression " + expression.name + ": its moves outside the file or an override of its own";
            return false;
        }
        // None 0, Block 1, Blend 2: the cooker's OVERRIDES
        expression.overrideBlink = static_cast<ExpressionOverride>(overrides[0]);
        expression.overrideLookAt = static_cast<ExpressionOverride>(overrides[1]);
        expression.overrideMouth = static_cast<ExpressionOverride>(overrides[2]);
        expression.moves.resize(count);
    }
    std::vector<SkinMove> moves(h.moves);
    for (SkinMove& move : moves)
    {
        move.vertex = read.U32();
        ReadFloats(read, move.delta, 3);
        if (move.vertex >= h.vertices)
        {
            error = "an expression moves a vertex past the vertices";
            return false;
        }
    }
    for (std::uint32_t e = 0; e < h.expressions; ++e)
    {
        std::vector<SkinMove>& own = model.expressions[e].moves;
        std::copy(moves.begin() + firstMove[e], moves.begin() + firstMove[e] + own.size(), own.begin());
    }
    return true;
}

// The springs: their heads, then the joints of all of them, the colliders, and the colliders each one touches; the
// heads point into those runs. The joints of `model` are read already (a spring's joints must be a chain of them).
bool ReadSprings(ByteReader& read, const Header& h, SkinModel& model, std::string& error)
{
    struct Run
    {
        std::uint32_t first = 0;
        std::uint32_t count = 0;
    };
    std::vector<Run> jointRuns(h.springs);
    std::vector<Run> colliderRuns(h.springs);
    model.springs.resize(h.springs);
    for (std::uint32_t s = 0; s < h.springs; ++s)
    {
        SkinSpring& spring = model.springs[s];
        spring.name = read.Text(kNameBytes);
        spring.centre = static_cast<int>(read.U32());
        jointRuns[s].first = read.U32();
        jointRuns[s].count = read.U32();
        colliderRuns[s].first = read.U32();
        colliderRuns[s].count = read.U32();
        if (spring.centre < -1 || spring.centre >= static_cast<int>(h.joints) ||
            !RunInside(jointRuns[s].first, jointRuns[s].count, h.springJoints) ||
            !RunInside(colliderRuns[s].first, colliderRuns[s].count, h.touched))
        {
            error = "spring " + spring.name + ": its centre, joints or colliders outside the file";
            return false;
        }
    }
    std::vector<SkinSpringJoint> springJoints(h.springJoints);
    for (SkinSpringJoint& joint : springJoints)
    {
        const std::uint32_t index = read.U32();
        ReadFloats(read, joint.tail, 3);
        joint.hitRadius = read.F32();
        joint.stiffness = read.F32();
        joint.gravityPower = read.F32();
        ReadFloats(read, joint.gravityDir, 3);
        joint.drag = read.F32();
        if (index >= h.joints)
        {
            error = "a spring on joint " + std::to_string(index) + " of " + std::to_string(h.joints);
            return false;
        }
        joint.joint = static_cast<int>(index);
    }
    model.colliders.resize(h.colliders);
    for (SkinCollider& collider : model.colliders)
    {
        const std::uint32_t index = read.U32();
        const std::uint32_t shape = read.U32(); // 0 sphere, 1 capsule
        ReadFloats(read, collider.offset, 3);
        ReadFloats(read, collider.tail, 3);
        collider.radius = read.F32();
        if (index >= h.joints || shape > 1)
        {
            error = "a collider on joint " + std::to_string(index) + " or of shape " + std::to_string(shape);
            return false;
        }
        collider.joint = static_cast<int>(index);
        collider.capsule = shape == 1;
    }
    std::vector<int> touched(h.touched);
    for (int& c : touched)
    {
        c = static_cast<int>(read.U32());
        if (c < 0 || c >= static_cast<int>(h.colliders))
        {
            error = "a spring touches a collider the file does not have";
            return false;
        }
    }
    for (std::uint32_t s = 0; s < h.springs; ++s)
    {
        SkinSpring& spring = model.springs[s];
        spring.joints.assign(springJoints.begin() + jointRuns[s].first,
                             springJoints.begin() + jointRuns[s].first + jointRuns[s].count);
        spring.colliders.assign(touched.begin() + colliderRuns[s].first,
                                touched.begin() + colliderRuns[s].first + colliderRuns[s].count);
        // a chain: each joint the child of the one before it (the simulation swings parents first)
        for (std::size_t k = 1; k < spring.joints.size(); ++k)
        {
            if (model.joints[static_cast<std::size_t>(spring.joints[k].joint)].parent != spring.joints[k - 1].joint)
            {
                error = "spring " + spring.name + ": its joints are not a chain of parent and child";
                return false;
            }
        }
    }
    return true;
}

} // namespace

bool ParseSkinModel(const std::vector<std::uint8_t>& bytes, SkinModel& out, std::string& error)
{
    ByteReader read{bytes};
    char magic[4] = {};
    read.Raw(magic, sizeof(magic));
    const std::uint32_t version = read.U32();
    Header h;
    h.joints = read.U32();
    h.materials = read.U32();
    h.parts = read.U32();
    h.vertices = read.U32();
    h.indices = read.U32();
    const int faceJoint = static_cast<int>(read.U32());
    float faceCentre[3];
    ReadFloats(read, faceCentre, 3);
    h.expressions = read.U32();
    h.moves = read.U32();
    h.springs = read.U32();
    h.springJoints = read.U32();
    h.colliders = read.U32();
    h.touched = read.U32();
    SkinCage cage;
    cage.firstVertex = read.U32();
    cage.rows = read.U32();
    cage.columns = read.U32();
    cage.open = read.F32();
    if (!read.ok || std::memcmp(magic, "DLSK", 4) != 0 || version != kVersion)
    {
        error = "not a skin file of version 5 (cook it again: python tools/skin/cook.py)";
        return false;
    }
    if (h.joints == 0 || h.joints > static_cast<std::uint32_t>(kMaxJoints))
    {
        error = "joints: " + std::to_string(h.joints) + " (1 .. " + std::to_string(kMaxJoints) + ")";
        return false;
    }
    if (cage.rows > 1024 || cage.columns > 1024 || cage.firstVertex > h.vertices ||
        cage.rows * cage.columns > h.vertices - cage.firstVertex || !(cage.open >= 1.0f))
    {
        error = "a cage outside the vertices";
        return false;
    }
    if (faceJoint < -1 || faceJoint >= static_cast<int>(h.joints))
    {
        error = "the face on joint " + std::to_string(faceJoint) + " of " + std::to_string(h.joints);
        return false;
    }
    // the counts must fit the bytes before anything is allocated (a broken file must not ask for gigabytes)
    const std::uint64_t need = kHeaderBytes + kLookBytes + h.joints * (4ull + kNameBytes + 96) +
                               h.materials * static_cast<std::uint64_t>(kTextureBytes + kMaterialBytes + kToonBytes) +
                               h.parts * 12ull + h.vertices * static_cast<std::uint64_t>(sizeof(SkinnedVertex)) +
                               h.indices * 4ull + h.expressions * static_cast<std::uint64_t>(kExpressionBytes) +
                               h.moves * static_cast<std::uint64_t>(kMoveBytes) +
                               h.springs * static_cast<std::uint64_t>(kSpringBytes) +
                               h.springJoints * static_cast<std::uint64_t>(kSpringJointBytes) +
                               h.colliders * static_cast<std::uint64_t>(kColliderBytes) + h.touched * 4ull;
    if (need != bytes.size())
    {
        error = "the counts ask for " + std::to_string(need) + " bytes, the file has " + std::to_string(bytes.size());
        return false;
    }
    SkinModel model;
    model.cage = cage;
    model.face.joint = faceJoint;
    std::memcpy(model.face.centre, faceCentre, sizeof(faceCentre));
    // the look-at, right after the header
    const std::uint32_t lookType = read.U32();
    if (lookType > 2)
    {
        error = "a look-at of type " + std::to_string(lookType);
        return false;
    }
    model.lookAt.type = static_cast<LookAtType>(lookType); // None 0, Bone 1, Expression 2: the cooker's LOOK_*
    ReadFloats(read, model.lookAt.offset, 3);
    for (SkinRangeMap* map : {&model.lookAt.horizontalInner, &model.lookAt.horizontalOuter, &model.lookAt.verticalDown,
                              &model.lookAt.verticalUp})
    {
        map->inputMax = read.F32();
        map->outputScale = read.F32();
    }
    model.joints.resize(h.joints);
    for (std::uint32_t j = 0; j < h.joints; ++j)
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
    model.materials.resize(h.materials);
    model.toons.resize(h.materials);
    for (std::uint32_t m = 0; m < h.materials; ++m)
    {
        Material& material = model.materials[m];
        material.baseColorTexture = read.Text(kTextureBytes);
        ReadFloats(read, material.baseColorFactor, 4);
        const std::uint32_t alpha = read.U32(); // 0 opaque, 1 cutout, 2 blend, 3 blend and seen through the hair
        material.alphaMode = alpha == 0 ? AlphaMode::Opaque : (alpha == 1 ? AlphaMode::Cutout : AlphaMode::Blend);
        material.throughHair = alpha == 3;
        material.alphaCutoff = read.F32();
        material.doubleSided = read.U32() != 0;
        const std::uint32_t packed = read.U32(); // the shading, and the finish 8 bits up: 0, cloth, in a file cooked before it
        const std::uint32_t shading = packed & 0xffu;
        const std::uint32_t finish = packed >> 8;
        ReadToon(read, model.toons[m]);
        model.toons[m].blend = alpha >= 2;
        const int outline = model.toons[m].outlineWidthMode;
        if (alpha > 3 || shading > 2 || finish >= static_cast<std::uint32_t>(kFinishes) || outline < 0 || outline > 2)
        {
            error = "an alpha mode of " + std::to_string(alpha) + ", a shading of " + std::to_string(shading) + ", a finish of " + std::to_string(finish) +
                    " or an outline mode of " + std::to_string(outline);
            return false;
        }
        material.finish = static_cast<Finish>(finish);
        material.shading = static_cast<Shading>(shading); // Town 0, Character 1, Face 2: the cooker's numbers
    }
    model.parts.resize(h.parts);
    for (SkinPart& part : model.parts)
    {
        part.material = static_cast<int>(read.U32());
        part.firstIndex = read.U32();
        part.indexCount = read.U32();
        if (part.material < 0 || part.material >= static_cast<int>(h.materials) || part.firstIndex > h.indices ||
            part.indexCount > h.indices - part.firstIndex)
        {
            error = "a part outside the materials or the indices";
            return false;
        }
    }
    model.vertices.resize(h.vertices);
    read.Raw(model.vertices.data(), h.vertices * sizeof(SkinnedVertex));
    model.indices.resize(h.indices);
    read.Raw(model.indices.data(), h.indices * sizeof(std::uint32_t));
    if (!ReadExpressions(read, h, model, error) || !ReadSprings(read, h, model, error))
    {
        return false;
    }
    if (!read.ok)
    {
        error = "the file ends early";
        return false;
    }
    for (const SkinnedVertex& v : model.vertices)
    {
        for (int k = 0; k < 4; ++k)
        {
            if (v.joints[k] >= h.joints)
            {
                error = "a vertex on joint " + std::to_string(v.joints[k]) + " of " + std::to_string(h.joints);
                return false;
            }
        }
    }
    for (std::uint32_t index : model.indices)
    {
        if (index >= h.vertices)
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
        const float phase = 2.0f * kPi * seconds / kPeriod - kLag * static_cast<float>(depth[j]);
        turns[j] = RotationAxis(axis, amplitude * std::sin(phase));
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

int FindPart(const SkinModel& model, int joint)
{
    for (std::size_t p = 0; p < model.parts.size(); ++p)
    {
        const SkinPart& part = model.parts[p];
        for (std::uint32_t i = 0; i < part.indexCount; ++i)
        {
            const SkinnedVertex& v = model.vertices[model.indices[part.firstIndex + i]];
            for (int k = 0; k < 4; ++k)
            {
                if (v.weights[k] > 0 && v.joints[k] == joint)
                {
                    return static_cast<int>(p);
                }
            }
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
