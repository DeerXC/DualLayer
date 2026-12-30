// test_left.cpp - the things left lying (scene/LeftThings.h, render/LeftBody.h): both shipped tables are read, every thing named is made, and each lies
//                 on what is under it.
#include "check.h"
#include "render/LeftBody.h"
#include "scene/LeftThings.h"
#include "scene/Moments.h"
#include "scene/Scenery.h"
#include "scene/Town.h"
#include "shipped_town.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>

using namespace dl;
using namespace dl::left;

namespace
{
void TestTable()
{
    std::vector<Left> out;
    std::string error;
    CHECK(Parse("night evening\tfan\t1 2 3\t90 0 -90\tlight\n", out, error) && out.size() == 1 && out[0].moments[0] && out[0].moments[2] && !out[0].moments[1] && out[0].light);
    CHECK(std::fabs(out[0].yaw - 1.5708f) < 1e-3f && std::fabs(out[0].roll + 1.5708f) < 1e-3f);
    for (const char* wrong : {"night\tfan\t1 2\t0 0 0\t\n", "night\tfan\t1 2 3\t0 0\t\n", "dawn\tfan\t1 2 3\t0 0 0\t\n", "night\t\t1 2 3\t0 0 0\t\n", "night\tfan\t1 2 3\t0 0 0\theavy\n"})
    {
        CHECK(!Parse(wrong, out, error) && out.empty());
    }
}

void TestTurns()
{
    // a pitch brings the top to the front, a roll to the left (-x), and the yaw turns both
    Left l;
    l.pitch = 0.5f;
    const float top[3] = {0, 1, 0};
    float p[3];
    TransformPoint(MatricesOf(l, wind::Air{})[0], top, p);
    CHECK(p[2] > 0.4f && std::fabs(p[0]) < 1e-5f);
    l.pitch = 0.0f;
    l.roll = 0.5f;
    TransformPoint(MatricesOf(l, wind::Air{})[0], top, p);
    CHECK(p[0] < -0.4f && std::fabs(p[2]) < 1e-5f);
    l.yaw = 3.14159265f / 2.0f;
    TransformPoint(MatricesOf(l, wind::Air{})[0], top, p);
    CHECK(p[2] > 0.4f && std::fabs(p[0]) < 1e-4f);
    // a vane never turns back
    l.spins = true;
    for (float t = 0.0f; t < 20.0f; t += 0.1f)
    {
        CHECK(Rocked(l, {0.5f, 1.0f, t + 0.1f}).z > Rocked(l, {0.5f, 1.0f, t}).z);
    }
    l.spins = false;
    // the wind moves what is light alone, and never throws it over
    CHECK(Rocked(l, {1.0f, 1.0f, 5.0f}).x == 0.0f);
    l.light = true;
    float most = 0.0f;
    for (float t = 0.0f; t < 60.0f; t += 0.05f)
    {
        most = std::max({most, std::fabs(Rocked(l, {1.0f, 1.0f, t}).x), std::fabs(Rocked(l, {1.0f, 1.0f, t}).z)});
    }
    CHECK(most > 0.03f && most < 0.25f);
}

void TestFirm()
{
    std::vector<Left> rows(2);
    rows[0].moments = {true, false, false};
    rows[0].firm = true;
    rows[0].yaw = 3.14159265f / 2.0f; // its front to the east
    rows[1].moments = {true, true, true};
    std::vector<Vec3> ends;
    AddFirm(rows, day::Moment::Noon, ends);
    CHECK(ends.empty());
    AddFirm(rows, day::Moment::Night, ends);
    CHECK(ends.size() == 2 && std::fabs(ends[1].x - ends[0].x - 0.9f) < 1e-4f && std::fabs(ends[1].z - ends[0].z) < 1e-4f);
}

void TestShipped()
{
    std::string rows;
    std::string error;
    std::vector<Body> bodies;
    std::vector<Left> things;
    CHECK(tsv::ReadFile("data/left_things.tsv", rows, error) && MakeBodies(rows, bodies, error) && !bodies.empty());
    CHECK(tsv::ReadFile("data/left.tsv", rows, error) && Parse(rows, things, error) && !things.empty());
    const town::TriMesh island = Town().BuildMesh(town::TownData::kBase);
    const std::array<town::TriMesh, scene::kStateCount> props = Town().BuildProps();
    const town::Moments moments(&island, props);
    for (const Left& l : things)
    {
        CHECK(std::any_of(bodies.begin(), bodies.end(), [&l](const Body& b) { return b.name == l.thing; }));
        for (const day::Moment moment : {day::Moment::Night, day::Moment::Noon, day::Moment::Evening})
        {
            float floor = 0.0f;
            if (!l.moments[static_cast<std::size_t>(moment)])
            {
                continue;
            }
            const bool found = moments.FloorAt(l.at.x, l.at.z, l.at.y + 0.5f, l.at.y - 0.5f, scene::SceneryOf(moment).state, floor);
            const float off = 0.17f; // UNITS: metres: a doorstep, which is drawn and not walked
            const bool lies = l.spins || (found && std::fabs(floor - l.at.y) < off); // a vane is on its stick
            CHECK(lies);
            if (!lies)
            {
                std::printf("  %s at %.2f %.2f %.2f: the floor is at %.2f\n", l.thing.c_str(), static_cast<double>(l.at.x), static_cast<double>(l.at.y), static_cast<double>(l.at.z), static_cast<double>(floor));
            }
        }
    }
}
/// A rod shows its outside, whichever way it runs: one of a single colour looks almost the same with its back shown.
void TestRodFaces()
{
    for (const Vec3 to : {Vec3{0, 1, 0}, Vec3{0, -1, 0}, Vec3{1, 0, 0}, Vec3{0.3f, 0.6f, 0.5f}})
    {
        held::Part part;
        part.b[0] = to.x;
        part.b[1] = to.y;
        part.b[2] = to.z;
        part.r[0] = 0.06f;
        part.r[1] = 0.05f;
        const PropMesh rod = held::Rod(part);
        int outside = 0;
        for (std::size_t i = 0; i + 2 < rod.indices.size(); i += 3)
        {
            const SkinnedVertex& p = rod.vertices[rod.indices[i]];
            const SkinnedVertex& q = rod.vertices[rod.indices[i + 1]];
            const SkinnedVertex& r = rod.vertices[rod.indices[i + 2]];
            const Vec3 e{q.position[0] - p.position[0], q.position[1] - p.position[1], q.position[2] - p.position[2]};
            const Vec3 f{r.position[0] - p.position[0], r.position[1] - p.position[1], r.position[2] - p.position[2]};
            const Vec3 front{e.y * f.z - e.z * f.y, e.z * f.x - e.x * f.z, e.x * f.y - e.y * f.x}; // left-handed, clockwise: out of the front
            outside += front.x * p.normal[0] + front.y * p.normal[1] + front.z * p.normal[2] > 0.0f ? 1 : 0;
        }
        CHECK(outside == static_cast<int>(rod.indices.size() / 3));
    }
}

} // namespace

int main()
{
    TestRodFaces();
    TestTable();
    TestTurns();
    TestFirm();
    TestShipped();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
