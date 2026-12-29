// ModelsMeshes.cpp - the shapes and the occlusion map of the town on the GPU.
#include "render/ClosePieces.h"
#include "render/ModelsInternal.h"
#include "scene/TownEffects.h" // kSeaHalf: the size of the sea's grid

#include <algorithm>
#include <cstddef>
#include <utility>
#include <vector>

using Microsoft::WRL::ComPtr;
using namespace DirectX;

namespace dl
{

bool Models::CreateMeshes(int segments)
{
    return CreateGpuMesh(Shape::Cube, MakeCube()) && CreateGpuMesh(Shape::Sphere, MakeSphere(segments)) &&
           CreateGpuMesh(Shape::Cylinder, MakeCylinder(segments)) &&
           CreateGpuMesh(Shape::Torus, MakeTorus(segments, scene::kTorusMajor, scene::kTorusMinor)) &&
           CreateGpuMesh(Shape::SeaGrid, MakeSeaGrid(town::kSeaHalf));
}

// A mesh that never changes is IMMUTABLE: the GPU gets the data once and the CPU can never touch it again.
// The new buffers are made first and put in place only when both worked, so a failure keeps the old shape.
bool Models::CreateGpuMesh(Shape shape, const MeshData& data)
{
    static const char* const kNames[kShapeCount][2] = {
        {"Models.Cube.VB", "Models.Cube.IB"},
        {"Models.Sphere.VB", "Models.Sphere.IB"},
        {"Models.Cylinder.VB", "Models.Cylinder.IB"},
        {"Models.Torus.VB", "Models.Torus.IB"},
        {"Models.SeaGrid.VB", "Models.SeaGrid.IB"},
    };
    const auto index = static_cast<std::size_t>(shape);
    return FillGpuMesh(data, kNames[index][0], kNames[index][1], m_meshes[index]);
}

// The meshes of the things that are seen from close by. Without the file the game runs on: those things are not seen, and the log says why.
void Models::LoadClosePieces(const std::string& path)
{
    std::vector<MeshData> pieces;
    std::string error;
    m_pieces.clear();
    if (!ReadClosePieces(path, pieces, error))
    {
        DL_LOG_ERROR("Models", "%s", error.c_str());
        return;
    }
    std::size_t triangles = 0;
    for (const MeshData& piece : pieces)
    {
        m_pieces.emplace_back();
        if (!FillGpuMesh(piece, "Models.Piece.VB", "Models.Piece.IB", m_pieces.back()))
        {
            return;
        }
        triangles += piece.TriangleCount();
    }
    DL_LOG_INFO("Models", "%zu meshes of close things, %zu triangles", m_pieces.size(), triangles);
}

/// The mesh of an object: one of the shapes, or a thing that is seen from close by; none for a place that the file does not have.
const GpuMesh* Models::MeshOf(const scene::SceneObject& object) const
{
    if (object.piece < 0)
    {
        return &m_meshes[static_cast<std::size_t>(object.shape)];
    }
    return static_cast<std::size_t>(object.piece) < m_pieces.size() ? &m_pieces[static_cast<std::size_t>(object.piece)] : nullptr;
}

bool Models::FillGpuMesh(const MeshData& data, const char* vertexName, const char* indexName, GpuMesh& target)
{
    if (data.vertices.empty() || data.indices.empty())
    {
        DL_LOG_ERROR("Models", "a shape has no vertices");
        return false;
    }
    GpuMesh fresh;
    D3D11_BUFFER_DESC desc{};
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_VERTEX_BUFFER;
    desc.ByteWidth = static_cast<UINT>(data.vertices.size() * sizeof(MeshVertex));
    D3D11_SUBRESOURCE_DATA initial{};
    initial.pSysMem = data.vertices.data();
    HRESULT hr = m_device->CreateBuffer(&desc, &initial, &fresh.vertexBuffer);
    if (SUCCEEDED(hr))
    {
        desc.BindFlags = D3D11_BIND_INDEX_BUFFER;
        desc.ByteWidth = static_cast<UINT>(data.indices.size() * sizeof(std::uint32_t));
        initial.pSysMem = data.indices.data();
        hr = m_device->CreateBuffer(&desc, &initial, &fresh.indexBuffer);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "buffers of a shape failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    fresh.indexCount = static_cast<UINT>(data.indices.size());
    SetDebugName(fresh.vertexBuffer.Get(), vertexName);
    SetDebugName(fresh.indexBuffer.Get(), indexName);
    target = std::move(fresh);
    return true;
}

const LightingSet& Models::LightingOf(const scene::Scenery& scenery) const
{
    const int index = m_forcedLighting >= 0 ? m_forcedLighting : scenery.light;
    return index == kLightClear && m_stormNear > 0.0f ? m_stormComing : m_sets[static_cast<std::size_t>(index)];
}

void Models::SetStormNear(float part)
{
    m_stormNear = part > 0.0f ? std::min(part, 1.0f) : 0.0f; // (a NaN is 0)
    m_stormComing = MixLightingSets(m_sets[kLightClear], m_sets[kLightNight], m_stormNear);
}

float Models::LightsOutOf(const scene::Scenery& scenery) const
{
    if (scenery.light == kLightNoon)
    {
        return kLightsDay;
    }
    // the festival's lamps stay as they are when the storm's light comes over them (6.11); the night after has its own few lamps
    return scenery.light == kLightClear || scenery.state == scene::kStateFestival ? m_lightsOut : kLightsOn;
}

// A map of values as a texture with its whole chain of mips, straight from the file: BC4 (one channel, 8 bytes a block of 4 x 4: half a byte a texel) or
// BC5 (two of them) is what the GPU samples. UNORM, not _SRGB: the map holds values, not colours, and is read as they are. No map: one texel of `plain`.
void Models::MakeValueMap(const ArtMap& map, const std::uint8_t (&plain)[2], const char* name, ComPtr<ID3D11ShaderResourceView>& view)
{
    view.Reset();
    if (!m_device)
    {
        return;
    }
    std::vector<D3D11_SUBRESOURCE_DATA> data;
    for (const ArtMap::Level& level : map.levels)
    {
        data.push_back({map.file.data() + level.at, level.rowBytes, 0});
    }
    if (map.Empty())
    {
        data.push_back({plain, 2, 0});
    }
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = map.Empty() ? 1 : map.width;
    desc.Height = map.Empty() ? 1 : map.height;
    desc.MipLevels = static_cast<UINT>(data.size());
    desc.ArraySize = 1;
    desc.Format = map.Empty() ? DXGI_FORMAT_R8G8_UNORM : (map.channels == 2 ? DXGI_FORMAT_BC5_UNORM : DXGI_FORMAT_BC4_UNORM);
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
    ComPtr<ID3D11Texture2D> texture;
    HRESULT hr = m_device->CreateTexture2D(&desc, data.data(), &texture);
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(texture.Get(), nullptr, &view);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "%s (%u x %u) could not be made (0x%08X)", name, desc.Width, desc.Height, static_cast<unsigned>(hr));
        if (!map.Empty())
        {
            MakeValueMap({}, plain, name, view);
        }
        return;
    }
    SetDebugName(texture.Get(), name);
    DL_LOG_INFO("Models", "%s: %u x %u, %.1f MB with its mips", name, desc.Width, desc.Height, static_cast<double>(map.file.size()) / (1024.0 * 1024.0));
}

