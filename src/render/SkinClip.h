#pragma once

// SkinClip.h - the clips that move a skinned character (tools/skin/clips.py writes them, a .dla file): sampled between
//              frames with slerp, looped, and blended by the speed of the body (docs/DESIGN.md 6.7, Motion in layers:
//              the base layer). Plain data and maths: no Direct3D, so it is tested without a window
//              (tests/test_clip.cpp); app/Gpu turns the pose into the joint palette.
// A clip holds, for every frame, the turn of each joint it drives (in the joint's own axes, as render/SkinModel's pose)
// and how far the hips rise over their rest height. The cooker has already retargeted it to one character's joints.
// A move (start, stop, turn) also holds, per frame, how far its hips have come ahead and how far its body has turned:
// the cooker took both out of the pose, so the game moves and turns the body by its own rules and matches the clip
// to them (render/ClipStates.h).
// The gait: walk, run and sprint (when cooked) share one cycle (0 .. 1, from the left foot's strike), moved on by the
// metres the body moved, so a foot on the ground stays where it is; the idle runs on its own time.
#include "render/SkinModel.h"

#include <cstdint>
#include <string>
#include <vector>

namespace dl
{

/// A unit quaternion: a turn of angle a round the unit axis k is (k sin(a/2), cos(a/2)). For row vectors, as
/// DirectXMath's XMMatrixRotationQuaternion; q and -q are the same turn.
struct Quat
{
    float x = 0.0f;
    float y = 0.0f;
    float z = 0.0f;
    float w = 1.0f;
};

/// The turn of `q` as a matrix for row vectors (XMMatrixRotationQuaternion), with no place.
Affine QuatToAffine(const Quat& q);

/// The turn of the matrix `a` (its 3 x 3 part, a rotation for row vectors) as a unit quaternion: the inverse of
/// QuatToAffine, with w >= 0.
Quat AffineToQuat(const Affine& a);

/// The turn `t` (0 .. 1) of the way from a to b at an even angular speed, the short way round (slerp).
Quat Slerp(const Quat& a, const Quat& b, float t);

struct SkinClip
{
    std::string name;            ///< "idle", "walk", "run", "sprint"
    int frames = 0;              ///< frames of the loop (the last runs on into the first)
    float fps = 30.0f;
    float loopMetres = 0.0f;     ///< UNITS: metres the body moves in one loop; 0: not a gait (the idle)
    float syncFrame = 0.0f;      ///< the frame where the cycle starts (the left foot strikes)
    std::vector<int> joints;     ///< the model's joint of each track; -1: the model has no joint of that name
    std::vector<float> rise;     ///< UNITS: metres, per frame: the hips over their rest height, in model space
    std::vector<float> travel;   ///< UNITS: metres, per frame: the hips ahead of the first frame, never less than
                                 ///< the frame before (a move; 0 in the others and in a file of version 1)
    std::vector<float> heading;  ///< UNITS: radians, per frame: the body's turn round up from the first frame,
                                 ///< + turns ahead (+Z) toward +X (a move; else 0)
    std::vector<Quat> turns;     ///< frames x tracks, frame by frame
};

/// The clips of the file in `bytes`, their tracks matched by name to the joints of `model`. False, with `error` saying
/// why, for a file that is not a clip file of version 1 or 2, is cut short or has bytes left over; `out` is then
/// unchanged. Version 1 has no travel and heading: they are read as 0.
bool ParseSkinClips(const std::vector<std::uint8_t>& bytes, const SkinModel& model, std::vector<SkinClip>& out,
                    std::string& error);

/// The same from the .dla file at `path`.
bool ReadSkinClips(const std::string& path, const SkinModel& model, std::vector<SkinClip>& out, std::string& error);

/// One pose of a clip: a turn for every joint of the model (identity where the clip drives none) and the hips' rise.
struct ClipPose
{
    std::vector<Quat> turns;
    float rise = 0.0f;
    /// UNITS: metres the hips were raised over the clip's own rise (a move's crouch made shallower, [motion]
    /// move_crouch); the foot IK keeps the feet where the clip put them, so the legs straighten (render/FootIk.h).
    float lift = 0.0f;
    /// UNITS: metres the hips are moved across, toward the figure's right (model +X): a still body's weight over one
    /// foot (render/Attention.h IdleLife); the foot IK keeps the feet where they stand.
    float side = 0.0f;
};

/// The clip at `cycle` (0 .. 1 of its loop, counted from its sync frame; any value, it wraps): the two frames round it
/// slerped, the last frame running on into the first. `jointCount` is the model's number of joints.
ClipPose SampleClip(const SkinClip& clip, float cycle, std::size_t jointCount);

/// A clip played once (the jump): the frame at `seconds` from its sync frame (the take-off the cooker found), slerped
/// as SampleClip, held on its last frame when the time has run past the end.
ClipPose SampleClipOnce(const SkinClip& clip, float seconds, std::size_t jointCount);

/// A clip played once at `frame` (any real number of frames from its first, held at the first and the last): the two
/// frames round it slerped. A move is sampled so, its frame found by the metres moved or the time.
ClipPose SampleClipAt(const SkinClip& clip, float frame, std::size_t jointCount);

/// `perFrame` (a clip's travel or heading) at `frame`: the two frames round it in a straight line, held at the ends;
/// 0 for an empty list.
float ValueAt(const std::vector<float>& perFrame, float frame);

/// The frame of a move where its travel reaches `metres`: between the two frames round it in a straight line, 0 before
/// the travel begins, the last frame past its end.
float FrameAtTravel(const SkinClip& clip, float metres);

/// a to b by t (0 .. 1): every turn slerped, the rise in a straight line.
ClipPose BlendPoses(const ClipPose& a, const ClipPose& b, float t);

/// The pose as turns for SkinMatrices: every quaternion as a matrix, the rise put into the place row of the turn of
/// the joint `hips` (-1: none), said in the hips' own axes through the turning rows of its inverseBind.
std::vector<Affine> PoseTurns(const SkinModel& model, const ClipPose& pose, int hips);

/// The speed a gait clip shows when played at its own pace (m/s): its loop's metres over its loop's seconds.
float NaturalSpeed(const SkinClip& clip);

/// The gait's cycle with holds (0 .. 1 in, 0 .. 1 out): c - hold / (8 pi) sin(8 pi c). The cycle starts at the left
/// foot's strike, so its four slow points, where the speed of the warped cycle is 1 - hold, are the two strikes (0,
/// 1/2) and the two passings between them (1/4, 3/4); between them it runs at up to 1 + hold. The poses where a foot
/// lands or passes are held a moment and the swing between them is quicker, as a drawn walk keeps its key poses on
/// screen longer than its in-betweens. Under 1 the speed never reaches 0, so the cycle never stops or goes back;
/// `hold` is clamped to 0 .. 0.9. The warp moves the clip's planted foot at most loop * hold / (8 pi) from where an
/// even cycle puts it (2.6 cm in a 2.15 m run at 0.3), which the foot lock takes (render/FootIk.h).
float HeldCycle(float cycle, float hold);

/// How much of each clip the body shows at `speed` (m/s): weights[0] is the idle, weights[1 + i] the gait whose own speed
/// is gaitSpeeds[i] (rising: walk, run, sprint); they sum to 1. Standing: all idle; up to the first gait's speed it
/// comes in; between two gaits' speeds the slower gives way to the faster; past the last, all of the last (its cycle
/// then turns faster than its own pace, as the feet must keep up with the ground). At most two gaits show at once.
std::vector<float> WeighGait(float speed, const std::vector<float>& gaitSpeeds);

/// The traveller's base layer: the idle and the gaits, the cycle the gaits share, and the idle's own time.
class ClipGait
{
public:
    /// Takes the clips named idle, walk, run and, when there is one, sprint for `model`; false, with `error`, when one
    /// of the first three is missing or a gait has no length. The gaits must be faster one after the other. The clips
    /// of the air, jump (played once from the take-off) and fall (a loop), are kept when there are; without them the
    /// air is a pose built in code (render/ClipStates.h). The moves, start, stop and turn, are kept when there are;
    /// without one the gaits show that change of speed or heading by themselves.
    bool Set(const SkinModel& model, std::vector<SkinClip> clips, std::string& error);
    bool Ready() const { return m_ready; }

