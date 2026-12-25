// ModelsPost.cpp - the last passes of the picture (docs/DESIGN.md 6.2, shaders/post.hlsl): the scene is drawn into a
// float picture before the grade; the bloom is found in it, and the grade puts both on the screen.
// Why:     a lamp or the low sun is several times brighter than a pale wall, but once graded into eight bits
//          both are near 1. Kept in a float picture until the end, what glows can be told from what is only pale (the
//          bloom starts from it), and everything drawn over the picture (halos, reflections, rain) is graded once with
//          the rest. Cost: the picture is twice the size of an eight-bit one, the levels of the bloom a third of an
//          eight-bit screen together, and the passes (docs/ARCHITECTURE.md, the last pass; tools/perf.ps1 "post").
// Focus:   in a close view the town behind is blurred first (DrawFocus, render/DepthOfField.h): two textures of half the size.
// Levels:  R11G11B10_FLOAT: the glow needs no alpha and no sign, so 32 bits a texel instead of the picture's 64.
#include "render/ModelsInternal.h"

#include "render/Grade.h"

#include <algorithm>
#include <cstddef>
#include <cstring>
#include <utility>

using Microsoft::WRL::ComPtr;
using namespace DirectX;

namespace dl
{

bool Models::CreatePostResources()
{
    D3D11_BUFFER_DESC cb{};
    cb.Usage = D3D11_USAGE_DYNAMIC;
    cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
    cb.ByteWidth = sizeof(GradeConstants);
    const HRESULT hr = m_device->CreateBuffer(&cb, nullptr, &m_gradeBuffer);
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "creating the constant buffer of the grade failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(m_gradeBuffer.Get(), "Models.Post.Grade.CB");
    cb.ByteWidth = sizeof(BloomConstants);
    const HRESULT bloomHr = m_device->CreateBuffer(&cb, nullptr, &m_bloomBuffer);
    if (FAILED(bloomHr))
    {
        DL_LOG_ERROR("Models", "creating the constant buffer of the bloom failed (0x%08X)",
                     static_cast<unsigned>(bloomHr));
        return false;
    }
    SetDebugName(m_bloomBuffer.Get(), "Models.Post.Bloom.CB");
    cb.ByteWidth = sizeof(FocusConstants);
    const HRESULT focusHr = m_device->CreateBuffer(&cb, nullptr, &m_focusBuffer);
    if (FAILED(focusHr))
    {
        DL_LOG_ERROR("Models", "creating the constant buffer of the depth of field failed (0x%08X)", static_cast<unsigned>(focusHr));
        return false;
    }
    SetDebugName(m_focusBuffer.Get(), "Models.Post.Focus.CB");
    // the exposure of the resolve (ResolveColour): written with UpdateSubresource, a constant buffer of the default usage
    D3D11_BUFFER_DESC resolve{};
    resolve.Usage = D3D11_USAGE_DEFAULT;
    resolve.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    resolve.ByteWidth = sizeof(XMFLOAT4);
    const HRESULT resolveHr = m_device->CreateBuffer(&resolve, nullptr, &m_resolveBuffer);
    if (FAILED(resolveHr))
    {
        DL_LOG_ERROR("Models", "creating the constant buffer of the resolve failed (0x%08X)",
                     static_cast<unsigned>(resolveHr));
        return false;
    }
    SetDebugName(m_resolveBuffer.Get(), "Models.Post.Resolve.CB");
    return true;
}

bool Models::EnsurePicture(UINT width, UINT height)
{
    if (width == 0 || height == 0)
    {
        return false;
    }
    if (width == m_pictureWidth && height == m_pictureHeight && m_picture.renderView)
    {
        return true;
    }
    LayerTarget fresh;
    const HRESULT hr = MakePicture(width, height, fresh);
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the picture before the grade (%u x %u) could not be made (0x%08X)", width, height,
                     static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(fresh.color.Get(), "Models.Post.Picture");
    SetDebugName(fresh.renderView.Get(), "Models.Post.Picture.RTV");
    SetDebugName(fresh.shaderView.Get(), "Models.Post.Picture.SRV");
    SetDebugName(fresh.depth.Get(), "Models.Post.Picture.Depth");
    SetDebugName(fresh.depthView.Get(), "Models.Post.Picture.DSV");
    m_picture = std::move(fresh);
    m_pictureWidth = width;
    m_pictureHeight = height;
    DL_LOG_INFO("Models", "picture before the grade: %u x %u, half floats, %u samples", width, height, m_samples);
    return true;
}

bool Models::EnsureBloomLevels(UINT width, UINT height)
{
    if (width < 64 || height < 64)
    {
        return false; // the smallest level would be under two texels
    }
    if (width == m_bloomForWidth && height == m_bloomForHeight && m_bloomLevels[0].renderView)
    {
        return true;
    }
    std::array<BloomLevel, kBloomLevels> fresh;
    UINT w = width;
    UINT h = height;
    for (std::size_t i = 0; i < fresh.size(); ++i)
    {
        w = (w + 1) / 2;
        h = (h + 1) / 2;
        BloomLevel& level = fresh[i];
        level.width = w;
        level.height = h;
        const HRESULT hr =
            CreateColorTarget(w, h, DXGI_FORMAT_R11G11B10_FLOAT, level.color, level.renderView, level.shaderView);
        if (FAILED(hr))
        {
            DL_LOG_ERROR("Models", "the levels of the bloom (%u x %u) could not be made (0x%08X): no bloom", width,
                         height, static_cast<unsigned>(hr));
            return false;
        }
        SetDebugName(level.color.Get(), "Models.Post.Bloom.Level");
    }
    m_bloomLevels = std::move(fresh);
    m_bloomForWidth = width;
    m_bloomForHeight = height;
    DL_LOG_INFO("Models", "bloom: %d levels from %u x %u", kBloomLevels, m_bloomLevels[0].width,
                m_bloomLevels[0].height);
    return true;
}

void Models::DrawFocus(ID3D11DeviceContext* context, const XMMATRIX& projection)
{
    // WHY not during a switch: the depth at one sample (CopyForReflection) is then that of the last picture drawn, and the screen shows two
    if (!m_focusOn || !(m_focus.share > 0.0f) || !(m_focusSettings.blur > 0.0f) || m_debugView == kDebugViewPlain || Switching() ||
        !m_reflect.depthView || !m_shaders.focusTakePS || !m_shaders.focusBlurPS || !m_shaders.focusLayPS)
    {
        return;
    }
    const UINT width = std::max(m_pictureWidth / 2, 1u);
    const UINT height = std::max(m_pictureHeight / 2, 1u);
    for (BloomLevel& half : m_focusHalves)
    {
        if (half.width == width && half.height == height)
        {
            continue;
        }
        BloomLevel fresh;
        const HRESULT hr = CreateColorTarget(width, height, kPictureFormat, fresh.color, fresh.renderView, fresh.shaderView);
        if (FAILED(hr))
        {
            DL_LOG_ERROR("Models", "a picture of the depth of field (%u x %u) could not be made (0x%08X): it is off", width, height,
                         static_cast<unsigned>(hr));
            m_focusOn = false;
            return;
        }
        SetDebugName(fresh.color.Get(), "Models.Post.Focus.Half");
        fresh.width = width;
        fresh.height = height;
        half = std::move(fresh);
    }
    const GpuScope postTime(m_timer, context, GpuTimer::kPost);
    XMFLOAT4X4 p;
    XMStoreFloat4x4(&p, projection);
    const FocusConstants constants = MakeFocus(m_focusSettings, m_focus, p._33, p._43, static_cast<float>(m_pictureWidth),
                                               static_cast<float>(m_pictureHeight));
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(context->Map(m_focusBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        return;
    }
    std::memcpy(mapped.pData, &constants, sizeof(constants));
    context->Unmap(m_focusBuffer.Get(), 0);
    ID3D11Buffer* buffer = m_focusBuffer.Get();
    context->PSSetConstantBuffers(10, 1, &buffer);
    ID3D11SamplerState* sampler = m_sampler.Get();
    context->PSSetSamplers(0, 1, &sampler);
    ID3D11ShaderResourceView* none[2] = {};
    // `from` at t0 (the picture) or t1 (a half), drawn into `into`
    const auto pass = [&](ID3D11PixelShader* shader, ID3D11ShaderResourceView* sharp, ID3D11ShaderResourceView* half,
                          ID3D11RenderTargetView* into, UINT w, UINT h)
    {
        context->PSSetShaderResources(0, 2, none); // a texture cannot be read and drawn into at once
        context->OMSetRenderTargets(1, &into, nullptr);
        const CD3D11_VIEWPORT viewport(0.0f, 0.0f, static_cast<float>(w), static_cast<float>(h));
        context->RSSetViewports(1, &viewport);
        ID3D11ShaderResourceView* sources[2] = {sharp, half};
        context->PSSetShaderResources(0, 2, sources);
        DrawFullScreen(context, shader);
    };
    // the picture was the target until now: unbound before it is read, and so is its depth (t4 is a copy of it)
    context->OMSetRenderTargets(0, nullptr, nullptr);
    ID3D11ShaderResourceView* depth = m_reflect.depthView.Get();
    context->PSSetShaderResources(4, 1, &depth);
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    pass(m_shaders.focusTakePS.Get(), m_picture.shaderView.Get(), nullptr, m_focusHalves[0].renderView.Get(), width, height);
    pass(m_shaders.focusBlurPS.Get(), nullptr, m_focusHalves[0].shaderView.Get(), m_focusHalves[1].renderView.Get(), width, height);
    context->OMSetBlendState(m_waterBlend.Get(), nullptr, 0xffffffff); // over the picture by the alpha; the picture keeps its own
    ID3D11RenderTargetView* sharp = m_samples == 1 ? m_picture.renderView.Get() : m_picture.resolvedView.Get();
    pass(m_shaders.focusLayPS.Get(), nullptr, m_focusHalves[1].shaderView.Get(), sharp, m_pictureWidth, m_pictureHeight);
    context->PSSetShaderResources(0, 2, none);
    context->PSSetShaderResources(4, 1, none);
}

bool Models::DrawBloom(ID3D11DeviceContext* context)
{
    const GpuScope postTime(m_timer, context, GpuTimer::kPost);
    // the numbers are written even when the bloom is off: the grade reads its strength (0) from them
    const BloomConstants constants =
        MakeBloom(m_bloom, m_debugView == kDebugViewPlain, m_lighting.exposure, LightingOf(OnScreen()), LightingOf(Target()));
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(context->Map(m_bloomBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        return false;
    }
    std::memcpy(mapped.pData, &constants, sizeof(constants));
    context->Unmap(m_bloomBuffer.Get(), 0);
    if (!(constants.add[0] > 0.0f) || !m_shaders.bloomPrefilterPS || !m_shaders.bloomDownPS || !m_shaders.bloomUpPS ||
        !EnsureBloomLevels(m_pictureWidth, m_pictureHeight))
    {
        return false;
    }

    ID3D11Buffer* constantBuffers[1] = {m_bloomBuffer.Get()};
    context->PSSetConstantBuffers(1, 1, constantBuffers);
    ID3D11SamplerState* sampler = m_sampler.Get();
    context->PSSetSamplers(0, 1, &sampler);
    ID3D11ShaderResourceView* none[2] = {};
    // one pass: read `source` (t0 the picture, or t1 a level) into `target`, the size of `target`
    const auto pass = [&](ID3D11PixelShader* shader, ID3D11ShaderResourceView* picture,
                          ID3D11ShaderResourceView* level, const BloomLevel& target)
    {
        context->PSSetShaderResources(0, 2, none); // a texture cannot be read and drawn into at once
        ID3D11RenderTargetView* view = target.renderView.Get();
        context->OMSetRenderTargets(1, &view, nullptr);
        D3D11_VIEWPORT viewport{};
        viewport.Width = static_cast<float>(target.width);
        viewport.Height = static_cast<float>(target.height);
        viewport.MaxDepth = 1.0f;
        context->RSSetViewports(1, &viewport);
        ID3D11ShaderResourceView* sources[2] = {picture, level};
        context->PSSetShaderResources(0, 2, sources);
        DrawFullScreen(context, shader);
    };
    // down: what glows into half the picture, then each level into the next, written whole (no blending)
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    pass(m_shaders.bloomPrefilterPS.Get(), m_picture.shaderView.Get(), nullptr, m_bloomLevels[0]);
    for (std::size_t i = 1; i < m_bloomLevels.size(); ++i)
    {
        pass(m_shaders.bloomDownPS.Get(), nullptr, m_bloomLevels[i - 1].shaderView.Get(), m_bloomLevels[i]);
    }
    // up: each level, blurred, added to the one above (times the radius, in the shader): the half level ends with
    // all of them, the small ones the widest
    context->OMSetBlendState(m_additiveBlend.Get(), nullptr, 0xffffffff);
    for (std::size_t i = m_bloomLevels.size() - 1; i > 0; --i)
    {
        pass(m_shaders.bloomUpPS.Get(), nullptr, m_bloomLevels[i].shaderView.Get(), m_bloomLevels[i - 1]);
    }
    context->PSSetShaderResources(0, 2, none);
    return true;
}

void Models::DrawGrade(ID3D11DeviceContext* context, ID3D11RenderTargetView* screen, const D3D11_VIEWPORT& viewport,
                       bool bloom)
{
    const GpuScope postTime(m_timer, context, GpuTimer::kPost);
    GradeConstants grade = MakeGrade(m_lighting, LightingOf(OnScreen()), LightingOf(Target()), m_debugView == kDebugViewPlain);
    grade.screen[1] = m_pictureScale < 1.0f ? 1.0f : 0.0f;
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(context->Map(m_gradeBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        return;
    }
    std::memcpy(mapped.pData, &grade, sizeof(grade));
    context->Unmap(m_gradeBuffer.Get(), 0);

    // the picture is read, so it must not stay bound as the target; the screen has no depth test here
    context->OMSetRenderTargets(1, &screen, nullptr);
    context->RSSetViewports(1, &viewport);
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    ID3D11Buffer* constants[2] = {m_gradeBuffer.Get(), m_bloomBuffer.Get()};
    context->PSSetConstantBuffers(0, 2, constants);
    ID3D11SamplerState* sampler = m_sampler.Get();
    context->PSSetSamplers(0, 1, &sampler);
    // without the bloom this frame (off, the plain view, no levels) its level is left unbound: it reads as 0
    ID3D11ShaderResourceView* sources[2] = {m_picture.shaderView.Get(),
                                            bloom ? m_bloomLevels[0].shaderView.Get() : nullptr};
    context->PSSetShaderResources(0, 2, sources);
    DrawFullScreen(context, m_shaders.gradePS.Get());
    // the picture and the level are drawn into again next frame: they must not stay bound for reading
    ID3D11ShaderResourceView* none[2] = {};
    context->PSSetShaderResources(0, 2, none);
}

} // namespace dl
