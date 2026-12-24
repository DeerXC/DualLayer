#pragma once

// ArmFollow.h - the arms follow the body a little late (docs/DESIGN.md 6.7; ARCHITECTURE, Skinned characters: on the pose, after the lean).
//               Plain maths: no Direct3D, tested without a window (tests/test_armfollow.cpp).
// Why:     in a keyed pose upper arm, forearm and hand reach their place in the same frame and stop there, and the arm moves as
//          one stiff piece. In a body the elbow comes after the shoulder and the hand after the elbow, and each swings a
//          little past before it rests.
// Method:  each joint of an arm has a turn of its own that is drawn to the pose's by a spring with damping,
//          w' = w0^2 e - 2 zeta w0 w, with e the turn that is still to go as an axis times an angle, w the speed of the turn,
//          stepped by semi-implicit Euler in steps of 1/240 s at most. Behind a pose that moves evenly such a spring is
//          2 zeta / w0 seconds late, so the setting is that time and w0 comes from it.
//          The upper arm and the forearm follow their own turn against the bone before them: the elbow stays a hinge. The hand
//          follows its turn against the shoulder, so it trails behind the swing of the whole arm; no joint is ever more
//          than kFar from the pose.
//          Rejected: late keys in every motion. They are right in one move, and a change to another in the middle of it has
//          none.
#include "render/SkinClip.h"

namespace dl
{

struct ArmFollowSettings
{
    float arm = 0.030f;  ///< UNITS: seconds the forearm is behind the pose, the upper arm half of it; under 0.01: not at all
    float hand = 0.050f; ///< UNITS: seconds the hand is
};

class ArmFollow
{
  public:
    static constexpr float kFar = 0.6f; ///< UNITS: radians: the most a joint is away from the pose

    /// Finds both arms of a VRM humanoid; false when one is not whole (Apply then does nothing).
    bool Set(const SkinModel& model, const ArmFollowSettings& settings);

    /// Moves the springs on by `dt` seconds toward the arms of `pose` and puts them there. The first call takes the pose as
    /// it is.
    void Apply(const SkinModel& model, ClipPose& pose, float dt);

  private:
    struct Follower
    {
        Quat at;                               ///< the turn shown
        Quat target;                           ///< the pose's, the frame before
        float speed[3] = {0.0f, 0.0f, 0.0f};   ///< UNITS: radians a second, about the axes
    };
    void Follow(Follower& f, const Affine& target, float late, float dt) const;

    ArmFollowSettings m_s;
    int m_joints[2][3] = {{-1, -1, -1}, {-1, -1, -1}}; ///< left and right: upper arm, forearm, hand
    Follower m_followers[2][3];
    bool m_started = false;
};

} // namespace dl
