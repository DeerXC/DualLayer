// ModelsScene.cpp - one picture of a moment, pass by pass (Models::DrawObjects).
#include "render/ModelsInternal.h"

#include "render/Lights.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <vector>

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
    context->IASetInputLayout(m_shaders.sceneLayout.Get());
    context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    context->VSSetShader(m_shaders.sceneVS.Get(), nullptr, 0);
    context->PSSetShader(m_shaders.scenePS.Get(), nullptr, 0);
    ID3D11Buffer* constants[3] = {m_frameBuffer.Get(), m_objectBuffer.Get(), m_lampBuffer.Get()};
    context->VSSetConstantBuffers(0, 3, constants);
    context->PSSetConstantBuffers(0, 3, constants);
    ID3D11SamplerState* compare =
        m_shadowSampler.Get(); // the shader declares the shadow sampler even when there are no shadows
    context->PSSetSamplers(0, 1, &compare);
    // the map of the sky (t20, s5: ModelsSkyMap.cpp): read by the sea, which mirrors it, and by the fog
    ID3D11ShaderResourceView* skyMap = m_skyMapView.Get();
    ID3D11SamplerState* skyMapSampler = m_skyMapSampler.Get();
    context->PSSetShaderResources(20, 1, &skyMap);
    context->PSSetSamplers(5, 1, &skyMapSampler);
    // the energy of the glowing sea (t19, s1: ModelsSeaGlow.cpp): read by the water and by the faces just over it
    ID3D11ShaderResourceView* energy = m_seaEnergyView[m_seaEnergyNow].Get();
    ID3D11SamplerState* linear = m_sampler.Get();
    context->PSSetShaderResources(19, 1, &energy);
    context->PSSetSamplers(1, 1, &linear);
    // what stands over the ground (t22, compared with s0: DrawCoverMap): where the rain does not reach
    ID3D11ShaderResourceView* cover = m_coverMap.Get();
    context->PSSetShaderResources(22, 1, &cover);
    // the map of the shore (t18): read by the sea, the far sea of the sky and the faces just over the water
    ID3D11ShaderResourceView* shore = m_shoreMap.Get();
    context->PSSetShaderResources(18, 1, &shore);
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
    // the city (an object of all four prop states that does not shine by itself) takes the stone of the light; the key
    // objects of fewer states and everything that glows keep their own colours
    const float city = (object.states == scene::kAllStates && object.glow <= 0.0f) ? 1.0f : 0.0f;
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

// One picture of `scenery`, pass by pass. Each pass is a method in the file of its subject; they share the
// state of the picture (Picture, render/ModelsInternal.h): what the camera sees and whether the shadow map is drawn.
void Models::DrawObjects(ID3D11DeviceContext* context, const XMMATRIX& view, const XMMATRIX& projection,
                         const XMFLOAT3& eye, const scene::Scenery& scenery, int grade, const LayerTarget& target)
{
    Picture picture = BeginPicture(view, projection, eye, scenery, grade);
    D3D11_TEXTURE2D_DESC size{};
    target.color->GetDesc(&size);
    picture.height = static_cast<float>(size.Height);
    WriteLamps(context, picture);
    if (LightingOf(scenery).rain > 0.0f)
    {
        DrawCoverMap(context, picture); // ModelsShadow.cpp
    }
    if (picture.wantShadow)
    {
        DrawShadowPass(context, picture); // ModelsShadow.cpp
    }
    if (!WriteFrame(context, MakeFrame(picture)))
    {
        return;
    }
    DrawSkyMap(context, target); // ModelsSkyMap.cpp
    DrawOpaque(context, picture);
    // the picture at one sample for what reads it (the water, the halos, the rings): nothing after this writes depth
    CopyForReflection(context, target); // ModelsWater.cpp
    DrawWetGround(context, scenery);    // ModelsWater.cpp
    DrawWater(context);                 // ModelsWater.cpp
    DrawHalos(context, picture);
    // ---- the rain of its light (6.11): over everything of the picture, the water and the halos too; the drops read the
    // shadow and the lamps of the frame
    DrawRain(context, LightingOf(scenery), projection); // ModelsRain.cpp
    if (picture.shadowOn)
    {
        ID3D11ShaderResourceView* none[1] =
            {}; // the map is drawn into again for the next moment: it must not stay bound
        context->PSSetShaderResources(0, 1, none);
    }
}

