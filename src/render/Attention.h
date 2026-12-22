#pragma once

// Attention.h - where the traveller's head turns, and how she stands when still (docs/DESIGN.md 6.7, Motion in
//               layers: after the lean, before the foot IK). Plain maths, tested without a window
//               (tests/test_attention.cpp).
// HeadLook: the neck and head turn toward a point: the yaw and pitch that see it from the eyes (LookAngles), held to
//           the head's reach, eased with a time constant so the head arrives softly; the eyes then finish the look
//           (render/CharacterGaze.h). A point further round than `field` is not looked at: the head comes back ahead.
// IdleLife: what a body standing still does over its idle clip, faded in once it has stood still a moment: it
//           breathes (the chest rises and falls), moves its weight from one foot to the other, and glances aside or
//           at the camera. A shift and a glance come every 4 to 8 s, at a time
//           drawn at random (the author's choice, 2026-12-22); the draws are a fixed sequence, so a test repeats.
// Weight:   the pelvis moves `across` over the foot that takes the weight and tilts up on that side round that hip
//           (the hips lowered by what the tilt round their middle lifts it), so the other hip drops and its knee
//           bends; the thighs are turned back by the tilt, so the legs keep the clip's angles under it, the back
//           answers so the shoulders stay level, and the foot IK keeps both feet where they stand.
//           WHY: the tilt alone, round the middle of the pelvis with the legs hung under it, swung both knees 5.5 cm
//           sideways together over the held feet (measured in a played run): the legs slid sideways under a still
//           body. A body standing on one leg puts its weight over that foot, the other knee slack.
// Why one layer of small turns: a few joints turned by a few degrees bring a still figure to life without new clips,
//           and each number is a degree or a second in LookSettings and IdleSettings.
// Targets:  the game gives the thing in reach (what E would use: a mark, a thing, a person to talk to); with none, an
//           idle glance gives the camera or a point 3 m aside at eye height (app/Gpu.cpp AnimatePlayerSkin).
#include "render/SkinClip.h"
#include "render/SkinModel.h"

#include <vector>

namespace dl
{

struct LookSettings
{
    float yawMax = 1.05f;    ///< UNITS: radians the head turns at most either way (60 degrees)
    float pitchMax = 0.40f;  ///< UNITS: radians it looks up or down at most (23 degrees)
    float field = 1.75f;     ///< UNITS: radians: a point further round than this (100 degrees) is not looked at
    float seconds = 0.20f;   ///< UNITS: seconds: the time constant the head follows its look with
    float neckShare = 0.4f;  ///< the part of the turn the neck takes; the head takes the rest
};

/// The yaw and pitch (radians) that turn a head at `eye` to see `target`, both in model space (+Z ahead, +X right,
/// +Y up): yaw > 0 to the right, pitch > 0 up, each held to its reach. False (and 0, 0) when the point is further round
/// than `field`, or on the eye.
bool LookAngles(const float eye[3], const float target[3], const LookSettings& s, float& yaw, float& pitch);

class HeadLook
{
  public:
    /// Finds the neck and head; false when the model has neither (Apply then does nothing).
    bool Set(const SkinModel& model, const LookSettings& settings);
    bool Ready() const { return m_head >= 0; }
    /// Moves the look on by `dt` toward `target` (model space; nullptr: ahead). `rise`: the hips' rise of the pose, by
    /// which the eyes stand higher or lower than at rest.
    void Update(const float* target, float rise, float dt);
    /// Turns the neck and head of `pose` by the look.
    void Apply(const SkinModel& model, ClipPose& pose) const;
    float Yaw() const { return m_yaw; }
    float Pitch() const { return m_pitch; }

  private:
    LookSettings m_s;
    int m_neck = -1;
    int m_head = -1;
    float m_eye[3] = {0.0f, 0.0f, 0.0f}; ///< UNITS: metres: between the eyes at rest (model space)
    float m_yaw = 0.0f;
    float m_pitch = 0.0f;
};

struct IdleSettings
{
    float stillAfter = 0.5f;     ///< UNITS: seconds standing still before the idle life fades in (over as long again)
    float breathSeconds = 4.0f;  ///< UNITS: seconds of one breath
    float breath = 0.02f;        ///< UNITS: radians the chest turns up at the top of a breath
    float shift = 0.05f;         ///< UNITS: radians the hips tilt with the weight on one foot (the back answers)
    float across = 0.025f;       ///< UNITS: metres the pelvis moves over the foot with the weight
    float shiftSeconds = 0.8f;   ///< UNITS: seconds a shift of weight takes
    float gapMin = 4.0f;         ///< UNITS: seconds between two shifts or glances, at least
    float gapMax = 8.0f;         ///< UNITS: seconds, at most
    float glanceSeconds = 1.4f;  ///< UNITS: seconds a glance holds
    float glanceYaw = 0.8f;      ///< UNITS: radians a glance aside turns (46 degrees)
    float cameraShare = 0.34f;   ///< the share of glances that go to the camera
};

class IdleLife
{
  public:
    enum class Glance
    {
        None,
        Aside,
        Camera,
    };
    bool Set(const SkinModel& model, const IdleSettings& settings);
    /// Moves the idle on by `dt`; `still`: the body stands on the ground and no key is held.
    void Update(bool still, float dt);
    /// The breath and the weight on one foot, by how far the idle has faded in.
    void Apply(const SkinModel& model, ClipPose& pose) const;
    /// The glance now (None while moving), and for Aside its yaw (radians, > 0 to the right).
    Glance GlanceNow() const { return m_weight > 0.5f ? m_glance : Glance::None; }
    float GlanceYaw() const { return m_glanceYaw; }
    float Weight() const { return m_weight; }
    /// The side the weight is on (-1 left, 1 right), eased between them.
    float Side() const { return m_side; }

  private:
    float Draw(); ///< 0 .. 1, the next of a fixed sequence
    IdleSettings m_s;
    int m_hips = -1;
    int m_spine = -1;
    int m_chest = -1;
    int m_upperChest = -1;
    int m_upperLegs[2] = {-1, -1};
    float m_hipHalf = 0.0f;     ///< UNITS: metres from the middle of the pelvis to a hip joint at rest
    unsigned m_seed = 2026u;
    float m_stillSeconds = 0.0f;
    float m_weight = 0.0f;
    float m_breathPhase = 0.0f;
    float m_next = 4.0f;        ///< UNITS: seconds to the next shift or glance
    float m_sideFrom = 1.0f;
    float m_sideTo = 1.0f;
    float m_sideSeconds = 1.0e3f; ///< since the last shift began
    float m_side = 1.0f;
    Glance m_glance = Glance::None;
    float m_glanceLeft = 0.0f;
    float m_glanceYaw = 0.0f;
};

} // namespace dl
