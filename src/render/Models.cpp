// Models.cpp - Init, Shutdown, the settings, the keys, the clock and Draw (render/Models.h).
#include "render/ModelsInternal.h"
#include "render/QualitySettings.h"

#include "render/StateGuard.h"

#include <algorithm>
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
        !shaders.shapeVS || !shaders.shapeLayout || !shaders.townPS || !shaders.townHolePS ||
        !shaders.skyPS || !shaders.skyMapPS || !shaders.fullScreenVS || !shaders.ripplePS || !shaders.gradePS)
    {
        Shutdown();
        return false;
    }
    UseShaders(shaders);
    // the three constant buffers are written every frame (DYNAMIC + WRITE_DISCARD)
    D3D11_BUFFER_DESC cb{};
    cb.Usage = D3D11_USAGE_DYNAMIC;
    cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
    static_assert(sizeof(FrameConstants) == 880, "cbuffer Frame is 55 registers of 16 bytes");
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
        !CreateMaterialResources() || !CreateSkinResources() || !CreateSkyMap())
    {
        Shutdown();
        return false;
    }
    LoadClosePieces("data/close.dlc");
    // the rain of the storm night: a pass that cannot be made is not an error either: the log says so and the picture has no rain
    CreateRainResources();
    // the shadow map: a map that cannot be made is not an error, the shadows are off and the log says so
    if (m_lighting.shadows && !CreateShadowMaps(m_lighting.shadowSize))
    {
        m_lighting.shadows = false;
    }
    DL_LOG_INFO("Models", "ready: %d segments, %d triangles, shadows %s", m_segments, TriangleTotal(),
                m_lighting.shadows ? "on" : "off");
    return true;
}

