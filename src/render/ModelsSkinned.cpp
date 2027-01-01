// ModelsSkinned.cpp - the skinned models (render/SkinModel.h): their buffers, the joint palette and the pass that draws
// them with their materials, once in the picture and once in the shadow map; in the picture an MToon material is lit
// with its MToon values (cbuffer Toon, render/CharacterLook.h) and the game's outline is drawn round Nagi
// (shaders/character_pass.hlsli).
//
// WHY a constant buffer for the joint palette, not a structured buffer: 256 joints of three float4 rows are 12 KB,
// well inside the 64 KB a constant buffer may hold, so the palette needs no shader resource view, is written with the
// same Map / WRITE_DISCARD as every other cbuffer of Models, and is read as a plain array by the vertex shader. A
// structured buffer pays off past about 1300 joints, or to put many characters' palettes in one buffer for instanced
// draws; a handful of people, each drawn on its own, need neither.
#include "core/Finite.h"
#include "render/Culling.h"
#include "render/LegBend.h"
#include "render/ModelsInternal.h"
#include "render/OutlineHull.h"
#include "render/ShadowShape.h"

#include <algorithm>
#include <bit>
#include <cstring>
#include <filesystem>
#include <string>
#include <vector>

using Microsoft::WRL::ComPtr;
using namespace DirectX;

