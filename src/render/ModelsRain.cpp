// ModelsRain.cpp - the rain of the storm night (docs/DESIGN.md 6.11).
#include "render/ModelsInternal.h"

#include "render/Projection.h"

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

    // the drops (their shaders: BuildShaders, which logged why when they failed)
    if (!m_rainDropVertexShader || !m_rainDropPixelShader)
    {
        DL_LOG_ERROR("Models", "the drops of the rain are off: %s did not compile", kRainDropsShaderPath);
        m_rainDropVertexShader.Reset();
        m_rainDropPixelShader.Reset();
        return false;
    }
    D3D11_BUFFER_DESC cb{};
    cb.Usage = D3D11_USAGE_DYNAMIC;
    cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
    cb.ByteWidth = sizeof(RainDropConstants);
    if (FAILED(m_device->CreateBuffer(&cb, nullptr, &m_rainDropBuffer)))
    {
        DL_LOG_ERROR("Models", "the drops of the rain are off: their constant buffer failed");
        m_rainDropBuffer.Reset();
        m_rainDropVertexShader.Reset();
        m_rainDropPixelShader.Reset();
        return false;
    }
    SetDebugName(m_rainDropBuffer.Get(), "Models.Rain.Drops.CB");
    return true;
}

void Models::DrawRain(ID3D11DeviceContext* context, const LightingSet& light, const XMMATRIX& projection)
{
    const bool plain = m_debugView == kDebugViewPlain;
    if (!(light.rain > 0.0f) || plain || !m_rainBlend || !(m_lighting.style > 0.0f) || !(m_rain.amount > 0.0f))
    {
        return; // the rain is for a set with rain, and not in the plain view
    }
    if (!m_rainDropVertexShader || !m_rainDropPixelShader || !m_rainDropBuffer)
    {
        return;
    }
    D3D11_VIEWPORT viewport{};
    UINT viewportCount = 1;
    context->RSGetViewports(&viewportCount, &viewport);
    const GpuScope rainTime(m_timer, context, GpuTimer::kRain);
    RainView rv;
    rv.tanUp = 1.0f / XMVectorGetY(projection.r[1]);
    rv.widthPixels = viewport.Width;
    rv.heightPixels = viewport.Height;
    rv.time = m_time;
    // the rain falls the way the moonlight travels (6.11), less the slant of [rain]: from the moon to the ground
    XMFLOAT3 toMoon{};
    XMStoreFloat3(&toMoon, XMVector3Normalize(XMVectorSet(light.toLight[0], light.toLight[1], light.toLight[2], 0.0f)));
    rv.travel[0] = -toMoon.x;
    rv.travel[1] = -toMoon.y;
    rv.travel[2] = -toMoon.z;
    rv.seaLevel = m_seaLevel;
    rv.clearance = m_clearance;
    D3D11_MAPPED_SUBRESOURCE mapped{};

    // the drops: quads that live in the world, tested against the depth of the picture (a wall hides what is behind
    // it), not written; the frame buffer, the lamps and the shadow map are the ones of the picture with rain
    const RainDropConstants constants = MakeRainDrops(m_rain, light.rain, plain, rv);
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
        context->VSSetShader(m_rainDropVertexShader.Get(), nullptr, 0);
        context->PSSetShader(m_rainDropPixelShader.Get(), nullptr, 0);
        ID3D11Buffer* dropConstants = m_rainDropBuffer.Get();
        context->VSSetConstantBuffers(3, 1, &dropConstants); // b0 to b2 stay as the scene left them
        context->PSSetConstantBuffers(3, 1, &dropConstants);
        context->DrawInstanced(6, static_cast<UINT>(instances), 0, 0);
        ++m_drawCalls;
        // the splashes: a quad for each cell of the ground before the camera, its height read from the map of the cover by the
        // vertex shader; without that map nothing says where the ground lies, and there are none
        const UINT splashes = static_cast<UINT>(constants.counts[3] * constants.counts[3]);
        if (m_splashVertexShader && m_splashPixelShader && m_coverMap && constants.look[3] > 0.0f)
        {
            ID3D11ShaderResourceView* cover = m_coverMap.Get();
            context->VSSetShaderResources(22, 1, &cover);
            context->VSSetShader(m_splashVertexShader.Get(), nullptr, 0);
            context->PSSetShader(m_splashPixelShader.Get(), nullptr, 0);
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
