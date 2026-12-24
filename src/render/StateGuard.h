#pragma once

// StateGuard.h - puts back, when it goes out of scope, the pipeline state that the passes of the renderer change.
// Used by: render/Models.cpp (Draw), ModelsPhoto.cpp, ModelsShadow.cpp, Smaa.cpp and app/TownSessionPhotos.cpp.
// Slots:   saved are the constant buffers b0 to b6 of both stages (b3: the drops of the rain, b4: a material, b5: the
//          joint palette of a skinned model, b6: the ground), the textures t0 to t7 of the pixel shader (t0 the shadow
//          map or the first ripple picture, t1 a depth or the second picture, t3 and t4 the copies the water reflects,
//          t5 the occlusion map of the town, t6 the base colour of a material, t7 the ground map) and the samplers s0
//          to s3 (s3: the colour textures, wrapped).
// Not:     the slots above those (b7, b8, t8 and up, s5) and the textures and samplers of the vertex shader. Only the
//          passes of Models use them, and each binds its own before it draws.
#include <d3d11_1.h>
#include <wrl/client.h>

namespace dl
{

/// The state listed above is put back when this goes out of scope. WHY: some passes do not set the
/// rasterizer state, so a wireframe state left behind would stay on for whatever is drawn next. The ripple also
/// changes the render target and the viewport, and binds two textures that must not stay bound (a texture that is bound
/// for reading cannot be drawn into: the debug layer would warn on the next ripple).
class StateGuard
{
  public:
    static constexpr UINT kConstantSlots = 7; ///< b0 .. b6, vertex and pixel shader (b6: the ground)
    static constexpr UINT kTextureSlots = 8;  ///< t0 .. t7, pixel shader (t7: the ground map)
    static constexpr UINT kSamplerSlots = 4;  ///< s0 .. s3, pixel shader

    explicit StateGuard(ID3D11DeviceContext* context);
    ~StateGuard();

    StateGuard(const StateGuard&) = delete;
    StateGuard& operator=(const StateGuard&) = delete;

  private:
    ID3D11DeviceContext* m_context; // BORROWS
    Microsoft::WRL::ComPtr<ID3D11RasterizerState> m_rasterizer;
    Microsoft::WRL::ComPtr<ID3D11DepthStencilState> m_depthStencil;
    UINT m_stencilRef = 0;
    Microsoft::WRL::ComPtr<ID3D11BlendState> m_blend;
    float m_blendFactor[4] = {};
    UINT m_sampleMask = 0xffffffff;
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> m_renderView;
    Microsoft::WRL::ComPtr<ID3D11DepthStencilView> m_depthView;
    D3D11_VIEWPORT m_viewport{};
    UINT m_viewportCount = 0;
    Microsoft::WRL::ComPtr<ID3D11InputLayout> m_layout;
    D3D11_PRIMITIVE_TOPOLOGY m_topology = D3D11_PRIMITIVE_TOPOLOGY_UNDEFINED;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_vertexBuffer;
    UINT m_stride = 0;
    UINT m_offset = 0;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_indexBuffer;
    DXGI_FORMAT m_indexFormat = DXGI_FORMAT_UNKNOWN;
    UINT m_indexOffset = 0;
    Microsoft::WRL::ComPtr<ID3D11VertexShader> m_vertexShader;
    Microsoft::WRL::ComPtr<ID3D11PixelShader> m_pixelShader;
    // WHY raw pointers here: the Get calls fill arrays of raw pointers (each with a reference added); the destructor
    // sets them back and gives the references back (ReleaseAll in StateGuard.cpp)
    ID3D11Buffer* m_vsConstants[kConstantSlots] = {};
    ID3D11Buffer* m_psConstants[kConstantSlots] = {};
    ID3D11ShaderResourceView* m_resources[kTextureSlots] = {};
    ID3D11SamplerState* m_samplers[kSamplerSlots] = {};
};

} // namespace dl
