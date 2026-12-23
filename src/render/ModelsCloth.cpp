// ModelsCloth.cpp - the skirt's cloth solved on the GPU (render/Cloth.h, shaders/cloth.hlsl): its buffers, made once,
// the body written each frame, and one dispatch of one thread group before the first pass that draws the figure.
//
// WHY the CPU still works out the body (the skinned places, the capsules, the schedule): 624 skinned places and seven
// capsules are a few microseconds, and the CPU's Cloth has them anyway; the GPU does what grows with the cloth, the
// substeps. The output is a buffer the vertex shader reads as t15, as the CPU's cloth is, so the drawing is the same.
#include "render/ModelsInternal.h"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <limits>

using Microsoft::WRL::ComPtr;

namespace dl
{

namespace
{

constexpr std::uint32_t kThreads = 640;   // shaders/cloth.hlsl CLOTH_THREADS
constexpr std::uint32_t kMaxColours = 32; // CLOTH_MAX_COLOURS
constexpr std::uint32_t kMaxCapsules = 8; // CLOTH_MAX_CAPSULES

/// cbuffer ClothFrame of shaders/cloth.hlsl, field for field.
struct ClothConstants
{
    std::uint32_t counts[4];
    std::uint32_t kinds[4];
    std::uint32_t steps[4];
    float timing[4];
    float gravity[4];
    float solve[4];
    float rub[4];
    float move[4][4];
    float capsules[kMaxCapsules * 4][4];
    std::uint32_t colours[(3 * (kMaxColours + 1) + 3) / 4 * 4];
};
static_assert(sizeof(ClothConstants) % 16 == 0, "a constant buffer is whole registers");

/// A buffer of `bytes` from `data` with a view of `count` elements: structured of `stride` bytes, or typed `format`
/// when stride is 0; DEFAULT and immutable unless `dynamic`.
bool MakeInput(ID3D11Device* device, const void* data, UINT bytes, UINT stride, UINT count, bool dynamic,
               ComPtr<ID3D11Buffer>& buffer, ComPtr<ID3D11ShaderResourceView>& view)
{
    D3D11_BUFFER_DESC desc{};
    desc.ByteWidth = bytes;
    desc.Usage = dynamic ? D3D11_USAGE_DYNAMIC : D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
    desc.CPUAccessFlags = dynamic ? D3D11_CPU_ACCESS_WRITE : 0;
    desc.MiscFlags = D3D11_RESOURCE_MISC_BUFFER_STRUCTURED;
    desc.StructureByteStride = stride;
    D3D11_SUBRESOURCE_DATA initial{};
    initial.pSysMem = data;
    if (FAILED(device->CreateBuffer(&desc, &initial, &buffer)))
    {
        return false;
    }
    D3D11_SHADER_RESOURCE_VIEW_DESC v{};
    v.Format = DXGI_FORMAT_UNKNOWN;
    v.ViewDimension = D3D11_SRV_DIMENSION_BUFFER;
    v.Buffer.NumElements = count;
    return SUCCEEDED(device->CreateShaderResourceView(buffer.Get(), &v, &view));
}

} // namespace

bool Models::SetSkinnedClothMesh(int index, const ClothMesh& mesh)
{
    if (!m_device || index < 0 || index >= static_cast<int>(m_skinnedModels.size()))
    {
        return false;
    }
    const std::uint32_t n = static_cast<std::uint32_t>(mesh.skinVertex.size());
    const std::uint32_t count = mesh.vertexCount;
    if (n == 0 || n > kThreads || mesh.stretchColours.size() > kMaxColours + 1 ||
        mesh.softColours.size() > kMaxColours + 1 || mesh.limitColours.size() > kMaxColours + 1 ||
        mesh.capsules.size() > kMaxCapsules)
    {
        DL_LOG_INFO("Models", "the cloth is too large for one thread group: the CPU solves it");
        return false;
    }
    GpuSkinned& model = m_skinnedModels[static_cast<std::size_t>(index)];
    const auto bits = [](float v)
    {
        std::uint32_t u = 0;
        std::memcpy(&u, &v, sizeof(u));
        return u;
    };
    // t0: the links, stretch then soft then attach then limit, each (a, b, the bits of rest and of least)
    std::vector<std::uint32_t> links;
    for (const auto* kind : {&mesh.stretch, &mesh.soft, &mesh.attach, &mesh.limit})
    {
        for (const ClothLink& link : *kind)
        {
            links.insert(links.end(), {link.a, link.b, bits(link.rest), bits(link.least)});
        }
    }
    // t1: the particles (inverse mass, share of max distance)
    std::vector<float> particles;
    for (std::uint32_t i = 0; i < n; ++i)
    {
        particles.insert(particles.end(), {mesh.inverseMass[i], mesh.maxDistance[i]});
    }
    // t3: each drawn vertex's place on the cage: its particles and the metres off it, then the weights
    std::vector<std::uint32_t> binds;
    for (const ClothBind& b : mesh.binds)
    {
        binds.insert(binds.end(), {b.particle[0], b.particle[1], b.particle[2], bits(b.off)});
        binds.insert(binds.end(), {bits(b.share[0]), bits(b.share[1]), bits(b.share[2]), 0u});
    }
    // t4, t5: each particle's triangles, in the order of the triangles (the CPU's order of the sums)
    std::vector<std::vector<std::uint32_t>> of(n);
    for (std::uint32_t t = 0; t + 2 < mesh.triangles.size(); t += 3)
    {
        for (int k = 0; k < 3; ++k)
        {
            of[mesh.triangles[t + k]].push_back(t);
        }
    }
    std::vector<std::uint32_t> starts;
    std::vector<std::uint32_t> corners;
    for (std::uint32_t i = 0; i < n; ++i)
    {
        starts.push_back(static_cast<std::uint32_t>(corners.size() / 4));
        for (std::uint32_t t : of[i])
        {
            corners.insert(corners.end(), {mesh.triangles[t], mesh.triangles[t + 1], mesh.triangles[t + 2], 0u});
        }
    }
    starts.push_back(static_cast<std::uint32_t>(corners.size() / 4));
    const std::vector<float> body((7 * n + count) * 4, 0.0f);
    const std::vector<float> zero(2 * n * 4, 0.0f);
    ID3D11Device* device = m_device.Get();
    auto& in = model.clothInputs;
    auto& views = model.clothInputViews;
    bool ok =
        MakeInput(device, links.data(), static_cast<UINT>(links.size() * 4), 16, static_cast<UINT>(links.size() / 4),
                  false, in[0], views[0]) &&
        MakeInput(device, particles.data(), static_cast<UINT>(particles.size() * 4), 8, n, false, in[1], views[1]) &&
        MakeInput(device, body.data(), static_cast<UINT>(body.size() * 4), 16, 7 * n + count, true, in[2], views[2]) &&
        MakeInput(device, binds.data(), static_cast<UINT>(binds.size() * 4), 16, 2 * count, false, in[3], views[3]) &&
        MakeInput(device, starts.data(), static_cast<UINT>(starts.size() * 4), 4, static_cast<UINT>(starts.size()),
                  false, in[4], views[4]) &&
        MakeInput(device, corners.data(), static_cast<UINT>(corners.size() * 4), 16,
                  static_cast<UINT>(corners.size() / 4), false, in[5], views[5]);
    // u0: the state; u1: the output, also read by the vertex shader (t15) and copied back for a check
    D3D11_BUFFER_DESC desc{};
    desc.ByteWidth = static_cast<UINT>(zero.size() * 4);
    desc.Usage = D3D11_USAGE_DEFAULT;
    desc.BindFlags = D3D11_BIND_UNORDERED_ACCESS;
    desc.MiscFlags = D3D11_RESOURCE_MISC_BUFFER_STRUCTURED;
    desc.StructureByteStride = 16;
    D3D11_SUBRESOURCE_DATA initial{};
    initial.pSysMem = zero.data();
    ok = ok && SUCCEEDED(device->CreateBuffer(&desc, &initial, &model.clothState)) &&
         SUCCEEDED(device->CreateUnorderedAccessView(model.clothState.Get(), nullptr, &model.clothStateView));
    const std::vector<float> still(8 * count, 0.0f); // w 0: skinned as it is, until the first step
    D3D11_BUFFER_DESC out{};
    out.ByteWidth = static_cast<UINT>(still.size() * 4);
    out.Usage = D3D11_USAGE_DEFAULT;
    out.BindFlags = D3D11_BIND_UNORDERED_ACCESS | D3D11_BIND_SHADER_RESOURCE;
    initial.pSysMem = still.data();
    model.cloth.Reset();
    model.clothView.Reset();
    ok = ok && SUCCEEDED(device->CreateBuffer(&out, &initial, &model.cloth));
    if (ok)
    {
        D3D11_UNORDERED_ACCESS_VIEW_DESC u{};
        u.Format = DXGI_FORMAT_R32G32B32A32_FLOAT;
        u.ViewDimension = D3D11_UAV_DIMENSION_BUFFER;
        u.Buffer.NumElements = 2 * count;
        D3D11_SHADER_RESOURCE_VIEW_DESC v{};
        v.Format = DXGI_FORMAT_R32G32B32A32_FLOAT;
        v.ViewDimension = D3D11_SRV_DIMENSION_BUFFER;
        v.Buffer.NumElements = 2 * count;
        ok = SUCCEEDED(device->CreateUnorderedAccessView(model.cloth.Get(), &u, &model.clothOutView)) &&
             SUCCEEDED(device->CreateShaderResourceView(model.cloth.Get(), &v, &model.clothView));
    }
    if (ok && !m_clothConstants)
    {
        D3D11_BUFFER_DESC cb{};
        cb.ByteWidth = sizeof(ClothConstants);
        cb.Usage = D3D11_USAGE_DYNAMIC;
        cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
        cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
        ok = SUCCEEDED(device->CreateBuffer(&cb, nullptr, &m_clothConstants));
    }
    if (!ok)
    {
        DL_LOG_ERROR("Models", "the buffers of the GPU's cloth failed: the CPU solves it");
        model.cloth.Reset();
        model.clothView.Reset();
        model.clothOutView.Reset();
        return false;
    }
    SetDebugName(model.cloth.Get(), "Models.Skinned.ClothOut");
    SetDebugName(model.clothState.Get(), "Models.Skinned.ClothState");
    model.clothFirst = mesh.firstVertex;
    model.clothCount = count;
    model.clothParticles = n;
    // the constants that do not change: the counts and the colours
    ClothConstants c{};
    c.counts[0] = n;
    c.counts[1] = count;
    c.counts[2] = static_cast<std::uint32_t>(mesh.capsules.size());
    c.kinds[0] = static_cast<std::uint32_t>(mesh.stretchColours.size()) - 1;
    c.kinds[1] = static_cast<std::uint32_t>(mesh.softColours.size()) - 1;
    c.kinds[2] = static_cast<std::uint32_t>(mesh.stretch.size() + mesh.soft.size());
    c.kinds[3] = static_cast<std::uint32_t>(mesh.attach.size());
    for (std::size_t i = 0; i < mesh.stretchColours.size(); ++i)
    {
        c.colours[i] = mesh.stretchColours[i];
    }
    const std::uint32_t softFirst = static_cast<std::uint32_t>(mesh.stretch.size());
    for (std::size_t i = 0; i < mesh.softColours.size(); ++i)
    {
        c.colours[kMaxColours + 1 + i] = softFirst + mesh.softColours[i];
    }
    const std::uint32_t limitFirst =
        static_cast<std::uint32_t>(mesh.stretch.size() + mesh.soft.size() + mesh.attach.size());
    for (std::size_t i = 0; i < mesh.limitColours.size(); ++i)
    {
        c.colours[2 * (kMaxColours + 1) + i] = limitFirst + mesh.limitColours[i];
    }
    c.steps[1] = static_cast<std::uint32_t>(mesh.limitColours.size()) - 1;
    c.steps[2] = mesh.columns;
    c.steps[3] = mesh.band;
    for (std::size_t k = 0; k < mesh.capsules.size(); ++k)
    {
        c.capsules[4 * k][3] = mesh.capsules[k].radius;
    }
    model.clothConstants.resize(sizeof(ClothConstants));
    std::memcpy(model.clothConstants.data(), &c, sizeof(c));
    DL_LOG_INFO("Models", "the cloth on the GPU: %u particles, %u drawn vertices, one group of %u threads", n, count,
                kThreads);
    return true;
}

void Models::StepSkinnedCloth(int index, const ClothMesh& mesh, const Cloth& cloth, const ClothSettings& given,
                              const ClothCheck* check)
{
    const ClothSettings settings = Sane(given); // as the CPU's Update takes them
    if (index < 0 || index >= static_cast<int>(m_skinnedModels.size()))
    {
        return;
    }
    GpuSkinned& model = m_skinnedModels[static_cast<std::size_t>(index)];
    const std::uint32_t n = model.clothParticles;
    if (!model.clothOutView || cloth.Targets().size() != 3u * n || cloth.LastTargets().size() != 3u * n ||
        cloth.SkinnedNormals().size() != 3u * model.clothCount)
    {
        return; // a broken pose: nothing this frame, the cloth is set on the body at the next good one
    }
    ClothConstants c{};
    std::memcpy(&c, model.clothConstants.data(), sizeof(c));
    const ClothSchedule& plan = cloth.Schedule();
    c.counts[3] = plan.fresh ? 1u : 0u;
    c.steps[0] = static_cast<std::uint32_t>(plan.steps);
    c.timing[0] = plan.h;
    c.timing[1] = plan.startLeftover;
    c.timing[2] = plan.dt;
    c.timing[3] = plan.inertia;
    for (int k = 0; k < 3; ++k)
    {
        c.gravity[k] = plan.gravity[k];
    }
    c.gravity[3] = settings.damping;
    c.solve[0] = settings.stretchCompliance;
    c.solve[1] = settings.bendCompliance;
    c.solve[2] = settings.maxDistance;
    c.solve[3] = settings.thickness;
    c.rub[0] = settings.friction;
    for (int r = 0; r < 4; ++r)
    {
        for (int k = 0; k < 3; ++k)
        {
            c.move[r][k] = plan.move.m[r][k];
        }
    }
    for (std::size_t k = 0; k < mesh.capsules.size() && k < kMaxCapsules; ++k)
    {
        for (int j = 0; j < 3; ++j)
        {
            c.capsules[4 * k][j] = cloth.LastCaps()[6 * k + j];
            c.capsules[4 * k + 1][j] = cloth.LastCaps()[6 * k + 3 + j];
            c.capsules[4 * k + 2][j] = cloth.Caps()[6 * k + j];
            c.capsules[4 * k + 3][j] = cloth.Caps()[6 * k + 3 + j];
        }
    }
    std::memcpy(model.clothConstants.data(), &c, sizeof(c));
    // t2: the last frame's targets, this frame's, the skinned normals, a float4 each; then per particle the body
    // vertex under it (w: the gap at rest) and its normal (w: 1 when there is one), then the last frame's of both; then the cage's normals as the bones have it
    model.clothBody.assign((7 * n + model.clothCount) * 4, 0.0f);
    const auto put = [&model](std::size_t at, const std::vector<float>& from, std::size_t count)
    {
        for (std::size_t i = 0; i < count; ++i)
        {
            std::copy_n(&from[3 * i], 3, &model.clothBody[4 * (at + i)]);
        }
    };
    put(0, cloth.LastTargets(), n);
    put(n, cloth.Targets(), n);
    put(2 * n, cloth.SkinnedNormals(), model.clothCount);
    put(6 * n + model.clothCount, cloth.BodyNormals(), n);
    const std::size_t under = 2 * n + model.clothCount;
    const bool unders = cloth.Under().size() == 6u * n && cloth.LastUnder().size() == 6u * n;
    for (std::uint32_t i = 0; i < n && i < mesh.under.size() && unders; ++i)
    {
        if (mesh.under[i] != kNoUnder)
        {
            float* q = &model.clothBody[4 * (under + i)];
            float* up = &model.clothBody[4 * (under + n + i)];
            std::copy_n(&cloth.Under()[6 * i], 3, q);
            std::copy_n(&cloth.Under()[6 * i + 3], 3, up);
            q[3] = mesh.underGap[i];
            up[3] = 1.0f;
            std::copy_n(&cloth.LastUnder()[6 * i], 3, &model.clothBody[4 * (under + 2 * n + i)]);
            std::copy_n(&cloth.LastUnder()[6 * i + 3], 3, &model.clothBody[4 * (under + 3 * n + i)]);
        }
    }
    model.clothCheck = check != nullptr ? check->drawn : std::vector<float>{};
    model.clothStart.clear();
    model.clothBroken = false;
    if (check != nullptr && check->start.size() == 6u * n)
    {
        model.clothStart.assign(8u * n, 0.0f); // places, then velocities, a float4 each
        for (std::uint32_t i = 0; i < 2 * n; ++i)
        {
            std::copy_n(&check->start[3 * i], 3, &model.clothStart[4 * i]);
        }
        // once every 60 steps a NaN in a free particle's velocity: the shader must find it and set the cloth on
        // the body (a NaN from any source not guarded on the CPU would otherwise stay in the state for good)
        const auto freeOne =
            std::find_if(mesh.inverseMass.begin(), mesh.inverseMass.end(), [](float w) { return w > 0.0f; });
        if (m_clothGpuFrames % 60 == 30 && freeOne != mesh.inverseMass.end())
        {
            const auto i = static_cast<std::size_t>(freeOne - mesh.inverseMass.begin());
            model.clothStart[4 * (n + i)] = std::numeric_limits<float>::quiet_NaN();
            model.clothBroken = true;
        }
    }
    model.clothStep = true;
}

void Models::StepClothNow(ID3D11DeviceContext* context, GpuSkinned& model)
{
    if (!model.clothStep || !m_clothShader || !m_clothConstants)
    {
        return;
    }
    model.clothStep = false;
    D3D11_MAPPED_SUBRESOURCE map{};
    if (FAILED(context->Map(m_clothConstants.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &map)))
    {
        return;
    }
    std::memcpy(map.pData, model.clothConstants.data(), model.clothConstants.size());
    context->Unmap(m_clothConstants.Get(), 0);
    if (FAILED(context->Map(model.clothInputs[2].Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &map)))
    {
        return;
    }
    std::memcpy(map.pData, model.clothBody.data(), model.clothBody.size() * sizeof(float));
    context->Unmap(model.clothInputs[2].Get(), 0);
    if (!model.clothStart.empty()) // a check: the GPU starts from the CPU's state
    {
        context->UpdateSubresource(model.clothState.Get(), 0, nullptr, model.clothStart.data(), 0, 0);
    }
    // the output must not be bound for reading while the shader writes it
    ID3D11ShaderResourceView* noView = nullptr;
    context->VSSetShaderResources(15, 1, &noView);
    {
        const GpuScope time(m_timer, context, GpuTimer::kCloth);
        context->CSSetShader(m_clothShader.Get(), nullptr, 0);
        ID3D11Buffer* constants = m_clothConstants.Get();
        context->CSSetConstantBuffers(0, 1, &constants);
        ID3D11ShaderResourceView* inputs[6];
        for (std::size_t i = 0; i < 6; ++i)
        {
            inputs[i] = model.clothInputViews[i].Get();
        }
        context->CSSetShaderResources(0, 6, inputs);
        ID3D11UnorderedAccessView* outputs[2] = {model.clothStateView.Get(), model.clothOutView.Get()};
        context->CSSetUnorderedAccessViews(0, 2, outputs, nullptr);
        context->Dispatch(1, 1, 1);
        ID3D11UnorderedAccessView* noOutputs[2] = {};
        context->CSSetUnorderedAccessViews(0, 2, noOutputs, nullptr);
        ID3D11ShaderResourceView* noInputs[6] = {};
        context->CSSetShaderResources(0, 6, noInputs);
        context->CSSetShader(nullptr, nullptr, 0);
    }
    // the time (of the frame before: the timer reads its queries a few frames late), summed and logged every 600
    // steps (about 10 s); perf.ps1's title line belongs to the town session
    if (m_timer != nullptr && m_timer->Valid())
    {
        m_clothGpuMs += m_timer->Ms(GpuTimer::kCloth);
    }
    ++m_clothGpuFrames;
    // [cloth] gpu 2: the output read back and compared with the CPU's cloth of the same frame
    if (!model.clothCheck.empty())
    {
        if (!model.clothReadBack)
        {
            D3D11_BUFFER_DESC desc{};
            model.cloth->GetDesc(&desc);
            desc.Usage = D3D11_USAGE_STAGING;
            desc.BindFlags = 0;
            desc.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
            m_device->CreateBuffer(&desc, nullptr, &model.clothReadBack);
        }
        if (model.clothReadBack)
        {
            context->CopyResource(model.clothReadBack.Get(), model.cloth.Get());
            if (SUCCEEDED(context->Map(model.clothReadBack.Get(), 0, D3D11_MAP_READ, 0, &map)))
            {
                const float* gpu = static_cast<const float*>(map.pData);
                if (model.clothBroken) // started from a NaN: not the CPU's step, only all numbers asked for
                {
                    ++m_clothBrokenTried;
                    m_clothBrokenCleared += std::all_of(gpu, gpu + model.clothCheck.size(),
                                                        [](float v) { return std::isfinite(v); });
                }
                for (std::size_t i = 0; i < model.clothCheck.size() && !model.clothBroken; ++i)
                {
                    const float d = std::fabs(gpu[i] - model.clothCheck[i]);
                    float& worst = i % 8 < 4 ? m_clothWorst : m_clothWorstNormal;
                    worst = std::max(worst, d);
                }
                context->Unmap(model.clothReadBack.Get(), 0);
            }
        }
    }
    if (m_clothGpuFrames >= 600 || (!model.clothCheck.empty() && m_clothGpuFrames % 60 == 0))
    {
        DL_LOG_INFO("Models",
                    "cloth: GPU %.4f ms a frame over %d frames; largest difference from the CPU in a frame: "
                    "%.2e m of a place, %.2e of a normal; a NaN put into the state %d times, cleared %d",
                    m_clothGpuFrames > 0 ? m_clothGpuMs / m_clothGpuFrames : 0.0, m_clothGpuFrames,
                    static_cast<double>(m_clothWorst), static_cast<double>(m_clothWorstNormal), m_clothBrokenTried,
                    m_clothBrokenCleared);
        m_clothGpuMs = 0.0;
        m_clothGpuFrames = 0;
        m_clothWorst = 0.0f;
        m_clothWorstNormal = 0.0f;
    }
}

} // namespace dl
