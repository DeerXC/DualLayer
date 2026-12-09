// ModelsRipple.cpp - the switch: two off-screen pictures and the circle between them (render/LayerRipple.h).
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

bool Models::CreateRippleResources()
{
    ComPtr<ID3DBlob> vsBlob;
    ComPtr<ID3DBlob> psBlob;
    if (!CompileShader(kRippleShaderPath, "VSMain", "vs_5_0", vsBlob) ||
        !CompileShader(kRippleShaderPath, "PSMain", "ps_5_0", psBlob))
    {
        return false;
    }
    HRESULT hr = m_device->CreateVertexShader(vsBlob->GetBufferPointer(), vsBlob->GetBufferSize(), nullptr,
                                              &m_rippleVertexShader);
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreatePixelShader(psBlob->GetBufferPointer(), psBlob->GetBufferSize(), nullptr,
                                         &m_ripplePixelShader);
    }
    if (SUCCEEDED(hr))
    {
        D3D11_BUFFER_DESC cb{};
        cb.Usage = D3D11_USAGE_DYNAMIC;
        cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
        cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
        cb.ByteWidth = sizeof(RippleConstants);
        hr = m_device->CreateBuffer(&cb, nullptr, &m_rippleBuffer);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "creating the ripple shader objects failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(m_rippleVertexShader.Get(), "Models.Ripple.VS");
    SetDebugName(m_ripplePixelShader.Get(), "Models.Ripple.PS");
    SetDebugName(m_rippleBuffer.Get(), "Models.Ripple.CB");
    return true;
}

// The two pictures are made the first time a ripple needs them, and again when the window size changes. The new ones
// are made first and put in place only when all of them worked, so a failure keeps the old ones.
bool Models::EnsureLayerTargets(UINT width, UINT height)
{
    if (width == 0 || height == 0)
    {
        return false;
    }
    if (width == m_targetWidth && height == m_targetHeight && m_targets[0].renderView && m_targets[1].renderView)
    {
        return true;
    }
    static const char* const kNames[2][5] = {
        {"Models.Ripple.Outer.Color", "Models.Ripple.Outer.RTV", "Models.Ripple.Outer.SRV", "Models.Ripple.Outer.Depth",
         "Models.Ripple.Outer.DSV"},
        {"Models.Ripple.Inner.Color", "Models.Ripple.Inner.RTV", "Models.Ripple.Inner.SRV", "Models.Ripple.Inner.Depth",
         "Models.Ripple.Inner.DSV"},
    };
    std::array<LayerTarget, 2> fresh;
    for (std::size_t i = 0; i < fresh.size(); ++i)
    {
        LayerTarget& target = fresh[i];
        // colour: an sRGB format, so that writing converts linear to sRGB and sampling converts it back
        D3D11_TEXTURE2D_DESC desc{};
        desc.Width = width;
        desc.Height = height;
        desc.MipLevels = 1;
        desc.ArraySize = 1;
        desc.Format = DXGI_FORMAT_R8G8B8A8_UNORM_SRGB;
        desc.SampleDesc.Count = 1;
        desc.Usage = D3D11_USAGE_DEFAULT;
        desc.BindFlags = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE;
        HRESULT hr = m_device->CreateTexture2D(&desc, nullptr, &target.color);
        if (SUCCEEDED(hr))
        {
            hr = m_device->CreateRenderTargetView(target.color.Get(), nullptr, &target.renderView);
        }
        if (SUCCEEDED(hr))
        {
            hr = m_device->CreateShaderResourceView(target.color.Get(), nullptr, &target.shaderView);
        }
        if (SUCCEEDED(hr))
        {
            // the same depth as Device (D32_FLOAT, docs/CONVENTIONS.md), typeless so that the ink lines can read it
            desc.Format = DXGI_FORMAT_R32_TYPELESS;
            desc.BindFlags = D3D11_BIND_DEPTH_STENCIL | D3D11_BIND_SHADER_RESOURCE;
            hr = m_device->CreateTexture2D(&desc, nullptr, &target.depth);
        }
        if (SUCCEEDED(hr))
        {
            D3D11_DEPTH_STENCIL_VIEW_DESC depthDesc{};
            depthDesc.Format = DXGI_FORMAT_D32_FLOAT;
            depthDesc.ViewDimension = D3D11_DSV_DIMENSION_TEXTURE2D;
            hr = m_device->CreateDepthStencilView(target.depth.Get(), &depthDesc, &target.depthView);
        }
        if (SUCCEEDED(hr))
        {
            D3D11_SHADER_RESOURCE_VIEW_DESC readDesc{};
            readDesc.Format = DXGI_FORMAT_R32_FLOAT;
            readDesc.ViewDimension = D3D11_SRV_DIMENSION_TEXTURE2D;
            readDesc.Texture2D.MostDetailedMip = 0;
            readDesc.Texture2D.MipLevels = 1;
            hr = m_device->CreateShaderResourceView(target.depth.Get(), &readDesc, &target.depthShaderView);
        }
        if (FAILED(hr))
        {
            DL_LOG_ERROR("Models", "the ripple pictures (%u x %u) could not be made (0x%08X)", width, height,
                         static_cast<unsigned>(hr));
            return false;
        }
        SetDebugName(target.color.Get(), kNames[i][0]);
        SetDebugName(target.renderView.Get(), kNames[i][1]);
        SetDebugName(target.shaderView.Get(), kNames[i][2]);
        SetDebugName(target.depth.Get(), kNames[i][3]);
        SetDebugName(target.depthView.Get(), kNames[i][4]);
    }
    m_targets = std::move(fresh);
    m_targetWidth = width;
    m_targetHeight = height;
    DL_LOG_INFO("Models", "ripple pictures: 2 x %u x %u", width, height);
    return true;
}

