// test_washing.cpp - the washing (scene/Washing.h, render/WashingBody.h): the shipped lines are read and every cloth is made, each hangs over the
//                    heads of those who walk under it, and moves without a jump.
#include "check.h"
#include "render/WashingBody.h"
#include "scene/Washing.h"
#include "shipped_town.h"
#include "scene/Moments.h"
#include "scene/Scenery.h"
#include "scene/Town.h"

#include <cmath>
#include <cstdio>
#include <string>

using namespace dl;
using namespace dl::washing;

namespace
{
void TestTable()
{
    std::vector<Line> out;
    std::string error;
    CHECK(Parse("noon night\t0 5 0\t4 5 0\t0.2\tshirt ff0000 sheet ffffff\n", out, error) && out.size() == 1);
    CHECK(out[0].cloths.size() == 2 && out[0].moments[1] && out[0].moments[0] && !out[0].moments[2] && std::fabs(out[0].cloths[0].colour[0] - 1.0f) < 1e-5f);
    CHECK(std::fabs(out[0].At(0.5f).y - 4.8f) < 1e-5f && out[0].Yaw() == 0.0f);
    for (const char* wrong : {"noon\t0 5 0\t4 5 0\t0.2\t\n", "dawn\t0 5 0\t4 5 0\t0.2\tshirt ff0000\n", "noon\t0 5\t4 5 0\t0.2\tshirt ff0000\n", "noon\t0 5 0\t4 5 0\t0\tshirt ff0000\n", "noon\t0 5 0\t4 5 0\t0.2\tshirt red\n"})
    {
        CHECK(!Parse(wrong, out, error) && out.empty());
    }
}

void TestMotion()
{
    Line line;
    line.from = {0.0f, 5.0f, 0.0f};
    line.to = {6.0f, 5.0f, -2.0f};
    for (const float strength : {0.22f, 0.35f, 1.0f})
    {
        const auto at = [&](float t)
        {
            const wind::Air air{strength, 1.9f, t};
            return Hanging(air, 1.0f, line.Yaw(), BlowsAt(air, line, 1.0f));
        };
        std::array<float, kStrips> before = at(0.0f);
        float fastest = 0.0f;
        float most = 0.0f;
        for (float t = 1.0f / 60.0f; t < 120.0f; t += 1.0f / 60.0f)
        {
            const std::array<float, kStrips> now = at(t);
            float sum = 0.0f;
            for (std::size_t k = 0; k < now.size(); ++k)
            {
                fastest = std::max(fastest, std::fabs(now[k] - before[k]) * 60.0f);
                sum += now[k];
                most = std::max(most, std::fabs(sum));
            }
            before = now;
        }
        CHECK(fastest < 9.0f && fastest > 0.4f);
        CHECK(most < 1.5f); // never over the line
    }
}

void TestShipped()
{
    std::string rows;
    std::string error;
    std::vector<Line> lines;
    CHECK(tsv::ReadFile("data/washing.tsv", rows, error) && Parse(rows, lines, error) && !lines.empty());
    for (const Line& line : lines)
    {
        for (std::size_t i = 0; i < line.cloths.size(); ++i)
        {
            SkinModel model;
            CHECK(MakeCloth(line, i, model));
            CHECK(model.parts.size() == 3 && model.parts[2].firstIndex + model.parts[2].indexCount == model.indices.size());
            int wrong = 0;
            float low = 10.0f;
            for (std::size_t t = 0; t < model.parts[0].indexCount; t += 3)
            {
                const SkinnedVertex& a = model.vertices[model.indices[t]];
                const SkinnedVertex& b = model.vertices[model.indices[t + 1]];
                const SkinnedVertex& c = model.vertices[model.indices[t + 2]];
                const float z = (b.position[0] - a.position[0]) * (c.position[1] - a.position[1]) - (b.position[1] - a.position[1]) * (c.position[0] - a.position[0]);
                wrong += z * a.normal[2] <= 0.0f ? 1 : 0;
                low = std::min(low, a.position[1]);
                CHECK(a.weights[0] + a.weights[1] + a.weights[2] + a.weights[3] == 255);
            }
            CHECK(wrong == 0);
            // at rest the skin leaves every corner where it is
            const std::vector<Affine> rest = SkinMatrices(model, std::vector<Affine>(model.joints.size()));
            CHECK(std::fabs(rest[3].m[3][1]) < 1e-5f);
            // the ends of the line stay in the wall while its middle gives
            const std::vector<Affine> blown = MatricesOf(model, line, i, wind::Air{1.0f, 1.9f, 4.0f});
            CHECK(blown[kWall].m[3][2] == 0.0f && std::fabs(blown[kWall + 1].m[3][2]) > 0.01f && std::fabs(blown[0].m[3][2]) <= std::fabs(blown[kWall + 1].m[3][2]));
            // over the heads: the floor under the cloth, and the hem
            static const town::TriMesh island = Town().BuildMesh(town::TownData::kBase);
            static const std::array<town::TriMesh, scene::kStateCount> props = Town().BuildProps();
            static const town::Moments moments(&island, props);
            const Vec3 feet = FeetOf(line, i);
            float floor = 0.0f;
            const int state = scene::SceneryOf(line.moments[1] ? day::Moment::Noon : line.moments[2] ? day::Moment::Evening : day::Moment::Night).state;
            CHECK(moments.FloorAt(feet.x, feet.z, feet.y, -40.0f, state, floor));
            CHECK(feet.y + low - floor > 2.4f);
            if (feet.y + low - floor <= 2.4f)
            {
                std::printf("  %s at %.1f %.1f hangs %.2f m over the floor\n", line.cloths[i].kind.c_str(), static_cast<double>(feet.x), static_cast<double>(feet.z), static_cast<double>(feet.y + low - floor));
            }
        }
    }
}
} // namespace

int main()
{
    TestTable();
    TestMotion();
    TestShipped();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
