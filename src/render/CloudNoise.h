// CloudNoise.h - the two tiling 3D noise textures of the layer of cumulus (docs/DESIGN.md 6.3, shaders/sky.hlsli
//                SkyCloudShape), made once at start-up on the CPU, the same bytes on every run (a hash of the lattice, no
//                random state). The method of Schneider's "real-time volumetric cloudscapes" (2015, 2017): the shape of a
//                cloud is read from textures instead of summed from noise in the shader, so the march costs a few texture
//                reads a sample, and the noise can be one that is too dear to sum per pixel (Worley's cells).
// Base:          kBaseSize^3 texels, RGBA. R: Perlin-Worley, a Perlin fbm whose low values are lifted by an inverted
//                Worley fbm (the Worley cells turn the smooth Perlin hills into round heaps: the cauliflower of a
//                cumulus); G, B, A: inverted Worley fbm at rising frequencies, which the shader sums into the low
//                frequencies that erode the Perlin-Worley into separate clouds.
// Detail:        kDetailSize^3 texels, RGBA (A unused). R, G, B: inverted Worley fbm at rising frequencies, read at a
//                small tile, which the shader takes off the edge of a cloud: the billows.
// Tiling:        every noise is periodic over the texture (a cell or lattice point past the edge is the one on the other
//                side), so a wrapped sampler shows no seam.
// Plain data, no Direct3D: the test (tests/test_style.cpp) samples the same bytes on the CPU.
#pragma once

#include <cmath>
#include <cstdint>
#include <vector>

