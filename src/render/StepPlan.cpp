// StepPlan.cpp - where the feet come down on a stair (render/StepPlan.h).
#include "render/StepPlan.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kSearchStep = 0.01f; // UNITS: metres between two places looked at
constexpr float kLook = 0.6f;        // UNITS: metres over and under the body a floor is looked for
constexpr float kLand = 0.3f;        // UNITS: metres over and under the ramp a foot stands: a coping lies higher, the ground
                                     // beside a flight lower
constexpr float kSlope = 0.1f;       // UNITS: metres between the heights that say which way a tread runs
constexpr float kAcross = 0.4f;      // the cosine of 66 degrees: treads that run nearer to the heading lead to no side of it
constexpr float kWalkStep = 0.1f;    // UNITS: metres between two heights of the ramp on the way ahead
constexpr float kWalkRise = 0.2f;    // UNITS: metres: more between two of them is a wall
constexpr float kTurned = 0.05f;     // UNITS: radians she turns before a landing already fixed is chosen again
constexpr float kShorter = 0.05f;    // UNITS: metres between two landings tried
constexpr float kBack = 2.0f;        // times `search`: a landing is no further behind the hip
constexpr float kAsideMost = 2.0f;   // times `aside`: a foot that stands further off to her side is given up
constexpr float kOverPace = 2.0f;    // times the body's speed: the most a foot goes over to its landing with, across
constexpr float kLiftPace = 1.0f;    // times the body's speed: the same, up or down; once it has landed it goes up or down with kOverPace too
constexpr float kFinish = 0.12f;     // UNITS: metres of its way a foot still goes once it has landed
constexpr float kUpDown = 0.8f;      // 0 .. 1: the share of a swing in which the foot goes to its new height

float Smootherstep(float x)
{
    x = std::clamp(x, 0.0f, 1.0f);
    return x * x * x * (x * (x * 6.0f - 15.0f) + 10.0f);
}

/// The way the treads under `feet` run, (tx, tz), as long as it takes to go one metre to the right of the heading (dx, dz). False where
/// they run along the heading: no way along them leads to its side.
bool AlongTread(const FloorProbe& ramp, const float feet[3], float dx, float dz, float& tx, float& tz)
{
    const auto rise = [&](float x, float z)
    {
        float a = 0.0f;
        float b = 0.0f;
        const float top = feet[1] + kLook;
        const float bottom = feet[1] - kLook;
        return ramp(feet[0] + x, feet[2] + z, top, bottom, a) && ramp(feet[0] - x, feet[2] - z, top, bottom, b) ? a - b : 0.0f;
    };
    const float gx = rise(kSlope, 0.0f);
    const float gz = rise(0.0f, kSlope);
    const float length = std::hypot(gx, gz);
    const float side = length > 1.0e-4f ? (gz * dz + gx * dx) / length : 0.0f; // the cosine between the heading and the way up
    if (std::fabs(side) < kAcross)
    {
        return false;
    }
    tx = gz / length / side;
    tz = -gx / length / side;
    return true;
}

} // namespace

float Support(const FloorProbe& floor, float x, float z, float dx, float dz, float yTop, float yBottom,
              const StepPlanSettings& s, float& y)
{
    const auto whole = [&](float along, float& at)
    {
        float behind = 0.0f;
        float ahead = 0.0f;
        const auto look = [&](float d, float& h) { return floor(x + dx * d, z + dz * d, yTop, yBottom, h); };
        return look(along, at) && look(along - s.heel, behind) && look(along + s.tip, ahead) &&
               std::fabs(behind - at) < s.level && std::fabs(ahead - at) < s.level;
    };
    const int steps = static_cast<int>(s.search / kSearchStep + 0.5f);
    for (int i = 0; i <= steps; ++i)
    {
        for (const float side : {1.0f, -1.0f})
        {
            const float along = side * kSearchStep * static_cast<float>(i);
            float at = 0.0f;
            if (whole(along, at))
            {
                y = at;
                return along;
            }
        }
    }
    floor(x, z, yTop, yBottom, y);
    return 0.0f;
}