namespace dl
{

namespace
{

/// cbuffer Joints (shaders/character_pass.hlsli): three rows a joint, each a row of the skinning matrix written for
/// column vectors (row_major float3x4), so a joint is the TRANSPOSE of the row-vector Affine, its last column
/// dropped.
/// After the palette a uint4, the run of vertices a cloth moves (first, count, how wet the figure is, 1 for drops), and a float4, its span (the hem and
/// the top at rest, the share drawn, 1 in the picture), and a float4, the knees (LegBend.h: the bend of the left and the right one, their height
/// at rest, 0), and a float4, the boat it is on (its middle x, z, 1 when it is on one, 0).
constexpr std::size_t kJointRows = 3;
constexpr UINT kPaletteBytes = static_cast<UINT>(kMaxJoints * kJointRows * sizeof(XMFLOAT4));
constexpr UINT kJointBufferBytes = kPaletteBytes + 64;
static_assert(kPaletteBytes == 256 * 48, "cbuffer Joints: 256 joints of 48 bytes, then the cloth's run and span");
static_assert(kJointBufferBytes <= D3D11_REQ_CONSTANT_BUFFER_ELEMENT_COUNT * 16, "a constant buffer holds 64 KB");

/// Of the drawn shade of a face the shader reads the red alone (character_pass.hlsli FaceFalls), of the body's mask three numbers.
Texels MaskTexels(const Material& material)
{
    return material.shading == Shading::Face ? Texels::Red : Texels::Numbers;
}

/// Adds the files of all the pictures that AddSkinnedModel asks for; one may be there twice.
void AddPicturesOf(const SkinModel& model, std::vector<TextureCache::Wanted>& files)
{
    const auto add = [&files](const std::string& path, Texels texels = Texels::Colours)
    {
        if (!path.empty())
        {
            files.push_back({path, texels});
        }
    };
    const auto addBare = [&add](const std::string& path)
    {
        std::error_code unread;
        const std::string bare = BarePath(path);
        add(std::filesystem::exists(bare, unread) ? bare : std::string{});
    };
    for (const Material& material : model.materials)
    {
        add(material.baseColorTexture);
        addBare(material.baseColorTexture);
    }
    for (std::size_t m = 0; m < model.toons.size(); ++m)
    {
        const SkinToon& toon = model.toons[m];
        if (toon.mtoon)
        {
            addBare(toon.shadeTexture);
            for (const std::string* colour : {&toon.shadeTexture, &toon.emissiveTexture, &toon.matcapTexture})
            {
                add(*colour);
            }
            add(toon.normalTexture, Texels::Numbers);
            add(toon.outlineWidthTexture, Texels::Numbers);
            add(toon.maskTexture, MaskTexels(model.materials[m]));
        }
    }
}

} // namespace

void Models::PreparePictures(const std::vector<const SkinModel*>& figures)
{
    std::vector<TextureCache::Wanted> files;
    for (const SkinModel* figure : figures)
    {
        AddPicturesOf(*figure, files);
    }
    m_textures.Prepare(files);
}

bool Models::CreateSkinResources()
{
    D3D11_BUFFER_DESC cb{};
    cb.Usage = D3D11_USAGE_DYNAMIC;
    cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
    cb.ByteWidth = kJointBufferBytes;
    const HRESULT hr = m_device->CreateBuffer(&cb, nullptr, &m_jointBuffer);
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the joint constant buffer failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(m_jointBuffer.Get(), "Models.JointsCB");
    cb.ByteWidth = sizeof(ToonConstants);
    const HRESULT toon = m_device->CreateBuffer(&cb, nullptr, &m_toonBuffer);
    if (FAILED(toon))
    {
        DL_LOG_ERROR("Models", "the toon constant buffer failed (0x%08X)", static_cast<unsigned>(toon));
        return false;
    }
    SetDebugName(m_toonBuffer.Get(), "Models.ToonCB");
    return true;
}

// The face's moves: a float4 a vertex, all 0 (no expression) until SetSkinnedMoves; dynamic, as it is written whenever the face
// changes (a blink, a new face). Every model has one, so t13 is never read unbound.
bool Models::MakeMoves(GpuSkinned& model, std::size_t vertices, const char* name)
{
    const std::vector<float> still(vertices * 4, 0.0f);
    D3D11_BUFFER_DESC desc{};
    desc.Usage = D3D11_USAGE_DYNAMIC;
    desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
    desc.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
    desc.ByteWidth = static_cast<UINT>(still.size() * sizeof(float));
    D3D11_SUBRESOURCE_DATA initial{};
    initial.pSysMem = still.data();
    HRESULT hr = m_device->CreateBuffer(&desc, &initial, model.moves.ReleaseAndGetAddressOf());
    if (SUCCEEDED(hr))
    {
        D3D11_SHADER_RESOURCE_VIEW_DESC view{};
        view.Format = DXGI_FORMAT_R32G32B32A32_FLOAT;
        view.ViewDimension = D3D11_SRV_DIMENSION_BUFFER;
        view.Buffer.FirstElement = 0;
        view.Buffer.NumElements = static_cast<UINT>(vertices);
        hr = m_device->CreateShaderResourceView(model.moves.Get(), &view, model.movesView.ReleaseAndGetAddressOf());
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the face buffer of the skinned model %s failed (0x%08X)", name, static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(model.moves.Get(), name);
    return true;
}

int Models::CopySkinnedModel(int index)
{
    if (index < 0 || index >= static_cast<int>(m_skinnedModels.size()))
    {
        return -1;
    }
    GpuSkinned copy = m_skinnedModels[static_cast<std::size_t>(index)];
    D3D11_BUFFER_DESC desc{};
    copy.moves->GetDesc(&desc);
    copy.pendingMoves.clear();
    copy.movesChanged = false;
    copy.cloth.Reset();
    copy.clothView.Reset();
    copy.clothCount = 0;
    copy.pendingCloth.clear();
    copy.clothChanged = false;
    if (!MakeMoves(copy, desc.ByteWidth / (4 * sizeof(float)), "Models.Skinned.Copy"))
    {
        return -1;
    }
    m_skinnedModels.push_back(std::move(copy));
    return static_cast<int>(m_skinnedModels.size()) - 1;
}

void Models::SetSkinnedShown(int index, Shown shown)
{
    if (index >= 0 && index < static_cast<int>(m_skinnedModels.size()))
    {
        m_skinnedModels[static_cast<std::size_t>(index)].shown = shown;
    }
}

// Its buffers, the coarser triangles of its shadow and the face at rest.
bool Models::MakeSkinnedBuffers(GpuSkinned& added, const SkinModel& model, const SkinnedShape& shape, const char* name)
{
    D3D11_BUFFER_DESC desc{};
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_VERTEX_BUFFER;
    desc.ByteWidth = static_cast<UINT>(model.vertices.size() * sizeof(SkinnedVertex));
    D3D11_SUBRESOURCE_DATA initial{};
    initial.pSysMem = model.vertices.data();
    HRESULT hr = m_device->CreateBuffer(&desc, &initial, &added.vertexBuffer);
    if (SUCCEEDED(hr))
    {
        desc.ByteWidth = static_cast<UINT>(shape.ways.size() * sizeof(HullWay));
        initial.pSysMem = shape.ways.data();
        hr = m_device->CreateBuffer(&desc, &initial, &added.hullBuffer);
    }
    if (SUCCEEDED(hr))
    {
        desc.BindFlags = D3D11_BIND_INDEX_BUFFER;
        desc.ByteWidth = static_cast<UINT>(model.indices.size() * sizeof(std::uint32_t));
        initial.pSysMem = model.indices.data();
        hr = m_device->CreateBuffer(&desc, &initial, &added.indexBuffer);
    }
    const ShadowShape& shadow = shape.shadow;
    added.shadowParts = shadow.parts;
    if (SUCCEEDED(hr) && !shadow.indices.empty())
    {
        desc.ByteWidth = static_cast<UINT>(shadow.indices.size() * sizeof(std::uint32_t));
        initial.pSysMem = shadow.indices.data();
        hr = m_device->CreateBuffer(&desc, &initial, &added.shadowIndexBuffer);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the buffers of the skinned model %s failed (0x%08X)", name, static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(added.vertexBuffer.Get(), name);
    SetDebugName(added.indexBuffer.Get(), name);
    return MakeMoves(added, model.vertices.size(), name);
}

// The pictures of its materials. An MToon material also reads its toon textures (the normal map, the outline's width mask and the
// tights' mask as numbers, the others as colours); one that is missing or fails is a white texel, and its path is dropped so that the
// constants say "none" (MakeToonConstants).
void Models::GetSkinnedPictures(const SkinModel& model, const std::vector<int>& materials, const char* name)
{
    const auto bareOf = [this](const std::string& path) -> ID3D11ShaderResourceView*
    {
        const std::string bare = BarePath(path);
        std::error_code unread; // most pictures have none, which is no fault: asked for here, not by a failed read
        return !bare.empty() && std::filesystem::exists(bare, unread) ? m_textures.Get(bare) : nullptr;
    };
    for (std::size_t m = 0; m < model.materials.size(); ++m)
    {
        GpuMaterial& gpu = m_materials[static_cast<std::size_t>(materials[m])];
        const std::string& colour = model.materials[m].baseColorTexture;
        gpu.baseColor = colour.empty() ? nullptr : m_textures.Get(colour);
        gpu.baseColor = gpu.baseColor != nullptr ? gpu.baseColor : m_textures.White();
        gpu.bareColor = bareOf(colour);
        if (m >= model.toons.size() || !model.toons[m].mtoon)
        {
            continue;
        }
        gpu.toon = true;
        gpu.toonValues = model.toons[m];
        gpu.bareShade = bareOf(model.toons[m].shadeTexture); // VRoid's cloth names one picture for the lit and the shaded side
        SkinToon& t = gpu.toonValues;
        std::string* paths[kToonSlots] = {};
        paths[kToonShade] = &t.shadeTexture;
        paths[kToonNormal] = &t.normalTexture;
        paths[kToonEmissive] = &t.emissiveTexture;
        paths[kToonMatcap] = &t.matcapTexture;
        paths[kToonOutlineWidth] = &t.outlineWidthTexture;
        paths[kToonMask] = &t.maskTexture;
        for (std::size_t k = 0; k < kToonSlots; ++k)
        {
            const Texels texels = k == kToonMask                                 ? MaskTexels(model.materials[m])
                                  : k == kToonNormal || k == kToonOutlineWidth ? Texels::Numbers
                                                                               : Texels::Colours;
            ID3D11ShaderResourceView* view = paths[k]->empty() ? nullptr : m_textures.Get(*paths[k], texels);
            if (view == nullptr)
            {
                // a highlight painted on part of a surface (the hair's band) would cover all of it in the highlight's
                // colour, as a white texel stands in for the missing texture: a missing one takes its colour with it
                if (k == kToonEmissive && !paths[k]->empty())
                {
                    DL_LOG_WARN("Models", "%s: no highlight (%s could not be read)", name, paths[k]->c_str());
                    t.emissive[0] = t.emissive[1] = t.emissive[2] = 0.0f;
                }
                paths[k]->clear();
                view = m_textures.White();
            }
            gpu.toonTextures[k] = view;
        }
    }
}

int Models::AddSkinnedModel(const SkinModel& model, const char* name)
{
    if (!m_device || model.vertices.empty() || model.indices.empty() ||
        model.joints.size() > static_cast<std::size_t>(kMaxJoints))
    {
        DL_LOG_ERROR("Models", "the skinned model %s is empty or has too many joints", name);
        return -1;
    }
    GpuSkinned added;
    if (!MakeSkinnedBuffers(added, model, {OutlineWays(model), MakeShadowShape(model)}, name))
    {
        return -1;
    }
    DL_LOG_INFO("Models", "%s: %zu triangles", name, model.indices.size() / 3);
    const char* const legs[4] = {"leftUpperLeg", "leftLowerLeg", "rightUpperLeg", "rightLowerLeg"};
    for (std::size_t k = 0; k < 4; ++k)
    {
        added.legs[k] = FindJoint(model, legs[k]);
    }
    if (added.legs[1] >= 0)
    {
        // the joint's place at rest: the inverse bind matrix sends it to the origin (its turn is a rotation, so its transpose undoes it)
        const Affine& bind = model.joints[static_cast<std::size_t>(added.legs[1])].inverseBind;
        added.kneeHeight = -(bind.m[3][0] * bind.m[1][0] + bind.m[3][1] * bind.m[1][1] + bind.m[3][2] * bind.m[1][2]);
    }
    // its materials join the list of all materials; its parts keep their number there
    for (const Material& material : model.materials)
    {
        added.materials.push_back(AddMaterial(material));
    }
    GetSkinnedPictures(model, added.materials, name);
    for (SkinPart part : model.parts)
    {
        part.material = added.materials[static_cast<std::size_t>(part.material)]; // the reader checked the range
        added.parts.push_back(part);
        added.allToon = added.allToon && m_materials[static_cast<std::size_t>(part.material)].toon;
    }
    added.skin.assign(model.joints.size(), Affine{}); // at rest
    added.face = model.face;
    added.first = static_cast<int>(m_skinnedModels.size());
    m_skinnedModels.push_back(std::move(added));
    return static_cast<int>(m_skinnedModels.size()) - 1;
}

void Models::PutAwaySkinnedModel(int index, const SkinModel& model)
{
    if (index < 0 || index >= static_cast<int>(m_skinnedModels.size()) || !m_skinnedModels[static_cast<std::size_t>(index)].vertexBuffer)
    {
        return;
    }
    if (std::shared_ptr<const SkinnedShape>& shape = m_skinnedModels[static_cast<std::size_t>(index)].shape; !shape)
    {
        shape = std::make_shared<const SkinnedShape>(OutlineWays(model), MakeShadowShape(model));
    }
    for (GpuSkinned& seat : m_skinnedModels)
    {
        if (seat.first == index)
        {
            seat.vertexBuffer.Reset();
            seat.hullBuffer.Reset();
            seat.indexBuffer.Reset();
            seat.shadowIndexBuffer.Reset();
            seat.moves.Reset();
            seat.cloth.Reset();
            seat.movesView.Reset();
            seat.clothView.Reset();
            seat.clothCount = 0;
            seat.clothChanged = false;
        }
    }
    const auto viewsOf = [](GpuMaterial& gpu)
    {
        std::vector<ID3D11ShaderResourceView**> views{&gpu.baseColor, &gpu.bareColor, &gpu.bareShade};
        for (ID3D11ShaderResourceView*& toon : gpu.toonTextures)
        {
            views.push_back(&toon);
        }
        return views;
    };
    std::vector<ID3D11ShaderResourceView*> let;
    for (const int number : m_skinnedModels[static_cast<std::size_t>(index)].materials)
    {
        for (ID3D11ShaderResourceView** view : viewsOf(m_materials[static_cast<std::size_t>(number)]))
        {
            let.push_back(*view);
            *view = nullptr;
        }
    }
    std::sort(let.begin(), let.end());
    let.erase(std::unique(let.begin(), let.end()), let.end());
    for (GpuMaterial& gpu : m_materials) // the eyes and the skin of one are those of others too
    {
        for (ID3D11ShaderResourceView** view : viewsOf(gpu))
        {
            std::erase(let, *view);
        }
    }
    std::size_t bytes = 0;
    for (ID3D11ShaderResourceView* view : let)
    {
        bytes += m_textures.PutAway(view);
    }
    DL_LOG_INFO("Models", "skinned model %d put away: %.1f MB of pictures", index, static_cast<double>(bytes) / (1024.0 * 1024.0));
}

bool Models::TakeOutSkinnedModel(int index, const SkinModel& model)
{
    if (index < 0 || index >= static_cast<int>(m_skinnedModels.size()))
    {
        return false;
    }
    GpuSkinned& first = m_skinnedModels[static_cast<std::size_t>(index)];
    if (first.vertexBuffer || !first.shape)
    {
        return first.vertexBuffer != nullptr;
    }
    constexpr const char* kName = "Models.Skinned.TakenOut";
    bool made = MakeSkinnedBuffers(first, model, *first.shape, kName);
    for (GpuSkinned& copy : m_skinnedModels)
    {
        if (made && copy.first == index)
        {
            copy.vertexBuffer = first.vertexBuffer;
            copy.hullBuffer = first.hullBuffer;
            copy.indexBuffer = first.indexBuffer;
            copy.shadowIndexBuffer = first.shadowIndexBuffer;
            made = copy.moves != nullptr || MakeMoves(copy, model.vertices.size(), kName);
            copy.movesChanged = !copy.pendingMoves.empty(); // the face it had
        }
    }
    if (!made)
    {
        PutAwaySkinnedModel(index, model);
        first.vertexBuffer.Reset(); // when not even that was made, nothing was there to put away
        return false;
    }
    GetSkinnedPictures(model, first.materials, kName);
    return true;
}

void Models::HideSkinnedPart(int index, int part)
{
    if (index >= 0 && index < static_cast<int>(m_skinnedModels.size()))
    {
        GpuSkinned& model = m_skinnedModels[static_cast<std::size_t>(index)];
        model.hiddenPart = part;
        for (const SkinPart& worn : model.parts)
        {
            m_materials[static_cast<std::size_t>(worn.material)].bare = part >= 0;
        }
    }
}

// Once for each figure: what goes wrong comes back in every frame.
void Models::SayUnfit(GpuSkinned& model, int index, const char* what)
{
    if (!model.unfit)
    {
        model.unfit = true;
        DL_LOG_ERROR("Models", "the %s of the skinned model %d is no number: the last one is drawn", what, index);
    }
}

void Models::SetSkinnedPose(int index, const XMFLOAT3& position, float yaw, unsigned states,
                            const std::vector<Affine>& skin)
{
    if (index < 0 || index >= static_cast<int>(m_skinnedModels.size()))
    {
        return;
    }
    GpuSkinned& model = m_skinnedModels[static_cast<std::size_t>(index)];
    const float place[4] = {position.x, position.y, position.z, yaw};
    if (!FitToDraw(place, 4) || (!skin.empty() && !FitToDraw(&skin.front().m[0][0], skin.size() * (sizeof(Affine) / sizeof(float)))))
    {
        SayUnfit(model, index, "pose"); // it stands as it was last drawn
        return;
    }
    model.position = position;
    model.yaw = yaw;
    model.states = states;
    if (skin.size() == model.skin.size())
    {
        model.skin = skin;
    }
}

void Models::SetSkinnedMoves(int index, const std::vector<float>& moves)
{
    if (index < 0 || index >= static_cast<int>(m_skinnedModels.size()))
    {
        return;
    }
    GpuSkinned& model = m_skinnedModels[static_cast<std::size_t>(index)];
    if (!model.moves)
    {
        return; // put away
    }
    D3D11_BUFFER_DESC desc{};
    model.moves->GetDesc(&desc);
    if (moves.size() * sizeof(float) != desc.ByteWidth)
    {
        return;
    }
    model.pendingMoves = moves;
    model.movesChanged = true;
}

void Models::SetSkinnedSeen(int index, float share)
{
    if (index >= 0 && index < static_cast<int>(m_skinnedModels.size()))
    {
        m_skinnedModels[static_cast<std::size_t>(index)].seen = std::clamp(share, 0.0f, 1.0f);
    }
}

void Models::SetSkinnedRide(int index, bool rides, float x, float z)
{
    if (index >= 0 && index < static_cast<int>(m_skinnedModels.size()))
    {
        GpuSkinned& model = m_skinnedModels[static_cast<std::size_t>(index)];
        model.rides = rides;
        model.boat[0] = x;
        model.boat[1] = z;
    }
}

void Models::SetSkinnedWet(int index, float wet, float before)
{
    if (index >= 0 && index < static_cast<int>(m_skinnedModels.size()))
    {
        GpuSkinned& model = m_skinnedModels[static_cast<std::size_t>(index)];
        model.wet = std::clamp(wet, 0.0f, 1.0f);
        model.wetBefore = std::clamp(before, 0.0f, 1.0f);
    }
}

float Models::RainOnFigures(const scene::Scenery& scenery) const
{
    const bool plain = m_debugView == kDebugViewPlain || !(m_lighting.style > 0.0f);
    return RainAmount(m_rain, LightingOf(scenery).rain, plain) * m_characterLook.wet.amount;
}

void Models::SetSkinnedOutline(int index, bool drawn)
{
    if (index >= 0 && index < static_cast<int>(m_skinnedModels.size()))
    {
        m_skinnedModels[static_cast<std::size_t>(index)].outlined = drawn;
    }
}

void Models::SetSkinnedClothSpan(int index, const std::vector<float>& rest)
{
    if (index < 0 || index >= static_cast<int>(m_skinnedModels.size()) || rest.empty())
    {
        return;
    }
    float(&span)[2] = m_skinnedModels[static_cast<std::size_t>(index)].clothSpan;
    span[0] = span[1] = rest[1];
    for (std::size_t i = 1; i < rest.size(); i += 3)
    {
        span[0] = std::min(span[0], rest[i]);
        span[1] = std::max(span[1], rest[i]);
    }
}

void Models::SetSkinnedCloth(int index, std::uint32_t first, std::uint32_t count, const std::vector<float>& drawn)
{
    if (index < 0 || index >= static_cast<int>(m_skinnedModels.size()) || count == 0 || drawn.size() != 8u * count)
    {
        return;
    }
    GpuSkinned& model = m_skinnedModels[static_cast<std::size_t>(index)];
    if (!FitToDraw(drawn.data(), drawn.size()))
    {
        SayUnfit(model, index, "cloth");
        return;
    }
    if (!model.cloth)
    {
        // dynamic, as it is written every frame; made at the first call, so a model without cloth has none
        D3D11_BUFFER_DESC desc{};
        desc.Usage = D3D11_USAGE_DYNAMIC;
        desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
        desc.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
        desc.ByteWidth = static_cast<UINT>(drawn.size() * sizeof(float));
        D3D11_SUBRESOURCE_DATA initial{};
        initial.pSysMem = drawn.data();
        HRESULT hr = m_device->CreateBuffer(&desc, &initial, &model.cloth);
        if (SUCCEEDED(hr))
        {
            D3D11_SHADER_RESOURCE_VIEW_DESC view{};
            view.Format = DXGI_FORMAT_R32G32B32A32_FLOAT;
            view.ViewDimension = D3D11_SRV_DIMENSION_BUFFER;
            view.Buffer.NumElements = 2 * count;
            hr = m_device->CreateShaderResourceView(model.cloth.Get(), &view, &model.clothView);
        }
        if (FAILED(hr))
        {
            DL_LOG_ERROR("Models", "the cloth buffer failed (0x%08X)", static_cast<unsigned>(hr));
            model.cloth.Reset();
            return;
        }
        SetDebugName(model.cloth.Get(), "Models.Skinned.Cloth");
        model.clothFirst = first;
        model.clothCount = count;
        return;
    }
    if (first != model.clothFirst || count != model.clothCount)
    {
        return;
    }
    model.pendingCloth = drawn;
    model.clothChanged = true;
}

bool Models::BindToon(ID3D11DeviceContext* context, std::size_t index, const LightingSet& light, float outlinePerMetre)
{
    const GpuMaterial& gpu = m_materials[index];
    const ToonConstants constants =
        MakeToonConstants(gpu.toonValues, gpu.material.shading, m_characterLook, light, outlinePerMetre, gpu.material.finish);
    D3D11_MAPPED_SUBRESOURCE map{};
    if (FAILED(context->Map(m_toonBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &map)))
    {
        return false;
    }
    std::memcpy(map.pData, &constants, sizeof(constants));
    context->Unmap(m_toonBuffer.Get(), 0);
    std::array<ID3D11ShaderResourceView*, kToonSlots> textures = gpu.toonTextures;
    if (gpu.bare && gpu.bareShade != nullptr)
    {
        textures[kToonShade] = gpu.bareShade;
    }
    context->PSSetShaderResources(8, static_cast<UINT>(kToonMask), textures.data()); // t8 .. t12
    context->PSSetShaderResources(14, 1, &gpu.toonTextures[kToonMask]);
    return true;
}

// The blended parts of a figure, the eyes and the brows, over its opaque parts, in the order of the file (the white, the
// iris, the highlight on it). Then the parts named throughHair once more, faintly and pulled toward the eye in front of
// the fringe (VSThroughHair): the brows stay readable under the hair, as they are drawn by hand.
void Models::DrawBlendedParts(ID3D11DeviceContext* context, const GpuSkinned& model, const FaceFrame& face,
                              const LightingSet& light, float outlinePerMetre, int& counter)
{
    context->OMSetDepthStencilState(m_layerDepth.Get(), 0);
    for (const bool throughHair : {false, true})
    {
        context->VSSetShader(throughHair ? m_shaders.throughHairVS.Get() : m_shaders.skinnedVS.Get(), nullptr, 0);
        for (const SkinPart& part : model.parts)
        {
            const std::size_t index = static_cast<std::size_t>(part.material);
            const GpuMaterial& gpu = m_materials[index];
            if (model.Hides(part) || gpu.material.alphaMode != AlphaMode::Blend || (throughHair && !gpu.material.throughHair))
            {
                continue;
            }
            if (!BindMaterial(context, index, false, face) || (gpu.toon && !BindToon(context, index, light, outlinePerMetre)))
            {
                break;
            }
            context->DrawIndexed(part.indexCount, part.firstIndex, 0);
            ++counter;
        }
    }
    context->VSSetShader(m_shaders.skinnedVS.Get(), nullptr, 0);
    context->OMSetDepthStencilState(m_depthState.Get(), 0);
}

// The face and the cloth as last set, once, before the first pass that draws the model.
void Models::UploadPendingMoves(ID3D11DeviceContext* context, GpuSkinned& model)
{
    if (model.movesChanged)
    {
        D3D11_MAPPED_SUBRESOURCE moves{};
        if (SUCCEEDED(context->Map(model.moves.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &moves)))
        {
            std::memcpy(moves.pData, model.pendingMoves.data(), model.pendingMoves.size() * sizeof(float));
            context->Unmap(model.moves.Get(), 0);
            model.movesChanged = false;
        }
    }
    ID3D11ShaderResourceView* movesView = model.movesView.Get();
    context->VSSetShaderResources(13, 1, &movesView);
    // a model without a cloth binds nothing, and its run of 0 reads none
    if (model.clothChanged)
    {
        D3D11_MAPPED_SUBRESOURCE cloth{};
        if (SUCCEEDED(context->Map(model.cloth.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &cloth)))
        {
            std::memcpy(cloth.pData, model.pendingCloth.data(), model.pendingCloth.size() * sizeof(float));
            context->Unmap(model.cloth.Get(), 0);
            model.clothChanged = false;
        }
    }
    ID3D11ShaderResourceView* clothView = model.clothView.Get();
    context->VSSetShaderResources(15, 1, &clothView);
}

// The pose into cbuffer Joints. False when it cannot be written.
bool Models::WritePalette(ID3D11DeviceContext* context, const GpuSkinned& model, float wet, bool shadow)
{
    D3D11_MAPPED_SUBRESOURCE map{};
    if (FAILED(context->Map(m_jointBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &map)))
    {
        return false;
    }
    // only the joints of the model are written; the rest of the discarded buffer is never read (the reader checked
    // that every vertex names a joint of its model)
    float* rows = static_cast<float*>(map.pData);
    for (const Affine& joint : model.skin)
    {
        for (std::size_t r = 0; r < kJointRows; ++r)
        {
            *rows++ = joint.m[0][r];
            *rows++ = joint.m[1][r];
            *rows++ = joint.m[2][r];
            *rows++ = joint.m[3][r];
        }
    }
    std::uint32_t* run = reinterpret_cast<std::uint32_t*>(static_cast<std::uint8_t*>(map.pData) + kPaletteBytes);
    run[0] = model.clothFirst;
    run[1] = model.clothView ? model.clothCount : 0u;
    run[2] = std::bit_cast<std::uint32_t>(wet);
    run[3] = m_characterLook.wet.beads ? 1u : 0u;
    float* span = reinterpret_cast<float*>(run + 4);
    span[0] = model.clothSpan[0];
    span[1] = model.clothSpan[1];
    span[2] = m_samples > 1 ? 1.0f : model.seen; // more samples: m_figureSamples
    span[3] = shadow ? 0.0f : 1.0f; // the body gives way to the skirt in the picture alone
    float* knees = span + 4;
    for (std::size_t side = 0; side < 2; ++side)
    {
        const int thigh = model.legs[2 * side];
        const int shin = model.legs[2 * side + 1];
        knees[side] = thigh < 0 || shin < 0 ? 0.0f : KneeBend(model.skin[static_cast<std::size_t>(thigh)], model.skin[static_cast<std::size_t>(shin)]);
    }
    knees[2] = model.kneeHeight;
    knees[3] = 0.0f;
    float* boat = knees + 4;
    boat[0] = model.boat[0];
    boat[1] = model.boat[1];
    boat[2] = model.rides ? 1.0f : 0.0f;
    boat[3] = 0.0f;
    context->Unmap(m_jointBuffer.Get(), 0);
    return true;
}

// The face in the world, for the light on it; a model without a face keeps the default.
FaceFrame Models::FaceFrameOf(const GpuSkinned& model, const XMMATRIX& world)
{
    // the centre of the face's sphere: where the head has taken it (model space), then into the world
    FaceFrame face;
    float posed[3];
    if (FaceCentre(model.face, model.skin, posed))
    {
        XMStoreFloat3(&face.centre, XMVector3TransformCoord(XMVectorSet(posed[0], posed[1], posed[2], 1.0f), world));
        // the head's turn from its rest (rows: where x, y and z of the model at rest went), then the model's
        const Affine& head = model.skin[static_cast<std::size_t>(model.face.joint)];
        const auto turned = [&](int row)
        { return XMVector3Normalize(XMVector3TransformNormal(XMVectorSet(head.m[row][0], head.m[row][1], head.m[row][2], 0.0f), world)); };
        XMStoreFloat3(&face.side, turned(0));
        XMStoreFloat3(&face.ahead, turned(2));
    }
    return face;
}

void Models::DrawOpaqueParts(ID3D11DeviceContext* context, const GpuSkinned& model, const FaceFrame& face, bool shadow,
                             const LightingSet& light, float outlinePerMetre, int& counter)
{
    for (std::size_t i = 0; i < model.parts.size(); ++i)
    {
        const SkinPart& part = model.parts[i];
        const SkinPart& drawn = shadow ? model.shadowParts[i] : part; // the same part, coarser
        const std::size_t material = static_cast<std::size_t>(part.material);
        if (model.Hides(part) || drawn.indexCount == 0 || m_materials[material].material.alphaMode == AlphaMode::Blend)
        {
            continue; // after the opaque parts (DrawBlendedParts); the eyes and the brows cast no shadow of their own
        }
        if (!BindMaterial(context, material, shadow, face) ||
            (!shadow && m_materials[material].toon && !BindToon(context, material, light, outlinePerMetre)))
        {
            break;
        }
        context->DrawIndexed(drawn.indexCount, drawn.firstIndex, 0);
        ++counter;
    }
}

// The outline: the parts that DrawsOutline names drawn again by VSOutline, pushed out along their ways (render/OutlineHull.h), with the front
// faces culled, so only the back of that larger copy shows, round the figure where the figure does not cover it.
void Models::DrawOutline(ID3D11DeviceContext* context, const GpuSkinned& model, const FaceFrame& face, const LightingSet& light, float outlinePerMetre,
                         int& counter)
{
    context->VSSetShader(m_shaders.outlineVS.Get(), nullptr, 0);
    for (const SkinPart& part : model.parts)
    {
        const std::size_t material = static_cast<std::size_t>(part.material);
        const GpuMaterial& gpu = m_materials[material];
        if (model.Hides(part) || !gpu.toon || !DrawsOutline(gpu.toonValues, gpu.material.shading))
        {
            continue;
        }
        if (!BindMaterial(context, material, false, face) || !BindToon(context, material, light, outlinePerMetre))
        {
            break;
        }
        context->RSSetState(m_backFaceState.Get());
        context->PSSetShader(m_shaders.outlinePS.Get(), nullptr, 0);
        ID3D11ShaderResourceView* widthMask = gpu.toonTextures[kToonOutlineWidth];
        context->VSSetShaderResources(12, 1, &widthMask);
        context->DrawIndexed(part.indexCount, part.firstIndex, 0);
        ++counter;
    }
    context->VSSetShader(m_shaders.skinnedVS.Get(), nullptr, 0);
}

// Every skinned model of this moment: its palette into cbuffer Joints and its world matrix into cbuffer Object once,
// then one draw a part with the part's material (BindMaterial: the same state as the material models, so a skinned
// cutout part casts the shadow of its cut too; an MToon part also its cbuffer Toon). In the picture the blended parts and
// the outline follow.
void Models::DrawSkinnedModels(ID3D11DeviceContext* context, const Picture& picture, const Frustum& frustum, bool shadow, int& counter)
{
    if (m_skinnedModels.empty() || !m_shaders.skinnedVS || !m_shaders.skinnedLayout)
    {
        return;
    }
    const GpuScope figureTime(m_timer, context, GpuTimer::kFigures);
    context->IASetInputLayout(m_shaders.skinnedLayout.Get());
    context->VSSetShader(m_shaders.skinnedVS.Get(), nullptr, 0);
    ID3D11Buffer* jointBuffer = m_jointBuffer.Get();
    context->VSSetConstantBuffers(5, 1, &jointBuffer);
    context->PSSetConstantBuffers(5, 1, &jointBuffer);
    ID3D11Buffer* materialBuffer = m_materialBuffer.Get();
    context->PSSetConstantBuffers(4, 1, &materialBuffer);
    ID3D11SamplerState* sampler = m_colourSampler.Get();
    context->PSSetSamplers(3, 1, &sampler);
    ID3D11Buffer* toonBuffer = m_toonBuffer.Get();
    context->PSSetConstantBuffers(7, 1, &toonBuffer);
    context->VSSetConstantBuffers(7, 1, &toonBuffer); // VSSkinned asks it which material the skirt covers
    // the outline: its width in this picture (from the projection's y scale), read by VSOutline with its width mask
    const LightingSet& light = LightingOf(picture.scenery);
    const float outlinePerMetre =
        OutlinePerMetre(m_characterLook.outlinePixels, XMVectorGetY(picture.projection.r[1]));
    // none in the shadow pass, the wireframe, or at outline_px 0 (a hull of no width would only fight the figure)
    const bool outline =
        !shadow && !m_wireframe && m_shaders.outlineVS && m_shaders.outlinePS && outlinePerMetre > 0.0f;
    if (outline)
    {
        context->VSSetSamplers(3, 1, &sampler);
    }
    for (GpuSkinned& model : m_skinnedModels)
    {
        const bool lifted = model.rides && m_surge > 0.0f; // by metres, in the vertex shader: its position does not say where it is
        if (!model.vertexBuffer || (model.states & picture.stateBit) == 0 || (model.shown == Shown::InPhotos) != m_inPhoto ||
            (!lifted && FigureOutside(frustum, model.position.x, model.position.y, model.position.z)))
        {
            continue;
        }
        // seen in part: the same samples of every pixel for all its parts, an even veil through which nothing inside it shows. WHY not SV_Coverage from the
        // shader: writing it turns the alpha-to-coverage of the cut-out clothes off, and their holes are filled with black
        const int left = shadow || m_samples < 2 ? 32 : static_cast<int>(model.seen * static_cast<float>(m_samples) + 0.5f);
        if (left == 0)
        {
            continue;
        }
        m_figureSamples = left >= 32 || left >= static_cast<int>(m_samples) ? 0xffffffffu : (1u << left) - 1u;
        UploadPendingMoves(context, model);
        if (!WritePalette(context, model, picture.scenery == Target() ? model.wet : model.wetBefore, shadow))
        {
            continue;
        }
        const XMMATRIX world =
            XMMatrixRotationY(model.yaw) * XMMatrixTranslation(model.position.x, model.position.y, model.position.z);
        // the colour is the texture's (times the factor), not the city's (a = 0), a little shine and no glow: as the
        // material models
        if (!WriteObject(context, world, XMFLOAT4(1.0f, 1.0f, 1.0f, 0.0f), XMFLOAT4(0.0f, 0.15f, 24.0f, 0.0f)))
        {
            continue;
        }
        if (!shadow)
        {
            // PSTextured, a plain part, asks a lamp up to its whole range and kTorchLift more (scenelight.hlsli LampsAt)
            const float middle[3] = {model.position.x, model.position.y + kFigureMiddle, model.position.z};
            const LampBatch reaching = LampsNear(m_lamps, middle, kFigureRadius, model.allToon ? LampPool() : 1.0f, model.allToon ? 0.0f : kTorchLift);
            UploadLamps(context, picture, lifted ? m_lamps : reaching);
        }
        const FaceFrame face = FaceFrameOf(model, world);
        ID3D11Buffer* vertexBuffers[2] = {model.vertexBuffer.Get(), model.hullBuffer.Get()};
        const UINT strides[2] = {sizeof(SkinnedVertex), sizeof(HullWay)};
        const UINT offsets[2] = {0, 0};
        context->IASetVertexBuffers(0, 2, vertexBuffers, strides, offsets);
        context->IASetIndexBuffer(shadow ? model.shadowIndexBuffer.Get() : model.indexBuffer.Get(), DXGI_FORMAT_R32_UINT, 0);
        DrawOpaqueParts(context, model, face, shadow, light, outlinePerMetre, counter);
        if (!shadow)
        {
            DrawBlendedParts(context, model, face, light, outlinePerMetre, counter);
        }
        if (outline && model.outlined)
        {
            DrawOutline(context, model, face, light, outlinePerMetre, counter);
        }
    }
    m_figureSamples = 0xffffffffu;
    if (!shadow)
    {
        UploadLamps(context, picture, m_lamps); // all of them again, for the glass and the water that follow
    }
    RestoreObjectPipeline(context, shadow);
}

} // namespace dl
