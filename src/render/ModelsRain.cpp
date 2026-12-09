// ModelsRain.cpp - the rain of B (docs/DESIGN.md 6.11).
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

// The rain of B (6.11): the drops (a vertex and a pixel shader of shaders/rain_drops.hlsl, no vertex buffer: the quads
// are made from SV_VertexID and SV_InstanceID), the rings on the ground (the pixel shader of shaders/rain.hlsl, the
// vertex shader is the one of the ripple), their constants and the blend that lays them over the picture: result =
// source.rgb + picture * (1 - source.a). The two halves are independent: when one cannot be made the other still is,
// and the log says why.
bool Models::CreateRainResources()
{
    m_rainPixelShader.Reset();
    m_rainBuffer.Reset();
    m_rainDropVertexShader.Reset();
    m_rainDropPixelShader.Reset();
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

    // the rings on the ground
    ComPtr<ID3DBlob> ringBlob;
    if (!CompileShader(kRainShaderPath, "PSMain", "ps_5_0", ringBlob))
    {
        DL_LOG_ERROR("Models", "the rings of the rain are off: %s did not compile", kRainShaderPath);
    }
    else if (FAILED(m_device->CreatePixelShader(ringBlob->GetBufferPointer(), ringBlob->GetBufferSize(), nullptr,
                                                &m_rainPixelShader)) ||
             !makeBuffer(sizeof(RainRingConstants), m_rainBuffer, "Models.Rain.Rings.CB"))
    {
        DL_LOG_ERROR("Models", "the rings of the rain are off: their shader objects failed");
        m_rainPixelShader.Reset();
        m_rainBuffer.Reset();
    }
    else
    {
        SetDebugName(m_rainPixelShader.Get(), "Models.Rain.Rings.PS");
    }

    // the drops
    ComPtr<ID3DBlob> vsBlob;
    ComPtr<ID3DBlob> psBlob;
    if (!CompileShader(kRainDropsShaderPath, "VSMain", "vs_5_0", vsBlob) ||
        !CompileShader(kRainDropsShaderPath, "PSMain", "ps_5_0", psBlob))
    {
        DL_LOG_ERROR("Models", "the drops of the rain are off: %s did not compile", kRainDropsShaderPath);
    }
    else if (FAILED(m_device->CreateVertexShader(vsBlob->GetBufferPointer(), vsBlob->GetBufferSize(), nullptr,
                                                 &m_rainDropVertexShader)) ||
             FAILED(m_device->CreatePixelShader(psBlob->GetBufferPointer(), psBlob->GetBufferSize(), nullptr,
                                                &m_rainDropPixelShader)) ||
             !makeBuffer(sizeof(RainDropConstants), m_rainDropBuffer, "Models.Rain.Drops.CB"))
    {
        DL_LOG_ERROR("Models", "the drops of the rain are off: their shader objects failed");
        m_rainDropVertexShader.Reset();
        m_rainDropPixelShader.Reset();
        m_rainDropBuffer.Reset();
    }
    else
    {
        SetDebugName(m_rainDropVertexShader.Get(), "Models.Rain.Drops.VS");
        SetDebugName(m_rainDropPixelShader.Get(), "Models.Rain.Drops.PS");
    }
    return (m_rainPixelShader && m_rainBuffer) || (m_rainDropVertexShader && m_rainDropPixelShader && m_rainDropBuffer);
}

