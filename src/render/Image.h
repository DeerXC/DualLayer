#pragma once

// Image.h - a picture read from a file into memory, for a texture: the occlusion map (render/ModelsMeshes.cpp SetArtMap), the
//           pictures of the overlay and the materials (render/TextureCache.h), the photo of the ending.
// Reading: WIC (the Windows Imaging Component, part of Windows: no third-party code) decodes PNG, JPEG, BMP and the
//          rest, and converts any of them to 8-bit RGBA; the bytes are copied as they are in the file, with no colour
//          conversion. Whether they are colours (sRGB) or values (linear, as an occlusion map) is the texture's format,
//          decided where the texture is made.
// Writing: WIC again, to PNG, the bytes as they are (the frame capture of --shot, Device::ReadBackBuffer).
// Owns:    the pixels (a plain vector: nothing of Direct3D, so a picture survives a lost device and is uploaded again).
#include <cstdint>
#include <string>
#include <vector>

namespace dl
{

struct Image
{
    std::uint32_t width = 0;
    std::uint32_t height = 0;
    std::vector<std::uint8_t> rgba; ///< width * height * 4 bytes, row by row from the top

    bool Empty() const
    {
        return rgba.empty();
    }
};

/// Reads `path` (UTF-8, relative to the working folder) into `out` as 8-bit RGBA. False, with `error` saying why, when
/// the file is missing or not a picture WIC knows.
bool ReadImage(const char* path, Image& out, std::string& error);

/// Writes `image` to `path` (UTF-8) as an 8-bit RGBA PNG. False, with `error` saying why, when it cannot.
bool WriteImage(const char* path, const Image& image, std::string& error);

} // namespace dl
