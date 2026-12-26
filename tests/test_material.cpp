// test_material.cpp - tests of the pure rules of textures and materials (no window, no GPU): the key of a file in the
// texture cache and the length of a chain of mipmaps (src/render/TextureKey.h), a material read from an ini section
// (src/render/Material.h).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_material.cpp src/render/Material.cpp src/core/Config.cpp
//       -o test_material
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only material
// What is checked: one file written in two ways (case, slashes, a leading "./") has one key, and two files have two;
// two files of the same bytes have one mark; a full chain of mipmaps goes down to 1 x 1 on the long side, for squares, for long pictures and for sides that are
// not powers of two. A material: every key read; missing keys keep the defaults (white, opaque, 0.5, one side); a
// section with none of the keys, a factor of three or five numbers, an unknown alpha mode and a cutoff outside 0 .. 1
// are refused and leave the material as it was; the file of the test asset reads.
// The pictures of a figure are decoded side by side (src/core/ParallelFor.h): every number is done exactly once and all of them are done
// when it returns, for no piece, one piece, fewer pieces than threads and more, and for a number of threads that the system does not know.
// Returns 1 when a check fails.
#include "check.h"
#include "core/Config.h"
#include "core/ParallelFor.h"
#include "render/Material.h"
#include "render/TextureKey.h"

#include <atomic>
#include <cstdio>
#include <string>
#include <vector>

