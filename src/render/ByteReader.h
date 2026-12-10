#pragma once

// ByteReader.h - reads the little-endian values of a cooked file one after another (render/SkinModel.cpp reads a .dls,
//                render/SkinClip.cpp a .dla). Plain C++: no Direct3D.
#include "render/SkinModel.h"

#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

namespace dl
{

/// Reads little-endian values one after another; `ok` turns false at the first read past the end.
struct ByteReader
{
    const std::vector<std::uint8_t>& bytes;
    std::size_t at = 0;
    bool ok = true;

    void Raw(void* out, std::size_t size)
    {
        if (!ok || bytes.size() - at < size)
        {
            ok = false;
            std::memset(out, 0, size);
            return;
        }
        std::memcpy(out, bytes.data() + at, size); // the game runs on little-endian x64, as the file is written
        at += size;
    }
    std::uint32_t U32()
    {
        std::uint32_t v = 0;
        Raw(&v, sizeof(v));
        return v;
    }
    float F32()
    {
        float v = 0;
        Raw(&v, sizeof(v));
        return v;
    }
    std::string Text(std::size_t size)
    {
        std::string s(size, '\0');
        Raw(s.data(), size);
        s.resize(std::strlen(s.c_str())); // up to the first zero
        return s;
    }
    Affine Matrix()
    {
        Affine a;
        Raw(a.m, sizeof(a.m));
        return a;
    }
};

} // namespace dl
