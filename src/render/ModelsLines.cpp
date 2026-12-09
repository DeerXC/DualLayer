// ModelsLines.cpp - the ink lines over the opaque picture (docs/DESIGN.md 6.10).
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

// The ink lines (6.10): the pixel shader of shaders/lines.hlsl (the vertex shader is the one of the ripple), its
// constants and the blend that lays the ink over the picture: result = source.rgb + picture * (1 - source.a). Nothing
// else needs them: when they cannot be made the lines are off and the log says why.
bool Models::CreateLineResources()
{
    m_linePixelShader.Reset();
    m_lineBuffer.Reset();
    m_lineBlend.Reset();
    ComPtr<ID3DBlob> psBlob;
    if (!CompileShader(kLinesShaderPath, "PSMain", "ps_5_0", psBlob))
    {
        DL_LOG_ERROR("Models", "the ink lines are off: %s did not compile", kLinesShaderPath);
        return false;
    }
    HRESULT hr =
        m_device->CreatePixelShader(psBlob->GetBufferPointer(), psBlob->GetBufferSize(), nullptr, &m_linePixelShader);
    if (SUCCEEDED(hr))
    {
        D3D11_BUFFER_DESC cb{};
        cb.Usage = D3D11_USAGE_DYNAMIC;
        cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
        cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
        cb.ByteWidth = sizeof(LineConstants);
        hr = m_device->CreateBuffer(&cb, nullptr, &m_lineBuffer);
    }
    if (SUCCEEDED(hr))
    {
        D3D11_BLEND_DESC blend{};
        blend.RenderTarget[0].BlendEnable = TRUE;
        blend.RenderTarget[0].SrcBlend = D3D11_BLEND_ONE;
        blend.RenderTarget[0].DestBlend = D3D11_BLEND_INV_SRC_ALPHA;
        blend.RenderTarget[0].BlendOp = D3D11_BLEND_OP_ADD;
        blend.RenderTarget[0].SrcBlendAlpha = D3D11_BLEND_ZERO;
        blend.RenderTarget[0].DestBlendAlpha = D3D11_BLEND_ONE;
        blend.RenderTarget[0].BlendOpAlpha = D3D11_BLEND_OP_ADD;
        blend.RenderTarget[0].RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
        hr = m_device->CreateBlendState(&blend, &m_lineBlend);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the ink lines are off: their shader objects failed (0x%08X)",
                     static_cast<unsigned>(hr));
        m_linePixelShader.Reset();
        m_lineBuffer.Reset();
        m_lineBlend.Reset();
        return false;
    }
    SetDebugName(m_linePixelShader.Get(), "Models.Lines.PS");
    SetDebugName(m_lineBuffer.Get(), "Models.Lines.CB");
    SetDebugName(m_lineBlend.Get(), "Models.Lines.BlendState");
    return true;
}

// The shader view of the depth texture of a picture: the two ripple pictures have theirs; the one of the screen (the
// depth of Device) is made the first time and kept while that texture lives. nullptr when it cannot be read.
ID3D11ShaderResourceView* Models::DepthViewOf(ID3D11Resource* depth)
{
    for (const LayerTarget& target : m_targets)
    {
        if (target.depth.Get() == depth && target.depthShaderView)
        {
            return target.depthShaderView.Get();
        }
    }
    if (m_screenDepth.Get() == depth && m_screenDepthView)
    {
        return m_screenDepthView.Get();
    }
    m_screenDepthView.Reset();
    m_screenDepth.Reset();
    ComPtr<ID3D11Texture2D> texture;
    if (FAILED(depth->QueryInterface(IID_PPV_ARGS(&texture))))
    {
        return nullptr;
    }
    D3D11_TEXTURE2D_DESC desc{};
    texture->GetDesc(&desc);
    if (desc.Format != DXGI_FORMAT_R32_TYPELESS || (desc.BindFlags & D3D11_BIND_SHADER_RESOURCE) == 0)
    {
        return nullptr; // a depth buffer of another kind (Device.cpp makes the one of the screen typeless and readable)
    }
    D3D11_SHADER_RESOURCE_VIEW_DESC read{};
    read.Format = DXGI_FORMAT_R32_FLOAT;
    read.ViewDimension = D3D11_SRV_DIMENSION_TEXTURE2D;
    read.Texture2D.MostDetailedMip = 0;
    read.Texture2D.MipLevels = 1;
    if (FAILED(m_device->CreateShaderResourceView(depth, &read, &m_screenDepthView)))
    {
        return nullptr;
    }
    m_screenDepth = depth;
    SetDebugName(m_screenDepthView.Get(), "Models.Lines.ScreenDepth.SRV");
    return m_screenDepthView.Get();
}

