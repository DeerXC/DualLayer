#pragma once

// Footfalls.h - the moments a foot comes down, read from the pose shown (docs/DESIGN.md 6.7, 10.8): what a footstep sounds by.
//               Plain maths: no Direct3D, tested without a window (tests/test_footfalls.cpp).
// Why:     the keys of a clip put the lowest point of a standing foot's sole on the ground exactly, so the pose itself says when
//          a foot touches it: in a gait, in a stop or a turn, while one motion fades into another, for every figure.
// Method:  the sole is two points, heel and ball, on the ground at rest. A foot is up once its lower one is over kUp, and has
//          come down when it is under kDown again: two heights, so a foot that rests or slides out a little is silent.
//          Off the ground both feet are up, so a landing is heard whatever the pose of the fall.
// Rejected: marks in the clip file at the strikes, because two clips are mixed at every change and only one could be asked;
//          the phase of the gait, which knows nothing of a stop, a turn and a landing.
#include "render/SkinModel.h"

#include <algorithm>
#include <cstddef>
#include <vector>

namespace dl
{

class Footfalls
{
  public:
    static constexpr float kUp = 0.025f;   ///< UNITS: metres
    static constexpr float kDown = 0.008f; ///< UNITS: metres

    /// Finds the feet of a VRM humanoid; false when one is missing (there are no footfalls then).
    bool Set(const SkinModel& model)
    {
        const char* const names[2][2] = {{"leftFoot", "leftToes"}, {"rightFoot", "rightToes"}};
        const std::vector<Affine> rest = RestGlobals(model);
        for (int s = 0; s < 2; ++s)
        {
            m_foot[s] = FindJoint(model, names[s][0]);
            const int toes = FindJoint(model, names[s][1]);
            if (m_foot[s] < 0 || toes < 0)
            {
                m_foot[0] = m_foot[1] = -1;
                return false;
            }
            const Affine& ankle = rest[static_cast<std::size_t>(m_foot[s])];
            const Affine& ball = rest[static_cast<std::size_t>(toes)];
            m_sole[s][0] = {ankle.m[3][0], ankle.m[3][2] - kHeelBack};
            m_sole[s][1] = {ball.m[3][0], ball.m[3][2]};
        }
        return true;
    }

    /// The feet of this frame's pose `turns` (PoseTurns, before the feet are set on the floor: the clip's ground is flat).
    void Update(const SkinModel& model, const std::vector<Affine>& turns, bool grounded, float dt)
    {
        if (m_foot[0] < 0)
        {
            return;
        }
        const std::vector<Affine> globals = PoseGlobals(model, turns);
        float height[2];
        for (int s = 0; s < 2; ++s)
        {
            const std::size_t j = static_cast<std::size_t>(m_foot[s]);
            const Affine moved = Compose(model.joints[j].inverseBind, globals[j]);
            const auto up = [&](const Point& p) { return p.x * moved.m[0][1] + p.z * moved.m[2][1] + moved.m[3][1]; };
            height[s] = std::min(up(m_sole[s][0]), up(m_sole[s][1]));
        }
        Update(height[0], height[1], grounded, dt);
    }

    /// The same from the heights of the two soles over the ground, metres.
    void Update(float left, float right, bool grounded, float dt)
    {
        const float height[2] = {left, right};
        for (int s = 0; s < 2; ++s)
        {
            m_fell[s] = grounded && m_up[s] && height[s] < kDown;
            m_up[s] = !grounded || height[s] > kUp || (m_up[s] && !m_fell[s]);
            if (dt > 0.0f)
            {
                const float down = (m_last[s] - height[s]) / dt;
                m_speed[s] = m_fell[s] ? std::max(down, m_before[s]) : 0.0f; // the last frame of the way down is cut short
                m_before[s] = down;
            }
            m_last[s] = height[s];
        }
    }

    /// Whether the foot of `side` (0 left, 1 right) came down in this frame, and how fast.
    bool Fell(int side) const { return m_fell[side]; }
    float Speed(int side) const { return m_speed[side]; } ///< UNITS: metres a second: its way down, 0 when it did not

  private:
    static constexpr float kHeelBack = 0.055f; ///< UNITS: metres: the heel behind the ankle (tools/skin/rig.py)
    struct Point
    {
        float x = 0.0f;
        float z = 0.0f;
    };
    int m_foot[2] = {-1, -1};
    Point m_sole[2][2]; ///< heel and ball at rest, on the ground
    bool m_up[2] = {false, false};
    bool m_fell[2] = {false, false};
    float m_last[2] = {0.0f, 0.0f};
    float m_before[2] = {0.0f, 0.0f};
    float m_speed[2] = {0.0f, 0.0f};
};

} // namespace dl
