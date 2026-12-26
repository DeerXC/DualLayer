// BlockColour.cpp - pictures of colour packed in BC7 blocks (render/BlockColour.h).
#include "render/BlockColour.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <emmintrin.h>

namespace dl::blocks
{

namespace
{

using Colour = __m128; // RGBA in one register, 0 .. 255: each step below is one instruction for the four channels

constexpr int kLast = 15;                                                                             // the last of the 16 places on a line
constexpr int kPlaces[kLast + 1] = {0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64}; // in 64ths, given by the format

Colour Scaled(Colour colour, float by)
{
    return _mm_mul_ps(colour, _mm_set1_ps(by));
}

Colour Within(Colour colour, float most)
{
    return _mm_min_ps(_mm_max_ps(colour, _mm_setzero_ps()), _mm_set1_ps(most));
}

float Dot(Colour a, Colour b)
{
    const Colour product = _mm_mul_ps(a, b);
    const Colour pairs = _mm_add_ps(product, _mm_movehl_ps(product, product));                          // r + b, g + a
    return _mm_cvtss_f32(_mm_add_ss(pairs, _mm_shuffle_ps(pairs, pairs, _MM_SHUFFLE(1, 1, 1, 1)))); // the two of them
}

/// An end of the line as the block holds it: 7 bits a channel and the low bit they share.
struct End
{
    __m128i high; ///< 0 .. 127
    int low = 0;

    Colour Value() const
    {
        return _mm_cvtepi32_ps(_mm_add_epi32(_mm_slli_epi32(high, 1), _mm_set1_epi32(low)));
    }
};

/// The end nearest to `colour`. `opaque`: the alpha must be 255, which only a low bit of 1 can say.
End Nearest(Colour colour, bool opaque)
{
    End ends[2];
    float miss[2];
    for (int low = opaque ? 1 : 0; low < 2; ++low)
    {
        const Colour half = Scaled(_mm_sub_ps(colour, _mm_set1_ps(static_cast<float>(low))), 0.5f);
        ends[low].high = _mm_cvtps_epi32(Within(half, 127.0f)); // to the nearest whole number
        ends[low].low = low;
        const Colour d = _mm_sub_ps(colour, ends[low].Value());
        miss[low] = Dot(d, d);
    }
    return opaque || miss[1] <= miss[0] ? ends[1] : ends[0];
}

/// A line and the place of every pixel on it; `error` the sum of the squares of what the pixels miss by.
struct Line
{
    End from;
    End to;
    std::array<int, 16> place{};
    float error = 0.0f;
};

/// The line from `a` to `b` in the steps of the format.
Line Settle(const std::array<Colour, 16>& pixels, Colour a, Colour b, bool opaque)
{
    Line line;
    line.from = Nearest(a, opaque);
    line.to = Nearest(b, opaque);
    const Colour start = line.from.Value();
    const Colour way = _mm_sub_ps(line.to.Value(), start);
    Colour palette[kLast + 1];
    for (int k = 0; k <= kLast; ++k)
    {
        const Colour exact = _mm_add_ps(start, Scaled(way, static_cast<float>(kPlaces[k]) / 64.0f));
        palette[k] = _mm_cvtepi32_ps(_mm_cvttps_epi32(_mm_add_ps(exact, _mm_set1_ps(0.5f)))); // the format rounds a half up
    }
    const float length = Dot(way, way);
    const float scale = length > 0.0f ? static_cast<float>(kLast) / length : 0.0f;
    for (std::size_t i = 0; i < 16; ++i)
    {
        const float along = Dot(_mm_sub_ps(pixels[i], start), way) * scale;
        line.place[i] = std::clamp(static_cast<int>(along + 0.5f), 0, kLast); // the places are even to within a 64th: the nearest one
        const Colour d = _mm_sub_ps(pixels[i], palette[line.place[i]]);
        line.error += Dot(d, d);
    }
    return line;
}

/// The ends that miss the pixels least while each keeps its place on `line` (least squares: two equations a channel). False when all pixels are
/// at one place, which leaves the other end open.
bool Refine(const std::array<Colour, 16>& pixels, const Line& line, Colour& a, Colour& b)
{
    float aa = 0.0f;
    float ab = 0.0f;
    float bb = 0.0f;
    Colour ap = _mm_setzero_ps();
    Colour bp = _mm_setzero_ps();
    for (std::size_t i = 0; i < 16; ++i)
    {
        const float t = static_cast<float>(kPlaces[line.place[i]]) / 64.0f;
        aa += (1.0f - t) * (1.0f - t);
        ab += (1.0f - t) * t;
        bb += t * t;
        ap = _mm_add_ps(ap, Scaled(pixels[i], 1.0f - t));
        bp = _mm_add_ps(bp, Scaled(pixels[i], t));
    }
    const float whole = aa * bb - ab * ab;
    if (whole < 1.0e-4f)
    {
        return false;
    }
    a = Within(Scaled(_mm_sub_ps(Scaled(ap, bb), Scaled(bp, ab)), 1.0f / whole), 255.0f);
    b = Within(Scaled(_mm_sub_ps(Scaled(bp, aa), Scaled(ap, ab)), 1.0f / whole), 255.0f);
    return true;
}

/// Writes numbers of a few bits one after another, the lowest bit first.
struct Bits
{
    Block* block;
    int at = 0;

