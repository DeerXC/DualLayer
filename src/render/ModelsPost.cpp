// ModelsPost.cpp - the last passes of the picture (docs/DESIGN.md 6.10, shaders/post.hlsl): the scene is drawn into a
// float picture before the grade; the bloom is found in it, and the grade puts both on the screen.
// Why:     a lamp, the lantern or the low sun is several times brighter than a pale wall, but once graded into eight bits
//          both are near 1. Kept in a float picture until the end, what glows can be told from what is only pale (the
//          bloom starts from it), and everything drawn over the picture (halos, reflections, rain) is graded once with
//          the rest. Cost: the picture is twice the size of an eight-bit one, the levels of the bloom a third of an
//          eight-bit screen together, and the passes (docs/ARCHITECTURE.md, the last pass; tools/perf.ps1 "post").
// Levels:  R11G11B10_FLOAT: the glow needs no alpha and no sign, so 32 bits a texel instead of the picture's 64.
#include "render/ModelsInternal.h"

#include "render/Grade.h"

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
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = width;
    desc.Height = height;
    desc.MipLevels = 1;
    desc.ArraySize = 1;
    desc.Format = kPictureFormat;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_DEFAULT;
    desc.BindFlags = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE;
    HRESULT hr = m_device->CreateTexture2D(&desc, nullptr, &fresh.color);
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateRenderTargetView(fresh.color.Get(), nullptr, &fresh.renderView);
    }
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(fresh.color.Get(), nullptr, &fresh.shaderView);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the picture before the grade (%u x %u) could not be made (0x%08X)", width, height,
                     static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(fresh.color.Get(), "Models.Post.Picture");
    SetDebugName(fresh.renderView.Get(), "Models.Post.Picture.RTV");
    SetDebugName(fresh.shaderView.Get(), "Models.Post.Picture.SRV");
    m_picture = std::move(fresh);
    m_pictureWidth = width;
    m_pictureHeight = height;
    DL_LOG_INFO("Models", "picture before the grade: %u x %u, half floats", width, height);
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
        D3D11_TEXTURE2D_DESC desc{};
        desc.Width = w;
        desc.Height = h;
        desc.MipLevels = 1;
        desc.ArraySize = 1;
        desc.Format = DXGI_FORMAT_R11G11B10_FLOAT;
        desc.SampleDesc.Count = 1;
        desc.Usage = D3D11_USAGE_DEFAULT;
        desc.BindFlags = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE;
        HRESULT hr = m_device->CreateTexture2D(&desc, nullptr, &level.color);
        if (SUCCEEDED(hr))
        {
            hr = m_device->CreateRenderTargetView(level.color.Get(), nullptr, &level.renderView);
        }
        if (SUCCEEDED(hr))
        {
            hr = m_device->CreateShaderResourceView(level.color.Get(), nullptr, &level.shaderView);
        }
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

bool Models::DrawBloom(ID3D11DeviceContext* context)
{
    const GpuScope postTime(m_timer, context, GpuTimer::kPost);
    // the numbers are written even when the bloom is off: the grade reads its strength (0) from them
    const XMFLOAT3 sun = ThemeOf(0).lightColor;
    const XMFLOAT3 moon = ThemeOf(1).lightColor;
    const float lightA[3] = {sun.x, sun.y, sun.z};
    const float lightB[3] = {moon.x, moon.y, moon.z};
    const BloomConstants constants =
        MakeBloom(m_bloom, m_debugView == kDebugViewPlain, m_lighting.exposure, lightA, lightB);
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(context->Map(m_bloomBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        return false;
    }
    std::memcpy(mapped.pData, &constants, sizeof(constants));
    context->Unmap(m_bloomBuffer.Get(), 0);
    if (!(constants.add[0] > 0.0f) || !m_bloomPrefilterShader || !m_bloomDownShader || !m_bloomUpShader ||
        !EnsureBloomLevels(m_pictureWidth, m_pictureHeight))
    {
        return false;
    }

    context->OMSetDepthStencilState(m_noDepthState.Get(), 0);
    context->RSSetState(m_noCullState.Get());
    context->IASetInputLayout(nullptr); // one triangle over the target from SV_VertexID (ripple.hlsl VSMain)
    context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    context->VSSetShader(m_rippleVertexShader.Get(), nullptr, 0);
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
        context->PSSetShader(shader, nullptr, 0);
        context->Draw(3, 0);
    };
    // down: what glows into half the picture, then each level into the next, written whole (no blending)
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    pass(m_bloomPrefilterShader.Get(), m_picture.shaderView.Get(), nullptr, m_bloomLevels[0]);
    for (std::size_t i = 1; i < m_bloomLevels.size(); ++i)
    {
        pass(m_bloomDownShader.Get(), nullptr, m_bloomLevels[i - 1].shaderView.Get(), m_bloomLevels[i]);
    }
    // up: each level, blurred, added to the one above (times the radius, in the shader): the half level ends with
    // all of them, the small ones the widest
    context->OMSetBlendState(m_additiveBlend.Get(), nullptr, 0xffffffff);
    for (std::size_t i = m_bloomLevels.size() - 1; i > 0; --i)
    {
        pass(m_bloomUpShader.Get(), nullptr, m_bloomLevels[i].shaderView.Get(), m_bloomLevels[i - 1]);
    }
    context->PSSetShaderResources(0, 2, none);
    return true;
}

void Models::DrawGrade(ID3D11DeviceContext* context, ID3D11RenderTargetView* screen, const D3D11_VIEWPORT& viewport,
                       bool bloom)
{
    const GpuScope postTime(m_timer, context, GpuTimer::kPost);
    const GradeConstants grade = MakeGrade(m_lighting, m_debugView == kDebugViewPlain);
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
    context->OMSetDepthStencilState(m_noDepthState.Get(), 0);
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    context->RSSetState(m_noCullState.Get());
    context->IASetInputLayout(nullptr); // one triangle over the screen from SV_VertexID (ripple.hlsl VSMain)
    context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    context->VSSetShader(m_rippleVertexShader.Get(), nullptr, 0);
    context->PSSetShader(m_gradePixelShader.Get(), nullptr, 0);
    ID3D11Buffer* constants[2] = {m_gradeBuffer.Get(), m_bloomBuffer.Get()};
    context->PSSetConstantBuffers(0, 2, constants);
    ID3D11SamplerState* sampler = m_sampler.Get();
    context->PSSetSamplers(0, 1, &sampler);
    // without the bloom this frame (off, the plain view, no levels) its level is left unbound: it reads as 0
    ID3D11ShaderResourceView* sources[2] = {m_picture.shaderView.Get(),
                                            bloom ? m_bloomLevels[0].shaderView.Get() : nullptr};
    context->PSSetShaderResources(0, 2, sources);
    context->Draw(3, 0);
    // the picture and the level are drawn into again next frame: they must not stay bound for reading
    ID3D11ShaderResourceView* none[2] = {};
    context->PSSetShaderResources(0, 2, none);
}

} // namespace dl
