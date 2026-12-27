// ModelsGrass.cpp - the grass (render/Grass.h, docs/DESIGN.md 6.13): its tufts and the indices of one tuft on the GPU, and the pass that draws the squares near the eye.
#include "render/ModelsInternal.h"

#include "render/Grass.h"

#include <cstdint>
#include <utility>
#include <vector>

namespace dl
{

bool Models::SetGrass(const GrassField& grass)
{
    m_grass = GpuGrass{};
    if (!m_device)
    {
        return false;
    }
    if (grass.tufts.empty())
    {
        return true;
    }
    GpuGrass gpu;
    std::uint32_t nearCount = 0;
    const std::vector<std::uint16_t> indices = GrassIndices(nearCount);
    if (!MakeBuffer(m_device.Get(), grass.tufts.data(), grass.tufts.size() * sizeof(GrassTuft), D3D11_BIND_VERTEX_BUFFER, "Models.Grass.Tufts", gpu.tufts) ||
        !MakeBuffer(m_device.Get(), indices.data(), indices.size() * sizeof(std::uint16_t), D3D11_BIND_INDEX_BUFFER, "Models.Grass.IB", gpu.indices))
    {
        return false;
    }
    gpu.nearIndices = nearCount;
    gpu.farIndices = static_cast<UINT>(indices.size()) - nearCount;
    gpu.cells = GrassCells(grass);
    gpu.rows = grass.tufts;
    m_grass = std::move(gpu);
    DL_LOG_INFO("Models", "grass: %zu tufts in %zu squares, %.2f MB", grass.tufts.size(), m_grass.cells.size(),
                static_cast<double>(grass.tufts.size() * sizeof(GrassTuft)) / (1024.0 * 1024.0));
    return true;
}

// The squares the frustum sees, nearest first, one call each: of a far square only the first rows, the tufts its distance still draws. The vertex shader works out the
// light of a blade, so it reads what the pixel shader of the ground reads: the shadow map, the map of the kinds of ground, the glow of the sea,
// the map of the sky (the film of rain mirrors it) and the map of the cover.
void Models::DrawGrass(ID3D11DeviceContext* context, const Picture& picture)
{
    if (m_grass.cells.empty() || !m_groundMap || m_grassQuality <= 0.0f)
    {
        return;
    }
    const GpuScope time(m_timer, context, GpuTimer::kGrass);
    const float eye[3] = {picture.eye.x, picture.eye.y, picture.eye.z};
    VisibleCells(m_grass.cells, [&](const BatchCell& cell) { return !BoxOutside(picture.cameraFrustum, cell.lo, cell.hi); }, eye, m_cellOrder);
    ID3D11ShaderResourceView* shadowMap = picture.shadowOn ? m_shadow->view.Get() : nullptr;
    ID3D11ShaderResourceView* groundMap = m_groundMap.Get();
    ID3D11Buffer* ground = m_groundBuffer.Get();
    ID3D11SamplerState* samplers[2] = {m_shadowSampler.Get(), m_sampler.Get()};
    ID3D11SamplerState* skyMapSampler = m_skyMapSampler.Get();
    ID3D11ShaderResourceView* around[3] = {m_shoreMap.Get(), m_seaEnergyView[m_seaEnergyNow].Get(), m_skyMapView.Get()}; // t18, t19, t20
    ID3D11ShaderResourceView* cover = m_coverMap.Get();
    context->VSSetShaderResources(0, 1, &shadowMap);
    context->VSSetShaderResources(7, 1, &groundMap);
    context->VSSetConstantBuffers(6, 1, &ground);
    context->VSSetShaderResources(18, 3, around);
    context->VSSetShaderResources(22, 1, &cover);
    context->VSSetSamplers(0, 2, samplers);
    context->VSSetSamplers(5, 1, &skyMapSampler);
    context->IASetInputLayout(m_shaders.grassLayout.Get());
    context->VSSetShader(m_shaders.grassVS.Get(), nullptr, 0);
    context->PSSetShader(m_shaders.grassPS.Get(), nullptr, 0);
    context->RSSetState(m_wireframe ? m_wireState.Get() : m_noCullState.Get()); // a blade has two sides
    ID3D11Buffer* tufts = m_grass.tufts.Get();
    const UINT stride = sizeof(GrassTuft);
    const UINT offset = 0;
    context->IASetVertexBuffers(0, 1, &tufts, &stride, &offset);
    context->IASetIndexBuffer(m_grass.indices.Get(), DXGI_FORMAT_R16_UINT, 0);
    for (const std::uint32_t i : m_cellOrder)
    {
        const BatchCell& cell = m_grass.cells[i];
        const float metres = BoxDistance(cell, eye);
        const UINT count = GrassCount(m_grass.rows.data() + cell.firstIndex, cell.indexCount, metres, m_grassQuality);
        if (count == 0)
        {
            continue;
        }
        const bool plain = metres >= kGrassPlain;
        const UINT indices = plain ? m_grass.farIndices : m_grass.nearIndices;
        context->DrawIndexedInstanced(indices, count, plain ? m_grass.nearIndices : 0, 0, cell.firstIndex);
        ++m_drawCalls;
        m_batchTriangles += static_cast<int>(count * (indices / 3));
    }
    ID3D11ShaderResourceView* none[3] = {}; // most of these are drawn into again for the next picture: none may stay bound
    context->VSSetShaderResources(0, 1, none);
    context->VSSetShaderResources(7, 1, none);
    context->VSSetShaderResources(18, 3, none);
    context->VSSetShaderResources(22, 1, none);
    RestoreObjectPipeline(context, false); // ModelsMaterials.cpp
}

} // namespace dl