    void Put(int value, int count)
    {
        for (int k = 0; k < count; ++k, ++at)
        {
            (*block)[static_cast<std::size_t>(at / 8)] |= static_cast<std::uint8_t>(((value >> k) & 1) << (at % 8));
        }
    }
};

Block Write(Line line)
{
    if (line.place[0] > kLast / 2) // the first pixel has 3 bits: the line is turned round when it lies on the far half
    {
        std::swap(line.from, line.to);
        for (int& place : line.place)
        {
            place = kLast - place;
        }
    }
    Block block{};
    Bits bits{&block};
    bits.Put(1 << 6, 7); // mode 6: six zeros, then a one
    alignas(16) int from[4];
    alignas(16) int to[4];
    _mm_store_si128(reinterpret_cast<__m128i*>(from), line.from.high);
    _mm_store_si128(reinterpret_cast<__m128i*>(to), line.to.high);
    for (std::size_t c = 0; c < 4; ++c)
    {
        bits.Put(from[c], 7);
        bits.Put(to[c], 7);
    }
    bits.Put(line.from.low, 1);
    bits.Put(line.to.low, 1);
    for (std::size_t i = 0; i < 16; ++i)
    {
        bits.Put(line.place[i], i == 0 ? 3 : 4);
    }
    return block;
}

/// The 4 x 4 pixels of `image` whose first is (x, y); past an edge the last pixel is repeated.
Pixels Cut(const Image& image, std::uint32_t x, std::uint32_t y)
{
    Pixels out;
    for (std::uint32_t j = 0; j < 4; ++j)
    {
        for (std::uint32_t i = 0; i < 4; ++i)
        {
            const std::size_t from = 4 * (static_cast<std::size_t>(std::min(y + j, image.height - 1)) * image.width + std::min(x + i, image.width - 1));
            std::copy_n(&image.rgba[from], 4, &out[4 * (4 * j + i)]);
        }
    }
    return out;
}

} // namespace

Block Encode(const Pixels& pixels, double& error)
{
    std::array<Colour, 16> colours;
    Colour mean = _mm_setzero_ps();
    bool opaque = true;
    for (std::size_t i = 0; i < 16; ++i)
    {
        const std::uint8_t* p = &pixels[4 * i];
        colours[i] = _mm_setr_ps(p[0], p[1], p[2], p[3]);
        mean = _mm_add_ps(mean, Scaled(colours[i], 1.0f / 16.0f));
        opaque = opaque && p[3] == 255;
    }
    // the direction the colours spread in is the longest axis of their covariance. The covariance applied to a guess turns it toward that axis: the sum
    // over the pixels of (p - mean) times its dot with the guess. The first guess is the way to the pixel furthest from the mean
    Colour axis = _mm_setzero_ps();
    float furthest = 0.0f;
    for (const Colour p : colours)
    {
        const Colour d = _mm_sub_ps(p, mean);
        if (Dot(d, d) > furthest)
        {
            furthest = Dot(d, d);
            axis = d;
        }
    }
    for (int round = 0; round < 3 && furthest > 0.0f; ++round)
    {
        Colour next = _mm_setzero_ps();
        for (const Colour p : colours)
        {
            const Colour d = _mm_sub_ps(p, mean);
            next = _mm_add_ps(next, Scaled(d, Dot(d, axis)));
        }
        axis = Scaled(next, 1.0f / std::sqrt(std::max(Dot(next, next), 1.0e-12f)));
    }
    float low = 0.0f;
    float high = 0.0f;
    for (const Colour p : colours)
    {
        const float along = Dot(_mm_sub_ps(p, mean), axis);
        low = std::min(low, along);
        high = std::max(high, along);
    }
    Colour a = Within(_mm_add_ps(mean, Scaled(axis, low)), 255.0f);
    Colour b = Within(_mm_add_ps(mean, Scaled(axis, high)), 255.0f);
    Line best = Settle(colours, a, b, opaque);
    if (best.error > 0.0f && Refine(colours, best, a, b))
    {
        const Line finer = Settle(colours, a, b, opaque);
        best = finer.error < best.error ? finer : best;
    }
    error += static_cast<double>(best.error);
    return Write(best);
}

Packed Encode(const Image& image)
{
    Packed out;
    out.blocks.reserve(static_cast<std::size_t>((image.width + 3) / 4) * ((image.height + 3) / 4));
    double error = 0.0;
    Pixels before{};
    double missed = 0.0; // by the block before
    for (std::uint32_t y = 0; y < image.height; y += 4)
    {
        for (std::uint32_t x = 0; x < image.width; x += 4)
        {
            const Pixels pixels = Cut(image, x, y);
            if (!out.blocks.empty() && pixels == before)
            {
                out.blocks.push_back(Block(out.blocks.back())); // two of three blocks of a figure's pictures: the bare ground between the pieces
            }
            else
            {
                missed = 0.0;
                out.blocks.push_back(Encode(pixels, missed));
                before = pixels;
            }
            error += missed;
        }
    }
    const double mean = error / (64.0 * static_cast<double>(std::max<std::size_t>(out.blocks.size(), 1)));
    out.decibels = mean > 0.0 ? std::min(10.0 * std::log10(255.0 * 255.0 / mean), 99.0) : 99.0;
    return out;
}

Image Smaller(const Image& image, bool linear)
{
    // sRGB to linear light by a table of its 256 bytes, and back by one of 4096 steps of the square root of the light, fine enough in the dark
    struct Tables
    {
        std::array<float, 256> light;
        std::array<std::uint8_t, 4097> byte;
        Tables()
        {
            for (std::size_t i = 0; i < light.size(); ++i)
            {
                const float v = static_cast<float>(i) / 255.0f;
                light[i] = v <= 0.04045f ? v / 12.92f : std::pow((v + 0.055f) / 1.055f, 2.4f);
            }
            for (std::size_t i = 0; i < byte.size(); ++i)
            {
                const float root = static_cast<float>(i) / 4096.0f;
                const float v = root * root;
                const float s = v <= 0.0031308f ? v * 12.92f : 1.055f * std::pow(v, 1.0f / 2.4f) - 0.055f;
                byte[i] = static_cast<std::uint8_t>(s * 255.0f + 0.5f);
            }
        }
    };
    static const Tables tables;
    Image out;
    out.width = std::max(image.width / 2, 1u);
    out.height = std::max(image.height / 2, 1u);
    out.rgba.resize(static_cast<std::size_t>(out.width) * out.height * 4);
    for (std::uint32_t y = 0; y < out.height; ++y)
    {
        for (std::uint32_t x = 0; x < out.width; ++x)
        {
            const std::uint8_t* four[4];
            for (std::uint32_t k = 0; k < 4; ++k)
            {
                const std::uint32_t px = std::min(2 * x + (k & 1), image.width - 1);
                const std::uint32_t py = std::min(2 * y + (k >> 1), image.height - 1);
                four[k] = &image.rgba[4 * (static_cast<std::size_t>(py) * image.width + px)];
            }
            for (std::size_t c = 0; c < 4; ++c)
            {
                std::uint8_t& to = out.rgba[4 * (static_cast<std::size_t>(y) * out.width + x) + c];
                if (linear || c == 3)
                {
                    to = static_cast<std::uint8_t>((four[0][c] + four[1][c] + four[2][c] + four[3][c] + 2) / 4);
                    continue;
                }
                const float light = 0.25f * (tables.light[four[0][c]] + tables.light[four[1][c]] + tables.light[four[2][c]] + tables.light[four[3][c]]);
                to = tables.byte[static_cast<std::size_t>(std::sqrt(light) * 4096.0f + 0.5f)];
            }
        }
    }
    return out;
}

} // namespace dl::blocks
