// Models.cpp - Init, Shutdown, the render states, the settings, the keys, the clock and Draw (render/Models.h).
#include "render/ModelsInternal.h"

#include "render/CloudNoise.h"
#include "render/StateGuard.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include <string>
#include <utility>
#include <vector>

using Microsoft::WRL::ComPtr;
using namespace DirectX;

namespace dl
{

using scene::SceneObject;

// ---------------------------------------------------------------------------------------------------------------------
// Init
// ---------------------------------------------------------------------------------------------------------------------

bool Models::Init(ID3D11Device* device, int segments)
{
    DL_ASSERT(device != nullptr, "Models::Init needs a device");
    Shutdown();
    if (device == nullptr)
    {
        return false;
    }
    m_device = device;
    m_segments = std::clamp(segments, 6, 128);
    m_lighting = LightingSettings{}; // LoadLighting may change them and the sets from the config afterwards
    m_sets = {};
    m_rain = RainSettings{};
    m_rippleSeconds = kDefaultRippleSeconds;
    m_rippleWidth = kDefaultRippleWidth;
    m_rippleDistortion = kDefaultRippleDistortion;
    m_rippleCenter = XMFLOAT2(0.5f, 0.5f);
    // every shader (render/ModelsShaders.cpp); the scene and the ripple must be there, the rain may be missing (its
    // passes are then off: CreateRainResources)
    ShaderSet shaders;
    BuildShaders(shaders);
    if (!shaders.sceneVS || !shaders.scenePS || !shaders.sceneLayout || !shaders.batchVS || !shaders.batchLayout ||
        !shaders.skyPS || !shaders.skyMapPS || !shaders.fullScreenVS || !shaders.ripplePS || !shaders.gradePS)
    {
        Shutdown();
        return false;
    }
    UseShaders(shaders);
    // the two constant buffers are written every frame (DYNAMIC + WRITE_DISCARD)
    D3D11_BUFFER_DESC cb{};
    cb.Usage = D3D11_USAGE_DYNAMIC;
    cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
    static_assert(sizeof(FrameConstants) == 688, "cbuffer Frame is 43 registers of 16 bytes");
    cb.ByteWidth = sizeof(FrameConstants);
    HRESULT hr = m_device->CreateBuffer(&cb, nullptr, &m_frameBuffer);
    if (SUCCEEDED(hr))
    {
        cb.ByteWidth = sizeof(ObjectConstants);
        hr = m_device->CreateBuffer(&cb, nullptr, &m_objectBuffer);
    }
    if (SUCCEEDED(hr))
    {
        cb.ByteWidth = sizeof(LampConstants);
        hr = m_device->CreateBuffer(&cb, nullptr, &m_lampBuffer);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "constant buffers failed (0x%08X)", static_cast<unsigned>(hr));
        Shutdown();
        return false;
    }
    SetDebugName(m_frameBuffer.Get(), "Models.FrameCB");
    SetDebugName(m_objectBuffer.Get(), "Models.ObjectCB");
    SetDebugName(m_lampBuffer.Get(), "Models.LampsCB");
    m_textures.Init(m_device.Get());
    if (!CreateStates() || !CreateRippleResources() || !CreatePostResources() || !CreateMeshes(m_segments) ||
        !CreateMaterialResources() || !CreateSkinResources() || !CreateCloudNoise() || !CreateSkyMap())
    {
        Shutdown();
        return false;
    }
    // the rain of B: a pass that cannot be made is not an error either: the log says so and the picture has no rain
    CreateRainResources();
    // the shadow map: a map that cannot be made is not an error, the shadows are off and the log says so
    if (m_lighting.shadows && !CreateShadowMap(m_lighting.shadowSize))
    {
        m_lighting.shadows = false;
    }
    DL_LOG_INFO("Models", "ready: %d segments, %d triangles, shadows %s", m_segments, TriangleTotal(),
                m_lighting.shadows ? "on" : "off");
    return true;
}

