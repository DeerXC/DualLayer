// test_cast.cpp - the list of the people's models (src/scene/CastList.h, data/cast.tsv).
// Checks:
//   1. a row is a name and a .dls file; a fault names its line and leaves the list empty
//   2. the clip of each idle, and how tall a placeholder is
//   3. data/cast.tsv: every name is a person or a figure of the scenes, so no model is cooked for nobody
// Build and run (from the repository root):
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_cast.cpp -o test_cast
#include "scene/CastList.h"

#include <cstdio>
#include <set>
#include <string>

namespace
{

int g_checks = 0;
int g_failed = 0;

#define CHECK(x)                                                                                                       \
    do                                                                                                                 \
    {                                                                                                                  \
        ++g_checks;                                                                                                    \
        if (!(x))                                                                                                      \
        {                                                                                                              \
            ++g_failed;                                                                                                \
            std::printf("FAIL line %d: %s\n", __LINE__, #x);                                                           \
        }                                                                                                              \
    } while (false)

void TestParse()
{
    std::vector<dl::cast::Member> list;
    std::string error;
    CHECK(dl::cast::Parse("# people\nsora\tbuild/cast/sora.dls\nsuzu\tb.dls\n", list, error));
    CHECK(list.size() == 2 && list[0].name == "sora" && list[1].file == "b.dls");
    for (const char* wrong : {"sora\n", "sora\tsora.vrm\n", "\tb.dls\n", "sora\ta.dls\nsora\tb.dls\n", "sora\ta.dls\tx\n"})
    {
        error.clear();
        CHECK(!dl::cast::Parse(wrong, list, error) && list.empty() && !error.empty());
    }
}

void TestShown()
{
    using dl::stand::Idle;
    CHECK(std::string(dl::cast::ClipOf(Idle::Stand)) == "idle" && std::string(dl::cast::ClipOf(Idle::Sit)) == "sit");
    CHECK(std::string(dl::cast::ClipOf(Idle::Talk)) == "talk" && std::string(dl::cast::ClipOf(Idle::Crouch)) == "crouch");
    const dl::cast::Placed sora{"sora", {}, 0.0f, 0.0f, 1u, Idle::Stand};
    const dl::cast::Placed kochi{"kochi", {}, 0.0f, 0.0f, 1u, Idle::Sit};
    const dl::cast::Placed suzu{"suzu", {}, 0.0f, 0.0f, 1u, Idle::Stand};
    CHECK(dl::cast::PlaceholderHeight(kochi) < dl::cast::PlaceholderHeight(sora));
    CHECK(dl::cast::PlaceholderHeight(sora) < dl::cast::PlaceholderHeight(suzu));
}

void TestData()
{
    std::string text;
    std::string error;
    std::set<std::string> known;
    for (const char* file : {"data/people.tsv", "data/opening.tsv", "data/ending.tsv"})
    {
        CHECK(dl::tsv::ReadFile(file, text, error));
        dl::tsv::EachRow(text, [&](const std::vector<std::string>& cells, int)
        {
            known.insert(cells[0] == "figure" && cells.size() > 1 ? cells[1] : cells[0]);
            return true;
        });
    }
    std::vector<dl::cast::Member> list;
    CHECK(dl::tsv::ReadFile("data/cast.tsv", text, error) && dl::cast::Parse(text, list, error));
    CHECK(!list.empty());
    for (const dl::cast::Member& m : list)
    {
        CHECK(known.count(m.name) == 1);
    }
}

} // namespace

int main()
{
    TestParse();
    TestShown();
    TestData();
    std::printf("cast: %d checks passed, %d failed\n", g_checks - g_failed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
