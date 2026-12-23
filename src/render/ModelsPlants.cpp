// ModelsPlants.cpp - the plants (render/Plants.h, docs/DESIGN.md 6.13): each prototype and its rows on the GPU, the leaf picture with its mips, and the pass that draws
// them, once in the picture and once in the shadow map.
#include "render/ModelsInternal.h"

#include "render/Plants.h"

#include <algorithm>
#include <cstddef>
#include <utility>

using Microsoft::WRL::ComPtr;
using namespace DirectX;

namespace dl
{

bool Models::SetPlants(std::vector<PlantShape> shapes, const Image& leaves, float cellSize)
{
    m_plants.clear();
    m_leafPicture.Reset();
    if (!m_device)
    {
        return false;
    }
    std::size_t plants = 0;
    std::size_t bytes = 0;
    for (PlantShape& shape : shapes)
    {
        if (shape.plants.empty() || shape.indices.empty())
        {
            continue;
        }
        SortPlants(shape, cellSize);
        GpuPlants gpu;
        const std::size_t vertexBytes = shape.vertices.size() * sizeof(PlantVertex);
        const std::size_t indexBytes = shape.indices.size() * sizeof(std::uint32_t);
        const std::size_t plantBytes = shape.plants.size() * sizeof(PlantInstance);
        if (!MakeBuffer(m_device.Get(), shape.vertices.data(), vertexBytes, D3D11_BIND_VERTEX_BUFFER, "Models.Plants.VB", gpu.vertices) ||
            !MakeBuffer(m_device.Get(), shape.indices.data(), indexBytes, D3D11_BIND_INDEX_BUFFER, "Models.Plants.IB", gpu.indices) ||
            !MakeBuffer(m_device.Get(), shape.plants.data(), plantBytes, D3D11_BIND_VERTEX_BUFFER, "Models.Plants.Instances", gpu.plants))
        {
            m_plants.clear();
            return false;
        }
        gpu.solidIndices = shape.solidIndices;
        gpu.leafIndices = static_cast<UINT>(shape.indices.size()) - shape.solidIndices;
        const PlantExtent extent = ExtentOf(shape);
        gpu.radius = extent.reach;
        gpu.height = extent.high;
        gpu.tall = shape.tied ? -1.0f : extent.high > 4.0f * extent.reach ? 1.0f : 0.0f;
        gpu.woodA = XMFLOAT4(shape.woodA[0], shape.woodA[1], shape.woodA[2], extent.crown);
        gpu.woodB = XMFLOAT4(shape.woodB[0], shape.woodB[1], shape.woodB[2], extent.crown);
        gpu.cells = std::move(shape.cells);
        plants += shape.plants.size();
        bytes += vertexBytes + indexBytes + plantBytes;
        m_plants.push_back(std::move(gpu));
    }
    if (m_plants.empty())
    {
        return true;
    }
    if (!CreateLeafPicture(leaves))
    {
        m_plants.clear();
        return false;
    }
    DL_LOG_INFO("Models", "plants: %zu of %zu prototypes, %.2f MB", plants, m_plants.size(), static_cast<double>(bytes) / (1024.0 * 1024.0));
    return true;
}

// The leaf picture with the mips of LeafMips. UNORM, not _SRGB: its colour is a value that multiplies the green of a plant.
bool Models::CreateLeafPicture(const Image& leaves)
{
    // whole tiles down to the last level need a square whose side is a power of two
    if (leaves.width != leaves.height || leaves.width < kLeafTiles * 4 || (leaves.width & (leaves.width - 1)) != 0)
    {
        DL_LOG_ERROR("Models", "the leaf picture is %u x %u: it must be a square with a side of a power of two", leaves.width, leaves.height);
        return false;
    }
    const std::vector<LeafLevel> levels = LeafMips({leaves.width, leaves.rgba});
    std::vector<D3D11_SUBRESOURCE_DATA> data;
    for (const LeafLevel& level : levels)
    {
        data.push_back({level.rgba.data(), level.side * 4, 0});
    }
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = leaves.width;
    desc.Height = leaves.height;
    desc.MipLevels = static_cast<UINT>(levels.size());
    desc.ArraySize = 1;
    desc.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
    ComPtr<ID3D11Texture2D> texture;
    HRESULT hr = m_device->CreateTexture2D(&desc, data.data(), &texture);
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(texture.Get(), nullptr, &m_leafPicture);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the leaf picture could not be made (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(texture.Get(), "Models.Plants.Leaves");
    return true;
}

// Every plant the frustum sees. The solid parts of all come first and fill the depth, so a card behind a trunk or a core is not lit; then the cards, both sides of each,
// their edges by alpha-to-coverage (m_coverageBlend). One call draws every plant of a run of squares.
void Models::DrawPlants(ID3D11DeviceContext* context, const Picture& picture, bool shadow, const Frustum& frustum, int& counter, int* triangles)
{
    if (m_plants.empty())
    {
        return;
    }
    context->IASetInputLayout(m_plantLayout.Get());
    context->VSSetShader(m_plantVertexShader.Get(), nullptr, 0);
    ID3D11ShaderResourceView* leaves = m_leafPicture.Get(); // t21, read with s1 (BindScenePipeline)
    context->PSSetShaderResources(21, 1, &leaves);
    const float eyeAt[3] = {picture.eye.x, picture.eye.y, picture.eye.z};
    const auto visible = [&](const BatchCell& cell) { return !BoxOutside(frustum, cell.lo, cell.hi); };
    for (const bool cards : {false, true})
    {
        if (shadow)
        {
            context->PSSetShader(cards ? m_leafShadowShader.Get() : nullptr, nullptr, 0); // (the shadow raster culls nothing)
        }
        else
        {
            context->PSSetShader(cards ? m_leafPixelShader.Get() : m_plantPixelShader.Get(), nullptr, 0);
            context->RSSetState(m_wireframe ? m_wireState.Get() : cards ? m_noCullState.Get() : m_solidState.Get());
            context->OMSetBlendState(cards ? m_coverageBlend.Get() : m_blendState.Get(), nullptr, 0xffffffff);
        }
        for (const GpuPlants& shape : m_plants)
        {
            VisibleCells(shape.cells, visible, shadow ? nullptr : eyeAt, m_cellOrder);
            if (m_cellOrder.empty() ||
                !WriteObject(context, XMMatrixIdentity(), picture.layer == 0 ? shape.woodA : shape.woodB, XMFLOAT4(static_cast<float>(picture.stateBit), shape.radius, shape.tall, shape.height)))
            {
                continue;
            }
            ID3D11Buffer* streams[2] = {shape.vertices.Get(), shape.plants.Get()};
            const UINT strides[2] = {sizeof(PlantVertex), sizeof(PlantInstance)};
            const UINT offsets[2] = {0, 0};
            context->IASetVertexBuffers(0, 2, streams, strides, offsets);
            context->IASetIndexBuffer(shape.indices.Get(), DXGI_FORMAT_R32_UINT, 0);
            const UINT count = cards ? shape.leafIndices : shape.solidIndices;
            const UINT first = cards ? shape.solidIndices : 0;
            const auto draw = [&](std::uint32_t firstPlant, std::uint32_t plants)
            {
                context->DrawIndexedInstanced(count, plants, first, 0, firstPlant);
                ++counter;
            };
            std::uint32_t drawn = 0;
            if (!cards && !shadow) // the squares beside the eye come first in the order: their wood and cores fade (PSPlantNear)
            {
                const auto past = std::find_if(m_cellOrder.begin(), m_cellOrder.end(), [&](std::uint32_t i) { return BoxDistance(shape.cells[i], eyeAt) >= kPlantWhole; });
                m_cellNear.assign(m_cellOrder.begin(), past);
                m_cellOrder.erase(m_cellOrder.begin(), past);
                if (!m_cellNear.empty())
                {
                    context->PSSetShader(m_plantNearPixelShader.Get(), nullptr, 0);
                    context->OMSetBlendState(m_coverageBlend.Get(), nullptr, 0xffffffff);
                    drawn += DrawRuns(shape.cells, m_cellNear, draw);
                    context->PSSetShader(m_plantPixelShader.Get(), nullptr, 0);
                    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
                }
            }
            drawn += DrawRuns(shape.cells, m_cellOrder, draw);
            if (triangles != nullptr)
            {
                *triangles += static_cast<int>(drawn * (count / 3));
            }
        }
    }
    RestoreObjectPipeline(context, shadow); // ModelsMaterials.cpp
}

} // namespace dl
