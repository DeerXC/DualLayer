#pragma once

// TextureCache.h - colour textures read from files, each picture once: the base colour of a material
//                  (render/Material.h).
// Reading: render/Image.h (WIC) gives 8-bit RGBA; the bytes are colours as painted, so the texture is
//          R8G8B8A8_UNORM_SRGB: the sampler turns them to linear light before filtering, as the shader works in linear.
//          A texture of numbers (a normal map, a mask) is R8G8B8A8_UNORM, read as stored; one of which the shader reads the red alone (the
//          drawn shade of a face) is R8_UNORM, a quarter of the memory. WHY at load: the pictures of the figures stay as they are baked.
// Mips:    a full chain, made on the GPU from the first level (GenerateMips). On an _SRGB texture the hardware averages
//          in linear light and writes sRGB again, so a small level keeps the brightness of the big one.
// Packed:  the colour pictures of a figure go to the GPU in blocks (render/BlockColour.h), a quarter of the memory. WHY at load and not into files
//          baked beside the PNGs: it takes less time than decoding the PNG, on the same threads, and a second kind of file would
//          have to be kept in step with the pictures. A picture that loses too much stays as it is, and so do numbers and small pictures.
// Lost device: the cache belongs to Models and dies with the device; the new Models reads the files again (they are
//          on disk), so no picture is kept on the CPU.
// Shared:  files of the same bytes share one texture (TextureKey.h ContentMark). WHY: the people come from one program and
//          repeat its eyes, teeth and bodies: 77 pictures in the 199 files of eight people.
// Owns:    the views of the textures (and through them the textures).
// Prepare: the pictures of all the people are read, decoded and packed on several threads before they are asked for one by one. Decoding
//          a PNG takes far longer than its upload, and no picture waits for another. WHY all the people at once: with one figure at a time each
//          waits for its largest picture, and most threads for that one. What was made is kept until the next Prepare (an empty one frees it).
// Threading: main thread only (it uploads through the immediate context); Prepare starts threads of its own and waits for them.
#include <d3d11.h>
#include <wrl/client.h>

#include "render/BlockColour.h"
#include "render/Image.h"

#include <memory>
#include <string>
#include <vector>

namespace dl
{
/// What the bytes of a picture are.
enum class Texels
{
    Colours, ///< sRGB: the sampler turns them to linear light
    Numbers, ///< as stored
    Red      ///< as stored, and of the four numbers the red alone: the others read 0, the alpha 1
};

class TextureCache
{
  public:
    void Init(ID3D11Device* device);
    void Shutdown();

    /// The texture of the file `path` (UTF-8, relative to the working folder), read and uploaded the first time it is
    /// asked for. Null when the file is missing or not a picture: the log says so once, and later calls give null
    /// without reading it again. The same file asked for as two kinds of `texels` is read twice.
    ID3D11ShaderResourceView* Get(const std::string& path, Texels texels = Texels::Colours);

    /// A picture that Get will be asked for.
    struct Wanted
    {
        std::string path;
        Texels texels = Texels::Colours; ///< as Get's
    };
    /// Reads, decodes and packs the files side by side, for the calls of Get that follow. Files that are missing, that the cache
    /// has already or that hold the same bytes as another are not decoded; Get says what is wrong with a missing one, as without this.
    void Prepare(const std::vector<Wanted>& files);

    /// The file has been written anew: the next Get reads it again.
    void Forget(const std::string& path);

    /// The texture leaves the video memory and its blocks stay in the main memory, until Get is asked for its file again. Call it before the
    /// next Prepare after the one that made it, the first time; later calls need no Prepare. Whoever borrowed `view` must not use it any
    /// more. A texture that no Prepare made stays. Returns the bytes let go.
    std::size_t PutAway(ID3D11ShaderResourceView* view);

    /// A white texel: what a material without a texture (or with a file that failed) samples, so the shader needs no
    /// branch. Made the first time it is asked for.
    ID3D11ShaderResourceView* White();

  private:
    struct Ready;
    struct Entry
    {
        std::string key;                                       // TextureKey of the path (render/TextureKey.h)
        std::string mark;                                      // ContentMark of its bytes
        Texels texels = Texels::Colours;
        Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> view; // null: the file could not be made into a texture, or it is put away
        std::shared_ptr<const Ready> kept;                     // what it goes up from again (PutAway); null: it was never put away
    };
    struct Ready
    {
        std::string path;
        std::string key;
        std::string mark; // empty: the file could not be read
        Texels texels = Texels::Colours;
        Image image;                                // no pixels: not decoded, or packed
        std::vector<std::vector<blocks::Block>> packed; // [level]: the picture and its mipmaps in blocks; empty: goes up as it is
    };
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> Load(const std::string& path, const std::string& mark, Texels texels) const;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> Upload(const Image& image, const char* name, Texels texels) const;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> UploadPacked(const Ready& ready) const;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> UploadReady(const Ready& ready) const;

    Microsoft::WRL::ComPtr<ID3D11Device> m_device;
    // WHY a vector and not a map: a scene has a handful of textures; a linear search over a few keys is as fast and
    // simpler to read
    std::vector<Entry> m_entries;
    std::vector<Ready> m_ready; // of the last Prepare
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_white;
};

} // namespace dl
