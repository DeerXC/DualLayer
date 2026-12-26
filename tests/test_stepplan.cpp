// test_stepplan.cpp - the landing places on a stair (src/render/StepPlan.h).
// Build (from the repository root): g++ -std=c++20 -O2 -Wall -Wextra -Isrc tests/test_stepplan.cpp src/render/StepPlan.cpp -o test_stepplan
#include "render/StepPlan.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace
{

int g_passed = 0;
int g_failed = 0;

void Check(bool ok, const char* what, int line)
{
    ok ? ++g_passed : ++g_failed;
    if (!ok)
    {
        std::printf("FAILED line %d: %s\n", line, what);
    }
}
#define CHECK(x) Check((x), #x, __LINE__)

constexpr float kRiser = 0.17f;
constexpr float kGoing = 0.32f;
constexpr float kGrade = kRiser / kGoing;

/// A stair from z = 0 on; its treads are level with the ramp at their middles, as the town's are.
bool Tread(float, float z, float top, float bottom, float& y)
{
    y = z < 0.0f ? 0.0f : kRiser * (std::floor(z / kGoing) + 0.5f);
    return y <= top && y >= bottom;
}

bool Ramp(float, float z, float top, float bottom, float& y)
{
    y = std::max(z, 0.0f) * kGrade;
    return y <= top && y >= bottom;
}

void TestSupport()
{
    const dl::StepPlanSettings s;
    for (float z = 1.0f; z < 1.64f; z += 0.013f)
    {
        float y = 0.0f;
        const float d = dl::Support(Tread, 0.0f, z, 0.0f, 1.0f, 3.0f, -3.0f, s, y);
        const float ball = z + d;
        const float from = std::floor(ball / kGoing) * kGoing;
        CHECK(std::fabs(d) <= 0.5f * kGoing + 0.011f);
        CHECK(ball - s.heel >= from - 1.0e-4f && ball + s.tip <= from + kGoing + 1.0e-4f); // the whole foot on a tread
        CHECK(std::fabs(y - kRiser * (std::floor(ball / kGoing) + 0.5f)) < 1.0e-5f);
    }
    float y = 9.0f;
    CHECK(dl::Support(Tread, 0.0f, -2.0f, 0.0f, 1.0f, 3.0f, -3.0f, s, y) == 0.0f && y == 0.0f); // level ground: as it is
}

/// Walks up (or down) the stair: every foot stands still on one tread, whole, and moves on without a jump.
/// `over`: how far the body hangs over its ramp. `keyed`: the clip's stride for one of the stair's, a clip of other treads: its ramp is as much flatter or steeper.
void TestWalk(float way, float steps, float shift, float keyed, float over)
{
    dl::StepPlan plan;
    dl::StepPlanInput in;
    in.stair = true;
    in.yaw = way > 0.0f ? 0.0f : 3.14159265f;
    in.stride.loop = 2.0f * steps * kGoing;
    in.stride.keyed = keyed * in.stride.loop;
    in.stride.contact = 0.2f;
    in.stride.duty = 0.5f;
    in.stride.grade = way * kGrade / keyed;
    float z = way > 0.0f ? 3.0f + shift : 14.0f + shift;
    float last[2][4] = {};
    bool stood[2] = {false, false};
    const float dt = 1.0f / 60.0f;
    float phase = 0.0f;
    const dl::StepPlanSettings s;
    for (int f = 0; f < 240; ++f)
    {
        const float moved = 2.0f * dt;
        z += way * moved;
        phase += moved / in.stride.loop;
        in.cycle = phase - std::floor(phase);
        in.feet[2] = z;
        Ramp(0.0f, z, 99.0f, -99.0f, in.feet[1]);
        in.feet[1] += over;
        plan.Update(in, Tread, Ramp);
        for (int k = 0; k < 2; ++k)
        {
            const float p = in.cycle + 0.5f * static_cast<float>(k) - std::floor(in.cycle + 0.5f * static_cast<float>(k));
            const dl::StepPlan::Foot& foot = plan.Of(k);
            CHECK(foot.planned);
            const bool stands = p < in.stride.duty;
            const float under = in.stride.contact - p * in.stride.keyed;
            const float at[3] = {foot.x, in.feet[1] + in.stride.grade * under + foot.lift, z + way * under + foot.z};
            if (stands && f > 60)
            {
                const float tread = std::floor(at[2] / kGoing);
                CHECK(std::fabs(at[1] - kRiser * (tread + 0.5f)) < 2.0e-3f); // on its height
                CHECK(way * (at[2] - tread * kGoing) + (way < 0.0f ? kGoing : 0.0f) >= s.heel - 2.0e-3f);
                CHECK(way * (at[2] - tread * kGoing) + (way < 0.0f ? kGoing : 0.0f) <= kGoing - s.tip + 2.0e-3f);
                if (stood[k])
                {
                    CHECK(std::fabs(at[2] - last[k][2]) < 1.0e-3f && std::fabs(at[1] - last[k][1]) < 1.0e-3f); // still
                }
            }
            if (f > 60)
            {
                CHECK(std::fabs(foot.z - last[k][0]) < 0.06f); // the offset never jumps
                CHECK(std::fabs(foot.lift - last[k][3]) < 0.06f);
            }
            last[k][0] = foot.z;
            last[k][1] = at[1];
            last[k][2] = at[2];
            last[k][3] = foot.lift;
            stood[k] = stands;
        }
    }
    in.stair = false;
    plan.Update(in, Tread, Ramp);
    CHECK(!plan.Of(0).planned && !plan.Of(1).planned && plan.Early() == 0.0f);
}

/// The body is pushed back (or on) by `push` metres in the frame a foot lands, so the foot is short of its landing. From 5 to 10 cm it
/// stays planned and goes the rest at twice the body's pace at the most. Returns whether the foot was that far short.
bool TestLandingShort(float push, float shift)
{
    dl::StepPlan plan;
    dl::StepPlanInput in;
    in.stair = true;
    in.stride.loop = in.stride.keyed = 4.0f * kGoing;
    in.stride.contact = 0.2f;
    in.stride.duty = 0.5f;
    in.stride.grade = kGrade;
    constexpr int kStrides = 2;    // cycles before the landing looked at, the left foot's
    constexpr int kAfter = 8;      // frames looked at from it on
    const float moved = 1.2f / 60.0f;
    float z = 3.0f + shift;
    float phase = 0.0f;
    float before = 0.0f;           // the offset of the frame before
    float at[kAfter + 1][2] = {};  // z and height in the world; [0]: with the offset it came with
    int landed = 0;
    while (landed < kAfter)
    {
        z += moved;
        phase += moved / in.stride.loop;
        if (landed == 0 && phase >= static_cast<float>(kStrides))
        {
            z += push;
        }
        in.cycle = phase - std::floor(phase);
        in.feet[2] = z;
        Ramp(0.0f, z, 99.0f, -99.0f, in.feet[1]);
        plan.Update(in, Tread, Ramp);
        const dl::StepPlan::Foot& foot = plan.Of(0);
        if (phase >= static_cast<float>(kStrides))
        {
            const float under = in.stride.contact - in.cycle * in.stride.keyed;
            if (landed == 0)
            {
                at[0][0] = z + under + before;
                if (at[0][0] - push - z > in.stride.contact + dl::StepPlanSettings{}.search)
                {
                    return false; // the push took the landing out of the leg's reach: given up by another rule
                }
            }
            ++landed;
            CHECK(foot.planned);
            at[landed][0] = z + under + foot.z;
            at[landed][1] = in.feet[1] + in.stride.grade * under + foot.lift;
        }
        before = foot.z;
    }
    const float place = at[kAfter][0];
    const float rest = std::fabs(place - at[0][0]);
    if (rest < 0.05f || rest > 0.1f)
    {
        return false;
    }
    const float most = 2.0f * moved;
    for (int i = 1; i <= kAfter; ++i)
    {
        CHECK(std::fabs(at[i][0] - at[i - 1][0]) <= most + 1.0e-4f);
        CHECK(std::fabs(at[i][0] - place) <= std::max(rest - most * static_cast<float>(i), 0.0f) + 1.0e-4f); // and no slower
    }
    CHECK(std::fabs(at[kAfter][1] - kRiser * (std::floor(place / kGoing) + 0.5f)) < 1.0e-3f); // on its tread
    return true;
}

/// A stop out of a run: the stride shortens and its foot stands for longer from frame to frame. A foot that has left
/// the ground stays in the air till its own landing: its place never jumps.
void TestSlowing(float way, float shift)
{
    dl::StepPlan plan;
    dl::StepPlanInput in;
    in.stair = true;
    in.yaw = way > 0.0f ? 0.0f : 3.14159265f;
    in.stride.contact = 0.2f;
    float z = way > 0.0f ? 3.0f + shift : 14.0f + shift;
    float phase = shift; // the brake comes at another moment of the step each time
    float last[2] = {};
    for (int f = 0; f < 110; ++f)
    {
        const float speed = std::clamp(2.4f - 0.35f * static_cast<float>(f - 90), 0.31f, 2.4f);
        const float slow = 1.0f - speed / 2.4f;
        in.stride.loop = in.stride.keyed = 4.0f * kGoing * (1.0f - 0.5f * slow);
        in.stride.duty = 0.35f + 0.25f * slow;
        in.stride.grade = way * kGrade;
        z += way * speed / 60.0f;
        phase += speed / 60.0f / in.stride.loop;
        in.cycle = phase - std::floor(phase);
        in.feet[2] = z;
        Ramp(0.0f, z, 99.0f, -99.0f, in.feet[1]);
        plan.Update(in, Tread, Ramp);
        for (int k = 0; k < 2; ++k)
        {
            if (f > 60)
            {
                CHECK(std::fabs(plan.Of(k).z - last[k]) < 0.12f);
            }
            last[k] = plan.Of(k).z;
        }
    }
}

/// Where a foot of the plan was in the frame before.
struct LastPlace
{
    bool planned = false;
    float at[3] = {}; ///< UNITS: metres: the ball of the foot in the world
};

/// A foot that the plan gives up is one that no leg holds where it stood last (the rule of StepPlan::Holds), once it has slid after her
/// along its tread as far as it does in a frame. `foot` is the plan's of this frame, on the stair of Ramp, whose treads run along x.
void CheckGivenUp(LastPlace& last, const dl::StepPlanInput& in, const dl::StepPlan::Foot& foot, int k)
{
    const dl::StepPlanSettings s;
    const float phase = in.cycle + 0.5f * static_cast<float>(k);
    const float p = phase - std::floor(phase);
    const float sx = std::sin(in.yaw);
    const float cx = std::cos(in.yaw);
    const float under = in.stride.contact - p * in.stride.keyed;
    if (last.planned && !foot.planned)
    {
        const float dz = last.at[2] - in.feet[2];
        float dx = last.at[0] - in.feet[0];
        const float off = dx * cx - dz * sx;
        dx -= (off - std::clamp(off, -s.aside, s.aside)) / cx;
        const float along = dx * sx + dz * cx;
        const float aside = dx * cx - dz * sx;
        const float height = last.at[1] - in.feet[1] - in.stride.grade * along;
        const bool held = along <= in.stride.contact * in.stride.loop / in.stride.keyed + s.search && along >= -s.behind &&
                          std::fabs(aside) <= 2.0f * s.aside && std::fabs(height) <= 0.3f;
        CHECK(!held);
    }
    last.planned = foot.planned;
    last.at[0] = in.feet[0] + sx * under + foot.x;
    last.at[1] = in.feet[1] + in.stride.grade * under + foot.lift;
    last.at[2] = in.feet[2] + cx * under + foot.z;
}

/// She climbs along a wall that she faces at 45 degrees, or bends her way by as much in 0.1 s: the leg is never pulled far to the side,
/// a foot that stands stays on the height of a tread, and nothing jumps.
void TestAside(bool wall, float side, float shift)
{
    dl::StepPlan plan;
    dl::StepPlanInput in;
    in.stair = true;
    in.stride.loop = in.stride.keyed = 4.0f * kGoing;
    in.stride.contact = 0.2f;
    in.stride.duty = 0.5f;
    const float turned = side * 0.785398f;
    int given = 0;
    bool had[2] = {false, false};
    float phase = shift;
    in.feet[2] = 3.0f;
    float last[2][2] = {};
    LastPlace places[2];
    const float dt = 1.0f / 60.0f;
    for (int f = 0; f < 200; ++f)
    {
        in.yaw = wall ? turned : turned * std::clamp((static_cast<float>(f) - 90.0f) / 6.0f, 0.0f, 1.0f);
        in.way[0] = wall ? 0.0f : 2.0f * dt * std::sin(in.yaw);
        in.way[1] = 2.0f * dt * (wall ? 1.0f : std::cos(in.yaw));
        in.stride.grade = kGrade * std::cos(in.yaw);
        in.feet[0] += in.way[0];
        in.feet[2] += in.way[1];
        Ramp(0.0f, in.feet[2], 99.0f, -99.0f, in.feet[1]);
        phase += 2.0f * dt / in.stride.loop;
        in.cycle = phase - std::floor(phase);
        plan.Update(in, Tread, Ramp);
        for (int k = 0; k < 2; ++k)
        {
            CheckGivenUp(places[k], in, plan.Of(k), k);
        }
        for (int k = 0; k < 2 && f > 60; ++k)
        {
            const dl::StepPlan::Foot& foot = plan.Of(k);
            if (!foot.planned) // given up near the end of its stance, too far from her: the foot IK has it
            {
                ++given;
                continue;
            }
            const float p = in.cycle + 0.5f * static_cast<float>(k) - std::floor(in.cycle + 0.5f * static_cast<float>(k));
            const float across = foot.x * std::cos(in.yaw) - foot.z * std::sin(in.yaw);
            CHECK(std::fabs(across) < 0.2f);
            if (p < in.stride.duty)
            {
                const float y = in.feet[1] + in.stride.grade * (in.stride.contact - p * in.stride.keyed) + foot.lift;
                CHECK(std::fabs(y / kRiser - 0.5f - std::round(y / kRiser - 0.5f)) < 0.02f);
            }
            CHECK(f == 61 || !had[k] || std::hypot(foot.x - last[k][0], foot.z - last[k][1]) < 0.12f);
            last[k][0] = foot.x;
            last[k][1] = foot.z;
        }
        had[0] = plan.Of(0).planned;
        had[1] = plan.Of(1).planned;
    }
    CHECK(given < 28); // a tenth of the frames, at the ends of stances
}

/// She turns round on the way up, `rate` radians a frame. The foot in the air goes on to its landing all the while: as it lands it is
/// no further off than a foot goes in a frame.
void TestTurning(float rate, float shift)
{
    dl::StepPlan plan;
    dl::StepPlanInput in;
    in.stair = true;
    in.stride.loop = in.stride.keyed = 4.0f * kGoing;
    in.stride.contact = 0.2f;
    in.stride.duty = 0.4f;
    in.feet[2] = 3.0f;
    const float metres = 3.0f / 60.0f; // a frame of a jog
    float phase = shift;
    float last[2][3] = {};
    bool had[2] = {false, false};
    bool stood[2] = {true, true};
    float at[2][2] = {};
    bool held[2] = {false, false};
    for (int f = 0; f < 90; ++f)
    {
        in.yaw = rate * std::clamp(static_cast<float>(f) - 40.0f, 0.0f, 3.0f / std::fabs(rate));
        in.way[0] = metres * std::sin(in.yaw);
        in.way[1] = metres * std::cos(in.yaw);
        in.stride.grade = kGrade * std::cos(in.yaw);
        in.feet[0] += in.way[0];
        in.feet[2] += in.way[1];
        Ramp(0.0f, in.feet[2], 99.0f, -99.0f, in.feet[1]);
        phase += metres / in.stride.loop;
        in.cycle = phase - std::floor(phase);
        plan.Update(in, Tread, Ramp);
        for (int k = 0; k < 2; ++k)
        {
            const dl::StepPlan::Foot& foot = plan.Of(k);
            const float p = in.cycle + 0.5f * static_cast<float>(k) - std::floor(in.cycle + 0.5f * static_cast<float>(k));
            const float went = std::hypot(foot.x - last[k][0], foot.z - last[k][1]);
            CHECK(!had[k] || !foot.planned || p >= in.stride.duty || stood[k] || went < 0.08f); // the frame it lands
            stood[k] = p < in.stride.duty;
            // where it is in the world: a foot that stands slides after her no faster than she goes, and a little for the turn
            const float under = in.stride.contact - p * in.stride.keyed;
            const float side = (k == 0 ? -1.0f : 1.0f) * in.stride.across;
            const float x = in.feet[0] + under * std::sin(in.yaw) + side * std::cos(in.yaw) + foot.x;
            const float z = in.feet[2] + under * std::cos(in.yaw) - side * std::sin(in.yaw) + foot.z;
            const bool stands = foot.planned && stood[k];
            CHECK(!stands || !held[k] || std::hypot(x - at[k][0], z - at[k][1]) < 1.5f * metres);
            held[k] = stands;
            at[k][0] = x;
            at[k][1] = z;
            if (f > 20 && had[k] && foot.planned)
            {
                CHECK(went < 2.0f * metres + 1.0e-4f);
                CHECK(std::fabs(foot.lift - last[k][2]) < 4.0f * metres + 1.0e-4f);
            }
            had[k] = foot.planned;
            last[k][0] = foot.x;
            last[k][1] = foot.z;
            last[k][2] = foot.lift;
        }
    }
}

/// She goes along the treads at a wall half a metre high: its top is no floor to go on to, though her way leads there.
void TestWall(float shift)
{
    const auto wall = [](const dl::FloorProbe& floor)
    {
        return [floor](float x, float z, float top, float bottom, float& y)
        { return x > 1.0f ? (y = 3.0f * kGrade + 0.5f, y <= top && y >= bottom) : floor(x, z, top, bottom, y); };
    };
    dl::StepPlan plan;
    dl::StepPlanInput in;
    in.stair = true;
    in.yaw = 1.5707963f;
    in.stride.loop = in.stride.keyed = 4.0f * kGoing;
    in.stride.contact = 0.2f;
    in.stride.duty = 0.4f;
    in.feet[2] = 3.0f;
    Ramp(0.0f, in.feet[2], 99.0f, -99.0f, in.feet[1]);
    in.way[0] = 0.05f;
    for (int f = 0; f < 90; ++f)
    {
        in.feet[0] = std::min(-1.3f + 0.05f * static_cast<float>(f), 0.7f); // as near as her body gets
        const float phase = shift + 0.05f * static_cast<float>(f) / in.stride.loop;
        in.cycle = phase - std::floor(phase);
        plan.Update(in, wall(Tread), wall(Ramp));
        // for a landing on the wall's top the foot swung 0.22 m under the tread it was over
        CHECK(std::fabs(plan.Of(0).lift) < 0.1f && std::fabs(plan.Of(1).lift) < 0.1f);
    }
}

/// A stride too long for the flight: no foot goes for a third tread over the one that stands.
void TestClimb(float goings)
{
    int stood = 0;
    int given = 0;
    for (int i = 0; i < 20; ++i)
    {
        dl::StepPlan plan;
        dl::StepPlanInput in;
        in.stair = true;
        in.stride.contact = 0.3f;
        in.stride.loop = in.stride.keyed = goings * kGoing;
        in.stride.duty = 0.4f;
        in.stride.grade = kGrade;
        const float z0 = 3.0f + 0.05f * static_cast<float>(i);
        float ground[2] = {};
        bool known[2] = {false, false}; // the plan had the foot when it stood last
        LastPlace places[2];
        for (int f = 0; f < 90; ++f)
        {
            const float z = z0 + 0.06f * static_cast<float>(f);
            in.cycle = 0.06f * static_cast<float>(f) / in.stride.loop;
            in.cycle -= std::floor(in.cycle);
            in.feet[2] = z;
            Ramp(0.0f, z, 99.0f, -99.0f, in.feet[1]);
            plan.Update(in, Tread, Ramp);
            for (int k = 0; k < 2; ++k)
            {
                CheckGivenUp(places[k], in, plan.Of(k), k);
                const float p = in.cycle + (k == 0 ? 0.0f : 0.5f) - (in.cycle >= 0.5f && k == 1 ? 1.0f : 0.0f);
                stood += f > 50 && p < in.stride.duty ? 1 : 0;
                given += f > 50 && p < in.stride.duty && !plan.Of(k).planned ? 1 : 0;
                known[k] = p < in.stride.duty ? plan.Of(k).planned : known[k];
                if (p < in.stride.duty && known[k])
                {
                    const float under = in.stride.contact - p * in.stride.keyed;
                    ground[k] = in.feet[1] + in.stride.grade * under + plan.Of(k).lift;
                }
            }
            if (f > 50 && known[0] && known[1])
            {
                CHECK(std::fabs(ground[0] - ground[1]) < 2.5f * kRiser);
            }
        }
    }
    // a stride of whole treads needs no foot given up; one that no flight has gives up some
    CHECK(goings > 4.0f ? given * 10 <= stood * 3 : given == 0);
}

} // namespace

