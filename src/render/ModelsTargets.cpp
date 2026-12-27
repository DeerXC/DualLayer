// ModelsTargets.cpp - what every pass of Models draws with: the render states, the pictures drawn into and their samples, and the one triangle
//                     over a whole target (render/Models.h).
#include "render/ModelsInternal.h"

#include <algorithm>

using Microsoft::WRL::ComPtr;
using namespace DirectX;

namespace dl
{
bool Models::CreateStates()
{
    // docs/CONVENTIONS.md: clockwise = front face (the Direct3D default), so FrontCounterClockwise = FALSE; back faces
    // are not drawn.
    D3D11_RASTERIZER_DESC rasterizer{};
    rasterizer.FillMode = D3D11_FILL_SOLID;
    rasterizer.CullMode = D3D11_CULL_BACK;
    rasterizer.FrontCounterClockwise = FALSE;
    rasterizer.DepthClipEnable = TRUE;
    // the lines of the wireframe are drawn over the samples of a pixel like the triangles (without it, at more than one
    // sample, a line would be drawn as a smoothed line of its own kind); triangles are multisampled either way
    rasterizer.MultisampleEnable = TRUE;
    HRESULT hr = m_device->CreateRasterizerState(&rasterizer, &m_solidState);
    if (SUCCEEDED(hr))
    {
        rasterizer.FillMode = D3D11_FILL_WIREFRAME;
        hr = m_device->CreateRasterizerState(&rasterizer, &m_wireState);
    }
    if (SUCCEEDED(hr))
    {
        // the ripple triangle: both faces are drawn, so that its winding can never make it disappear
        rasterizer.FillMode = D3D11_FILL_SOLID;
        rasterizer.CullMode = D3D11_CULL_NONE;
        hr = m_device->CreateRasterizerState(&rasterizer, &m_noCullState);
    }
    if (SUCCEEDED(hr))
    {
        // back faces only: the halos (each pixel of their sphere drawn once, the eye outside it or inside) and the
        // outline round a figure (its hull pushed out along the normals: only the far side shows, round the edge)
        rasterizer.CullMode = D3D11_CULL_FRONT;
        hr = m_device->CreateRasterizerState(&rasterizer, &m_backFaceState);
    }
    // the depth test: a pixel is written only if it is NEARER than what is there (Draw clears the depth to 1.0 = far)
    D3D11_DEPTH_STENCIL_DESC depth{};
    depth.DepthEnable = TRUE;
    depth.DepthWriteMask = D3D11_DEPTH_WRITE_MASK_ALL;
    depth.DepthFunc = D3D11_COMPARISON_LESS;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateDepthStencilState(&depth, &m_depthState);
    }
    if (SUCCEEDED(hr))
    {
        depth.DepthEnable = FALSE; // the ripple covers the whole screen: no test, no write
        depth.DepthWriteMask = D3D11_DEPTH_WRITE_MASK_ZERO;
        hr = m_device->CreateDepthStencilState(&depth, &m_noDepthState);
    }
    D3D11_BLEND_DESC blend{};
    blend.RenderTarget[0].RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL; // no blending: the models are opaque
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateBlendState(&blend, &m_blendState);
    }
    // a cut-out material (DESIGN 12.1): the alpha of its pixel shader says what share of the pixel's samples the leaf or
    // the hair covers, so its edge is as smooth as a triangle's at 4 samples; the colour is written whole where covered.
    // The picture's alpha is not written: it holds the moment of the grade (post.hlsl), already there from the clear
    D3D11_BLEND_DESC coverage = blend;
    coverage.AlphaToCoverageEnable = TRUE;
    coverage.RenderTarget[0].RenderTargetWriteMask =
        D3D11_COLOR_WRITE_ENABLE_RED | D3D11_COLOR_WRITE_ENABLE_GREEN | D3D11_COLOR_WRITE_ENABLE_BLUE;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateBlendState(&coverage, &m_coverageBlend);
    }
    // blended by alpha, tested against the depth and not written: the wet ground, a figure's eyes and brows. The sea is
    // drawn with it too, at alpha 1: it covers what is behind it and takes its bed from the copy (reflect.hlsli)
    D3D11_BLEND_DESC waterBlend{};
    waterBlend.RenderTarget[0].BlendEnable = TRUE;
    waterBlend.RenderTarget[0].SrcBlend = D3D11_BLEND_SRC_ALPHA;
    waterBlend.RenderTarget[0].DestBlend = D3D11_BLEND_INV_SRC_ALPHA;
    waterBlend.RenderTarget[0].BlendOp = D3D11_BLEND_OP_ADD;
    waterBlend.RenderTarget[0].SrcBlendAlpha = D3D11_BLEND_ZERO; // alpha keeps the moment of the picture under it (post.hlsl)
    waterBlend.RenderTarget[0].DestBlendAlpha = D3D11_BLEND_ONE;
    waterBlend.RenderTarget[0].BlendOpAlpha = D3D11_BLEND_OP_ADD;
    waterBlend.RenderTarget[0].RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateBlendState(&waterBlend, &m_waterBlend);
    }
    D3D11_DEPTH_STENCIL_DESC waterDepth{};
    waterDepth.DepthEnable = TRUE;
    waterDepth.DepthWriteMask = D3D11_DEPTH_WRITE_MASK_ZERO;
    waterDepth.DepthFunc = D3D11_COMPARISON_LESS;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateDepthStencilState(&waterDepth, &m_waterDepth);
    }
    // the sky on the far plane, and a figure's eyes: VRoid lays the highlight on the very triangles of the iris, so a layer at the same depth passes
    waterDepth.DepthFunc = D3D11_COMPARISON_LESS_EQUAL;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateDepthStencilState(&waterDepth, &m_layerDepth);
    }
    waterDepth.DepthFunc = D3D11_COMPARISON_EQUAL; // the light of the town, over its own depth (ModelsTown.cpp)
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateDepthStencilState(&waterDepth, &m_equalDepth);
    }
    D3D11_SAMPLER_DESC sampler{};
    sampler.Filter = D3D11_FILTER_MIN_MAG_MIP_LINEAR;
    sampler.AddressU =
        D3D11_TEXTURE_ADDRESS_CLAMP; // the ring bends the picture a little past the edge: clamp, do not wrap
    sampler.AddressV = D3D11_TEXTURE_ADDRESS_CLAMP;
    sampler.AddressW = D3D11_TEXTURE_ADDRESS_CLAMP;
    sampler.ComparisonFunc = D3D11_COMPARISON_NEVER;
    sampler.MaxLOD = D3D11_FLOAT32_MAX;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateSamplerState(&sampler, &m_sampler);
    }
    // the occlusion map of the hand-made town: seen at a grazing angle along a wall, so anisotropic; clamped (its
    // islands keep off the edge)
    D3D11_SAMPLER_DESC artSampler = sampler;
    artSampler.Filter = D3D11_FILTER_ANISOTROPIC;
    artSampler.MaxAnisotropy = 8;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateSamplerState(&artSampler, &m_artSampler);
    }
    // the colour textures of materials (render/Material.h): wrapped, as a texture may repeat over a face (uv past 1),
    // and anisotropic like the occlusion map
    D3D11_SAMPLER_DESC colourSampler = artSampler;
    colourSampler.AddressU = D3D11_TEXTURE_ADDRESS_WRAP;
    colourSampler.AddressV = D3D11_TEXTURE_ADDRESS_WRAP;
    colourSampler.AddressW = D3D11_TEXTURE_ADDRESS_WRAP;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateSamplerState(&colourSampler, &m_colourSampler);
    }
    // light: the shadow map is compared in the hardware (and smoothed by the bilinear filter); outside the map
    // everything is lit
    D3D11_SAMPLER_DESC shadowSampler{};
    shadowSampler.Filter = D3D11_FILTER_COMPARISON_MIN_MAG_LINEAR_MIP_POINT;
    shadowSampler.AddressU = D3D11_TEXTURE_ADDRESS_BORDER;
    shadowSampler.AddressV = D3D11_TEXTURE_ADDRESS_BORDER;
    shadowSampler.AddressW = D3D11_TEXTURE_ADDRESS_BORDER;
    shadowSampler.BorderColor[0] = shadowSampler.BorderColor[1] = shadowSampler.BorderColor[2] =
        shadowSampler.BorderColor[3] = 1.0f;
    shadowSampler.ComparisonFunc = D3D11_COMPARISON_LESS_EQUAL;
    shadowSampler.MaxLOD = D3D11_FLOAT32_MAX;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateSamplerState(&shadowSampler, &m_shadowSampler);
    }
    // the shadow pass draws both sides (the polygons of the town have no fixed winding), a little biased away from the
    // light, and is not clipped by the near plane of the box: what stands between the light and the box still casts its
    // shadow into it
    D3D11_RASTERIZER_DESC shadowRaster{};
    shadowRaster.FillMode = D3D11_FILL_SOLID;
    shadowRaster.CullMode = D3D11_CULL_NONE;
    shadowRaster.FrontCounterClockwise = FALSE;
    shadowRaster.SlopeScaledDepthBias = 1.5f;
    shadowRaster.DepthClipEnable = FALSE;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateRasterizerState(&shadowRaster, &m_shadowRaster);
    }
    // the levels of the bloom: added
    D3D11_BLEND_DESC additive{};
    additive.RenderTarget[0].BlendEnable = TRUE;
    additive.RenderTarget[0].SrcBlend = D3D11_BLEND_ONE;
    additive.RenderTarget[0].DestBlend = D3D11_BLEND_ONE;
    additive.RenderTarget[0].BlendOp = D3D11_BLEND_OP_ADD;
    additive.RenderTarget[0].SrcBlendAlpha = D3D11_BLEND_ZERO;
    additive.RenderTarget[0].DestBlendAlpha = D3D11_BLEND_ONE;
    additive.RenderTarget[0].BlendOpAlpha = D3D11_BLEND_OP_ADD;
    additive.RenderTarget[0].RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateBlendState(&additive, &m_additiveBlend);
    }
    // halos: their light is added, and what is behind them is dimmed by their alpha: 0 for a street lamp, more for the lighthouse
    // (HaloPS). WHY: its orange glow stands on the deep blue sky, and orange added to blue is violet
    additive.RenderTarget[0].DestBlend = D3D11_BLEND_INV_SRC_ALPHA;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateBlendState(&additive, &m_haloBlend);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "creating the render states failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(m_shadowSampler.Get(), "Models.Shadow.Sampler");
    SetDebugName(m_shadowRaster.Get(), "Models.Shadow.Rasterizer");
    SetDebugName(m_additiveBlend.Get(), "Models.Bloom.BlendState");
    SetDebugName(m_haloBlend.Get(), "Models.Halo.BlendState");
    SetDebugName(m_solidState.Get(), "Models.Rasterizer.Solid");
    SetDebugName(m_wireState.Get(), "Models.Rasterizer.Wire");
    SetDebugName(m_noCullState.Get(), "Models.Ripple.Rasterizer");
    SetDebugName(m_backFaceState.Get(), "Models.BackFaces.Rasterizer");
    SetDebugName(m_depthState.Get(), "Models.DepthState");
    SetDebugName(m_noDepthState.Get(), "Models.Ripple.DepthState");
    SetDebugName(m_blendState.Get(), "Models.BlendState");
    SetDebugName(m_coverageBlend.Get(), "Models.Coverage.BlendState");
    SetDebugName(m_waterBlend.Get(), "Models.Water.BlendState");
    SetDebugName(m_waterDepth.Get(), "Models.Water.DepthState");
    SetDebugName(m_layerDepth.Get(), "Models.Layer.DepthState");
    SetDebugName(m_equalDepth.Get(), "Models.Equal.DepthState");
    SetDebugName(m_sampler.Get(), "Models.Ripple.Sampler");
    SetDebugName(m_artSampler.Get(), "Models.Art.Sampler");
    return true;
}

