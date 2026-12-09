// ModelsWater.cpp - what the water reflects (docs/DESIGN.md 6.6, shaders/reflect.hlsli).
#include "render/ModelsInternal.h"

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

// The reflections of the water (docs/DESIGN.md 6.6, shaders/reflect.hlsli). The water cannot read the picture it is
// drawn into, nor the depth that tests it, so both are copied first. WHY copies and not a read-only depth view: the
// copy is one call per texture whatever the picture is (the screen or a picture of the ripple), it costs a few
// hundredths of a millisecond, and the water drawn later in the pass (a canal over the sea) still reflects the town and
// not the water drawn before it. The copies are made again when the size or the format of the picture changes.
bool Models::CopyForReflection(ID3D11DeviceContext* context)
{
    UnbindReflection(context);
    ComPtr<ID3D11RenderTargetView> target;
    ComPtr<ID3D11DepthStencilView> depthView;
    context->OMGetRenderTargets(1, target.GetAddressOf(), depthView.GetAddressOf());
    if (!target || !depthView)
    {
        return false;
    }
    ComPtr<ID3D11Resource> colourResource;
    ComPtr<ID3D11Resource> depthResource;
    target->GetResource(&colourResource);
    depthView->GetResource(&depthResource);
    ComPtr<ID3D11Texture2D> colourTexture;
    ComPtr<ID3D11Texture2D> depthTexture;
    if (FAILED(colourResource.As(&colourTexture)) || FAILED(depthResource.As(&depthTexture)))
    {
        return false;
    }
    D3D11_TEXTURE2D_DESC colourDesc{};
    D3D11_TEXTURE2D_DESC depthDesc{};
    colourTexture->GetDesc(&colourDesc);
    depthTexture->GetDesc(&depthDesc);
    // the picture is written through an sRGB view (Device.cpp, EnsureLayerTargets): the copy is typeless so that it
    // can be read through an sRGB view too, which gives back the linear colour
    const bool rgba8 = colourDesc.Format == DXGI_FORMAT_R8G8B8A8_UNORM ||
                       colourDesc.Format == DXGI_FORMAT_R8G8B8A8_UNORM_SRGB ||
                       colourDesc.Format == DXGI_FORMAT_R8G8B8A8_TYPELESS;
    if (!rgba8 || depthDesc.Format != DXGI_FORMAT_R32_TYPELESS || colourDesc.SampleDesc.Count != 1)
    {
        if (!m_reflectWarned)
        {
            m_reflectWarned = true;
            DL_LOG_WARN("Models", "the water reflects the sky only: the picture is of a kind that cannot be copied");
        }
        return false;
    }
    const auto sameSize = [](ID3D11Texture2D* copy, const D3D11_TEXTURE2D_DESC& of)
    {
        if (copy == nullptr)
        {
            return false;
        }
        D3D11_TEXTURE2D_DESC desc{};
        copy->GetDesc(&desc);
        return desc.Width == of.Width && desc.Height == of.Height;
    };
    HRESULT hr = S_OK;
    if (!sameSize(m_reflectColour.Get(), colourDesc) || !sameSize(m_reflectDepth.Get(), depthDesc))
    {
        m_reflectColour.Reset();
        m_reflectColourView.Reset();
        m_reflectDepth.Reset();
        m_reflectDepthView.Reset();
        D3D11_TEXTURE2D_DESC desc = colourDesc;
        desc.Format = DXGI_FORMAT_R8G8B8A8_TYPELESS;
        desc.MipLevels = 1;
        desc.ArraySize = 1;
        desc.Usage = D3D11_USAGE_DEFAULT;
        desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
        desc.CPUAccessFlags = 0;
        desc.MiscFlags = 0;
        hr = m_device->CreateTexture2D(&desc, nullptr, &m_reflectColour);
        if (SUCCEEDED(hr))
        {
            D3D11_SHADER_RESOURCE_VIEW_DESC read{};
            read.Format = DXGI_FORMAT_R8G8B8A8_UNORM_SRGB;
            read.ViewDimension = D3D11_SRV_DIMENSION_TEXTURE2D;
            read.Texture2D.MipLevels = 1;
            hr = m_device->CreateShaderResourceView(m_reflectColour.Get(), &read, &m_reflectColourView);
        }
        if (SUCCEEDED(hr))
        {
            desc = depthDesc;
            desc.MipLevels = 1;
            desc.ArraySize = 1;
            desc.Usage = D3D11_USAGE_DEFAULT;
            desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
            desc.CPUAccessFlags = 0;
            desc.MiscFlags = 0;
            hr = m_device->CreateTexture2D(&desc, nullptr, &m_reflectDepth);
        }
        if (SUCCEEDED(hr))
        {
            D3D11_SHADER_RESOURCE_VIEW_DESC read{};
            read.Format = DXGI_FORMAT_R32_FLOAT;
            read.ViewDimension = D3D11_SRV_DIMENSION_TEXTURE2D;
            read.Texture2D.MipLevels = 1;
            hr = m_device->CreateShaderResourceView(m_reflectDepth.Get(), &read, &m_reflectDepthView);
        }
        if (FAILED(hr))
        {
            DL_LOG_ERROR("Models", "the copies of the picture for the water (%u x %u) could not be made (0x%08X)",
                         colourDesc.Width, colourDesc.Height, static_cast<unsigned>(hr));
            m_reflectColour.Reset();
            m_reflectColourView.Reset();
            m_reflectDepth.Reset();
            m_reflectDepthView.Reset();
            return false;
        }
        SetDebugName(m_reflectColour.Get(), "Models.Reflect.Colour");
        SetDebugName(m_reflectDepth.Get(), "Models.Reflect.Depth");
    }
    context->CopyResource(m_reflectColour.Get(), colourTexture.Get());
    context->CopyResource(m_reflectDepth.Get(), depthTexture.Get());
    ID3D11ShaderResourceView* views[2] = {m_reflectColourView.Get(), m_reflectDepthView.Get()};
    context->PSSetShaderResources(3, 2, views);
    ID3D11SamplerState* sampler = m_sampler.Get(); // linear, clamped (the one of the ripple)
    context->PSSetSamplers(1, 1, &sampler);
    return true;
}