void Models::DrawLines(ID3D11DeviceContext* context, int layer, const XMMATRIX& projection)
{
    const float master = m_debugView == kDebugViewPlain ? 0.0f : m_lighting.style; // the plain view has no line
    if (!m_linePixelShader || !m_lineBuffer || !m_lineBlend || !(master > 0.0f) || !(m_lines.amount > 0.0f))
    {
        return;
    }
    const GpuScope linesTime(m_timer, context, GpuTimer::kLines);
    ComPtr<ID3D11RenderTargetView> target;
    ComPtr<ID3D11DepthStencilView> depthView;
    context->OMGetRenderTargets(1, target.GetAddressOf(), depthView.GetAddressOf());
    if (!target || !depthView)
    {
        return;
    }
    ComPtr<ID3D11Resource> depthResource;
    depthView->GetResource(&depthResource);
    ID3D11ShaderResourceView* depthRead = DepthViewOf(depthResource.Get());
    ComPtr<ID3D11Texture2D> depthTexture;
    if (depthRead == nullptr || FAILED(depthResource.As(&depthTexture)))
    {
        if (!m_lineDepthWarned)
        {
            m_lineDepthWarned = true;
            DL_LOG_WARN("Models", "the ink lines are off: the depth buffer cannot be read in a shader");
        }
        return;
    }
    D3D11_TEXTURE2D_DESC depthDesc{};
    depthTexture->GetDesc(&depthDesc);
    const LineConstants constants =
        MakeLines(m_lines, layer, master, XMVectorGetY(projection.r[1]), static_cast<float>(depthDesc.Height),
                  kNearPlane, kFarPlane, XMVectorGetX(projection.r[0]));
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(context->Map(m_lineBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        return;
    }
    std::memcpy(mapped.pData, &constants, sizeof(constants));
    context->Unmap(m_lineBuffer.Get(), 0);
    // the depth cannot be read while it is bound for writing: the picture is bound without it for this pass
    ID3D11RenderTargetView* colour = target.Get();
    context->OMSetRenderTargets(1, &colour, nullptr);
    context->OMSetBlendState(m_lineBlend.Get(), nullptr, 0xffffffff);
    context->OMSetDepthStencilState(m_noDepthState.Get(), 0);
    context->RSSetState(m_noCullState.Get());
    context->IASetInputLayout(nullptr); // the vertex shader makes its positions from SV_VertexID
    context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    context->VSSetShader(m_rippleVertexShader.Get(), nullptr, 0);
    context->PSSetShader(m_linePixelShader.Get(), nullptr, 0);
    ID3D11Buffer* lineConstants = m_lineBuffer.Get();
    context->PSSetConstantBuffers(0, 1, &lineConstants);
    context->PSSetShaderResources(1, 1, &depthRead); // t0 is the shadow map of the scene: left alone
    context->Draw(3, 0);
    ID3D11ShaderResourceView* none[1] = {}; // the depth must not stay bound for reading: it is written again
    context->PSSetShaderResources(1, 1, none);
    context->OMSetRenderTargets(1, &colour, depthView.Get());
    BindScenePipeline(context); // the shaders, the states and the buffers of the scene again
    ++m_drawCalls;
}

} // namespace dl