namespace
{

void TestContentMark()
{
    using dl::ContentMark;
    CHECK(ContentMark("abc") == ContentMark("abc") && !ContentMark("abc").empty());
    CHECK(ContentMark("abc") != ContentMark("abd") && ContentMark("abc") != ContentMark("acb") && ContentMark("abc") != ContentMark("abcc"));
    CHECK(ContentMark("").empty()); // a file that is not there shares nothing
    CHECK(ContentMark("a") == "1:12638187200555641996"); // the FNV-1a sum of "a" as its authors give it
}

void TestTextureKey()
{
    using dl::TextureKey;
    CHECK(TextureKey("data/test/checker.png") == "data/test/checker.png");
    CHECK(TextureKey("Data\\Test\\Checker.PNG") == "data/test/checker.png");
    CHECK(TextureKey("./data/test/checker.png") == "data/test/checker.png");
    CHECK(TextureKey(".\\data\\test\\checker.png") == "data/test/checker.png");
    CHECK(TextureKey("data/test/checker.png") != TextureKey("data/test/leaf.png"));
    CHECK(TextureKey("../art/a.png") == "../art/a.png"); // a step up is kept: it is another folder
    CHECK(TextureKey("").empty());
}

void TestMipCount()
{
    using dl::MipCount;
    CHECK(MipCount(1, 1) == 1);
    CHECK(MipCount(2, 2) == 2);
    CHECK(MipCount(256, 256) == 9);
    CHECK(MipCount(256, 64) == 9);  // the long side decides
    CHECK(MipCount(64, 256) == 9);
    CHECK(MipCount(300, 10) == 9);  // 300, 150, 75, 37, 18, 9, 4, 2, 1
    CHECK(MipCount(4096, 4096) == 13);
    CHECK(MipCount(0, 0) == 0);
}

void TestParallelFor()
{
    for (const unsigned threads : {0u, 1u, 3u, 100u})
    {
        for (const std::size_t count : {std::size_t{0}, std::size_t{1}, std::size_t{2}, std::size_t{1000}})
        {
            std::vector<int> done(count, 0); // each thread writes only its own numbers
            std::atomic<int> all{0};
            dl::ParallelFor(
                count,
                [&](std::size_t i)
                {
                    ++done[i];
                    ++all;
                },
                threads);
            CHECK(all == static_cast<int>(count));
            bool once = true;
            for (const int times : done)
            {
                once = once && times == 1;
            }
            CHECK(once);
        }
    }
}

dl::Config Parse(const char* text)
{
    dl::Config config;
    config.ParseString(text);
    return config;
}

void TestReadMaterial()
{
    using dl::AlphaMode;
    using dl::Material;
    std::string error;
    {
        const dl::Config c = Parse("[leaf]\nbase_color = data/test/leaf.png\nbase_color_factor = 0.5 1 0.25 0.8\n"
                                   "alpha = cutout\nalpha_cutoff = 0.3\ndouble_sided = true\n");
        Material m;
        CHECK(dl::ReadMaterial(c, "leaf", m, error));
        CHECK(m.baseColorTexture == "data/test/leaf.png");
        CHECK(m.baseColorFactor[0] == 0.5f && m.baseColorFactor[1] == 1.0f && m.baseColorFactor[2] == 0.25f &&
              m.baseColorFactor[3] == 0.8f);
        CHECK(m.alphaMode == AlphaMode::Cutout);
        CHECK(m.alphaCutoff == 0.3f);
        CHECK(m.doubleSided);
    }
    {
        const dl::Config c = Parse("[plain]\nbase_color = a.png\n");
        Material m;
        CHECK(dl::ReadMaterial(c, "plain", m, error));
        CHECK(m.baseColorFactor[0] == 1.0f && m.baseColorFactor[3] == 1.0f);
        CHECK(m.alphaMode == AlphaMode::Opaque && m.alphaCutoff == 0.5f && !m.doubleSided);
        CHECK(m.shading == dl::Shading::Town); // the town's light unless the file says otherwise
    }
    {
        const dl::Config c = Parse("[skin]\nshading = face\n");
        Material m;
        CHECK(dl::ReadMaterial(c, "skin", m, error) && m.shading == dl::Shading::Face);
    }
    {
        const dl::Config c = Parse("[white]\nbase_color_factor = 1 0 0 1\n");
        Material m;
        CHECK(dl::ReadMaterial(c, "white", m, error) && m.baseColorTexture.empty()); // no texture: the factor alone
    }
    const char* const bad[] = {
        "[x]\nalpha = opaque\n",                            // (good: the reference for the section name below)
        "[x]\nbase_color_factor = 1 1 1\n",                 // three numbers
        "[x]\nbase_color_factor = 1 1 1 1 1\n",             // five
        "[x]\nbase_color_factor = red\n",                   // not numbers
        "[x]\nalpha = blend\n",                             // not a mode of this engine
        "[x]\nalpha = Cutout\n",                            // the modes are written small
        "[x]\nalpha = cutout\nalpha_cutoff = 1.5\n",       // outside 0 .. 1
        "[x]\nalpha = cutout\nalpha_cutoff = -0.1\n",
        "[x]\nshading = toon\n",                            // not a light of this engine
    };
    for (int i = 0; i < static_cast<int>(sizeof(bad) / sizeof(bad[0])); ++i)
    {
        const dl::Config c = Parse(bad[i]);
        Material m;
        m.alphaCutoff = 0.25f; // a mark: a refused read leaves it
        error.clear();
        const bool ok = dl::ReadMaterial(c, "x", m, error);
        if (i == 0)
        {
            CHECK(ok && error.empty());
            CHECK(!dl::ReadMaterial(c, "y", m, error) && !error.empty()); // a section that is not there
        }
        else
        {
            CHECK(!ok && !error.empty() && m.alphaCutoff == 0.25f);
        }
    }
    AlphaMode mode = AlphaMode::Cutout;
    CHECK(dl::ParseAlphaMode("opaque", mode) && mode == AlphaMode::Opaque);
    CHECK(!dl::ParseAlphaMode("", mode) && mode == AlphaMode::Opaque);
    dl::Shading shading = dl::Shading::Face;
    CHECK(dl::ParseShading("character", shading) && shading == dl::Shading::Character);
    CHECK(!dl::ParseShading("Face", shading) && shading == dl::Shading::Character); // written small, as the modes
    // the file of the test asset (--material-test) is a file of materials this reader takes
    dl::Config file;
    const dl::Config::ParseResult read = file.LoadFile("data/test/materials.ini");
    Material checker, leaf;
    CHECK(read.errors.empty());
    CHECK(dl::ReadMaterial(file, "checker", checker, error) && checker.alphaMode == AlphaMode::Opaque);
    CHECK(dl::ReadMaterial(file, "leaf", leaf, error) && leaf.alphaMode == AlphaMode::Cutout && leaf.doubleSided);
}

} // namespace

int main()
{
    TestTextureKey();
    TestContentMark();
    TestMipCount();
    TestParallelFor();
    TestReadMaterial();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