void Models::UnbindReflection(ID3D11DeviceContext* context)
{
    ID3D11ShaderResourceView* none[2] = {};
    context->PSSetShaderResources(3, 2, none);
}

// The water: after everything opaque, blended; the still water of the static batch first, then the water objects
// (sorted out by DrawOpaque) far to near (the sea first: it is under everything else).
void Models::DrawWater(ID3D11DeviceContext* context, const Picture& picture)
{
    const int layer = picture.layer;
    const bool circle = picture.circle;
    const XMFLOAT3& eye = picture.eye;
    const GpuMesh& stillWater = m_waterBatch[static_cast<std::size_t>(layer)];
    const bool waterOfA = circle && m_waterBatch[0].indexCount > 0; // the water of A inside the circle
    const bool anyWater = stillWater.indexCount > 0 || waterOfA || !m_water.empty();
    if (anyWater && m_timer != nullptr)
    {
        m_timer->Begin(context, GpuTimer::kWater); // (ended after the last water: the water spans two blocks)
    }
    if (anyWater)
    {
        CopyForReflection(context); // what the water reflects: the picture as it is now, without water
    }
    if (stillWater.indexCount > 0 || waterOfA)
    {
        context->OMSetBlendState(m_waterBlend.Get(), nullptr, 0xffffffff);
        context->OMSetDepthStencilState(m_waterDepth.Get(), 0);
        if (stillWater.indexCount > 0)
        {
            SetFrame(context, picture, layer, circle ? 1.0f : 0.0f);
            DrawBatch(context, picture, stillWater, m_drawCalls);
        }
        if (waterOfA)
        {
            SetFrame(context, picture, 0, 2.0f);
            DrawBatch(context, picture, m_waterBatch[0], m_drawCalls);
        }
        SetFrame(context, picture, layer, 0.0f);
        context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
        context->OMSetDepthStencilState(m_depthState.Get(), 0);
    }
    if (!m_water.empty())
    {
        const auto farness = [&](const SceneObject* o)
        {
            if (o->checker > scene::kMatSea - 0.5f && o->checker < scene::kMatSea + 0.5f)
            {
                return 1.0e12f;
            }
            const float dx = o->position[0] - eye.x;
            const float dy = o->position[1] - eye.y;
            const float dz = o->position[2] - eye.z;
            return dx * dx + dy * dy + dz * dz;
        };
        std::sort(m_water.begin(), m_water.end(),
                  [&](const SceneObject* a, const SceneObject* b) { return farness(a) > farness(b); });
        context->OMSetBlendState(m_waterBlend.Get(), nullptr, 0xffffffff);
        context->OMSetDepthStencilState(m_waterDepth.Get(), 0);
        for (const SceneObject* object : m_water)
        {
            DrawObject(context, *object, m_drawCalls);
        }
        context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
        context->OMSetDepthStencilState(m_depthState.Get(), 0);
    }
    if (anyWater)
    {
        UnbindReflection(context); // the copies are written again by the next picture
    }
    if (anyWater && m_timer != nullptr)
    {
        m_timer->End(context, GpuTimer::kWater);
    }
}

} // namespace dl
