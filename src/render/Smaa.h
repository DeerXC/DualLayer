// Smaa.h - SMAA 1x over the graded picture, before the overlay (docs/DESIGN.md 12.1, shaders/smaa.hlsl).
// Why:       MSAA and AAStep leave the stairs of cuts whose input jumps from pixel to pixel (the rim of a cloud against
//            its body, lit against shade). SMAA finds the edges in the finished picture by luma, measures each one by
//            a search along it, and blends the pixels across it by the area a straight edge would cover there.
// Use:       Begin after Device::BeginFrame: the screen bound then is kept and the picture of SMAA is bound in its
//            place, cleared, so Models::Draw grades into it. End after Models::Draw: the three passes, the last one
//            into the kept screen, which is bound again for the overlay.
// Size:      the targets follow the bound viewport; a new size makes them again at the next Begin.
// Owns:      the picture (one texture, a render view and two shader views), the edges and weights targets, the two
//            tables, the six shaders, the samplers, the blend state and a constant buffer. Main thread only.
// Rejected:  FXAA (it blurs clean lines and text-like detail), TAA (ghosting, and motion vectors for every skinned
//            and cloth figure).
#pragma once

#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <d3d11.h>
#include <wrl/client.h>

namespace dl
{

class GpuTimer;

class Smaa
{
  public:
    /// The shaders, the tables, the samplers and the states; false (logged) when any of them cannot be made: nothing
    /// is kept then and the game draws without SMAA.
    bool Init(ID3D11Device* device, GpuTimer* timer);
    void Shutdown();
    bool Ready() const
    {
        return static_cast<bool>(m_blendPS);
    }

    /// Keeps the bound screen and binds the picture of SMAA in its place (cleared to `linearClear`). False, with the
    /// screen left bound, when the targets cannot be made at this size.
    bool Begin(ID3D11DeviceContext* context, const float linearClear[4]);
    /// The three passes from the picture into the kept screen, which is left bound (the viewport as Begin found it).
    void End(ID3D11DeviceContext* context);

  private:
    /// The targets at this size (made again when it changed; the constant buffer written then).
    bool EnsureTargets(ID3D11DeviceContext* context, UINT width, UINT height);

    Microsoft::WRL::ComPtr<ID3D11Device> m_device;
    GpuTimer* m_timer = nullptr; // BORROWS: Gpu owns the timer
    Microsoft::WRL::ComPtr<ID3D11VertexShader> m_edgesVS;
    Microsoft::WRL::ComPtr<ID3D11PixelShader> m_edgesPS;
    Microsoft::WRL::ComPtr<ID3D11VertexShader> m_weightsVS;
    Microsoft::WRL::ComPtr<ID3D11PixelShader> m_weightsPS;
    Microsoft::WRL::ComPtr<ID3D11VertexShader> m_blendVS;
    Microsoft::WRL::ComPtr<ID3D11PixelShader> m_blendPS;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_area;   // AreaTex, 160 x 560 R8G8
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_search; // SearchTex, 64 x 16 R8
    Microsoft::WRL::ComPtr<ID3D11SamplerState> m_linear;       // s0
    Microsoft::WRL::ComPtr<ID3D11SamplerState> m_point;        // s1
    Microsoft::WRL::ComPtr<ID3D11BlendState> m_opaque;         // writes the target whole
    Microsoft::WRL::ComPtr<ID3D11DepthStencilState> m_noDepth;
    Microsoft::WRL::ComPtr<ID3D11RasterizerState> m_solid;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_frame; // cbuffer SmaaFrame: 1 / size and size

    // ---- the targets of one size
    UINT m_width = 0;
    UINT m_height = 0;
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> m_pictureTarget;      // sRGB: the grade writes linear light
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_pictureGamma;     // the bytes as they are: the edges
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_pictureLinear;    // sRGB: the blend
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> m_edgesTarget;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_edgesView;
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> m_weightsTarget;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_weightsView;

    // ---- one frame: the screen bound at Begin and its viewport
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> m_screen;
    D3D11_VIEWPORT m_viewport{};
};

} // namespace dl