void Models::Shutdown()
{
    for (GpuMesh& mesh : m_meshes)
    {
        mesh = GpuMesh{};
    }
    m_batch = GpuMesh{};
    for (GpuMesh& props : m_stateBatches)
    {
        props = GpuMesh{};
    }
    m_batchLayout.Reset();
    m_batchVertexShader.Reset();
    m_plants.clear();
    m_leafPicture.Reset();
    m_plantVertexShader.Reset();
    m_plantLayout.Reset();
    m_plantPixelShader.Reset();
    m_plantNearPixelShader.Reset();
    m_leafPixelShader.Reset();
    m_leafShadowShader.Reset();
    m_grass = GpuGrass{};
    m_grassVertexShader.Reset();
    m_grassLayout.Reset();
    m_grassPixelShader.Reset();
    for (LayerTarget& target : m_targets)
    {
        target = LayerTarget{};
    }
    m_targetWidth = 0;
    m_targetHeight = 0;
    m_picture = LayerTarget{};
    m_pictureWidth = 0;
    m_pictureHeight = 0;
    m_gradeBuffer.Reset();
    m_gradePixelShader.Reset();
    m_bloomPrefilterShader.Reset();
    m_bloomDownShader.Reset();
    m_bloomUpShader.Reset();
    // The copies for the reflections are made again only when the picture changes size: kept over a recovery, the
    // water would copy the new device's picture into the old device's textures.
    m_reflectColour.Reset();
    m_reflectColourTarget.Reset();
    m_reflectColourView.Reset();
    m_reflectDepth.Reset();
    m_reflectDepthView.Reset();
    m_reflectWarned = false; // a new device may fail the copies again: the log says so again
    m_waterBlend.Reset();
    m_waterDepth.Reset();
    m_layerDepth.Reset();
    for (BloomLevel& level : m_bloomLevels)
    {
        level = BloomLevel{};
    }
    m_bloomForWidth = 0;
    m_bloomForHeight = 0;
    m_bloomBuffer.Reset();
    ReleaseShadowMap();
    m_coverMap.Reset();
    m_coverAsked = false;
    m_shadowSampler.Reset();
    m_shadowRaster.Reset();
    m_additiveBlend.Reset();
    m_lampBuffer.Reset();
    m_reflectDepthTarget.Reset();
    m_nearestDepthShader.Reset();
    m_wetGroundShader.Reset();
    m_resolveColourShader.Reset();
    m_resolveBuffer.Reset();
    m_samples = 1;
    m_rainBlend.Reset();
    for (int i = 0; i < 2; ++i)
    {
        m_seaEnergyTarget[i].Reset();
        m_seaEnergyView[i].Reset();
    }
    m_seaStepBuffer.Reset();
    m_seaStepShader.Reset();
    m_seaEnergyLive = false;
    m_rainDropBuffer.Reset();
    m_rainDropPixelShader.Reset();
    m_rainDropVertexShader.Reset();
    m_noDepthState.Reset();
    m_noCullState.Reset();
    m_backFaceState.Reset();
    m_sampler.Reset();
    m_artMap.Reset();
    m_artSampler.Reset();
    m_groundMap.Reset();
    m_groundBuffer.Reset();
    m_shoreMap.Reset();
    m_shoreByte = 0.0f;
    m_colourSampler.Reset();
    m_cloudBase.Reset();
    m_cloudDetail.Reset();
    m_cloudSampler.Reset();
    m_skyMapTarget.Reset();
    m_skyMapView.Reset();
    m_skyMapSampler.Reset();
    m_skyMapShader.Reset();
    m_materialModels.clear();
    m_skinnedModels.clear();
    m_materials.clear();
    m_textures.Shutdown();
    for (GpuMesh& mesh : m_texturedMeshes)
    {
        mesh = GpuMesh{};
    }
    m_materialBuffer.Reset();
    m_texturedVertexShader.Reset();
    m_texturedLayout.Reset();
    m_texturedPixelShader.Reset();
    m_cutoutShadowShader.Reset();
    m_characterPixelShader.Reset();
    m_jointBuffer.Reset();
    m_skinnedVertexShader.Reset();
    m_skinnedLayout.Reset();
    m_toonBuffer.Reset();
    m_outlineVertexShader.Reset();
    m_throughHairVertexShader.Reset();
    m_outlinePixelShader.Reset();
    m_rippleBuffer.Reset();
    m_ripplePixelShader.Reset();
    m_rippleMaskShader.Reset();
    m_skyPixelShader.Reset();
    m_rippleVertexShader.Reset();
    m_blendState.Reset();
    m_coverageBlend.Reset();
    m_depthState.Reset();
    m_wireState.Reset();
    m_solidState.Reset();
    m_objectBuffer.Reset();
    m_frameBuffer.Reset();
    m_inputLayout.Reset();
    m_pixelShader.Reset();
    m_vertexShader.Reset();
    m_device.Reset();
}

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
    // water: blended over what is behind it (its alpha says how much of it is seen), tested against the depth but not
    // written, so that what is under it still shows and one water does not hide another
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
    // a figure's eyes: VRoid lays the highlight on the very triangles of the iris, so a layer at the same depth passes
    waterDepth.DepthFunc = D3D11_COMPARISON_LESS_EQUAL;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateDepthStencilState(&waterDepth, &m_layerDepth);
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
    // halos: added to what is behind them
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
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "creating the render states failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(m_shadowSampler.Get(), "Models.Shadow.Sampler");
    SetDebugName(m_shadowRaster.Get(), "Models.Shadow.Rasterizer");
    SetDebugName(m_additiveBlend.Get(), "Models.Halo.BlendState");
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
    SetDebugName(m_sampler.Get(), "Models.Ripple.Sampler");
    SetDebugName(m_artSampler.Get(), "Models.Art.Sampler");
    return true;
}

