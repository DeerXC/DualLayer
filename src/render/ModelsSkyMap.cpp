// ModelsSkyMap.cpp - the map of the sky that the sea mirrors (docs/DESIGN.md 6.6, render/SkyMap.h, shaders/models.hlsl PSSkyMap).
#include "render/ModelsInternal.h"

using Microsoft::WRL::ComPtr;

namespace dl
{

// One texture whatever the size of the window: the map is measured in angles, so a resize keeps it; a lost device makes it again
// with the rest (Init). The render view is of the whole map (level 0), the shader view of every level.
bool Models::CreateSkyMap()
{
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = kSkyMapWidth;
    desc.Height = kSkyMapHeight;
    desc.MipLevels = kSkyMapLevels;
    desc.ArraySize = 1;
    desc.Format = kPictureFormat;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_DEFAULT;
    desc.BindFlags = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE; // both: GenerateMips asks for them
    desc.MiscFlags = D3D11_RESOURCE_MISC_GENERATE_MIPS;
    ComPtr<ID3D11Texture2D> texture;
    HRESULT hr = m_device->CreateTexture2D(&desc, nullptr, &texture);
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateRenderTargetView(texture.Get(), nullptr, &m_skyMapTarget);
    }
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(texture.Get(), nullptr, &m_skyMapView);
    }
    D3D11_SAMPLER_DESC sampler{};
    sampler.Filter = D3D11_FILTER_MIN_MAG_MIP_LINEAR;
    sampler.AddressU = D3D11_TEXTURE_ADDRESS_WRAP;  // all round the horizon
    sampler.AddressV = D3D11_TEXTURE_ADDRESS_CLAMP; // from the horizon to straight up
    sampler.AddressW = D3D11_TEXTURE_ADDRESS_CLAMP;
    sampler.ComparisonFunc = D3D11_COMPARISON_NEVER;
    sampler.MaxLOD = D3D11_FLOAT32_MAX;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateSamplerState(&sampler, &m_skyMapSampler);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the map of the sky could not be made (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(texture.Get(), "Models.SkyMap");
    SetDebugName(m_skyMapSampler.Get(), "Models.SkyMap.Sampler");
    return true;
}

// The sky of the picture's moment into the map, then its levels: once a picture, after the frame's constants and before the sky
// and the sea read it. A switch draws two pictures of two skies, each into the map before its own sea. The picture `target` is
// bound again afterwards.
void Models::DrawSkyMap(ID3D11DeviceContext* context, const LayerTarget& target)
{
    const GpuScope mapTime(m_timer, context, GpuTimer::kSkyMap);
    D3D11_VIEWPORT pictureViewport{};
    UINT viewports = 1;
    context->RSGetViewports(&viewports, &pictureViewport);
    ID3D11ShaderResourceView* none[1] = {}; // the map cannot be read while it is drawn into
    context->PSSetShaderResources(20, 1, none);
    ID3D11RenderTargetView* map = m_skyMapTarget.Get();
    context->OMSetRenderTargets(1, &map, nullptr);
    const D3D11_VIEWPORT mapViewport{0.0f, 0.0f, static_cast<float>(kSkyMapWidth), static_cast<float>(kSkyMapHeight),
                                     0.0f, 1.0f};
    context->RSSetViewports(1, &mapViewport);
    DrawFullScreen(context, m_shaders.skyMapPS.Get());
    ++m_drawCalls;
    ID3D11RenderTargetView* picture = target.renderView.Get();
    context->OMSetRenderTargets(1, &picture, target.depthView.Get());
    context->RSSetViewports(1, &pictureViewport);
    context->GenerateMips(m_skyMapView.Get());
    BindScenePipeline(context); // the map with it (t20, s5)
}

} // namespace dl
