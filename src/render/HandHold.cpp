// HandHold.cpp - the hands on the edge of a ledge (render/HandHold.h).
#include "render/HandHold.h"

#include "render/SkinClip.h"

#include <algorithm>
#include <cmath>
#include <string>

namespace dl
{

namespace
{

constexpr float kApart = 0.24f;     // UNITS: metres from the middle of the body to each hand: the knee comes up between them
constexpr float kHangOut = 0.035f;  // UNITS: metres before the wall the wrist hangs: half a forearm's thickness and air
constexpr float kHangDown = 0.055f; // UNITS: metres under the edge: the palm on the wall, the fingers over the edge
constexpr float kPressIn = 0.035f;  // UNITS: metres past the edge the wrist presses: the heel of the hand on the top
constexpr float kPressUp = 0.026f;  // UNITS: metres over it: the hand's thickness
constexpr float kHangTurn = 1.15f;  // UNITS: radians the fingers point up as it hangs
constexpr float kRollFrom = -0.10f; // UNITS: metres the shoulder is over the edge when the wrist begins to roll ..
constexpr float kRollTo = 0.22f;    // .. and when the palm is flat
constexpr float kLook = 0.30f;      // UNITS: metres before and behind the body's edge that a hand's own is looked for in
constexpr float kLevel = 0.10f;     // UNITS: metres the top may be higher or lower there (a coping's stone is drawn 6 cm over the solid)

constexpr float kHook[3] = {0.78f, 0.52f, 0.14f};  // UNITS: radians: with the hand's own turn a little past level, on the top
constexpr float kFlat[3] = {0.02f, 0.24f, 0.14f};  // UNITS: radians: the pressing hand
constexpr float kFan[4] = {-0.10f, -0.02f, 0.06f, 0.14f}; // of the bend: no two fingers of a hand are bent alike

} // namespace

bool HandHold::Set(const SkinModel& model)
{
    m_ready = true;
    const std::vector<Affine> rest = RestGlobals(model);
    const char* const names[2][3] = {{"leftUpperArm", "leftLowerArm", "leftHand"},
                                     {"rightUpperArm", "rightLowerArm", "rightHand"}};
    for (int k = 0; k < 2; ++k)
    {
        Arm& arm = m_arms[k];
        arm.upper = FindJoint(model, names[k][0]);
        arm.lower = FindJoint(model, names[k][1]);
        arm.hand = FindJoint(model, names[k][2]);
        m_ready = m_ready && arm.upper >= 0 && arm.lower >= 0 && arm.hand >= 0;
        const char* const fingers[4] = {"Index", "Middle", "Ring", "Little"};
        const char* const bones[3] = {"Proximal", "Intermediate", "Distal"};
        for (int f = 0; f < 4; ++f)
        {
            for (int b = 0; b < 3; ++b)
            {
                arm.fingers[f][b] = FindJoint(model, (std::string(k == 0 ? "left" : "right") + fingers[f] + bones[b]).c_str());
            }
        }
        if (arm.hand >= 0)
        {
            arm.rest = rest[static_cast<std::size_t>(arm.hand)];
        }
        if (m_ready)
        {
            const auto apart = [&rest](int a, int b)
            {
                const float* p = rest[static_cast<std::size_t>(a)].m[3];
                const float* q = rest[static_cast<std::size_t>(b)].m[3];
                return std::sqrt((p[0] - q[0]) * (p[0] - q[0]) + (p[1] - q[1]) * (p[1] - q[1]) + (p[2] - q[2]) * (p[2] - q[2]));
            };
            arm.length = apart(arm.upper, arm.lower) + apart(arm.lower, arm.hand);
        }
    }
    return m_ready;
}

void HandHold::Grab(const float edge[3], float aheadX, float aheadZ, const FloorProbe& probe)
{
    m_ahead[0] = aheadX;
    m_ahead[1] = aheadZ;
    for (int k = 0; k < 2; ++k)
    {
        const float aside = k == 0 ? -kApart : kApart; // right of the way ahead (x, z) is (z, -x)
        const float x = edge[0] + aheadZ * aside;
        const float z = edge[2] - aheadX * aside;
        float y = edge[1];
        const auto top = [&](float d, float& height)
        { return probe && probe(x + aheadX * d, z + aheadZ * d, edge[1] + kLevel, edge[1] - kLevel, height); };
        float off = -kLook; // no top here ..
        float on = kLook;   // .. and one here: the edge is between them
        float before = 0.0f;
        if (!top(off, before) && top(on, y))
        {
            while (on - off > 0.003f)
            {
                const float middle = 0.5f * (on + off);
                (top(middle, y) ? on : off) = middle;
            }
            top(on, y);
        }
        else
        {
            on = 0.0f;
        }
        m_place[k][0] = x + aheadX * on;
        m_place[k][1] = y;
        m_place[k][2] = z + aheadZ * on;
    }
}

float HandHold::Rolled(float over)
{
    const float t = std::clamp((over - kRollFrom) / (kRollTo - kRollFrom), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

float HandHold::Reach(float over, float length)
{
    const float t = std::clamp((over / std::max(length, 0.01f) - 0.95f) / 0.25f, 0.0f, 1.0f);
    return 1.0f - t * t * (3.0f - 2.0f * t);
}

void HandHold::Wrist(float rolled, float& ahead, float& up)
{
    ahead = -kHangOut + (kPressIn + kHangOut) * rolled;
    up = -kHangDown + (kPressUp + kHangDown) * std::sin(1.5707963f * std::min(1.0f, 2.0f * rolled)); // up over it, then in
}

void HandHold::Bent(float rolled, float bend[3])
{
    for (int b = 0; b < 3; ++b)
    {
        bend[b] = kHook[b] + (kFlat[b] - kHook[b]) * rolled * rolled; // they let go of the edge late, under the weight
    }
}

void HandHold::Apply(const SkinModel& model, std::vector<Affine>& turns, float left, float right, const float feet[3],
                     float yaw) const
{
    if (!m_ready || (left <= 0.0f && right <= 0.0f))
    {
        return;
    }
    std::vector<Affine> g = PoseGlobals(model, turns);
    const float s = std::sin(yaw);
    const float c = std::cos(yaw);
    for (int k = 0; k < 2; ++k)
    {
        const Arm& arm = m_arms[k];
        const float over = feet[1] + g[static_cast<std::size_t>(arm.upper)].m[3][1] - m_place[k][1];
        const float weight = (k == 0 ? left : right) * Reach(over, arm.length);
        if (weight <= 0.0f)
        {
            continue;
        }
        const float side = k == 0 ? -1.0f : 1.0f;
        // the place in the model: the world's less the feet, turned back by the heading
        const float rolled = Rolled(over);
        float in = 0.0f;
        float up = 0.0f;
        Wrist(rolled, in, up);
        const float dx = m_place[k][0] + m_ahead[0] * in - feet[0];
        const float dz = m_place[k][2] + m_ahead[1] * in - feet[2];
        const float hold[3] = {c * dx - s * dz, m_place[k][1] + up - feet[1], s * dx + c * dz};
        const Affine now = g[static_cast<std::size_t>(arm.hand)];
        float target[3];
        for (int i = 0; i < 3; ++i)
        {
            target[i] = now.m[3][i] + (hold[i] - now.m[3][i]) * weight;
        }
        const float ax = c * m_ahead[0] - s * m_ahead[1];
        const float az = s * m_ahead[0] + c * m_ahead[1];
        // under the edge and on its way there, the wrist stays as far before the wall as it hangs
        const float edge[3] = {c * (m_place[k][0] - feet[0]) - s * (m_place[k][2] - feet[2]), m_place[k][1] - feet[1],
                               s * (m_place[k][0] - feet[0]) + c * (m_place[k][2] - feet[2])};
        const float into = (target[0] - edge[0]) * ax + (target[2] - edge[2]) * az + kHangOut;
        if (into > 0.0f && target[1] < edge[1])
        {
            target[0] -= ax * into;
            target[2] -= az * into;
        }
        // the hand from the side it points to at rest round to the way over the edge, then tipped up as far as it hangs, by
        // the weight from the clip's turn
        const float out[3] = {side, 0.0f, 0.0f};
        const float ahead[3] = {ax, 0.0f, az};
        const float level[3] = {az, 0.0f, -ax}; // to the right of the way ahead: a turn round it by less than 0 lifts it
        const Affine held = Compose(Compose(arm.rest, TurnFromTo(out, ahead)),
                                    RotationAxis(level, -kHangTurn * (1.0f - rolled)));
        const Quat turn = Slerp(AffineToQuat(now), AffineToQuat(held), std::min(1.0f, 2.0f * weight));
        const float bend[3] = {0.6f * side, -0.5f, -0.6f};
        SetLimb(model, g, turns, arm.upper, arm.lower, arm.hand, target, bend, bend, QuatToAffine(turn));

        // the fingers: at rest they point out to the side with the palm down, so bent is toward -y
        float bent[3];
        Bent(rolled, bent);
        for (int f = 0; f < 4; ++f)
        {
            for (int b = 0; b < 3; ++b)
            {
                const int joint = arm.fingers[f][b];
                if (joint < 0)
                {
                    continue;
                }
                const float a = bent[b] * (1.0f + kFan[f]);
                const float front[3] = {0.0f, 0.0f, -side}; // turned round this the side goes toward -y
                const Affine hooked = TurnInModelSpace(model, joint, front, a);
                Affine& own = turns[static_cast<std::size_t>(joint)];
                own = QuatToAffine(Slerp(AffineToQuat(own), AffineToQuat(hooked), std::min(1.0f, 2.0f * weight)));
            }
        }
    }
}

} // namespace dl
