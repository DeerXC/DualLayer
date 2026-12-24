// ModelsMeshes.cpp - the shapes, the baked town and its occlusion map on the GPU.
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
    const auto index = static_cast<std::size_t>(shape);
    SetDebugName(fresh.vertexBuffer.Get(), kNames[index][0]);
    SetDebugName(fresh.indexBuffer.Get(), kNames[index][1]);
    m_meshes[index] = std::move(fresh);
    return true;
}

const LightingSet& Models::LightingOf(const scene::Scenery& scenery) const
{
    const int index = m_forcedLighting >= 0 ? m_forcedLighting : scenery.light;
    return m_sets[static_cast<std::size_t>(index)];
}

float Models::LightsOutOf(const scene::Scenery& scenery) const
{
    // the festival's lamps stay as they are when the storm's light comes over them (6.11); the night after has its own few lamps
    return &LightingOf(scenery) == &m_sets[kLightClear] || scenery.state == scene::kStateFestival ? m_lightsOut : kLightsOn;
}

// The baked town straight onto the GPU: sorted into squares, uploaded, and let go. Only its squares are kept (the
// ranges and boxes the passes cull with); a lost device runs Gpu::Init again, which bakes the town again, so a copy
// kept here would only hold the memory.
bool Models::SetStaticTown(BatchMesh mesh, float cellSize)
{
    return UploadTown(mesh, cellSize, m_batch, "static batch");
}

bool Models::SetStateProps(int state, BatchMesh mesh, float cellSize)
{
    if (state < 0 || state >= scene::kStateCount)
    {
        return false;
    }
    static const char* const kNames[scene::kStateCount] = {"props of the evening", "props of the storm night",
                                                           "props of noon", "props of the festival night"};
    return UploadTown(mesh, cellSize, m_stateBatches[static_cast<std::size_t>(state)], kNames[state]);
}

bool Models::UploadTown(BatchMesh& mesh, float cellSize, GpuMesh& target, const char* what)
{
    m_coverMap.Reset(); // another town: what stands over the ground is drawn again (DrawCoverMap)
    m_coverTarget.Reset();
    m_coverBits = 0;
    SortIntoCells(mesh, cellSize);
    if (!m_device || !UploadBatch(mesh, target, "Models.Batch.VB", "Models.Batch.IB"))
    {
        return false;
    }
    target.slim = FindSlim(mesh);
    // the bytes on the GPU, so that a change of the town or of the vertex is judged by its memory (tools/perf.ps1)
    const double megabytes = static_cast<double>(mesh.vertices.size() * sizeof(BatchVertex) +
                                                 mesh.indices.size() * sizeof(std::uint32_t)) /
                             (1024.0 * 1024.0);
    DL_LOG_INFO("Models", "%s: %d polygons, %zu triangles, %zu vertices, %.1f MB, in %zu cells, %zu slim things", what, mesh.objects,
                mesh.indices.size() / 3, mesh.vertices.size(), megabytes, mesh.cells.size(), target.slim.size());
    return true;
}

void Models::SetArtMap(const Image& image)
{
    if (!m_device)
    {
        return;
    }
    // The map is grey: only the red channel is kept, then compressed to BC4 (CreateArtMap): 8192 x 8192 is 32 MB, 43 MB
    // with its mips, against 85 MB as R8 and 341 MB as RGBA.
    std::vector<std::uint8_t> grey(static_cast<std::size_t>(image.width) * image.height);
    for (std::size_t i = 0; i < grey.size(); ++i)
    {
        grey[i] = image.rgba[i * 4];
    }
    const std::uint8_t white = 255;
    if (image.Empty() || !CreateArtMap(grey.data(), image.width, image.height))
    {
        CreateArtMap(&white, 1, 1); // no map: every point sees all the sky
    }
}

