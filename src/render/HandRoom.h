// HandRoom.h - the arms give way so that the hands stay outside the skirt (docs/DESIGN.md 6.7; ARCHITECTURE, Skinned characters: after the
//              skirt, which hangs by the legs alone).
// Why:         the clips are keyed without the skirt, and the skirt moves by the legs of the moment. A hand cleared of it by
//              keys in one motion was in it again in the next one, and in every fade between two.
// Method:      each frame some points of the hand (the wrist, two knuckles, two finger tips) look for the nearest link of the
//              skirt's cage. How far a point is from the surface there, along its normal, less the room a hand needs, is how
//              far that hand has to go; the most of its points counts. That way is measured on the pose as it came, so the
//              answer does not feed on itself, follows with a short time constant (out sooner than back), and turns the
//              upper arm by the angle that moves the hand so far.
// No Windows: tests/test_skirt.cpp checks it.
#pragma once

#include "render/Skirt.h"

#include <vector>

namespace dl
{

class HandRoom
{
  public:
    /// Finds the joints of the arms; false when there are none (Apply then does nothing).
    bool Set(const SkinModel& model);

    /// Turns the upper arms of the pose `turns` (PoseTurns) so that the hands are clear of the skirt whose cage is `cage`
    /// (Skirt::Cage, model space). True when an arm was turned, so the pose's matrices are to be made again.
    bool Apply(const SkirtMesh& mesh, const std::vector<float>& cage, const SkinModel& model, std::vector<Affine>& turns,
               float dt);

    static constexpr float kRoom = 0.025f; ///< UNITS: metres from a point of the hand (half a finger thick) to the skirt

  private:
    static constexpr int kPoints = 5;
    struct Arm
    {
        int upper = -1;
        int hand = -1;
        int points[kPoints] = {-1, -1, -1, -1, -1};
        float move[3] = {}; ///< UNITS: metres: how far the hand is moved now
    };
    Arm m_arms[2];
};

} // namespace dl
