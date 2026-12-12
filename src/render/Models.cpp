// Models.cpp - Init, Shutdown, the render states, the settings, the keys, the clock and Draw (render/Models.h).
#include "render/ModelsInternal.h"

#include "render/StateGuard.h"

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
    m_themes = DefaultThemes();      // LoadThemes may change them from the config afterwards
    m_lighting = LightingSettings{}; // LoadLighting may change them from the config afterwards
    m_lines = LineSettings{};
    m_rain = RainSettings{};
    m_ripple.SetSeconds(kDefaultRippleSeconds);
    m_rippleWidth = kDefaultRippleWidth;
    m_rippleDistortion = kDefaultRippleDistortion;
    m_rippleCenter = XMFLOAT2(0.5f, 0.5f);
    // every shader (render/ModelsShaders.cpp); the scene and the ripple must be there, the lines and the rain may be
    // missing (their passes are then off: CreateLineResources, CreateRainResources)
    ShaderSet shaders;
    BuildShaders(shaders);
    if (!shaders.sceneVS || !shaders.scenePS || !shaders.sceneLayout || !shaders.batchVS || !shaders.batchLayout ||
        !shaders.skyPS || !shaders.fullScreenVS || !shaders.ripplePS || !shaders.gradePS)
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
    static_assert(sizeof(FrameConstants) == 592, "cbuffer Frame is 37 registers of 16 bytes");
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
        !CreateMaterialResources() || !CreateSkinResources())
    {
        Shutdown();
        return false;
    }
    // the ink lines: a pass that cannot be made is not an error either: the log says so and the picture has no lines
    CreateLineResources();
    // the rain of B: the same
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
    for (GpuMesh& mesh : m_batch)
    {
        mesh = GpuMesh{};
    }
    for (GpuMesh& mesh : m_waterBatch)
    {
        mesh = GpuMesh{};
    }
    m_batchLayout.Reset();
    m_batchVertexShader.Reset();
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
    m_reflectColourView.Reset();
    m_reflectDepth.Reset();
    m_reflectDepthView.Reset();
    m_waterBlend.Reset();
    m_waterDepth.Reset();
    for (BloomLevel& level : m_bloomLevels)
    {
        level = BloomLevel{};
    }
    m_bloomForWidth = 0;
    m_bloomForHeight = 0;
    m_bloomBuffer.Reset();
    ReleaseShadowMap();
    m_shadowSampler.Reset();
    m_shadowRaster.Reset();
    m_additiveBlend.Reset();
    m_lampBuffer.Reset();
    m_screenDepthView.Reset();
    m_screenDepth.Reset();
    m_lineBlend.Reset();
    m_lineBuffer.Reset();
    m_linePixelShader.Reset();
    m_rainBlend.Reset();
    m_rainBuffer.Reset();
    m_rainPixelShader.Reset();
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
    m_colourSampler.Reset();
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
    m_rippleBuffer.Reset();
    m_ripplePixelShader.Reset();
    m_skyPixelShader.Reset();
    m_rippleVertexShader.Reset();
    m_blendState.Reset();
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
        // the halos: only the back faces of their sphere, so each pixel of it is drawn once, the eye outside it or inside
        rasterizer.CullMode = D3D11_CULL_FRONT;
        hr = m_device->CreateRasterizerState(&rasterizer, &m_backFaceState);
    }
    // the depth test: a pixel is written only if it is NEARER than what is there (Device::BeginFrame clears the depth
    // to 1.0 = far)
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
    SetDebugName(m_backFaceState.Get(), "Models.Halo.Rasterizer");
    SetDebugName(m_depthState.Get(), "Models.DepthState");
    SetDebugName(m_noDepthState.Get(), "Models.Ripple.DepthState");
    SetDebugName(m_blendState.Get(), "Models.BlendState");
    SetDebugName(m_waterBlend.Get(), "Models.Water.BlendState");
    SetDebugName(m_waterDepth.Get(), "Models.Water.DepthState");
    SetDebugName(m_sampler.Get(), "Models.Ripple.Sampler");
    SetDebugName(m_artSampler.Get(), "Models.Art.Sampler");
    return true;
}

// ---------------------------------------------------------------------------------------------------------------------
// the look of the layers and the ripple
// ---------------------------------------------------------------------------------------------------------------------

