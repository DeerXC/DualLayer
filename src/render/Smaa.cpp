// Smaa.cpp - SMAA 1x over the graded picture (render/Smaa.h, shaders/smaa.hlsl).
#include "render/Smaa.h"

#include "core/Log.h"
#include "render/GpuDebug.h"
#include "render/GpuTimer.h"
#include "render/ShaderCompiler.h"
#include "render/SmaaSettings.h"
#include "render/StateGuard.h"

// the two tables of the reference SMAA, as arrays of bytes (third_party/smaa/SOURCE.txt)
#include "../../third_party/smaa/AreaTex.h"
#include "../../third_party/smaa/SearchTex.h"

using Microsoft::WRL::ComPtr;

namespace dl
{
namespace
{

constexpr char kSmaaShaderPath[] = "shaders/smaa.hlsl";

bool MakeStage(ID3D11Device* device, const char* entry, ComPtr<ID3D11VertexShader>& out)
{
    ComPtr<ID3DBlob> blob;
    return CompileShader(kSmaaShaderPath, entry, "vs_5_0", blob, "Smaa") &&
           SUCCEEDED(device->CreateVertexShader(blob->GetBufferPointer(), blob->GetBufferSize(), nullptr, &out));
}

bool MakeStage(ID3D11Device* device, const char* entry, ComPtr<ID3D11PixelShader>& out)
{
    ComPtr<ID3DBlob> blob;
    return CompileShader(kSmaaShaderPath, entry, "ps_5_0", blob, "Smaa") &&
           SUCCEEDED(device->CreatePixelShader(blob->GetBufferPointer(), blob->GetBufferSize(), nullptr, &out));
}

/// A table that never changes, from bytes `pitch` a row.
HRESULT MakeTable(ID3D11Device* device, UINT width, UINT height, DXGI_FORMAT format, const unsigned char* bytes,
                  UINT pitch, ComPtr<ID3D11ShaderResourceView>& out)
{
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = width;
    desc.Height = height;
    desc.MipLevels = 1;
    desc.ArraySize = 1;
    desc.Format = format;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
    D3D11_SUBRESOURCE_DATA data{};
    data.pSysMem = bytes;
    data.SysMemPitch = pitch;
    ComPtr<ID3D11Texture2D> texture;
    HRESULT hr = device->CreateTexture2D(&desc, &data, &texture);
    if (SUCCEEDED(hr))
    {
        hr = device->CreateShaderResourceView(texture.Get(), nullptr, &out);
    }
    return hr;
}

/// A target of one sample with a render view and a shader view of its own format.
HRESULT MakeTarget(ID3D11Device* device, UINT width, UINT height, DXGI_FORMAT format,
                   ComPtr<ID3D11RenderTargetView>& target, ComPtr<ID3D11ShaderResourceView>& view)
{
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = width;
    desc.Height = height;
    desc.MipLevels = 1;
    desc.ArraySize = 1;
    desc.Format = format;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_DEFAULT;
    desc.BindFlags = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE;
    ComPtr<ID3D11Texture2D> texture;
    HRESULT hr = device->CreateTexture2D(&desc, nullptr, &texture);
    if (SUCCEEDED(hr))
    {
        hr = device->CreateRenderTargetView(texture.Get(), nullptr, &target);
    }
    if (SUCCEEDED(hr))
    {
        hr = device->CreateShaderResourceView(texture.Get(), nullptr, &view);
    }
    return hr;
}

} // namespace

bool Smaa::Init(ID3D11Device* device, GpuTimer* timer)
{
    Shutdown();
    if (device == nullptr)
    {
        return false;
    }
    m_device = device;
    m_timer = timer;
    bool ok = MakeStage(device, "VSEdges", m_edgesVS) && MakeStage(device, "PSEdges", m_edgesPS) &&
              MakeStage(device, "VSWeights", m_weightsVS) && MakeStage(device, "PSWeights", m_weightsPS) &&
              MakeStage(device, "VSBlend", m_blendVS);
    HRESULT hr = ok ? S_OK : E_FAIL;
    if (SUCCEEDED(hr))
    {
        hr = MakeTable(device, AREATEX_WIDTH, AREATEX_HEIGHT, kSmaaAreaFormat, areaTexBytes, AREATEX_PITCH, m_area);
    }
    if (SUCCEEDED(hr))
    {
        hr = MakeTable(device, SEARCHTEX_WIDTH, SEARCHTEX_HEIGHT, kSmaaSearchFormat, searchTexBytes, SEARCHTEX_PITCH,
                       m_search);
    }
    // s0 linear and s1 point, both clamped: the searches read between texels on purpose (two edges in one read)
    D3D11_SAMPLER_DESC sampler{};
    sampler.Filter = D3D11_FILTER_MIN_MAG_LINEAR_MIP_POINT;
    sampler.AddressU = D3D11_TEXTURE_ADDRESS_CLAMP;
    sampler.AddressV = D3D11_TEXTURE_ADDRESS_CLAMP;
    sampler.AddressW = D3D11_TEXTURE_ADDRESS_CLAMP;
    sampler.ComparisonFunc = D3D11_COMPARISON_NEVER;
    sampler.MaxLOD = D3D11_FLOAT32_MAX;
    if (SUCCEEDED(hr))
    {
        hr = device->CreateSamplerState(&sampler, &m_linear);
    }
    sampler.Filter = D3D11_FILTER_MIN_MAG_MIP_POINT;
    if (SUCCEEDED(hr))
    {
        hr = device->CreateSamplerState(&sampler, &m_point);
    }
    D3D11_BLEND_DESC blend{};
    blend.RenderTarget[0].RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
    if (SUCCEEDED(hr))
    {
        hr = device->CreateBlendState(&blend, &m_opaque);
    }
    D3D11_DEPTH_STENCIL_DESC depth{};
    depth.DepthFunc = D3D11_COMPARISON_ALWAYS;
    if (SUCCEEDED(hr))
    {
        hr = device->CreateDepthStencilState(&depth, &m_noDepth);
    }
    D3D11_RASTERIZER_DESC raster{};
    raster.FillMode = D3D11_FILL_SOLID;
    raster.CullMode = D3D11_CULL_NONE; // the full-screen triangle's winding never hides it
    raster.DepthClipEnable = TRUE;
    if (SUCCEEDED(hr))
    {
        hr = device->CreateRasterizerState(&raster, &m_solid);
    }
    D3D11_BUFFER_DESC frame{};
    frame.Usage = D3D11_USAGE_DEFAULT;
    frame.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    frame.ByteWidth = 16;
    if (SUCCEEDED(hr))
    {
        hr = device->CreateBuffer(&frame, nullptr, &m_frame);
    }
    // the last shader is made last: Ready() is true only when everything before it was made
    if (SUCCEEDED(hr) && !MakeStage(device, "PSBlend", m_blendPS))
    {
        hr = E_FAIL;
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Smaa", "SMAA could not be made (0x%08X): the picture is drawn without it",
                     static_cast<unsigned>(hr));
        Shutdown();
        return false;
    }
    SetDebugName(m_area.Get(), "Smaa.AreaTex.SRV");
    SetDebugName(m_search.Get(), "Smaa.SearchTex.SRV");
    SetDebugName(m_blendPS.Get(), "Smaa.Blend.PS");
    DL_LOG_INFO("Smaa", "SMAA 1x on (preset high, luma edges)");
    return true;
}

