// ModelsRain.cpp - the rain of the storm night (docs/DESIGN.md 6.11).
#include "render/ModelsInternal.h"

#include <cstring>

using namespace DirectX;

namespace dl
{

// The rain of the storm night (6.11): the drops (a vertex and a pixel shader of shaders/rain_drops.hlsl, no vertex buffer: the quads
// are made from SV_VertexID and SV_InstanceID), their constants and the blend that lays them over the picture: result =
// source.rgb + picture * (1 - source.a). When they cannot be made the log says why.
bool Models::CreateRainResources()
{
    m_rainDropBuffer.Reset();
    m_rainBlend.Reset();
    D3D11_BLEND_DESC blend{};
    blend.RenderTarget[0].BlendEnable = TRUE;
    blend.RenderTarget[0].SrcBlend = D3D11_BLEND_ONE;
    blend.RenderTarget[0].DestBlend = D3D11_BLEND_INV_SRC_ALPHA;
    blend.RenderTarget[0].BlendOp = D3D11_BLEND_OP_ADD;
    blend.RenderTarget[0].SrcBlendAlpha = D3D11_BLEND_ZERO;
    blend.RenderTarget[0].DestBlendAlpha = D3D11_BLEND_ONE;
    blend.RenderTarget[0].BlendOpAlpha = D3D11_BLEND_OP_ADD;
    blend.RenderTarget[0].RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
    if (FAILED(m_device->CreateBlendState(&blend, &m_rainBlend)))
    {
        DL_LOG_ERROR("Models", "the rain is off: its blend state failed");
        return false;
    }
    SetDebugName(m_rainBlend.Get(), "Models.Rain.BlendState");

    D3D11_BUFFER_DESC cb{};
    cb.Usage = D3D11_USAGE_DYNAMIC;
    cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
    cb.ByteWidth = sizeof(RainDropConstants);
    if (FAILED(m_device->CreateBuffer(&cb, nullptr, &m_rainDropBuffer)))
    {
        DL_LOG_ERROR("Models", "the drops of the rain are off: their constant buffer failed");
        return false;
    }
    SetDebugName(m_rainDropBuffer.Get(), "Models.Rain.Drops.CB");
    // the drops (their shaders: BuildShaders, which logged why when they failed; F5 reads them again, so the buffer is made without them too)
    if (!m_shaders.dropsVS || !m_shaders.dropsPS)
    {
        DL_LOG_ERROR("Models", "the drops of the rain are off: %s did not compile", kRainDropsShaderPath);
        m_shaders.dropsVS.Reset();
        m_shaders.dropsPS.Reset();
        return false;
    }
    return true;
}

// Motes: the drops the eye has flown through come out in the day of the photo as specks of its light, in the same places, and fade.
RainHang Models::HangOf(int side, const D3D11_VIEWPORT& viewport) const
{
    RainHang h;
    const bool print = m_ripple.Active() && m_ripple.Opens() == LayerRipple::Shape::Print;
    h.speed = print ? m_ripple.FlySpeed() : 0.0f;
    h.motes = side == 1 && print ? LayerRipple::Smooth(0.6f, 1.0f, m_ripple.Opened()) : !m_ripple.Active() ? m_motes : 0.0f;
    h.pace = h.motes > 0.0f ? 0.0f : !m_ripple.Active() ? 1.0f : side == 0 ? m_ripple.OuterPace() : m_ripple.TargetPace();
    h.aspect = viewport.Width / viewport.Height;
    if (print)
    {
        h.print = PrintAt(m_ripple.Opened(), kPrintStands * m_ripple.Stands(), h.aspect).half;
        h.developed = m_ripple.PrintLight().developed;
    }
    std::memcpy(h.sun, LightingOf(Target()).sunColour, sizeof(h.sun));
    h.flown = print ? m_ripple.Flown() : h.motes > 0.0f ? LayerRipple::kFlies : 0.0f; // the motes stay where the flight ended
    return h;
}

void Models::DrawRain(ID3D11DeviceContext* context, const LightingSet& light, const XMMATRIX& projection, int side)
{
    const bool plain = m_debugView == kDebugViewPlain;
    D3D11_VIEWPORT viewport{};
    UINT viewportCount = 1;
    context->RSGetViewports(&viewportCount, &viewport);
    const RainHang hang = HangOf(side, viewport);
    const float rain = hang.motes > 0.0f ? 1.0f : light.rain;
    if (!(rain > 0.0f) || plain || !m_rainBlend || !(m_lighting.style > 0.0f) || !(m_rain.amount > 0.0f))
    {
        return; // the rain is for a set with rain, and not in the plain view
    }
    if (!m_shaders.dropsVS || !m_shaders.dropsPS || !m_rainDropBuffer)
    {
        return;
    }
    const GpuScope rainTime(m_timer, context, GpuTimer::kRain);
    RainView rv;
    rv.tanUp = 1.0f / XMVectorGetY(projection.r[1]);
    rv.widthPixels = viewport.Width;
    rv.heightPixels = viewport.Height;
    rv.time = hang.motes > 0.0f || (side == 0 && m_ripple.Active()) ? m_outerTime : m_time;
    // the rain falls the way the moonlight travels (6.11), less the slant of [rain]: from the moon to the ground; the motes hang where its drops hung
    const LightingSet& storm = hang.motes > 0.0f ? LightingOf(scene::SceneryOf(day::Moment::Night)) : light;
    XMFLOAT3 toMoon{};
    XMStoreFloat3(&toMoon, XMVector3Normalize(XMVectorSet(storm.toLight[0], storm.toLight[1], storm.toLight[2], 0.0f)));
    rv.travel[0] = -toMoon.x;
    rv.travel[1] = -toMoon.y;
    rv.travel[2] = -toMoon.z;
    rv.seaLevel = m_seaLevel;
    rv.clearance = m_clearance;
    D3D11_MAPPED_SUBRESOURCE mapped{};

    // the drops: quads that live in the world, tested against the depth of the picture (a wall hides what is behind
    // it), not written; the frame buffer, the lamps and the shadow map are the ones of the picture with rain
    RainDropConstants constants = MakeRainDrops(m_rain, rain, plain, rv);
    HangRain(constants, hang);
    const int instances = RainDropInstances(constants);
    if (instances > 0 && SUCCEEDED(context->Map(m_rainDropBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        std::memcpy(mapped.pData, &constants, sizeof(constants));
        context->Unmap(m_rainDropBuffer.Get(), 0);
        context->OMSetBlendState(m_rainBlend.Get(), nullptr, 0xffffffff);
        context->OMSetDepthStencilState(m_waterDepth.Get(), 0); // tested, not written
        context->RSSetState(m_noCullState.Get());
        context->IASetInputLayout(nullptr); // the vertex shader makes its quads from SV_VertexID and SV_InstanceID
        context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        context->VSSetShader(m_shaders.dropsVS.Get(), nullptr, 0);
        context->PSSetShader(m_shaders.dropsPS.Get(), nullptr, 0);
        ID3D11Buffer* dropConstants = m_rainDropBuffer.Get();
        context->VSSetConstantBuffers(3, 1, &dropConstants); // b0 to b2 stay as the scene left them
        context->PSSetConstantBuffers(3, 1, &dropConstants);
        // a hanging drop is a lens: it shows the photo upside down (the target's picture is drawn first: DrawRipple)
        ID3D11ShaderResourceView* day = side == 0 && hang.developed > 0.0f ? m_targets[1].shaderView.Get() : nullptr;
        ID3D11SamplerState* linear = m_sampler.Get();
        context->PSSetShaderResources(23, 1, &day);
        context->PSSetSamplers(3, 1, &linear);
        context->DrawInstanced(6, static_cast<UINT>(instances), 0, 0);
        ++m_drawCalls;
        day = nullptr;
        context->PSSetShaderResources(23, 1, &day);
        // the splashes: a quad for each cell of the ground before the camera, its height read from the map of the cover by the
        // vertex shader; without that map nothing says where the ground lies, and there are none
        const UINT splashes = static_cast<UINT>(constants.counts[3] * constants.counts[3]);
        if (m_shaders.splashVS && m_shaders.splashPS && m_coverMap && constants.look[3] > 0.0f && !(hang.motes > 0.0f))
        {
            ID3D11ShaderResourceView* cover = m_coverMap.Get();
            context->VSSetShaderResources(22, 1, &cover);
            context->VSSetShader(m_shaders.splashVS.Get(), nullptr, 0);
            context->PSSetShader(m_shaders.splashPS.Get(), nullptr, 0);
            context->DrawInstanced(6, splashes, 0, 0);
            ID3D11ShaderResourceView* none = nullptr; // another town draws into the map again: it must not stay bound
            context->VSSetShaderResources(22, 1, &none);
            ++m_drawCalls;
        }
        ID3D11Buffer* noBuffer[1] = {};
        context->VSSetConstantBuffers(3, 1, noBuffer);
        context->PSSetConstantBuffers(3, 1, noBuffer);
    }
    BindScenePipeline(context); // the shaders, the states and the buffers of the scene again
}

} // namespace dl
