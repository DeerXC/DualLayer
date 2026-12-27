// LimbSolve.h - a limb of two bones put with its end at a place: the leg on the floor (render/FootIk.h), the arm that holds the camera
//               (render/CameraReach.h), and the turn of a hand kept off the skirt (render/HandRoom.h).
// Method:   the law of cosines in the triangle root - middle - end: the bones keep their lengths, the line from the root to the target is known, so
//           the angle at the root is too, and only the side the middle bends to is left to choose.
// Plain maths: no Direct3D, tested without a window (tests/test_footik.cpp).
// UNITS: metres, radians. Space: the model's; row vectors.
#pragma once

#include "render/SkinModel.h"

#include <vector>

namespace dl
{
/// The new place of the knee of a two-bone chain hip (a) - knee (b) - ankle (c) that puts the ankle at `target`, or as
/// near it as the bones reach, along the same line. The bones keep their lengths: |a b| and |b c|. The knee stays on
/// the side of the line hip-target where it was (the plane of a, b, c); for a straight chain it bends toward `pole`.
/// `ankle` gets where the ankle ends (the target, or the nearest reachable point on the line toward it).
/// `bend` (may be null): the way the knee points (the thigh's front); given, the knee bends to its side of the line,
/// so a leg nearly straight bends the way its knee faces however the target lies (render/FootIk.h, step 3).
void SolveTwoBone(const float a[3], const float b[3], const float c[3], const float target[3], const float pole[3],
                  float knee[3], float ankle[3], const float* bend = nullptr);

/// The turn (row vectors, through the origin) that takes direction `from` to direction `to` the short way round:
/// round their cross product by the angle between them. Identity for parallel directions.
Affine TurnFromTo(const float from[3], const float to[3]);

/// Turns the limb upper - lower - end (thigh, shin, foot; upper arm, forearm, hand) of the pose `turns` so its end is at
/// `target` (model space) or as near as it reaches, by SolveTwoBone; the end gets the turn of `endTurn` in the model.
/// `globals` are the pose's (PoseGlobals), and are kept so.
void SetLimb(const SkinModel& model, std::vector<Affine>& globals, std::vector<Affine>& turns, int upper, int lower, int end,
             const float target[3], const float pole[3], const float* bend, const Affine& endTurn);
} // namespace dl
