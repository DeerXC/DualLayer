#include "render/Overlay.h"

#include "core/Log.h"
#include "render/GpuDebug.h"
#include "render/Image.h"
#include "render/ShaderCompiler.h"

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include <d3dcompiler.h>

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <fstream>

using Microsoft::WRL::ComPtr;

namespace dl
{

namespace
{

constexpr char kShaderPath[] = "shaders/overlay.hlsl";

float SrgbToLinear(float c)
{
    return c <= 0.04045f ? c / 12.92f : std::pow((c + 0.055f) / 1.055f, 2.4f);
}

/// The atlas of the letters as a texture, or null. WHY its own and not of the TextureCache: a distance is one number, and only the first
/// level is read (shaders/overlay.hlsl), so one byte a texel without mips does: 2.7 MB in place of 14.7.
ComPtr<ID3D11ShaderResourceView> LoadLetters(ID3D11Device* device)
{
    Image image;
    std::string error;
    if (!ReadImage(font12::kAtlasPath, image, error))
    {
        DL_LOG_WARN("Overlay", "%s: %s", font12::kAtlasPath, error.c_str());
        return nullptr;
    }
    std::vector<std::uint8_t> distances(image.rgba.size() / 4);
    for (std::size_t i = 0; i < distances.size(); ++i)
    {
        distances[i] = image.rgba[4 * i]; // the picture is grey: its red is the distance
    }
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = image.width;
    desc.Height = image.height;
    desc.MipLevels = 1;
    desc.ArraySize = 1;
    desc.Format = DXGI_FORMAT_R8_UNORM;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
    const D3D11_SUBRESOURCE_DATA data{distances.data(), image.width, 0}; // a row is `width` bytes
    ComPtr<ID3D11Texture2D> texture;
    ComPtr<ID3D11ShaderResourceView> view;
    if (FAILED(device->CreateTexture2D(&desc, &data, &texture)) ||
        FAILED(device->CreateShaderResourceView(texture.Get(), nullptr, &view)))
    {
        DL_LOG_WARN("Overlay", "the texture of %s could not be made", font12::kAtlasPath);
        return nullptr;
    }
    SetDebugName(texture.Get(), "Overlay.Letters");
    return view;
}

} // namespace

bool Overlay::BuildShaders(ID3D11Device* device, Microsoft::WRL::ComPtr<ID3D11VertexShader>& vertexShader,
                           Microsoft::WRL::ComPtr<ID3D11PixelShader>& pixelShader,
                           Microsoft::WRL::ComPtr<ID3D11PixelShader>& textShader,
                           Microsoft::WRL::ComPtr<ID3D11InputLayout>& inputLayout)
{
    ComPtr<ID3DBlob> vsBlob;
    ComPtr<ID3DBlob> psBlob;
    ComPtr<ID3DBlob> textBlob;
    if (!CompileShader(kShaderPath, "VSMain", "vs_5_0", vsBlob, "Overlay") ||
        !CompileShader(kShaderPath, "PSMain", "ps_5_0", psBlob, "Overlay") ||
        !CompileShader(kShaderPath, "PSText", "ps_5_0", textBlob, "Overlay"))
    {
        return false;
    }
    HRESULT hr =
        device->CreateVertexShader(vsBlob->GetBufferPointer(), vsBlob->GetBufferSize(), nullptr, &vertexShader);
    if (SUCCEEDED(hr))
    {
        hr = device->CreatePixelShader(psBlob->GetBufferPointer(), psBlob->GetBufferSize(), nullptr, &pixelShader);
    }
    if (SUCCEEDED(hr))
    {
        hr = device->CreatePixelShader(textBlob->GetBufferPointer(), textBlob->GetBufferSize(), nullptr, &textShader);
    }
    // a vertex is OverlayVertex: a position in clip space after the copy (8 bytes), a linear colour with alpha (16 bytes),
    // then the place in the picture (8 bytes) and whether it is the halo of a letter (4 bytes)
    const D3D11_INPUT_ELEMENT_DESC layout[] = {
        {"POSITION", 0, DXGI_FORMAT_R32G32_FLOAT, 0, offsetof(OverlayVertex, x), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"COLOR", 0, DXGI_FORMAT_R32G32B32A32_FLOAT, 0, offsetof(OverlayVertex, r), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 0, DXGI_FORMAT_R32G32_FLOAT, 0, offsetof(OverlayVertex, u), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"HALO", 0, DXGI_FORMAT_R32_FLOAT, 0, offsetof(OverlayVertex, halo), D3D11_INPUT_PER_VERTEX_DATA, 0},
    };
    if (SUCCEEDED(hr))
    {
        hr = device->CreateInputLayout(layout, ARRAYSIZE(layout), vsBlob->GetBufferPointer(), vsBlob->GetBufferSize(),
                                       &inputLayout);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Overlay", "creating the overlay shaders failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(vertexShader.Get(), "Overlay.VS");
    SetDebugName(pixelShader.Get(), "Overlay.PS");
    SetDebugName(textShader.Get(), "Overlay.TextPS");
    SetDebugName(inputLayout.Get(), "Overlay.InputLayout");
    return true;
}

bool Overlay::ReloadShaders(ID3D11Device* device)
{
    if (device == nullptr || !m_vertexShader)
    {
        return false;
    }
    // all or nothing, as Models::ReloadShaders: one error keeps the old shaders
    ComPtr<ID3D11VertexShader> vertexShader;
    ComPtr<ID3D11PixelShader> pixelShader;
    ComPtr<ID3D11PixelShader> textShader;
    ComPtr<ID3D11InputLayout> inputLayout;
    if (!BuildShaders(device, vertexShader, pixelShader, textShader, inputLayout))
    {
        DL_LOG_WARN("Overlay", "F5: the overlay shader did not compile; the old one stays (the error is above)");
        return false;
    }
    m_vertexShader = vertexShader;
    m_pixelShader = pixelShader;
    m_textShader = textShader;
    m_inputLayout = inputLayout;
    DL_LOG_INFO("Overlay", "F5: the overlay shader is read again");
    return true;
}

bool Overlay::Init(ID3D11Device* device)
{
    Shutdown();
    if (device == nullptr)
    {
        return false;
    }
    if (!BuildShaders(device, m_vertexShader, m_pixelShader, m_textShader, m_inputLayout))
    {
        Shutdown();
        return false;
    }
    HRESULT hr = S_OK;
    {
        D3D11_BUFFER_DESC vb{};
        vb.ByteWidth = static_cast<UINT>(sizeof(OverlayVertex) * OverlayBatch::kMaxVertices);
        vb.Usage = D3D11_USAGE_DYNAMIC;
        vb.BindFlags = D3D11_BIND_VERTEX_BUFFER;
        vb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
        hr = device->CreateBuffer(&vb, nullptr, &m_vertexBuffer);
    }
    if (SUCCEEDED(hr))
    {
        D3D11_BLEND_DESC blend{}; // over: colour * alpha + what is there * (1 - alpha)
        blend.RenderTarget[0].BlendEnable = TRUE;
        blend.RenderTarget[0].SrcBlend = D3D11_BLEND_SRC_ALPHA;
        blend.RenderTarget[0].DestBlend = D3D11_BLEND_INV_SRC_ALPHA;
        blend.RenderTarget[0].BlendOp = D3D11_BLEND_OP_ADD;
        blend.RenderTarget[0].SrcBlendAlpha = D3D11_BLEND_ONE;
        blend.RenderTarget[0].DestBlendAlpha = D3D11_BLEND_INV_SRC_ALPHA;
        blend.RenderTarget[0].BlendOpAlpha = D3D11_BLEND_OP_ADD;
        blend.RenderTarget[0].RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
        hr = device->CreateBlendState(&blend, &m_blendState);
    }
    if (SUCCEEDED(hr))
    {
        D3D11_RASTERIZER_DESC rasterizer{};
        rasterizer.FillMode = D3D11_FILL_SOLID;
        rasterizer.CullMode = D3D11_CULL_NONE; // flat 2D shapes: their winding must never hide them
        rasterizer.DepthClipEnable = TRUE;
        hr = device->CreateRasterizerState(&rasterizer, &m_rasterizerState);
    }
    if (SUCCEEDED(hr))
    {
        D3D11_DEPTH_STENCIL_DESC depth{};
        depth.DepthEnable = FALSE; // over everything, and nothing is written into the depth buffer
        depth.DepthWriteMask = D3D11_DEPTH_WRITE_MASK_ZERO;
        depth.DepthFunc = D3D11_COMPARISON_ALWAYS;
        hr = device->CreateDepthStencilState(&depth, &m_depthState);
    }
    if (SUCCEEDED(hr))
    {
        D3D11_SAMPLER_DESC sampler{};
        // WHY the mips too: a photo of 512 pixels is a card of 80 in a talk; read from its first level alone it would
        // skip five pixels of six and glitter
        sampler.Filter = D3D11_FILTER_MIN_MAG_MIP_LINEAR;
        sampler.AddressU = D3D11_TEXTURE_ADDRESS_CLAMP; // no colour of the far side at an edge
        sampler.AddressV = D3D11_TEXTURE_ADDRESS_CLAMP;
        sampler.AddressW = D3D11_TEXTURE_ADDRESS_CLAMP;
        sampler.ComparisonFunc = D3D11_COMPARISON_NEVER;
        sampler.MaxLOD = D3D11_FLOAT32_MAX;
        hr = device->CreateSamplerState(&sampler, &m_sampler);
    }
    m_files.Init(device);
    if (SUCCEEDED(hr) && m_files.White() == nullptr)
    {
        hr = E_FAIL; // without the white texel no shape and no text would show
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Overlay", "creating the overlay objects failed (0x%08X)", static_cast<unsigned>(hr));
        Shutdown();
        return false;
    }
    // no atlas is no error: the letters are drawn in their dots
    std::vector<float> advances;
    if (std::filesystem::exists(font12::kAtlasPath))
    {
        m_letters = LoadLetters(device);
    }
    if (m_letters)
    {
        std::ifstream list(font12::kAdvancesPath);
        advances = font12::ReadAdvances(list);
        if (advances.empty())
        {
            DL_LOG_WARN("Overlay", "%s is not of the glyphs of this program: the letters are dots (python tools/font/bake.py)", font12::kAdvancesPath);
        }
    }
    OverlayBatch::SetSmooth(advances);
    SetDebugName(m_vertexBuffer.Get(), "Overlay.VB");
    SetDebugName(m_blendState.Get(), "Overlay.Blend");
    SetDebugName(m_rasterizerState.Get(), "Overlay.Rasterizer");
    SetDebugName(m_depthState.Get(), "Overlay.Depth");
    SetDebugName(m_sampler.Get(), "Overlay.Sampler");
    DL_LOG_INFO("Overlay", "ready; the letters are %s", OverlayBatch::Smooth() ? font12::kAtlasPath : "dots");
    return true;
}

void Overlay::Shutdown()
{
    m_pictures.clear();
    m_letters.Reset();
    m_files.Shutdown();
    m_sampler.Reset();
    m_depthState.Reset();
    m_rasterizerState.Reset();
    m_blendState.Reset();
    m_vertexBuffer.Reset();
    m_inputLayout.Reset();
    m_textShader.Reset();
    m_pixelShader.Reset();
    m_vertexShader.Reset();
}

void Overlay::SetPicture(const std::string& name, ID3D11ShaderResourceView* view)
{
    std::erase_if(m_pictures, [&name](const NamedPicture& p) { return p.name == name; });
    if (view != nullptr)
    {
        m_pictures.push_back({name, view});
    }
}

ID3D11ShaderResourceView* Overlay::PictureOf(const std::string& name)
{
    if (name.empty())
    {
        return OverlayBatch::Smooth() ? m_letters.Get() : m_files.White();
    }
    for (const NamedPicture& p : m_pictures)
    {
        if (p.name == name)
        {
            return p.view.Get();
        }
    }
    return m_files.Get(name);
}

void Overlay::Draw(ID3D11DeviceContext* context, const OverlayBatch& batch, int width, int height)
{
    if (context == nullptr || !m_vertexBuffer || batch.Count() <= 0 || width <= 0 || height <= 0)
    {
        return;
    }
    // the texture of every run, looked up before the buffer is filled: the corners of a picture that cannot be read take
    // the colour of the plain card
    const std::vector<OverlayRun>& runs = batch.Runs();
    std::vector<ID3D11ShaderResourceView*> views;
    for (const OverlayRun& run : runs)
    {
        views.push_back(PictureOf(run.picture));
    }
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(context->Map(m_vertexBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped)))
    {
        return;
    }
    // pixels (top left, y down) to clip space (centre, y up); sRGB to linear
    auto* out = static_cast<OverlayVertex*>(mapped.pData);
    const float sx = 2.0f / static_cast<float>(width);
    const float sy = 2.0f / static_cast<float>(height);
    const OverlayVertex* in = batch.Data();
    for (std::size_t k = 0; k < runs.size(); ++k)
    {
        for (int i = runs[k].first; i < runs[k].first + runs[k].count; ++i)
        {
            OverlayColor c = {in[i].r, in[i].g, in[i].b, in[i].a};
            if (views[k] == nullptr)
            {
                c = {kMissingPicture.r, kMissingPicture.g, kMissingPicture.b, in[i].a};
            }
            out[i] = OverlayVertex{in[i].x * sx - 1.0f, 1.0f - in[i].y * sy, SrgbToLinear(c.r), SrgbToLinear(c.g),
                                   SrgbToLinear(c.b),   c.a,                 in[i].u,           in[i].v,
                                   in[i].halo};
        }
    }
    context->Unmap(m_vertexBuffer.Get(), 0);

    const float factor[4] = {0.0f, 0.0f, 0.0f, 0.0f};
    context->OMSetBlendState(m_blendState.Get(), factor, 0xffffffff);
    context->OMSetDepthStencilState(m_depthState.Get(), 0);
    context->RSSetState(m_rasterizerState.Get());
    context->IASetInputLayout(m_inputLayout.Get());
    context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    ID3D11Buffer* vertexBuffer = m_vertexBuffer.Get();
    const UINT stride = sizeof(OverlayVertex);
    const UINT offset = 0;
    context->IASetVertexBuffers(0, 1, &vertexBuffer, &stride, &offset);
    context->VSSetShader(m_vertexShader.Get(), nullptr, 0);
    ID3D11SamplerState* sampler = m_sampler.Get();
    context->PSSetSamplers(0, 1, &sampler);
    for (std::size_t k = 0; k < runs.size(); ++k)
    {
        ID3D11ShaderResourceView* view = views[k] != nullptr ? views[k] : m_files.White();
        context->PSSetShader(runs[k].picture.empty() ? m_textShader.Get() : m_pixelShader.Get(), nullptr, 0);
        context->PSSetShaderResources(0, 1, &view);
        context->Draw(static_cast<UINT>(runs[k].count), static_cast<UINT>(runs[k].first));
    }

    // no picture stays bound: a live photo is a render target when it is drawn again
    ID3D11ShaderResourceView* none = nullptr;
    context->PSSetShaderResources(0, 1, &none);
    // back to the defaults for whatever is drawn next
    context->OMSetBlendState(nullptr, nullptr, 0xffffffff);
    context->OMSetDepthStencilState(nullptr, 0);
    context->RSSetState(nullptr);
}

} // namespace dl
