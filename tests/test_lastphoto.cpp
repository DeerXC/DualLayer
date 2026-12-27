// test_lastphoto.cpp - the clocks of the photos of the finale and the ending (src/scene/LastPhoto.h, docs/DESIGN.md 5.2, 5.4).
// Build and run (from the repository root):
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_lastphoto.cpp -o test_lastphoto
// Checks:
//   1. nothing runs before its step, however much time goes by
//   2. the photos of the tin box turn white from the first to the last, all of them in the end, and leave the picture
//   3. the last photo comes up, the page follows, and the photo lies down only once the page is up and its list was seen
#include "scene/LastPhoto.h"

#include <cstdio>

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

void TestBefore()
{
    dl::LastPhoto p;
    p.Update(100.0f);
    CHECK(!p.RowShown() && !p.PageShown() && p.Picture().empty());
    CHECK(p.White(0) == 0.0f && p.Developed() == 0.0f && p.PageUp() == 0.0f && p.Laid() == 0.0f);
}

void TestRow()
{
    dl::LastPhoto p;
    p.ShowRow(true);
    CHECK(p.In(0) == 0.0f);
    bool ordered = true;
    for (int frame = 0; frame < 600; ++frame)
    {
        p.Update(1.0f / 60.0f);
        for (int i = 1; i < 9; ++i)
        {
            ordered = ordered && p.White(i) <= p.White(i - 1) && p.In(i) <= p.In(i - 1) && (p.White(0) == 0.0f || p.In(i) == 1.0f);
        }
    }
    CHECK(ordered && p.RowShown() && p.White(0) == 1.0f && p.White(8) == 1.0f);
    p.ShowRow(false);
    CHECK(!p.RowShown() && p.White(0) == 0.0f);
}

void TestLast()
{
    dl::LastPhoto p;
    p.Take("last.png");
    p.Update(0.5f * dl::LastPhoto::kDevelop);
    CHECK(p.Picture() == "last.png" && p.Developed() > 0.49f && p.Developed() < 0.51f && !p.PageShown());
    p.Update(dl::LastPhoto::kDevelop);
    CHECK(p.Developed() == 1.0f);
    p.LayOnPage();
    p.Update(0.9f * dl::LastPhoto::kPageUp);
    CHECK(p.PageShown() && p.PageUp() < 1.0f && p.Laid() == 0.0f);
    CHECK(p.PageSeconds() == 0.0f);
    p.Update(0.1f * dl::LastPhoto::kPageUp + 0.9f * dl::LastPhoto::kReadList);
    CHECK(p.PageUp() == 1.0f && p.Laid() == 0.0f && p.PageSeconds() > 3.0f); // the list alone, its last ring drawn
    p.Update(0.1f * dl::LastPhoto::kReadList + 0.5f * dl::LastPhoto::kLayDown);
    CHECK(p.PageUp() == 1.0f && p.Laid() > 0.49f && p.Laid() < 0.51f);
    p.Update(dl::LastPhoto::kLayDown);
    CHECK(p.Laid() == 1.0f && p.Developed() == 1.0f);
}

} // namespace

int main()
{
    TestBefore();
    TestRow();
    TestLast();
    std::printf("lastphoto: %d checks passed, %d failed\n", g_checks - g_failed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
