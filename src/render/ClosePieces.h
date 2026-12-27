#pragma once

// ClosePieces.h - reads data/close.dlc, the meshes of the things that are seen from close by (docs/DESIGN.md 6.14; art/close/bake.py
//                 writes it and says the format: KEEP IN SYNC). The game needs no names: the town file says which mesh a part of a look is.
// Plain C++, no Direct3D: tested without a window (tests/test_things.cpp).
#include "render/ByteReader.h"
#include "render/MeshData.h"

#include <cstdint>
#include <cstring>
#include <fstream>
#include <iterator>
#include <string>
#include <utility>
#include <vector>

namespace dl
{

inline constexpr std::uint32_t kMostPieceVertices = 200000; ///< of one mesh: more is a broken file

/// Every mesh of `path` in its order into `out`. False, and why in `error`, when the file is not whole; `out` is then empty.
inline bool ReadClosePieces(const std::string& path, std::vector<MeshData>& out, std::string& error)
{
    out.clear();
    std::ifstream file(path, std::ios::binary);
    const std::vector<std::uint8_t> bytes{std::istreambuf_iterator<char>(file), std::istreambuf_iterator<char>()};
    ByteReader r{bytes};
    char magic[4] = {};
    r.Raw(magic, sizeof(magic));
    std::vector<MeshData> read;
    bool right = r.ok && std::memcmp(magic, "DLC1", 4) == 0;
    const std::uint32_t pieces = r.U32();
    for (std::uint32_t p = 0; right && r.ok && p < pieces; ++p)
    {
        (void)r.Text(24);
        const std::uint32_t runs = r.U32();
        for (std::uint32_t k = 0; right && r.ok && k < runs; ++k)
        {
            float colour[3];
            r.Raw(colour, sizeof(colour));
            const std::uint32_t vertices = r.U32();
            const std::uint32_t triangles = r.U32();
            right = r.ok && vertices > 0 && vertices <= kMostPieceVertices && triangles > 0 && triangles <= 2 * kMostPieceVertices;
            if (!right)
            {
                break;
            }
            MeshData mesh;
            mesh.vertices.resize(vertices);
            mesh.indices.resize(3 * static_cast<std::size_t>(triangles));
            r.Raw(mesh.vertices.data(), vertices * sizeof(MeshVertex));
            r.Raw(mesh.indices.data(), mesh.indices.size() * sizeof(std::uint32_t));
            for (const std::uint32_t index : mesh.indices)
            {
                right = right && index < vertices;
            }
            read.push_back(std::move(mesh));
        }
    }
    if (!right || !r.ok || r.at != bytes.size() || read.empty())
    {
        error = path + ": not a whole file of art/close/bake.py";
        return false;
    }
    out = std::move(read);
    return true;
}

} // namespace dl
