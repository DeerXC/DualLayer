// SpringBones.h - the spring bones of a character on the CPU (VRM 1.0 VRMC_springBone; docs/DESIGN.md 6.7): hair,
// a skirt, a tie swing after the body each frame, by the formula of the VRM 1.0 spec, and the turns they give their
// joints go to the GPU with the animated ones (one joint palette, render/SkinModel.h SkinMatrices).
// The formula, for each joint of a chain, parents first, in the world:
//   next = tail + (tail - before) (1 - drag)          inertia: the motion of the last step, less what drag takes
//        + rest direction * stiffness * step          back toward where the bone points at rest in its parent
//        + gravity direction * gravity power * step   pulled by gravity
// in fixed steps of 1/60 s, as many as a frame's time holds (the inertia is a step's motion, so the step's length
// changes the swing; SpringBones.cpp kStepSeconds)
//   next = joint + |next - joint| set to the bone's length, held in the cone round the rest direction (swingMost, as
//   the extension VRMC_springBone_limit has it: a fall gathered the locks to a knot or laid them over the face); then out of every collider of the chain, to the nearest
//   point that keeps the length (OutOfBall in SpringBones.cpp)
// and the joint turns so that its bone points at `next` (the shortest turn from its rest direction).
// A chain keeps its tails in the space of its centre joint (VRM's `center`) when it names one: the inertia is the
// motion seen from that joint, so its own motion swings nothing. VRoid names the figure's root for every chain: hair
// and a skirt swing with the body's animation and not with walking, where in the world a jog trails a strand of hair
// about 66 degrees. Gravity still pulls in the world's axes, as the spec says.
// The body's way. So a run stopped dead and a lock did not know it. What a rider feels in a car that brakes is given to such a chain as a push,
// by a share that is the chain's own (SkinSpring::carried): next += -(acceleration of the body where the tail is) * carried * step^2.
// And the air, still or a wind, takes along what goes against it (SkinSpring::air): next += (wind - speed there) * air * step.
// The angle is that of the push against the stiffness: tan = push / (stiffness * step), so a stop at 20 m/s^2 lifts a lock of
// stiffness 0.45 by 36 degrees and a jog against still air trails it by a few. The speed is smoothed over kFeels: a stair or a
// frame's jolt is no stop. Both are 0 for the crowd, whose springs are as VRM has them.
// Rejected: the chain's tails kept in the world (no centre). Its inertia is then whole and so is the trail, 66 degrees at a jog.
// No Windows: tests/test_spring.cpp checks it as it is.
#pragma once

#include "render/SkinModel.h"

#include <vector>

namespace dl
{

/// The state of the springs of one character: where each tail was the last two steps, and the pose and place it was
/// drawn at the last frame. Use: one per drawn character; Update every frame after the pose (and the foot IK), before
/// SkinMatrices.
class SpringBones
{
  public:
    /// The joints' turns of this frame (`turns`, as SkinMatrices takes them) with the springs' joints turned where
    /// their bones swing. `world`: the model's place in the world this frame (its rotation round Y and its feet).
    /// `dt`: seconds since the last frame, held to 0 .. 1/30 so that a long frame does not throw the tails away; the
    /// springs step at 60 Hz, as many steps as the time holds, each against the body blended from the last frame's
    /// to this one's at the step's time; at 0 (the game stands still) the tails stand still too.
    /// The first call, a model of another size, a jump of more than teleportMetres or a frame whose pose was not a
    /// number sets the tails at rest. The chains are swung parents first, each reading the pose as the chains before
    /// it left it.
    /// `heading`: UNITS: radians: how far the figure is seen turned from `world` round its up (ClipStates ExtraYaw). In a turn back
    /// `world` spins toward the keys at once and the clip holds the body back against it; the centres turn by the sum, as she is
    /// seen to, or the spin of a frame nobody sees would throw every chain.
    void Update(const SkinModel& model, std::vector<Affine>& turns, const Affine& world, float dt, float heading = 0.0f);

    /// Forget the tails: the next Update sets them at rest (a new place, a cut in a scene).
    void Reset()
    {
        m_tails.clear();
    }

    float wind[3] = {0, 0, 0};   ///< UNITS: m/s, the world's axes: the air where the figure stands
    float teleportMetres = 2.0f; ///< UNITS: metres the model may move in one frame before the tails are set at rest

  private:
    struct Tail
    {
        float now[3] = {0, 0, 0};    ///< where the tail is, in the chain's centre's space (or the world)
        float before[3] = {0, 0, 0}; ///< where it was the step before, in the same space
    };
    std::vector<Tail> m_tails; ///< one per spring joint, springs and their joints in the model's order
    float m_lastPlace[3] = {0, 0, 0};
    float m_leftover = 0.0f; ///< UNITS: seconds of the frames so far that made no step yet
    std::vector<Affine> m_lastTurns; ///< the joints' turns as the last frame drew them (springs swung)
    Affine m_lastWorld;              ///< the model's place in the world the last frame
    Affine m_lastShown;              ///< the turn by `heading` the last frame
    float m_lastYaw = 0.0f;          ///< UNITS: radians: the way the figure was seen to face
    float m_speed[4] = {0, 0, 0, 0}; ///< UNITS: m/s and radians a second round its up: the body's, smoothed
};

} // namespace dl
