#include "render/StateGuard.h"

namespace dl
{

StateGuard::StateGuard(ID3D11DeviceContext* context) : m_context(context)
{
    context->RSGetState(&m_rasterizer);
    context->OMGetDepthStencilState(&m_depthStencil, &m_stencilRef);
    context->OMGetBlendState(&m_blend, m_blendFactor, &m_sampleMask);
    context->OMGetRenderTargets(1, &m_renderView, &m_depthView);
    m_viewportCount = 1;
    context->RSGetViewports(&m_viewportCount, &m_viewport);
    context->IAGetInputLayout(&m_layout);
    context->IAGetPrimitiveTopology(&m_topology);
    context->IAGetVertexBuffers(0, 1, &m_vertexBuffer, &m_stride, &m_offset);
    context->IAGetIndexBuffer(&m_indexBuffer, &m_indexFormat, &m_indexOffset);
    context->VSGetShader(&m_vertexShader, nullptr, nullptr);
    context->PSGetShader(&m_pixelShader, nullptr, nullptr);
    context->VSGetConstantBuffers(0, 3, m_vsConstants);
    context->PSGetConstantBuffers(0, 3, m_psConstants);
    context->PSGetShaderResources(0, 2, m_resources);
    context->PSGetSamplers(0, 1, &m_sampler);
}

StateGuard::~StateGuard()
{
    // the render target first: the textures that the ripple drew into are bound for reading until the last lines
    ID3D11RenderTargetView* renderView = m_renderView.Get();
    m_context->OMSetRenderTargets(1, &renderView, m_depthView.Get());
    if (m_viewportCount > 0)
    {
        m_context->RSSetViewports(m_viewportCount, &m_viewport);
    }
    m_context->RSSetState(m_rasterizer.Get());
    m_context->OMSetDepthStencilState(m_depthStencil.Get(), m_stencilRef);
    m_context->OMSetBlendState(m_blend.Get(), m_blendFactor, m_sampleMask);
    m_context->IASetInputLayout(m_layout.Get());
    m_context->IASetPrimitiveTopology(m_topology);
    ID3D11Buffer* vertexBuffer = m_vertexBuffer.Get();
    m_context->IASetVertexBuffers(0, 1, &vertexBuffer, &m_stride, &m_offset);
    m_context->IASetIndexBuffer(m_indexBuffer.Get(), m_indexFormat, m_indexOffset);
    m_context->VSSetShader(m_vertexShader.Get(), nullptr, 0);
    m_context->PSSetShader(m_pixelShader.Get(), nullptr, 0);
    m_context->VSSetConstantBuffers(0, 3, m_vsConstants);
    m_context->PSSetConstantBuffers(0, 3, m_psConstants);
    m_context->PSSetShaderResources(0, 2, m_resources);
    ID3D11SamplerState* sampler = m_sampler.Get();
    m_context->PSSetSamplers(0, 1, &sampler);
    for (ID3D11Buffer*& buffer : m_vsConstants) // the Get calls added a reference to each; give them back
    {
        if (buffer != nullptr)
        {
            buffer->Release();
            buffer = nullptr;
        }
    }
    for (ID3D11Buffer*& buffer : m_psConstants)
    {
        if (buffer != nullptr)
        {
            buffer->Release();
            buffer = nullptr;
        }
    }
    for (ID3D11ShaderResourceView*& view : m_resources)
    {
        if (view != nullptr)
        {
            view->Release();
            view = nullptr;
        }
    }
}

} // namespace dl