// The noise of the cumulus: made once here on the CPU (a fixed hash, the same bytes every run) and uploaded as two
// immutable 3D textures of one level (the march reads level 0: it has no derivatives to pick another). The time it
// takes is logged: about a quarter of a million Worley texels.
bool Models::CreateCloudNoise()
{
    const auto start = std::chrono::steady_clock::now();
    const std::vector<std::uint8_t> base = MakeCloudBase();
    const std::vector<std::uint8_t> detail = MakeCloudDetail();
    const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count();
    const auto upload = [&](const std::vector<std::uint8_t>& bytes, int size, ComPtr<ID3D11ShaderResourceView>& view)
    {
        D3D11_TEXTURE3D_DESC desc{};
        desc.Width = desc.Height = desc.Depth = static_cast<UINT>(size);
        desc.MipLevels = 1;
        desc.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
        desc.Usage = D3D11_USAGE_IMMUTABLE;
        desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
        D3D11_SUBRESOURCE_DATA data{};
        data.pSysMem = bytes.data();
        data.SysMemPitch = static_cast<UINT>(size) * 4;
        data.SysMemSlicePitch = static_cast<UINT>(size * size) * 4;
        ComPtr<ID3D11Texture3D> texture;
        HRESULT hr = m_device->CreateTexture3D(&desc, &data, &texture);
        if (SUCCEEDED(hr))
        {
            hr = m_device->CreateShaderResourceView(texture.Get(), nullptr, &view);
        }
        return hr;
    };
    HRESULT hr = upload(base, kCloudBaseSize, m_cloudBase);
    if (SUCCEEDED(hr))
    {
        hr = upload(detail, kCloudDetailSize, m_cloudDetail);
    }
    D3D11_SAMPLER_DESC sampler{};
    sampler.Filter = D3D11_FILTER_MIN_MAG_MIP_LINEAR;
    sampler.AddressU = sampler.AddressV = sampler.AddressW = D3D11_TEXTURE_ADDRESS_WRAP; // the noise tiles
    sampler.ComparisonFunc = D3D11_COMPARISON_NEVER;
    sampler.MaxLOD = D3D11_FLOAT32_MAX;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateSamplerState(&sampler, &m_cloudSampler);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "cloud noise textures failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(m_cloudBase.Get(), "Models.CloudBase");
    SetDebugName(m_cloudDetail.Get(), "Models.CloudDetail");
    SetDebugName(m_cloudSampler.Get(), "Models.Cloud.Sampler");
    DL_LOG_INFO("Models", "cloud noise %d^3 and %d^3 made in %.0f ms", kCloudBaseSize, kCloudDetailSize, ms);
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
    const XMFLOAT4 exposure(m_lighting.exposure, 0.0f, 0.0f, 0.0f);
    context->UpdateSubresource(m_resolveBuffer.Get(), 0, nullptr, &exposure, 0, 0);
    context->OMSetRenderTargets(1, &into, nullptr);
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    ID3D11Buffer* constants = m_resolveBuffer.Get();
    context->PSSetConstantBuffers(8, 1, &constants);
    ID3D11ShaderResourceView* samples = target.samplesView.Get();
    context->PSSetShaderResources(3, 1, &samples);
    DrawFullScreen(context, m_resolveColourShader.Get());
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
    while (!possible(samples))
    {
        samples /= 2;
    }
    if (static_cast<int>(samples) < requested)
    {
        DL_LOG_WARN("Models", "msaa %d: the device can do %u samples, used instead", requested, samples);
    }
    m_samples = samples;
    m_pictureWidth = 0; // the pictures are made again with the new count at the next frame
    m_targetWidth = 0;
    DL_LOG_INFO("Models", "pictures: %u samples a pixel", m_samples);
}

