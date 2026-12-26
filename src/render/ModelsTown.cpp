// ModelsTown.cpp - the static town (render/StaticBatch.h): its depth alone for the shadow map and the map of the cover, and its picture, the depth
// first and the light after it.
// Two parts:  the base, which every prop state shows, and the props of the state that is drawn; each its own buffers (Models::TownParts).
// Depth:      drawn from the shape of the town (StaticBatch.h ShapeOf), a quarter of the bytes and a third of the vertices of the batch.
// Light:      the pixel shader of the town is long (the paint, the shadow, up to 64 lamps). The depth is therefore laid down first, and the
//             light is worked out for the surface that is seen and no other. The squares of the ground are drawn nearest first besides, but a
//             square holds whole houses, whose triangles come in the order of the file. Rejected: sorting the triangles for each picture.
#include "render/ModelsInternal.h"

#include <algorithm>
#include <cstddef>
#include <cstring>
#include <vector>

using namespace DirectX;

namespace dl
{

bool Models::BeforeFigure(const Picture& picture, const BatchCell& cell) const
{
    if (!SeesThrough())
    {
        return false;
    }
    // the box round the line from the eye to the figure, wider by the hole
    const float eyeAt[3] = {picture.eye.x, picture.eye.y, picture.eye.z};
    const float low[3] = {m_contact.x, m_contact.y, m_contact.z};
    const float high[3] = {m_contact.x, m_contact.y + 1.55f, m_contact.z}; // seethrough.hlsli SEE_HIGH
    const float wide = 0.6f;                                              // SEE_EDGE
    for (int a = 0; a < 3; ++a)
    {
        if (cell.hi[a] < std::min(eyeAt[a], low[a]) - wide || cell.lo[a] > std::max(eyeAt[a], high[a]) + wide)
        {
            return false;
        }
    }
    return true;
}

void Models::PickSlim(const Picture& picture, const std::vector<SlimThing>& slim)
{
    m_slimNear.clear();
    if (!SeesThrough())
    {
        return;
    }
    const float eye[3] = {picture.eye.x, picture.eye.y, picture.eye.z};
    const float feet[3] = {m_contact.x, m_contact.y, m_contact.z};
    for (const SlimThing& thing : slim)
    {
        if (const float share = thing.hangs ? 0.0f : SlimBefore(thing, eye, feet); share > 0.0f)
        {
            m_slimNear.push_back({share, &thing});
            if (thing.crown >= 0) // what hangs on it goes with it
            {
                m_slimNear.push_back({share, &slim[static_cast<std::size_t>(thing.crown)]});
            }
        }
    }
    std::sort(m_slimNear.begin(), m_slimNear.end(), [](const auto& a, const auto& b) { return a.first > b.first; });
    m_slimNear.resize((std::min)(m_slimNear.size(), kSlimShown));
}

void Models::WriteSlim(ID3D11DeviceContext* context)
{
    if (!m_slimBuffer)
    {
        D3D11_BUFFER_DESC cb{};
        cb.ByteWidth = sizeof(SlimConstants);
        cb.Usage = D3D11_USAGE_DYNAMIC;
        cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
        cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
        if (FAILED(m_device->CreateBuffer(&cb, nullptr, &m_slimBuffer)))
        {
            return; // an unbound constant buffer reads 0: no slim thing, the round hole alone
        }
        SetDebugName(m_slimBuffer.Get(), "Models.Slim.CB");
    }
    SlimConstants constants{};
    for (std::size_t i = 0; i < m_slimNear.size(); ++i)
    {
        const SlimThing& t = *m_slimNear[i].second;
        constants.a[i] = XMFLOAT4(t.a[0], t.a[1], t.a[2], t.radius);
        constants.b[i] = XMFLOAT4(t.b[0], t.b[1], t.b[2], m_slimNear[i].first);
    }
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (SUCCEEDED(context->Map(m_slimBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        std::memcpy(mapped.pData, &constants, sizeof(constants));
        context->Unmap(m_slimBuffer.Get(), 0);
    }
    ID3D11Buffer* buffer = m_slimBuffer.Get();
    context->PSSetConstantBuffers(9, 1, &buffer);
}

bool Models::HoldsSlim(const BatchCell& cell) const
{
    return std::any_of(m_slimNear.begin(), m_slimNear.end(), [&](const auto& held)
    {
        const SlimThing& t = *held.second;
        for (int k = 0; k < 3; ++k)
        {
            if (cell.hi[k] < std::min(t.a[k], t.b[k]) - t.radius || cell.lo[k] > std::max(t.a[k], t.b[k]) + t.radius)
            {
                return false;
            }
        }
        return true;
    });
}

std::array<const Models::GpuMesh*, 2> Models::TownParts(const Picture& picture) const
{
    return {&m_batch, &m_stateBatches[static_cast<std::size_t>(picture.scenery.state)]};
}

int Models::DrawTownShape(ID3D11DeviceContext* context, const GpuMesh& town, const std::vector<std::uint32_t>& order)
{
    context->IASetInputLayout(m_shaders.shapeLayout.Get());
    context->VSSetShader(m_shaders.shapeVS.Get(), nullptr, 0);
    ID3D11Buffer* vertices = town.shapeVertices.Get();
    const UINT stride = sizeof(ShapeVertex);
    const UINT offset = 0;
    context->IASetVertexBuffers(0, 1, &vertices, &stride, &offset);
    context->IASetIndexBuffer(town.shapeIndices.Get(), DXGI_FORMAT_R32_UINT, 0);
    int draws = 0;
    DrawRuns(town.cells, order, [&](std::uint32_t first, std::uint32_t count)
    {
        context->DrawIndexed(count, first, 0);
        ++draws;
    });
    context->IASetInputLayout(m_shaders.sceneLayout.Get()); // back to the objects drawn one by one
    context->VSSetShader(m_shaders.sceneVS.Get(), nullptr, 0);
    return draws;
}

int Models::CastTown(ID3D11DeviceContext* context, const Picture& picture, const Frustum* frustum)
{
    int draws = 0;
    for (const GpuMesh* town : TownParts(picture))
    {
        VisibleCells(town->cells, [&](const BatchCell& cell)
                     { return scene::IsShown(cell.states, picture.townBits) && (frustum == nullptr || !BoxOutside(*frustum, cell.lo, cell.hi)); },
                     nullptr, m_cellOrder);
        draws += DrawTownShape(context, *town, m_cellOrder);
    }
    return draws;
}

// The town in the picture: the depth of both parts, then their light. What hides the traveller (BeforeFigure, HoldsSlim) is seen through, so it
// lays down no depth ahead and is drawn by townNearPS, which leaves samples of a pixel out.
void Models::DrawTown(ID3D11DeviceContext* context, const Picture& picture)
{
    const GpuScope townTime(m_timer, context, GpuTimer::kTown);
    const float eyeAt[3] = {picture.eye.x, picture.eye.y, picture.eye.z};
    const auto parts = TownParts(picture);
    // the squares of a part in sight: those before the traveller into m_cellNear, the others into m_cellOrder, nearest first
    const auto look = [&](const GpuMesh& town)
    {
        VisibleCells(town.cells, [&](const BatchCell& cell)
                     { return scene::IsShown(cell.states, picture.townBits) && !BoxOutside(picture.cameraFrustum, cell.lo, cell.hi); },
                     eyeAt, m_cellOrder);
        PickSlim(picture, town.slim);
        TakeNear(town.cells, [&](const BatchCell& cell) { return BeforeFigure(picture, cell) || HoldsSlim(cell); });
    };
    const bool depthFirst = !m_wireframe; // lines cover other pixels than faces
    if (depthFirst)
    {
        context->PSSetShader(nullptr, nullptr, 0);
        for (const GpuMesh* town : parts)
        {
            look(*town);
            m_drawCalls += DrawTownShape(context, *town, m_cellOrder);
        }
    }
    context->IASetInputLayout(m_shaders.batchLayout.Get());
    context->VSSetShader(m_shaders.batchVS.Get(), nullptr, 0);
    ID3D11ShaderResourceView* artMap = m_artMap.Get(); // the occlusion map of the hand-made town (t5, s2)
    ID3D11SamplerState* artSampler = m_artSampler.Get();
    context->PSSetShaderResources(5, 1, &artMap);
    context->PSSetSamplers(2, 1, &artSampler);
    ID3D11ShaderResourceView* groundMap = m_groundMap.Get(); // the kinds of ground and their colours (t7, b6)
    ID3D11Buffer* groundBuffer = m_groundBuffer.Get();
    context->PSSetShaderResources(7, 1, &groundMap);
    context->PSSetConstantBuffers(6, 1, &groundBuffer);
    const auto draw = [&](std::uint32_t first, std::uint32_t count)
    {
        context->DrawIndexed(count, first, 0);
        ++m_drawCalls;
    };
    for (const GpuMesh* town : parts)
    {
        if (town->indexCount == 0)
        {
            continue;
        }
        look(*town);
        ID3D11Buffer* vertices = town->vertexBuffer.Get();
        const UINT stride = sizeof(BatchVertex);
        const UINT offset = 0;
        context->IASetVertexBuffers(0, 1, &vertices, &stride, &offset);
        context->IASetIndexBuffer(town->indexBuffer.Get(), DXGI_FORMAT_R32_UINT, 0);
        std::uint32_t drawn = 0;
        if (!m_cellNear.empty())
        {
            WriteSlim(context);
            context->PSSetShader(m_shaders.townNearPS.Get(), nullptr, 0);
            context->OMSetBlendState(m_coverageBlend.Get(), nullptr, 0xffffffff);
            drawn += DrawRuns(town->cells, m_cellNear, draw);
            context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
        }
        context->PSSetShader(m_shaders.townPS.Get(), nullptr, 0);
        context->OMSetDepthStencilState(depthFirst ? m_layerDepth.Get() : m_depthState.Get(), 0); // the depth is there already: equal passes
        drawn += DrawRuns(town->cells, m_cellOrder, draw);
        context->OMSetDepthStencilState(m_depthState.Get(), 0);
        m_batchTriangles += static_cast<int>(drawn / 3);
    }
    context->IASetInputLayout(m_shaders.sceneLayout.Get()); // back to the objects drawn one by one
    context->VSSetShader(m_shaders.sceneVS.Get(), nullptr, 0);
    context->PSSetShader(m_shaders.scenePS.Get(), nullptr, 0);
}

} // namespace dl
