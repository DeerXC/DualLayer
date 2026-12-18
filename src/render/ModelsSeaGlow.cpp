// ModelsSeaGlow.cpp - the energy of the glowing sea (docs/DESIGN.md 6.6, render/SeaEnergy.h, shaders/seaenergy.hlsl).
#include "render/ModelsInternal.h"

#include <cstring>

using namespace DirectX;

namespace dl
{

// Two textures of the same size: a frame reads one and writes the other (a pass cannot read the target it draws into), then they
// change places. Both start cleared at the first step (m_seaEnergyLive).
bool Models::CreateSeaGlowResources()
{
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = static_cast<UINT>(kSeaEnergyTexels);
    desc.Height = static_cast<UINT>(kSeaEnergyTexels);
    desc.MipLevels = 1;
    desc.ArraySize = 1;
    desc.Format = kSeaEnergyFormat;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_DEFAULT;
    desc.BindFlags = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE;
    HRESULT hr = S_OK;
    for (int i = 0; i < 2 && SUCCEEDED(hr); ++i)
    {
        Microsoft::WRL::ComPtr<ID3D11Texture2D> texture;
        hr = m_device->CreateTexture2D(&desc, nullptr, &texture);
        if (SUCCEEDED(hr))
        {
            hr = m_device->CreateRenderTargetView(texture.Get(), nullptr, &m_seaEnergyTarget[i]);
        }
        if (SUCCEEDED(hr))
        {
            hr = m_device->CreateShaderResourceView(texture.Get(), nullptr, &m_seaEnergyView[i]);
        }
        if (SUCCEEDED(hr))
        {
            SetDebugName(texture.Get(), i == 0 ? "Models.SeaGlow.Energy0" : "Models.SeaGlow.Energy1");
        }
    }
    if (SUCCEEDED(hr))
    {
        D3D11_BUFFER_DESC cb{};
        cb.Usage = D3D11_USAGE_DYNAMIC;
        cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
        cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
        cb.ByteWidth = sizeof(SeaStepConstants);
        hr = m_device->CreateBuffer(&cb, nullptr, &m_seaStepBuffer);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the glowing sea is off: its energy textures could not be made (0x%08X)",
                     static_cast<unsigned>(hr));
        for (int i = 0; i < 2; ++i)
        {
            m_seaEnergyTarget[i].Reset();
            m_seaEnergyView[i].Reset();
        }
        m_seaStepBuffer.Reset();
        return false;
    }
    SetDebugName(m_seaStepBuffer.Get(), "Models.SeaGlow.StepCB");
    m_seaEnergyLive = false;
    return true;
}

// One frame of the energy: the window moves with the eye in whole texels, the old energy is read through that shift, fades by
// the set's sea_glow_fade and drifts with the swell, and the stamps of the frame are added: the breaking waves of the coast
// (from the map of the shore), rare crests of the open sea and the traveller's feet (seaenergy.hlsl PSStep). The time is the
// frame's (Update), stepped once even when the frame draws more than one picture.
void Models::StepSeaGlow(ID3D11DeviceContext* context, const XMFLOAT3& eye, int layer)
{
    const LightingSet& light = LightingOf(layer);
    const bool on = light.seaGlow > 0.0f && m_debugView != kDebugViewPlain && m_lighting.style > 0.0f;
    if (!on || !m_seaStepShader || !m_seaStepBuffer || !m_seaEnergyTarget[0])
    {
        m_seaEnergyLive = false; // a glow that comes back starts from calm water
        return;
    }
    const GpuScope seaTime(m_timer, context, GpuTimer::kSea);
    const SeaWindow now = SnapSeaWindow(eye.x, eye.z);
    if (!m_seaEnergyLive)
    {
        const float none[4] = {0.0f, 0.0f, 0.0f, 0.0f};
        context->ClearRenderTargetView(m_seaEnergyTarget[m_seaEnergyNow].Get(), none);
        m_seaWindow = now;
        m_seaEnergyLive = true;
    }
    const float dt = m_seaStepSeconds;
    m_seaStepSeconds = 0.0f;
    SeaStepConstants step{};
    const float texel = kSeaEnergyMetres / static_cast<float>(kSeaEnergyTexels);
    step.window = XMFLOAT4(now.x0, now.z0, texel, 1.0f / kSeaEnergyMetres);
    step.last = XMFLOAT4(m_seaWindow.x0, m_seaWindow.z0, SeaEnergyKeep(dt, light.seaGlowFade), dt);
    step.swell = XMFLOAT4(light.swell[0], light.swell[1], light.swell[2] * 0.017453293f, m_time);
    step.shore = m_shorePlace;
    step.coast = XMFLOAT4(m_shoreByte, 0.0f, 0.0f, 0.0f);
    const float stir = SeaStirEnergy(m_stirFeet.y, m_seaLevel, m_stirSpeed, dt, m_stirWasIn);
    m_stirWasIn = SeaStirIn(m_stirFeet.y, m_seaLevel);
    step.stir = XMFLOAT4(m_stirFeet.x, m_stirFeet.z, stir, 0.0f);
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(context->Map(m_seaStepBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        return;
    }
    std::memcpy(mapped.pData, &step, sizeof(step));
    context->Unmap(m_seaStepBuffer.Get(), 0);

    // the scene's slot of the energy is emptied first: the texture written now may be bound there from the last frame
    ID3D11ShaderResourceView* none[1] = {};
    context->PSSetShaderResources(19, 1, none);
    const int next = 1 - m_seaEnergyNow;
    ID3D11RenderTargetView* target = m_seaEnergyTarget[next].Get();
    context->OMSetRenderTargets(1, &target, nullptr);
    D3D11_VIEWPORT viewport{};
    viewport.Width = static_cast<float>(kSeaEnergyTexels);
    viewport.Height = static_cast<float>(kSeaEnergyTexels);
    viewport.MaxDepth = 1.0f;
    context->RSSetViewports(1, &viewport);
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
    ID3D11ShaderResourceView* read[2] = {m_seaEnergyView[m_seaEnergyNow].Get(), m_shoreMap.Get()};
    context->PSSetShaderResources(0, 2, read); // t1 empty when the town has no map: the step then reads no coast
    ID3D11SamplerState* sampler = m_sampler.Get();
    context->PSSetSamplers(0, 1, &sampler);
    ID3D11Buffer* constants = m_seaStepBuffer.Get();
    context->PSSetConstantBuffers(0, 1, &constants);
    DrawFullScreen(context, m_seaStepShader.Get());
    ID3D11ShaderResourceView* empty[2] = {};
    context->PSSetShaderResources(0, 2, empty); // t0 is the shadow map of the scene
    m_seaEnergyNow = next;
    m_seaWindow = now;
}

void Models::SetWaterStir(const XMFLOAT3& feet, float speed)
{
    m_stirFeet = feet;
    m_stirSpeed = speed;
}

} // namespace dl
