// ModelsShadow.cpp - the shadow map of the sun or the moon (render/Models.h "Light", render/ShadowMath.h).
#include "render/ModelsInternal.h"
#include "render/Planes.h"
#include "render/StateGuard.h"

#include <cstddef>
#include <cstring>

using Microsoft::WRL::ComPtr;
using namespace DirectX;

namespace dl
{

using scene::SceneObject;

// The shadow map: a 32-bit depth texture of two slices, the wide box round the camera and the near one, that is drawn into (as depth buffers) and
// then read by the model shader (as one array): typeless, with a depth view for each slice and a shader view of both.
bool Models::CreateShadowMap(int size)
{
    ReleaseShadowMap();
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = static_cast<UINT>(size);
    desc.Height = static_cast<UINT>(size);
    desc.MipLevels = 1;
    desc.ArraySize = 2;
    desc.Format = DXGI_FORMAT_R32_TYPELESS;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_DEFAULT;
    desc.BindFlags = D3D11_BIND_DEPTH_STENCIL | D3D11_BIND_SHADER_RESOURCE;
    HRESULT hr = m_device->CreateTexture2D(&desc, nullptr, &m_shadowTexture);
    for (UINT slice = 0; slice < 2 && SUCCEEDED(hr); ++slice)
    {
        const CD3D11_DEPTH_STENCIL_VIEW_DESC depthView(D3D11_DSV_DIMENSION_TEXTURE2DARRAY, DXGI_FORMAT_D32_FLOAT, 0, slice, 1);
        hr = m_device->CreateDepthStencilView(m_shadowTexture.Get(), &depthView, &m_shadowDsv[slice]);
    }
    if (SUCCEEDED(hr))
    {
        const CD3D11_SHADER_RESOURCE_VIEW_DESC shaderView(D3D11_SRV_DIMENSION_TEXTURE2DARRAY, DXGI_FORMAT_R32_FLOAT, 0, 1, 0, 2);
        hr = m_device->CreateShaderResourceView(m_shadowTexture.Get(), &shaderView, &m_shadowSrv);
    }
    if (FAILED(hr))
    {
        DL_LOG_WARN("Models", "the shadow map (%d x %d) could not be made (0x%08X): no shadows", size, size,
                    static_cast<unsigned>(hr));
        ReleaseShadowMap();
        return false;
    }
    SetDebugName(m_shadowTexture.Get(), "Models.Shadow.Depth");
    SetDebugName(m_shadowDsv[0].Get(), "Models.Shadow.Wide");
    SetDebugName(m_shadowDsv[1].Get(), "Models.Shadow.Near");
    SetDebugName(m_shadowSrv.Get(), "Models.Shadow.SRV");
    m_shadowSize = size;
    DL_LOG_INFO("Models", "shadow map: 2 x %d x %d", size, size);
    return true;
}

void Models::ReleaseShadowMap()
{
    m_shadowSrv.Reset();
    m_shadowDsv[0].Reset();
    m_shadowDsv[1].Reset();
    m_shadowTexture.Reset();
    m_shadowSize = 0;
}

// What stands over the ground: the town seen from straight above into one depth texture over the ground of the shore map, so
// a point is under cover when something in the map is higher than it (shaders/surface.hlsli RainOpen). WHY a map and not the
// shadow of the moon, which the drops take for cover: the moon stands low, and the lee of a house in the open would be dry.
// Drawn again only when the props of the picture are others than those it holds: a prop state stands still. The plants are left
// out, since a crown lets the rain through.
void Models::DrawCoverMap(ID3D11DeviceContext* context, const Picture& picture)
{
    if (m_coverBits == picture.townBits)
    {
        return;
    }
    m_coverBits = picture.townBits; // also when it fails below: it is not tried again at every picture
    if (!(m_shorePlace.z > 0.0f) || !(m_shorePlace.w > 0.0f) || !EnsureCoverMap())
    {
        return; // a town without the map of its ground: it is wet everywhere
    }
    const StateGuard guard(context); // the picture's target, viewport and states come back at the end
    BindScenePipeline(context);
    ID3D11ShaderResourceView* none[1] = {};
    context->PSSetShaderResources(22, 1, none); // a texture cannot be read and drawn into at once
    context->OMSetRenderTargets(0, nullptr, m_coverTarget.Get());
    const D3D11_VIEWPORT viewport{0.0f, 0.0f, static_cast<float>(kCoverSize), static_cast<float>(kCoverSize), 0.0f, 1.0f};
    context->RSSetViewports(1, &viewport);
    context->ClearDepthStencilView(m_coverTarget.Get(), D3D11_CLEAR_DEPTH, 1.0f, 0);
    context->RSSetState(m_shadowRaster.Get()); // both sides of a roof
    context->PSSetShader(nullptr, nullptr, 0); // depth only
    // straight down, row vectors: x of the ground across, z down the texture (its row 0 the south edge, as the shore map's),
    // the depth 0 at kCoverTop and 1 kCoverDeep metres under it
    FrameConstants above = MakeFrame(picture);
    above.viewProjection = XMFLOAT4X4(2.0f * m_shorePlace.z, 0.0f, 0.0f, 0.0f,       //
                                      0.0f, 0.0f, -1.0f / kCoverDeep, 0.0f,          //
                                      0.0f, -2.0f * m_shorePlace.w, 0.0f, 0.0f,      //
                                      -1.0f - 2.0f * m_shorePlace.x * m_shorePlace.z, //
                                      1.0f + 2.0f * m_shorePlace.y * m_shorePlace.w, kCoverTop / kCoverDeep, 1.0f);
    if (WriteFrame(context, above))
    {
        int draws = 0; // not of the picture: counted nowhere
        DrawBatch(context, picture, m_batch, draws, nullptr);
        DrawBatch(context, picture, m_stateBatches[static_cast<std::size_t>(picture.scenery.state)], draws, nullptr);
        DL_LOG_INFO("Models", "map of the cover: %u x %u over %.0f x %.0f m, %d draws", kCoverSize, kCoverSize,
                    static_cast<double>(1.0f / m_shorePlace.z), static_cast<double>(1.0f / m_shorePlace.w), draws);
    }
}

// The texture of DrawCoverMap, made once for a device.
bool Models::EnsureCoverMap()
{
    if (m_coverMap)
    {
        return true;
    }
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = kCoverSize;
    desc.Height = kCoverSize;
    desc.MipLevels = 1;
    desc.ArraySize = 1;
    desc.Format = DXGI_FORMAT_R16_TYPELESS; // 160 m in 65536 steps: 2.5 mm
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_DEFAULT;
    desc.BindFlags = D3D11_BIND_DEPTH_STENCIL | D3D11_BIND_SHADER_RESOURCE;
    ComPtr<ID3D11Texture2D> texture;
    ComPtr<ID3D11DepthStencilView> write;
    ComPtr<ID3D11ShaderResourceView> read;
    HRESULT hr = m_device->CreateTexture2D(&desc, nullptr, &texture);
    if (SUCCEEDED(hr))
    {
        const CD3D11_DEPTH_STENCIL_VIEW_DESC view(D3D11_DSV_DIMENSION_TEXTURE2D, DXGI_FORMAT_D16_UNORM);
        hr = m_device->CreateDepthStencilView(texture.Get(), &view, &write);
    }
    if (SUCCEEDED(hr))
    {
        const CD3D11_SHADER_RESOURCE_VIEW_DESC view(D3D11_SRV_DIMENSION_TEXTURE2D, DXGI_FORMAT_R16_UNORM, 0, 1);
        hr = m_device->CreateShaderResourceView(texture.Get(), &view, &read);
    }
    if (FAILED(hr))
    {
        DL_LOG_WARN("Models", "the map of the cover (%u x %u) could not be made (0x%08X): the storm wets the rooms too",
                    kCoverSize, kCoverSize, static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(texture.Get(), "Models.Cover.Map");
    m_coverTarget = write;
    m_coverMap = read;
    return true;
}

// What casts in the box `fit`, seen from the light, into one slice of the shadow map (depth only). False when the constants could not be written.
bool Models::DrawCasters(ID3D11DeviceContext* context, const Picture& picture, const ShadowFit& fit, ID3D11DepthStencilView* slice)
{
    context->OMSetRenderTargets(0, nullptr, slice);
    context->ClearDepthStencilView(slice, D3D11_CLEAR_DEPTH, 1.0f, 0);
    BindScenePipeline(context);
    context->RSSetState(m_shadowRaster.Get());
    context->PSSetShader(nullptr, nullptr, 0); // depth only
    FrameConstants lightFrame = MakeFrame(picture);
    std::memcpy(&lightFrame.viewProjection, fit.viewProj, sizeof(fit.viewProj)); // the same shaders, seen from the light
    if (!WriteFrame(context, lightFrame))
    {
        return false;
    }
    int draws = 0; // not of the picture: counted nowhere
    // the squares in the shadow box, its four sides only, as the shadow raster does not clip depth, that cast into the picture
    const float* light = LightingOf(picture.scenery).toLight;
    const Frustum shadowFrustum = CasterFrustum(FrustumOf(fit.viewProj, true), picture.cameraFrustum, light);
    {
        const GpuScope townTime(m_timer, context, GpuTimer::kTownCast);
        DrawBatch(context, picture, m_batch, draws, &shadowFrustum);
        DrawBatch(context, picture, m_stateBatches[static_cast<std::size_t>(picture.scenery.state)], draws, &shadowFrustum);
    }
    {
        const GpuScope plantTime(m_timer, context, GpuTimer::kPlantCast);
        DrawPlants(context, picture, true, shadowFrustum, draws); // ModelsPlants.cpp
    }
    for (const SceneObject& object : Objects())
    {
        // what casts: the objects of this moment that are solid things, not water, not glow, not a halo
        if ((object.states & picture.stateBit) != 0 && !scene::IsSea(object.checker) && !scene::IsHalo(object.checker) &&
            object.glow <= 0.05f && !ObjectOutside(shadowFrustum, object))
        {
            DrawObject(context, object, draws);
        }
    }
    DrawMaterialModels(context, picture, true, draws); // ModelsMaterials.cpp
    DrawSkinnedModels(context, picture, shadowFrustum, true, draws); // ModelsSkinned.cpp
    return true;
}

// The shadow pass: the casters of this moment into both slices of the map. Afterwards the
// picture's own target, viewport and pipeline are bound again, and the map is bound to t0 for the model shader.
void Models::DrawShadowPass(ID3D11DeviceContext* context, Picture& picture)
{
    const GpuScope shadowTime(m_timer, context, GpuTimer::kShadow);
    ComPtr<ID3D11RenderTargetView> savedView;
    ComPtr<ID3D11DepthStencilView> savedDepth;
    context->OMGetRenderTargets(1, savedView.GetAddressOf(), savedDepth.GetAddressOf());
    D3D11_VIEWPORT savedViewport{};
    UINT savedViewports = 1;
    context->RSGetViewports(&savedViewports, &savedViewport);
    ID3D11ShaderResourceView* noView[1] = {}; // the map cannot be read while it is drawn into
    context->PSSetShaderResources(0, 1, noView);
    const D3D11_VIEWPORT mapViewport{0.0f, 0.0f, static_cast<float>(m_shadowSize), static_cast<float>(m_shadowSize),
                                     0.0f, 1.0f};
    context->RSSetViewports(1, &mapViewport);
    picture.shadowOn = DrawCasters(context, picture, picture.fit, m_shadowDsv[0].Get()) &&
                       DrawCasters(context, picture, picture.fitNear, m_shadowDsv[1].Get());
    ID3D11RenderTargetView* renderView = savedView.Get();
    context->OMSetRenderTargets(1, &renderView, savedDepth.Get());
    if (savedViewports > 0)
    {
        context->RSSetViewports(1, &savedViewport);
    }
    BindScenePipeline(context); // the shaders, the states and the buffers of the picture again
    if (picture.shadowOn)
    {
        ID3D11ShaderResourceView* map = m_shadowSrv.Get();
        context->PSSetShaderResources(0, 1, &map);
        ID3D11SamplerState* compare = m_shadowSampler.Get();
        context->PSSetSamplers(0, 1, &compare);
    }
}

} // namespace dl
