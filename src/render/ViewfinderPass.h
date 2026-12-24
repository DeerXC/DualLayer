// ViewfinderPass.h - draws the camera held to the eye over the finished picture (docs/DESIGN.md 3.1,
// shaders/viewfinder.hlsl): the dark round the finder, its frame lines, the grain, and the photo laid over the world.
// Photos:    a texture of the caller (render/PhotoTargets.h Photo); without one the frame alone is shown.
// Order:     after the picture (and SMAA), before the overlay, into the bound back buffer.
// State:     Draw sets what it needs and puts back the default blend, depth and rasterizer states, as Overlay does; the
//            photo is unbound.
// Owns:      the shaders, a constant buffer, a sampler, the blend, depth and rasterizer states.
// Threading: main thread only.
#pragma once


#include <d3d11.h>
#include <wrl/client.h>


namespace dl
{

/// cbuffer Finder of shaders/viewfinder.hlsl.
struct ViewfinderConstants
{
    float raised;  ///< 0 at the hip .. 1 at the eye
    float opacity; ///< of the photo
    float warm;    ///< 0 .. 1: the photo and the world line up
    float aspect;  ///< width / height of the screen
    float share;   ///< kFinderShare
    float height;  ///< UNITS: pixels
    float seconds; ///< the clock of the grain
    float unused;
};
static_assert(sizeof(ViewfinderConstants) == 32, "cbuffer Finder of shaders/viewfinder.hlsl is 2 registers of 16 bytes");

/// The side of the square finder, a part of the screen's height. A photo is this square cut out of the picture seen
/// through the finder's lens, so it lines up with the world on every window.
inline constexpr float kFinderShare = 0.78f;

class ViewfinderPass
{
  public:
    /// False, logged, when a shader or a state cannot be made; nothing is drawn then.
    bool Init(ID3D11Device* device);
    void Shutdown();
    /// F5: the shader compiled again; one that does not compile keeps the old (false).
    bool ReloadShaders(ID3D11Device* device);

    /// The finder over the bound target of `width` x `height` pixels: raised by `raised`, `photo` (nullptr for none) at
    /// `opacity`, its frame warm by `warm`. Nothing at raised 0.
    void Draw(ID3D11DeviceContext* context, int width, int height, float raised, ID3D11ShaderResourceView* photo, float opacity,
              float warm, float seconds);

  private:
    Microsoft::WRL::ComPtr<ID3D11VertexShader> m_vertexShader;
    Microsoft::WRL::ComPtr<ID3D11PixelShader> m_pixelShader;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_constants;
    Microsoft::WRL::ComPtr<ID3D11SamplerState> m_sampler;
    Microsoft::WRL::ComPtr<ID3D11BlendState> m_blend;
    Microsoft::WRL::ComPtr<ID3D11DepthStencilState> m_depth;
    Microsoft::WRL::ComPtr<ID3D11RasterizerState> m_noCull;
};

} // namespace dl