int main()
{
    TestSupport();
    TestClimb(5.6f);
    for (const float goings : {2.0f, 3.0f, 4.0f})
    {
        TestClimb(goings);
    }
    int fallShort = 0;
    for (int i = 0; i < 16; ++i)
    {
        for (const float push : {-0.09f, -0.07f, 0.07f, 0.09f})
        {
            fallShort += TestLandingShort(push, 0.02f * static_cast<float>(i)) ? 1 : 0;
        }
    }
    CHECK(fallShort > 50);
    for (int i = 0; i < 40; ++i)
    {
        TestSlowing(1.0f, 0.033f * static_cast<float>(i));
        TestSlowing(-1.0f, 0.033f * static_cast<float>(i));
    }
    for (int i = 0; i < 20; ++i)
    {
        for (const float side : {1.0f, -1.0f})
        {
            TestAside(true, side, 0.05f * static_cast<float>(i));
            TestAside(false, side, 0.05f * static_cast<float>(i));
            TestTurning(side * 0.06f, 0.05f * static_cast<float>(i));
            TestTurning(side * 0.2f, 0.05f * static_cast<float>(i));
        }
        TestWall(0.05f * static_cast<float>(i));
    }
    for (const float way : {1.0f, -1.0f})
    {
        for (const float steps : {1.0f, 1.7f, 2.0f})
        {
            for (const float shift : {0.0f, 0.11f, 0.23f})
            {
                TestWalk(way, steps, shift, 1.0f, 0.0f);
                TestWalk(way, steps, shift, 1.0f, 0.1f);
                TestWalk(way, steps, shift, 1.19f, 0.0f);
            }
        }
    }
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