Models::Picture Models::BeginPicture(const XMMATRIX& view, const XMMATRIX& projection, const XMFLOAT3& eye,
                                     const scene::Scenery& scenery, int grade) const
{
    Picture picture;
    picture.view = view;
    picture.projection = projection;
    picture.eye = eye;
    picture.scenery = scenery;
    picture.grade = grade;
    picture.stateBit = scene::StateBit(scenery.state);
    picture.townBits = scene::StateBits(scenery.state, m_mended, m_sail);
    // ---- the camera axes (for the sky) and the light of this moment
    const XMMATRIX cameraAxes = XMMatrixTranspose(view);
    XMStoreFloat3(&picture.right, XMVectorScale(cameraAxes.r[0], 1.0f / XMVectorGetX(projection.r[0])));
    XMStoreFloat3(&picture.up, XMVectorScale(cameraAxes.r[1], 1.0f / XMVectorGetY(projection.r[1])));
    XMStoreFloat3(&picture.forward, cameraAxes.r[2]);
    const XMFLOAT3& forward = picture.forward;

    // ---- the shadow box of the sun or the moon: round a point a little ahead of the camera, on the texel grid of the
    // map
    const LightingSet& light = LightingOf(scenery);
    XMFLOAT3 toLight{};
    XMStoreFloat3(&toLight, XMVector3Normalize(XMVectorSet(light.toLight[0], light.toLight[1], light.toLight[2], 0.0f)));
    picture.wantShadow = m_lighting.shadows && m_shadowDsv[0] && m_shadowDsv[1] && m_shadowSrv && toLight.y > 0.05f;
    if (picture.wantShadow)
    {
        const float flat = std::sqrt(forward.x * forward.x + forward.z * forward.z);
        const float lightDir[3] = {toLight.x, toLight.y, toLight.z};
        const auto fitOf = [&](float radius)
        {
            const float ahead = radius * kShadowAhead;
            const float centre[3] = {eye.x + (flat > 1.0e-4f ? forward.x / flat : 0.0f) * ahead, eye.y - 2.0f,
                                     eye.z + (flat > 1.0e-4f ? forward.z / flat : 1.0f) * ahead};
            return FitSunShadow(lightDir, centre, radius, kShadowHalfDepth, m_shadowSize);
        };
        picture.fit = fitOf(m_lighting.shadowRadius);
        picture.fitNear = fitOf(m_lighting.shadowNear);
    }
    // what the camera sees, for the squares of the batch
    XMFLOAT4X4 cameraMatrix{};
    XMStoreFloat4x4(&cameraMatrix, view * projection);
    picture.cameraFrustum = FrustumOf(&cameraMatrix.m[0][0], false);
    return picture;
}

