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
// are made from SV_VertexID and SV_InstanceID), the rings on the ground (the pixel shader of shaders/rain.hlsl, the
// vertex shader is the one of the ripple), their constants and the blend that lays them over the picture: result =
// source.rgb + picture * (1 - source.a). The two halves are independent: when one cannot be made the other still is,
// and the log says why.
bool Models::CreateRainResources()
{
    m_rainBuffer.Reset();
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

    const auto makeBuffer = [&](UINT bytes, ComPtr<ID3D11Buffer>& target, const char* name)
    {
        D3D11_BUFFER_DESC cb{};
        cb.Usage = D3D11_USAGE_DYNAMIC;
        cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
        cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
        cb.ByteWidth = bytes;
        if (FAILED(m_device->CreateBuffer(&cb, nullptr, &target)))
        {
            target.Reset();
            return false;
        }
        SetDebugName(target.Get(), name);
        return true;
    };

    // the rings on the ground (their shader: BuildShaders, which logged why when it failed)
    if (!m_rainPixelShader)
    {
        DL_LOG_ERROR("Models", "the rings of the rain are off: %s did not compile", kRainShaderPath);
    }
    else if (!makeBuffer(sizeof(RainRingConstants), m_rainBuffer, "Models.Rain.Rings.CB"))
    {
        DL_LOG_ERROR("Models", "the rings of the rain are off: their constant buffer failed");
        m_rainPixelShader.Reset();
    }

    // the drops
    if (!m_rainDropVertexShader || !m_rainDropPixelShader)
    {
        DL_LOG_ERROR("Models", "the drops of the rain are off: %s did not compile", kRainDropsShaderPath);
        m_rainDropVertexShader.Reset();
        m_rainDropPixelShader.Reset();
    }
    else if (!makeBuffer(sizeof(RainDropConstants), m_rainDropBuffer, "Models.Rain.Drops.CB"))
    {
        DL_LOG_ERROR("Models", "the drops of the rain are off: their constant buffer failed");
        m_rainDropVertexShader.Reset();
        m_rainDropPixelShader.Reset();
    }
    return (m_rainPixelShader && m_rainBuffer) || (m_rainDropVertexShader && m_rainDropPixelShader && m_rainDropBuffer);
}

void Models::DrawRain(ID3D11DeviceContext* context, int layer, const XMMATRIX& view, const XMMATRIX& projection,
                      const XMFLOAT3& eye)
{
    const bool plain = m_debugView == kDebugViewPlain;
    const LightingSet& light = LightingOf(layer);
    if (!(light.rain > 0.0f) || plain || !m_rainBlend || !(m_lighting.style > 0.0f) || !(m_rain.amount > 0.0f))
    {
        return; // the rain is for a set with rain, and not in the plain view
    }
    const bool dropsReady = m_rainDropVertexShader && m_rainDropPixelShader && m_rainDropBuffer;
    const bool ringsReady = m_rainPixelShader && m_rainBuffer && m_rain.rings > 0.0f;
    if (!dropsReady && !ringsReady)
    {
        return;
    }
    D3D11_VIEWPORT viewport{};
    UINT viewportCount = 1;
    context->RSGetViewports(&viewportCount, &viewport);
    // the rings read the depth at one sample (CopyForReflection; none: it has said why); the drops test against the
    // picture's own depth, which stays bound
    ID3D11ShaderResourceView* depthRead = m_reflectDepthView.Get();
    const GpuScope rainTime(m_timer, context, GpuTimer::kRain);
    // the camera: its axes are the rows of the transposed view (docs/CONVENTIONS.md), unit length
    const XMMATRIX axes = XMMatrixTranspose(view);
    RainView rv;
    rv.tanAcross = 1.0f / XMVectorGetX(projection.r[0]);
    rv.tanUp = 1.0f / XMVectorGetY(projection.r[1]);
    rv.nearZ = kNearPlane;
    rv.farZ = kFarPlane;
    rv.widthPixels = viewport.Width;
    rv.heightPixels = viewport.Height;
    rv.time = m_time;
    XMFLOAT3 axis{};
    XMStoreFloat3(&axis, axes.r[0]);
    rv.right[0] = axis.x;
    rv.right[1] = axis.y;
    rv.right[2] = axis.z;
    XMStoreFloat3(&axis, axes.r[1]);
    rv.up[0] = axis.x;
    rv.up[1] = axis.y;
    rv.up[2] = axis.z;
    XMStoreFloat3(&axis, axes.r[2]);
    rv.forward[0] = axis.x;
    rv.forward[1] = axis.y;
    rv.forward[2] = axis.z;
    rv.eye[0] = eye.x;
    rv.eye[1] = eye.y;
    rv.eye[2] = eye.z;
    // the rain falls the way the moonlight travels (6.11), less the slant of [rain]: from the moon to the ground
    XMFLOAT3 toMoon{};
    XMStoreFloat3(&toMoon, XMVector3Normalize(XMVectorSet(light.toLight[0], light.toLight[1], light.toLight[2], 0.0f)));
    rv.travel[0] = -toMoon.x;
    rv.travel[1] = -toMoon.y;
    rv.travel[2] = -toMoon.z;
    rv.seaLevel = m_seaLevel;
    rv.clearance = m_clearance;
    D3D11_MAPPED_SUBRESOURCE mapped{};

    // ---- the drops: quads that live in the world, tested against the depth of the picture (a wall hides what is
    // behind it), not written; the frame buffer, the lamps and the shadow map are the ones of the picture with rain
    if (dropsReady)
    {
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
            ID3D11Buffer* noBuffer[1] = {};
            context->VSSetConstantBuffers(3, 1, noBuffer);
            context->PSSetConstantBuffers(3, 1, noBuffer);
            ++m_drawCalls;
        }
    }

    // ---- the rings on the ground: a pass over the depth
    if (ringsReady && depthRead != nullptr)
    {
        const RainRingConstants constants = MakeRainRings(m_rain, light.rain, plain, rv);
        if (SUCCEEDED(context->Map(m_rainBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
        {
            std::memcpy(mapped.pData, &constants, sizeof(constants));
            context->Unmap(m_rainBuffer.Get(), 0);
            context->OMSetBlendState(m_rainBlend.Get(), nullptr, 0xffffffff);
            ID3D11Buffer* ringConstants = m_rainBuffer.Get();
            context->PSSetConstantBuffers(
                3, 1, &ringConstants); // b0 to b2 stay as the scene left them: the frame, the shadow
            context->PSSetShaderResources(1, 1, &depthRead); // t0 is the shadow map of the scene: left alone
            DrawFullScreen(context, m_rainPixelShader.Get());
            ID3D11ShaderResourceView* none[1] = {}; // the copy must not stay bound: the next picture writes it again
            context->PSSetShaderResources(1, 1, none);
            ++m_drawCalls;
        }
    }
    BindScenePipeline(context); // the shaders, the states and the buffers of the scene again
}

} // namespace dl
