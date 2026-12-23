// ViewfinderPass.cpp - the camera held to the eye (render/ViewfinderPass.h).
#include "render/ViewfinderPass.h"

#include "core/Log.h"
#include "render/GpuDebug.h"
#include "render/ShaderCompiler.h"

using Microsoft::WRL::ComPtr;

namespace dl
{

bool ViewfinderPass::ReloadShaders(ID3D11Device* device)
{
    ComPtr<ID3DBlob> vs;
    ComPtr<ID3DBlob> ps;
    ComPtr<ID3D11VertexShader> vertexShader;
    ComPtr<ID3D11PixelShader> pixelShader;
    if (device == nullptr || !CompileShader("shaders/ripple.hlsl", "VSMain", "vs_5_0", vs, "Viewfinder") ||
        !CompileShader("shaders/viewfinder.hlsl", "PSFinder", "ps_5_0", ps, "Viewfinder") ||
        FAILED(device->CreateVertexShader(vs->GetBufferPointer(), vs->GetBufferSize(), nullptr, &vertexShader)) ||
        FAILED(device->CreatePixelShader(ps->GetBufferPointer(), ps->GetBufferSize(), nullptr, &pixelShader)))
    {
        DL_LOG_WARN("Viewfinder", "the shader of the viewfinder could not be made; the one before stays, if any");
        return false;
    }
    m_vertexShader = vertexShader;
    m_pixelShader = pixelShader;
    SetDebugName(m_vertexShader.Get(), "Viewfinder.VS");
    SetDebugName(m_pixelShader.Get(), "Viewfinder.PS");
    return true;
}

bool ViewfinderPass::Init(ID3D11Device* device)
{
    Shutdown();
    if (!ReloadShaders(device))
    {
        return false;
    }
    m_photos.Init(device);

    D3D11_BUFFER_DESC constants{};
    constants.ByteWidth = sizeof(ViewfinderConstants);
    constants.Usage = D3D11_USAGE_DEFAULT;
    constants.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    HRESULT hr = device->CreateBuffer(&constants, nullptr, &m_constants);
    if (SUCCEEDED(hr))
    {
        D3D11_SAMPLER_DESC sampler{};
        sampler.Filter = D3D11_FILTER_MIN_MAG_MIP_LINEAR;
        sampler.AddressU = sampler.AddressV = sampler.AddressW = D3D11_TEXTURE_ADDRESS_CLAMP;
        sampler.MaxLOD = D3D11_FLOAT32_MAX;
        hr = device->CreateSamplerState(&sampler, &m_sampler);
    }
    if (SUCCEEDED(hr))
    {
        D3D11_BLEND_DESC blend{}; // over, the colour premultiplied: colour + what is there * (1 - alpha)
        blend.RenderTarget[0].BlendEnable = TRUE;
        blend.RenderTarget[0].SrcBlend = D3D11_BLEND_ONE;
        blend.RenderTarget[0].DestBlend = D3D11_BLEND_INV_SRC_ALPHA;
        blend.RenderTarget[0].BlendOp = D3D11_BLEND_OP_ADD;
        blend.RenderTarget[0].SrcBlendAlpha = D3D11_BLEND_ONE;
        blend.RenderTarget[0].DestBlendAlpha = D3D11_BLEND_INV_SRC_ALPHA;
        blend.RenderTarget[0].BlendOpAlpha = D3D11_BLEND_OP_ADD;
        blend.RenderTarget[0].RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
        hr = device->CreateBlendState(&blend, &m_blend);
    }
    if (SUCCEEDED(hr))
    {
        D3D11_DEPTH_STENCIL_DESC depth{};
        depth.DepthEnable = FALSE; // over everything, and nothing written
        depth.DepthWriteMask = D3D11_DEPTH_WRITE_MASK_ZERO;
        depth.DepthFunc = D3D11_COMPARISON_ALWAYS;
        hr = device->CreateDepthStencilState(&depth, &m_depth);
    }
    if (SUCCEEDED(hr))
    {
        D3D11_RASTERIZER_DESC rasterizer{};
        rasterizer.FillMode = D3D11_FILL_SOLID;
        rasterizer.CullMode = D3D11_CULL_NONE;
        rasterizer.DepthClipEnable = TRUE;
        hr = device->CreateRasterizerState(&rasterizer, &m_noCull);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Viewfinder", "the objects of the viewfinder failed (0x%08X)", static_cast<unsigned>(hr));
        Shutdown();
        return false;
    }
    SetDebugName(m_constants.Get(), "Viewfinder.CB");
    SetDebugName(m_sampler.Get(), "Viewfinder.Sampler");
    SetDebugName(m_blend.Get(), "Viewfinder.Blend");
    SetDebugName(m_depth.Get(), "Viewfinder.Depth");
    SetDebugName(m_noCull.Get(), "Viewfinder.Rasterizer");
    return true;
}

void ViewfinderPass::Shutdown()
{
    m_photos.Shutdown();
    m_noCull.Reset();
    m_depth.Reset();
    m_blend.Reset();
    m_sampler.Reset();
    m_constants.Reset();
    m_pixelShader.Reset();
    m_vertexShader.Reset();
}

void ViewfinderPass::Draw(ID3D11DeviceContext* context, int width, int height, float raised, const std::string& id,
                          float opacity, float warm, float seconds)
{
    if (context == nullptr || !m_noCull || raised <= 0.0f || width <= 0 || height <= 0)
    {
        return;
    }
    ID3D11ShaderResourceView* photo = id.empty() ? nullptr : m_photos.Get("data/photos/" + id + ".png");
    const float w = static_cast<float>(width);
    const float h = static_cast<float>(height);
    // a slot with no texture reads as black, so a photo without a picture gets no opacity either
    const ViewfinderConstants constants{raised,       photo != nullptr ? opacity : 0.0f, warm, w / h, kFinderShare, h,
                                        seconds, 0.0f};
    context->UpdateSubresource(m_constants.Get(), 0, nullptr, &constants, 0, 0);

    const float factor[4] = {0.0f, 0.0f, 0.0f, 0.0f};
    context->OMSetBlendState(m_blend.Get(), factor, 0xffffffff);
    context->OMSetDepthStencilState(m_depth.Get(), 0);
    context->RSSetState(m_noCull.Get());
    context->IASetInputLayout(nullptr); // the vertex shader makes the three corners from SV_VertexID
    context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    context->VSSetShader(m_vertexShader.Get(), nullptr, 0);
    context->PSSetShader(m_pixelShader.Get(), nullptr, 0);
    ID3D11Buffer* buffer = m_constants.Get();
    context->PSSetConstantBuffers(0, 1, &buffer);
    ID3D11SamplerState* sampler = m_sampler.Get();
    context->PSSetSamplers(0, 1, &sampler);
    context->PSSetShaderResources(0, 1, &photo);
    context->Draw(3, 0);

    ID3D11ShaderResourceView* none = nullptr;
    context->PSSetShaderResources(0, 1, &none);
    context->OMSetBlendState(nullptr, nullptr, 0xffffffff);
    context->OMSetDepthStencilState(nullptr, 0);
    context->RSSetState(nullptr);
}

} // namespace dl
