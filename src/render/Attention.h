#pragma once

// Attention.h - where the traveller's head turns, and what she does when still (docs/DESIGN.md 6.7;
//               ARCHITECTURE, Skinned characters: after the lean, before the foot IK). Plain maths, tested without a window
//               (tests/test_attention.cpp).
// HeadLook: the neck and head turn toward a point: the yaw and pitch that see it from the eyes (LookAngles), held to
//           the head's reach, eased with a time constant so the head arrives softly; the eyes then finish the look
//           (render/CharacterGaze.h). A point further round than `field` is not looked at: the head comes back ahead.
// IdleLife: what a body standing still does besides its idle clip, once it has stood still a moment: it changes the leg
//           it stands on (Shifts), has a small act of its own (ActNow) or glances at the camera. The motion graph plays
//           the clips of the first two (data/motion/player.graph). One comes 4 to 8 s after the last is over, at a time
//           drawn at random (the author's choice, 2026-12-22), never the same twice running; the draws are a fixed
//           sequence, so a test repeats. The breath is in the idle's own keys.
//           WHY keyed acts: a look aside used to be the head turned alone by a time constant, and read as a machine's; in a
//           clip the chest and the weight go with it.
// Targets:  the game gives the thing in reach (what E would use: a mark, a thing, a person to talk to); with none, an
//           idle glance gives the camera (app/GpuFigure.cpp AnimatePlayerSkin).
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
    float chestShare = 0.0f; ///< the part of the turn to a side the chest takes before them, the arms with it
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
    int m_chest = -1;
    int m_neck = -1;
    int m_head = -1;
    float m_eye[3] = {0.0f, 0.0f, 0.0f}; ///< UNITS: metres: between the eyes at rest (model space)
    float m_yaw = 0.0f;
    float m_pitch = 0.0f;
};

struct IdleSettings
{
    float stillAfter = 0.5f;     ///< UNITS: seconds standing still before the idle life begins (faded in over as long again)
    float gapMin = 4.0f;         ///< UNITS: seconds of the idle alone between two things, at least
    float gapMax = 8.0f;         ///< UNITS: seconds, at most
    float actSeconds = 4.2f;     ///< UNITS: seconds a shift or an act takes, at most (the clips of data/motion/player.toml)
    float glanceSeconds = 1.6f;  ///< UNITS: seconds a glance holds
};

class IdleLife
{
  public:
    /// The things a still body does; the numbers of the first ones are the graph's `act`.
    enum class Act
    {
        None,
        Look,   ///< a look aside
        Strap,  ///< a hand to the strap
        Camera, ///< a hand to the camera at her back
        Shift,  ///< the weight to the other leg
        Glance, ///< a glance at the camera of the game
    };
    void Set(const IdleSettings& settings);
    /// Moves the idle on by `dt`; `still`: the body stands on the ground and no key is held; `busy`: it attends to
    /// something, so only the weight changes.
    void Update(bool still, bool busy, float dt);
    /// True in the one frame in which the body should change the leg it stands on.
    bool Shifts() const { return m_now == Act::Shift; }
    /// Look, Strap or Camera in the one frame in which it begins, else None.
    Act ActNow() const { return m_now < Act::Shift ? m_now : Act::None; }
    /// True while it glances at the camera of the game.
    bool Glances() const { return m_glanceLeft > 0.0f && m_weight > 0.5f; }
    float Weight() const { return m_weight; }

  private:
    float Draw(); ///< 0 .. 1, the next of a fixed sequence
    IdleSettings m_s;
    unsigned m_seed = 2026u;
    float m_stillSeconds = 0.0f;
    float m_weight = 0.0f;
    float m_next = 4.0f; ///< UNITS: seconds to the next thing
    Act m_now = Act::None;
    Act m_last = Act::None;
    float m_glanceLeft = 0.0f;
};

} // namespace dl
