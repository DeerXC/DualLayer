// test_blocks.cpp - tests of the pictures packed in blocks (src/render/BlockColour.h): no window, no GPU.
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_blocks.cpp src/render/BlockColour.cpp -o test_blocks
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only blocks
// What is checked: a reader of the format, written here from its description and not from the code that writes, gives the pixels back: one colour to
// within one step, a slope from one colour to another to within three, an opaque block opaque to the bit; the error that is told is the error that is there;
// a picture whose sides are no multiple of 4 has a block for the rest. The next mip of a black and white check is the grey of half the light (188, or one step less), of
// numbers the plain mean (128); a long picture ends at 1 x 1.
// Returns 1 when a check fails.
#include "check.h"
#include "render/BlockColour.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>

namespace
{

using dl::blocks::Block;
using dl::blocks::Pixels;

int Take(const Block& block, int& at, int count)
{
    int value = 0;
    for (int k = 0; k < count; ++k, ++at)
    {
        value |= ((block[static_cast<std::size_t>(at / 8)] >> (at % 8)) & 1) << k;
    }
    return value;
}

/// The 16 pixels of a block of mode 6, as the graphics card reads them; false for another mode.
bool Read(const Block& block, Pixels& out)
{
    const int weights[16] = {0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64};
    int at = 0;
    if (Take(block, at, 7) != 64)
    {
        return false;
    }
    int ends[2][4];
    for (int c = 0; c < 4; ++c)
    {
        ends[0][c] = Take(block, at, 7) << 1;
        ends[1][c] = Take(block, at, 7) << 1;
    }
    for (auto& end : ends)
    {
        const int low = Take(block, at, 1);
        for (int& channel : end)
        {
            channel |= low;
        }
    }
    for (std::size_t i = 0; i < 16; ++i)
    {
        const int w = weights[Take(block, at, i == 0 ? 3 : 4)];
        for (std::size_t c = 0; c < 4; ++c)
        {
            out[4 * i + c] = static_cast<std::uint8_t>(((64 - w) * ends[0][c] + w * ends[1][c] + 32) / 64);
        }
    }
    return at == 128;
}

/// Packs, reads back and gives the largest miss of a byte; -1 when the block cannot be read or the error told is another one.
int WorstMiss(const Pixels& pixels)
{
    double told = 0.0;
    Pixels back{};
    if (!Read(dl::blocks::Encode(pixels, told), back))
    {
        return -1;
    }
    int worst = 0;
    double sum = 0.0;
    for (std::size_t k = 0; k < pixels.size(); ++k)
    {
        const int d = std::abs(static_cast<int>(pixels[k]) - static_cast<int>(back[k]));
        worst = std::max(worst, d);
        sum += d * d;
    }
    return std::fabs(sum - told) < 0.5 ? worst : -1;
}

void TestOneColour()
{
    int worst = 0;
    for (int v = 0; v < 256; ++v)
    {
        Pixels pixels;
        for (std::size_t i = 0; i < 16; ++i)
        {
            pixels[4 * i] = static_cast<std::uint8_t>(v);
            pixels[4 * i + 1] = static_cast<std::uint8_t>(255 - v);
            pixels[4 * i + 2] = 90;
            pixels[4 * i + 3] = 255;
        }
        const int miss = WorstMiss(pixels);
        CHECK(miss >= 0);
        worst = std::max(worst, miss);
    }
    CHECK(worst <= 1);
}

void TestSlope()
{
    for (const bool turned : {false, true}) // the first pixel on the near half of the line and on the far one
    {
        Pixels pixels;
        for (std::size_t i = 0; i < 16; ++i)
        {
            const int t = static_cast<int>(turned ? 15 - i : i);
            pixels[4 * i] = static_cast<std::uint8_t>(20 + 14 * t);
            pixels[4 * i + 1] = static_cast<std::uint8_t>(200 - 9 * t);
            pixels[4 * i + 2] = static_cast<std::uint8_t>(60 + 3 * t);
            pixels[4 * i + 3] = static_cast<std::uint8_t>(17 * t);
        }
        const int miss = WorstMiss(pixels);
        CHECK(miss >= 0 && miss <= 3);
    }
}

void TestOpaque()
{
    Pixels pixels;
    for (std::size_t k = 0; k < pixels.size(); ++k)
    {
        pixels[k] = k % 4 == 3 ? 255 : static_cast<std::uint8_t>(k * 97 % 251); // colours without order
    }
    double error = 0.0;
    Pixels back{};
    CHECK(Read(dl::blocks::Encode(pixels, error), back));
    for (std::size_t i = 0; i < 16; ++i)
    {
        CHECK(back[4 * i + 3] == 255);
    }
}

dl::Image Check(std::uint32_t width, std::uint32_t height)
{
    dl::Image image;
    image.width = width;
    image.height = height;
    for (std::uint32_t y = 0; y < height; ++y)
    {
        for (std::uint32_t x = 0; x < width; ++x)
        {
            const std::uint8_t v = (x + y) % 2 == 0 ? 255 : 0;
            image.rgba.insert(image.rgba.end(), {v, v, v, 255});
        }
    }
    return image;
}

void TestPicture()
{
    const dl::blocks::Packed packed = dl::blocks::Encode(Check(10, 6));
    CHECK(packed.blocks.size() == 3 * 2);
    CHECK(packed.decibels > 45.0); // black, white and alpha 255: exact but for the low bit that black shares with its alpha
}

void TestSmaller()
{
    const dl::Image light = dl::blocks::Smaller(Check(8, 4), false);
    CHECK(light.width == 4 && light.height == 2 && light.rgba.size() == 32);
    CHECK(light.rgba[0] >= 187 && light.rgba[0] <= 188 && light.rgba[3] == 255);
    CHECK(dl::blocks::Smaller(Check(8, 4), true).rgba[0] == 128);
    dl::Image image = Check(8, 1);
    for (int k = 0; k < 3; ++k)
    {
        image = dl::blocks::Smaller(image, false);
    }
    CHECK(image.width == 1 && image.height == 1 && image.rgba.size() == 4);
}

} // namespace

int main()
{
    TestOneColour();
    TestSlope();
    TestOpaque();
    TestPicture();
    TestSmaller();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