// Why one function: the picture of the frame, the levels of the bloom and the two pictures of the ripple are all made
// the same way; written once, they cannot drift apart (a missing bind flag would fail only at the pass that reads).
HRESULT Models::CreateColorTarget(UINT width, UINT height, DXGI_FORMAT format, ComPtr<ID3D11Texture2D>& texture,
                                  ComPtr<ID3D11RenderTargetView>& renderView,
                                  ComPtr<ID3D11ShaderResourceView>& shaderView) const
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
    HRESULT hr = m_device->CreateTexture2D(&desc, nullptr, &texture);
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateRenderTargetView(texture.Get(), nullptr, &renderView);
    }
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(texture.Get(), nullptr, &shaderView);
    }
    return hr;
}

// Why one function: the picture of the frame and the two of the ripple are made the same way, so the passes that draw
// into one or read it never see a difference. At more than one sample the colour and the depth are multisampled and
// the colour has a texture of one sample beside it to be resolved into; at one sample that texture is the colour itself.
HRESULT Models::MakePicture(UINT width, UINT height, LayerTarget& out) const
{
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = width;
    desc.Height = height;
    desc.MipLevels = 1;
    desc.ArraySize = 1;
    desc.Format = kPictureFormat;
    desc.SampleDesc.Count = m_samples;
    desc.Usage = D3D11_USAGE_DEFAULT;
    desc.BindFlags = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE; // at 1 sample read as it is, at more by the resolve
    HRESULT hr = m_device->CreateTexture2D(&desc, nullptr, &out.color);
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateRenderTargetView(out.color.Get(), nullptr, &out.renderView);
    }
    if (SUCCEEDED(hr))
    {
        if (m_samples == 1)
        {
            out.resolved = out.color;
        }
        else
        {
            hr = m_device->CreateShaderResourceView(out.color.Get(), nullptr, &out.samplesView);
            D3D11_TEXTURE2D_DESC one = desc;
            one.SampleDesc.Count = 1;
            if (SUCCEEDED(hr))
            {
                hr = m_device->CreateTexture2D(&one, nullptr, &out.resolved);
            }
            if (SUCCEEDED(hr))
            {
                hr = m_device->CreateRenderTargetView(out.resolved.Get(), nullptr, &out.resolvedView);
            }
        }
    }
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(out.resolved.Get(), nullptr, &out.shaderView);
    }
    // the depth: D32_FLOAT (docs/CONVENTIONS.md), typeless so that CopyForReflection can read it
    if (SUCCEEDED(hr))
    {
        desc.Format = DXGI_FORMAT_R32_TYPELESS;
        desc.BindFlags = D3D11_BIND_DEPTH_STENCIL | D3D11_BIND_SHADER_RESOURCE;
        hr = m_device->CreateTexture2D(&desc, nullptr, &out.depth);
    }
    if (SUCCEEDED(hr))
    {
        D3D11_DEPTH_STENCIL_VIEW_DESC write{};
        write.Format = DXGI_FORMAT_D32_FLOAT;
        write.ViewDimension = m_samples == 1 ? D3D11_DSV_DIMENSION_TEXTURE2D : D3D11_DSV_DIMENSION_TEXTURE2DMS;
        hr = m_device->CreateDepthStencilView(out.depth.Get(), &write, &out.depthView);
    }
    if (SUCCEEDED(hr))
    {
        D3D11_SHADER_RESOURCE_VIEW_DESC read{};
        read.Format = DXGI_FORMAT_R32_FLOAT;
        read.ViewDimension = m_samples == 1 ? D3D11_SRV_DIMENSION_TEXTURE2D : D3D11_SRV_DIMENSION_TEXTURE2DMS;
        read.Texture2D.MipLevels = 1; // (ignored for a multisampled view)
        hr = m_device->CreateShaderResourceView(out.depth.Get(), &read, &out.depthShaderView);
    }
    return hr;
}

