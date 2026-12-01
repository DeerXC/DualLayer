// test_town_player.cpp - the camera clearance of the town (scene/TownPlayer.h) and the traveller (scene/Avatar.h): the
// mesh of the figure, its gait, its poses and the smoothing behind them (no window, no GPU). g++ -std=c++20 -Wall
// -Wextra -I src tests/test_town_player.cpp -o test_town_player MSVC (Developer PowerShell):  .\tests\run_tests.ps1
// -Only town_player
// What is checked about the figure: - the mesh: 4,000 to 8,000 triangles, every batch inside the buffers of the
//   renderer, every index in range, every number finite, every normal a unit vector, and the normals agree with the
//   faces (the winding is right); - the stature: 1.72 m standing, boots on the floor, nothing under it, nothing above
//   it in any pose that is on the ground; - the gait: a cycle of steps with the foot on the ground moving back at the
//   speed of the body (it does not slide), the stride and the cadence of the speeds of the body, the hips never so low
//   that a leg cannot reach, the feet never under the floor, the phase going on by the metres moved; - the poses:
//   rising (knee up), falling (reach down), landing (hips and knees down), the push-off of a jump and the reach before
//   the floor, the lean of a start, a stop and a turn, the raised lantern, the cloak (wind, lift,
//   lag), and the figure in both moments; - the objects: the batches and the lantern in the hand, the colours of the
//   cloak (blue-grey outside, ochre inside).
// Returns 1 when a check fails.

#include "check.h"
#include "scene/TownPlayer.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>

using namespace dl;
using namespace dl::town;

static void Quad(TriMesh& mesh, Vec3 a, Vec3 b, Vec3 c, Vec3 d)
{
    mesh.Add(a, b, c);
    mesh.Add(a, c, d);
}

namespace
{

struct Extent
{
    float lo[3] = {1.0e9f, 1.0e9f, 1.0e9f};
    float hi[3] = {-1.0e9f, -1.0e9f, -1.0e9f};
};

Extent ExtentOf(const TravellerMesh& m, bool includeAll = true)
{
    Extent e;
    for (const figure::Batch& b : m.batch)
    {
        for (const figure::Vertex& v : b.v)
        {
            for (int k = 0; k < 3; ++k)
            {
                e.lo[k] = std::fmin(e.lo[k], v.p[k]);
                e.hi[k] = std::fmax(e.hi[k], v.p[k]);
            }
        }
    }
    (void)includeAll;
    return e;
}

/// The mesh of a figure that stands (or runs) on the floor at the origin.
TravellerMesh Build(const TravellerInput& in, TravellerFacts* facts = nullptr)
{
    TravellerMesh m;
    BuildTraveller(in, {0.0f, 0.0f, 0.0f}, m, facts);
    return m;
}

TravellerInput Gait(float speed, float phase)
{
    TravellerInput in;
    in.speed = speed;
    in.phase = phase;
    in.seconds = 0.7f;
    return in;
}

bool MeshIsSound(const TravellerMesh& m)
{
    for (const figure::Batch& b : m.batch)
    {
        if (b.v.size() > static_cast<std::size_t>(kFigureVertexCap) ||
            b.i.size() > static_cast<std::size_t>(kFigureIndexCap) || b.i.size() % 3 != 0)
        {
            return false;
        }
        for (const std::uint32_t i : b.i)
        {
            if (i >= b.v.size())
            {
                return false;
            }
        }
        for (const figure::Vertex& v : b.v)
        {
            const float l = std::sqrt(v.n[0] * v.n[0] + v.n[1] * v.n[1] + v.n[2] * v.n[2]);
            if (!std::isfinite(v.p[0]) || !std::isfinite(v.p[1]) || !std::isfinite(v.p[2]) || !std::isfinite(l) ||
                std::fabs(l - 1.0f) > 1.0e-3f)
            {
                return false;
            }
        }
    }
    return true;
}

/// The share of the triangles of the figure whose face looks the way that their vertex normals do (0 .. 1).
float WindingAgrees(const TravellerMesh& m)
{
    long agree = 0;
    long total = 0;
    for (const figure::Batch& b : m.batch)
    {
        for (std::size_t t = 0; t + 2 < b.i.size(); t += 3)
        {
            const figure::Vertex& a = b.v[b.i[t]];
            const figure::Vertex& c = b.v[b.i[t + 1]];
            const figure::Vertex& d = b.v[b.i[t + 2]];
            const Vec3 pa{a.p[0], a.p[1], a.p[2]};
            const Vec3 pc{c.p[0], c.p[1], c.p[2]};
            const Vec3 pd{d.p[0], d.p[1], d.p[2]};
            const Vec3 f = figure::Cross(figure::Sub(pc, pa), figure::Sub(pd, pa));
            if (figure::Length(f) < 1.0e-9f)
            {
                continue;
            }
            const Vec3 n{a.n[0] + c.n[0] + d.n[0], a.n[1] + c.n[1] + d.n[1], a.n[2] + c.n[2] + d.n[2]};
            ++total;
            agree += figure::Dot(f, n) > 0.0f ? 1 : 0;
        }
    }
    return total > 0 ? static_cast<float>(agree) / static_cast<float>(total) : 0.0f;
}

} // namespace

