// BlockColour.h - pictures of colour packed for the GPU in blocks of 4 x 4 pixels (BC7), a quarter of the memory of 8-bit RGBA.
// Format:   a block is 128 bits. BC7 has eight ways of writing one; this writes mode 6 alone: two colours of RGBA, 7 bits a channel and one low
//           bit shared by the four, and for each pixel 4 bits that say where on the line from the one colour to the other it lies.
//           WHY mode 6 alone: the clothes, skin and hair of the figures are smooth, so the 16 pixels of a block nearly always lie along one
//           line. The other modes split a block into two or three lines; they help where three colours meet, at ten times the code and time.
// Method:   the line through the colours of a block (their mean and the direction they spread in), its ends where the outermost pixels fall,
//           then the ends moved once to the least sum of squares for the places the pixels took.
// Loss:     told by Packed::decibels; render/TextureCache.cpp keeps a picture as it is when the loss would show.
// Mips:     Smaller halves a picture in linear light, as the GPU's GenerateMips does for an sRGB texture.
// Plain C++ without Windows or Direct3D (tests/test_blocks.cpp).
#pragma once

#include "render/Image.h"

#include <array>
#include <cstdint>
#include <vector>

namespace dl::blocks
{

using Block = std::array<std::uint8_t, 16>;    ///< 128 bits, the first bit the lowest of the first byte
using Pixels = std::array<std::uint8_t, 64>;   ///< 4 x 4 pixels of RGBA, row by row

/// The block that comes nearest to `pixels`; `error` grows by the sum of the squares of what its 64 bytes miss by.
Block Encode(const Pixels& pixels, double& error);

struct Packed
{
    std::vector<Block> blocks; ///< row by row
    double decibels = 0.0;     ///< the peak signal to noise ratio against the picture: the higher the nearer (one step in every byte is 48); 99 for exact blocks
};

/// The whole picture. Past an edge that is no multiple of 4 (a small mip) its last pixels are repeated.
Packed Encode(const Image& image);

/// The next level of a chain of mipmaps: every pixel the mean of 2 x 2. `linear`: the bytes are numbers; else sRGB colours, whose mean is taken in
/// linear light (the alpha as it is).
Image Smaller(const Image& image, bool linear);

} // namespace dl::blocks