void Models::SetArtMap(const ArtMap& map)
{
    MakeValueMap(map, {255, 255}, "Models.Art.Map", m_artMap); // every point sees all the sky
}

void Models::SetRockMaps(const ArtMap& normal, const ArtMap& paint)
{
    MakeValueMap(normal, {128, 128}, "Models.Rock.Normal", m_rockNormal); // the normal of the mesh
    MakeValueMap(paint, {128, 255}, "Models.Rock.Paint", m_rockPaint);    // its own colour, all the sky
}

void Models::SetGround(const GroundMap& ground)
{
    m_groundMap.Reset();
    m_groundBuffer.Reset();
    if (!m_device || !ground.Valid())
    {
        return;
    }
    // the kinds and the brushes: R8G8_UINT, read with Load as whole numbers. Never filtered: between kind 2 and kind 4 a
    // filter would give 3, a kind that is not there; the shader weighs the four texels round a point itself.
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = static_cast<UINT>(ground.nx);
    desc.Height = static_cast<UINT>(ground.nz);
    desc.MipLevels = 1;
    desc.ArraySize = 1;
    desc.Format = DXGI_FORMAT_R8G8_UINT;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
    D3D11_SUBRESOURCE_DATA data{};
    data.pSysMem = ground.texels.data();
    data.SysMemPitch = 2u * static_cast<UINT>(ground.nx); // two bytes a texel; row 0 is the south row of the map (z0)
    ComPtr<ID3D11Texture2D> texture;
    HRESULT hr = m_device->CreateTexture2D(&desc, &data, &texture);
    ComPtr<ID3D11ShaderResourceView> view;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(texture.Get(), nullptr, &view);
    }
    // the colours (linear, as the vertex colours are) and the numbers, once
    GroundConstants constants{};
    for (int moment = 0; moment < 2; ++moment)
    {
        for (int k = 0; k < kGroundColours; ++k)
        {
            const float* srgb = ground.colour[moment][k];
            constants.colour[moment][k] =
                XMFLOAT4(batch_detail::SrgbToLinear(srgb[0]), batch_detail::SrgbToLinear(srgb[1]),
                         batch_detail::SrgbToLinear(srgb[2]), 0.0f);
        }
    }
    constants.place = XMFLOAT4(ground.x0, ground.z0, 1.0f / ground.texel, ground.texel);
    constants.size = XMFLOAT4(static_cast<float>(ground.nx), static_cast<float>(ground.nz), ground.blend, ground.brushWave);
    constants.slow = XMFLOAT4(ground.greyFrom, ground.greyTo, ground.scrubSize, ground.scrubShare);
    D3D11_BUFFER_DESC cb{};
    cb.ByteWidth = sizeof(GroundConstants);
    cb.Usage = D3D11_USAGE_IMMUTABLE;
    cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    D3D11_SUBRESOURCE_DATA cbData{};
    cbData.pSysMem = &constants;
    ComPtr<ID3D11Buffer> buffer;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateBuffer(&cb, &cbData, &buffer);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the map of the ground (%d x %d) could not be made (0x%08X)", ground.nx, ground.nz,
                     static_cast<unsigned>(hr));
        return;
    }
    SetDebugName(texture.Get(), "Models.Ground.Map");
    SetDebugName(buffer.Get(), "Models.Ground.CB");
    m_groundMap = view;
    m_groundBuffer = buffer;
    DL_LOG_INFO("Models", "map of the ground: %d x %d texels of %.2f m, %.1f MB", ground.nx, ground.nz,
                static_cast<double>(ground.texel), static_cast<double>(ground.texels.size()) / (1024.0 * 1024.0));
}

