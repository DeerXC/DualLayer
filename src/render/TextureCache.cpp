// TextureCache.cpp - colour textures read from files, each picture once (render/TextureCache.h).
#include "render/TextureCache.h"

#include "core/Log.h"
#include "render/GpuDebug.h"
#include "render/Image.h"
#include "render/TextureKey.h"

#include <algorithm>
#include <fstream>
#include <iterator>

using Microsoft::WRL::ComPtr;

namespace dl
{

void TextureCache::Init(ID3D11Device* device)
{
    m_device = device;
    m_entries.clear();
}

void TextureCache::Shutdown()
{
    m_entries.clear();
    m_white.Reset();
    m_device.Reset();
}

ID3D11ShaderResourceView* TextureCache::Get(const std::string& path, bool linear)
{
    const std::string key = TextureKey(path);
    for (const Entry& entry : m_entries)
    {
        if (entry.key == key && entry.linear == linear)
        {
            return entry.view.Get();
        }
    }
    Entry entry;
    entry.key = key;
    entry.linear = linear;
    std::ifstream file(path, std::ios::binary);
    entry.mark = ContentMark(std::string(std::istreambuf_iterator<char>(file), std::istreambuf_iterator<char>()));
    const auto same = std::find_if(m_entries.begin(), m_entries.end(),
                                   [&](const Entry& e) { return e.view && !e.mark.empty() && e.mark == entry.mark && e.linear == linear; });
    entry.view = same != m_entries.end() ? same->view : Load(path, linear);
    m_entries.push_back(entry);
    return m_entries.back().view.Get();
}

void TextureCache::Forget(const std::string& path)
{
    const std::string key = TextureKey(path);
    std::erase_if(m_entries, [&](const Entry& entry) { return entry.key == key; });
}

ID3D11ShaderResourceView* TextureCache::White()
{
    if (!m_white)
    {
        Image white;
        white.width = 1;
        white.height = 1;
        white.rgba = {255, 255, 255, 255};
        m_white = Upload(white, "Textures.White", false);
    }
    return m_white.Get();
}

ComPtr<ID3D11ShaderResourceView> TextureCache::Load(const std::string& path, bool linear) const
{
    Image image;
    std::string error;
    if (!ReadImage(path.c_str(), image, error))
    {
        DL_LOG_ERROR("Textures", "%s: %s", path.c_str(), error.c_str());
        return nullptr;
    }
    return Upload(image, path.c_str(), linear);
}

// The picture as an sRGB texture (linear: a plain UNORM one) with a full chain of mipmaps.
ComPtr<ID3D11ShaderResourceView> TextureCache::Upload(const Image& image, const char* name, bool linear) const
{
    if (!m_device || image.Empty())
    {
        return nullptr;
    }
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width = image.width;
    desc.Height = image.height;
    desc.MipLevels = MipCount(image.width, image.height);
    desc.ArraySize = 1;
    desc.Format = linear ? DXGI_FORMAT_R8G8B8A8_UNORM : DXGI_FORMAT_R8G8B8A8_UNORM_SRGB;
    desc.SampleDesc.Count = 1;
    desc.Usage = D3D11_USAGE_DEFAULT;
    // GenerateMips draws each level from the one above it, so the texture must also be a render target
    desc.BindFlags = D3D11_BIND_SHADER_RESOURCE | D3D11_BIND_RENDER_TARGET;
    desc.MiscFlags = D3D11_RESOURCE_MISC_GENERATE_MIPS;
    ComPtr<ID3D11Texture2D> texture;
    HRESULT hr = m_device->CreateTexture2D(&desc, nullptr, &texture);
    ComPtr<ID3D11ShaderResourceView> view;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(texture.Get(), nullptr, &view);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Textures", "%s (%u x %u) could not be made (0x%08X)", name, image.width, image.height,
                     static_cast<unsigned>(hr));
        return nullptr;
    }
    ComPtr<ID3D11DeviceContext> context;
    m_device->GetImmediateContext(&context);
    context->UpdateSubresource(texture.Get(), 0, nullptr, image.rgba.data(), image.width * 4, 0); // the first level
    context->GenerateMips(view.Get());                                                             // the rest from it
    SetDebugName(texture.Get(), name);
    DL_LOG_INFO("Textures", "%s: %u x %u, %u mips", name, image.width, image.height, desc.MipLevels);
    return view;
}

} // namespace dl
