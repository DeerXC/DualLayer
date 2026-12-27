// TextureCache.cpp - colour textures read from files, each picture once (render/TextureCache.h).
#include "render/TextureCache.h"

#include "core/Log.h"
#include "core/ParallelFor.h"
#include "render/GpuDebug.h"
#include "render/TextureKey.h"

#include <algorithm>
#include <fstream>
#include <iterator>
#include <utility>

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

constexpr double kLeastDecibels = 46.0;    // TUNE: cloth, skin and hair lie at 46 to 54; the irises, whose loss shows first in a close picture, below
constexpr std::uint32_t kLeastSide = 128;  // below it a picture is not worth packing: under 64 KB

/// The picture and all its mipmaps in blocks; none when it is small, when its sides are no multiple of 4 or when the blocks would show.
std::vector<std::vector<blocks::Block>> PackLevels(const Image& image)
{
    std::vector<std::vector<blocks::Block>> levels;
    if ((std::min)(image.width, image.height) < kLeastSide || image.width % 4 != 0 || image.height % 4 != 0)
    {
        return levels;
    }
    blocks::Packed first = blocks::Encode(image);
    if (first.decibels < kLeastDecibels)
    {
        return levels;
    }
    levels.push_back(std::move(first.blocks));
    Image level = blocks::Smaller(image, false);
    while (levels.size() < MipCount(image.width, image.height))
    {
        levels.push_back(blocks::Encode(level).blocks);
        level = blocks::Smaller(level, false);
    }
    return levels;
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

ID3D11ShaderResourceView* TextureCache::Get(const std::string& path, Texels texels)
{
    const std::string key = TextureKey(path);
    for (Entry& entry : m_entries)
    {
        if (entry.key == key && entry.texels == texels)
        {
            if (!entry.view && entry.kept)
            {
                const auto same = std::find_if(m_entries.begin(), m_entries.end(), [&](const Entry& e) { return e.view && e.mark == entry.mark && e.texels == texels; });
                entry.view = same != m_entries.end() ? same->view : UploadReady(*entry.kept);
            }
            return entry.view.Get();
        }
    }
    Entry entry;
    entry.key = key;
    entry.texels = texels;
    const auto ready = std::find_if(m_ready.begin(), m_ready.end(), [&](const Ready& r) { return r.key == key; });
    entry.mark = ready != m_ready.end() ? ready->mark : MarkOfFile(path);
    const auto same = std::find_if(m_entries.begin(), m_entries.end(),
                                   [&](const Entry& e) { return e.view && !e.mark.empty() && e.mark == entry.mark && e.texels == texels; });
    entry.view = same != m_entries.end() ? same->view : Load(path, entry.mark, texels);
    m_entries.push_back(entry);
    return m_entries.back().view.Get();
}

void TextureCache::Prepare(const std::vector<Wanted>& files)
{
    m_ready.clear();
    for (const Wanted& file : files)
    {
        const std::string key = TextureKey(file.path);
        const auto isIt = [&](const auto& known) { return known.key == key && known.texels == file.texels; };
        if (std::none_of(m_entries.begin(), m_entries.end(), isIt) && std::none_of(m_ready.begin(), m_ready.end(), isIt))
        {
            m_ready.push_back({file.path, key, {}, file.texels, {}, {}});
        }
    }
    ParallelFor(m_ready.size(), [this](std::size_t i) { m_ready[i].mark = MarkOfFile(m_ready[i].path); });
    std::vector<Ready*> first; // one of each content
    for (Ready& ready : m_ready)
    {
        const auto same = [&](const auto& known) { return known.mark == ready.mark && known.texels == ready.texels; };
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
                    Image& image = first[i]->image;
                    if (ReadImage(first[i]->path.c_str(), image, unsaid) && first[i]->texels == Texels::Colours)
                    {
                        first[i]->packed = PackLevels(image);
                    }
                    if (!first[i]->packed.empty())
                    {
                        std::vector<std::uint8_t>().swap(image.rgba); // the pictures of all the people wait here together: only the blocks do
                    }
                });
}