// Why a pass of its own: the hardware's ResolveSubresource takes the plain mean of the samples, and a bright lamp or sky
// against a dark roof keeps a hard edge after the grade; the shader weights each sample by 1 / (1 + its luminance after
// the exposure) first (Karis 2014). The picture is unbound as the target before its samples are read.
void Models::ResolveColour(ID3D11DeviceContext* context, const LayerTarget& target, ID3D11RenderTargetView* into)
{
    if (m_samples == 1)
    {
        return;
    }
    const GpuScope resolveTime(m_timer, context, GpuTimer::kResolve);
    const XMFLOAT4 exposure(m_lighting.exposure, 0.0f, 0.0f, 0.0f);
    context->UpdateSubresource(m_resolveBuffer.Get(), 0, nullptr, &exposure, 0, 0);
    context->OMSetRenderTargets(1, &into, nullptr);
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    ID3D11Buffer* constants = m_resolveBuffer.Get();
    context->PSSetConstantBuffers(8, 1, &constants);
    ID3D11ShaderResourceView* samples = target.samplesView.Get();
    context->PSSetShaderResources(3, 1, &samples);
    DrawFullScreen(context, m_shaders.resolveColourPS.Get());
    ID3D11ShaderResourceView* none[1] = {};
    context->PSSetShaderResources(3, 1, none); // the picture is drawn into again (the water, the next frame)
}