static void TestMesh()
{
    const TravellerMesh stand = Build(Gait(0.0f, 0.0f));
    const std::size_t tris = stand.Triangles();
    std::printf("  the traveller: %zu triangles in %d batches\n", tris, kFigureSlots);
    CHECK(tris >= 4000 && tris <= 8000);
    CHECK(MeshIsSound(stand));
    CHECK(WindingAgrees(stand) > 0.995f);
    for (int slot = 0; slot < kFigureSlots; ++slot)
    {
        CHECK(stand.batch[static_cast<std::size_t>(slot)].Triangles() > 0);
    }
    // the stature: 1.72 m from the soles to the top of the hood, standing; the boots stand on the floor; the hood is
    // highest
    const Extent e = ExtentOf(stand);
    std::printf("  standing: from %.3f to %.3f m, x %.2f .. %.2f, z %.2f .. %.2f\n", static_cast<double>(e.lo[1]),
                static_cast<double>(e.hi[1]), static_cast<double>(e.lo[0]), static_cast<double>(e.hi[0]),
                static_cast<double>(e.lo[2]), static_cast<double>(e.hi[2]));
    CHECK(std::fabs(e.hi[1] - kAvatarStature) < 0.02f);
    CHECK(e.lo[1] > -0.02f && e.lo[1] < 0.03f);
    float hoodTop = -1.0f;
    for (const figure::Vertex& v : stand.batch[static_cast<std::size_t>(Slot::Hood)].v)
    {
        hoodTop = std::fmax(hoodTop, v.p[1]);
    }
    CHECK(std::fabs(hoodTop - e.hi[1]) < 0.01f); // nothing is higher than the hood
    CHECK(e.hi[0] - e.lo[0] < 1.0f && e.hi[0] - e.lo[0] > 0.7f); // a cloak of about 0.8 m across at the hem
    // the cloak: blue-grey outside, ochre inside (the lining is the warmer of the two, and never as bright as the
    // flame)
    const avatar_detail::Colour outside = avatar_detail::SlotColour(static_cast<int>(Slot::Cloak));
    const avatar_detail::Colour inside = avatar_detail::SlotColour(static_cast<int>(Slot::Lining));
    CHECK(outside.b > outside.r + 0.15f && inside.r > inside.b + 0.3f && inside.r < 0.8f && inside.g < 0.6f);
    // the figure is the same at any place and turn: put 10 m away and turned a quarter, the same shape
    TravellerMesh moved;
    BuildTraveller(Gait(0.0f, 0.0f), {10.0f, 3.0f, -4.0f}, moved);
    const Extent f = ExtentOf(moved);
    CHECK(std::fabs((f.hi[1] - f.lo[1]) - (e.hi[1] - e.lo[1])) < 1.0e-4f);
    CHECK(std::fabs(f.lo[1] - 3.0f - e.lo[1]) < 1.0e-4f);
    TravellerInput turned = Gait(0.0f, 0.0f);
    turned.yaw = 1.5707963f; // facing +x: the depth of the cloak is along x now
    const Extent g = ExtentOf(Build(turned));
    CHECK(std::fabs((g.hi[0] - g.lo[0]) - (e.hi[2] - e.lo[2])) < 0.02f);
    // no NaN for nonsense: a huge speed, a negative one, a phase that is far out
    TravellerInput odd = Gait(1000.0f, 1.0e6f);
    odd.turn = 1.0e3f;
    odd.billow = 50.0f;
    odd.landWeight = 9.0f;
    odd.air = 5.0f;
    CHECK(MeshIsSound(Build(odd)));
    odd = Gait(-5.0f, -3.7f);
    CHECK(MeshIsSound(Build(odd)));
}