namespace
{

/// The body goes on by `metres` of its way (wx, wz) from `feet`: (x, z) is where it is then, `rise` how much higher its ramp is there. It
/// gets no further than the ramp can be walked: at a wall it stops, and the top of the wall is no floor for the next step.
void GoesOn(const FloorProbe& ramp, const float feet[3], float wx, float wz, float metres, float& x, float& z, float& rise)
{
    x = feet[0];
    z = feet[2];
    rise = 0.0f;
    float from = 0.0f;
    if (!ramp(x, z, feet[1] + kLook, feet[1] - kLook, from))
    {
        x += wx * metres;
        z += wz * metres;
        return;
    }
    float last = from;
    for (float gone = 0.0f; gone < metres;)
    {
        gone = std::min(gone + kWalkStep, metres);
        float y = 0.0f;
        if (!ramp(feet[0] + wx * gone, feet[2] + wz * gone, last + kLook, last - kLook, y) || std::fabs(y - last) > kWalkRise)
        {
            return;
        }
        x = feet[0] + wx * gone;
        z = feet[2] + wz * gone;
        rise = y - from;
        last = y;
    }
}

/// What share of the way still left at `before` of a swing's time is gone at `now` (both 0 .. 1), along smootherstep.
float ShareGone(float before, float now)
{
    const float gone = Smootherstep(before);
    return gone < 1.0f ? (Smootherstep(now) - gone) / (1.0f - gone) : 1.0f;
}

/// The offset (x, z) of `foot` goes the share `over` of its way to the one asked, its lift the share `up`, no faster than the paces above
/// while the body goes `moved` metres.
void MoveOver(StepPlan::Foot& foot, float x, float z, float lift, float over, float up, float moved)
{
    const float wx = (x - foot.x) * over;
    const float wz = (z - foot.z) * over;
    const float length = std::hypot(wx, wz);
    const float most = kOverPace * moved;
    const float held = length > most ? most / length : 1.0f;
    foot.x += wx * held;
    foot.z += wz * held;
    foot.lift += std::clamp((lift - foot.lift) * up, -kLiftPace * moved, kLiftPace * moved);
}

} // namespace

/// What the steps of one frame share.
struct StepPlan::Now
{
    const StepPlanInput& in;
    const FloorProbe& floor;
    const FloorProbe& ramp;
    float dx, dz; ///< the way she faces
    float wx, wz; ///< the way the body goes
    float ahead;  ///< UNITS: metres before the body a foot lands: a longer stride lands further ahead
};

/// One leg in this frame.
struct StepPlan::Leg
{
    float phase; ///< 0 .. 1, landing at 0
    float moved; ///< UNITS: metres the body goes in this frame
    float side;  ///< UNITS: metres the clip's foot is to her right
};

void StepPlan::Update(const StepPlanInput& in, const FloorProbe& floor, const FloorProbe& ramp)
{
    if (!in.stair || !floor || !ramp)
    {
        m_early = 0.0f;
        for (int k = 0; k < 2; ++k)
        {
            m_foot[k] = Foot{};
            m_swing[k] = Swing{};
        }
        return;
    }
    const Stride& st = in.stride;
    const float dx = std::sin(in.yaw);
    const float dz = std::cos(in.yaw);
    const float moved = std::hypot(in.way[0], in.way[1]);
    const bool goes = moved > 1.0e-4f;
    const Now now = {in, floor, ramp, dx, dz, goes ? in.way[0] / moved : dx, goes ? in.way[1] / moved : dz,
                     st.contact * st.loop / st.keyed};
    for (int k = 0; k < 2; ++k)
    {
        Swing& swing = m_swing[k];
        const float phase = in.cycle + (k == 0 ? 0.0f : 0.5f);
        const float p = phase - std::floor(phase);
        const float gone = p >= swing.last ? p - swing.last : p - swing.last + 1.0f;
        const Leg leg = {p, gone * st.loop, (k == 0 ? -1.0f : 1.0f) * st.across};
        // a foot in the air lands as its cycle comes round and no sooner: in a stop the gait goes from a run to a walk,
        // whose foot stands for longer, and a foot just lifted counted as standing again, on the tread of its next step
        const bool stands = m_foot[k].planned && !swing.stands ? p < swing.last - 0.5f : p < st.duty;
        if (!stands)
        {
            swing.givenUp = false;
            GoOver(now, leg, k);
        }
        else if (!swing.givenUp) // a foot given up is the foot IK's until it leaves the ground
        {
            Stand(now, leg, k);
        }
        swing.last = p;
    }
}

