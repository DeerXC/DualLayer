// test_animals.cpp - the cats and gulls (scene/Animals.h, render/AnimalBody.h): the shipped tables are read, nobody of the rounds walks into an
//                    animal, the poses go on without a jump, a gull flies off from Nagi and comes back, the bodies are whole.
#include "check.h"
#include "render/AnimalBody.h"
#include "scene/Animals.h"
#include "scene/Rounds.h"

#include <cmath>
#include <cstdio>
#include <string>

using namespace dl;
using namespace dl::animals;

namespace
{
float Off(const Vec3& a, const Vec3& b)
{
    return std::hypot(a.x - b.x, a.y - b.y, a.z - b.z);
}

/// The fastest that the place of the animal and any of its turns go over `seconds`, UNITS: m/s, radians/s.
void Fastest(Animal a, const Vec3& her, float seconds, float& moves, float& turns)
{
    constexpr float kDt = 1.0f / 60.0f;
    Pose before = a.Now();
    for (int i = 0; i < static_cast<int>(seconds / kDt); ++i)
    {
        a.Update(kDt, her);
        const Pose now = a.Now();
        moves = std::max(moves, Off(now.feet, before.feet) / kDt);
        turns = std::max(turns, std::fabs(std::remainder(now.yaw - before.yaw, 6.2831853f)) / kDt);
        for (std::size_t j = 0; now.spread == before.spread && j < LeftEar; ++j) // wings that are folded have no turn; ears and eyes are quick
        {
            turns = std::max({turns, std::fabs(now.turns[j].pitch - before.turns[j].pitch) / kDt, std::fabs(now.turns[j].yaw - before.turns[j].yaw) / kDt, std::fabs(now.turns[j].roll - before.turns[j].roll) / kDt});
        }
        before = now;
    }
}

void TestTable()
{
    std::vector<Spot> out;
    std::string error;
    CHECK(Parse("cat_red\tnoon\tsit\t1 2 3\t90\t\ngull\tnight\tcircle\t0 5 0\t0\t10 -9 1\n", out, error));
    CHECK(out.size() == 2 && out[0].does == Does::Sit && std::fabs(out[0].yaw - 1.5707963f) < 1e-4f && out[1].to.y == -9.0f);
    for (const char* wrong : {"cat_red\tnoon\tstand\t1 2 3\t90\t1 2 3\n", "gull\tnoon\tsit\t1 2 3\t90\t\n", "gull\tdawn\tstand\t1 2 3\t90\t1 2 3\n", "gull\tnoon\tstand\t1 2\t90\t1 2 3\n",
                              "gull\tnoon\tcircle\t1 2 3\t0\t9 0 1\n", "gull\tnoon\tfly\t1 2 3\t0\t9 9 1\n"})
    {
        CHECK(!Parse(wrong, out, error) && out.empty() && !error.empty());
    }
}

void TestShipped()
{
    Animals animals;
    rounds::Rounds rounds;
    std::string error;
    CHECK(animals.Load("data/animals.tsv", error) && !animals.All().empty());
    CHECK(rounds.Load("data/rounds.tsv", error));
    for (const Animal& a : animals.All())
    {
        float moves = 0.0f;
        float turns = 0.0f;
        Fastest(a, {1000, 0, 0}, 90.0f, moves, turns);
        CHECK(moves < (a.spot.does == Does::Circle ? 14.0f : 0.01f));
        CHECK(turns < 35.0f); // the jerk of a gull's head
        if (turns >= 35.0f)
        {
            std::printf("  %s turns at %.0f radians a second\n", a.spot.body.c_str(), static_cast<double>(turns));
        }
        for (const rounds::Round& r : rounds.All())
        {
            float least = 1000.0f;
            for (float t = 0.0f; r.moment == a.spot.moment && a.spot.does != Does::Circle && t < 200.0f; t += 0.1f)
            {
                least = std::min(least, Off(r.At(t).feet, a.spot.feet));
            }
            CHECK(least > 0.5f);
            if (least <= 0.5f)
            {
                std::printf("  %s walks into %s, %.2f m\n", r.person.c_str(), a.spot.body.c_str(), static_cast<double>(least));
            }
        }
    }
}

void TestFlight()
{
    Animal gull;
    gull.spot = {"gull", day::Moment::Noon, Does::Stand, {0, 1.5f, 0}, 0.5f, {9, 1.2f, -8}};
    gull.seed = 5;
    gull.Update(0.1f, {20, 1, 0});
    CHECK(gull.flown < 0.0f);
    const Vec3 near{1.5f, 1, 0};
    float moves = 0.0f;
    float turns = 0.0f;
    Fastest(gull, near, 6.0f, moves, turns);
    CHECK(moves > 3.0f && moves < 16.0f); // it does fly, and never jumps
    CHECK(turns < 35.0f);
    for (int i = 0; i < 380; ++i)
    {
        gull.Update(1.0f / 60.0f, near);
    }
    CHECK(gull.away && gull.flown < 0.0f && Off(gull.Now().feet, gull.spot.to) < 0.01f && !gull.Now().spread);
    for (int i = 0; i < 60 * 25; ++i)
    {
        gull.Update(1.0f / 60.0f, near);
    }
    CHECK(gull.away); // she is still there
    for (int i = 0; i < 60 * 8; ++i)
    {
        gull.Update(1.0f / 60.0f, {40, 1, 0});
    }
    CHECK(!gull.away && Off(gull.Now().feet, gull.spot.feet) < 0.01f);
}

void TestCat()
{
    Animal cat;
    cat.spot = {"cat_red", day::Moment::Noon, Does::Sit, {0, 0, 0}, 0.0f, {}};
    for (int i = 0; i < 120; ++i)
    {
        cat.Update(1.0f / 60.0f, {2, 0, 2});
    }
    CHECK(std::fabs(cat.Now().turns[Head].yaw - 0.785f) < 0.05f); // it looks at her
    for (int i = 0; i < 120; ++i)
    {
        cat.Update(1.0f / 60.0f, {0, 0, -2});
    }
    CHECK(cat.heed < 0.01f && cat.beside < 0.01f); // behind its back she is not seen
    float moves = 0.0f;
    float turns = 0.0f;
    Fastest(cat, {0.6f, 0, 0.8f}, 30.0f, moves, turns);
    CHECK(moves < 0.01f && turns < 12.0f); // it never jumps up
    for (int i = 0; i < 180; ++i)
    {
        cat.Update(1.0f / 60.0f, {0, 0, -1.2f});
    }
    CHECK(cat.heed > 0.9f && cat.beside > 0.9f && cat.Now().turns[Tail4].pitch < -0.2f); // but heard, when she is beside it
    for (int i = 0; i < 60 * 8; ++i)
    {
        cat.Update(1.0f / 60.0f, {0, 0, -1.2f});
    }
    CHECK(cat.heed < 0.1f); // she only stands there
}

/// Each of the three rests in its own way: alone and with her beside it, how far the lids are down in the mean and how high the paw comes.
void TestWays()
{
    struct Seen
    {
        float shut = 0.0f;
        float paw = 0.0f;
        float moves = 0.0f;
        float turns = 0.0f;
    };
    const auto watch = [](Does does, const Vec3& her)
    {
        Animal cat;
        cat.spot = {"cat", day::Moment::Noon, does, {0, 0, 0}, 0.0f, {}};
        cat.seed = 3;
        Seen seen;
        for (int i = 0; i < 60 * 6; ++i)
        {
            cat.Update(1.0f / 60.0f, her);
            const Pose now = cat.Now();
            seen.shut += (kLidsOpen - now.turns[Lids].pitch) / (kLidsOpen - kLidsShut) / 360.0f;
            seen.paw = std::min(seen.paw, now.turns[Leg].pitch);
        }
        Fastest(cat, her, 60.0f, seen.moves, seen.turns);
        return seen;
    };
    const Vec3 gone{1000, 0, 0};
    const Vec3 beside{0.4f, 0, 1.0f};
    const Seen sits = watch(Does::Sit, beside);
    const Seen dozes = watch(Does::Loaf, gone);
    const Seen wakes = watch(Does::Loaf, beside);
    const Seen lies = watch(Does::Lie, gone);
    CHECK(sits.paw < -1.0f && dozes.paw > -0.01f);
    CHECK(dozes.shut > 0.8f && wakes.shut < 0.6f && lies.shut < 0.3f && lies.shut > 0.0f);
    for (const Seen& s : {sits, dozes, wakes, lies})
    {
        std::printf("  a cat turns at %.1f, moves %.3f, shut %.2f\n", static_cast<double>(s.turns), static_cast<double>(s.moves), static_cast<double>(s.shut));
        CHECK(s.moves < 0.01f && s.turns < 12.0f);
    }
}

void TestWary()
{
    Animal gull;
    gull.spot = {"gull", day::Moment::Noon, Does::Stand, {0, 1.5f, 0}, 0.5f, {9, 1.2f, -8}};
    gull.seed = 5;
    float moves = 0.0f;
    float turns = 0.0f;
    Fastest(gull, {0, 1.5f, 4.0f}, 6.0f, moves, turns);
    CHECK(moves < 0.01f && turns < 35.0f);
    for (int i = 0; i < 120; ++i)
    {
        gull.Update(1.0f / 60.0f, {0, 1.5f, 4.0f});
    }
    CHECK(gull.wary > 0.95f && gull.flown < 0.0f);                                                  // it has seen her and stays
    CHECK(std::fabs(std::fabs(std::remainder(gull.Now().yaw, 6.2831853f)) - 1.9f) < 0.1f);          // she is at its side
    for (int i = 0; i < 60 * 6; ++i)
    {
        gull.Update(1.0f / 60.0f, {0, 1.5f, 20.0f});
    }
    CHECK(gull.wary < 0.01f);
}

void TestBodies()
{
    std::string error;
    BodyModel b;
    CHECK(!ReadBody("no_such_cat", b, error) && !error.empty());
    for (const char* name : {"cat_red", "cat_black", "cat_grey", "gull"})
    {
        CHECK(ReadBody(name, b, error));
        const SkinModel& m = b.model;
        std::uint32_t at = 0;
        for (const SkinPart& p : m.parts)
        {
            CHECK(p.firstIndex == at);
            at += p.indexCount;
        }
        CHECK(at == m.indices.size() && m.parts.size() <= 10 && m.indices.size() / 3 < 12000);
        std::printf("  %s: %zu triangles, %zu draws\n", b.name.c_str(), m.indices.size() / 3, m.parts.size());
        // every triangle's front is the side its normals face (clockwise, left-handed: the cross of two edges points out)
        int wrong = 0;
        float low = 1.0f;
        for (std::size_t i = 0; i < m.indices.size(); i += 3)
        {
            const SkinnedVertex* v[3] = {&m.vertices[m.indices[i]], &m.vertices[m.indices[i + 1]], &m.vertices[m.indices[i + 2]]};
            float e[2][3];
            float n[3];
            for (int k = 0; k < 3; ++k)
            {
                e[0][k] = v[1]->position[k] - v[0]->position[k];
                e[1][k] = v[2]->position[k] - v[0]->position[k];
                n[k] = v[0]->normal[k] + v[1]->normal[k] + v[2]->normal[k];
                low = std::min(low, v[k]->position[1]);
            }
            const float c[3] = {e[0][1] * e[1][2] - e[0][2] * e[1][1], e[0][2] * e[1][0] - e[0][0] * e[1][2], e[0][0] * e[1][1] - e[0][1] * e[1][0]};
            wrong += c[0] * n[0] + c[1] * n[1] + c[2] * n[2] < -1e-7f ? 1 : 0;
        }
        CHECK(wrong < static_cast<int>(m.indices.size() / 3 / 100));
        std::printf("  %s: %d faces against their normals, lowest %.3f\n", b.name.c_str(), wrong, static_cast<double>(low));
        CHECK(low > -0.02f && low < 0.02f);
        Pose rest;
        const std::vector<Affine> skin = MatricesOf(m, rest);
        CHECK(RestOf(m, Head).y > 0.15f && std::fabs(skin[Head].m[3][1]) < 1e-5f && std::fabs(skin[Tail4].m[3][0]) < 1e-5f && skin[LeftOuter].m[0][0] == 0.0f);
    }
}

/// What of a cat lies on the ground stays there: the points of its body near the floor, frame by frame, alone and with Nagi beside it.
/// The lifted foreleg and the tail are left out; they are meant to move.
void TestPaws()
{
    std::string error;
    BodyModel b;
    constexpr std::pair<const char*, Does> kCats[] = {{"cat_red", Does::Sit}, {"cat_black", Does::Loaf}, {"cat_grey", Does::Lie}};
    for (const auto& [name, does] : kCats)
    {
        CHECK(ReadBody(name, b, error));
        std::vector<const SkinnedVertex*> down;
        for (const SkinnedVertex& v : b.model.vertices)
        {
            if (v.position[1] < 0.012f && v.joints[0] == Body && v.weights[0] == 255)
            {
                down.push_back(&v);
            }
        }
        CHECK(down.size() > 20);
        for (const Vec3& her : {Vec3{1000, 0, 0}, Vec3{0.4f, 0, 1.0f}})
        {
            Animal cat;
            cat.spot = {name, day::Moment::Noon, does, {0, 0, 0}, 0.0f, {}};
            cat.seed = 3;
            float slides = 0.0f; // UNITS: metres from where it lies at rest
            float sinks = 0.0f;
            for (int i = 0; i < 60 * 40; ++i)
            {
                cat.Update(1.0f / 60.0f, her);
                const Affine m = MatricesOf(b.model, cat.Now())[Body];
                for (const SkinnedVertex* v : down)
                {
                    const auto axis = [&m, v](int k) { return v->position[0] * m.m[0][k] + v->position[1] * m.m[1][k] + v->position[2] * m.m[2][k] + m.m[3][k]; };
                    slides = std::max(slides, std::hypot(axis(0) - v->position[0], axis(2) - v->position[2]));
                    sinks = std::max(sinks, std::fabs(axis(1) - v->position[1]));
                }
            }
            std::printf("  %s: on the ground it slides %.1f mm, rises or sinks %.1f mm\n", name, 1000.0 * static_cast<double>(slides), 1000.0 * static_cast<double>(sinks));
            CHECK(slides < 0.0016f && sinks < 0.0005f);
        }
    }
}
} // namespace

int main()
{
    TestTable();
    TestShipped();
    TestFlight();
    TestCat();
    TestWays();
    TestPaws();
    TestWary();
    TestBodies();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
