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

constexpr float kShorter = 0.05f;    // UNITS: metres a landing too high is tried nearer by
constexpr float kUpDown = 0.8f;     // 0 .. 1: the share of a swing in which the foot goes to its new height

float Smootherstep(float x)
{
    x = std::clamp(x, 0.0f, 1.0f);
    return x * x * x * (x * (x * 6.0f - 15.0f) + 10.0f);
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
    const float dx = std::sin(in.yaw);
    const float dz = std::cos(in.yaw);
    const Stride& st = in.stride;
    for (int k = 0; k < 2; ++k)
    {
        Foot& foot = m_foot[k];
        Swing& swing = m_swing[k];
        const float phase = in.cycle + (k == 0 ? 0.0f : 0.5f);
        const float p = phase - std::floor(phase);
        const float side = (k == 0 ? -1.0f : 1.0f) * st.across;
        // a foot in the air lands as its cycle comes round and no sooner: in a stop the gait goes from a run to a walk,
        // whose foot stands for longer, and a foot just lifted counted as standing again, on the tread of its next step
        const bool stands = foot.planned && !swing.stands ? p < swing.last - 0.5f : p < st.duty;
        swing.last = p;
        // the ball of the clip's foot in the world while it stands: it goes back under the body as the body goes on
        // (as keyed, though the body goes st.loop: the plan makes up the rest)
        const float under = st.contact - p * st.keyed;
        const float cx = in.feet[0] + dx * under + dz * side;
        const float cz = in.feet[2] + dz * under - dx * side;
        if (stands)
        {
            if (!swing.stands || !foot.planned) // it lands: where it was planned, or at the nearest place that carries it
            {
                if (!foot.planned)
                {
                    float y = in.feet[1];
                    const float along = Support(floor, cx, cz, dx, dz, in.feet[1] + kLook, in.feet[1] - kLook, m_s, y);
                    swing.ground[0] = cx + dx * along;
                    swing.ground[1] = y;
                    swing.ground[2] = cz + dz * along;
                }
                swing.stands = true;
            }
            foot.x = swing.ground[0] - cx;
            foot.z = swing.ground[2] - cz;
            foot.lift = swing.ground[1] - (in.feet[1] + st.grade * under);
        }
        else
        {
            if (swing.stands || !foot.planned) // it leaves the ground
            {
                swing.stands = false;
                swing.met = false;
                swing.left = p;
                swing.from[0] = foot.x;
                swing.from[1] = foot.z;
                swing.from[2] = foot.lift;
            }
            const float u = (p - swing.left) / std::max(1.0f - swing.left, 1.0e-3f);
            const float left = (1.0f - p) * st.loop;
            const float bx = in.feet[0] + dx * left; // the body as the foot lands
            const float bz = in.feet[2] + dz * left;
            const float ahead = st.contact * st.loop / st.keyed; // a longer stride lands further ahead
            const float kx = bx + dx * st.contact + dz * side;   // where the clip's foot is then
            const float kz = bz + dz * st.contact - dx * side;
            const float lx = bx + dx * ahead + dz * side;
            const float lz = bz + dz * ahead - dx * side;
            const float reach = kLook + std::fabs(left + ahead); // a stair of 45 degrees at the most
            // the body hangs over its ramp by some centimetres (the round foot of its capsule touches a slope beside its
            // lowest point): its height at the landing is its own now and what the ramp rises or falls until then.
            // The ramp's height alone put the foot off by that gap in the air, and it dropped in the frame it landed
            float now = 0.0f;
            float then = 0.0f;
            const float top = in.feet[1] + reach;
            const float bottom = in.feet[1] - reach;
            const bool known = ramp(in.feet[0], in.feet[2], in.feet[1] + kLook, in.feet[1] - kLook, now) && ramp(bx, bz, top, bottom, then);
            const float body = in.feet[1] + (known ? then - now : 0.0f);
            const Swing& other = m_swing[1 - k];
            swing.met = swing.met || other.stands;
            if ((u < m_s.fixedFrom && (other.stands || !swing.met)) || !foot.planned)
            {
                float y = body;
                float along = Support(floor, lx, lz, dx, dz, body + kLook, body - kLook, m_s, y);
                // at most two treads from the foot that stands: a sprint that met the flight late in its stride went for the
                // third, with the thigh over level and the hips pulled down
                for (float back = kShorter; other.stands && std::fabs(y - other.ground[1]) > m_s.climb && back < reach; back += kShorter)
                {
                    along = Support(floor, lx - dx * back, lz - dz * back, dx, dz, body + kLook, body - kLook, m_s, y) - back;
                }
                swing.ground[0] = lx + dx * along;
                swing.ground[1] = y;
                swing.ground[2] = lz + dz * along;
                m_early = along;
            }
            const float e = Smootherstep(u);
            foot.x = swing.from[0] + (swing.ground[0] - kx - swing.from[0]) * e;
            foot.z = swing.from[1] + (swing.ground[2] - kz - swing.from[1]) * e;
            // up first and then over, over first and then down: with one curve for both the first foot down a flight went
            // 11 cm through the edge of the landing
            const float rise = swing.ground[1] - (body + st.grade * st.contact) - swing.from[2];
            foot.lift = swing.from[2] + rise * Smootherstep(rise > 0.0f ? u / kUpDown : (u - 1.0f + kUpDown) / kUpDown);
        }
        foot.planned = true;
    }
}

} // namespace dl