void Smaa::Shutdown()
{
    *this = Smaa{};
}

bool Smaa::EnsureTargets(ID3D11DeviceContext* context, UINT width, UINT height)
{
    if (width == m_width && height == m_height && m_pictureTarget)
    {
        return true;
    }
    m_width = 0;
    m_height = 0;
    // the picture: one texture without a type and three views of it (render/SmaaSettings.h)
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = width;
    desc.Height = height;
    desc.MipLevels = 1;
    desc.ArraySize = 1;
    desc.Format = kSmaaPictureFormat;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_DEFAULT;
    desc.BindFlags = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE;
    ComPtr<ID3D11Texture2D> picture;
    HRESULT hr = m_device->CreateTexture2D(&desc, nullptr, &picture);
    D3D11_RENDER_TARGET_VIEW_DESC target{};
    target.Format = kSmaaPictureLinear;
    target.ViewDimension = D3D11_RTV_DIMENSION_TEXTURE2D;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateRenderTargetView(picture.Get(), &target, &m_pictureTarget);
    }
    D3D11_SHADER_RESOURCE_VIEW_DESC view{};
    view.ViewDimension = D3D11_SRV_DIMENSION_TEXTURE2D;
    view.Texture2D.MipLevels = 1;
    view.Format = kSmaaPictureGamma;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(picture.Get(), &view, &m_pictureGamma);
    }
    view.Format = kSmaaPictureLinear;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(picture.Get(), &view, &m_pictureLinear);
    }
    if (SUCCEEDED(hr))
    {
        hr = MakeTarget(m_device.Get(), width, height, kSmaaEdgesFormat, m_edgesTarget, m_edgesView);
    }
    if (SUCCEEDED(hr))
    {
        hr = MakeTarget(m_device.Get(), width, height, kSmaaWeightsFormat, m_weightsTarget, m_weightsView);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Smaa", "the targets of SMAA (%u x %u) could not be made (0x%08X): this frame without it", width,
                     height, static_cast<unsigned>(hr));
        m_pictureTarget.Reset();
        return false;
    }
    SetDebugName(picture.Get(), "Smaa.Picture");
    SetDebugName(m_edgesTarget.Get(), "Smaa.Edges.RTV");
    SetDebugName(m_weightsTarget.Get(), "Smaa.Weights.RTV");
    const float metrics[4] = {1.0f / static_cast<float>(width), 1.0f / static_cast<float>(height),
                              static_cast<float>(width), static_cast<float>(height)};
    context->UpdateSubresource(m_frame.Get(), 0, nullptr, metrics, 0, 0);
    m_width = width;
    m_height = height;
    DL_LOG_INFO("Smaa", "targets: %u x %u", width, height);
    return true;
}

