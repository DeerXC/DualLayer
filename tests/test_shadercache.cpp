// test_shadercache.cpp - tests of render/ShaderCache.h: what gives a compiled shader another key, and which files of the
// cache are taken for a miss.
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_shadercache.cpp src/render/ShaderCache.cpp -o test_shadercache
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only shadercache
#include "check.h"
#include "render/ShaderCache.h"

#include <chrono>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

namespace fs = std::filesystem;
namespace cache = dl::shadercache;

namespace
{

void Write(const fs::path& path, const std::string& text)
{
    std::ofstream(path, std::ios::binary | std::ios::trunc) << text;
}

std::uint64_t KeyOf(const std::string& shader, const cache::Request& request)
{
    std::vector<cache::Source> sources;
    CHECK(cache::ReadSources(shader, sources));
    return cache::CacheKey(sources, request);
}

const cache::Request kRequest{"PSMain", "ps_5_0", 0x8800u, "10.0.1.1"};

// A shader of three files: the shader includes a.hlsli, which includes parts/b.hlsli, which includes a.hlsli again.
std::string MakeShader(const fs::path& folder)
{
    fs::create_directories(folder / "parts");
    Write(folder / "s.hlsl", "// #include \"note.hlsli\"\n#include \"a.hlsli\"\r\nfloat4 PSMain() : SV_Target { return A; }\n");
    Write(folder / "a.hlsli", "  # include \"parts/b.hlsli\" // the constant\nstatic const float4 A = B;\n");
    Write(folder / "parts" / "b.hlsli", "#include \"../a.hlsli\"\nstatic const float4 B = 1.0;\n");
    return (folder / "s.hlsl").generic_string();
}

void TestSources(const fs::path& folder)
{
    const std::string shader = MakeShader(folder);
    std::vector<cache::Source> sources;
    CHECK(cache::ReadSources(shader, sources));
    CHECK(sources.size() == 3); // each file once, the round of a and b closed, the note in a comment not taken
    CHECK(sources.size() == 3 && sources[0].path == shader && fs::path(sources[1].path).filename() == "a.hlsli" &&
          fs::path(sources[2].path).filename() == "b.hlsli");
    CHECK(!cache::ReadSources((folder / "none.hlsl").generic_string(), sources) && sources.empty());
    CHECK(cache::IncludedPath("shaders/smaa.hlsl", "../third_party/smaa/SMAA.hlsl") == "third_party/smaa/SMAA.hlsl");
    CHECK(cache::IncludedPath("shaders/models.hlsl", "sky.hlsli") == "shaders/sky.hlsli");
}

// Every file of the shader, and everything asked of the compiler, is part of the key.
void TestKey(const fs::path& folder)
{
    const std::string shader = MakeShader(folder);
    const std::uint64_t key = KeyOf(shader, kRequest);
    CHECK(KeyOf(shader, kRequest) == key);

    for (const char* name : {"s.hlsl", "a.hlsli", "parts/b.hlsli"})
    {
        std::string text;
        {
            std::ifstream file(folder / name, std::ios::binary);
            text.assign(std::istreambuf_iterator<char>(file), std::istreambuf_iterator<char>());
        }
        Write(folder / name, text + " ");
        CHECK(KeyOf(shader, kRequest) != key); // one more space in it: another key
        Write(folder / name, text);
        CHECK(KeyOf(shader, kRequest) == key); // the old text again: the old key, its bytecode is right again
    }

    cache::Request other = kRequest;
    other.flags ^= 1u;
    CHECK(KeyOf(shader, other) != key);
    other = kRequest;
    other.entry = "PSSky";
    CHECK(KeyOf(shader, other) != key);
    other = kRequest;
    other.target = "ps_5_1";
    CHECK(KeyOf(shader, other) != key);
    other = kRequest;
    other.compiler = "10.0.1.2";
    CHECK(KeyOf(shader, other) != key);

    // a file missing under an include: another key once it is there
    fs::remove(folder / "parts" / "b.hlsli");
    CHECK(KeyOf(shader, kRequest) != key);

    // the same letters shared out otherwise between two fields or two files
    CHECK(cache::CacheKey({{"a", "bc"}}, kRequest) != cache::CacheKey({{"ab", "c"}}, kRequest));
}

void TestEntry(const fs::path& folder)
{
    const std::string path = (folder / "cache").generic_string();
    const cache::Entry entry{{0x44, 0x58, 0x42, 0x43, 0, 1, 2, 255}, "s.hlsl(3,1): warning X3571: pow"};
    cache::Entry read;
    CHECK(!cache::Load(path, 7, read)); // no folder yet
    CHECK(cache::Store(path, 7, entry, 1));
    CHECK(cache::Load(path, 7, read) && read.bytecode == entry.bytecode && read.warnings == entry.warnings);
    CHECK(!cache::Load(path, 8, read));
    CHECK(std::distance(fs::directory_iterator(path), fs::directory_iterator()) == 1); // no temporary file left

    const std::vector<unsigned char> bytes = cache::Pack(7, entry);
    CHECK(cache::Unpack(bytes, 7, read));
    CHECK(!cache::Unpack(bytes, 8, read)); // a file renamed to another key
    int taken = 0;
    for (std::size_t k = 0; k < bytes.size(); ++k)
    {
        std::vector<unsigned char> damaged = bytes;
        damaged[k] = static_cast<unsigned char>(damaged[k] ^ 0x10);
        taken += cache::Unpack(damaged, 7, read) ? 1 : 0;
        const std::vector<unsigned char> cut(bytes.begin(), bytes.begin() + static_cast<std::ptrdiff_t>(k));
        taken += cache::Unpack(cut, 7, read) ? 1 : 0;
    }
    CHECK(taken == 0); // one byte changed anywhere, or the end missing from anywhere: a miss

    // a damaged file on the disk is a miss, and storing again mends it
    const fs::path file = fs::directory_iterator(path)->path();
    fs::resize_file(file, bytes.size() / 2);
    CHECK(!cache::Load(path, 7, read));
    CHECK(cache::Store(path, 7, entry, 1) && cache::Load(path, 7, read));
}

void TestTrim(const fs::path& folder)
{
    const std::string path = (folder / "trim").generic_string();
    const cache::Entry entry{std::vector<unsigned char>(1000), {}};
    const auto now = fs::file_time_type::clock::now();
    for (std::uint64_t key = 0; key < 10; ++key)
    {
        CHECK(cache::Store(path, key, entry, 1));
        for (const fs::directory_entry& file : fs::directory_iterator(path))
        {
            if (file.path().stem().string().back() == static_cast<char>('0' + key))
            {
                fs::last_write_time(file, now + std::chrono::seconds(key)); // 0 the oldest, 9 the newest
            }
        }
    }
    const auto count = [&] { return std::distance(fs::directory_iterator(path), fs::directory_iterator()); };
    cache::Trim(path, 20000);
    CHECK(count() == 10); // under the bound: nothing goes
    cache::Trim(path, 5000);
    CHECK(count() == 2); // ten entries of a little over 1000 bytes, down to under 2500
    cache::Entry read;
    CHECK(cache::Load(path, 9, read) && cache::Load(path, 8, read) && !cache::Load(path, 7, read));
    cache::Trim((folder / "none").generic_string(), 1); // no folder: nothing to do
}

} // namespace

int main()
{
    const auto stamp = std::chrono::steady_clock::now().time_since_epoch().count();
    const fs::path folder = fs::temp_directory_path() / ("dl_shadercache_" + std::to_string(stamp));
    TestSources(folder);
    TestKey(folder);
    TestEntry(folder);
    TestTrim(folder);
    std::error_code ignored;
    fs::remove_all(folder, ignored);
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
