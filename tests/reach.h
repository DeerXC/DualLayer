// reach.h - how far the walking body can get by a jump, worked out from its settings (tests only; docs/DESIGN.md 3.7
// and 11).
// Used by test_route.cpp, whose maximal body jumps by this rule, and checked against the real controller by
// TestJumpReach in test_player.cpp, so that the two cannot drift apart: the rule must never be less than what the
// controller does.
#pragma once

#include "scene/Player.h"

#include <algorithm>
#include <cmath>

namespace dl::reach
{

/// UNITS: metres. What a take-off after the edge adds to the flight: the jump may be pressed up to 0.08 s after the
/// feet left the edge (coyote time, at the speed of a sprint) and the body may land with its centre at the lip of the
/// far floor. The controller needs about 0.55 m for it (3.51 m on the level from a sprint at 60 frames a second, found
/// by TestJumpReach in steps of 0.05 m; the flight and what the sprint keeps are 2.96 m); the rule keeps 0.75 m, so
/// that it is a little more than the controller and never less (test_player.cpp checks it).
inline constexpr float kEdgeBonus = 0.75f;

/// UNITS: metres. A longer way is a fall, and a fall lands on cells that the walk already reaches.
inline constexpr float kLongJumpCap = 5.0f;

/// The furthest that the body lands from the edge, over a gap, on a floor `rise` metres over the take-off (negative:
/// below it): one jump with the key held from a sprint: the time up to the top and the time down again to that height
/// at walking speed, what the sprint keeps while the air slows the body down to walking speed (a jump is committed:
/// `airAccel` is low), and the bonus. 0 when the floor is above the top of the jump.
inline float JumpReach(const Player::Settings& s, float rise)
{
    if (rise > s.jumpHeight)
    {
        return 0.0f;
    }
    const float up = std::sqrt(2.0f * s.jumpHeight / s.gravity);
    const float down = std::sqrt(2.0f * (s.jumpHeight - rise) / (s.gravity * s.fallGravityScale));
    const float extraSpeed = s.walkSpeed * (s.sprintMultiplier - 1.0f);
    const float slowing = extraSpeed * extraSpeed / (2.0f * (std::max)(s.airAccel, 1.0f));
    const float sprintExtra = std::min(slowing, extraSpeed * (up + down));
    return std::min(kLongJumpCap, s.walkSpeed * (up + down) + sprintExtra + kEdgeBonus);
}

} // namespace dl::reach
