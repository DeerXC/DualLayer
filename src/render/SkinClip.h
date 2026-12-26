#pragma once

// SkinClip.h - the clips that move a skinned character (tools/skin/keyed.py writes them, a .dla file): sampled between
//              frames with slerp, looped, and blended by the speed of the body (docs/DESIGN.md 6.7; ARCHITECTURE, Skinned characters:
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

#include <algorithm>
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
    std::string name;            ///< "idle_l", "walk", "run", "stop_l": a loop, a gait or a move
    int frames = 0;              ///< frames of the loop (the last runs on into the first)
    float fps = 30.0f;
    float loopMetres = 0.0f;     ///< UNITS: metres the body moves in one loop; 0: not a gait (the idle)
    float syncFrame = 0.0f;      ///< the frame where the cycle starts (the left foot strikes)
    std::vector<int> joints;     ///< the model's joint of each track; -1: the model has no joint of that name
    std::vector<float> rise;     ///< UNITS: metres, per frame: the hips over their rest height, in model space
    std::vector<float> side;     ///< UNITS: metres, per frame: the hips across, toward the figure's right
    std::vector<float> travel;   ///< UNITS: metres, per frame: the hips ahead of the first frame, never less than
                                 ///< the frame before (a move; 0 in the others)
    std::vector<float> heading;  ///< UNITS: radians, per frame: the body's turn round up from the first frame,
                                 ///< + turns ahead (+Z) toward +X (a move; else 0)
    std::vector<Quat> turns;     ///< frames x tracks, frame by frame
};

/// The clips of the file in `bytes`, their tracks matched by name to the joints of `model`. False, with `error` saying
/// why, for a file that is not a clip file of version 3, is cut short or has bytes left over; `out` is then
/// unchanged.
bool ParseSkinClips(const std::vector<std::uint8_t>& bytes, const SkinModel& model, std::vector<SkinClip>& out,
                    std::string& error);

/// The same from the .dla file at `path`.
bool ReadSkinClips(const std::string& path, const SkinModel& model, std::vector<SkinClip>& out, std::string& error);

/// One pose of a clip: a turn for every joint of the model (identity where the clip drives none) and the hips' place.
struct ClipPose
{
    std::vector<Quat> turns;
    float rise = 0.0f;
    /// UNITS: metres the hips are moved across, toward the figure's right (model +X).
    float side = 0.0f;
};

/// The clip at `cycle` (0 .. 1 of its loop, counted from its sync frame; any value, it wraps): the two frames round it
/// slerped, the last frame running on into the first. `jointCount` is the model's number of joints.
ClipPose SampleClip(const SkinClip& clip, float cycle, std::size_t jointCount);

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

/// How much of each clip the body shows at `speed` (m/s): weights[0] is the idle, weights[1 + i] the gait whose own speed
/// is gaitSpeeds[i] (rising: walk, run, sprint); they sum to 1. Standing: all idle; up to the first gait's speed it
/// comes in; between two gaits' speeds the slower gives way to the faster; past the last, all of the last (its cycle
/// then turns faster than its own pace, as the feet must keep up with the ground). At most two gaits show at once.
std::vector<float> WeighGait(float speed, const std::vector<float>& gaitSpeeds);

/// What the gait does with a foot, read from its clip (MeasureStride).
struct Stride
{
    float loop = 1.0f;    ///< UNITS: metres the body moves a cycle
    float keyed = 1.0f;   ///< UNITS: metres it moves a cycle in the clip: the feet go back under it by these (loop is longer or shorter on a stair)
    float contact = 0.3f; ///< UNITS: metres the ball of the foot lands ahead of the body
    float across = 0.07f; ///< UNITS: metres it lands to its side
    float duty = 0.5f;    ///< 0 .. 1: the share of the cycle the foot stands
    float grade = 0.0f;   ///< UNITS: metres up a metre ahead: the ramp the shown clip is keyed on
};

/// The stride of the gait `clip`: where the ball of the left foot (the joint leftToes) lands, how long it goes back with
/// the ground, and the slope it goes back along.
Stride MeasureStride(const SkinModel& model, const SkinClip& clip, int hips);

/// The traveller's base layer: the idle and the gaits, the cycle the gaits share, and the idle's own time.
constexpr float kKeyedGoing = 0.32f; ///< UNITS: metres: the depth of the treads the gaits of a stair are keyed for

/// How much longer than keyed a step of `keyed` metres (whole treads of kKeyedGoing) is on treads `going` deep: as many of
/// them, or one fewer where that would be a stride no leg takes.
float StairStretch(float keyed, float going);