namespace
{
// One 4 x 4 block of BC4 (8 bytes): the block's highest and lowest value, then a 3-bit index per texel (row by row, from
// the lowest bit) into the eight values the GPU spreads between them. With the highest first (red0 > red1) index 0 is the
// highest, 1 the lowest and 2 to 7 the six between, from the highest down: index 2 is (6 hi + lo) / 7.
void EncodeBc4Block(const std::uint8_t texels[16], std::uint8_t out[8])
{
    std::uint8_t lo = 255;
    std::uint8_t hi = 0;
    for (int i = 0; i < 16; ++i)
    {
        lo = std::min(lo, texels[i]);
        hi = std::max(hi, texels[i]);
    }
    out[0] = hi;
    out[1] = lo;
    std::uint64_t bits = 0;
    if (hi > lo)
    {
        const int range = hi - lo;
        for (int i = 0; i < 16; ++i)
        {
            const int step = ((texels[i] - lo) * 7 + range / 2) / range; // 0 the lowest .. 7 the highest, the nearest
            const int index = step == 7 ? 0 : step == 0 ? 1 : 8 - step;
            bits |= static_cast<std::uint64_t>(index) << (3 * i);
        }
    }
    for (int k = 0; k < 6; ++k)
    {
        out[2 + k] = static_cast<std::uint8_t>(bits >> (8 * k));
    }
}

// A level of the map as BC4: blocks of 4 x 4 row by row; a level smaller than a block repeats its edge texels.
std::vector<std::uint8_t> EncodeBc4(const std::vector<std::uint8_t>& grey, UINT width, UINT height)
{
    const UINT bw = (width + 3) / 4;
    const UINT bh = (height + 3) / 4;
    std::vector<std::uint8_t> out(static_cast<std::size_t>(bw) * bh * 8);
    std::uint8_t texels[16];
    for (UINT by = 0; by < bh; ++by)
    {
        for (UINT bx = 0; bx < bw; ++bx)
        {
            for (UINT y = 0; y < 4; ++y)
            {
                for (UINT x = 0; x < 4; ++x)
                {
                    const UINT px = std::min(bx * 4 + x, width - 1);
                    const UINT py = std::min(by * 4 + y, height - 1);
                    texels[y * 4 + x] = grey[static_cast<std::size_t>(py) * width + px];
                }
            }
            EncodeBc4Block(texels, &out[(static_cast<std::size_t>(by) * bw + bx) * 8]);
        }
    }
    return out;
}

// The next level of the mip chain: each texel the mean of the 2 x 2 under it (of an odd length the last row or column is left out; a length of 1 is read twice).
std::vector<std::uint8_t> HalveGrey(const std::vector<std::uint8_t>& grey, UINT width, UINT height, UINT nw, UINT nh)
{
    std::vector<std::uint8_t> out(static_cast<std::size_t>(nw) * nh);
    for (UINT y = 0; y < nh; ++y)
    {
        for (UINT x = 0; x < nw; ++x)
        {
            const UINT x0 = std::min(x * 2, width - 1);
            const UINT x1 = std::min(x * 2 + 1, width - 1);
            const UINT y0 = std::min(y * 2, height - 1);
            const UINT y1 = std::min(y * 2 + 1, height - 1);
            const unsigned sum = grey[static_cast<std::size_t>(y0) * width + x0] + grey[static_cast<std::size_t>(y0) * width + x1] +
                                 grey[static_cast<std::size_t>(y1) * width + x0] + grey[static_cast<std::size_t>(y1) * width + x1];
            out[static_cast<std::size_t>(y) * nw + x] = static_cast<std::uint8_t>((sum + 2) / 4);
        }
    }
    return out;
}
} // namespace

