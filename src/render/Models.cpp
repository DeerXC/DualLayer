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
    ComPtr<ID3DBlob> vsBlob;
    ComPtr<ID3DBlob> psBlob;
    ComPtr<ID3DBlob> batchBlob;
    ComPtr<ID3DBlob> skyBlob;
    if (!CompileShader(kModelsShaderPath, "VSMain", "vs_5_0", vsBlob) ||
        !CompileShader(kModelsShaderPath, "PSMain", "ps_5_0", psBlob) ||
        !CompileShader(kModelsShaderPath, "VSBatched", "vs_5_0", batchBlob) ||
        !CompileShader(kModelsShaderPath, "PSSky", "ps_5_0", skyBlob))
    {
        Shutdown();
        return false;
    }
    HRESULT hr =
        m_device->CreateVertexShader(vsBlob->GetBufferPointer(), vsBlob->GetBufferSize(), nullptr, &m_vertexShader);
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreatePixelShader(psBlob->GetBufferPointer(), psBlob->GetBufferSize(), nullptr, &m_pixelShader);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "creating the shader objects failed (0x%08X)", static_cast<unsigned>(hr));
        Shutdown();
        return false;
    }
    hr = m_device->CreatePixelShader(skyBlob->GetBufferPointer(), skyBlob->GetBufferSize(), nullptr, &m_skyPixelShader);
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "creating the sky shader failed (0x%08X)", static_cast<unsigned>(hr));
        Shutdown();
        return false;
    }
    SetDebugName(m_skyPixelShader.Get(), "Models.Sky.PS");
    // a vertex is MeshVertex: a position (12 bytes), then a normal (12 bytes)
    const D3D11_INPUT_ELEMENT_DESC layout[] = {
        {"POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(MeshVertex, position), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"NORMAL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(MeshVertex, normal), D3D11_INPUT_PER_VERTEX_DATA, 0},
    };
    hr = m_device->CreateInputLayout(layout, ARRAYSIZE(layout), vsBlob->GetBufferPointer(), vsBlob->GetBufferSize(),
                                     &m_inputLayout);
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateVertexShader(batchBlob->GetBufferPointer(), batchBlob->GetBufferSize(), nullptr,
                                          &m_batchVertexShader);
    }
    // a baked vertex is BatchVertex: position (12 bytes), normal (12), colour (16), parameters (16), the place in the
    // occlusion map (8)
    const D3D11_INPUT_ELEMENT_DESC batchLayout[] = {
        {"POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(BatchVertex, position), D3D11_INPUT_PER_VERTEX_DATA,
         0},
        {"NORMAL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(BatchVertex, normal), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"COLOR", 0, DXGI_FORMAT_R32G32B32A32_FLOAT, 0, offsetof(BatchVertex, color), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 0, DXGI_FORMAT_R32G32B32A32_FLOAT, 0, offsetof(BatchVertex, params), D3D11_INPUT_PER_VERTEX_DATA,
         0},
        {"TEXCOORD", 1, DXGI_FORMAT_R32G32_FLOAT, 0, offsetof(BatchVertex, uv), D3D11_INPUT_PER_VERTEX_DATA, 0},
    };
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateInputLayout(batchLayout, ARRAYSIZE(batchLayout), batchBlob->GetBufferPointer(),
                                         batchBlob->GetBufferSize(), &m_batchLayout);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR(
            "Models",
            "CreateInputLayout failed (0x%08X): the vertex of the shader and MeshVertex / BatchVertex do not match",
            static_cast<unsigned>(hr));
        Shutdown();
        return false;
    }
    // the two constant buffers are written every frame (DYNAMIC + WRITE_DISCARD)
    D3D11_BUFFER_DESC cb{};
    cb.Usage = D3D11_USAGE_DYNAMIC;
    cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
    static_assert(sizeof(FrameConstants) == 496, "cbuffer Frame is 31 registers of 16 bytes");
    cb.ByteWidth = sizeof(FrameConstants);
    hr = m_device->CreateBuffer(&cb, nullptr, &m_frameBuffer);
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
    SetDebugName(m_vertexShader.Get(), "Models.VS");
    SetDebugName(m_pixelShader.Get(), "Models.PS");
    SetDebugName(m_inputLayout.Get(), "Models.InputLayout");
    SetDebugName(m_batchVertexShader.Get(), "Models.Batch.VS");
    SetDebugName(m_batchLayout.Get(), "Models.Batch.InputLayout");
    SetDebugName(m_frameBuffer.Get(), "Models.FrameCB");
    SetDebugName(m_objectBuffer.Get(), "Models.ObjectCB");
    SetDebugName(m_lampBuffer.Get(), "Models.LampsCB");
    if (!CreateStates() || !CreateRippleResources() || !CreateMeshes(m_segments) || !CreateFigureBuffers())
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
    m_sampler.Reset();
    m_artMap.Reset();
    m_artSampler.Reset();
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
    waterBlend.RenderTarget[0].SrcBlendAlpha = D3D11_BLEND_ONE;
    waterBlend.RenderTarget[0].DestBlendAlpha = D3D11_BLEND_INV_SRC_ALPHA;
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
    UploadFigures(context);

    if (m_ripple.Active() && DrawRipple(context, view, projection, eye))
    {
        return;
    }
    // idle (or the pictures of the ripple could not be made): one layer, straight to the screen
    BindScenePipeline(context);
    DrawObjects(context, view, projection, eye, m_ripple.Active() ? m_ripple.Target() : m_ripple.Outer());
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