void Models::Shutdown()
{
    m_shaders = ShaderSet{};
    for (GpuMesh& mesh : m_meshes)
    {
        mesh = GpuMesh{};
    }
    m_pieces.clear();
    m_batch = GpuMesh{};
    for (GpuMesh& props : m_stateBatches)
    {
        props = GpuMesh{};
    }
    m_plants.clear();
    m_leafPicture.Reset();
    m_grass = GpuGrass{};
    for (LayerTarget& target : m_targets)
    {
        target = LayerTarget{};
    }
    m_targetWidth = 0;
    m_targetHeight = 0;
    m_picture = LayerTarget{};
    m_photoPicture = LayerTarget{};
    m_photoSize = 0;
    m_photoReflect = ReflectCopies{};
    m_pictureWidth = 0;
    m_pictureHeight = 0;
    m_gradeBuffer.Reset();
    // The copies for the reflections are made again only when the picture changes size: kept over a recovery, the
    // water would copy the new device's picture into the old device's textures.
    m_reflect = ReflectCopies{};
    m_reflectWarned = false; // a new device may fail the copies again: the log says so again
    m_waterBlend.Reset();
    m_waterDepth.Reset();
    m_layerDepth.Reset();
    m_equalDepth.Reset();
    for (BloomLevel& level : m_bloomLevels)
    {
        level = BloomLevel{};
    }
    m_bloomForWidth = 0;
    m_bloomForHeight = 0;
    m_bloomBuffer.Reset();
    m_focusHalves = {};
    m_focusBuffer.Reset();
    ReleaseShadowMaps();
    m_coverMap.Reset();
    m_coverTarget.Reset();
    m_coverBits = 0;
    m_shadowSampler.Reset();
    m_shadowRaster.Reset();
    m_additiveBlend.Reset();
    m_haloBlend.Reset();
    m_lampBuffer.Reset();
    m_resolveBuffer.Reset();
    m_samples = 1;
    m_rainBlend.Reset();
    for (int i = 0; i < 2; ++i)
    {
        m_seaEnergyTarget[i].Reset();
        m_seaEnergyView[i].Reset();
    }
    m_seaStepBuffer.Reset();
    m_slimBuffer.Reset();
    m_seaEnergyLive = false;
    m_rainDropBuffer.Reset();
    m_noDepthState.Reset();
    m_noCullState.Reset();
    m_backFaceState.Reset();
    m_sampler.Reset();
    m_artMap.Reset();
    m_rockNormal.Reset();
    m_rockPaint.Reset();
    m_artSampler.Reset();
    m_groundMap.Reset();
    m_groundBuffer.Reset();
    m_shoreMap.Reset();
    m_shoreByte = 0.0f;
    m_colourSampler.Reset();
    m_skyMapTarget.Reset();
    m_skyMapView.Reset();
    m_skyMapSampler.Reset();
    m_materialModels.clear();
    m_skinnedModels.clear();
    m_materials.clear();
    m_textures.Shutdown();
    for (GpuMesh& mesh : m_texturedMeshes)
    {
        mesh = GpuMesh{};
    }
    m_materialBuffer.Reset();
    m_jointBuffer.Reset();
    m_toonBuffer.Reset();
    m_rippleBuffer.Reset();
    m_blendState.Reset();
    m_coverageBlend.Reset();
    m_depthState.Reset();
    m_wireState.Reset();
    m_solidState.Reset();
    m_objectBuffer.Reset();
    m_frameBuffer.Reset();
    m_device.Reset();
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
    m_focusSettings = ReadDepthOfField(config);
    DL_LOG_INFO("Models", "lighting: shadows %s %d (radius %.0f m, near %.0f m), lamps %s, exposure %.2f, knee %.2f",
                m_lighting.shadows ? "on" : "off", m_lighting.shadowSize, static_cast<double>(m_lighting.shadowRadius),
                static_cast<double>(m_lighting.shadowNear), m_lighting.pointLights ? "on" : "off",
                static_cast<double>(m_lighting.exposure), static_cast<double>(m_lighting.knee));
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
        ReleaseShadowMaps(); // no shadows: the memory goes back
    }
    else if (m_shadowSize != m_lighting.shadowSize || !m_shadow->view)
    {
        if (!CreateShadowMaps(m_lighting.shadowSize))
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

bool Models::GoTo(const scene::Scenery& target, float seconds, LayerRipple::Shape shape)
{
    if (!m_ripple.GoTo(target, seconds, shape))
    {
        return false;
    }
    DL_LOG_INFO("Models", "going to prop state %d in the light %s, %.2f s", target.state,
                kLightingNames[target.light], static_cast<double>(seconds));
    return true;
}

void Models::ToggleStorm()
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
    const bool wasPrint = m_ripple.Active() && m_ripple.Opens() == LayerRipple::Shape::Print;
    m_ripple.Update(dt);
    const float worldDt = dt * m_ripple.TargetPace();
    m_time = std::fmod(m_time + worldDt, 3600.0f); // the water moves on (wrapped once an hour: a float keeps its precision)
    if (!m_ripple.Active())
    {
        m_motes = wasPrint ? 1.0f : (std::max)(0.0f, m_motes - dt / kMotesFade);
        m_outerTime = m_motes > 0.0f ? m_outerTime : m_time;
    }
    else
    {
        m_motes = 0.0f;
        m_outerTime += dt * m_ripple.OuterPace();
    }
    m_seaStepSeconds = worldDt; // the energy of the glowing sea steps once by this, whatever the pictures of the frame (StepSeaGlow)
}

void Models::LogLastFrame() const
{
    const scene::Scenery& left = m_ripple.OnScreen();
    const scene::Scenery& opens = m_ripple.Target();
    DL_LOG_INFO("Models", "the last frame: %u, %d draw calls, %zu figures, the time of the world %.3f s at a pace of %.4f", m_frameNumber, m_drawCalls, m_skinnedModels.size(),
                static_cast<double>(m_time), static_cast<double>(m_ripple.TargetPace()));
    if (m_ripple.Active())
    {
        DL_LOG_INFO("Models", "it stood in a %s, %.3f of it passed: state %d light %d is left, state %d light %d opens", m_ripple.Opens() == LayerRipple::Shape::Print ? "step through a photo" : "ripple",
                    static_cast<double>(m_ripple.Passed()), left.state, left.light, opens.state, opens.light);
    }
    if (m_timer != nullptr && m_timer->Valid())
    {
        DL_LOG_INFO("Models", "a frame before it took the GPU %.1f ms: shadow %.1f, scene %.1f, figures %.1f", static_cast<double>(m_timer->Ms(GpuTimer::kFrame)),
                    static_cast<double>(m_timer->Ms(GpuTimer::kShadow)), static_cast<double>(m_timer->Ms(GpuTimer::kScene)), static_cast<double>(m_timer->Ms(GpuTimer::kFigures)));
    }
}

