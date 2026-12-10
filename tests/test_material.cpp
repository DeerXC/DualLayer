// test_material.cpp - tests of the pure rules of textures (no window, no GPU): the key of a file in the texture cache
// and the length of a chain of mipmaps (src/render/TextureKey.h).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_material.cpp -o test_material
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only material
// What is checked: one file written in two ways (case, slashes, a leading "./") has one key, and two files have two;
// a full chain of mipmaps goes down to 1 x 1 on the long side, for squares, for long pictures and for sides that are
// not powers of two.
// Returns 1 when a check fails.
#include "check.h"
#include "render/TextureKey.h"

#include <cstdio>

namespace
{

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

} // namespace

int main()
{
    TestTextureKey();
    TestMipCount();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
