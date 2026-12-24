#pragma once

// TextureCache.h - colour textures read from files, each picture once: the base colour of a material
//                  (render/Material.h).
// Reading: render/Image.h (WIC) gives 8-bit RGBA; the bytes are colours as painted, so the texture is
//          R8G8B8A8_UNORM_SRGB: the sampler turns them to linear light before filtering, as the shader works in linear.
//          A texture of numbers (a normal map, a mask) is asked for as linear: R8G8B8A8_UNORM, read as stored.
// Mips:    a full chain, made on the GPU from the first level (GenerateMips). On an _SRGB texture the hardware averages
//          in linear light and writes sRGB again, so a small level keeps the brightness of the big one.
// Lost device: the cache belongs to Models and dies with the device; the new Models reads the files again (they are
//          on disk), so no picture is kept on the CPU.
// Shared:  files of the same bytes share one texture (TextureKey.h ContentMark). WHY: the people come from one program and
//          repeat its eyes, teeth and bodies: 77 pictures in the 199 files of eight people.
// Owns:    the views of the textures (and through them the textures).
// Threading: main thread only (it uploads through the immediate context).
#include <d3d11.h>
#include <wrl/client.h>

#include <string>
#include <vector>

namespace dl
{
struct Image; // render/Image.h

class TextureCache
{
  public:
    void Init(ID3D11Device* device);
    void Shutdown();

    /// The texture of the file `path` (UTF-8, relative to the working folder), read and uploaded the first time it is
    /// asked for. Null when the file is missing or not a picture: the log says so once, and later calls give null
    /// without reading it again. `linear`: the bytes are numbers, not colours (a normal map, the width mask of an
    /// outline), so the sampler must not turn them from sRGB; the same file asked for both ways is read twice.
    ID3D11ShaderResourceView* Get(const std::string& path, bool linear = false);

    /// The file has been written anew: the next Get reads it again.
    void Forget(const std::string& path);

    /// A white texel: what a material without a texture (or with a file that failed) samples, so the shader needs no
    /// branch. Made the first time it is asked for.
    ID3D11ShaderResourceView* White();

  private:
    struct Entry
    {
        std::string key;                                       // TextureKey of the path (render/TextureKey.h)
        std::string mark;                                      // ContentMark of its bytes
        bool linear = false;                                   // UNORM, not UNORM_SRGB
        Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> view; // null: the file could not be made into a texture
    };
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> Load(const std::string& path, bool linear) const;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> Upload(const Image& image, const char* name, bool linear) const;

    Microsoft::WRL::ComPtr<ID3D11Device> m_device;
    // WHY a vector and not a map: a scene has a handful of textures; a linear search over a few keys is as fast and
    // simpler to read
    std::vector<Entry> m_entries;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_white;
};

} // namespace dl
