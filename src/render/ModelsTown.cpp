// ModelsTown.cpp - the static town (render/StaticBatch.h): its depth alone for the shadow map and the map of the cover, and its picture, the depth
// first and the light after it.
// Two parts:  the base, which every prop state shows, and the props of the state that is drawn; each its own buffers (Models::TownParts).
// Depth:      drawn from the shape of the town (StaticBatch.h ShapeOf), a quarter of the bytes and a third of the vertices of the batch.
// Light:      the pixel shader of the town is long (the paint, the shadow, up to 64 lamps). The depth is therefore laid down first, and the
//             light is worked out for the surface that is seen and no other. Rejected: sorting the triangles for each picture.
#include "render/ModelsInternal.h"

#include <algorithm>
#include <cstddef>
#include <cstring>
#include <vector>

using namespace DirectX;

namespace dl
{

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
    target = GpuMesh{};
    if (!m_device)
    {
        return false;
    }
    if (mesh.indices.empty())
    {
        return true; // a state without props
    }
    BatchShape shape = ShapeOf(mesh);
    std::vector<BatchCell> casts = BacksLast(mesh, shape);
    const std::size_t batchBytes = mesh.vertices.size() * sizeof(BatchVertex);
    const std::size_t shapeBytes = shape.vertices.size() * sizeof(ShapeVertex);
    HRESULT hr = CreateFixedBuffers(mesh.vertices.data(), batchBytes, mesh.indices, "Models.Batch", target.vertexBuffer, target.indexBuffer);
    if (SUCCEEDED(hr))
    {
        hr = CreateFixedBuffers(shape.vertices.data(), shapeBytes, shape.indices, "Models.Shape", target.shapeVertices, target.shapeIndices);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the buffers of the %s could not be made (0x%08X)", what, static_cast<unsigned>(hr));
        target = GpuMesh{};
        return false;
    }
    target.indexCount = static_cast<UINT>(mesh.indices.size());
    target.cells = mesh.cells;
    std::uint32_t cast = 0; // the triangles a shadow map draws
    for (const BatchCell& cell : casts)
    {
        cast += cell.indexCount / 3;
    }
    target.casts = std::move(casts);
    m_slimShares.clear();
    target.slim = FindSlim(mesh);
    // the bytes on the GPU, so that a change of the town or of the vertex is judged by its memory (tools/perf.ps1)
    constexpr double kMegabyte = 1024.0 * 1024.0;
    const std::size_t indexBytes = mesh.indices.size() * sizeof(std::uint32_t);
    DL_LOG_INFO("Models", "%s: %d polygons, %zu triangles, %zu vertices, %.1f MB, its shape %zu vertices, %.1f MB, %u triangles cast, in %zu cells, %zu slim things",
                what, mesh.objects, mesh.indices.size() / 3, mesh.vertices.size(), static_cast<double>(batchBytes + indexBytes) / kMegabyte,
                shape.vertices.size(), static_cast<double>(shapeBytes + indexBytes) / kMegabyte, cast, mesh.cells.size(), target.slim.size());
    return true;
}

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
    const float wide = 0.36f;                                             // SEE_EDGE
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
        float share = thing.hangs ? 0.0f : SlimBefore(thing, eye, feet);
        if (const auto kept = m_slimShares.find(&thing); kept != m_slimShares.end() || share > 0.0f)
        {
            constexpr float kEase = 8.0f; // UNITS: 1 / seconds: past a post at a run the place alone changes it in under a tenth of a second. TUNE: 5 .. 12
            SlimShare& s = kept != m_slimShares.end() ? kept->second : m_slimShares.emplace(&thing, SlimShare{0.0f, m_time}).first->second;
            s.share += (share - s.share) * (1.0f - std::exp(-kEase * (std::min)((std::max)(m_time - s.at, 0.0f), 0.1f)));
            s.at = m_time;
            const bool gone = share <= 0.0f && s.share < 0.02f;
            share = gone ? 0.0f : s.share;
            if (gone)
            {
                m_slimShares.erase(&thing);
            }
        }
        if (share > 0.0f)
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
    if (RingGone())
    {
        constants.ring = XMFLOAT4(m_ring.middle[0], m_ring.middle[1], m_ring.radius, m_ring.deep);
        constants.ringUp = XMFLOAT4(m_ring.low, m_ring.high, m_ring.share, 0.0f);
        constants.ringWay = XMFLOAT4(m_ring.way[0], m_ring.way[1], m_ring.within, 0.0f);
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

bool Models::HoldsRing(const BatchCell& cell) const
{
    const float out = m_ring.radius + m_ring.deep;
    return RingGone() && cell.hi[0] > m_ring.middle[0] - out && cell.lo[0] < m_ring.middle[0] + out && cell.hi[2] > m_ring.middle[1] - out &&
           cell.lo[2] < m_ring.middle[1] + out && cell.hi[1] > m_ring.low && cell.lo[1] < m_ring.high;
}

std::array<const GpuMesh*, 2> Models::TownParts(const Picture& picture) const
{
    return {&m_batch, &m_stateBatches[static_cast<std::size_t>(picture.scenery.state)]};
}

int Models::DrawTownShape(ID3D11DeviceContext* context, const GpuMesh& town, const std::vector<BatchCell>& cells,
                          const std::vector<std::uint32_t>& order)
{
    context->IASetInputLayout(m_shaders.shapeLayout.Get());
    context->VSSetShader(m_shaders.shapeVS.Get(), nullptr, 0);
    ID3D11Buffer* vertices = town.shapeVertices.Get();
    const UINT stride = sizeof(ShapeVertex);
    const UINT offset = 0;
    context->IASetVertexBuffers(0, 1, &vertices, &stride, &offset);
    context->IASetIndexBuffer(town.shapeIndices.Get(), DXGI_FORMAT_R32_UINT, 0);
    int draws = 0;
    DrawRuns(cells, order, [&](std::uint32_t first, std::uint32_t count)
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
        VisibleCells(town->casts, [&](const BatchCell& cell)
                     { return scene::IsShown(cell.states, picture.townBits) && (frustum == nullptr || !BoxOutside(*frustum, cell.lo, cell.hi)); },
                     nullptr, m_cellOrder);
        draws += DrawTownShape(context, *town, town->casts, m_cellOrder);
    }
    return draws;
}

void Models::BindTown(ID3D11DeviceContext* context, const GpuMesh& town)
{
    context->IASetInputLayout(m_shaders.batchLayout.Get());
    context->VSSetShader(m_shaders.batchVS.Get(), nullptr, 0);
    ID3D11Buffer* vertices = town.vertexBuffer.Get();
    const UINT stride = sizeof(BatchVertex);
    const UINT offset = 0;
    context->IASetVertexBuffers(0, 1, &vertices, &stride, &offset);
    context->IASetIndexBuffer(town.indexBuffer.Get(), DXGI_FORMAT_R32_UINT, 0);
}

// The town in the picture: the depth of both parts, then their light where the depth is equal. The squares that may hide the traveller
// (BeforeFigure, HoldsSlim, HoldsRing) write their depth with the hole through which she is seen (townHolePS); the samples left out of it hold the depth of
// what is behind, so the light needs no word of the hole. WHY not the light and the hole in one
// shader: these squares are the ones round the camera, and lit without their depth ahead they were most of the cost of the town.
void Models::DrawTown(ID3D11DeviceContext* context, const Picture& picture)
{
    const GpuScope townTime(m_timer, context, GpuTimer::kTown);
    const float eyeAt[3] = {picture.eye.x, picture.eye.y, picture.eye.z};
    const auto seen = [&](const BatchCell& cell)
    { return scene::IsShown(cell.states, picture.townBits) && !BoxOutside(picture.cameraFrustum, cell.lo, cell.hi); };
    const auto draw = [&](std::uint32_t first, std::uint32_t count)
    {
        context->DrawIndexed(count, first, 0);
        ++m_drawCalls;
    };
    for (const GpuMesh* town : TownParts(picture))
    {
        VisibleCells(town->cells, seen, eyeAt, m_cellOrder);
        PickSlim(picture, town->slim);
        TakeNear(town->cells, [&](const BatchCell& cell) { return BeforeFigure(picture, cell) || HoldsSlim(cell) || HoldsRing(cell); });
        if (!m_cellNear.empty())
        {
            WriteSlim(context);
            BindTown(context, *town);
            context->PSSetShader(m_shaders.townHolePS.Get(), nullptr, 0);
            DrawRuns(town->cells, m_cellNear, draw);
        }
        context->PSSetShader(nullptr, nullptr, 0);
        m_drawCalls += DrawTownShape(context, *town, town->cells, m_cellOrder);
    }
    ID3D11ShaderResourceView* artMap = m_artMap.Get(); // the occlusion map of the hand-made town (t5, s2)
    ID3D11SamplerState* artSampler = m_artSampler.Get();
    context->PSSetShaderResources(5, 1, &artMap);
    ID3D11ShaderResourceView* rockMaps[] = {m_rockNormal.Get(), m_rockPaint.Get()}; // the maps of the sculpted rock (t23, t24)
    context->PSSetShaderResources(23, 2, rockMaps);
    context->PSSetSamplers(2, 1, &artSampler);
    ID3D11ShaderResourceView* groundMap = m_groundMap.Get(); // the kinds of ground and their colours (t7, b6)
    ID3D11Buffer* groundBuffer = m_groundBuffer.Get();
    context->PSSetShaderResources(7, 1, &groundMap);
    context->PSSetConstantBuffers(6, 1, &groundBuffer);
    context->PSSetShader(m_shaders.townPS.Get(), nullptr, 0);
    context->OMSetDepthStencilState(m_equalDepth.Get(), 0);
    for (const GpuMesh* town : TownParts(picture))
    {
        VisibleCells(town->cells, seen, nullptr, m_cellOrder); // in the order of the buffer, the fewest calls: the depth is settled
        BindTown(context, *town);
        m_batchTriangles += static_cast<int>(DrawRuns(town->cells, m_cellOrder, draw) / 3);
    }
    context->OMSetDepthStencilState(m_depthState.Get(), 0);
    context->IASetInputLayout(m_shaders.sceneLayout.Get()); // back to the objects drawn one by one
    context->VSSetShader(m_shaders.sceneVS.Get(), nullptr, 0);
    context->PSSetShader(m_shaders.scenePS.Get(), nullptr, 0);
}

} // namespace dl
