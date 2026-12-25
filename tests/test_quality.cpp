// test_quality.cpp - the low-quality switch (src/render/QualitySettings.h, docs/DESIGN.md 11).
// Build and run (from the repository root):
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_quality.cpp src/core/Config.cpp -o test_quality
// Checks:
//   1. high, a missing key and an unknown word leave the numbers of [render] as they are
//   2. low draws half of the pixels, lowers the samples and the grass and leaves out the mirror of the wet ground; what is lower already stays
//   3. the shipped config is high; a side of the picture is never without a pixel
#include "check.h"
#include "render/QualitySettings.h"

#include <cstdio>
#include <string>

namespace
{

dl::QualitySettings Read(const std::string& lines)
{
    dl::Config config;
    config.ParseString("[render]\n" + lines);
    return dl::ReadQuality(config);
}

void TestHigh()
{
    for (const char* word : {"", "quality = high\n", "quality = middle\n"})
    {
        const dl::QualitySettings q = Read(std::string(word) + "msaa = 8\ngrass_quality = 0.75\n");
        CHECK(q.scale == 1.0f && q.samples == 8 && q.grass == 0.75f && q.wetMirror && q.depthOfField);
    }
}

void TestLow()
{
    const dl::QualitySettings q = Read("quality = low\nmsaa = 4\ngrass_quality = 1.0\n");
    CHECK(q.samples == dl::kLowSamples && q.grass == dl::kLowGrass && !q.wetMirror && !q.depthOfField);
    const float pixels = dl::ScaledPixels(1920.0f, q.scale) * dl::ScaledPixels(1080.0f, q.scale);
    CHECK(std::fabs(pixels / (1920.0f * 1080.0f) - 0.5f) < 0.01f);
    const dl::QualitySettings lower = Read("quality = low\nmsaa = 1\ngrass_quality = 0\n");
    CHECK(lower.samples == 1 && lower.grass == 0.0f);
}

void TestReal()
{
    dl::Config shipped;
    CHECK(shipped.LoadFile("config/default.ini").errors.empty());
    CHECK(shipped.GetString("render", "quality", "") == "high" && dl::ReadQuality(shipped).scale == 1.0f);
    CHECK(dl::ScaledPixels(1.0f, 0.5f) == 1.0f && dl::ScaledPixels(0.0f, 0.5f) == 1.0f && dl::ScaledPixels(1600.0f, 1.0f) == 1600.0f);
}

} // namespace

int main()
{
    TestHigh();
    TestLow();
    TestReal();
    std::printf("quality: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
