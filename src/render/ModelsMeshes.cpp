// ModelsMeshes.cpp - the shapes, the figure, the baked town and its occlusion map on the GPU.
#include "render/ModelsInternal.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include <utility>
#include <vector>

using Microsoft::WRL::ComPtr;
using namespace DirectX;

namespace dl
{

using scene::SceneObject;

bool Models::CreateMeshes(int segments)
{
    return CreateGpuMesh(Shape::Cube, MakeCube()) && CreateGpuMesh(Shape::Sphere, MakeSphere(segments)) &&
           CreateGpuMesh(Shape::Cylinder, MakeCylinder(segments)) &&
           CreateGpuMesh(Shape::Torus, MakeTorus(segments, scene::kTorusMajor, scene::kTorusMinor));
}

// The meshes of the figure change every frame: DYNAMIC buffers of a fixed size, written with MAP_WRITE_DISCARD at the
// start of Draw (UploadFigures). They are made once; a slot that has nothing to draw has an index count of 0.
bool Models::CreateFigureBuffers()
{
    for (int slot = 0; slot < scene::kFigureShapes; ++slot)
    {
        GpuMesh fresh;
        D3D11_BUFFER_DESC desc{};
        desc.Usage = D3D11_USAGE_DYNAMIC;
        desc.BindFlags = D3D11_BIND_VERTEX_BUFFER;
        desc.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
        desc.ByteWidth = static_cast<UINT>(scene::kFigureVertexCap * sizeof(MeshVertex));
        HRESULT hr = m_device->CreateBuffer(&desc, nullptr, &fresh.vertexBuffer);
        if (SUCCEEDED(hr))
        {
            desc.BindFlags = D3D11_BIND_INDEX_BUFFER;
            desc.ByteWidth = static_cast<UINT>(scene::kFigureIndexCap * sizeof(std::uint32_t));
            hr = m_device->CreateBuffer(&desc, nullptr, &fresh.indexBuffer);
        }
        if (FAILED(hr))
        {
            DL_LOG_ERROR("Models", "buffers of the figure failed (0x%08X)", static_cast<unsigned>(hr));
            return false;
        }
        fresh.indexCount = 0;
        const auto at = static_cast<std::size_t>(scene::ShapeKind::Figure0) + static_cast<std::size_t>(slot);
        m_meshes[at] = std::move(fresh);
    }
    return true;
}

void Models::SetFigure(int slot, const void* vertices, int vertexCount, const std::uint32_t* indices, int indexCount)
{
    if (slot < 0 || slot >= scene::kFigureShapes)
    {
        return;
    }
    FigureCopy& copy = m_figure[static_cast<std::size_t>(slot)];
    copy.dirty = true;
    copy.vertices.clear();
    copy.indices.clear();
    if (vertices == nullptr || indices == nullptr || vertexCount <= 0 || indexCount < 3)
    {
        return; // nothing to draw: the slot is emptied
    }
    if (vertexCount > scene::kFigureVertexCap || indexCount > scene::kFigureIndexCap)
    {
        DL_LOG_WARN("Models", "figure %d is too big (%d vertices, %d indices): not drawn", slot, vertexCount,
                    indexCount);
        return;
    }
    copy.vertices.resize(static_cast<std::size_t>(vertexCount));
    std::memcpy(copy.vertices.data(), vertices, static_cast<std::size_t>(vertexCount) * sizeof(MeshVertex));
    copy.indices.assign(indices, indices + indexCount);
}

void Models::UploadFigures(ID3D11DeviceContext* context)
{
    for (int slot = 0; slot < scene::kFigureShapes; ++slot)
    {
        FigureCopy& copy = m_figure[static_cast<std::size_t>(slot)];
        if (!copy.dirty)
        {
            continue;
        }
        copy.dirty = false;
        GpuMesh& mesh = m_meshes[static_cast<std::size_t>(scene::ShapeKind::Figure0) + static_cast<std::size_t>(slot)];
        mesh.indexCount = 0;
        if (!mesh.vertexBuffer || !mesh.indexBuffer || copy.vertices.empty() || copy.indices.empty())
        {
            continue;
        }
        D3D11_MAPPED_SUBRESOURCE map{};
        if (FAILED(context->Map(mesh.vertexBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &map)))
        {
            continue;
        }
        std::memcpy(map.pData, copy.vertices.data(), copy.vertices.size() * sizeof(MeshVertex));
        context->Unmap(mesh.vertexBuffer.Get(), 0);
        if (FAILED(context->Map(mesh.indexBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &map)))
        {
            continue;
        }
        std::memcpy(map.pData, copy.indices.data(), copy.indices.size() * sizeof(std::uint32_t));
        context->Unmap(mesh.indexBuffer.Get(), 0);
        mesh.indexCount = static_cast<UINT>(copy.indices.size());
    }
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

Models::Theme Models::ThemeOf(int layer) const
{
    return m_themes[static_cast<std::size_t>(layer == 0 ? 0 : 1)];
}

// The baked town of one moment straight onto the GPU: sorted into squares, uploaded, and let go. Only its squares are
// kept (the ranges and boxes the passes cull with); a lost device runs Gpu::Init again, which bakes the town again, so
// a copy kept here would only hold the memory (it held about 90 MB for the two moments).
bool Models::SetStaticTown(int layer, BatchMesh mesh, float cellSize)
{
    static const char* const kNames[2][2] = {{"Models.Batch.A.VB", "Models.Batch.A.IB"},
                                             {"Models.Batch.B.VB", "Models.Batch.B.IB"}};
    const std::size_t l = layer == 0 ? 0 : 1;
    SortIntoCells(mesh, cellSize);
    if (!m_device || !UploadBatch(mesh, m_batch[l], kNames[l][0], kNames[l][1]))
    {
        return false;
    }
    if (!mesh.indices.empty())
    {
        // the bytes on the GPU, so that a change of the town or of the vertex is judged by its memory (tools/perf.ps1)
        const double megabytes = static_cast<double>(mesh.vertices.size() * sizeof(BatchVertex) +
                                                     mesh.indices.size() * sizeof(std::uint32_t)) /
                                 (1024.0 * 1024.0);
        DL_LOG_INFO("Models", "static batch %s: %d polygons, %zu triangles, %zu vertices, %.1f MB, in %zu cells",
                    l == 0 ? "A" : "B", mesh.objects, mesh.indices.size() / 3, mesh.vertices.size(), megabytes,
                    mesh.cells.size());
    }
    return true;
}

bool Models::SetStaticWater(int layer, const BatchMesh& mesh)
{
    static const char* const kNames[2][2] = {{"Models.Water.A.VB", "Models.Water.A.IB"},
                                             {"Models.Water.B.VB", "Models.Water.B.IB"}};
    const std::size_t l = layer == 0 ? 0 : 1;
    return m_device && UploadBatch(mesh, m_waterBatch[l], kNames[l][0], kNames[l][1]);
}

void Models::SetArtMap(const Image& image)
{
    if (!m_device)
    {
        return;
    }
    // The map is grey: only the red channel is kept, a quarter of the memory of RGBA (4096 x 4096 is 16 MB, 21 MB with
    // its mips, against 85 MB).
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

// The occlusion map as a texture with a full chain of mipmaps, made by the GPU from the first level (GenerateMips: the
// texture must also be a render target, which R8_UNORM may be on every feature level 10 card). UNORM, not _SRGB: the map
// holds values, not colours, and is read as they are.
bool Models::CreateArtMap(const std::uint8_t* grey, UINT width, UINT height)
{
    m_artMap.Reset();
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = width;
    desc.Height = height;
    desc.MipLevels = 0; // all of them, down to 1 x 1
    desc.ArraySize = 1;
    desc.Format = DXGI_FORMAT_R8_UNORM;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_DEFAULT;
    desc.BindFlags = D3D11_BIND_SHADER_RESOURCE | D3D11_BIND_RENDER_TARGET;
    desc.MiscFlags = D3D11_RESOURCE_MISC_GENERATE_MIPS;
    ComPtr<ID3D11Texture2D> texture;
    HRESULT hr = m_device->CreateTexture2D(&desc, nullptr, &texture);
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
    ComPtr<ID3D11DeviceContext> context;
    m_device->GetImmediateContext(&context);
    context->UpdateSubresource(texture.Get(), 0, nullptr, grey, width, 0); // the first level; the rest from it
    context->GenerateMips(view.Get());
    SetDebugName(texture.Get(), "Models.Art.Map");
    m_artMap = view;
    // one byte a texel and a third more for the mips (the budget of tools/map/island/spec.py ART_MAP)
    DL_LOG_INFO("Models", "occlusion map: %u x %u, %.1f MB with its mips", width, height,
                static_cast<double>(width) * height * 4.0 / 3.0 / (1024.0 * 1024.0));
    return true;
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