void Models::Draw(ID3D11DeviceContext* context, const XMMATRIX& view, const XMMATRIX& projection, const XMFLOAT3& eye)
{
    DL_ASSERT(context != nullptr, "Models::Draw needs a context");
    if (context == nullptr || !m_shaders.sceneVS || !m_shaders.scenePS)
    {
        return; // Init did not work: the log has said so; the program goes on without the models
    }
    const StateGuard guard(context);
    const GpuScope sceneTime(m_timer, context, GpuTimer::kScene);
    m_drawCalls = 0;
    m_batchTriangles = 0;
    ++m_frameNumber;

    // ---- the screen that Device bound: the scene goes into the float picture first, the grade brings it back
    ComPtr<ID3D11RenderTargetView> screenView;
    context->OMGetRenderTargets(1, screenView.GetAddressOf(), nullptr);
    D3D11_VIEWPORT viewport{};
    UINT viewportCount = 1;
    context->RSGetViewports(&viewportCount, &viewport);
    D3D11_VIEWPORT inner = viewport; // of the picture: the screen's, or smaller at low quality; every pass up to the grade takes it
    inner.Width = ScaledPixels(viewport.Width, m_pictureScale);
    inner.Height = ScaledPixels(viewport.Height, m_pictureScale);
    if (!screenView || viewportCount == 0 || !(viewport.Width > 0.0f) || !(viewport.Height > 0.0f) ||
        !EnsurePicture(static_cast<UINT>(inner.Width), static_cast<UINT>(inner.Height)))
    {
        return; // the log has said why; the screen keeps the clear colour of Device
    }
    // the ripple's two pictures with the frame's own: made at the first frame, they cost a stall of that frame. A
    // failure here is not one of this frame: DrawRipple asks again and draws one picture if they still cannot be made
    EnsureLayerTargets(static_cast<UINT>(inner.Width), static_cast<UINT>(inner.Height));
    // the energy of the glowing sea, once a frame before its pictures (ModelsSeaGlow.cpp); it binds a target of its own
    StepSeaGlow(context);
    context->RSSetViewports(1, &inner);
    const float* horizon = LightingOf(OnScreen()).horizon;
    const float clear[4] = {horizon[0], horizon[1], horizon[2], 1.0f}; // linear, before the grade (alpha: the moment of the grade, shaders/post.hlsl)
    context->ClearRenderTargetView(m_picture.renderView.Get(), clear);
    context->ClearDepthStencilView(m_picture.depthView.Get(), D3D11_CLEAR_DEPTH, 1.0f, 0); // 1.0 = the far plane
    ID3D11RenderTargetView* pictureView = m_picture.renderView.Get();
    context->OMSetRenderTargets(1, &pictureView, m_picture.depthView.Get());

    if (!(Switching() && DrawRipple(context, view, projection, eye, inner)))
    {
        // idle, where the target is the scenery on the screen (or the pictures of the ripple could not be made): one picture
        BindScenePipeline(context);
        DrawObjects(context, view, projection, eye, Target(), 1, m_picture);
    }
    ResolveColour(context, m_picture, m_picture.resolvedView.Get()); // the bloom and the grade read the picture at one sample
    DrawFocus(context, projection);                        // ModelsPost.cpp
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
            const GpuMesh* mesh = MeshOf(object);
            total += mesh != nullptr ? static_cast<int>(mesh->indexCount / 3) : 0;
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
    static constexpr const char* kStateNames[scene::kStateCount] = {"evening", "night", "noon", "festival"}; // scene/SceneData.h
    wchar_t text[160];
    swprintf_s(text, L"%d models | %d draws | %d segments | %d triangles | %s | props %hs", VisibleModelCount(),
               m_drawCalls, m_segments, TriangleTotal(), m_wireframe ? L"wireframe" : L"solid",
               kStateNames[Target().state]);
    return text;
}

} // namespace dl
