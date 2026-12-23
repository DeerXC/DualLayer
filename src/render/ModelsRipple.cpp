// ModelsRipple.cpp - the switch: two off-screen pictures and the circle between them (render/LayerRipple.h).
#include "render/ModelsInternal.h"

#include "render/Projection.h"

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

bool Models::CreateRippleResources()
{
    HRESULT hr = S_OK; // (its shaders come from BuildShaders)
    if (SUCCEEDED(hr))
    {
        D3D11_BUFFER_DESC cb{};
        cb.Usage = D3D11_USAGE_DYNAMIC;
        cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
        cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
        cb.ByteWidth = sizeof(RippleConstants);
        hr = m_device->CreateBuffer(&cb, nullptr, &m_rippleBuffer);
    }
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

bool Models::DrawRipple(ID3D11DeviceContext* context, const XMMATRIX& view, const XMMATRIX& projection,
                        const XMFLOAT3& eye)
{
    // ---- what is on the screen now: the ripple draws somewhere else first and must come back to it
    ComPtr<ID3D11RenderTargetView> screenView;
    ComPtr<ID3D11DepthStencilView> screenDepth;
    context->OMGetRenderTargets(1, screenView.GetAddressOf(), screenDepth.GetAddressOf());
    if (!screenView)
    {
        return false;
    }
    ComPtr<ID3D11Resource> screenResource;
    screenView->GetResource(&screenResource);
    ComPtr<ID3D11Texture2D> screenTexture;
    if (FAILED(screenResource.As(&screenTexture)))
    {
        return false;
    }
    D3D11_TEXTURE2D_DESC screenDesc{};
    screenTexture->GetDesc(&screenDesc);
    D3D11_VIEWPORT viewport{};
    UINT viewportCount = 1;
    context->RSGetViewports(&viewportCount, &viewport);
    if (viewportCount == 0 || !(viewport.Height > 0.0f) || !EnsureLayerTargets(screenDesc.Width, screenDesc.Height))
    {
        return false; // nothing has been changed yet
    }

    // ---- the circle of this frame, for the masks of pass 1 and 2 and for pass 3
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
    // what pass 3 reads of a picture past the circle's edge: its soft edge (ripple.hlsl, a fifth of the ring), the bend
    // at the ring (at most `distortion`, in screen heights) and two texels of the linear sampler
    ripple.mask[1] = m_rippleWidth * 0.2f + m_rippleDistortion + 2.0f / viewport.Height;
    const auto writeRipple = [&](float keep) {
        ripple.mask[0] = keep;
        D3D11_MAPPED_SUBRESOURCE mapped{};
        if (FAILED(context->Map(m_rippleBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
        {
            return false;
        }
        std::memcpy(mapped.pData, &ripple, sizeof(ripple));
        context->Unmap(m_rippleBuffer.Get(), 0);
        return true;
    };

    // ---- pass 1 and 2: each scenery into its own picture ([0] the one on the screen, outside the circle, [1] the one
    // behind the ripple, inside it). WHY the mask: a
    // switch drew the whole town twice, every pixel of the screen in both moments, and the frames of the second it
    // lasts cost twice the GPU time of the others (the drop that was seen). The mask puts the near plane in the depth
    // where a picture is not seen, so the depth test turns those pixels away before they are shaded: the pixels of a
    // switch cost about one picture again. The shadow maps and the vertices are still drawn for both moments.
    const scene::Scenery sceneries[2] = {OnScreen(), Target()};
    for (int i = 0; i < 2; ++i)
    {
        const LayerTarget& target = m_targets[static_cast<std::size_t>(i)];
        const float* horizon = LightingOf(sceneries[i]).horizon;
        // linear, before the grade; alpha the grade it takes (post.hlsl)
        const float clear[4] = {horizon[0], horizon[1], horizon[2], static_cast<float>(i)};
        context->ClearRenderTargetView(target.renderView.Get(), clear);
        context->ClearDepthStencilView(target.depthView.Get(), D3D11_CLEAR_DEPTH, 1.0f, 0);
        context->RSSetViewports(1, &viewport);
        if (m_rippleMaskShader && writeRipple(i == 0 ? 1.0f : -1.0f))
        {
            context->OMSetRenderTargets(0, nullptr, target.depthView.Get()); // depth only: the mask has no colour
            ID3D11Buffer* maskConstants[1] = {m_rippleBuffer.Get()};
            context->PSSetConstantBuffers(0, 1, maskConstants);
            DrawFullScreen(context, m_rippleMaskShader.Get(), m_depthState.Get()); // LESS, written: 0 over the cleared 1
        }
        ID3D11RenderTargetView* renderView = target.renderView.Get();
        context->OMSetRenderTargets(1, &renderView, target.depthView.Get());
        BindScenePipeline(context);
        DrawObjects(context, view, projection, eye, sceneries[i], i, target);
        ResolveColour(context, target, target.resolvedView.Get()); // pass 3 reads it at one sample
    }

    // ---- pass 3: back to the picture of the frame (Draw grades it), one triangle that covers it, the circle decides
    // which picture each pixel takes
    ID3D11RenderTargetView* screen = screenView.Get();
    context->OMSetRenderTargets(1, &screen, screenDepth.Get());
    context->RSSetViewports(1, &viewport);
    if (!writeRipple(0.0f))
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
    DrawFullScreen(context, m_ripplePixelShader.Get());

    // the pictures must not stay bound: next frame they are drawn into again
    ID3D11ShaderResourceView* none[2] = {};
    context->PSSetShaderResources(0, 2, none);
    if (!m_rippleDrawn) // once a run: tools/check.ps1 reads it as the proof that a composite reached the screen
    {
        m_rippleDrawn = true;
        DL_LOG_INFO("Models", "ripple drawn: the first composite of the run (%u x %u)", screenDesc.Width,
                    screenDesc.Height);
    }
    return true;
}

} // namespace dl