// The frame constants of a picture, from its set of light (render/LightingSet.h) and [lighting], subject by subject.
// WHY some colours are divided by the exposure (the rim of a cloud, the glow of the sea, the sea's own colours): the grade
// multiplies every colour by it, so what the config names as a colour of the screen has to be divided by it first.
Models::FrameConstants Models::MakeFrame(const Picture& picture) const
{
    LightingSet light = LightingOf(picture.scenery);
    if (picture.scenery.state == scene::kStateFestival)
    {
        // the island goes dark (5.1 beat 4): the town's lamps no longer lift the night, and the sky and its light sink with them
        const float left = 1.0f + (light.outDim - 1.0f) * std::max(LightsOutOf(picture.scenery), 0.0f);
        light.sun *= left;
        for (float* colour : {light.horizon, light.skyTop, light.bounce, light.seaDeep, light.seaShallow})
        {
            for (int c = 0; c < 3; ++c)
            {
                colour[c] *= left;
            }
        }
    }
    const XMFLOAT3& up = picture.up;
    FrameConstants frame{};
    XMStoreFloat4x4(&frame.viewProjection, picture.view * picture.projection);
    frame.eye = picture.eye;
    frame.time = m_time;
    XMStoreFloat3(&frame.toLight,
                  XMVector3Normalize(XMVectorSet(light.toLight[0], light.toLight[1], light.toLight[2], 0.0f)));
    // constants of the shaders that no set changes: the light of the shade whole, no tint and no weathering of the stone
    frame.ambient = 1.0f;
    frame.tint = XMFLOAT3(1.0f, 1.0f, 1.0f);
    frame.weathering = 0.0f;
    frame.lightColor =
        XMFLOAT3(light.sunColour[0] * light.sun, light.sunColour[1] * light.sun, light.sunColour[2] * light.sun);
    SetSkyFields(frame, picture, light);
    SetShadowFields(frame, picture);
    SetStyleFields(frame, picture, light); // after the sky: the rain thickens the fog that SetSkyFields wrote
    SetSeaFields(frame, picture, light);
    // the windows of the moment (6.11): the share lit and their light
    frame.windows = XMFLOAT4(light.windowColour[0] * light.windowGlow, light.windowColour[1] * light.windowGlow,
                             light.windowColour[2] * light.windowGlow, light.windows);
    // the grade of this picture in the last pass (its alpha: render/Grade.h); the wind in its plants (6.13)
    frame.gradeMoment = XMFLOAT4(static_cast<float>(picture.grade), light.windStrength, 2.0f * std::sqrt(up.x * up.x + up.y * up.y + up.z * up.z) / picture.height, m_grassQuality);
    return frame;
}

// The sky, the light it gives the shade, and the fog (6.3).
void Models::SetSkyFields(FrameConstants& frame, const Picture& picture, const LightingSet& light) const
{
    const XMFLOAT3& right = picture.right;
    const XMFLOAT3& up = picture.up;
    const XMFLOAT3& forward = picture.forward;
    frame.skyBand = XMFLOAT4(light.skyBand, light.skyCloudLight, m_lighting.dampDepth, light.fogStart);
    // the horizon of the sky's gradient
    frame.fogColor = XMFLOAT3(light.horizon[0], light.horizon[1], light.horizon[2]);
    frame.fogDensity = light.fog;
    // the shade is lit by the sky that is drawn, the colour of its zenith (DESIGN 6.2, 6.3)
    const SkyLightColours sky =
        SkyLightOf(light.skyTop, light.bounce, light.skyLight, light.skyLightHue, light.skyLightHueFlat);
    frame.skyUp = XMFLOAT3(sky.up[0], sky.up[1], sky.up[2]);
    frame.skyDown = XMFLOAT3(sky.down[0], sky.down[1], sky.down[2]);
    frame.skyFlat = XMFLOAT4(sky.flat[0], sky.flat[1], sky.flat[2], m_lighting.nightDim);
    frame.skyRight = XMFLOAT4(right.x, right.y, right.z, light.fogHeight);
    // the damp of the stone lies over the sea ([lighting] damp_from)
    frame.skyUpRay = XMFLOAT4(up.x, up.y, up.z, m_seaLevel + m_lighting.dampFrom);
    frame.skyForward = XMFLOAT4(forward.x, forward.y, forward.z, light.sunHalo);
    frame.skyZenith = XMFLOAT4(light.skyTop[0], light.skyTop[1], light.skyTop[2], light.skyCloudShade);
    // the stars and the clouds of the set
    frame.stars = light.stars;
    frame.skyClouds = light.skyClouds;
    frame.skyCover = light.skyCloudCover;
    // the rim of a cumulus over the exposure: a coral stays a coral instead of going to the grey of a light over the knee
    frame.cloudRim = XMFLOAT4(light.skyCloudRim[0] / m_lighting.exposure, light.skyCloudRim[1] / m_lighting.exposure,
                              light.skyCloudRim[2] / m_lighting.exposure, light.fogSky);
}

