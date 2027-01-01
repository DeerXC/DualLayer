// ModelsRipple.cpp - the switch: two off-screen pictures and the circle between them (render/LayerRipple.h).
#include "render/ModelsInternal.h"
#include "render/ViewfinderPass.h"

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstring>
#include <utility>

using namespace DirectX;

namespace dl
{

bool Models::CreateRippleResources()
{
    D3D11_BUFFER_DESC cb{};
    cb.Usage = D3D11_USAGE_DYNAMIC;
    cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
    cb.ByteWidth = sizeof(RippleConstants);
    const HRESULT hr = m_device->CreateBuffer(&cb, nullptr, &m_rippleBuffer); // (its shaders come from BuildShaders)
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "creating the constant buffer of the ripple failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(m_rippleBuffer.Get(), "Models.Ripple.CB");
    return true;
}

// The two pictures are made with the frame's own picture (Models::Draw), and again when the window size changes. The new ones
// are made first and put in place only when all of them worked, so a failure keeps the old ones.
bool Models::EnsureLayerTargets(UINT width, UINT height)
{
    if (width == 0 || height == 0)
    {
        return false;
    }
    if (width == m_targetWidth && height == m_targetHeight && m_targets[0].renderView && m_targets[1].renderView)
    {
        return true;
    }
    static const char* const kNames[2][5] = {
        {"Models.Ripple.OnScreen.Color", "Models.Ripple.OnScreen.RTV", "Models.Ripple.OnScreen.SRV",
         "Models.Ripple.OnScreen.Depth", "Models.Ripple.OnScreen.DSV"},
        {"Models.Ripple.Target.Color", "Models.Ripple.Target.RTV", "Models.Ripple.Target.SRV",
         "Models.Ripple.Target.Depth", "Models.Ripple.Target.DSV"},
    };
    std::array<LayerTarget, 2> fresh;
    for (std::size_t i = 0; i < fresh.size(); ++i)
    {
        LayerTarget& target = fresh[i];
        // made as the frame's picture (its samples, its depth); the last pass grades the two put together
        const HRESULT hr = MakePicture(width, height, target);
        if (FAILED(hr))
        {
            DL_LOG_ERROR("Models", "the ripple pictures (%u x %u) could not be made (0x%08X)", width, height,
                         static_cast<unsigned>(hr));
            return false;
        }
        SetDebugName(target.color.Get(), kNames[i][0]);
        SetDebugName(target.renderView.Get(), kNames[i][1]);
        SetDebugName(target.shaderView.Get(), kNames[i][2]);
        SetDebugName(target.depth.Get(), kNames[i][3]);
        SetDebugName(target.depthView.Get(), kNames[i][4]);
    }
    m_targets = std::move(fresh);
    m_targetWidth = width;
    m_targetHeight = height;
    DL_LOG_INFO("Models", "ripple pictures: 2 x %u x %u", width, height);
    return true;
}

// The circle of this frame, for the masks of the two pictures and for the composite; its `mask[0]` is WriteRipple's.
RippleConstants Models::RippleOfFrame(const D3D11_VIEWPORT& viewport) const
{
    const float aspect = viewport.Width / viewport.Height;
    RippleConstants ripple{};
    ripple.center = m_rippleCenter;
    ripple.radius = m_ripple.Opened() * (FarthestCornerDistance(m_rippleCenter.x, m_rippleCenter.y, aspect) +
                                         kRippleOvershoot * m_rippleWidth);
    ripple.ringWidth = m_rippleWidth;
    ripple.aspect = aspect;
    ripple.distortion = m_rippleDistortion;
    const float* glow = LightingOf(Target()).sunColour;
    ripple.glowColor = XMFLOAT3(glow[0] * kRippleGlow, glow[1] * kRippleGlow, glow[2] * kRippleGlow);
    // what the composite reads of a picture past the circle's edge: its soft edge (ripple.hlsl, a fifth of the ring), the
    // bend at the ring (at most `distortion`, in screen heights) and two texels of the linear sampler
    ripple.mask[1] = m_rippleWidth * 0.2f + m_rippleDistortion + 2.0f / viewport.Height;
    if (m_ripple.Opens() == LayerRipple::Shape::Print)
    {
        const PrintSquare square = PrintAt(m_ripple.Opened(), kPrintStands * m_ripple.Stands(), aspect);
        const float shows = m_ripple.Shows();
        ripple.center = XMFLOAT2(0.5f, 0.5f);
        ripple.radius = shows > 0.0f ? square.half : 0.0f;
        ripple.ringWidth = square.edge;
        ripple.distortion = square.foot; // nothing is bent at a print: the slot has the paper below it
        ripple.mask[1] = shows > 0.0f && shows < 1.0f ? 10.0f : 2.0f / viewport.Height; // seen through, both are drawn whole
        ripple.print = 1.0f + shows;
        ripple.light = m_ripple.PrintLight();
    }
    return ripple;
}

bool Models::WriteRipple(ID3D11DeviceContext* context, RippleConstants ripple, float keep)
{
    ripple.mask[0] = keep;
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(context->Map(m_rippleBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        return false;
    }
    std::memcpy(mapped.pData, &ripple, sizeof(ripple));
    context->Unmap(m_rippleBuffer.Get(), 0);
    return true;
}

// WHY the mask: without it a switch draws the whole town twice, every pixel of the screen in both sceneries, and the frames
// of the second it lasts cost twice the GPU time of the others. The mask puts the near plane in the depth where a picture is
// not seen, so the depth test turns those pixels away before they are shaded: the pixels of a switch cost about one picture
// again. The vertices are still drawn for both, the shadow maps by turns (ShadowMapFor).
void Models::DrawMaskedPicture(ID3D11DeviceContext* context, const XMMATRIX& view, const XMMATRIX& projection, const XMFLOAT3& eye,
                               int side, const D3D11_VIEWPORT& viewport, const RippleConstants& ripple)
{
    const scene::Scenery scenery = side == 0 ? OnScreen() : Target();
    const LayerTarget& target = m_targets[static_cast<std::size_t>(side)];
    const float* horizon = LightingOf(scenery).horizon;
    // linear, before the grade; alpha the grade it takes (post.hlsl)
    const float clear[4] = {horizon[0], horizon[1], horizon[2], static_cast<float>(side)};
    context->ClearRenderTargetView(target.renderView.Get(), clear);
    context->ClearDepthStencilView(target.depthView.Get(), D3D11_CLEAR_DEPTH, 1.0f, 0);
    context->RSSetViewports(1, &viewport);
    if (m_shaders.rippleMaskPS && WriteRipple(context, ripple, side == 0 ? 1.0f : -1.0f))
    {
        context->OMSetRenderTargets(0, nullptr, target.depthView.Get()); // depth only: the mask has no colour
        ID3D11Buffer* maskConstants[1] = {m_rippleBuffer.Get()};
        context->PSSetConstantBuffers(0, 1, maskConstants);
        DrawFullScreen(context, m_shaders.rippleMaskPS.Get(), m_depthState.Get()); // LESS, written: 0 over the cleared 1
    }
    ID3D11RenderTargetView* renderView = target.renderView.Get();
    context->OMSetRenderTargets(1, &renderView, target.depthView.Get());
    BindScenePipeline(context);
    DrawObjects(context, view, projection, eye, scenery, side, target);
    ResolveColour(context, target, target.resolvedView.Get()); // the composite reads it at one sample
}

// One triangle over the picture of the frame (Draw grades it): the circle decides which of the two pictures each pixel takes.
bool Models::CompositeRipple(ID3D11DeviceContext* context, const D3D11_VIEWPORT& viewport, const RippleConstants& ripple)
{
    ID3D11RenderTargetView* frame = m_picture.renderView.Get();
    context->OMSetRenderTargets(1, &frame, m_picture.depthView.Get());
    context->RSSetViewports(1, &viewport);
    if (!WriteRipple(context, ripple, 0.0f))
    {
        return false; // the frame's picture is bound again and still only cleared: Draw shows the target instead
    }
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    ID3D11Buffer* constants[1] = {m_rippleBuffer.Get()};
    context->PSSetConstantBuffers(0, 1, constants);
    ID3D11ShaderResourceView* pictures[2] = {m_targets[0].shaderView.Get(), m_targets[1].shaderView.Get()};
    context->PSSetShaderResources(0, 2, pictures);
    ID3D11SamplerState* sampler = m_sampler.Get();
    context->PSSetSamplers(0, 1, &sampler);
    DrawFullScreen(context, m_shaders.ripplePS.Get());

    // the pictures must not stay bound: next frame they are drawn into again
    ID3D11ShaderResourceView* none[2] = {};
    context->PSSetShaderResources(0, 2, none);
    return true;
}

bool Models::DrawRipple(ID3D11DeviceContext* context, const XMMATRIX& view, const XMMATRIX& projection, const XMFLOAT3& eye,
                        const D3D11_VIEWPORT& viewport)
{
    if (!EnsureLayerTargets(m_pictureWidth, m_pictureHeight))
    {
        return false; // nothing has been changed yet
    }
    const RippleConstants ripple = RippleOfFrame(viewport);
    for (int side = 1; side >= 0; --side) // the one that opens first: the drops that hang before the other show it (ModelsRain.cpp)
    {
        DrawMaskedPicture(context, view, projection, eye, side, viewport, ripple);
    }
    if (!CompositeRipple(context, viewport, ripple))
    {
        return false;
    }
    if (!m_rippleDrawn) // once a run: tools/check.py reads it as the proof that a composite reached the screen
    {
        m_rippleDrawn = true;
        DL_LOG_INFO("Models", "ripple drawn: the first composite of the run (%u x %u)", m_pictureWidth, m_pictureHeight);
    }
    return true;
}

} // namespace dl