bool Models::DrawRipple(ID3D11DeviceContext* context, const XMMATRIX& view, const XMMATRIX& projection,
                        const XMFLOAT3& eye)
{
    // ---- what is on the screen now: the ripple draws somewhere else first and must come back to it
    ComPtr<ID3D11RenderTargetView> screenView;
    ComPtr<ID3D11DepthStencilView> screenDepth;
    context->OMGetRenderTargets(1, screenView.GetAddressOf(), screenDepth.GetAddressOf());
    if (!screenView)
    {
        return false;
    }
    ComPtr<ID3D11Resource> screenResource;
    screenView->GetResource(&screenResource);
    ComPtr<ID3D11Texture2D> screenTexture;
    if (FAILED(screenResource.As(&screenTexture)))
    {
        return false;
    }
    D3D11_TEXTURE2D_DESC screenDesc{};
    screenTexture->GetDesc(&screenDesc);
    D3D11_VIEWPORT viewport{};
    UINT viewportCount = 1;
    context->RSGetViewports(&viewportCount, &viewport);
    if (viewportCount == 0 || !(viewport.Height > 0.0f) || !EnsureLayerTargets(screenDesc.Width, screenDesc.Height))
    {
        return false; // nothing has been changed yet
    }

    // ---- pass 1 and 2: each layer, complete, into its own picture ([0] outside the circle, [1] inside it)
    const int layers[2] = {m_ripple.Outer(), m_ripple.Inner()};
    for (std::size_t i = 0; i < 2; ++i)
    {
        const LayerTarget& target = m_targets[i];
        const XMFLOAT3 clearColor = ThemeOf(layers[i]).clear;
        const float clear[4] = {clearColor.x, clearColor.y, clearColor.z, 1.0f}; // linear: written as sRGB
        context->ClearRenderTargetView(target.renderView.Get(), clear);
        context->ClearDepthStencilView(target.depthView.Get(), D3D11_CLEAR_DEPTH, 1.0f, 0);
        ID3D11RenderTargetView* renderView = target.renderView.Get();
        context->OMSetRenderTargets(1, &renderView, target.depthView.Get());
        context->RSSetViewports(1, &viewport);
        BindScenePipeline(context);
        DrawObjects(context, view, projection, eye, layers[i]);
    }

    // ---- pass 3: back to the screen, one triangle that covers it, the circle decides which picture each pixel takes
    ID3D11RenderTargetView* screen = screenView.Get();
    context->OMSetRenderTargets(1, &screen, screenDepth.Get());
    context->RSSetViewports(1, &viewport);

    const float aspect = viewport.Width / viewport.Height;
    RippleConstants ripple{};
    ripple.center = m_rippleCenter;
    ripple.radius = m_ripple.Opened() * (FarthestCornerDistance(m_rippleCenter.x, m_rippleCenter.y, aspect) +
                                         kRippleOvershoot * m_rippleWidth);
    ripple.ringWidth = m_rippleWidth;
    ripple.aspect = aspect;
    ripple.distortion = m_rippleDistortion;
    const XMFLOAT3 glow = ThemeOf(m_ripple.Inner()).lightColor;
    ripple.glowColor = XMFLOAT3(glow.x * kRippleGlow, glow.y * kRippleGlow, glow.z * kRippleGlow);
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(context->Map(m_rippleBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        return true; // the pictures were drawn; the StateGuard of Draw puts the state back
    }
    std::memcpy(mapped.pData, &ripple, sizeof(ripple));
    context->Unmap(m_rippleBuffer.Get(), 0);

    context->OMSetDepthStencilState(m_noDepthState.Get(), 0);
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    context->RSSetState(m_noCullState.Get());
    context->IASetInputLayout(nullptr); // the vertex shader makes its own positions from SV_VertexID
    context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    context->VSSetShader(m_rippleVertexShader.Get(), nullptr, 0);
    context->PSSetShader(m_ripplePixelShader.Get(), nullptr, 0);
    ID3D11Buffer* constants[1] = {m_rippleBuffer.Get()};
    context->PSSetConstantBuffers(0, 1, constants);
    ID3D11ShaderResourceView* pictures[2] = {m_targets[0].shaderView.Get(), m_targets[1].shaderView.Get()};
    context->PSSetShaderResources(0, 2, pictures);
    ID3D11SamplerState* sampler = m_sampler.Get();
    context->PSSetSamplers(0, 1, &sampler);
    context->Draw(3, 0);

    // the pictures must not stay bound: next frame they are drawn into again
    ID3D11ShaderResourceView* none[2] = {};
    context->PSSetShaderResources(0, 2, none);
    return true;
}

} // namespace dl
