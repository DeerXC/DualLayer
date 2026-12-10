#pragma once

// SkinClip.h - the clips that move a skinned character (tools/skin/clips.py writes them, a .dla file): sampled between
//              frames with slerp, looped, and blended by the speed of the body (docs/DESIGN.md 6.7, Motion in layers:
//              the base layer). Plain data and maths: no Direct3D, so it is tested without a window
//              (tests/test_clip.cpp); app/Gpu turns the pose into the joint palette.
// A clip holds, for every frame, the turn of each joint it drives (in the joint's own axes, as render/SkinModel's pose)
// and how far the hips rise over their rest height. The cooker has already retargeted it to one character's joints.
// The gait: walk and run share one cycle (0 .. 1, from the left foot's strike), moved on by the metres the body moved,
// so a foot on the ground stays where it is; the idle runs on its own time.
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

/// The turn `t` (0 .. 1) of the way from a to b at an even angular speed, the short way round (slerp).
Quat Slerp(const Quat& a, const Quat& b, float t);

struct SkinClip
{
    std::string name;            ///< "idle", "walk", "run"
    int frames = 0;              ///< frames of the loop (the last runs on into the first)
    float fps = 30.0f;
    float loopMetres = 0.0f;     ///< UNITS: metres the body moves in one loop; 0: not a gait (the idle)
    float syncFrame = 0.0f;      ///< the frame where the cycle starts (the left foot strikes)
    std::vector<int> joints;     ///< the model's joint of each track; -1: the model has no joint of that name
    std::vector<float> rise;     ///< UNITS: metres, per frame: the hips over their rest height, in model space
    std::vector<Quat> turns;     ///< frames x tracks, frame by frame
};

/// The clips of the file in `bytes`, their tracks matched by name to the joints of `model`. False, with `error` saying
/// why, for a file that is not a clip file of version 1, is cut short or has bytes left over; `out` is then unchanged.
bool ParseSkinClips(const std::vector<std::uint8_t>& bytes, const SkinModel& model, std::vector<SkinClip>& out,
                    std::string& error);

/// The same from the .dla file at `path`.
bool ReadSkinClips(const std::string& path, const SkinModel& model, std::vector<SkinClip>& out, std::string& error);

/// One pose of a clip: a turn for every joint of the model (identity where the clip drives none) and the hips' rise.
struct ClipPose
{
    std::vector<Quat> turns;
    float rise = 0.0f;
};

/// The clip at `cycle` (0 .. 1 of its loop, counted from its sync frame; any value, it wraps): the two frames round it
/// slerped, the last frame running on into the first. `jointCount` is the model's number of joints.
ClipPose SampleClip(const SkinClip& clip, float cycle, std::size_t jointCount);

/// a to b by t (0 .. 1): every turn slerped, the rise in a straight line.
ClipPose BlendPoses(const ClipPose& a, const ClipPose& b, float t);

/// The speed a gait clip shows when played at its own pace (m/s): its loop's metres over its loop's seconds.
float NaturalSpeed(const SkinClip& clip);

/// How much of each clip the body shows at `speed` (m/s); the three sum to 1. Standing: all idle; up to the walk's own
/// speed the walk comes in; between the walk's and the run's own speeds the walk gives way to the run; faster, all run
/// (the cycle then turns faster than the clip's own pace, as the feet must keep up with the ground).
struct GaitWeights
{
    float idle = 1.0f;
    float walk = 0.0f;
    float run = 0.0f;
};
GaitWeights WeighGait(float speed, float walkSpeed, float runSpeed);

/// The traveller's base layer: the three clips, the cycle shared by walk and run, and the idle's own time.
class ClipGait
{
public:
    /// Takes the clips named idle, walk and run for `model`; false, with `error`, when one is missing or a gait has
    /// no length.
    bool Set(const SkinModel& model, std::vector<SkinClip> clips, std::string& error);
    bool Ready() const { return m_ready; }

    /// Moves the time on: the idle by `dt` seconds, the cycle by `moved` metres over the loop of the gait shown at
    /// `speed` (walk and run loops mixed as their weights), so a foot on the ground stays where it was set down.
    void Advance(float speed, float moved, float dt);

    /// The turns of every joint (for SkinMatrices) at `speed`: walk and run at the shared cycle, blended by their
    /// weights, then the idle blended in; the hips lifted by the blended rise.
    std::vector<Affine> Pose(const SkinModel& model, float speed) const;

    float Cycle() const { return m_cycle; }
    float WalkSpeed() const { return NaturalSpeed(m_walk); }
    float RunSpeed() const { return NaturalSpeed(m_run); }

private:
    SkinClip m_idle;
    SkinClip m_walk;
    SkinClip m_run;
    int m_hips = -1;
    bool m_ready = false;
    float m_cycle = 0.0f;       ///< 0 .. 1: walk and run, from the left foot's strike
    float m_idleSeconds = 0.0f;
};

} // namespace dl