static void TestGait()
{
    // the numbers of the cycle for the speeds of the game (the walking speed 4.4 m/s, a sprint 6.7): a jog of about 3.1
    // steps a second, a sprint of about 3.3, a stroll of 2 to 2.6
    const auto cadence = [](float v) { return 2.0f * v / GaitStride(v); };
    CHECK(cadence(4.4f) > 2.8f && cadence(4.4f) < 3.5f);
    CHECK(cadence(6.7f) > 3.0f && cadence(6.7f) < 3.8f);
    CHECK(cadence(1.5f) > 1.8f && cadence(1.5f) < 3.0f);
    // two feet on the ground at times, then both in the air at times
    CHECK(GaitStance(1.0f) > 0.5f && GaitStance(6.7f) < 0.3f);
    // a foot on the ground moves back, from the body, at the speed of the body: it stays where it is
    for (const float v : {1.0f, 2.5f, 4.4f, 6.7f})
    {
        const float stance = GaitStance(v);
        float worst = 0.0f;
        for (int k = 1; k < 20; ++k)
        {
            const float p = stance * static_cast<float>(k) / 20.0f;
            const float h = 1.0e-3f;
            // metres of ankle per cycle
            const float dz = (GaitLegPath(p + h, v).z - GaitLegPath(p - h, v).z) / (2.0f * h);
            // the body's speed + the ankle's
            const float groundSpeed = v + dz * v / GaitStride(v);
            worst = std::fmax(worst, std::fabs(groundSpeed) / v);
            // the heel is lifted at the end of the stance but the foot stays down
            CHECK(GaitLegPath(p, v).y < kAnkle + 0.17f);
        }
        std::printf("  v = %.1f: stride %.2f m, stance %.2f, a foot slides by at most %.1f%%\n", static_cast<double>(v),
                    static_cast<double>(GaitStride(v)), static_cast<double>(stance),
                    static_cast<double>(100.0f * worst));
        CHECK(worst < 0.05f);
    }
    // the legs: in a whole cycle at each speed every ankle is reached, the hips are as high as the legs let them (the
    // lowest is not far below the highest), the feet are not under the floor, and the foot of the stance is on the
    // floor
    for (const float v : {0.5f, 1.5f, 3.0f, 4.4f, 6.7f})
    {
        float hipLo = 1.0e9f;
        float hipHi = -1.0e9f;
        float lowest = 1.0e9f;
        float stanceOff = 0.0f;
        float lowestAnkle = 1.0e9f;
        for (int k = 0; k < 32; ++k)
        {
            const float p = static_cast<float>(k) / 32.0f;
            TravellerFacts facts;
            const TravellerMesh m = Build(Gait(v, p), &facts);
            hipLo = std::fmin(hipLo, facts.hipHeight);
            hipHi = std::fmax(hipHi, facts.hipHeight);
            lowest = std::fmin(lowest, ExtentOf(m).lo[1]);
            CHECK(MeshIsSound(m));
            // the foot of the stance (before the heel comes up) is at the height of the ankle over the floor, and no
            // ankle is under it
            lowestAnkle = std::fmin(lowestAnkle, std::fmin(facts.leftFoot.y, facts.rightFoot.y));
            const float u = p / GaitStance(v);
            if (u > 0.05f && u < 0.5f)
            {
                stanceOff = std::fmax(stanceOff, std::fabs(facts.rightFoot.y - kAnkle));
            }
        }
        std::printf("  v = %.1f: hips %.2f .. %.2f m, lowest point %.3f m, the foot of the stance %.3f m off\n",
                    static_cast<double>(v), static_cast<double>(hipLo), static_cast<double>(hipHi),
                    static_cast<double>(lowest), static_cast<double>(stanceOff));
        CHECK(hipHi - hipLo < 0.16f && hipLo > 0.70f);
        CHECK(lowest > -0.03f && lowestAnkle > kAnkle - 0.02f);
        CHECK(stanceOff < 0.03f);
    }
    // two feet that cross: the right foot is half a cycle from the left one
    TravellerFacts a;
    TravellerFacts b;
    Build(Gait(4.4f, 0.0f), &a);
    Build(Gait(4.4f, 0.5f), &b);
    CHECK(std::fabs(a.rightFoot.z - b.leftFoot.z) < 0.01f && std::fabs(a.leftFoot.z - b.rightFoot.z) < 0.01f);
    // the phase goes on by the metres moved: a cycle is a stride; it does not go on when nothing moves; it wraps
    float phase = 0.0f;
    const float stride = GaitStride(4.4f);
    phase = AdvanceGait(phase, stride * 0.25f, 4.4f);
    CHECK(std::fabs(phase - 0.25f) < 1.0e-4f);
    phase = AdvanceGait(phase, 0.0f, 4.4f);
    CHECK(std::fabs(phase - 0.25f) < 1.0e-6f);
    phase = AdvanceGait(phase, stride * 0.85f, 4.4f);
    CHECK(phase >= 0.0f && phase < 1.0f && std::fabs(phase - 0.10f) < 1.0e-3f);
    CHECK(AdvanceGait(0.3f, std::numeric_limits<float>::quiet_NaN(), 4.4f) == 0.3f);
    CHECK(AdvanceGait(0.3f, -1.0f, 4.4f) == 0.3f);
    // the reach of the legs
    CHECK(!SolveLeg(0.0f, 0.95f).reached && SolveLeg(0.2f, 0.7f).reached && SolveLeg(0.2f, 0.7f).knee > 0.0f);
}

