// ModelsScene.cpp - one picture of a moment, pass by pass (Models::DrawObjects).
#include "render/ModelsInternal.h"

#include "render/Lights.h"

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
// Draw
// ---------------------------------------------------------------------------------------------------------------------

void Models::BindScenePipeline(ID3D11DeviceContext* context)
{
    context->OMSetDepthStencilState(m_depthState.Get(), 0);
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    context->RSSetState(m_wireframe ? m_wireState.Get() : m_solidState.Get());
    context->IASetInputLayout(m_inputLayout.Get());
    context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    context->VSSetShader(m_vertexShader.Get(), nullptr, 0);
    context->PSSetShader(m_pixelShader.Get(), nullptr, 0);
    ID3D11Buffer* constants[3] = {m_frameBuffer.Get(), m_objectBuffer.Get(), m_lampBuffer.Get()};
    context->VSSetConstantBuffers(0, 3, constants);
    context->PSSetConstantBuffers(0, 3, constants);
    ID3D11SamplerState* compare =
        m_shadowSampler.Get(); // the shader declares the shadow sampler even when there are no shadows
    context->PSSetSamplers(0, 1, &compare);
}

// One object: its constants, then its shape. Used by the shadow pass (which only needs its place) and the normal pass
// alike.
void Models::DrawObject(ID3D11DeviceContext* context, const SceneObject& object, int& drawCounter)
{
    const GpuMesh& mesh = m_meshes[static_cast<std::size_t>(object.shape)];
    if (!mesh.vertexBuffer || !mesh.indexBuffer || mesh.indexCount == 0)
    {
        return;
    }
    // World = Scale * Rotation * Translation: first the size, then the tilt and the turn, then the place (row vectors:
    // read left to right)
    const XMMATRIX world = XMMatrixScaling(object.scale[0], object.scale[1], object.scale[2]) *
                           XMMatrixRotationX(object.tilt) * XMMatrixRotationY(object.yaw) *
                           XMMatrixTranslation(object.position[0], object.position[1], object.position[2]);
    // the city (an object of both layers that does not shine by itself) takes the stone of the layer; the key objects
    // of one layer and everything that glows keep their own colours, so that red, blue and gold always mean the same
    const float city = (object.layerMask == scene::kLayerBoth && object.glow <= 0.0f) ? 1.0f : 0.0f;
    const XMFLOAT4 color(batch_detail::SrgbToLinear(object.colorSrgb[0]), batch_detail::SrgbToLinear(object.colorSrgb[1]),
                         batch_detail::SrgbToLinear(object.colorSrgb[2]), city);
    if (!WriteObject(context, world, color,
                     XMFLOAT4(object.checker, object.shineStrength, object.shininess, object.glow)))
    {
        return;
    }
    ID3D11Buffer* vertexBuffer = mesh.vertexBuffer.Get();
    const UINT stride = sizeof(MeshVertex);
    const UINT offset = 0;
    context->IASetVertexBuffers(0, 1, &vertexBuffer, &stride, &offset);
    context->IASetIndexBuffer(mesh.indexBuffer.Get(), DXGI_FORMAT_R32_UINT, 0);
    context->DrawIndexed(mesh.indexCount, 0, 0);
    ++drawCounter;
}

// The constants of one draw (cbuffer Object): its world matrix, the matrix of its normals, its colour and knobs.
bool Models::WriteObject(ID3D11DeviceContext* context, const XMMATRIX& world, const XMFLOAT4& color,
                         const XMFLOAT4& params)
{
    ObjectConstants data{};
    XMStoreFloat4x4(&data.world, world);
    // A normal is not moved like a point: on a stretched object it must be turned the other way (the inverse
    // transpose), or the light is wrong. For this affine matrix the 3x3 part of the result is the inverse transpose of
    // the 3x3 of `world`.
    XMStoreFloat4x4(&data.normalMatrix, XMMatrixTranspose(XMMatrixInverse(nullptr, world)));
    data.color = color;
    data.params = params;
    D3D11_MAPPED_SUBRESOURCE objectMap{};
    if (FAILED(context->Map(m_objectBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &objectMap)))
    {
        return false;
    }
    std::memcpy(objectMap.pData, &data, sizeof(data));
    context->Unmap(m_objectBuffer.Get(), 0);
    return true;
}