// Why one function: five passes draw one triangle over the target with the same state (no depth, no culling, no vertex
// buffer, ripple.hlsl VSMain); only the pixel shader and what it reads differ. Nothing is saved or put back: the
// StateGuard of Draw restores the state of the caller, and the passes after a full-screen one bind their own.
void Models::DrawFullScreen(ID3D11DeviceContext* context, ID3D11PixelShader* pixelShader,
                            ID3D11DepthStencilState* depthState)
{
    context->OMSetDepthStencilState(depthState != nullptr ? depthState : m_noDepthState.Get(), 0);
    context->RSSetState(m_noCullState.Get()); // its winding can never make the triangle disappear
    context->IASetInputLayout(nullptr);       // the vertex shader makes the three corners from SV_VertexID
    context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    context->VSSetShader(m_rippleVertexShader.Get(), nullptr, 0);
    context->PSSetShader(pixelShader, nullptr, 0);
    context->Draw(3, 0);
}

// ---------------------------------------------------------------------------------------------------------------------
// the ripple
// ---------------------------------------------------------------------------------------------------------------------

void Models::LoadRipple(const Config& config)
{
    // the ripple: a value that makes no sense is pulled back into a range that works
    m_rippleSeconds = std::clamp(config.GetFloat("ripple", "seconds", kDefaultRippleSeconds), 0.0f, 10.0f);
    m_rippleWidth = std::clamp(config.GetFloat("ripple", "width", kDefaultRippleWidth), 0.005f, 0.5f);
    m_rippleDistortion = std::clamp(config.GetFloat("ripple", "distortion", kDefaultRippleDistortion), 0.0f, 0.1f);
    m_rippleCenter = XMFLOAT2(std::clamp(config.GetFloat("ripple", "center_x", 0.5f), 0.0f, 1.0f),
                              std::clamp(config.GetFloat("ripple", "center_y", 0.5f), 0.0f, 1.0f));
    DL_LOG_INFO("Models", "ripple %.2f s", static_cast<double>(m_rippleSeconds));
}

