#pragma once

// ArmSway.h - the arms have weight (docs/DESIGN.md 6.7; ARCHITECTURE, Skinned characters: on the pose, after ArmFollow). Plain maths: no
//             Direct3D, tested without a window (tests/test_armsway.cpp).
// Why:     a keyed arm knows nothing of what the body is thrown into. In the air it held one pose until the ground, at a
//          landing and after a hard stop it hung as if the body had not moved.
// Method:  an arm is a rod hung from a shoulder. Seen from the shoulder, whose acceleration in the world is a, every part of it
//          is pushed by e = -a (what holds it up against gravity while standing still pushes it up in a fall). So
//          1. a is the change of the shoulder's speed in the world over the frame: the body's fall, brake and turn, and
//             what the pose moves the shoulder. No more than kMostKick a frame: a landing stops the body in one, and the knees
//             take the most of it.
//          2. for the rod along u with its middle at d and a radius of inertia k the turn it is given is (u x e) d / k^2
//          3. muscles draw it back to the pose, a spring with damping: w' = gain (u x e) d / k^2 - w0^2 x - 2 zeta w0 w, with x
//             the turn away from the pose as an axis times an angle; semi-implicit Euler in steps of 1/240 s at most
//          4. the forearm the same about the hinge of the elbow alone, held to kCloses and kOpens: with more,
//             the hands came up to her cheek in a fall and before the belly in a brake
//          The spring is slow (about 1.7 swings a second), so a run's quick steps move the arms little and a fall, a landing
//          and a brake much.
//          Rejected: poses for all of it. A fall has another height each time, and a change of motion comes at any frame.
#include "render/SkinClip.h"

namespace dl
{

struct ArmSwaySettings
{
    float gain = 0.35f;    ///< 0: none, 1: as a rod that hangs free but for the spring: hands before the face in a fall
    float swings = 1.7f;   ///< UNITS: 1 / seconds: the spring's own swings
    float damping = 0.5f;  ///< zeta: 1 comes to rest without swinging past
};

class ArmSway
{
  public:
    static constexpr float kFar = 0.30f;       ///< UNITS: radians: the most an upper arm is away from its pose
    static constexpr float kCloses = 0.06f;    ///< UNITS: radians: the most an elbow closes past it ..
    static constexpr float kOpens = 0.12f;     ///< .. and opens
    static constexpr float kMostKick = 2.5f;   ///< UNITS: metres a second

    /// Finds both arms of a VRM humanoid; false when one is not whole (Apply then does nothing).
    bool Set(const SkinModel& model, const ArmSwaySettings& settings);
    void SetSettings(const ArmSwaySettings& settings);

    /// Moves the arms on by `dt` seconds and turns those of `pose` by it. `place` puts the figure in the world. The first call,
    /// a long frame and a figure put elsewhere start it at rest. `loose`: false: they hold something heavy, and nothing throws them.
    void Apply(const SkinModel& model, ClipPose& pose, int hips, const Affine& place, float dt, bool loose = true);

    /// UNITS: radians: how far the upper arm of a side (0 left, 1 right) is from the pose, and how far its elbow is closed.
    float Away(int side) const;
    float Closed(int side) const { return m_arms[side].bend; }

  private:
    struct Arm
    {
        int upper = -1;
        int lower = -1;
        int hand = -1;
        float hinge[3] = {0.0f, 0.0f, 0.0f}; ///< in the forearm's own axes: a turn about it closes the elbow
        float last[3] = {0.0f, 0.0f, 0.0f};  ///< UNITS: metres, world: the shoulder the frame before
        float went[3] = {0.0f, 0.0f, 0.0f};  ///< UNITS: metres a second: its speed then
        float turn[3] = {0.0f, 0.0f, 0.0f};  ///< UNITS: radians, in the axes the upper arm is turned in
        float speed[3] = {0.0f, 0.0f, 0.0f};
        float bend = 0.0f; ///< UNITS: radians
        float bendSpeed = 0.0f;
    };
    ArmSwaySettings m_s;
    Arm m_arms[2];
    int m_frames = 0; ///< seen since the start: a speed needs two, its change three
};

} // namespace dl