static void TestPoses()
{
    TravellerFacts stand;
    const TravellerMesh standing = Build(Gait(0.0f, 0.0f), &stand);
    CHECK(std::fabs(stand.hipHeight - kStandHip) < 0.01f);
    // the stance of a landing: the hips come down and the feet stay on the floor
    TravellerInput land = Gait(0.0f, 0.0f);
    land.landWeight = 0.9f;
    TravellerFacts crouched;
    const TravellerMesh crouching = Build(land, &crouched);
    CHECK(crouched.hipHeight < stand.hipHeight - 0.15f);
    CHECK(std::fabs(std::fmin(crouched.leftFoot.y, crouched.rightFoot.y) - kAnkle) < 0.02f);
    CHECK(ExtentOf(crouching).lo[1] > -0.03f && MeshIsSound(crouching));
    // rising: the leading knee is up and forward; falling: the legs reach down for the floor
    TravellerInput up = Gait(0.0f, 0.0f);
    up.grounded = false;
    up.air = 1.0f;
    up.verticalSpeed = 9.0f;
    up.billow = -0.3f;
    TravellerFacts rising;
    const TravellerMesh rise = Build(up, &rising);
    TravellerInput down = up;
    down.verticalSpeed = -9.0f;
    down.billow = 0.7f;
    TravellerFacts falling;
    const TravellerMesh fall = Build(down, &falling);
    // the knee comes up, the foot with it, forward
    CHECK(rising.leftFoot.y > kAnkle + 0.25f && rising.leftFoot.z > 0.1f);
    CHECK(falling.leftFoot.y < rising.leftFoot.y - 0.2f && falling.rightFoot.y < kAnkle + 0.20f); // the legs reach down
    CHECK(MeshIsSound(rise) && MeshIsSound(fall) && WindingAgrees(rise) > 0.99f && WindingAgrees(fall) > 0.99f);
    // the push-off: the legs are low and straight at the take-off and are drawn up (the foot is lower at launch 1 than
    // at launch 0); the reach: the feet go lower and forward before the floor comes (landSoon)
    {
        TravellerInput a = up;
        a.verticalSpeed = 6.0f;
        TravellerFacts free;
        TravellerFacts pushing;
        Build(a, &free);
        a.launch = 1.0f;
        const TravellerMesh push = Build(a, &pushing);
        CHECK(pushing.leftFoot.y < free.leftFoot.y - 0.15f && pushing.rightFoot.y < free.rightFoot.y - 0.08f);
        CHECK(MeshIsSound(push) && WindingAgrees(push) > 0.99f);
        TravellerInput b = down;
        b.verticalSpeed = -8.0f;
        TravellerFacts early;
        TravellerFacts reaching;
        Build(b, &early);
        b.landSoon = 1.0f;
        const TravellerMesh reach = Build(b, &reaching);
        CHECK(reaching.leftFoot.y < early.leftFoot.y - 0.05f && reaching.leftFoot.z > early.leftFoot.z + 0.05f);
        CHECK(reaching.hipHeight < early.hipHeight + 1.0e-4f);
        CHECK(MeshIsSound(reach) && WindingAgrees(reach) > 0.99f);
    }
    // the lean: a start leans forward, a stop back, a turn at speed into the turn (the top of the hood goes with it)
    {
        const auto hoodAt = [](const TravellerMesh& m)
        {
            float top = -1.0f;
            float z = 0.0f;
            float x = 0.0f;
            for (const figure::Vertex& v : m.batch[static_cast<std::size_t>(Slot::Hood)].v)
            {
                if (v.p[1] > top)
                {
                    top = v.p[1];
                    z = v.p[2];
                    x = v.p[0];
                }
            }
            return Vec3{x, top, z};
        };
        TravellerInput start = Gait(2.0f, 0.3f);
        const Vec3 level = hoodAt(Build(start));
        start.accel = 1.0f;
        const Vec3 forward = hoodAt(Build(start));
        start.accel = -1.0f;
        const Vec3 back = hoodAt(Build(start));
        CHECK(forward.z > level.z + 0.03f && back.z < level.z - 0.03f);
        TravellerInput turning = Gait(4.4f, 0.3f);
        const Vec3 straight = hoodAt(Build(turning));
        turning.turn = 4.0f;
        const Vec3 right = hoodAt(Build(turning));
        turning.turn = -4.0f;
        const Vec3 left = hoodAt(Build(turning));
        CHECK(right.x > straight.x + 0.02f && left.x < straight.x - 0.02f);
        TravellerInput still = Gait(0.0f, 0.0f);
        still.turn = 6.0f;
        CHECK(std::fabs(hoodAt(Build(still)).x - hoodAt(Build(Gait(0.0f, 0.0f))).x) < 0.01f); // not when he stands
    }
    // the cloak: the wind of a run lays it out behind him; a fall lifts it; a landing makes it poof; a turn lags
    const auto cloakBack = [](const TravellerMesh& m) // the furthest back that the cloak goes
    {
        float z = 1.0e9f;
        for (const figure::Vertex& v : m.batch[static_cast<std::size_t>(Slot::Cloak)].v)
        {
            z = std::fmin(z, v.p[2]);
        }
        return z;
    };
    const auto cloakWide = [](const TravellerMesh& m)
    {
        float lo = 1.0e9f;
        float hi = -1.0e9f;
        for (const figure::Vertex& v : m.batch[static_cast<std::size_t>(Slot::Cloak)].v)
        {
            lo = std::fmin(lo, v.p[0]);
            hi = std::fmax(hi, v.p[0]);
        }
        return hi - lo;
    };
    const float restBack = cloakBack(standing);
    const float runBack = cloakBack(Build(Gait(4.4f, 0.2f)));
    const float sprintBack = cloakBack(Build(Gait(6.7f, 0.2f)));
    std::printf("  the cloak goes back to z = %.2f standing, %.2f at a run, %.2f at a sprint\n",
                static_cast<double>(restBack), static_cast<double>(runBack), static_cast<double>(sprintBack));
    CHECK(runBack < restBack - 0.12f && sprintBack < runBack - 0.12f && sprintBack > -1.3f);
    CHECK(cloakWide(fall) > cloakWide(standing) + 0.08f);   // a fall lifts the cloak out
    CHECK(cloakWide(rise) < cloakWide(fall));
    CHECK(cloakWide(crouching) > cloakWide(standing) + 0.04f); // a landing poofs it
    TravellerInput turn = Gait(0.0f, 0.0f);
    turn.turn = 6.0f;
    const Extent t0 = ExtentOf(standing);
    const Extent t1 = ExtentOf(Build(turn));
    CHECK(std::fabs(t1.lo[0] - t0.lo[0]) + std::fabs(t1.hi[0] - t0.hi[0]) > 0.03f); // the hem swings out of its place
    // the lantern: in the right hand at the hip, and raised with H: the hand goes up and ahead
    TravellerInput raised = Gait(0.0f, 0.0f);
    raised.raise = 1.0f;
    TravellerFacts high;
    Build(raised, &high);
    CHECK(stand.hand.x > 0.1f && stand.hand.z > 0.25f && stand.hand.y > 0.9f && stand.hand.y < 1.2f);
    CHECK(high.hand.y > stand.hand.y + 0.3f);
    // a body that runs leans forward: the top of the hood is ahead of the heels
    const auto leanOf = [](const TravellerMesh& m)
    {
        float top = -1.0f;
        float z = 0.0f;
        for (const figure::Vertex& v : m.batch[static_cast<std::size_t>(Slot::Hood)].v)
        {
            if (v.p[1] > top)
            {
                top = v.p[1];
                z = v.p[2];
            }
        }
        return z;
    };
    CHECK(leanOf(Build(Gait(6.7f, 0.3f))) > leanOf(standing) + 0.08f);
    // every pose of every speed is sound (a sweep over the phase and the pose)
    for (int pose = 0; pose < 4; ++pose)
    {
        for (int k = 0; k < 8; ++k)
        {
            TravellerInput in = Gait(pose == 0 ? 0.0f : 3.0f * static_cast<float>(pose), static_cast<float>(k) / 8.0f);
            in.air = pose == 3 ? 1.0f : 0.0f;
            in.grounded = pose != 3;
            in.verticalSpeed = pose == 3 ? 4.0f - static_cast<float>(k) : 0.0f;
            in.billow = pose == 3 ? AvatarBillowOf(in.verticalSpeed) : 0.0f;
            in.raise = k % 2 == 0 ? 0.0f : 1.0f;
            in.carried = k != 5;
            CHECK(MeshIsSound(Build(in)));
        }
    }
}

