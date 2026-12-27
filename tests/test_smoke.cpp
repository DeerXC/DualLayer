// test_smoke.cpp - the smoke of the chimneys (scene/Smoke.h, render/SmokeBody.h): the shipped rows are read and stand on chimneys, a puff grows out of
//                  nothing and goes into nothing, and never jumps while it is seen.
#include "check.h"
#include "render/SmokeBody.h"
#include "scene/Scenery.h"
#include "scene/Smoke.h"
#include "scene/Moments.h"
#include "scene/Town.h"
#include "shipped_town.h"

#include <cmath>
#include <cstdio>
#include <string>

using namespace dl;
using namespace dl::smoke;

namespace
{
void TestTable()
{
    std::vector<Chimney> out;
    std::string error;
    CHECK(Parse("noon evening\t1 2 3\t0.5\tsteam\n", out, error) && out.size() == 1 && out[0].moments[1] && out[0].moments[2] && !out[0].moments[0] && out[0].at.y == 2.0f && out[0].steam);
    for (const char* wrong : {"noon\t1 2\t1\n", "dusk\t1 2 3\t1\n", "noon\t1 2 3\t0\n", "noon\t1 2 3\n"})
    {
        CHECK(!Parse(wrong, out, error) && out.empty());
    }
}

/// A wisp of steam comes and goes without a jump: it is nothing where one life ends and the next begins.
void TestWisps()
{
    constexpr float kStep = 1.0f / 60.0f;
    for (int i = 0; i < kPuffs; ++i)
    {
        for (float t = 0.0f; t < 3.0f * kWispLife; t += kStep)
        {
            const Puff now = WispAt(t, i);
            const Puff next = WispAt(t + kStep, i);
            const float gone = std::fabs(next.from.y - now.from.y);
            CHECK(gone < 0.01f || (now.tall < 0.05f && next.tall < 0.05f));
            CHECK(now.wide >= 0.0f && now.wide < 0.06f && now.from.y + now.tall < 0.6f && (i < kWisps || now.wide == 0.0f));
        }
    }
}

void TestPuffs()
{
    constexpr float kStep = 1.0f / 60.0f;
    float most = 0.0f;
    for (int i = 0; i < kPuffs; ++i)
    {
        Puff before = PuffAt(0.0f, i);
        for (float t = kStep; t < 3.0f * kLife; t += kStep)
        {
            const Puff now = PuffAt(t, i);
            const float gone = std::hypot(now.from.x - before.from.x, now.from.y - before.from.y, now.from.z - before.from.z);
            if (gone > 0.05f) // a new life: the old puff is gone and the new one is not there yet
            {
                CHECK(before.wide < 0.15f && now.wide < 0.15f);
            }
            CHECK(now.wide >= 0.0f && now.from.y >= 0.0f);
            most = std::fmax(most, now.wide);
            before = now;
        }
    }
    CHECK(most > 0.7f && most < 1.3f);
}

void TestShipped()
{
    const SkinModel model = MakeSmoke();
    CHECK(model.joints.size() == static_cast<std::size_t>(kPuffs) && MatricesOf(1.0f, 1.0f).size() == model.joints.size());
    std::string rows;
    std::string error;
    std::vector<Chimney> chimneys;
    CHECK(tsv::ReadFile("data/smoke.tsv", rows, error) && Parse(rows, chimneys, error) && !chimneys.empty());
    const town::TriMesh island = Town().BuildMesh(town::TownData::kBase);
    const std::array<town::TriMesh, scene::kStateCount> props = Town().BuildProps();
    const town::Moments moments(&island, props);
    for (const Chimney& c : chimneys)
    {
        if (c.steam)
        {
            continue; // a pot is no part of the town's mesh
        }
        float top = 0.0f;
        const int state = scene::SceneryOf(c.moments[1] ? day::Moment::Noon : day::Moment::Evening).state;
        const bool found = moments.FloorAt(c.at.x, c.at.z, c.at.y + 1.0f, -40.0f, state, top);
        CHECK(found && std::fabs(top - c.at.y) < 0.3f);
        if (!found || std::fabs(top - c.at.y) >= 0.3f)
        {
            std::printf("  the chimney at %.2f %.2f: %.2f, the town has %.2f there\n", static_cast<double>(c.at.x), static_cast<double>(c.at.z), static_cast<double>(c.at.y), static_cast<double>(top));
        }
    }
}
} // namespace

int main()
{
    TestTable();
    TestWisps();
    TestPuffs();
    TestShipped();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