void Models::LoadLighting(const Config& config)
{
    SetLighting(ReadLightingSettings(config));
    m_sets = ReadLightingSets(config); // [light.noon] .. [light.clear]
    std::string lookWarning;
    m_characterLook = ReadCharacterLook(config, &lookWarning); // [character] and [tights]: the look of a figure
    if (!lookWarning.empty())
    {
        DL_LOG_WARN("Models", "%s", lookWarning.c_str());
    }
    m_rain = ReadRainSettings(config);
    m_bloom = ReadBloomSettings(config);
    DL_LOG_INFO("Models", "lighting: shadows %s %d (radius %.0f m), lamps %s, exposure %.2f, knee %.2f",
                m_lighting.shadows ? "on" : "off", m_lighting.shadowSize, static_cast<double>(m_lighting.shadowRadius),
                m_lighting.pointLights ? "on" : "off", static_cast<double>(m_lighting.exposure),
                static_cast<double>(m_lighting.knee));
}

void Models::SetLighting(const LightingSettings& settings)
{
    m_lighting = Sanitize(settings);
    if (!m_device)
    {
        return;
    }
    if (!m_lighting.shadows)
    {
        ReleaseShadowMap(); // no shadows: the memory goes back
    }
    else if (m_shadowSize != m_lighting.shadowSize || !m_shadowDsv)
    {
        if (!CreateShadowMap(m_lighting.shadowSize))
        {
            m_lighting.shadows = false;
        }
    }
}

void Models::ClearColor(float out[4]) const
{
    const float* clear = LightingOf(OnScreen()).horizon;
    out[0] = clear[0];
    out[1] = clear[1];
    out[2] = clear[2];
    out[3] = 1.0f;
}

// ---------------------------------------------------------------------------------------------------------------------
// the keys and the clock
// ---------------------------------------------------------------------------------------------------------------------

void Models::ToggleWireframe()
{
    m_wireframe = !m_wireframe;
}

bool Models::GoTo(const scene::Scenery& target, float seconds)
{
    if (!m_ripple.GoTo(target, seconds))
    {
        return false;
    }
    DL_LOG_INFO("Models", "going to prop state %d in the light %s, %.2f s", target.state,
                kLightingNames[target.light], static_cast<double>(seconds));
    return true;
}

void Models::ToggleLayer()
{
    const bool storm = OnScreen().state == scene::kStateStorm;
    GoTo(scene::SceneryOf(storm ? day::Moment::Evening : day::Moment::Night), m_rippleSeconds);
}

void Models::CycleDetail()
{
    if (!m_device)
    {
        return;
    }
    int next = kDetailLevels[0];
    for (int level : kDetailLevels)
    {
        if (level > m_segments)
        {
            next = level;
            break;
        }
    }
    if (CreateMeshes(next))
    {
        m_segments = next;
        DL_LOG_INFO("Models", "detail: %d segments, %d triangles", m_segments, TriangleTotal());
    }
    else
    {
        DL_LOG_WARN("Models", "detail %d could not be made: staying at %d", next, m_segments);
    }
}

void Models::Update(float deltaSeconds)
{
    const float dt = std::clamp(deltaSeconds, 0.0f, 0.1f);
    m_ripple.Update(dt);
    m_time = std::fmod(m_time + dt, 3600.0f); // the water moves on (wrapped once an hour: a float keeps its precision)
    m_seaStepSeconds = dt; // the energy of the glowing sea steps once by this, whatever the pictures of the frame (StepSeaGlow)
}