static void TestObjects()
{
    TriMesh floor;
    Quad(floor, {-6, 0, -6}, {6, 0, -6}, {6, 0, 6}, {-6, 0, 6});
    floor.Build();
    Moments ground(&floor, &floor);
    Player body;
    body.SetTown(&ground);
    body.SetSpawn({0, 0, 0});
    body.Respawn();
    for (int i = 0; i < 30; ++i)
    {
        body.Update({}, {0, 0, 1}, 0, 1.0f / 120.0f);
    }
    CHECK(body.Grounded());
    scene::SceneObject o[64]{};
    Flame f;
    f.on = true;
    f.yaw = 0.5f;
    f.tilt = 0.3f;
    TravellerMesh mesh;
    Vec3 lamp{};
    // the table: one object for each batch, the lantern in the hand and its flame; no room: nothing, the count as it
    // was
    const int bare =
        AddTownAvatar(o, 0, 64, body, 0.0f, 0.0f, 0.0f, false, nullptr, 0.0f, 0.0f, nullptr, nullptr, &mesh);
    CHECK(bare == kFigureSlots);
    const int lit = AddTownAvatar(o, 0, 64, body, 0.0f, 0.0f, 0.0f, true, &f, 0.0f, 0.0f, &lamp, nullptr, &mesh);
    CHECK(lit == kFigureSlots + kLanternModelObjects + kFlameObjects);
    CHECK(AddTownAvatar(o, 2, 20, body, 0.0f, 0.0f, 0.0f, true, nullptr, 0.0f, 0.0f, nullptr, nullptr, &mesh) == 2);
    CHECK(AddTownAvatar(o, 0, kFigureSlots + kLanternModelObjects - 1, body, 0.0f, 0.0f, 0.0f, true, nullptr, 0.0f,
                        0.0f, nullptr, nullptr, &mesh) == 0);
    CHECK(AddTownAvatar(nullptr, 0, 64, body, 0.0f, 0.0f, 0.0f, true, nullptr, 0.0f, 0.0f, nullptr, nullptr, &mesh) ==
          0);
    CHECK(AddTownAvatar(o, 0, 64, body, 0.0f, 0.0f, 0.0f, true, nullptr, 0.0f, 0.0f, nullptr, nullptr, nullptr) == 0);
    // the batches of the figure: shapes Figure0 .. Figure7, no place of their own, the colours of their materials, not
    // "the city" (a glow of a few thousandths keeps the figure from taking the tint and the moss of the stone of the
    // layer)
    bool shapes = true;
    for (int k = 0; k < kFigureSlots; ++k)
    {
        shapes = shapes && static_cast<int>(o[k].shape) == static_cast<int>(scene::ShapeKind::Figure0) + k &&
                 o[k].scale[0] == 1.0f && o[k].position[0] == 0.0f && o[k].tilt == 0.0f && o[k].yaw == 0.0f &&
                 o[k].glow > 0.0f && o[k].glow < 0.05f && o[k].layerMask == scene::kLayerBoth;
    }
    CHECK(shapes);
    // blue-grey cloak, ochre lining
    CHECK(o[0].colorSrgb[2] > o[0].colorSrgb[0] && o[1].colorSrgb[0] > o[1].colorSrgb[2]);
    // the lantern is in the right hand: ahead, to the right, under the shoulder; and the hand sets the ring of the
    // lantern
    CHECK(lamp.x > 0.15f && lamp.z > 0.2f && lamp.y > 0.5f && lamp.y < 1.1f);
    // the lantern is the brightest thing on the figure
    float glow = 0.0f;
    for (int i = kFigureSlots; i < lit; ++i)
    {
        glow = std::fmax(glow, o[i].glow);
    }
    CHECK(glow > 1.5f);
    // the lantern never touches the floor while he runs, and it swings with the stride
    float lowest = 10.0f;
    float front = -10.0f;
    float back = 10.0f;
    for (int step = 0; step < 8; ++step)
    {
        Vec3 glass{};
        AddTownAvatar(o, 0, 64, body, 0.0f, static_cast<float>(step) / 8.0f, 4.4f, true, nullptr, 0.0f, 0.0f, &glass,
                      nullptr, &mesh);
        for (int i = kFigureSlots; i < kFigureSlots + kLanternModelObjects; ++i)
        {
            lowest = std::fmin(lowest, o[i].position[1] - 0.5f * o[i].scale[1]);
        }
        front = std::fmax(front, glass.z);
        back = std::fmin(back, glass.z);
    }
    CHECK(lowest > 0.25f);
    CHECK(front - back > 0.05f);
}