void Models::DrawRain(ID3D11DeviceContext* context, int layer, const XMMATRIX& view, const XMMATRIX& projection,
                      const XMFLOAT3& eye)
{
    const bool plain = m_debugView == kDebugViewPlain;
    if (layer != 1 || plain || !m_rainBlend || !(m_lighting.style > 0.0f) || !(m_rain.amount > 0.0f))
    {
        return; // the rain is for B, and not in the plain view
    }
    const bool dropsReady = m_rainDropVertexShader && m_rainDropPixelShader && m_rainDropBuffer;
    const bool ringsReady = m_rainPixelShader && m_rainBuffer && m_rain.rings > 0.0f;
    if (!dropsReady && !ringsReady)
    {
        return;
    }
    ComPtr<ID3D11RenderTargetView> target;
    ComPtr<ID3D11DepthStencilView> depthView;
    context->OMGetRenderTargets(1, target.GetAddressOf(), depthView.GetAddressOf());
    if (!target || !depthView)
    {
        return;
    }
    ComPtr<ID3D11Resource> depthResource;
    depthView->GetResource(&depthResource);
    ComPtr<ID3D11Texture2D> depthTexture;
    if (FAILED(depthResource.As(&depthTexture)))
    {
        return;
    }
    D3D11_TEXTURE2D_DESC depthDesc{};
    depthTexture->GetDesc(&depthDesc);
    // the rings read the depth; the drops only test against it (the depth view stays bound for them)
    ID3D11ShaderResourceView* depthRead = ringsReady ? DepthViewOf(depthResource.Get()) : nullptr;
    if (ringsReady && depthRead == nullptr && !m_rainDepthWarned)
    {
        m_rainDepthWarned = true;
        DL_LOG_WARN("Models", "the rings of the rain are off: the depth buffer cannot be read in a shader");
    }
    const GpuScope rainTime(m_timer, context, GpuTimer::kRain);
    // the camera: its axes are the rows of the transposed view (docs/CONVENTIONS.md), unit length
    const XMMATRIX axes = XMMatrixTranspose(view);
    RainView rv;
    rv.tanAcross = 1.0f / XMVectorGetX(projection.r[0]);
    rv.tanUp = 1.0f / XMVectorGetY(projection.r[1]);
    rv.nearZ = kNearPlane;
    rv.farZ = kFarPlane;
    rv.widthPixels = static_cast<float>(depthDesc.Width);
    rv.heightPixels = static_cast<float>(depthDesc.Height);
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
    const Theme moon = ThemeOf(1);
    XMFLOAT3 toMoon{};
    XMStoreFloat3(&toMoon, XMVector3Normalize(XMLoadFloat3(&moon.toLight)));
    rv.travel[0] = -toMoon.x;
    rv.travel[1] = -toMoon.y;
    rv.travel[2] = -toMoon.z;
    rv.lantern[0] = m_lantern.x;
    rv.lantern[1] = m_lantern.y;
    rv.lantern[2] = m_lantern.z;
    rv.lantern[3] = m_lantern.w;
    rv.seaLevel = m_seaLevel;
    rv.clearance = m_clearance;
    D3D11_MAPPED_SUBRESOURCE mapped{};

    // ---- the drops: quads that live in the world, tested against the depth of the picture (a wall hides what is
    // behind it), not written; the frame buffer, the lamps and the shadow map are the ones of the picture of B
    if (dropsReady)
    {
        const RainDropConstants constants = MakeRainDrops(m_rain, layer, plain, rv);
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

    // ---- the rings on the ground: a pass over the depth, as the ink lines are
    if (ringsReady && depthRead != nullptr)
    {
        const RainRingConstants constants = MakeRainRings(m_rain, layer, plain, rv);
        if (SUCCEEDED(context->Map(m_rainBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
        {
            std::memcpy(mapped.pData, &constants, sizeof(constants));
            context->Unmap(m_rainBuffer.Get(), 0);
            // the depth cannot be read while it is bound for writing: the picture is bound without it for this pass
            ID3D11RenderTargetView* colour = target.Get();
            context->OMSetRenderTargets(1, &colour, nullptr);
            context->OMSetBlendState(m_rainBlend.Get(), nullptr, 0xffffffff);
            context->OMSetDepthStencilState(m_noDepthState.Get(), 0);
            context->RSSetState(m_noCullState.Get());
            context->IASetInputLayout(nullptr); // the vertex shader makes its positions from SV_VertexID
            context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
            context->VSSetShader(m_rippleVertexShader.Get(), nullptr, 0);
            context->PSSetShader(m_rainPixelShader.Get(), nullptr, 0);
            ID3D11Buffer* ringConstants = m_rainBuffer.Get();
            context->PSSetConstantBuffers(
                3, 1, &ringConstants); // b0 to b2 stay as the scene left them: the frame, the shadow
            context->PSSetShaderResources(1, 1, &depthRead); // t0 is the shadow map of the scene: left alone
            context->Draw(3, 0);
            ID3D11ShaderResourceView* none[1] = {}; // the depth must not stay bound for reading: it is written again
            context->PSSetShaderResources(1, 1, none);
            context->OMSetRenderTargets(1, &colour, depthView.Get());
            ++m_drawCalls;
        }
    }
    BindScenePipeline(context); // the shaders, the states and the buffers of the scene again
}

} // namespace dl