std::size_t TextureCache::PutAway(ID3D11ShaderResourceView* view)
{
    const auto one = std::find_if(m_entries.begin(), m_entries.end(), [&](const Entry& e) { return view != nullptr && e.view.Get() == view; });
    if (one == m_entries.end())
    {
        return 0;
    }
    const auto alike = [&](const auto& known) { return known.mark == one->mark && known.texels == one->texels; };
    std::shared_ptr<const Ready> kept;
    const auto before = std::find_if(m_entries.begin(), m_entries.end(), [&](const Entry& e) { return e.kept && alike(e); });
    const auto ready = std::find_if(m_ready.begin(), m_ready.end(), [&](const Ready& r) { return (!r.image.Empty() || !r.packed.empty()) && alike(r); });
    if (before != m_entries.end())
    {
        kept = before->kept;
    }
    else if (ready != m_ready.end())
    {
        kept = std::make_shared<const Ready>(*ready);
    }
    else
    {
        return 0;
    }
    std::size_t bytes = kept->image.rgba.size() / (kept->texels == Texels::Red ? 4 : 1) * 4 / 3; // with its mipmaps
    for (const std::vector<blocks::Block>& level : kept->packed)
    {
        bytes += level.size() * sizeof(blocks::Block);
    }
    for (Entry& entry : m_entries)
    {
        if (entry.view.Get() == view)
        {
            entry.kept = kept;
            entry.view.Reset();
        }
    }
    return bytes;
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
        m_white = Upload(white, "Textures.White", Texels::Colours);
    }
    return m_white.Get();
}

ComPtr<ID3D11ShaderResourceView> TextureCache::Load(const std::string& path, const std::string& mark, Texels texels) const
{
    // by the content, not the path: Prepare decodes one file of several that are the same
    const auto ready = std::find_if(m_ready.begin(), m_ready.end(), [&](const Ready& r) { return (!r.image.Empty() || !r.packed.empty()) && r.mark == mark && r.texels == texels; });
    if (ready != m_ready.end())
    {
        return UploadReady(*ready);
    }
    Image image;
    std::string error;
    if (!ReadImage(path.c_str(), image, error))
    {
        DL_LOG_ERROR("Textures", "%s: %s", path.c_str(), error.c_str());
        return nullptr;
    }
    return Upload(image, path.c_str(), texels);
}

ComPtr<ID3D11ShaderResourceView> TextureCache::UploadReady(const Ready& ready) const
{
    return ready.packed.empty() ? Upload(ready.image, ready.path.c_str(), ready.texels) : UploadPacked(ready);
}

// The picture as an sRGB texture (numbers: a plain UNORM one, of the red alone one byte a texel) with a full chain of mipmaps.
ComPtr<ID3D11ShaderResourceView> TextureCache::Upload(const Image& image, const char* name, Texels texels) const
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
    desc.Format = texels == Texels::Colours   ? DXGI_FORMAT_R8G8B8A8_UNORM_SRGB
                  : texels == Texels::Numbers ? DXGI_FORMAT_R8G8B8A8_UNORM
                                              : DXGI_FORMAT_R8_UNORM;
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
    std::vector<std::uint8_t> red;
    for (std::size_t i = 0; texels == Texels::Red && i < image.rgba.size(); i += 4)
    {
        red.push_back(image.rgba[i]);
    }
    const bool one = !red.empty();
    context->UpdateSubresource(texture.Get(), 0, nullptr, one ? red.data() : image.rgba.data(), image.width * (one ? 1 : 4), 0); // the first level
    context->GenerateMips(view.Get());                                                             // the rest from it
    SetDebugName(texture.Get(), name);
    DL_LOG_INFO("Textures", "%s: %u x %u%s, %u mips", name, image.width, image.height, one ? " in one channel" : "", desc.MipLevels);
    return view;
}

// The blocks as an sRGB texture: every level comes from the processor, as the GPU cannot draw into blocks.
ComPtr<ID3D11ShaderResourceView> TextureCache::UploadPacked(const Ready& ready) const
{
    std::vector<D3D11_SUBRESOURCE_DATA> levels;
    for (std::size_t k = 0; k < ready.packed.size(); ++k)
    {
        const UINT width = (std::max)(ready.image.width >> k, 1u);
        levels.push_back({ready.packed[k].data(), (width + 3) / 4 * static_cast<UINT>(sizeof(blocks::Block)), 0});
    }
    const CD3D11_TEXTURE2D_DESC desc(DXGI_FORMAT_BC7_UNORM_SRGB, ready.image.width, ready.image.height, 1, static_cast<UINT>(levels.size()),
                                     D3D11_BIND_SHADER_RESOURCE, D3D11_USAGE_IMMUTABLE);
    ComPtr<ID3D11Texture2D> texture;
    ComPtr<ID3D11ShaderResourceView> view;
    HRESULT hr = m_device ? m_device->CreateTexture2D(&desc, levels.data(), &texture) : E_POINTER;
    if (SUCCEEDED(hr))
    {
        hr = m_device->CreateShaderResourceView(texture.Get(), nullptr, &view);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Textures", "%s (%u x %u) could not be made (0x%08X)", ready.path.c_str(), desc.Width, desc.Height, static_cast<unsigned>(hr));
        return nullptr;
    }
    SetDebugName(texture.Get(), ready.path.c_str());
    DL_LOG_INFO("Textures", "%s: %u x %u in blocks, %u mips", ready.path.c_str(), desc.Width, desc.Height, desc.MipLevels);
    return view;
}

} // namespace dl
