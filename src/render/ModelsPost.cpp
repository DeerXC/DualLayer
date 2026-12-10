// ModelsPost.cpp - the last pass of the picture (docs/DESIGN.md 6.10, shaders/post.hlsl): the scene is drawn into a
// float picture before the grade, and the grade puts it on the screen.
// Why:     a lamp, the lantern or the low sun is several times brighter than a pale wall, but once graded into eight bits
//          both are near 1. Kept in a float picture until the end, what glows can be told from what is only pale (the
//          bloom to come starts from it), and everything drawn over the picture (halos, reflections, rain) is graded
//          once with the rest. Cost: the picture is twice the size of an eight-bit one and one more pass over the
//          screen (docs/ARCHITECTURE.md, the last pass; tools/perf.ps1 "post").
#include "render/ModelsInternal.h"

#include "render/Grade.h"

#include <cstring>
#include <utility>

using Microsoft::WRL::ComPtr;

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

void Models::DrawGrade(ID3D11DeviceContext* context, ID3D11RenderTargetView* screen, const D3D11_VIEWPORT& viewport)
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
    ID3D11Buffer* constants[1] = {m_gradeBuffer.Get()};
    context->PSSetConstantBuffers(0, 1, constants);
    ID3D11ShaderResourceView* picture = m_picture.shaderView.Get();
    context->PSSetShaderResources(0, 1, &picture);
    context->Draw(3, 0);
    // the picture is drawn into again next frame: it must not stay bound for reading
    ID3D11ShaderResourceView* none[1] = {};
    context->PSSetShaderResources(0, 1, none);
}

} // namespace dl