// The shadow map of the sun or the moon; its strength is 0 for a picture whose map was not drawn.
void Models::SetShadowFields(FrameConstants& frame, const Picture& picture) const
{
    const ShadowFit& fit = picture.fit;
    const float texel = 1.0f / static_cast<float>(m_shadowSize > 0 ? m_shadowSize : 1);
    if (picture.wantShadow)
    {
        std::memcpy(&frame.lightViewProj, fit.viewProj, sizeof(fit.viewProj));
    }
    else
    {
        XMStoreFloat4x4(&frame.lightViewProj, XMMatrixTranslation(0.0f, 0.0f, 0.0f)); // (the shader does not look at it)
    }
    const ShadowNear close = picture.wantShadow ? NearInWide(picture.fitNear, fit) : ShadowNear{};
    frame.shadowNear = XMFLOAT4(close.offset[0], close.offset[1], close.offset[2], close.scale);
    const float depthBias = picture.wantShadow ? m_lighting.shadowBias * fit.texelWorld / fit.depthRange : 0.0f;
    const float normalOffset = picture.wantShadow ? m_lighting.shadowNormal * fit.texelWorld : 0.0f;
    frame.shadow = XMFLOAT4(texel, depthBias, normalOffset, picture.shadowOn ? m_lighting.shadowStrength : 0.0f);
}

// The style of the light of this set (render/LightingSettings.h; the debug view "plain" leaves it out), the contact shadow and
// the rain's wet look.
void Models::SetStyleFields(FrameConstants& frame, const Picture& picture, const LightingSet& light) const
{
    frame.grade =
        XMFLOAT4(m_lighting.exposure, m_lighting.knee, static_cast<float>(m_debugView),
                 picture.scenery.state == scene::kStateStorm ? 1.0f : 0.0f); // the colours after the storm (StormLook)
    const StyleConstants style = MakeStyle(m_lighting, light, m_debugView == kDebugViewPlain);
    std::memcpy(&frame.grade2, style.grade2, sizeof(style.grade2));
    std::memcpy(&frame.styleLight, style.light, sizeof(style.light));
    std::memcpy(&frame.styleFar, style.hazeTint, sizeof(style.hazeTint));
    std::memcpy(&frame.styleMisc, style.misc, sizeof(style.misc));
    std::memcpy(&frame.styleMore, style.more, sizeof(style.more));
    std::memcpy(&frame.styleToon, style.toon, sizeof(style.toon));
    std::memcpy(&frame.styleArt, style.art, sizeof(style.art));
    frame.nightBlue = XMFLOAT4(style.night);
    // the contact shadow under the traveller's feet (6.7): its radius is 0 when no figure is drawn, so the shader skips it
    frame.contact = XMFLOAT4(m_contact.x, m_contact.y, m_contact.z, m_contact.w > 0.0f && !m_inPhoto ? m_lighting.contactRadius : 0.0f);
    std::memcpy(&frame.contactShape, style.contact, sizeof(style.contact));
    // the other people's: those of this state nearest to the eye. With fewer than there are places the rest stay 0, which ends the list
    std::vector<std::pair<float, const Feet*>> closest;
    for (const Feet& f : m_peopleFeet)
    {
        if ((f.states & picture.stateBit) != 0)
        {
            const float x = f.at.x - picture.eye.x;
            const float y = f.at.y - picture.eye.y;
            const float z = f.at.z - picture.eye.z;
            closest.push_back({x * x + y * y + z * z, &f});
        }
    }
    const std::size_t shown = (std::min)(closest.size(), kContactOthers);
    std::partial_sort(closest.begin(), closest.begin() + static_cast<std::ptrdiff_t>(shown), closest.end());
    for (std::size_t i = 0; i < shown; ++i)
    {
        const XMFLOAT3& at = closest[i].second->at;
        frame.contactOthers[i] = XMFLOAT4(at.x, at.y, at.z, m_lighting.contactRadius);
    }
    // the rain of the set (6.11): the stone is wet, the sky overcast and the fog thicker; a dry set and the plain view
    // are as they were
    const RainWet wet = MakeWet(m_rain, light.rain, m_debugView == kDebugViewPlain || !(m_lighting.style > 0.0f));
    frame.styleMore.z = wet.wet;
    frame.styleLight.y = m_coverMap ? 1.0f : 0.0f;
    frame.styleMore.w = wet.overcast;
    frame.fogDensity *= wet.fogScale;
    frame.styleMore.x = light.fogMost;
}