// The foot stands still in the world while the clip's goes back under the body, or slides after her along its tread
void StepPlan::Stand(const Now& now, const Leg& leg, int k)
{
    const StepPlanInput& in = now.in;
    Foot& foot = m_foot[k];
    Swing& swing = m_swing[k];
    // the ball of the clip's foot in the world: it goes back as keyed, though the body goes st.loop: the plan makes up the rest
    const float under = in.stride.contact - leg.phase * in.stride.keyed;
    const float cx = in.feet[0] + now.dx * under + now.dz * leg.side;
    const float cz = in.feet[2] + now.dz * under - now.dx * leg.side;
    const float slope = in.feet[1] + in.stride.grade * under;
    if (!foot.planned) // the stair begins under a foot that stands: the nearest place that carries it
    {
        float y = in.feet[1];
        const float along = Support(now.floor, cx, cz, now.dx, now.dz, in.feet[1] + kLook, in.feet[1] - kLook, m_s, y);
        swing.ground[0] = cx + now.dx * along;
        swing.ground[1] = y;
        swing.ground[2] = cz + now.dz * along;
        std::fill(swing.toGo, swing.toGo + 3, 0.0f);
    }
    else if (!swing.stands) // it lands: what is left of its way is gone in the next frames
    {
        swing.toGo[0] = foot.x - (swing.ground[0] - cx);
        swing.toGo[1] = foot.z - (swing.ground[2] - cz);
        swing.toGo[2] = foot.lift - (swing.ground[1] - slope);
    }
    const float most = kOverPace * leg.moved;
    const float over = std::hypot(swing.toGo[0], swing.toGo[1]);
    const bool reached = over <= kFinish && std::fabs(swing.toGo[2]) <= kFinish;
    const float share = over > most ? 1.0f - most / over : 0.0f;
    swing.toGo[0] *= share;
    swing.toGo[1] *= share;
    swing.toGo[2] -= std::clamp(swing.toGo[2], -most, most);
    const float off = FollowAlongTread(now, cx, cz, leg.moved, swing.ground);
    const float reaches = (swing.ground[0] - in.feet[0]) * now.dx + (swing.ground[2] - in.feet[2]) * now.dz;
    const float lift = swing.ground[1] - slope;
    swing.givenUp = !reached || !Holds(now, reaches, off, swing.ground[1] - in.feet[1]);
    swing.stands = !swing.givenUp;
    foot = swing.givenUp ? Foot{}
                         : Foot{true, swing.ground[0] - cx + swing.toGo[0], swing.ground[2] - cz + swing.toGo[1], lift + swing.toGo[2]};
}

bool StepPlan::Holds(const Now& now, float along, float aside, float height) const
{
    return along <= now.ahead + m_s.search && along >= -m_s.behind && std::fabs(aside) <= kAsideMost * m_s.aside &&
           std::fabs(height - now.in.stride.grade * along) <= kLand;
}

float StepPlan::FollowAlongTread(const Now& now, float x, float z, float most, float ground[3]) const
{
    const auto off = [&] { return (ground[0] - x) * now.dz - (ground[2] - z) * now.dx; }; // to her right
    const float too = off() - std::clamp(off(), -m_s.aside, m_s.aside);
    float tx = 0.0f;
    float tz = 0.0f;
    if (too != 0.0f && AlongTread(now.ramp, now.in.feet, now.dx, now.dz, tx, tz))
    {
        const float over = std::clamp(too, -most / std::hypot(tx, tz), most / std::hypot(tx, tz));
        ground[0] -= tx * over;
        ground[2] -= tz * over;
    }
    return off();
}