// The occlusion map as a texture with a full chain of mipmaps. A map of whole 4 x 4 blocks is compressed to BC4 (one
// channel, 8 bytes a block: half a byte a texel, half of R8_UNORM): the GPU cannot make the mips of a compressed texture
// (GenerateMips needs a render target), so they are made here, each the mean of the level over it, and each encoded.
// UNORM, not _SRGB: the map holds values, not colours, and is read as they are. Anything else (the 1 x 1 white of no
// map) stays one level of R8_UNORM.
bool Models::CreateArtMap(const std::uint8_t* grey, UINT width, UINT height)
{
    m_artMap.Reset();
    const bool blocks = width % 4 == 0 && height % 4 == 0;
    std::vector<std::vector<std::uint8_t>> levels; // the data of each level, in the texture's format
    std::vector<D3D11_SUBRESOURCE_DATA> data;
    if (blocks)
    {
        std::vector<std::uint8_t> level(grey, grey + static_cast<std::size_t>(width) * height);
        UINT w = width;
        UINT h = height;
        while (true)
        {
            levels.push_back(EncodeBc4(level, w, h));
            data.push_back({levels.back().data(), ((w + 3) / 4) * 8, 0});
            if (w == 1 && h == 1)
            {
                break;
            }
            const UINT nw = std::max(1u, w / 2);
            const UINT nh = std::max(1u, h / 2);
            level = HalveGrey(level, w, h, nw, nh);
            w = nw;
            h = nh;
        }
    }
    else
    {
        data.push_back({grey, width, 0});
    }
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = width;
    desc.Height = height;
    desc.MipLevels = static_cast<UINT>(data.size());
    desc.ArraySize = 1;
    desc.Format = blocks ? DXGI_FORMAT_BC4_UNORM : DXGI_FORMAT_R8_UNORM;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
    ComPtr<ID3D11Texture2D> texture;
    HRESULT hr = m_device->CreateTexture2D(&desc, data.data(), &texture);
    ComPtr<ID3D11ShaderResourceView> view;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(texture.Get(), nullptr, &view);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the occlusion map (%u x %u) could not be made (0x%08X)", width, height,
                     static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(texture.Get(), "Models.Art.Map");
    m_artMap = view;
    // half a byte a texel in BC4 and a third more for the mips (the budget of tools/map/island/spec.py ART_MAP)
    DL_LOG_INFO("Models", "occlusion map: %u x %u, %s, %.1f MB with its mips", width, height, blocks ? "BC4" : "R8",
                static_cast<double>(width) * height * (blocks ? 0.5 : 1.0) * 4.0 / 3.0 / (1024.0 * 1024.0));
    return true;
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

// One baked mesh into an immutable vertex and index buffer. An empty mesh leaves `target` empty (not an error).
bool Models::UploadBatch(const BatchMesh& baked, GpuMesh& target, const char* vertexName, const char* indexName)
{
    target = GpuMesh{};
    if (baked.indices.empty())
    {
        return true;
    }
    D3D11_BUFFER_DESC desc{};
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_VERTEX_BUFFER;
    desc.ByteWidth = static_cast<UINT>(baked.vertices.size() * sizeof(BatchVertex));
    D3D11_SUBRESOURCE_DATA initial{};
    initial.pSysMem = baked.vertices.data();
    HRESULT hr = m_device->CreateBuffer(&desc, &initial, &target.vertexBuffer);
    if (SUCCEEDED(hr))
    {
        desc.BindFlags = D3D11_BIND_INDEX_BUFFER;
        desc.ByteWidth = static_cast<UINT>(baked.indices.size() * sizeof(std::uint32_t));
        initial.pSysMem = baked.indices.data();
        hr = m_device->CreateBuffer(&desc, &initial, &target.indexBuffer);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "%s could not be made (0x%08X)", vertexName, static_cast<unsigned>(hr));
        target = GpuMesh{};
        return false;
    }
    target.indexCount = static_cast<UINT>(baked.indices.size());
    target.cells = baked.cells;
    SetDebugName(target.vertexBuffer.Get(), vertexName);
    SetDebugName(target.indexBuffer.Get(), indexName);
    return true;
}

} // namespace dl