void Models::Draw(ID3D11DeviceContext* context, const XMMATRIX& view, const XMMATRIX& projection, const XMFLOAT3& eye)
{
    DL_ASSERT(context != nullptr, "Models::Draw needs a context");
    if (context == nullptr || !m_vertexShader || !m_pixelShader)
    {
        return; // Init did not work: the log has said so; the program goes on without the models
    }
    const StateGuard guard(context);
    const GpuScope sceneTime(m_timer, context, GpuTimer::kScene);
    m_drawCalls = 0;
    m_shadowDraws = 0;
    m_batchTriangles = 0;

    // ---- the screen that Device bound: the scene goes into the float picture first, the grade brings it back
    ComPtr<ID3D11RenderTargetView> screenView;
    context->OMGetRenderTargets(1, screenView.GetAddressOf(), nullptr);
    D3D11_VIEWPORT viewport{};
    UINT viewportCount = 1;
    context->RSGetViewports(&viewportCount, &viewport);
    if (!screenView || viewportCount == 0 || !(viewport.Width > 0.0f) || !(viewport.Height > 0.0f) ||
        !EnsurePicture(static_cast<UINT>(viewport.Width), static_cast<UINT>(viewport.Height)))
    {
        return; // the log has said why; the screen keeps the clear colour of Device
    }
    // the ripple's two pictures with the frame's own: made at the first frame, they cost a stall of that frame. A
    // failure here is not one of this frame: DrawRipple asks again and draws one picture if they still cannot be made
    EnsureLayerTargets(static_cast<UINT>(viewport.Width), static_cast<UINT>(viewport.Height));
    // the energy of the glowing sea, once a frame before its pictures (ModelsSeaGlow.cpp); it binds a target of its own
    StepSeaGlow(context);
    context->RSSetViewports(1, &viewport);
    const float* horizon = LightingOf(OnScreen()).horizon;
    const float clear[4] = {horizon[0], horizon[1], horizon[2], 0.0f}; // linear, before the grade (alpha: shaders/post.hlsl)
    context->ClearRenderTargetView(m_picture.renderView.Get(), clear);
    context->ClearDepthStencilView(m_picture.depthView.Get(), D3D11_CLEAR_DEPTH, 1.0f, 0); // 1.0 = the far plane
    ID3D11RenderTargetView* pictureView = m_picture.renderView.Get();
    context->OMSetRenderTargets(1, &pictureView, m_picture.depthView.Get());

    if (!(Switching() && DrawRipple(context, view, projection, eye)))
    {
        // idle, where the target is the scenery on the screen (or the pictures of the ripple could not be made): one picture
        BindScenePipeline(context);
        DrawObjects(context, view, projection, eye, Target(), 1, m_picture);
    }
    ResolveColour(context, m_picture, m_picture.resolvedView.Get()); // the bloom and the grade read the picture at one sample
    const bool bloom = DrawBloom(context);                 // ModelsPost.cpp
    DrawGrade(context, screenView.Get(), viewport, bloom); // ModelsPost.cpp
}

// The numbers of the title bar follow the scenery the screen is going to show; the static batches count what the last
// frame drew of them (their squares in view), the objects all of theirs.
int Models::TriangleTotal() const
{
    const unsigned stateBit = scene::StateBit(Target().state);
    int total = m_batchTriangles;
    for (const SceneObject& object : Objects())
    {
        if ((object.states & stateBit) != 0)
        {
            total += static_cast<int>(m_meshes[static_cast<std::size_t>(object.shape)].indexCount / 3);
        }
    }
    return total;
}

int Models::VisibleModelCount() const
{
    const unsigned stateBit = scene::StateBit(Target().state);
    int count = 0;
    for (const SceneObject& object : Objects())
    {
        if ((object.states & stateBit) != 0 && object.checker < 0.5f) // (water and halos are not "models")
        {
            ++count;
        }
    }
    return count;
}

std::wstring Models::StatusLine() const
{
    wchar_t text[160];
    swprintf_s(text, L"%d models | %d draws | %d segments | %d triangles | %s | layer %s", VisibleModelCount(),
               m_drawCalls, m_segments, TriangleTotal(), m_wireframe ? L"wireframe" : L"solid",
               Target().state == scene::kStateStorm ? L"B" : L"A");
    return text;
}

} // namespace dl