class ClipGait
{
public:
    /// Takes the clips for `model`; false, with `error`, when one of idle_l, idle_r, walk and run is missing or a gait
    /// has no length. The gaits (walk, run and, when there is one, sprint) must be faster one after the other. Every
    /// other clip is kept for Find: the moves of the graph and the fall.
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
    /// The clip of that name, not a gait or an idle; nullptr: none.
    const SkinClip* Find(const std::string& name) const;

    /// The leg the figure stands on (0 left, 1 right): which of the idle's twins is shown, and which foot steps first.
    void SetStance(int stance) { m_stance = stance; }
    int Stance() const { return m_stance; }
    /// The idle from its first pose: a move into standing ends there.
    void RestartIdle() { m_idleSeconds = 0.0f; }
    /// Puts the gaits `metres` of the gait shown at `speed` before the phase `phase` of their cycle: a move that ends
    /// with a foot landing hands that foot to the gaits.
    void SetCycle(float phase, float metres, float speed);

    float Cycle() const { return m_cycle; }
    /// The own speed (m/s) of every gait, slowest first: walk, run and sprint when cooked.
    const std::vector<float>& GaitSpeeds() const { return m_speeds; }

    /// How much of a stair is under the body: 1 going up, -1 going down, 0 level ground. The gaits then give way to their
    /// twins for the stair (walk_up, run_up, walk_down, run_down; a gait without one shows the one before it).
    /// `going`: UNITS: metres from tread to tread along the way: a step takes whole treads (StairStretch), so the length of the
    /// stride goes with it.
    void SetStair(float stair, float going)
    {
        m_stair = std::clamp(stair, -1.0f, 1.0f);
        m_going = going;
    }
    /// UNITS: m/s: the pace at which gait `i` (0: the slowest) goes a stair of that going, up (`stair` > 0) or down, in its own
    /// rhythm; 0: no twin for it.
    float StairSpeed(std::size_t i, float stair, float going) const;
    /// The stride of the gaits shown at `speed`, mixed as they are.
    Stride StrideNow(float speed) const;
    /// Holds the cycle back by `metres` of the way (below 0: on), so that the feet land that much further along: by
    /// half of `moved`, the way of this frame, at most, for the cycle never runs backwards.
    void HoldBack(float metres, float moved, float speed);

    /// The body's paces (m/s, slowest first: walk, jog, sprint), so that each pace shows its own gait whole: the
    /// weights are then worked out between the paces instead of the clips' own speeds. Only the first paces are used
    /// when there are fewer gaits (no sprint clip: the run is shown at the jog and faster). Paces that do not rise, or
    /// fewer paces than gaits, leave the clips' own speeds. The cycle still turns by each gait's own loop, so the
    /// feet keep their place; a gait shown away from its own speed only turns faster or slower.
    void SetPaces(const std::vector<float>& paces);
    const std::vector<float>& Anchors() const { return m_anchors; }

private:
    /// The twin of gait `i` for the stair under the body; nullptr: none, or no stair.
    const SkinClip* OnStair(std::size_t i) const;
    ClipPose GaitPose(std::size_t i, std::size_t joints) const; ///< gait `i` at the cycle, with its twin as m_stair says
    float Loop(float speed) const { return LoopAt(speed, true); } ///< UNITS: metres of a cycle of the gaits shown at `speed`
    float LoopAt(float speed, bool stretched) const; ///< the same; not `stretched`: as the clips are keyed

    SkinClip m_idle[2];            ///< the weight on the left leg, on the right
    std::vector<SkinClip> m_others; ///< the moves and the air
    std::vector<SkinClip> m_gaits; ///< walk, run, sprint (when cooked), slowest first
    std::vector<float> m_speeds;   ///< their own speeds
    std::vector<SkinClip> m_stairGaits[2]; ///< up, down: the gaits' twins, in the gaits' order (fewer: the last serves on)
    std::vector<Stride> m_strides; ///< of the gaits
    std::vector<Stride> m_stairStrides[2];
    float m_stair = 0.0f;
    float m_going = kKeyedGoing;   ///< UNITS: metres (SetStair)
    std::vector<float> m_anchors;  ///< the speeds the weights are worked out at: the body's paces, else m_speeds
    int m_hips = -1;
    bool m_ready = false;
    float m_cycle = 0.0f;          ///< 0 .. 1: the gaits, from the left foot's strike
    float m_idleSeconds = 0.0f;
    int m_stance = 0;
};

} // namespace dl