// One picture of the moment `layer`, pass by pass. Each pass is a method in the file of its subject; they share the
// state of the picture (Picture, render/ModelsInternal.h): what the camera sees and whether the shadow map is drawn.
void Models::DrawObjects(ID3D11DeviceContext* context, const XMMATRIX& view, const XMMATRIX& projection,
                         const XMFLOAT3& eye, int layer)
{
    Picture picture = BeginPicture(view, projection, eye, layer);
    WriteLamps(context, picture);
    if (picture.wantShadow)
    {
        DrawShadowPass(context, picture); // ModelsShadow.cpp
    }
    // ---- the fixed city of this layer: one draw call
    if (!SetFrame(context, picture, layer, picture.circle ? 1.0f : 0.0f))
    {
        return;
    }
    if (m_townAtmosphere && ThemeOf(layer).gradientSky)
    {
        DrawSky(context);
    }
    DrawOpaque(context, picture);
    DrawWater(context, picture); // ModelsWater.cpp
    DrawHalos(context);
    // ---- the rain of B (6.11): over everything of the picture, the water and the halos too. The frame buffer is
    // written again with the frame of B (the circle of the lantern may have left that of A in it): the drops read its
    // shadow and its lamps
    if (layer == 1 && m_rain.amount > 0.0f)
    {
        SetFrame(context, picture, layer, picture.circle ? 1.0f : 0.0f);
    }
    DrawRain(context, layer, view, projection, eye); // ModelsRain.cpp
    if (picture.shadowOn)
    {
        ID3D11ShaderResourceView* none[1] =
            {}; // the map is drawn into again for the next moment: it must not stay bound
        context->PSSetShaderResources(0, 1, none);
    }
}

Models::Picture Models::BeginPicture(const XMMATRIX& view, const XMMATRIX& projection, const XMFLOAT3& eye,
                                     int layer) const
{
    Picture picture;
    picture.view = view;
    picture.projection = projection;
    picture.eye = eye;
    picture.layer = layer;
    picture.layerBit = 1u << layer;
    // ---- the camera axes (for the sky) and the light of this moment
    const XMMATRIX cameraAxes = XMMatrixTranspose(view);
    XMStoreFloat3(&picture.right, XMVectorScale(cameraAxes.r[0], 1.0f / XMVectorGetX(projection.r[0])));
    XMStoreFloat3(&picture.up, XMVectorScale(cameraAxes.r[1], 1.0f / XMVectorGetY(projection.r[1])));
    XMStoreFloat3(&picture.forward, cameraAxes.r[2]);
    const XMFLOAT3& forward = picture.forward;

    // ---- the shadow box of the sun or the moon: round a point a little ahead of the camera, on the texel grid of the
    // map
    const Theme sunTheme = ThemeOf(layer);
    XMFLOAT3 toLight{};
    XMStoreFloat3(&toLight, XMVector3Normalize(XMLoadFloat3(&sunTheme.toLight)));
    picture.wantShadow = m_lighting.shadows && m_shadowDsv && m_shadowSrv && toLight.y > 0.05f;
    if (picture.wantShadow)
    {
        const float flat = std::sqrt(forward.x * forward.x + forward.z * forward.z);
        const float ahead = m_lighting.shadowRadius * kShadowAhead;
        const float centre[3] = {eye.x + (flat > 1.0e-4f ? forward.x / flat : 0.0f) * ahead, eye.y - 2.0f,
                                 eye.z + (flat > 1.0e-4f ? forward.z / flat : 1.0f) * ahead};
        const float lightDir[3] = {toLight.x, toLight.y, toLight.z};
        picture.fit = FitSunShadow(lightDir, centre, m_lighting.shadowRadius, kShadowHalfDepth, m_shadowSize);
    }
    // what the camera sees, for the squares of the batch
    XMFLOAT4X4 cameraMatrix{};
    XMStoreFloat4x4(&cameraMatrix, view * projection);
    picture.cameraFrustum = FrustumOf(&cameraMatrix.m[0][0], false);
    // the lantern set down in A keeps a circle of A standing in B (scene/Lantern.h): B is drawn without the inside of
    // the circle, then the fixed town of A, in the light of A, only inside it
    picture.circle = layer == 1 && m_lantern.w > 0.0f;
    return picture;
}

