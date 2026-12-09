#pragma once

// StateGuard.h - puts back, when it goes out of scope, every pipeline state that Models::Draw changes.
// Used by: render/Models.cpp (Draw). The list of what it saves is the list of what the passes of Models touch: a pass
//          that binds a new slot adds it here (render/Models.h "State").
#include <d3d11_1.h>
#include <wrl/client.h>

namespace dl
{

/// Every state that Models::Draw changes is put back when this goes out of scope. WHY: some passes do not set the
/// rasterizer state, so a wireframe state left behind would stay on for whatever is drawn next. The ripple also
/// changes the render target and the viewport, and binds two textures that must not stay bound (a texture that is bound
/// for reading cannot be drawn into: the debug layer would warn on the next ripple).
class StateGuard
{
  public:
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
    ID3D11Buffer* m_vsConstants[3] = {};
    ID3D11Buffer* m_psConstants[3] = {};
    ID3D11ShaderResourceView* m_resources[2] = {};
    Microsoft::WRL::ComPtr<ID3D11SamplerState> m_sampler;
};

} // namespace dl
