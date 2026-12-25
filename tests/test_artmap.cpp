// test_artmap.cpp - the reader of the town's occlusion map (src/render/ArtMap.h, docs/ARCHITECTURE.md, Hand-made art).
// Build and run (from the repository root):
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_artmap.cpp -o test_artmap
// Checks:
//   1. the levels of a map lie one after another from the header to the end of the file, each of its own rows of blocks
//   2. a file that is cut short, too long, of another format, of a side that is no whole block or without every mip is refused
//   3. a file that is not there is refused with its path
#include "check.h"
#include "render/ArtMap.h"

#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

namespace
{

std::vector<std::uint8_t> File(std::uint32_t width, std::uint32_t height, std::uint32_t mips, std::size_t blocks)
{
    std::vector<std::uint8_t> f(128 + blocks * 8);
    const auto put = [&f](std::size_t at, std::uint32_t v) { std::memcpy(f.data() + at, &v, sizeof(v)); };
    std::memcpy(f.data(), "DDS ", 4);
    std::memcpy(f.data() + 84, "BC4U", 4);
    put(4, 124);
    put(12, height);
    put(16, width);
    put(28, mips);
    return f;
}

bool Refused(std::vector<std::uint8_t> file)
{
    dl::ArtMap map;
    std::string error;
    return !dl::ParseArtMap(std::move(file), map, error) && map.Empty() && !error.empty();
}

void TestLevels()
{
    // 16 x 8, 8 x 4, 4 x 2, 2 x 1, 1 x 1: 8, 2, 1, 1 and 1 blocks
    dl::ArtMap map;
    std::string error;
    CHECK(dl::ParseArtMap(File(16, 8, 5, 13), map, error) && error.empty());
    CHECK(map.width == 16 && map.height == 8 && map.levels.size() == 5);
    const std::size_t at[5] = {128, 192, 208, 216, 224};
    const std::uint32_t row[5] = {32, 16, 8, 8, 8};
    for (std::size_t i = 0; i < map.levels.size() && i < 5; ++i)
    {
        CHECK(map.levels[i].at == at[i] && map.levels[i].rowBytes == row[i]);
    }
}

void TestRefused()
{
    CHECK(Refused({}));
    CHECK(Refused(File(16, 8, 5, 12))); // cut short
    CHECK(Refused(File(16, 8, 5, 14))); // more than its levels
    CHECK(Refused(File(16, 8, 1, 13))); // a header without the mips
    CHECK(Refused(File(18, 8, 5, 13)));
    CHECK(Refused(File(0, 0, 1, 0)));
    CHECK(Refused(File(1u << 20, 1u << 20, 21, 0)));
    std::vector<std::uint8_t> other = File(16, 8, 5, 13);
    std::memcpy(other.data() + 84, "DXT1", 4);
    CHECK(Refused(other));
    dl::ArtMap map;
    std::string error;
    CHECK(!dl::ReadArtMap("data/no_such_map.dds", map, error) && map.Empty() && error.find("no_such_map") != std::string::npos);
}

} // namespace

int main()
{
    TestLevels();
    TestRefused();
    std::printf("artmap: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