bool Smaa::Begin(ID3D11DeviceContext* context, const float linearClear[4])
{
    m_screen.Reset();
    if (!Ready())
    {
        return false;
    }
    UINT count = 1;
    context->RSGetViewports(&count, &m_viewport);
    ComPtr<ID3D11RenderTargetView> screen;
    context->OMGetRenderTargets(1, screen.GetAddressOf(), nullptr);
    if (!screen || count == 0 || !(m_viewport.Width >= 1.0f) || !(m_viewport.Height >= 1.0f) ||
        !EnsureTargets(context, static_cast<UINT>(m_viewport.Width), static_cast<UINT>(m_viewport.Height)))
    {
        return false;
    }
    m_screen = screen;
    context->ClearRenderTargetView(m_pictureTarget.Get(), linearClear);
    ID3D11RenderTargetView* picture = m_pictureTarget.Get();
    context->OMSetRenderTargets(1, &picture, nullptr);
    return true;
}

void Smaa::End(ID3D11DeviceContext* context)
{
    if (!m_screen)
    {
        return; // Begin did not bind the picture: the frame was graded straight onto the screen
    }
    {
        const StateGuard guard(context);
        const GpuScope time(m_timer, context, GpuTimer::kSmaa);
        context->IASetInputLayout(nullptr); // the vertex shaders make the corners from SV_VertexID
        context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        context->RSSetState(m_solid.Get());
        context->RSSetViewports(1, &m_viewport);
        context->OMSetDepthStencilState(m_noDepth.Get(), 0);
        context->OMSetBlendState(m_opaque.Get(), nullptr, 0xffffffff);
        ID3D11Buffer* frame = m_frame.Get();
        context->VSSetConstantBuffers(0, 1, &frame);
        context->PSSetConstantBuffers(0, 1, &frame);
        ID3D11SamplerState* samplers[2] = {m_linear.Get(), m_point.Get()};
        context->PSSetSamplers(0, 2, samplers);
        ID3D11ShaderResourceView* none[6] = {};
        // one pass: `vs` and `ps` drawn over `target`, reading the six slots of shaders/smaa.hlsl
        const auto pass = [&](ID3D11VertexShader* vs, ID3D11PixelShader* ps, ID3D11RenderTargetView* target)
        {
            context->PSSetShaderResources(0, 6, none); // a target cannot be read and drawn into at once
            context->OMSetRenderTargets(1, &target, nullptr);
            // the slot of the texture that the pass draws into stays empty
            ID3D11ShaderResourceView* edges = target == m_edgesTarget.Get() ? nullptr : m_edgesView.Get();
            ID3D11ShaderResourceView* weights = target == m_weightsTarget.Get() ? nullptr : m_weightsView.Get();
            ID3D11ShaderResourceView* sources[6] = {m_pictureGamma.Get(), edges, m_area.Get(), m_search.Get(), m_pictureLinear.Get(), weights};
            context->PSSetShaderResources(0, 6, sources);
            context->VSSetShader(vs, nullptr, 0);
            context->PSSetShader(ps, nullptr, 0);
            context->Draw(3, 0);
        };
        // the edges start from 0: a pixel without an edge is discarded and keeps it (the weights are written whole)
        const float zero[4] = {0.0f, 0.0f, 0.0f, 0.0f};
        context->ClearRenderTargetView(m_edgesTarget.Get(), zero);
        pass(m_edgesVS.Get(), m_edgesPS.Get(), m_edgesTarget.Get());
        pass(m_weightsVS.Get(), m_weightsPS.Get(), m_weightsTarget.Get());
        pass(m_blendVS.Get(), m_blendPS.Get(), m_screen.Get());
        context->PSSetShaderResources(0, 6, none);
    }
    // the guard put back the picture as the target: the overlay is drawn onto the screen
    ID3D11RenderTargetView* screen = m_screen.Get();
    context->OMSetRenderTargets(1, &screen, nullptr);
    m_screen.Reset(); // the back buffer's view is not held past the frame (Device::Resize must release it)
}

} // namespace dl
