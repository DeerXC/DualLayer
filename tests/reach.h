// reach.h - how far the walking body gets when it runs off an edge, worked out from its settings (tests only;
// docs/DESIGN.md 3.7 and 11).
// Used by test_route.cpp, whose maximal body falls by this rule, and checked against the real controller by
// TestRunOffReach in test_player.cpp, so that the two cannot drift apart: the rule must never be less than what the
// controller does.
#pragma once

#include "scene/Player.h"

#include <algorithm>
#include <cmath>

namespace dl::reach
{

/// UNITS: metres. The body leaves the ground with its centre past the edge and may land with its centre at the lip of
/// the far floor, on the round of its lowest ball (test_player.cpp checks it).
inline constexpr float kEdgeBonus = 0.80f;

/// UNITS: metres. A longer way is a fall, and a fall lands on cells that the walk already reaches.
inline constexpr float kRunOffCap = 5.0f;

/// The furthest that the body lands from the edge on a floor `rise` metres over it (negative: below it), out of a
/// sprint. The body keeps its speed in the air up to `airSpeedMax` (a sprint gives the rest back at the edge), so it is
/// the time down to that floor at that speed, and the bonus. 0 when the floor is higher than the edge.
inline float RunOffReach(const Player::Settings& s, float rise)
{
    if (rise > 0.0f)
    {
        return 0.0f;
    }
    const float down = std::sqrt(-2.0f * rise / s.gravity);
    const float air = std::min(s.walkSpeed * s.sprintMultiplier, s.airSpeedMax);
    return std::min(kRunOffCap, air * down + kEdgeBonus);
}
} // namespace dl::reach
