// TextureCache.cpp - colour textures read from files, each picture once (render/TextureCache.h).
#include "render/TextureCache.h"

#include "core/Log.h"
#include "core/ParallelFor.h"
#include "render/GpuDebug.h"
#include "render/TextureKey.h"

#include <algorithm>
#include <fstream>
#include <iterator>

using Microsoft::WRL::ComPtr;

namespace dl
{

namespace
{

std::string MarkOfFile(const std::string& path)
{
    std::ifstream file(path, std::ios::binary);
    return ContentMark(std::string(std::istreambuf_iterator<char>(file), std::istreambuf_iterator<char>()));
}

} // namespace

void TextureCache::Init(ID3D11Device* device)
{
    m_device = device;
    m_entries.clear();
}

void TextureCache::Shutdown()
{
    m_entries.clear();
    m_ready.clear();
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
    const auto ready = std::find_if(m_ready.begin(), m_ready.end(), [&](const Ready& r) { return r.key == key; });
    entry.mark = ready != m_ready.end() ? ready->mark : MarkOfFile(path);
    const auto same = std::find_if(m_entries.begin(), m_entries.end(),
                                   [&](const Entry& e) { return e.view && !e.mark.empty() && e.mark == entry.mark && e.linear == linear; });
    entry.view = same != m_entries.end() ? same->view : Load(path, entry.mark, linear);
    m_entries.push_back(entry);
    return m_entries.back().view.Get();
}

void TextureCache::Prepare(const std::vector<std::string>& paths)
{
    m_ready.clear();
    for (const std::string& path : paths)
    {
        const std::string key = TextureKey(path);
        const auto isIt = [&](const auto& known) { return known.key == key; };
        if (std::none_of(m_entries.begin(), m_entries.end(), isIt) && std::none_of(m_ready.begin(), m_ready.end(), isIt))
        {
            m_ready.push_back({path, key, {}, {}});
        }
    }
    ParallelFor(m_ready.size(), [this](std::size_t i) { m_ready[i].mark = MarkOfFile(m_ready[i].path); });
    std::vector<Ready*> first; // one of each content
    for (Ready& ready : m_ready)
    {
        const auto same = [&](const auto& known) { return known.mark == ready.mark; };
        if (!ready.mark.empty() && std::none_of(m_entries.begin(), m_entries.end(), same) &&
            std::none_of(first.begin(), first.end(), [&](const Ready* r) { return same(*r); }))
        {
            first.push_back(&ready);
        }
    }
    ParallelFor(first.size(),
                [&first](std::size_t i)
                {
                    std::string unsaid; // Load reads a file that failed once more and says why
                    ReadImage(first[i]->path.c_str(), first[i]->image, unsaid);
                });
}

void TextureCache::Forget(const std::string& path)
{
    const std::string key = TextureKey(path);
    std::erase_if(m_ready, [&](const Ready& ready) { return ready.key == key; });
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

ComPtr<ID3D11ShaderResourceView> TextureCache::Load(const std::string& path, const std::string& mark, bool linear) const
{
    // by the content, not the path: Prepare decodes one file of several that are the same
    const auto ready = std::find_if(m_ready.begin(), m_ready.end(), [&](const Ready& r) { return !r.image.Empty() && r.mark == mark; });
    if (ready != m_ready.end())
    {
        return Upload(ready->image, path.c_str(), linear);
    }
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