static void TestMotionState()
{
    TriMesh floor;
    Quad(floor, {-6, 0, -6}, {6, 0, -6}, {6, 0, 6}, {-6, 0, 6});
    floor.Build();
    Moments ground(&floor, &floor);
    Player body;
    body.SetTown(&ground);
    body.SetSpawn({0, 0, 0});
    body.Respawn();
    for (int i = 0; i < 30; ++i)
    {
        body.Update({}, {0, 0, 1}, 0, 1.0f / 120.0f);
    }
    // the smoothing: a turn to the right leans the cloak and dies away; the air pose comes in quickly and goes out a
    // little slower; the lift of the cloak follows the fall
    AvatarMotionState m;
    m.Reset(0.0f);
    float yaw = 0.0f;
    for (int i = 0; i < 12; ++i)
    {
        yaw += 0.1f; // 6 rad/s to the right
        m.Update(body, yaw, 1.0f / 60.0f);
    }
    CHECK(m.Get().turn > 1.5f && m.Get().turn < 6.5f);
    for (int i = 0; i < 90; ++i)
    {
        m.Update(body, yaw, 1.0f / 60.0f);
    }
    CHECK(std::fabs(m.Get().turn) < 0.05f);
    const Player flying; // in the air
    for (int i = 0; i < 6; ++i)
    {
        m.Update(flying, yaw, 1.0f / 60.0f);
    }
    CHECK(m.Get().air > 0.6f);
    for (int i = 0; i < 40; ++i)
    {
        m.Update(body, yaw, 1.0f / 60.0f);
    }
    CHECK(m.Get().air < 0.05f);
    // the acceleration: a start is +, a stop is -, a body that stands still is 0, and the air has none
    {
        AvatarMotionState a;
        a.Reset(0.0f);
        Player running;
        running.SetTown(&ground);
        running.SetSpawn({0, 0, 0});
        running.Respawn();
        Player::Input go;
        go.moveForward = 1.0f;
        float peak = 0.0f;
        for (int i = 0; i < 12; ++i)
        {
            running.Update(go, {0, 0, 1}, 0, 1.0f / 60.0f);
            a.Update(running, 0.0f, 1.0f / 60.0f);
            peak = std::fmax(peak, a.Get().accel);
        }
        CHECK(peak > 0.5f);
        for (int i = 0; i < 60; ++i)
        {
            running.Update(go, {0, 0, 1}, 0, 1.0f / 60.0f);
            a.Update(running, 0.0f, 1.0f / 60.0f);
        }
        CHECK(std::fabs(a.Get().accel) < 0.05f); // at full speed there is no acceleration
        float low = 0.0f;
        for (int i = 0; i < 12; ++i)
        {
            running.Update({}, {0, 0, 1}, 0, 1.0f / 60.0f);
            a.Update(running, 0.0f, 1.0f / 60.0f);
            low = std::fmin(low, a.Get().accel);
        }
        CHECK(low < -0.5f);
    }
    // nonsense changes nothing
    const float before = m.Get().turn;
    m.Update(body, std::numeric_limits<float>::quiet_NaN(), 1.0f / 60.0f);
    m.Update(body, yaw, 0.0f);
    CHECK(m.Get().turn == before);
    // the turn goes the short way round: from just under pi to just over it is a small step
    m.Reset(3.1f);
    m.Update(body, -3.1f, 1.0f / 60.0f);
    CHECK(std::fabs(m.Get().turn) < 8.0f * 0.2f);
    // the lift that a vertical speed gives the cloak
    CHECK(AvatarBillowOf(13.0f) < 0.0f && AvatarBillowOf(-13.0f) > 0.8f && AvatarBillowOf(-100.0f) == 1.0f);
}

int main()
{
    TriMesh b;
    Quad(b, {-2, -1, -2}, {2, -1, -2}, {2, 3, -2}, {-2, 3, -2});
    b.Build();
    const Moments m(nullptr, &b);
    const Vec3 eye{0, 1, 0};
    const Vec3 forward{0, 0, 1};
    CHECK(CameraClearDistance(m, eye, forward, 4, 0, false) == 4.0f);
    const float blocked = CameraClearDistance(m, eye, forward, 4, 1, false);
    CHECK(blocked > 1.5f && blocked < 1.81f);
    CHECK(CameraClearDistance(m, eye, forward, 4, 0, true) == blocked);
    CHECK(CameraClearDistance(m, {0, 1, -2}, forward, 4, 1, false) == 0.0f);
    TestMesh();
    TestGait();
    TestPoses();
    TestObjects();
    TestMotionState();
    std::printf("town_player: %d passed, %d failed\n", g_passed, g_failed);
    return g_failed != 0 ? 1 : 0;
}
