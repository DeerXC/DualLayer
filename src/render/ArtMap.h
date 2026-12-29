#pragma once

// ArtMap.h - a map of values of the hand-made town as the map tool writes it (tools/map/town/dds.py): a DDS file of one channel, compressed to BC4 (the
//            occlusion map), or of two, BC5 (the maps of the sculpted rock), with every mip down to 1 x 1.
// File:      "DDS ", a header of 124 bytes, then the levels from the largest down, nothing between them: blocks of 4 x 4 texels, 8 bytes for each channel,
//            row by row. The bytes go to the GPU as they lie in the file.
// Refused:   any other DDS, and one whose size is not that of its levels: Direct3D would read past the end of a file that is cut short.
// Plain C++, no Direct3D: tested without a window (tests/test_artmap.cpp).
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <string>
#include <utility>
#include <vector>

namespace dl
{

struct ArtMap
{
    /// One mip: where its blocks begin in `file`, and the bytes of a row of blocks.
    struct Level
    {
        std::size_t at = 0;
        std::uint32_t rowBytes = 0;
    };

    std::uint32_t width = 0;
    std::uint32_t height = 0;
    std::uint32_t channels = 1; // 1: BC4, 2: BC5
    std::vector<Level> levels;
    std::vector<std::uint8_t> file;

    bool Empty() const
    {
        return levels.empty();
    }
};

/// Finds the levels in the bytes of a file, which `out` keeps. False, with `error` saying why, for what the map tool did not write.
inline bool ParseArtMap(std::vector<std::uint8_t> bytes, ArtMap& out, std::string& error)
{
    constexpr std::size_t kHeader = 128;      // the magic word and the header
    constexpr std::uint32_t kMaxSide = 16384; // what Direct3D 11 takes
    out = ArtMap{};
    const auto at = [&bytes](std::size_t place)
    {
        std::uint32_t v = 0;
        std::memcpy(&v, bytes.data() + place, sizeof(v)); // little-endian, as the file
        return v;
    };
    if (bytes.size() < kHeader || std::memcmp(bytes.data(), "DDS ", 4) != 0 || at(4) != 124 || (std::memcmp(bytes.data() + 84, "BC4U", 4) != 0 && std::memcmp(bytes.data() + 84, "BC5U", 4) != 0))
    {
        error = "not a BC4 or BC5 map of the map tool";
        return false;
    }
    ArtMap map;
    map.channels = bytes[86] == '5' ? 2 : 1;
    map.height = at(12);
    map.width = at(16);
    if (map.width == 0 || map.height == 0 || map.width > kMaxSide || map.height > kMaxSide || map.width % 4 != 0 || map.height % 4 != 0)
    {
        error = "the sides of the map are not whole blocks";
        return false;
    }
    std::size_t end = kHeader;
    for (std::uint32_t w = map.width, h = map.height;; w = std::max(1u, w / 2), h = std::max(1u, h / 2))
    {
        const std::uint32_t row = (w + 3) / 4 * 8 * map.channels;
        map.levels.push_back({end, row});
        end += static_cast<std::size_t>(row) * ((h + 3) / 4);
        if (w == 1 && h == 1)
        {
            break;
        }
    }
    if (at(28) != map.levels.size() || bytes.size() != end)
    {
        error = "the map is cut short, or has not every mip";
        return false;
    }
    map.file = std::move(bytes);
    out = std::move(map);
    return true;
}

/// Reads the map at `path` (relative to the working folder).
inline bool ReadArtMap(const char* path, ArtMap& out, std::string& error)
{
    out = ArtMap{};
    std::ifstream file(path, std::ios::binary | std::ios::ate);
    if (!file)
    {
        error = std::string("cannot open ") + path;
        return false;
    }
    std::vector<std::uint8_t> bytes(static_cast<std::size_t>(file.tellg()));
    file.seekg(0);
    if (!file.read(reinterpret_cast<char*>(bytes.data()), static_cast<std::streamsize>(bytes.size())))
    {
        error = std::string("cannot read ") + path;
        return false;
    }
    if (!ParseArtMap(std::move(bytes), out, error))
    {
        error = std::string(path) + ": " + error;
        return false;
    }
    return true;
}

} // namespace dl