// The sea (6.6): its waves, the images of the lights on it, its own colours and its glow.
void Models::SetSeaFields(FrameConstants& frame, const Picture& picture, const LightingSet& light) const
{
    // the glitter of the sun or the moon and the streaks of the lamps; the plain view keeps a bare glitter of the light,
    // without the lamps' images and the crests of the open sea
    const bool plainWater = m_debugView == kDebugViewPlain || !(m_lighting.style > 0.0f);
    // the ripples, and the swell that moves the sea's grid (shaders/seawaves.hlsli)
    frame.sea = XMFLOAT4(light.sea, light.swell[0], light.swell[1], light.swell[2] * kRadiansPerDegree);
    frame.water = XMFLOAT4(light.glint, plainWater ? 0.0f : light.waterLamps, light.wind * kRadiansPerDegree, m_seaLevel);
    // the glow of the sea from inside, over the exposure, and where the map of the shore lies; the plain view has none, nor a
    // frame whose energy did not step (StepSeaGlow)
    const float glow = plainWater || !m_seaEnergyLive ? 0.0f : light.seaGlow / m_lighting.exposure;
    frame.seaGlow = XMFLOAT4(light.seaGlowColour[0] * glow, light.seaGlowColour[1] * glow, light.seaGlowColour[2] * glow,
                             m_shoreByte);
    frame.shoreMap = m_shorePlace;
    // the sea's own colours (light seen steeply, deep toward the horizon), over the exposure as the glow
    const float exposure = m_lighting.exposure;
    frame.seaDeep = XMFLOAT4(light.seaDeep[0] / exposure, light.seaDeep[1] / exposure, light.seaDeep[2] / exposure,
                             plainWater ? 0.0f : light.seaCrests);
    frame.seaShallow = XMFLOAT4(light.seaShallow[0] / exposure, light.seaShallow[1] / exposure, light.seaShallow[2] / exposure, light.seaFoam);
    // the fade of the glowing sea's energy (ModelsSeaGlow.cpp StepSeaGlow; the energy lies over the shore map)
    // as the lights of the island go out (5.1 beat 4) the same energy counts for more: the glow grows wider and fainter crests show, and
    // its brightest keeps the colour of the set
    const float dark = std::max(LightsOutOf(picture.scenery), 0.0f);
    frame.seaEnergy = XMFLOAT4(light.seaGlowFade, 1.0f + (light.seaGlowDark - 1.0f) * dark, m_surge, SeesThrough() ? 1.0f : 0.0f);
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

bool Models::BeforeFigure(const Picture& picture, const BatchCell& cell) const
{
    if (!SeesThrough())
    {
        return false;
    }
    // the box round the line from the eye to the figure, wider by the hole
    const float eyeAt[3] = {picture.eye.x, picture.eye.y, picture.eye.z};
    const float low[3] = {m_contact.x, m_contact.y, m_contact.z};
    const float high[3] = {m_contact.x, m_contact.y + 1.55f, m_contact.z}; // seethrough.hlsli SEE_HIGH
    const float wide = 0.6f;                                              // SEE_EDGE
    for (int a = 0; a < 3; ++a)
    {
        if (cell.hi[a] < std::min(eyeAt[a], low[a]) - wide || cell.lo[a] > std::max(eyeAt[a], high[a]) + wide)
        {
            return false;
        }
    }
    return true;
}

void Models::WriteSlim(ID3D11DeviceContext* context, const Picture& picture, const std::vector<SlimThing>& slim)
{
    m_slimNear.clear();
    if (!SeesThrough())
    {
        return;
    }
    const float eye[3] = {picture.eye.x, picture.eye.y, picture.eye.z};
    const float feet[3] = {m_contact.x, m_contact.y, m_contact.z};
    for (const SlimThing& thing : slim)
    {
        if (const float share = thing.hangs ? 0.0f : SlimBefore(thing, eye, feet); share > 0.0f)
        {
            m_slimNear.push_back({share, &thing});
            if (thing.crown >= 0) // what hangs on it goes with it
            {
                m_slimNear.push_back({share, &slim[static_cast<std::size_t>(thing.crown)]});
            }
        }
    }
    std::sort(m_slimNear.begin(), m_slimNear.end(), [](const auto& a, const auto& b) { return a.first > b.first; });
    m_slimNear.resize((std::min)(m_slimNear.size(), kSlimShown));
    if (!m_slimBuffer)
    {
        D3D11_BUFFER_DESC cb{};
        cb.ByteWidth = sizeof(SlimConstants);
        cb.Usage = D3D11_USAGE_DYNAMIC;
        cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
        cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
        if (FAILED(m_device->CreateBuffer(&cb, nullptr, &m_slimBuffer)))
        {
            m_slimNear.clear();
            return; // an unbound constant buffer reads 0: no slim thing, the round hole alone
        }
        SetDebugName(m_slimBuffer.Get(), "Models.Slim.CB");
    }
    SlimConstants constants{};
    for (std::size_t i = 0; i < m_slimNear.size(); ++i)
    {
        const SlimThing& t = *m_slimNear[i].second;
        constants.a[i] = XMFLOAT4(t.a[0], t.a[1], t.a[2], t.radius);
        constants.b[i] = XMFLOAT4(t.b[0], t.b[1], t.b[2], m_slimNear[i].first);
    }
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (SUCCEEDED(context->Map(m_slimBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        std::memcpy(mapped.pData, &constants, sizeof(constants));
        context->Unmap(m_slimBuffer.Get(), 0);
    }
    ID3D11Buffer* buffer = m_slimBuffer.Get();
    context->PSSetConstantBuffers(9, 1, &buffer);
}

bool Models::HoldsSlim(const BatchCell& cell) const
{
    return std::any_of(m_slimNear.begin(), m_slimNear.end(), [&](const auto& held)
    {
        const SlimThing& t = *held.second;
        for (int k = 0; k < 3; ++k)
        {
            if (cell.hi[k] < std::min(t.a[k], t.b[k]) - t.radius || cell.lo[k] > std::max(t.a[k], t.b[k]) + t.radius)
            {
                return false;
            }
        }
        return true;
    });
}

// One baked mesh: the runs of its squares that `frustum` can see, one call each (render/Culling.h); a mesh without
// squares in one call. `triangles` (the picture, not the shadow) counts what is drawn for the title
// bar, orders the squares nearest the eye first, and sees through what stands before the traveller (BeforeFigure).
void Models::DrawBatch(ID3D11DeviceContext* context, const Picture& picture, const GpuMesh& batch, int& counter,
                       const Frustum* frustum, int* triangles)
{
    if (batch.indexCount == 0)
    {
        return;
    }
    context->IASetInputLayout(m_shaders.batchLayout.Get());
    context->VSSetShader(m_shaders.batchVS.Get(), nullptr, 0);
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
        const auto visible = [&](const BatchCell& cell)
        {
            return scene::IsShown(cell.states, picture.townBits) &&
                   (frustum == nullptr || !BoxOutside(*frustum, cell.lo, cell.hi));
        };
        // the picture nearest first (render/Culling.h: early depth); the shadow in the buffer's order
        const float eyeAt[3] = {picture.eye.x, picture.eye.y, picture.eye.z};
        VisibleCells(batch.cells, visible, triangles != nullptr ? eyeAt : nullptr, m_cellOrder);
        const auto draw = [&](std::uint32_t first, std::uint32_t count)
        {
            context->DrawIndexed(count, first, 0);
            ++counter;
        };
        std::uint32_t drawn = 0;
        if (triangles != nullptr)
        {
            WriteSlim(context, picture, batch.slim);
            TakeNear(batch.cells, [&](const BatchCell& cell) { return BeforeFigure(picture, cell) || HoldsSlim(cell); });
            if (!m_cellNear.empty())
            {
                context->PSSetShader(m_shaders.townNearPS.Get(), nullptr, 0);
                context->OMSetBlendState(m_coverageBlend.Get(), nullptr, 0xffffffff);
                drawn += DrawRuns(batch.cells, m_cellNear, draw);
                context->PSSetShader(m_shaders.scenePS.Get(), nullptr, 0);
                context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
            }
        }
        drawn += DrawRuns(batch.cells, m_cellOrder, draw);
        if (triangles != nullptr)
        {
            *triangles += static_cast<int>(drawn / 3);
        }
    }
    context->IASetInputLayout(m_shaders.sceneLayout.Get()); // back to the objects drawn one by one
    context->VSSetShader(m_shaders.sceneVS.Get(), nullptr, 0);
}

// The lamps of this moment: the nearest and strongest, into the constant buffer b2.
void Models::WriteLamps(ID3D11DeviceContext* context, const Picture& picture)
{
    LampBatch lamps;
    if (m_lighting.pointLights)
    {
        const float eyeAt[3] = {picture.eye.x, picture.eye.y, picture.eye.z};
        const std::vector<PointLight> none;
        SelectLamps(m_fixedLamps, m_inPhoto ? none : m_movingLamps, picture.scenery.state, eyeAt, LightingOf(picture.scenery).lamps,
                    m_lighting.torch, m_time, lamps, LightsOutOf(picture.scenery), SailLightOf(picture.scenery));
    }
    LampConstants constants{};
    constants.count[0] = static_cast<float>(lamps.count);
    // the pool of a lamp reaches a part of its range (6.11); the plain view (key L) keeps the whole range
    constants.count[1] = (m_debugView == kDebugViewPlain || !(m_lighting.style > 0.0f)) ? 1.0f : m_lighting.lampPool;
    constants.count[2] = LightsOutOf(picture.scenery);
    constants.count[3] = lamps.torch ? m_lighting.torchPool : 1.0f;
    std::memcpy(constants.light, m_lighting.lampLight, sizeof(m_lighting.lampLight));
    constants.light[3] = LightingOf(picture.scenery).skySide;
    constants.sail[0] = SailLightOf(picture.scenery);
    std::memcpy(constants.sail + 1, &m_sailMiddle, sizeof(m_sailMiddle));
    std::memcpy(constants.sailAcross, &m_sailAcross, sizeof(m_sailAcross));
    std::memcpy(constants.pos, lamps.pos, sizeof(constants.pos));
    std::memcpy(constants.tint, lamps.color, sizeof(constants.tint));
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (SUCCEEDED(context->Map(m_lampBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        std::memcpy(mapped.pData, &constants, sizeof(constants));
        context->Unmap(m_lampBuffer.Get(), 0);
    }
}

// The sky behind the town, and the sea past its grid (shaders/models.hlsl PSSky): one triangle over the screen on
// the far plane, after the town, so what the town covers is not shaded, and before everything that is blended over the sky
// without writing depth (glass, a figure's brows). The far sea reads what the sea's grid reads: the scene's maps (BindScenePipeline: the map of the
// sky, the energy of the glowing sea) and the map of the shore.
void Models::DrawSky(ID3D11DeviceContext* context)
{
    const GpuScope skyTime(m_timer, context, GpuTimer::kSky);
    BindScenePipeline(context);
    // the triangle's depth is 0; a viewport of no depth puts it on the far plane. Tested by "less or equal" and not written:
    // it passes the cleared depth alone, and is turned away by the town and by the ripple's mask (ModelsRipple.cpp)
    D3D11_VIEWPORT whole{};
    UINT count = 1;
    context->RSGetViewports(&count, &whole);
    D3D11_VIEWPORT farPlane = whole;
    farPlane.MinDepth = 1.0f;
    farPlane.MaxDepth = 1.0f;
    context->RSSetViewports(1, &farPlane);
    DrawFullScreen(context, m_shaders.skyPS.Get(), m_layerDepth.Get());
    context->RSSetViewports(1, &whole);
    ++m_drawCalls;
    BindScenePipeline(context);
}

// The fixed city (the base and the props of this picture's prop state), the grass, the things, the plants, the sky behind
// them, then what wears materials of its own.
void Models::DrawOpaque(ID3D11DeviceContext* context, const Picture& picture)
{
    {
        const GpuScope townTime(m_timer, context, GpuTimer::kTown);
        DrawBatch(context, picture, m_batch, m_drawCalls, &picture.cameraFrustum, &m_batchTriangles);
        DrawBatch(context, picture, m_stateBatches[static_cast<std::size_t>(picture.scenery.state)], m_drawCalls,
                  &picture.cameraFrustum, &m_batchTriangles);
    }
    DrawGrass(context, picture); // ModelsGrass.cpp
    DrawThings(context, picture);
    {
        const GpuScope plantTime(m_timer, context, GpuTimer::kPlants);
        DrawPlants(context, picture, false, picture.cameraFrustum, m_drawCalls, &m_batchTriangles); // ModelsPlants.cpp
    }
    DrawSky(context);
    DrawMaterialModels(context, picture, false, m_drawCalls); // ModelsMaterials.cpp
    DrawSkinnedModels(context, picture, picture.cameraFrustum, false, m_drawCalls); // ModelsSkinned.cpp
}

// One draw call per object: only the objects of this state; the sea (scene::IsSea) waits for its own pass, the halos for
// theirs.
void Models::DrawThings(ID3D11DeviceContext* context, const Picture& picture)
{
    const GpuScope thingTime(m_timer, context, GpuTimer::kThings);
    m_sea = nullptr;
    m_halos.clear();
    for (const SceneObject& object : Objects())
    {
        if ((object.states & picture.stateBit) == 0)
        {
            continue; // not in the prop state being drawn
        }
        if (scene::IsSea(object.checker))
        {
            m_sea = &object; // one for each state (scene/TownEffects.h AddSea)
            continue;
        }
        if (scene::IsHalo(object.checker))
        {
            m_halos.push_back(&object);
            continue;
        }
        if (ObjectOutside(picture.cameraFrustum, object))
        {
            continue;
        }
        DrawObject(context, object, m_drawCalls);
    }
}

// The halos (sorted out by DrawThings): the glow of each lamp in the air, added over everything. A halo ends its glow at the
// first surface itself (shaders/atmosphere.hlsli HaloPS), so it reads the depth of the picture at one sample (the copy of
// CopyForReflection) and needs no depth test. Back faces only.
void Models::DrawHalos(ID3D11DeviceContext* context, const Picture& picture)
{
    ID3D11ShaderResourceView* depthRead = m_reflect.depthView.Get();
    if (m_halos.empty() || depthRead == nullptr)
    {
        return; // (no copy: CopyForReflection has said why)
    }
    const GpuScope haloTime(m_timer, context, GpuTimer::kHalos);
    context->PSSetShaderResources(4, 1, &depthRead); // t4: where the water read it too
    context->OMSetBlendState(m_haloBlend.Get(), nullptr, 0xffffffff);
    context->OMSetDepthStencilState(m_noDepthState.Get(), 0);
    context->RSSetState(m_backFaceState.Get());
    const float strength = LightingOf(picture.scenery).halo;
    const float lightsOut = LightsOutOf(picture.scenery);
    for (const SceneObject* object : m_halos)
    {
        SceneObject halo = *object;
        halo.glow = HaloGlow(*object, strength, lightsOut, SailLightOf(picture.scenery));
        if (halo.glow > 0.0f)
        {
            DrawObject(context, halo, m_drawCalls);
        }
    }
    ID3D11ShaderResourceView* none[1] = {}; // the copy must not stay bound: the next picture writes it again
    context->PSSetShaderResources(4, 1, none);
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    context->OMSetDepthStencilState(m_depthState.Get(), 0);
    context->RSSetState(m_wireframe ? m_wireState.Get() : m_solidState.Get());
}

} // namespace dl