    /// Moves the time on: the idle by `dt` seconds, the cycle by `moved` metres over the loop of the gait shown at
    /// `speed` (the loops of the two gaits shown mixed as their weights), so a foot on the ground stays where it was
    /// set down.
    void Advance(float speed, float moved, float dt);

    /// The pose on the ground at `speed`: the two gaits shown at the shared cycle, blended by their weights, then the
    /// idle blended in, with the blended rise of the hips.
    ClipPose GroundPose(const SkinModel& model, float speed) const;
    /// The same as turns for SkinMatrices (PoseTurns).
    std::vector<Affine> Pose(const SkinModel& model, float speed) const;
    int Hips() const { return m_hips; }
    /// The clips of the air; nullptr when the file has none.
    const SkinClip* Jump() const { return m_jump.frames > 0 ? &m_jump : nullptr; }
    const SkinClip* Fall() const { return m_fall.frames > 0 ? &m_fall : nullptr; }
    /// The moves; nullptr when the file has none.
    const SkinClip* Start() const { return m_start.frames > 0 ? &m_start : nullptr; }
    const SkinClip* Stop() const { return m_stop.frames > 0 ? &m_stop : nullptr; }
    const SkinClip* Turn() const { return m_turn.frames > 0 ? &m_turn : nullptr; }

    float Cycle() const { return m_cycle; }
    /// The own speed (m/s) of every gait, slowest first: walk, run and sprint when cooked.
    const std::vector<float>& GaitSpeeds() const { return m_speeds; }

    /// The body's paces (m/s, slowest first: walk, jog, sprint), so that each pace shows its own gait whole: the
    /// weights are then worked out between the paces instead of the clips' own speeds. Only the first paces are used
    /// when there are fewer gaits (no sprint clip: the run is shown at the jog and faster). Paces that do not rise, or
    /// fewer paces than gaits, leave the clips' own speeds. The cycle still turns by each gait's own loop, so the
    /// feet keep their place; a gait shown away from its own speed only turns faster or slower.
    void SetPaces(const std::vector<float>& paces);
    /// The holds of the gaits' cycle (HeldCycle; 0: an even cycle).
    void SetHold(float hold) { m_hold = hold; }
    const std::vector<float>& Anchors() const { return m_anchors; }

private:
    SkinClip m_idle;
    SkinClip m_jump;               ///< frames 0: none
    SkinClip m_fall;               ///< frames 0: none
    SkinClip m_start;              ///< frames 0: none
    SkinClip m_stop;               ///< frames 0: none
    SkinClip m_turn;               ///< frames 0: none
    std::vector<SkinClip> m_gaits; ///< walk, run, sprint (when cooked), slowest first
    std::vector<float> m_speeds;   ///< their own speeds
    std::vector<float> m_anchors;  ///< the speeds the weights are worked out at: the body's paces, else m_speeds
    int m_hips = -1;
    bool m_ready = false;
    float m_cycle = 0.0f;          ///< 0 .. 1: the gaits, from the left foot's strike
    float m_idleSeconds = 0.0f;
    float m_hold = 0.0f;           ///< HeldCycle's hold of the gaits shown
};

} // namespace dl