// The frame constants of a theme (the layer drawn can borrow the theme of the other: the circle of the lantern).
Models::FrameConstants Models::MakeFrame(const Picture& picture, int themeLayer, float mode) const
{
    const XMFLOAT3& right = picture.right;
    const XMFLOAT3& up = picture.up;
    const XMFLOAT3& forward = picture.forward;
    const bool wantShadow = picture.wantShadow;
    const ShadowFit& fit = picture.fit;
    const Theme theme = ThemeOf(themeLayer);
    const float sunScale = themeLayer == 0 ? m_lighting.sunA : m_lighting.sunB;
    FrameConstants frame{};
    XMStoreFloat4x4(&frame.viewProjection, picture.view * picture.projection);
    frame.eye = picture.eye;
    frame.time = m_time;
    XMStoreFloat3(&frame.toLight, XMVector3Normalize(XMLoadFloat3(&theme.toLight)));
    frame.ambient = 1.0f;
    frame.lightColor =
        XMFLOAT3(theme.lightColor.x * sunScale, theme.lightColor.y * sunScale, theme.lightColor.z * sunScale);
    frame.lanternMode = mode;
    // the sky light of a theme without a sky of its own (the test map): its one colour, less on what looks down
    frame.skyUp = theme.sky;
    frame.skyDown = XMFLOAT3(theme.sky.x * kSkyDownScale, theme.sky.y * kSkyDownScale, theme.sky.z * kSkyDownScale);
    frame.skyBand = XMFLOAT4(themeLayer == 0 ? m_lighting.skyBandA : m_lighting.skyBandB,
                             themeLayer == 0 ? m_lighting.skyCloudLightA : m_lighting.skyCloudLightB, m_lighting.mistDepth,
                             themeLayer == 0 ? m_lighting.mistLightA : m_lighting.mistLightB);
    frame.fogColor = theme.clear; // the fog is the colour of the sky behind it: what is far melts into the background
    frame.fogDensity = theme.fogDensity;
    frame.tint = theme.tint;
    frame.weathering = theme.weathering;
    frame.lantern = m_lantern;
    if (m_townAtmosphere && theme.gradientSky)
    {
        // the town: the shade is lit by the sky that is drawn, the colour of its zenith (DESIGN 6.3, 6.10)
        const float zenith[3] = {theme.zenith.x, theme.zenith.y, theme.zenith.z};
        const float bounce[3] = {theme.groundFill.x, theme.groundFill.y, theme.groundFill.z};
        const SkyLightColours sky =
            SkyLightOf(zenith, bounce, themeLayer == 0 ? m_lighting.skyLightA : m_lighting.skyLightB);
        frame.skyUp = XMFLOAT3(sky.up[0], sky.up[1], sky.up[2]);
        frame.skyDown = XMFLOAT3(sky.down[0], sky.down[1], sky.down[2]);
        frame.skyRight = XMFLOAT4(right.x, right.y, right.z, theme.mistDensity);
        frame.skyUpRay = XMFLOAT4(up.x, up.y, up.z, theme.mistBase + m_lighting.mistFrom);
        frame.skyForward = XMFLOAT4(forward.x, forward.y, forward.z, themeLayer == 0 ? 1.0f : 0.42f);
        frame.skyZenith = XMFLOAT4(theme.zenith.x, theme.zenith.y, theme.zenith.z, 1.0f);
    }
    // the shadow: only in the moment drawn on its own and in the part of B that is B (mode 2, the circle of the
    // lantern, shows A)
    const float texel = 1.0f / static_cast<float>(m_shadowSize > 0 ? m_shadowSize : 1);
    if (wantShadow)
    {
        std::memcpy(&frame.lightViewProj, fit.viewProj, sizeof(fit.viewProj));
    }
    else
    {
        XMStoreFloat4x4(&frame.lightViewProj, XMMatrixTranslation(0.0f, 0.0f, 0.0f)); // (the shader does not look at it)
    }
    const float depthBias = wantShadow ? m_lighting.shadowBias * fit.texelWorld / fit.depthRange : 0.0f;
    const float normalOffset = wantShadow ? m_lighting.shadowNormal * fit.texelWorld : 0.0f;
    frame.shadow =
        XMFLOAT4(texel, depthBias, normalOffset, picture.shadowOn && mode < 1.5f ? m_lighting.shadowStrength : 0.0f);
    frame.grade =
        XMFLOAT4(m_lighting.exposure, m_lighting.knee, static_cast<float>(m_debugView), m_lighting.sunScatter);
    // the style of the light of this theme (render/LightingSettings.h); the debug view "plain" leaves it out
    const StyleConstants style = MakeStyle(m_lighting, themeLayer, m_debugView == kDebugViewPlain);
    std::memcpy(&frame.grade2, style.grade2, sizeof(style.grade2));
    std::memcpy(&frame.styleLight, style.light, sizeof(style.light));
    std::memcpy(&frame.styleFar, style.hazeTint, sizeof(style.hazeTint));
    std::memcpy(&frame.styleMisc, style.misc, sizeof(style.misc));
    std::memcpy(&frame.styleMore, style.more, sizeof(style.more));
    std::memcpy(&frame.styleToon, style.toon, sizeof(style.toon));
    std::memcpy(&frame.styleArt, style.art, sizeof(style.art));
    std::memcpy(&frame.lanternEdge, style.edge, sizeof(style.edge));
    std::memcpy(&frame.styleCharacter, style.character, sizeof(style.character));
    // the contact shadow under the traveller's feet (6.7): its radius is 0 when no figure is drawn, so the shader skips it
    frame.contact = XMFLOAT4(m_contact.x, m_contact.y, m_contact.z, m_contact.w > 0.0f ? m_lighting.contactRadius : 0.0f);
    std::memcpy(&frame.contactShape, style.contact, sizeof(style.contact));
    // the rain of B (6.11): the stone is wet, the sky overcast and the fog thicker; A and the plain view are as they
    // were, and so is the circle of the lantern in B (drawn with the frame of A)
    const RainWet wet = MakeWet(m_rain, themeLayer, m_debugView == kDebugViewPlain || !(m_lighting.style > 0.0f));
    frame.styleMore.z = wet.wet;
    frame.styleMore.w = wet.overcast;
    frame.fogDensity *= wet.fogScale;
    // the sky of the look (6.3): stars only in the night of B, painted clouds in both
    frame.stars = themeLayer == 1 ? m_lighting.starsB : 0.0f;
    frame.skyClouds = themeLayer == 0 ? m_lighting.skyCloudsA : m_lighting.skyCloudsB;
    // the sea (6.6): the long swell of A, the calm of B
    // the glow on the water (6.6, 6.10): the glitter of the sun or the moon and the streaks of the lamps; the plain view keeps
    // a bare glitter of the light where it really is, without the streaks and without the lowered moon
    const bool plainWater = m_debugView == kDebugViewPlain || !(m_lighting.style > 0.0f);
    // the sea (6.6): the long swell of A, the calm of B; and the lamps in the wet stone of B (6.10 step 4)
    frame.sea = XMFLOAT4(themeLayer == 0 ? m_lighting.seaA : m_lighting.seaB,
                         plainWater || themeLayer == 0 ? 0.0f : m_lighting.wetLamps, 0.0f, 0.0f);
    frame.water = XMFLOAT4(themeLayer == 0 ? m_lighting.glintA : m_lighting.glintB,
                           plainWater ? 0.0f : (themeLayer == 0 ? m_lighting.waterLampsA : m_lighting.waterLampsB),
                           plainWater || themeLayer == 0 ? 0.0f : m_lighting.waterMoon, m_lighting.glintSpread);
    // the grade of this theme in the last pass: the circle of the lantern, drawn with the frame of A, is graded as A
    frame.gradeMoment = XMFLOAT4(themeLayer == 0 ? 0.0f : 1.0f, 0.0f, 0.0f, 0.0f);
    return frame;
}