// The foot is in the air: its landing is chosen, and it goes the frame's share of the way there
void StepPlan::GoOver(const Now& now, const Leg& leg, int k)
{
    const StepPlanInput& in = now.in;
    const Stride& st = in.stride;
    const float p = leg.phase;
    Foot& foot = m_foot[k];
    Swing& swing = m_swing[k];
    const Swing& other = m_swing[1 - k];
    const bool leaves = swing.stands || !foot.planned;
    if (leaves)
    {
        swing.stands = false;
        swing.met = false;
        swing.left = p;
    }
    const float whole = std::max(1.0f - swing.left, 1.0e-3f);
    const float before = leaves ? 0.0f : (swing.last - swing.left) / whole;
    const float u = (p - swing.left) / whole;
    float x = 0.0f; // the body as the foot lands
    float z = 0.0f;
    float rise = 0.0f;
    GoesOn(now.ramp, in.feet, now.wx, now.wz, (1.0f - p) * st.loop, x, z, rise);
    x += now.dz * leg.side; // the hip
    z -= now.dx * leg.side;
    // the body hangs over its ramp by some centimetres (the round foot of its capsule touches a slope beside its
    // lowest point): its height at the landing is its own now and what the ramp rises or falls until then.
    // The ramp's height alone put the foot off by that gap in the air, and it dropped in the frame it landed
    const float body = in.feet[1] + rise;
    swing.met = swing.met || other.stands;
    const bool early = u < m_s.fixedFrom && (other.stands || !swing.met);
    const bool turned = std::fabs(std::remainder(in.yaw - swing.yaw, 6.2831853f)) > kTurned;
    if (early || turned || !foot.planned)
    {
        Land(now, leg, x, z, body, leaves, k);
    }
    // up first and then over, over first and then down: with one curve for both the first foot down a flight went
    // 11 cm through the edge of the landing
    const float lift = swing.ground[1] - (body + st.grade * st.contact);
    const float late = lift > foot.lift ? 0.0f : 1.0f - kUpDown;
    MoveOver(foot, swing.ground[0] - x - now.dx * st.contact, swing.ground[2] - z - now.dz * st.contact, lift, ShareGone(before, u),
             ShareGone((before - late) / kUpDown, (u - late) / kUpDown), leg.moved);
    foot.planned = true;
}

void StepPlan::Land(const Now& now, const Leg& leg, float x, float z, float body, bool leaves, int k)
{
    const Stride& st = now.in.stride;
    const Foot& foot = m_foot[k];
    const Swing& other = m_swing[1 - k];
    Swing& swing = m_swing[k];
    const float left = (1.0f - leg.phase) * st.loop; // UNITS: metres the body goes until then
    const float over = kOverPace * left;             // what the foot can go over in that time
    // where the foot would land if it went no further over: ahead, and to her right of the hip
    const float from = st.contact + foot.x * now.dx + foot.z * now.dz;
    const float right = foot.x * now.dz - foot.z * now.dx;
    const float aside = right - std::clamp(right, -over, over);
    float place = 0.0f;
    float y = 0.0f;
    const auto carries = [&](float along)
    {
        const float mid = body + st.grade * along;
        y = mid;
        place = along + Support(now.floor, x + now.dx * along + now.dz * aside, z + now.dz * along - now.dx * aside, now.dx, now.dz,
                                mid + kLand, mid - kLand, m_s, y);
        const float lift = y - (body + st.grade * st.contact);
        const bool inTime = std::fabs(place - from) <= over && std::fabs(lift - foot.lift) <= kLiftPace * left;
        // at most two treads from the foot that stands: a sprint that met the flight late in its stride went for the third,
        // with the thigh over level and the hips pulled down
        const bool near = !other.stands || std::fabs(y - other.ground[1]) <= m_s.climb;
        return inTime && near && place >= -kBack * m_s.search && Holds(now, place, aside, y - body);
    };
    // where the stride would take it, or else the nearest place to that
    const float first = std::clamp(now.ahead, from - over, from + over);
    const float ways = now.ahead + m_s.search + m_s.behind; // all that a leg reaches
    // the bounds of `carries` with what Support moves a place by at most: no floor is looked for out of them
    const float least = std::max(from - over, -kBack * m_s.search) - m_s.search - kSearchStep;
    const float most = std::min(from + over, now.ahead + m_s.search) + m_s.search + kSearchStep;
    const auto tried = [&](float along) { return along >= least && along <= most && carries(along); };
    bool found = carries(first);
    for (float d = kShorter; d < ways && !found; d += kShorter)
    {
        found = tried(first - d) || tried(first + d);
    }
    if (!found && !leaves)
    {
        return; // the landing chosen before is as good as any
    }
    if (!found)
    {
        carries(first);
    }
    swing.yaw = now.in.yaw;
    swing.ground[0] = x + now.dx * place + now.dz * aside;
    swing.ground[1] = y;
    swing.ground[2] = z + now.dz * place - now.dx * aside;
    m_early = place - now.ahead;
}

} // namespace dl
