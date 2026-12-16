// SpringBones.h - the spring bones of a character on the CPU (VRM 1.0 VRMC_springBone; docs/DESIGN.md 6.7): hair,
// a skirt, a tie swing after the body each frame, by the formula of the VRM 1.0 spec, and the turns they give their
// joints go to the GPU with the animated ones (one joint palette, render/SkinModel.h SkinMatrices).
// The formula, for each joint of a chain, parents first, in the world (so that walking and turning swing them):
//   next = tail + (tail - before) (1 - drag)          inertia: the motion of the last frame, less what drag takes
//        + rest direction * stiffness * dt            back toward where the bone points at rest in its parent
//        + gravity direction * gravity power * dt     pulled by gravity
//   next = joint + |next - joint| set to the bone's length; then out of every collider of the chain, to the nearest
//   point that keeps the length (OutOfBall in SpringBones.cpp)
// and the joint turns so that its bone points at `next` (the shortest turn from its rest direction).
// Left out: the spring's centre (VRM's `center`, the space a chain swings in; the world is used), as VRoid's chains
// hang from the head and the hips, which move with the figure.
// No Windows: tests/test_spring.cpp checks it as it is.
#pragma once

#include "render/SkinModel.h"

#include <vector>

namespace dl
{

/// The state of the springs of one character: where each tail was the last two frames. Use: one per drawn
/// character; Update every frame after the pose (and the foot IK), before SkinMatrices.
class SpringBones
{
  public:
    /// The joints' turns of this frame (`turns`, as SkinMatrices takes them) with the springs' joints turned where
    /// their bones swing. `world`: the model's place in the world this frame (its rotation round Y and its feet).
    /// `dt`: seconds since the last frame; held to 0 .. 1/30, so a long frame does not throw the tails away, and at 0
    /// (the game stands still) the tails do too. The first call, a model of another size, a jump of more than
    /// teleportMetres or a frame whose pose was not a number sets the tails at rest. The chains are swung parents
    /// first, each reading the pose as the chains before it left it.
    void Update(const SkinModel& model, std::vector<Affine>& turns, const Affine& world, float dt);

    /// Forget the tails: the next Update sets them at rest (a new place, a cut in a scene).
    void Reset()
    {
        m_tails.clear();
    }

    float teleportMetres = 2.0f; ///< UNITS: metres the model may move in one frame before the tails are set at rest

  private:
    struct Tail
    {
        float now[3] = {0, 0, 0};    ///< world: where the tail is
        float before[3] = {0, 0, 0}; ///< world: where it was the frame before
    };
    std::vector<Tail> m_tails; ///< one per spring joint, springs and their joints in the model's order
    float m_lastPlace[3] = {0, 0, 0};
};

} // namespace dl
