#pragma once

// CameraReach.h - she takes the camera from her back and brings it to her eye (docs/DESIGN.md 3.1; 6.7; ARCHITECTURE, Skinned characters: the
//                 last layer over the arms). Plain maths: no Direct3D, tested without a window (tests/test_reach.cpp).
// Why:     the camera hangs on her back, and the viewfinder came up by itself while she stood still under it. The view
//          leaves her back for her eye in a third of a second, so only the first part of the act is ever seen from
//          outside: the hand that goes back, takes hold and pulls the camera round her side. That part is made here.
// Method:  one number, the share of the act done (0: hanging, 1: at the eye; photo::Viewfinder::Reach), gives the whole pose, so
//          it runs backward when the key is let go and can turn round anywhere:
//          1. up to `kHold` the right hand goes from where the clip has it to its grip on the camera, on a bow round the
//             hip, the right shoulder drawn back with it.
//          2. a moment later the camera leaves her back, held by the palm, and goes round the body's upright axis to her
//             right side, a little out and up. At `kSeen` the pose stays: she is not drawn any more.
//          The arm is solved as two bones (SetLimb) with the elbow to a chosen side; the wrist bends no further than a wrist does, and
//          where that takes the palm off the camera the arm is solved again for the palm.
//          Rejected: a keyed clip, because the hand has to meet the camera where the strap and the spring have it at that
//          moment, in every phase of the walk under it. Rejected: the whole way to her face, with both hands; nobody sees it.
#include "render/SkinModel.h"

#include <vector>

namespace dl
{

class CameraReach
{
  public:
    static constexpr float kHold = 0.38f; ///< the share at which the hand has the camera

    static constexpr float kSeen = 0.66f; ///< the share up to which she is drawn (app/TownSessionDraw.cpp)

    /// Finds the camera's joint, the chest and the right arm; false when the figure carries no camera (Apply then does nothing).
    bool Set(const SkinModel& model);

    /// Puts the pose `turns` (PoseTurns, after the springs) at `share` 0 .. 1 of the act. True when it changed the pose.
    bool Apply(const SkinModel& model, std::vector<Affine>& turns, float share) const;

  private:
    struct Arm
    {
        int upper = -1;
        int lower = -1;
        int hand = -1;
    };
    Arm m_right;
    Affine m_handRest; ///< the right hand's turn at rest, in the model
    int m_camera = -1;
    int m_chest = -1;
    int m_neck = -1;
};

} // namespace dl