bool Models::WriteFrame(ID3D11DeviceContext* context, const FrameConstants& frame)
{
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(context->Map(m_frameBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        return false;
    }
    std::memcpy(mapped.pData, &frame, sizeof(frame));
    context->Unmap(m_frameBuffer.Get(), 0);
    return true;
}

bool Models::SetFrame(ID3D11DeviceContext* context, const Picture& picture, int themeLayer, float mode)
{
    return WriteFrame(context, MakeFrame(picture, themeLayer, mode));
}

// One baked mesh: the runs of its squares that `frustum` (and `sphere`, when given: x, y, z, radius) can see, one call
// each (render/Culling.h); a mesh without squares (the still water) in one call. `triangles` (the picture, not the
// shadow) counts what is drawn for the title bar, and orders the squares nearest the eye first.
void Models::DrawBatch(ID3D11DeviceContext* context, const Picture& picture, const GpuMesh& batch, int& counter,
                       const Frustum* frustum, const XMFLOAT4* sphere, int* triangles)
{
    if (batch.indexCount == 0)
    {
        return;
    }
    context->IASetInputLayout(m_batchLayout.Get());
    context->VSSetShader(m_batchVertexShader.Get(), nullptr, 0);
    ID3D11Buffer* batchBuffer = batch.vertexBuffer.Get();
    const UINT batchStride = sizeof(BatchVertex);
    const UINT batchOffset = 0;
    context->IASetVertexBuffers(0, 1, &batchBuffer, &batchStride, &batchOffset);
    context->IASetIndexBuffer(batch.indexBuffer.Get(), DXGI_FORMAT_R32_UINT, 0);
    ID3D11ShaderResourceView* artMap = m_artMap.Get(); // the occlusion map of the hand-made town (t5, s2)
    ID3D11SamplerState* artSampler = m_artSampler.Get();
    context->PSSetShaderResources(5, 1, &artMap);
    context->PSSetSamplers(2, 1, &artSampler);
    ID3D11ShaderResourceView* groundMap = m_groundMap.Get(); // the kinds of ground and their colours (t7, b6)
    ID3D11Buffer* groundBuffer = m_groundBuffer.Get();
    context->PSSetShaderResources(7, 1, &groundMap);
    context->PSSetConstantBuffers(6, 1, &groundBuffer);
    if (batch.cells.empty())
    {
        context->DrawIndexed(batch.indexCount, 0, 0);
        ++counter;
    }
    else
    {
        const float centre[3] = {sphere != nullptr ? sphere->x : 0.0f, sphere != nullptr ? sphere->y : 0.0f,
                                 sphere != nullptr ? sphere->z : 0.0f};
        const auto visible = [&](const BatchCell& cell)
        {
            return (frustum == nullptr || !BoxOutside(*frustum, cell.lo, cell.hi)) &&
                   (sphere == nullptr || BoxTouchesSphere(cell.lo, cell.hi, centre, sphere->w));
        };
        // the picture nearest first (render/Culling.h: early depth); the shadow in the buffer's order
        const float eyeAt[3] = {picture.eye.x, picture.eye.y, picture.eye.z};
        VisibleCells(batch.cells, visible, triangles != nullptr ? eyeAt : nullptr, m_cellOrder);
        const std::uint32_t drawn = DrawRuns(batch.cells, m_cellOrder,
                                             [&](std::uint32_t first, std::uint32_t count)
                                             {
                                                 context->DrawIndexed(count, first, 0);
                                                 ++counter;
                                             });
        if (triangles != nullptr)
        {
            *triangles += static_cast<int>(drawn / 3);
        }
    }
    context->IASetInputLayout(m_inputLayout.Get()); // back to the objects drawn one by one
    context->VSSetShader(m_vertexShader.Get(), nullptr, 0);
}

// The lamps of this moment: the nearest and strongest, into the constant buffer b2.
void Models::WriteLamps(ID3D11DeviceContext* context, const Picture& picture)
{
    LampBatch lamps;
    if (m_lighting.pointLights)
    {
        const float eyeAt[3] = {picture.eye.x, picture.eye.y, picture.eye.z};
        SelectLamps(m_fixedLamps, m_movingLamps, picture.layer, eyeAt,
                    picture.layer == 0 ? m_lighting.lampsA : m_lighting.lampsB, m_lighting.lantern, m_time, lamps);
    }
    LampConstants constants{};
    constants.count[0] = static_cast<float>(lamps.count);
    // the pool of a lamp reaches a part of its range (6.10 step 4); the plain view (key L) keeps the whole range
    constants.count[1] = (m_debugView == kDebugViewPlain || !(m_lighting.style > 0.0f)) ? 1.0f : m_lighting.lampPool;
    std::memcpy(constants.pos, lamps.pos, sizeof(constants.pos));
    std::memcpy(constants.tint, lamps.color, sizeof(constants.tint));
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (SUCCEEDED(context->Map(m_lampBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        std::memcpy(mapped.pData, &constants, sizeof(constants));
        context->Unmap(m_lampBuffer.Get(), 0);
    }
}

// The sky behind the town: one triangle over the screen, before anything else. The background belongs to the whole
// layer, never to the local lantern patch.
void Models::DrawSky(ID3D11DeviceContext* context)
{
    context->OMSetDepthStencilState(m_noDepthState.Get(), 0);
    context->RSSetState(m_noCullState.Get());
    context->IASetInputLayout(nullptr);
    context->VSSetShader(m_rippleVertexShader.Get(), nullptr, 0); // SV_VertexID fullscreen triangle
    context->PSSetShader(m_skyPixelShader.Get(), nullptr, 0);
    context->Draw(3, 0);
    ++m_drawCalls;
    BindScenePipeline(context);
}

// The fixed city of this layer (and of A inside the circle of the lantern), then one draw call per object: only the
// objects of this layer; the water (scene::IsWaterMaterial) waits for its own pass, the halos for theirs.
void Models::DrawOpaque(ID3D11DeviceContext* context, const Picture& picture)
{
    const int layer = picture.layer;
    DrawBatch(context, picture, m_batch[static_cast<std::size_t>(layer)], m_drawCalls, &picture.cameraFrustum, nullptr,
              &m_batchTriangles);
    if (picture.circle)
    {
        SetFrame(context, picture, 0, 2.0f);
        DrawBatch(context, picture, m_batch[0], m_drawCalls, &picture.cameraFrustum, &m_lantern,
                  &m_batchTriangles);          // only inside the circle
        SetFrame(context, picture, layer, 0.0f); // the objects drawn one by one are not clipped
    }
    m_water.clear();
    m_halos.clear();
    for (const SceneObject& object : Objects())
    {
        if ((object.layerMask & picture.layerBit) == 0)
        {
            continue; // not on the layer being drawn
        }
        if (scene::IsWaterMaterial(object.checker))
        {
            m_water.push_back(&object);
            continue;
        }
        if (scene::IsHalo(object.checker))
        {
            m_halos.push_back(&object);
            continue;
        }
        DrawObject(context, object, m_drawCalls);
    }
    DrawMaterialModels(context, picture, false, m_drawCalls); // ModelsMaterials.cpp
    DrawSkinnedModels(context, picture, false, m_drawCalls);  // ModelsSkinned.cpp
}

// The shader view of the depth texture of a picture: the two ripple pictures have theirs; the one of the screen (the
// depth of Device) is made the first time and kept while that texture lives. nullptr when it cannot be read. The halos
// (DrawHalos) and the rings of the rain (ModelsRain.cpp) read the depth through it.
ID3D11ShaderResourceView* Models::DepthViewOf(ID3D11Resource* depth)
{
    for (const LayerTarget& target : m_targets)
    {
        if (target.depth.Get() == depth && target.depthShaderView)
        {
            return target.depthShaderView.Get();
        }
    }
    if (m_screenDepth.Get() == depth && m_screenDepthView)
    {
        return m_screenDepthView.Get();
    }
    m_screenDepthView.Reset();
    m_screenDepth.Reset();
    ComPtr<ID3D11Texture2D> texture;
    if (FAILED(depth->QueryInterface(IID_PPV_ARGS(&texture))))
    {
        return nullptr;
    }
    D3D11_TEXTURE2D_DESC desc{};
    texture->GetDesc(&desc);
    if (desc.Format != DXGI_FORMAT_R32_TYPELESS || (desc.BindFlags & D3D11_BIND_SHADER_RESOURCE) == 0)
    {
        return nullptr; // a depth buffer of another kind (Device.cpp makes the one of the screen typeless and readable)
    }
    D3D11_SHADER_RESOURCE_VIEW_DESC read{};
    read.Format = DXGI_FORMAT_R32_FLOAT;
    read.ViewDimension = D3D11_SRV_DIMENSION_TEXTURE2D;
    read.Texture2D.MostDetailedMip = 0;
    read.Texture2D.MipLevels = 1;
    if (FAILED(m_device->CreateShaderResourceView(depth, &read, &m_screenDepthView)))
    {
        return nullptr;
    }
    m_screenDepth = depth;
    SetDebugName(m_screenDepthView.Get(), "Models.ScreenDepth.SRV");
    return m_screenDepthView.Get();
}

// The halos (sorted out by DrawOpaque): the glow of each lamp in the air, added over everything. A halo ends its glow at the
// first surface itself (shaders/models.hlsl HaloPS), so it reads the depth of the picture: the depth cannot be read while
// it is bound for writing, so the picture is bound without it for this pass, and no depth test is needed. Back faces only.
void Models::DrawHalos(ID3D11DeviceContext* context)
{
    if (m_halos.empty())
    {
        return;
    }
    ComPtr<ID3D11RenderTargetView> target;
    ComPtr<ID3D11DepthStencilView> depthView;
    context->OMGetRenderTargets(1, target.GetAddressOf(), depthView.GetAddressOf());
    if (!target || !depthView)
    {
        return;
    }
    ComPtr<ID3D11Resource> depthResource;
    depthView->GetResource(&depthResource);
    ID3D11ShaderResourceView* depthRead = DepthViewOf(depthResource.Get());
    if (depthRead == nullptr)
    {
        if (!m_haloDepthWarned)
        {
            m_haloDepthWarned = true;
            DL_LOG_WARN("Models", "the halos are off: the depth buffer cannot be read in a shader");
        }
        return;
    }
    ID3D11RenderTargetView* colour = target.Get();
    context->OMSetRenderTargets(1, &colour, nullptr);
    context->PSSetShaderResources(4, 1, &depthRead); // t4: the depth the water read from its copy, free again here
    context->OMSetBlendState(m_additiveBlend.Get(), nullptr, 0xffffffff);
    context->OMSetDepthStencilState(m_noDepthState.Get(), 0);
    context->RSSetState(m_backFaceState.Get());
    for (const SceneObject* object : m_halos)
    {
        DrawObject(context, *object, m_drawCalls);
    }
    ID3D11ShaderResourceView* none[1] = {}; // the depth must not stay bound for reading: it is written again
    context->PSSetShaderResources(4, 1, none);
    context->OMSetRenderTargets(1, &colour, depthView.Get());
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    context->OMSetDepthStencilState(m_depthState.Get(), 0);
    context->RSSetState(m_wireframe ? m_wireState.Get() : m_solidState.Get());
}

} // namespace dl
