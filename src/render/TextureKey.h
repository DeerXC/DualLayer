#pragma once

// TextureKey.h - the pure rules of the texture cache (render/TextureCache.h): the key a file is known by, and the
//                length of a chain of mipmaps. No Direct3D, so tests/test_material.cpp checks them without a GPU.
#include <string>

namespace dl
{

/// The key of a texture file in the cache: the path with every '\' turned to '/', a leading "./" dropped and ASCII
/// letters made small. WHY: Windows does not tell "Data\Test\A.png" from "data/test/a.png"; without one key the same
/// file would be read and uploaded twice.
inline std::string TextureKey(const std::string& path)
{
    std::string key;
    key.reserve(path.size());
    for (char c : path)
    {
        if (c == '\\')
        {
            c = '/';
        }
        else if (c >= 'A' && c <= 'Z')
        {
            c = static_cast<char>(c - 'A' + 'a');
        }
        key.push_back(c);
    }
    while (key.size() >= 2 && key[0] == '.' && key[1] == '/')
    {
        key.erase(0, 2);
    }
    return key;
}

/// How many levels a full chain of mipmaps has for a picture of `width` x `height`: the picture, then each level half
/// of the one before (rounded down, never below 1), down to 1 x 1. 256 x 64 has 9 (256, 128, .., 1 on the long side).
/// 0 for an empty picture.
inline unsigned MipCount(unsigned width, unsigned height)
{
    unsigned side = width > height ? width : height;
    unsigned levels = 0;
    while (side > 0)
    {
        ++levels;
        side /= 2;
    }
    return levels;
}

} // namespace dl