namespace dl
{

constexpr int kCloudBaseSize = 64;   ///< texels along each side of the base texture
constexpr int kCloudDetailSize = 32; ///< texels along each side of the detail texture

namespace cloud_detail
{

// A number of 32 bits from a lattice point (x, y, z) and a seed: the same point always gives the same number.
inline std::uint32_t HashCell(int x, int y, int z, std::uint32_t seed)
{
    std::uint32_t h = seed ^ 0x9e3779b9u;
    for (const int v : {x, y, z})
    {
        h ^= static_cast<std::uint32_t>(v) + 0x7feb352du + (h << 6) + (h >> 2);
        h ^= h >> 16;
        h *= 0x7feb352du;
        h ^= h >> 15;
        h *= 0x846ca68bu;
        h ^= h >> 16;
    }
    return h;
}

// 0 .. 1 from a hash.
inline float Unit(std::uint32_t h)
{
    return static_cast<float>(h >> 8) * (1.0f / 16777216.0f);
}

// `v` wrapped into 0 .. period - 1.
inline int Wrap(int v, int period)
{
    const int r = v % period;
    return r < 0 ? r + period : r;
}

// Inverted Worley noise at (x, y, z) in 0 .. 1 of the tile: `cells` cells along each side, one feature point at a hashed
// place in each; 1 at a feature point, falling with the distance to the nearest (in cells), 0 a cell away. The 27 cells
// round the point's own hold the nearest point.
inline float Worley(float x, float y, float z, int cells, std::uint32_t seed)
{
    const float px = x * static_cast<float>(cells);
    const float py = y * static_cast<float>(cells);
    const float pz = z * static_cast<float>(cells);
    const int ix = static_cast<int>(std::floor(px));
    const int iy = static_cast<int>(std::floor(py));
    const int iz = static_cast<int>(std::floor(pz));
    float best = 1.0e9f;
    for (int dz = -1; dz <= 1; ++dz)
    {
        for (int dy = -1; dy <= 1; ++dy)
        {
            for (int dx = -1; dx <= 1; ++dx)
            {
                const int cx = ix + dx;
                const int cy = iy + dy;
                const int cz = iz + dz;
                const std::uint32_t h = HashCell(Wrap(cx, cells), Wrap(cy, cells), Wrap(cz, cells), seed);
                const float fx = static_cast<float>(cx) + Unit(h) - px;
                const float fy = static_cast<float>(cy) + Unit(h * 0x2c1b3c6du + 1u) - py;
                const float fz = static_cast<float>(cz) + Unit(h * 0x297a2d39u + 2u) - pz;
                const float d2 = fx * fx + fy * fy + fz * fz;
                best = d2 < best ? d2 : best;
            }
        }
    }
    const float d = std::sqrt(best);
    return d < 1.0f ? 1.0f - d : 0.0f;
}

// The gradient of a lattice point of Perlin noise: one of the twelve directions to the middles of the edges of a cube,
// dotted with the offset (x, y, z) from the point.
inline float Gradient(std::uint32_t h, float x, float y, float z)
{
    switch (h % 12u)
    {
    case 0: return x + y;
    case 1: return -x + y;
    case 2: return x - y;
    case 3: return -x - y;
    case 4: return x + z;
    case 5: return -x + z;
    case 6: return x - z;
    case 7: return -x - z;
    case 8: return y + z;
    case 9: return -y + z;
    case 10: return y - z;
    default: return -y - z;
    }
}

// Perlin's gradient noise at (x, y, z) in 0 .. 1 of the tile, `cells` lattice cells along each side (wrapped); about
// -1 .. 1, 0 at every lattice point. The quintic fade 6t^5 - 15t^4 + 10t^3 has no kink at a cell's face.
inline float Perlin(float x, float y, float z, int cells, std::uint32_t seed)
{
    const float px = x * static_cast<float>(cells);
    const float py = y * static_cast<float>(cells);
    const float pz = z * static_cast<float>(cells);
    const int ix = static_cast<int>(std::floor(px));
    const int iy = static_cast<int>(std::floor(py));
    const int iz = static_cast<int>(std::floor(pz));
    const float fx = px - static_cast<float>(ix);
    const float fy = py - static_cast<float>(iy);
    const float fz = pz - static_cast<float>(iz);
    const auto fade = [](float t) { return t * t * t * (t * (t * 6.0f - 15.0f) + 10.0f); };
    const auto lerp = [](float a, float b, float t) { return a + (b - a) * t; };
    float corner[8];
    for (int i = 0; i < 8; ++i)
    {
        const int ox = i & 1;
        const int oy = (i >> 1) & 1;
        const int oz = (i >> 2) & 1;
        const std::uint32_t h = HashCell(Wrap(ix + ox, cells), Wrap(iy + oy, cells), Wrap(iz + oz, cells), seed);
        corner[i] = Gradient(h, fx - static_cast<float>(ox), fy - static_cast<float>(oy), fz - static_cast<float>(oz));
    }
    const float u = fade(fx);
    const float v = fade(fy);
    const float w = fade(fz);
    const float a = lerp(lerp(corner[0], corner[1], u), lerp(corner[2], corner[3], u), v);
    const float b = lerp(lerp(corner[4], corner[5], u), lerp(corner[6], corner[7], u), v);
    return lerp(a, b, w);
}

// `octaves` octaves of Perlin from `cells` cells, each twice as fine and half as strong, into about 0 .. 1.
inline float PerlinFbm(float x, float y, float z, int cells, int octaves, std::uint32_t seed)
{
    float n = 0.0f;
    float amplitude = 1.0f;
    float sum = 0.0f;
    for (int i = 0; i < octaves; ++i)
    {
        n += amplitude * Perlin(x, y, z, cells << i, seed + static_cast<std::uint32_t>(i));
        sum += amplitude;
        amplitude *= 0.5f;
    }
    return 0.5f + 0.5f * (n / sum);
}

// Four channels of floats as bytes, each channel stretched from its own lowest to its highest value over the texture to 0 .. 255:
// a sum of noises spends only the middle of its range (Worley octaves rarely all peak together), and a byte texture of that would
// keep few steps of it and leave the shader's remaps a narrow band to cut.
inline std::vector<std::uint8_t> Stretched(const std::vector<float>& values)
{
    float lo[4] = {1.0e9f, 1.0e9f, 1.0e9f, 1.0e9f};
    float hi[4] = {-1.0e9f, -1.0e9f, -1.0e9f, -1.0e9f};
    for (std::size_t i = 0; i < values.size(); ++i)
    {
        const std::size_t c = i % 4;
        lo[c] = values[i] < lo[c] ? values[i] : lo[c];
        hi[c] = values[i] > hi[c] ? values[i] : hi[c];
    }
    std::vector<std::uint8_t> out(values.size());
    for (std::size_t i = 0; i < values.size(); ++i)
    {
        const std::size_t c = i % 4;
        const float span = hi[c] - lo[c];
        const float v = span > 0.0f ? (values[i] - lo[c]) / span : 0.0f;
        out[i] = static_cast<std::uint8_t>(v * 255.0f + 0.5f);
    }
    return out;
}

} // namespace cloud_detail

/// The base texture: kCloudBaseSize^3 texels of four bytes (R, G, B, A), x fastest, then y, then z.
inline std::vector<std::uint8_t> MakeCloudBase()
{
    using namespace cloud_detail;
    const int n = kCloudBaseSize;
    std::vector<float> out(static_cast<std::size_t>(n) * n * n * 4);
    for (int z = 0; z < n; ++z)
    {
        for (int y = 0; y < n; ++y)
        {
            for (int x = 0; x < n; ++x)
            {
                // the middle of the texel, as the sampler reads it
                const float u = (static_cast<float>(x) + 0.5f) / static_cast<float>(n);
                const float v = (static_cast<float>(y) + 0.5f) / static_cast<float>(n);
                const float w = (static_cast<float>(z) + 0.5f) / static_cast<float>(n);
                const float w4 = Worley(u, v, w, 4, 11u);
                const float w8 = Worley(u, v, w, 8, 12u);
                const float w16 = Worley(u, v, w, 16, 13u);
                const float w32 = Worley(u, v, w, 32, 14u);
                const float worleyFbm = 0.625f * w4 + 0.25f * w8 + 0.125f * w16;
                const float perlin = PerlinFbm(u, v, w, 4, 3, 21u);
                // Perlin-Worley: the Perlin fbm remapped from 0 .. 1 into worleyFbm .. 1 (where the Worley fbm is high,
                // in the middle of a cell, the Perlin is lifted: round heaps)
                const float perlinWorley = worleyFbm + perlin * (1.0f - worleyFbm);
                const std::size_t i = ((static_cast<std::size_t>(z) * n + y) * n + x) * 4;
                out[i + 0] = perlinWorley;
                out[i + 1] = worleyFbm;
                out[i + 2] = 0.625f * w8 + 0.25f * w16 + 0.125f * w32;
                out[i + 3] = 0.625f * w16 + 0.375f * w32;
            }
        }
    }
    return Stretched(out);
}

/// The detail texture: kCloudDetailSize^3 texels of four bytes (R, G, B; A 255), x fastest, then y, then z.
inline std::vector<std::uint8_t> MakeCloudDetail()
{
    using namespace cloud_detail;
    const int n = kCloudDetailSize;
    std::vector<float> out(static_cast<std::size_t>(n) * n * n * 4);
    for (int z = 0; z < n; ++z)
    {
        for (int y = 0; y < n; ++y)
        {
            for (int x = 0; x < n; ++x)
            {
                const float u = (static_cast<float>(x) + 0.5f) / static_cast<float>(n);
                const float v = (static_cast<float>(y) + 0.5f) / static_cast<float>(n);
                const float w = (static_cast<float>(z) + 0.5f) / static_cast<float>(n);
                const float w4 = Worley(u, v, w, 4, 31u);
                const float w8 = Worley(u, v, w, 8, 32u);
                const float w16 = Worley(u, v, w, 16, 33u);
                const std::size_t i = ((static_cast<std::size_t>(z) * n + y) * n + x) * 4;
                out[i + 0] = 0.625f * w4 + 0.25f * w8 + 0.125f * w16;
                out[i + 1] = 0.625f * w8 + 0.375f * w16;
                out[i + 2] = w16;
                out[i + 3] = 1.0f;
            }
        }
    }
    return Stretched(out);
}

} // namespace dl
