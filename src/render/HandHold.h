#pragma once

// HandHold.h - the hands on the edge of a ledge while the body pulls itself up (docs/DESIGN.md 6.7). Plain maths: no
//              Direct3D, tested without a window (tests/test_handhold.cpp).
// Why:     a climb is one clip for ledges of any height; the hands it has are right for one of them only, and hung in the
//          air or sank into the wall at the others. The feet can miss the wall by a hand's breadth and nobody sees it; a
//          hand that holds an edge must not move on it.
// Method:  when the climb begins, the edge is looked for on the town as drawn ahead of each shoulder, so a wall met at
//          an angle has both hands on it (Grab). Those two places stay fixed in the world, and every frame each arm is
//          solved as two bones with the wrist there (SetLimb, as the legs are), by the weight of the state
//          (ClipStates::HandWeight). How a hand holds follows its own shoulder: under the edge it hangs, the wrist before the
//          wall and the fingers hooked over; as the shoulder rises past the edge the wrist rolls over it, and the palm lies
//          on the top and presses. The elbow points out, down and back, so it folds in the pull and opens in the push.
//          On its way to the edge a hand stays before the wall, and it lets go once its arm can push no further (Reach).
#include "render/FootIk.h"

namespace dl
{

class HandHold
{
public:
    /// Finds the arms of a VRM humanoid; false when there are none (nothing is then done).
    bool Set(const SkinModel& model);

    /// Takes hold of the ledge whose edge is at `edge` (world) straight ahead of the body, (aheadX, aheadZ) the level way
    /// over it. An edge not found ahead of a shoulder is taken as straight across from `edge`.
    void Grab(const float edge[3], float aheadX, float aheadZ, const FloorProbe& probe);

    /// Puts the wrists of the pose `turns` where they hold, by weight (0 .. 1, left and right), the figure standing at `feet`
    /// (world) turned by `yaw`.
    void Apply(const SkinModel& model, std::vector<Affine>& turns, float left, float right, const float feet[3], float yaw) const;

    /// UNITS: metres, world: the place on the edge that a side (0 left, 1 right) holds.
    const float* Place(int side) const { return m_place[side]; }

    /// How far the hand has rolled over the edge: 0 hanging from it, 1 the palm pressing on the top. `over`: metres the
    /// shoulder is above the edge.
    static float Rolled(float over);

    /// How much of a hold is left (1 .. 0) with the shoulder `over` metres above the edge on an arm of `length`: past the
    /// straight arm the body has risen out of its hands.
    static float Reach(float over, float length);

    /// Where the wrist is from the place on the edge at `rolled`: metres ahead (into the ledge) and up.
    static void Wrist(float rolled, float& ahead, float& up);

    /// UNITS: radians each bone of a finger is bent toward the palm at `rolled`, from the knuckle out. Hanging, the knuckles
    /// are at the edge and the fingers lie over it, their ends pressed on the top; pressing, they are nearly straight.
    static void Bent(float rolled, float bend[3]);

private:
    struct Arm
    {
        int upper = -1;
        int lower = -1;
        int hand = -1;
        float length = 0.0f; ///< UNITS: metres from the shoulder to the wrist, straight
        int fingers[4][3] = {}; ///< index to little, from the knuckle out; -1 where the model has none
        Affine rest; ///< the hand's turn at rest: the palm down, the fingers out to the side
    };
    Arm m_arms[2];
    bool m_ready = false;
    float m_place[2][3] = {};
    float m_ahead[2] = {0.0f, 1.0f};
};

} // namespace dl