void Models::SetShore(const ShoreMap& shore)
{
    m_shoreMap.Reset();
    m_shoreByte = 0.0f;
    CreateSeaGlowResources(shore); // the glowing sea's energy lies over the map; without a map, or when it cannot be made, no glow
    if (!m_device || !shore.Valid())
    {
        return;
    }
    // red the distance from the coast, green from the island without its mole (render/ShoreMap.h IslandDistances)
    const std::vector<std::uint8_t> island = IslandDistances(shore);
    std::vector<std::uint8_t> texels;
    texels.reserve(2 * island.size());
    for (std::size_t i = 0; i < island.size(); ++i)
    {
        texels.push_back(shore.distances[i]);
        texels.push_back(island[i]);
    }
    // UNORM, read filtered: a distance between two texels is the mean of theirs, so the edge of a band is smooth
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = static_cast<UINT>(shore.nx);
    desc.Height = static_cast<UINT>(shore.nz);
    desc.MipLevels = 1;
    desc.ArraySize = 1;
    desc.Format = DXGI_FORMAT_R8G8_UNORM;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
    D3D11_SUBRESOURCE_DATA data{};
    data.pSysMem = texels.data();
    data.SysMemPitch = 2 * static_cast<UINT>(shore.nx); // two bytes a texel; row 0 is the south row of the map (z0)
    ComPtr<ID3D11Texture2D> texture;
    HRESULT hr = m_device->CreateTexture2D(&desc, &data, &texture);
    ComPtr<ID3D11ShaderResourceView> view;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(texture.Get(), nullptr, &view);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the map of the shore (%d x %d) could not be made (0x%08X): the shore does not glow", shore.nx,
                     shore.nz, static_cast<unsigned>(hr));
        return;
    }
    SetDebugName(texture.Get(), "Models.Shore.Map");
    m_shoreMap = view;
    m_shoreByte = 255.0f * shore.step;
    m_shorePlace = XMFLOAT4(shore.x0, shore.z0, 1.0f / (shore.texel * static_cast<float>(shore.nx)),
                            1.0f / (shore.texel * static_cast<float>(shore.nz)));
}

HRESULT Models::CreateFixedBuffers(const void* vertices, std::size_t vertexBytes, const std::vector<std::uint32_t>& indices, const char* name,
                                   ComPtr<ID3D11Buffer>& vertexBuffer, ComPtr<ID3D11Buffer>& indexBuffer)
{
    D3D11_BUFFER_DESC desc{};
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_VERTEX_BUFFER;
    desc.ByteWidth = static_cast<UINT>(vertexBytes);
    D3D11_SUBRESOURCE_DATA initial{};
    initial.pSysMem = vertices;
    HRESULT hr = m_device->CreateBuffer(&desc, &initial, &vertexBuffer);
    if (SUCCEEDED(hr))
    {
        desc.BindFlags = D3D11_BIND_INDEX_BUFFER;
        desc.ByteWidth = static_cast<UINT>(indices.size() * sizeof(std::uint32_t));
        initial.pSysMem = indices.data();
        hr = m_device->CreateBuffer(&desc, &initial, &indexBuffer);
    }
    SetDebugName(vertexBuffer.Get(), name);
    SetDebugName(indexBuffer.Get(), name);
    return hr;
}

} // namespace dl