// The samples are asked of the device for both formats of a picture. The count starts at the highest power of two at or
// below the request (a count of 3 or 6 is no sample pattern a device offers) and is halved until the device can do it
// (every device of feature level 11_0 can do 4 for these two formats; 1 always works).
void Models::SetSamples(int requested)
{
    if (!m_device)
    {
        return;
    }
    const UINT asked = static_cast<UINT>(std::clamp(requested, 1, D3D11_MAX_MULTISAMPLE_SAMPLE_COUNT));
    UINT samples = 1;
    while (samples * 2 <= asked)
    {
        samples *= 2;
    }
    const auto possible = [&](UINT count)
    {
        UINT colour = 0;
        UINT depth = 0;
        return count == 1 ||
               (SUCCEEDED(m_device->CheckMultisampleQualityLevels(kPictureFormat, count, &colour)) && colour > 0 &&
                SUCCEEDED(m_device->CheckMultisampleQualityLevels(DXGI_FORMAT_D32_FLOAT, count, &depth)) && depth > 0);
    };
    const UINT wished = samples;
    while (!possible(samples))
    {
        samples /= 2;
    }
    if (samples < wished)
    {
        DL_LOG_WARN("Models", "msaa %d: the device can do %u samples, used instead", requested, samples);
    }
    m_samples = samples;
    m_pictureWidth = 0; // the pictures are made again with the new count at the next frame
    m_targetWidth = 0;
    m_photoSize = 0;
    DL_LOG_INFO("Models", "pictures: %u samples a pixel", m_samples);
}

// Why one function: many passes draw one triangle over the target with the same state (no depth, no culling, no vertex
// buffer, ripple.hlsl VSMain); only the pixel shader and what it reads differ. Nothing is saved or put back: the
// StateGuard of Draw restores the state of the caller, and the passes after a full-screen one bind their own.
void Models::DrawFullScreen(ID3D11DeviceContext* context, ID3D11PixelShader* pixelShader,
                            ID3D11DepthStencilState* depthState)
{
    context->OMSetDepthStencilState(depthState != nullptr ? depthState : m_noDepthState.Get(), 0);
    context->RSSetState(m_noCullState.Get()); // its winding can never make the triangle disappear
    context->IASetInputLayout(nullptr);       // the vertex shader makes the three corners from SV_VertexID
    context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    context->VSSetShader(m_shaders.fullScreenVS.Get(), nullptr, 0);
    context->PSSetShader(pixelShader, nullptr, 0);
    context->Draw(3, 0);
}
} // namespace dl
