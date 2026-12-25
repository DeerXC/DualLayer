#pragma once

// HoldPose.h - the arms round what she carries (docs/DESIGN.md 6.7; ARCHITECTURE, Skinned characters: on the pose, before the arms' lag).
//              Plain maths: no Direct3D, tested without a window (tests/test_holdpose.cpp).
// Why:     a keg stood in the air before her and a line hung from an arm at her side: the clips know nothing of what is carried.
// Method:  a keyed pose per thing (data/motion/player.toml hold_keg, hold_lamp, hold_rope_l and its twin _r), of which the arms are
//          taken from the shoulder to the fingers. Every joint is turned against the one before it, so the arms go with the
//          chest, and hips, legs and head stay the gait's. Each arm, and its fingers, come and go by themselves: a line is
//          passed with both hands up, a hand that hangs at her side with it stays closed, and an arm changes from one thing to the next by way of its own clip.
//          Rejected: every gait keyed again for every thing carried.
#include "render/SkinClip.h"

namespace dl
{

enum class Holds
{
    None,
    Keg, ///< round something wide, with both arms
    Rope, ///< a line's end before the chest, in one hand
    Lamp ///< a lamp by its ring beside the right thigh; the left arm swings
};

/// What the hands do for a line: left, right.
struct LineHands
{
    bool up[2] = {false, false};   ///< raised before her: it has the line, or comes for it or goes from it
    bool fist[2] = {false, false}; ///< closed round it, also in a hand that hangs at her side
};

class HoldPose
{
  public:
    static constexpr float kSeconds = 0.25f; ///< UNITS: seconds an arm takes to come up or go down. TUNE: 0.15 .. 0.4

    /// Takes the arms of the first frame of each clip; a missing one (nullptr) leaves the arms as they are.
    void Set(const SkinModel& model, const SkinClip* keg, const SkinClip* ropeLeft, const SkinClip* ropeRight,
             const SkinClip* lamp = nullptr);

    /// Moves the arms of `pose` toward `holds`, a line as `line` says. With Holds::None they go back
    /// to the pose.
    void Apply(ClipPose& pose, Holds holds, const LineHands& line, float dt);

  private:
    struct Part
    {
        std::vector<int> joints;
        const ClipPose* shown = nullptr; ///< what it holds or lets go of
        float share = 0.0f;              ///< 0 .. 1, even in time
    };
    Part m_parts[2][2]; ///< left and right: from the shoulder to the hand, the fingers
    ClipPose m_keg;
    ClipPose m_lamp;
    ClipPose m_ropes[2]; ///< in the left hand, in the right
};

} // namespace dl