void Models::LoadThemes(const Config& config)
{
    m_townAtmosphere = config.GetBool("render", "town_atmosphere", true);
    static const char* const kSections[2] = {"layer_a", "layer_b"};
    const std::array<Theme, 2> defaults = DefaultThemes();
    for (std::size_t i = 0; i < 2; ++i)
    {
        const char* s = kSections[i];
        const Theme& d = defaults[i];
        Theme& t = m_themes[i];
        t.toLight = XMFLOAT3(config.GetFloat(s, "light_x", d.toLight.x), config.GetFloat(s, "light_y", d.toLight.y),
                             config.GetFloat(s, "light_z", d.toLight.z));
        t.lightColor =
            XMFLOAT3(config.GetFloat(s, "light_r", d.lightColor.x), config.GetFloat(s, "light_g", d.lightColor.y),
                     config.GetFloat(s, "light_b", d.lightColor.z));
        t.sky = XMFLOAT3(config.GetFloat(s, "sky_r", d.sky.x), config.GetFloat(s, "sky_g", d.sky.y),
                         config.GetFloat(s, "sky_b", d.sky.z));
        t.clear = XMFLOAT3(config.GetFloat(s, "clear_r", d.clear.x), config.GetFloat(s, "clear_g", d.clear.y),
                           config.GetFloat(s, "clear_b", d.clear.z));
        t.fogDensity = std::clamp(config.GetFloat(s, "fog_density", d.fogDensity), 0.0f, 0.2f);
        t.tint = XMFLOAT3(std::clamp(config.GetFloat(s, "tint_r", d.tint.x), 0.0f, 4.0f),
                          std::clamp(config.GetFloat(s, "tint_g", d.tint.y), 0.0f, 4.0f),
                          std::clamp(config.GetFloat(s, "tint_b", d.tint.z), 0.0f, 4.0f));
        t.weathering = std::clamp(config.GetFloat(s, "weathering", d.weathering), 0.0f, 1.0f);
        // a light with no direction cannot be normalised: keep the built-in one
        const float length2 = t.toLight.x * t.toLight.x + t.toLight.y * t.toLight.y + t.toLight.z * t.toLight.z;
        if (!(length2 > 1.0e-6f))
        {
            DL_LOG_WARN("Models", "[%s] light_x/y/z is a zero vector: using the built-in direction", s);
            t.toLight = d.toLight;
        }
    }
    // the ripple: a value that makes no sense is pulled back into a range that works
    m_ripple.SetSeconds(config.GetFloat("ripple", "seconds", kDefaultRippleSeconds));
    m_rippleWidth = std::clamp(config.GetFloat("ripple", "width", kDefaultRippleWidth), 0.005f, 0.5f);
    m_rippleDistortion = std::clamp(config.GetFloat("ripple", "distortion", kDefaultRippleDistortion), 0.0f, 0.1f);
    m_rippleCenter = XMFLOAT2(std::clamp(config.GetFloat("ripple", "center_x", 0.5f), 0.0f, 1.0f),
                              std::clamp(config.GetFloat("ripple", "center_y", 0.5f), 0.0f, 1.0f));
    DL_LOG_INFO("Models", "layer themes loaded, ripple %.2f s", m_ripple.Seconds());
}

void Models::LoadLighting(const Config& config)
{
    SetLighting(ReadLightingSettings(config));
    m_lines = ReadLineSettings(config);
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
    const XMFLOAT3 clear = ThemeOf(m_ripple.Outer()).clear;
    out[0] = clear.x;
    out[1] = clear.y;
    out[2] = clear.z;
    out[3] = 1.0f;
}

// ---------------------------------------------------------------------------------------------------------------------
// the keys and the clock
// ---------------------------------------------------------------------------------------------------------------------

void Models::ToggleWireframe()
{
    m_wireframe = !m_wireframe;
}

void Models::ToggleLayer()
{
    m_ripple.Toggle();
    DL_LOG_INFO("Models", "layer: going to %s", m_ripple.Target() == 0 ? "A" : "B");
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
    ComPtr<ID3D11DepthStencilView> screenDepth;
    context->OMGetRenderTargets(1, screenView.GetAddressOf(), screenDepth.GetAddressOf());
    D3D11_VIEWPORT viewport{};
    UINT viewportCount = 1;
    context->RSGetViewports(&viewportCount, &viewport);
    if (!screenView || viewportCount == 0 || !(viewport.Width > 0.0f) || !(viewport.Height > 0.0f) ||
        !EnsurePicture(static_cast<UINT>(viewport.Width), static_cast<UINT>(viewport.Height)))
    {
        return; // the log has said why; the screen keeps the clear colour of Device
    }
    // linear, before the grade; alpha the moment whose grade it takes (shaders/post.hlsl)
    const int outer = m_ripple.Outer();
    const XMFLOAT3 clearColor = ThemeOf(outer).clear;
    const float clear[4] = {clearColor.x, clearColor.y, clearColor.z, outer == 0 ? 0.0f : 1.0f};
    context->ClearRenderTargetView(m_picture.renderView.Get(), clear);
    ID3D11RenderTargetView* pictureView = m_picture.renderView.Get();
    context->OMSetRenderTargets(1, &pictureView, screenDepth.Get());

    if (!(m_ripple.Active() && DrawRipple(context, view, projection, eye)))
    {
        // idle (or the pictures of the ripple could not be made): one layer
        BindScenePipeline(context);
        DrawObjects(context, view, projection, eye, m_ripple.Active() ? m_ripple.Target() : m_ripple.Outer());
    }
    const bool bloom = DrawBloom(context);                 // ModelsPost.cpp
    DrawGrade(context, screenView.Get(), viewport, bloom); // ModelsPost.cpp
}

// The numbers of the title bar follow the layer the screen is going to show; the static batch counts what the last
// frame drew of it (its squares in view), the objects all of theirs.
int Models::TriangleTotal() const
{
    const unsigned layerBit = 1u << m_ripple.Target();
    int total = m_batchTriangles;
    for (const SceneObject& object : Objects())
    {
        if ((object.layerMask & layerBit) != 0)
        {
            total += static_cast<int>(m_meshes[static_cast<std::size_t>(object.shape)].indexCount / 3);
        }
    }
    return total;
}

int Models::VisibleModelCount() const
{
    const unsigned layerBit = 1u << m_ripple.Target();
    int count = 0;
    for (const SceneObject& object : Objects())
    {
        if ((object.layerMask & layerBit) != 0 && object.checker < 0.5f) // (the floor is not a "model")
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
               m_ripple.Target() == 0 ? L"A" : L"B");
    return text;
}

} // namespace dl
