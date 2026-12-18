// ModelsWater.cpp - what the water reflects (docs/DESIGN.md 6.6, shaders/reflect.hlsli).
#include "render/ModelsInternal.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include <utility>
#include <vector>

using namespace DirectX;

namespace dl
{

using scene::SceneObject;

// The reflections of the water (docs/DESIGN.md 6.6, shaders/reflect.hlsli). The water cannot read the picture it is
// drawn into, nor the depth that tests it, so both are copied first. WHY copies and not a read-only depth view: the
// copy is one call per texture whatever the picture is (the frame's or a picture of the ripple), it costs a few
// hundredths of a millisecond, and the water drawn later in the pass (a canal over the sea) still reflects the town and
// not the water drawn before it. The copies have one sample a pixel (DESIGN 12.1): the colour is resolved (the samples'
// tone-mapped mean, ResolveColour), the depth takes the nearest sample (ResolveDepth). They are made again when the size
// changes.
bool Models::CopyForReflection(ID3D11DeviceContext* context, const LayerTarget& target)
{
    D3D11_TEXTURE2D_DESC pictureDesc{};
    target.color->GetDesc(&pictureDesc);
    const auto sameSize = [&](ID3D11Texture2D* copy)
    {
        if (copy == nullptr)
        {
            return false;
        }
        D3D11_TEXTURE2D_DESC desc{};
        copy->GetDesc(&desc);
        return desc.Width == pictureDesc.Width && desc.Height == pictureDesc.Height;
    };
    if (!sameSize(m_reflectColour.Get()) || !sameSize(m_reflectDepth.Get()))
    {
        m_reflectColour.Reset();
        m_reflectColourTarget.Reset();
        m_reflectColourView.Reset();
        m_reflectDepth.Reset();
        m_reflectDepthTarget.Reset();
        m_reflectDepthView.Reset();
        D3D11_TEXTURE2D_DESC desc{};
        desc.Width = pictureDesc.Width;
        desc.Height = pictureDesc.Height;
        desc.MipLevels = 1;
        desc.ArraySize = 1;
        desc.Format = kPictureFormat;
        desc.SampleDesc.Count = 1;
        desc.Usage = D3D11_USAGE_DEFAULT;
        desc.BindFlags = D3D11_BIND_SHADER_RESOURCE | D3D11_BIND_RENDER_TARGET; // copied into at 1 sample, resolved into at more
        HRESULT hr = m_device->CreateTexture2D(&desc, nullptr, &m_reflectColour);
        if (SUCCEEDED(hr))
        {
            hr = m_device->CreateRenderTargetView(m_reflectColour.Get(), nullptr, &m_reflectColourTarget);
        }
        if (SUCCEEDED(hr))
        {
            hr = m_device->CreateShaderResourceView(m_reflectColour.Get(), nullptr, &m_reflectColourView);
        }
        // the depth: typeless, so that at one sample the picture's depth (R32_TYPELESS) can be copied into it, and
        // drawn into as R32_FLOAT by ResolveDepth at more
        if (SUCCEEDED(hr))
        {
            desc.Format = DXGI_FORMAT_R32_TYPELESS;
            desc.BindFlags = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE;
            hr = m_device->CreateTexture2D(&desc, nullptr, &m_reflectDepth);
        }
        if (SUCCEEDED(hr))
        {
            D3D11_RENDER_TARGET_VIEW_DESC write{};
            write.Format = DXGI_FORMAT_R32_FLOAT;
            write.ViewDimension = D3D11_RTV_DIMENSION_TEXTURE2D;
            hr = m_device->CreateRenderTargetView(m_reflectDepth.Get(), &write, &m_reflectDepthTarget);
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
            if (!m_reflectWarned)
            {
                m_reflectWarned = true;
                DL_LOG_ERROR("Models",
                             "the copies of the picture (%u x %u) could not be made (0x%08X): the water reflects the "
                             "sky only, no halos",
                             pictureDesc.Width, pictureDesc.Height, static_cast<unsigned>(hr));
            }
            m_reflectColour.Reset();
            m_reflectColourTarget.Reset();
            m_reflectColourView.Reset();
            m_reflectDepth.Reset();
            m_reflectDepthTarget.Reset();
            m_reflectDepthView.Reset();
            return false;
        }
        SetDebugName(m_reflectColour.Get(), "Models.Reflect.Colour");
        SetDebugName(m_reflectDepth.Get(), "Models.Reflect.Depth");
    }
    if (m_samples == 1)
    {
        context->CopyResource(m_reflectColour.Get(), target.color.Get());
        context->CopyResource(m_reflectDepth.Get(), target.depth.Get());
    }
    else
    {
        ResolveColour(context, target, m_reflectColourTarget.Get());
        ResolveDepth(context, target);
    }
    return true;
}

// One triangle over the copy: the depth cannot be resolved by ResolveSubresource (a mean of depths is no depth). The
// picture is unbound while its depth is read, then bound again with the scene's pipeline.
void Models::ResolveDepth(ID3D11DeviceContext* context, const LayerTarget& target)
{
    ID3D11RenderTargetView* copy = m_reflectDepthTarget.Get();
    context->OMSetRenderTargets(1, &copy, nullptr);
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    ID3D11ShaderResourceView* depth = target.depthShaderView.Get();
    context->PSSetShaderResources(2, 1, &depth);
    DrawFullScreen(context, m_nearestDepthShader.Get());
    ID3D11ShaderResourceView* none[1] = {};
    context->PSSetShaderResources(2, 1, none); // the depth is bound for writing again below
    ID3D11RenderTargetView* picture = target.renderView.Get();
    context->OMSetRenderTargets(1, &picture, target.depthView.Get());
    BindScenePipeline(context);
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
    const XMFLOAT3& eye = picture.eye;
    const GpuMesh& stillWater = m_waterBatch;
    const bool anyWater = stillWater.indexCount > 0 || !m_water.empty();
    if (anyWater && m_timer != nullptr)
    {
        m_timer->Begin(context, GpuTimer::kWater); // (ended after the last water: the water spans two blocks)
    }
    if (anyWater && m_reflectColourView)
    {
        // what the water reflects: the picture as it was before the water (CopyForReflection), at t3 and t4, s1
        ID3D11ShaderResourceView* views[2] = {m_reflectColourView.Get(), m_reflectDepthView.Get()};
        context->PSSetShaderResources(3, 2, views);
    }
    if (anyWater)
    {
        // the copies and the map of the shore (t18) are read with the linear, clamped sampler of the ripple (s1)
        ID3D11SamplerState* sampler = m_sampler.Get();
        context->PSSetSamplers(1, 1, &sampler);
        ID3D11ShaderResourceView* shore = m_shoreMap.Get();
        context->PSSetShaderResources(18, 1, &shore);
    }
    if (stillWater.indexCount > 0)
    {
        context->OMSetBlendState(m_waterBlend.Get(), nullptr, 0xffffffff);
        context->OMSetDepthStencilState(m_waterDepth.Get(), 0);
        DrawBatch(context, picture, stillWater, m_drawCalls);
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
