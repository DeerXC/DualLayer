// FootIk.cpp - two-bone IK that sets the feet on the floor under them (render/FootIk.h).
#include "render/FootIk.h"

#include "render/StepPlan.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kToPlanSpeed = 1.5f; // UNITS: m/s a foot goes over to the plan of a stair at
constexpr float kHipsRise = 0.1f; // UNITS: metres the hips rise at most with feet that stand higher than the body
constexpr float kSoleGives = 0.015f; ///< UNITS: metres a clip may roll a foot under its height at rest before it is raised

float Dot(const float a[3], const float b[3])
{
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

float Length(const float a[3])
{
    return std::sqrt(Dot(a, a));
}

void Sub(const float a[3], const float b[3], float out[3])
{
    for (int k = 0; k < 3; ++k)
    {
        out[k] = a[k] - b[k];
    }
}

float Distance(const float a[3], const float b[3])
{
    float d[3];
    Sub(a, b, d);
    return Length(d);
}

void Cross(const float a[3], const float b[3], float out[3])
{
    out[0] = a[1] * b[2] - a[2] * b[1];
    out[1] = a[2] * b[0] - a[0] * b[2];
    out[2] = a[0] * b[1] - a[1] * b[0];
}

// `v` without its part along the unit `u`, made unit; false when nothing is left
bool Perpendicular(const float v[3], const float u[3], float out[3])
{
    const float along = Dot(v, u);
    for (int k = 0; k < 3; ++k)
    {
        out[k] = v[k] - along * u[k];
    }
    const float length = Length(out);
    if (length < 1.0e-5f)
    {
        return false;
    }
    for (int k = 0; k < 3; ++k)
    {
        out[k] /= length;
    }
    return true;
}

// The turn `r` (through the origin) made to turn round the point `p` instead: p' = (p - c) r + c
Affine AboutPoint(const Affine& r, const float p[3])
{
    Affine out = r;
    for (int c = 0; c < 3; ++c)
    {
        out.m[3][c] = p[c] - (p[0] * r.m[0][c] + p[1] * r.m[1][c] + p[2] * r.m[2][c]);
    }
    return out;
}

// The turn of joint j (in its own axes, as the pose holds it) that gives it `global` in model space:
// global = turn * localBind * global(parent)  =>  turn = global * (localBind * global(parent))^-1
void SetGlobal(const SkinModel& model, const std::vector<Affine>& globals, int j, const Affine& global,
               std::vector<Affine>& turns)
{
    const SkinJoint& joint = model.joints[static_cast<std::size_t>(j)];
    const Affine above = joint.parent < 0 ? joint.localBind
                                          : Compose(joint.localBind, globals[static_cast<std::size_t>(joint.parent)]);
    turns[static_cast<std::size_t>(j)] = Compose(global, Inverse(above));
}

float Ease(float t)
{
    t = std::clamp(t, 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

} // namespace

void SolveTwoBone(const float a[3], const float b[3], const float c[3], const float target[3], const float pole[3],
                  float knee[3], float ankle[3], const float* bend)
{
    float ab[3];
    float bc[3];
    float at[3];
    Sub(b, a, ab);
    Sub(c, b, bc);
    Sub(target, a, at);
    const float thigh = Length(ab);
    const float shin = Length(bc);
    // the line from the hip toward the target (toward the ankle as it is, for a target on the hip itself)
    float u[3];
    float dist = Length(at);
    if (dist < 1.0e-6f)
    {
        Sub(c, a, at);
        dist = Length(at);
    }
    if (dist < 1.0e-6f || thigh < 1.0e-6f || shin < 1.0e-6f)
    {
        for (int k = 0; k < 3; ++k)
        {
            knee[k] = b[k];
            ankle[k] = c[k];
        }
        return;
    }
    for (int k = 0; k < 3; ++k)
    {
        u[k] = at[k] / dist;
    }
    // the bones reach from |thigh - shin| (folded) to thigh + shin (straight); a target out of reach is taken at the
    // nearest reach on the same line (a hair inside it, so the knee keeps a side to bend to)
    const float reach = std::clamp(dist, std::fabs(thigh - shin) + 1.0e-4f, thigh + shin - 1.0e-4f);
    // the law of cosines in the triangle hip - knee - ankle, with sides thigh, shin and reach: the angle at the hip
    // between the line to the ankle and the thigh is  cos A = (thigh^2 + reach^2 - shin^2) / (2 thigh reach)
    const float cosA = std::clamp((thigh * thigh + reach * reach - shin * shin) / (2.0f * thigh * reach), -1.0f, 1.0f);
    const float sinA = std::sqrt(1.0f - cosA * cosA);
    // the side the knee goes to: the way it faces (bend), else where it was off the line (the clip's bend), else the
    // pole
    float v[3];
    if (!(bend != nullptr && Perpendicular(bend, u, v)) && !Perpendicular(ab, u, v) && !Perpendicular(pole, u, v))
    {
        const float x[3] = {1.0f, 0.0f, 0.0f};
        const float y[3] = {0.0f, 1.0f, 0.0f};
        Perpendicular(std::fabs(u[0]) < 0.9f ? x : y, u, v);
    }
    for (int k = 0; k < 3; ++k)
    {
        knee[k] = a[k] + thigh * (cosA * u[k] + sinA * v[k]);
        ankle[k] = a[k] + reach * u[k];
    }
}

Affine TurnFromTo(const float from[3], const float to[3])
{
    float axis[3];
    Cross(from, to, axis);
    const float sinLength = Length(axis); // |from| |to| sin(angle)
    const float cosLength = Dot(from, to); // |from| |to| cos(angle)
    if (sinLength < 1.0e-8f)
    {
        if (cosLength >= 0.0f)
        {
            return Affine{}; // the same direction
        }
        // opposite: half a turn round any axis across them
        const float x[3] = {1.0f, 0.0f, 0.0f};
        const float y[3] = {0.0f, 1.0f, 0.0f};
        float n[3];
        const float fromLength = std::max(Length(from), 1.0e-8f);
        const float f[3] = {from[0] / fromLength, from[1] / fromLength, from[2] / fromLength};
        Perpendicular(std::fabs(f[0]) < 0.9f ? x : y, f, n);
        return RotationAxis(n, 3.14159265f);
    }
    for (float& k : axis)
    {
        k /= sinLength;
    }
    // RotationAxis turns x toward y round z = x cross y for a positive angle: so round from x to, from goes toward to
    return RotationAxis(axis, std::atan2(sinLength, cosLength));
}

void SetLimb(const SkinModel& model, std::vector<Affine>& globals, std::vector<Affine>& turns, int upper, int lower, int end,
             const float target[3], const float pole[3], const float* bend, const Affine& endTurn)
{
    const auto at = [&globals](int j) { return globals[static_cast<std::size_t>(j)].m[3]; };
    const float root[3] = {at(upper)[0], at(upper)[1], at(upper)[2]};
    float joint[3];
    float tip[3];
    SolveTwoBone(root, at(lower), at(end), target, pole, joint, tip, bend);
    // each bone turns round its own joint so it points at the next one's new place: the upper first
    const auto point = [&](int bone, int next, const float to[3])
    {
        const float pivot[3] = {at(bone)[0], at(bone)[1], at(bone)[2]};
        float now[3];
        float then[3];
        Sub(at(next), pivot, now);
        Sub(to, pivot, then);
        SetGlobal(model, globals, bone,
                  Compose(globals[static_cast<std::size_t>(bone)], AboutPoint(TurnFromTo(now, then), pivot)), turns);
        globals = PoseGlobals(model, turns);
    };
    point(upper, lower, joint);
    point(lower, end, tip);
    Affine last = endTurn;
    for (int i = 0; i < 3; ++i)
    {
        last.m[3][i] = at(end)[i];
    }
    SetGlobal(model, globals, end, last, turns);
    globals = PoseGlobals(model, turns);
}

bool FootIk::Set(const SkinModel& model, const FootIkSettings& settings)
{
    m_s = settings;
    m_ready = false;
    m_first = true;
    m_lift[0] = m_lift[1] = 0.0f;
    m_drop = 0.0f;
    m_locked[0] = m_locked[1] = false;
    m_backSeconds[0] = m_backSeconds[1] = 1.0e3f;
    m_clipBefore = false;
    for (int k = 0; k < 2; ++k)
    {
        m_onPlan[k] = false;
        m_shown[k][0] = m_shown[k][1] = m_shown[k][2] = 0.0f;
    }
    m_hips = FindJoint(model, "hips");
    const std::vector<Affine> rest = RestGlobals(model);
    const char* sides[2] = {"left", "right"};
    for (int k = 0; k < 2; ++k)
    {
        const std::string s = sides[k];
        Leg& leg = m_legs[k];
        leg.upper = FindJoint(model, (s + "UpperLeg").c_str());
        leg.lower = FindJoint(model, (s + "LowerLeg").c_str());
        leg.foot = FindJoint(model, (s + "Foot").c_str());
        leg.toes = FindJoint(model, (s + "Toes").c_str()); // -1: the floor is looked for under the ankle alone
        if (leg.upper < 0 || leg.lower < 0 || leg.foot < 0)
        {
            return false;
        }
        leg.restAnkle = rest[static_cast<std::size_t>(leg.foot)].m[3][1];
        leg.restToes = leg.toes >= 0 ? rest[static_cast<std::size_t>(leg.toes)].m[3][1] : 0.0f;
        leg.restUpper = rest[static_cast<std::size_t>(leg.upper)];
    }
    m_ready = m_hips >= 0;
    return m_ready;
}

float FootIk::BackSeconds(int side) const
{
    return m_step[side] ? m_s.stepSeconds : m_s.lockReturnSeconds;
}

bool FootIk::Overreached(const std::vector<Affine>& g, const Leg& leg, const float clipAnkle[3], float acrossX,
                         float acrossZ) const
{
    const float* hip = g[static_cast<std::size_t>(leg.upper)].m[3];
    const float* knee = g[static_cast<std::size_t>(leg.lower)].m[3];
    const float* ankle = g[static_cast<std::size_t>(leg.foot)].m[3];
    const float held[3] = {clipAnkle[0] + acrossX, clipAnkle[1], clipAnkle[2] + acrossZ};
    const float thigh = Distance(hip, knee);
    const float shin = Distance(knee, ankle);
    const float toClip = Distance(hip, clipAnkle);
    const float toHeld = Distance(hip, held);
    // the reach at the least bend: the law of cosines over the knee's inner angle, pi - bend
    const float reach = std::sqrt(thigh * thigh + shin * shin + 2.0f * thigh * shin * std::cos(m_s.lockKneeMin));
    // WHY nothing for a leg the clip holds straighter than that: it cannot be pulled straight, as it is; a place out
    // of its reach leaves the ankle short of it on the same line (SolveTwoBone), and the stance and the turn on the
    // spot hold their feet so
    if (toClip >= reach)
    {
        return false;
    }
    return toHeld > std::min(toClip + m_s.lockStretch, reach);
}

void FootIk::Apply(const SkinModel& model, std::vector<Affine>& turns, float rise, float dip, float weight, float speed,
                   const float feet[3], float yaw, const FloorProbe& probe, float dt, float grade, const StepPlan* plan)
{
    if (!m_ready || turns.size() < model.joints.size())
    {
        return;
    }
    weight = std::clamp(weight, 0.0f, 1.0f);
    std::vector<Affine> g = PoseGlobals(model, turns);
    // model space to the world, on the ground (XMMatrixRotationY, as Models places a skinned model): +Z goes to (sin, 0, cos)
    const float s = std::sin(yaw);
    const float c = std::cos(yaw);
    const float footEase = dt > 0.0f && m_s.footSeconds > 0.0f ? 1.0f - std::exp(-dt / m_s.footSeconds) : 1.0f;
    const float hipsEase = dt > 0.0f && m_s.hipsSeconds > 0.0f ? 1.0f - std::exp(-dt / m_s.hipsSeconds) : 1.0f;
    // over swingSpeed the swinging foot is left to the clip; the change is spread over half a metre a second
    const float swing = std::clamp((speed - m_s.swingSpeed) / 0.5f, 0.0f, 1.0f);
    float clipAnkle[2][3];
    float clipLeg[2];   // the clip's own hip to ankle
    float w[2];
    for (int k = 0; k < 2; ++k)
    {
        const Leg& leg = m_legs[k];
        const float* ankle = g[static_cast<std::size_t>(leg.foot)].m[3];
        for (int i = 0; i < 3; ++i)
        {
            clipAnkle[k][i] = ankle[i];
        }
        clipLeg[k] = Distance(g[static_cast<std::size_t>(leg.upper)].m[3], ankle);
        const float* ball = g[static_cast<std::size_t>(leg.toes >= 0 ? leg.toes : leg.foot)].m[3];
        const float slope = grade * ball[2]; // the height of the clip's own ramp under the foot
        const StepPlan::Foot* step = plan != nullptr && plan->Of(k).planned ? &plan->Of(k) : nullptr;
        // 1. the floor under the foot: the higher of the floor under the ankle and under the toes, so neither the
        //    heel nor the ball of the foot goes into a step
        bool found = false;
        float floor = 0.0f;
        const int points[2] = {leg.foot, leg.toes};
        for (int point : points)
        {
            if (point < 0 || !probe)
            {
                continue;
            }
            const float* p = g[static_cast<std::size_t>(point)].m[3];
            const float x = feet[0] + c * p[0] + s * p[2];
            const float z = feet[2] - s * p[0] + c * p[2];
            float y = 0.0f;
            if (probe(x, z, feet[1] + m_s.reachUp + 0.05f, feet[1] - m_s.reachDown - 0.05f, y) && (!found || y > floor))
            {
                floor = y;
                found = true;
            }
        }
        // none in the air (weight 0): followed there, the floor coming up from below was still in the lift at the
        // landing and pressed the feet into the ground
        const float want = found && weight > 0.0f ? std::clamp(floor - feet[1] - slope, -m_s.reachDown, m_s.reachUp) : 0.0f;
        m_lift[k] = step != nullptr ? step->lift : m_first ? want : m_lift[k] + (want - m_lift[k]) * footEase;
        // no lower than a foot that stands: half way through a fade out of a crouch the hips of one pose and the legs of the
        // other put it into the ground
        const float toes = leg.toes >= 0 ? ball[1] - slope : leg.restToes;
        const float sunk = std::max(leg.restAnkle - (clipAnkle[k][1] - slope), leg.restToes - toes) - kSoleGives;
        clipAnkle[k][1] += std::max(sunk, 0.0f);
        const float over = clipAnkle[k][1] - slope - leg.restAnkle;
        const float planted = 1.0f - Ease((over - m_s.plantedUnder) / (m_s.swingOver - m_s.plantedUnder));
        w[k] = weight * (step != nullptr ? 1.0f : 1.0f - swing + swing * planted);
        // the lock: the clip's ball of the foot in the world (x, z), against the place it was put down
        const float wx = feet[0] + c * ball[0] + s * ball[2];
        const float wz = feet[2] - s * ball[0] + c * ball[2];
        // its speed in the world: where it was a frame ago, put in the world at the present heading
        bool still = true;
        if (m_clipBefore && dt > 0.0f)
        {
            const float* b = m_clipBallBefore[k];
            const float bx = m_feetBefore[0] + c * b[0] + s * b[2];
            const float bz = m_feetBefore[2] - s * b[0] + c * b[2];
            still = (wx - bx) * (wx - bx) + (wz - bz) * (wz - bz) < m_s.lockSpeed * m_s.lockSpeed * dt * dt;
        }
        for (int i = 0; i < 3; ++i)
        {
            m_clipBallBefore[k][i] = ball[i];
        }
        const bool low = leg.toes >= 0 ? toes - leg.restToes < m_s.ballUnder : planted >= 1.0f;
        const bool down = low && still && weight >= 0.5f;
        if (step != nullptr) // a stair: the plan holds the foot, and what it is off by goes back when the plan ends
        {
            m_locked[k] = false;
            m_step[k] = false;
            m_back[k][0] = c * step->x - s * step->z;
            m_back[k][1] = s * step->x + c * step->z;
            m_backSeconds[k] = 0.0f;
        }
        else if (m_locked[k])
        {
            const float dx = m_lockAt[k][0] - wx;
            const float dz = m_lockAt[k][1] - wz;
            const bool off = dx * dx + dz * dz > m_s.lockRelease * m_s.lockRelease;
            const bool turned = speed < m_s.stepSpeed && std::fabs(std::remainder(yaw - m_lockYaw[k], 6.2831853f)) > m_s.stepTurn;
            // a step waits for the other foot to be held again, so the two take turns
            const bool steps = (off || turned) && m_locked[1 - k];
            if (!down || steps || Overreached(g, leg, clipAnkle[k], c * dx - s * dz, s * dx + c * dz) ||
                dx * dx + dz * dz > 9.0f * m_s.lockRelease * m_s.lockRelease)
            {
                // a step (lifted on its way back) only on the spot: moving, the clip's own stride carries the foot
                m_step[k] = down && speed < m_s.stepSpeed;
                m_locked[k] = false; // let go: what it was off by goes back across the model
                m_back[k][0] = c * dx - s * dz;
                m_back[k][1] = s * dx + c * dz;
                // from a place the leg reaches: the share of the way that does not stretch it (halved 12 times)
                float share = 1.0f;
                if (Overreached(g, leg, clipAnkle[k], m_back[k][0], m_back[k][1]))
                {
                    float lo = 0.0f;
                    float hi = 1.0f;
                    for (int i = 0; i < 12; ++i)
                    {
                        const float mid = 0.5f * (lo + hi);
                        if (Overreached(g, leg, clipAnkle[k], mid * m_back[k][0], mid * m_back[k][1]))
                        {
                            hi = mid;
                        }
                        else
                        {
                            lo = mid;
                        }
                    }
                    share = lo;
                }
                m_back[k][0] *= share;
                m_back[k][1] *= share;
                // a jump of the body (a respawn) is no slide: the foot is the clip's at once
                const bool far = dx * dx + dz * dz > 9.0f * m_s.lockRelease * m_s.lockRelease;
                m_step[k] = m_step[k] && !far;
                m_backSeconds[k] = far ? BackSeconds(k) : 0.0f;
            }
        }
        else if (down && m_backSeconds[k] > BackSeconds(k)) // the way back shown to its end
        {
            m_locked[k] = true;
            m_lockAt[k][0] = wx;
            m_lockAt[k][1] = wz;
            m_lockYaw[k] = yaw;
        }
        float across[2] = {0.0f, 0.0f}; // the held place, or the way back to the clip's, less the clip's ankle (model)
        if (step != nullptr)
        {
            across[0] = m_back[k][0];
            across[1] = m_back[k][1];
            // from where the foot was shown over to the plan: a start on a stair took a held foot to its tread in one frame
            if (!m_onPlan[k])
            {
                m_onPlan[k] = true;
                m_planSeconds[k] = 0.0f;
                m_toPlan[k][0] = m_shown[k][0] - across[0];
                m_toPlan[k][1] = m_shown[k][1] - m_lift[k];
                m_toPlan[k][2] = m_shown[k][2] - across[1];
            }
            m_planSeconds[k] += dt;
            // at kToPlanSpeed, in the time of a step at most: longer for a few centimetres, a foot was under its tread meanwhile
            const float far = Length(m_toPlan[k]);
            const float whole = std::clamp(far / kToPlanSpeed, m_s.lockReturnSeconds, m_s.stepSeconds);
            const float u = whole > 0.0f ? std::min(m_planSeconds[k] / whole, 1.0f) : 1.0f;
            const float left = 1.0f - u * u * u * (u * (u * 6.0f - 15.0f) + 10.0f); // 1 - smootherstep
            across[0] += m_toPlan[k][0] * left;
            across[1] += m_toPlan[k][2] * left;
            m_lift[k] += m_toPlan[k][1] * left;
        }
        else if (m_locked[k])
        {
            const float dx = m_lockAt[k][0] - wx;
            const float dz = m_lockAt[k][1] - wz;
            across[0] = c * dx - s * dz;
            across[1] = s * dx + c * dz;
        }
        else if (m_backSeconds[k] <= BackSeconds(k))
        {
            const float back = BackSeconds(k);
            const float u = back > 0.0f ? m_backSeconds[k] / back : 1.0f;
            const float left = 1.0f - u * u * u * (u * (u * 6.0f - 15.0f) + 10.0f); // 1 - smootherstep
            across[0] = m_back[k][0] * left;
            across[1] = m_back[k][1] * left;
            if (m_step[k])
            {
                // sin^2: up and down with no speed at either end (a sine starts at full speed: 2.5 cm in its
                // first frame)
                const float lifted = std::sin(3.14159265f * u);
                // as high as the step is long: a foot 2 cm off its place that was lifted in full read as a stamp
                const float length = std::sqrt(m_back[k][0] * m_back[k][0] + m_back[k][1] * m_back[k][1]);
                clipAnkle[k][1] += m_s.stepHeight * std::min(length / std::max(m_s.lockRelease, 1.0e-3f), 1.0f) * lifted * lifted;
            }
            // WHY the end shown once: a way back cut off at its last whole frame left the foot short of the clip's
            // ankle (and a step still lifted), and the lock that came next put it there in one frame
            m_backSeconds[k] = m_backSeconds[k] < back ? std::min(back, m_backSeconds[k] + dt) : back + 1.0f;
        }
        m_onPlan[k] = step != nullptr;
        m_shown[k][0] = w[k] * across[0];
        m_shown[k][1] = w[k] * m_lift[k];
        m_shown[k][2] = w[k] * across[1];
        clipAnkle[k][0] += across[0];
        clipAnkle[k][2] += across[1];
    }
    // 2. the hips go down by the lower foot's drop, so that leg can reach its floor; then by the landing's dip
    //    With both feet higher than the body (it stands over the back of a tread) they rise: the knees stayed bent.
    //    On a stair the clip is keyed on the ramp and each tread is as often over it as under: the hips go by the mean.
    const bool stair = plan != nullptr && plan->Of(0).planned && plan->Of(1).planned;
    const float dropWant = stair ? 0.5f * (w[0] * m_lift[0] + w[1] * m_lift[1])
                                 : std::clamp(std::min(w[0] * m_lift[0], w[1] * m_lift[1]), -m_s.hipsDropMax, kHipsRise);
    const bool fresh = m_first;
    m_drop = m_first ? dropWant : m_drop + (dropWant - m_drop) * hipsEase;
    m_first = false;
    for (int i = 0; i < 3; ++i)
    {
        m_feetBefore[i] = feet[i];
    }
    m_clipBefore = true;
    // the hips' place row is rise up and the pose's side across (PoseTurns); only the height is set here, so the
    // side (a still body's weight over one foot) is kept: what is not the rise in the row is the side
    const Affine& toHips = model.joints[static_cast<std::size_t>(m_hips)].inverseBind;
    float across[3];
    for (int col = 0; col < 3; ++col)
    {
        across[col] = turns[static_cast<std::size_t>(m_hips)].m[3][col] - rise * toHips.m[1][col];
        turns[static_cast<std::size_t>(m_hips)].m[3][col] = across[col] + (rise + m_drop - dip) * toHips.m[1][col];
    }
    g = PoseGlobals(model, turns);
    // and further, so no leg must reach further than it can with lockKneeMin of bend (or than the clip reaches, if
    // that is further): the hips held over a lower floor pulled a leg straight
    // where the clip had bent it, and it snapped back when the target came in reach again. For a leg at weight w its
    // target t, hip p: the hips go down by d where (p.y - d - t.y)^2 + h^2 = most^2, h the level distance of p and t.
    float reachDrop = 0.0f;
    for (int k = 0; k < 2; ++k)
    {
        const Leg& leg = m_legs[k];
        const float* hip = g[static_cast<std::size_t>(leg.upper)].m[3];
        const float* knee = g[static_cast<std::size_t>(leg.lower)].m[3];
        const float thigh = Distance(hip, knee);
        const float shin = Distance(knee, g[static_cast<std::size_t>(leg.foot)].m[3]);
        const float bent = std::sqrt(thigh * thigh + shin * shin + 2.0f * thigh * shin * std::cos(m_s.lockKneeMin));
        const float most = std::max(bent, clipLeg[k]);
        const float t[3] = {clipAnkle[k][0], clipAnkle[k][1] + m_lift[k], clipAnkle[k][2]};
        const float h2 = (hip[0] - t[0]) * (hip[0] - t[0]) + (hip[2] - t[2]) * (hip[2] - t[2]);
        const float up = hip[1] - t[1];
        if (w[k] > 0.0f && h2 < most * most && up * up + h2 > most * most)
        {
            reachDrop = std::max(reachDrop, w[k] * (up - std::sqrt(most * most - h2)));
        }
    }
    reachDrop = std::min(reachDrop, std::max(0.0f, m_s.hipsDropMax + m_drop));
    // down at once (eased down, a leg was pulled straight for some frames first), back up eased like the drop
    // (taken away at once, it moved both knees in the frame a held foot was let go)
    reachDrop = fresh || reachDrop > m_reachDrop ? reachDrop : m_reachDrop + (reachDrop - m_reachDrop) * hipsEase;
    if (reachDrop > 0.0f)
    {
        for (int col = 0; col < 3; ++col)
        {
            turns[static_cast<std::size_t>(m_hips)].m[3][col] =
                across[col] + (rise + m_drop - dip - reachDrop) * toHips.m[1][col];
        }
        g = PoseGlobals(model, turns);
    }
    m_reachDrop = reachDrop;
    // 3. each leg: the ankle from where the lowered hips put it toward the clip's ankle on its own floor, by its weight
    const float pole[3] = {0.0f, 0.0f, 1.0f}; // a straight leg bends its knee forward, the model's front
    for (int k = 0; k < 2; ++k)
    {
        const Leg& leg = m_legs[k];
        const float* now = g[static_cast<std::size_t>(leg.foot)].m[3];
        float target[3];
        for (int i = 0; i < 3; ++i)
        {
            const float full = clipAnkle[k][i] + (i == 1 ? m_lift[k] : 0.0f);
            target[i] = now[i] + (full - now[i]) * w[k];
        }
        float gap[3];
        Sub(target, now, gap);
        if (Length(gap) < 1.0e-5f)
        {
            continue; // already there (no weight, flat ground)
        }
        const Affine footTurn = g[static_cast<std::size_t>(leg.foot)]; // its turn in the model, kept
        // the way the knee faces: the model's front at rest carried by the thigh's turn since (row vectors: front *
        // rest^T * now, the turning rows only)
        const Affine& now3 = g[static_cast<std::size_t>(leg.upper)];
        float faces[3] = {0.0f, 0.0f, 0.0f};
        for (int j = 0; j < 3; ++j)
        {
            for (int i = 0; i < 3; ++i)
            {
                faces[j] += leg.restUpper.m[i][2] * now3.m[i][j]; // front (0, 0, 1) * rest^T is rest's column 2
            }
        }
        // the foot keeps the turn the clip gave it in the model (the sole as the clip set it), at the new ankle
        SetLimb(model, g, turns, leg.upper, leg.lower, leg.foot, target, pole, faces, footTurn);
    }
}

} // namespace dl
