// test_clip.cpp - tests of the clips that move a skinned character (src/render/SkinClip.h; no window, no GPU).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_clip.cpp src/render/SkinClip.cpp src/render/SkinModel.cpp
//       src/render/Material.cpp src/core/Config.cpp -o test_clip
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only clip
// What is checked: a quaternion gives the same matrix as RotationAxis (DirectXMath's rows); slerp starts at a, ends at
// b, turns at an even angular speed, goes the short way when b is given as -b, and stays a unit quaternion; clips built
// in memory for the test figure (data/test/figure.dls) read back, a track of a joint the model lacks is left out, and a
// wrong mark, an unknown version, a file cut short, counts larger than the file and bytes left over are refused with
// the output unchanged; a move's travel and heading read back, the frame for a distance is found between frames and
// held at the ends, and a file of version 1 reads with travel and heading 0;
// sampling slerps between the two frames round the cycle, starts at the sync frame and runs from the last frame into
// the first; the weights of idle and the gaits (walk, run, an optional sprint) sum to 1, at most two gaits at once, and change as
// the speed passes the clips' own speeds; a sprint slower than the run is refused; the cycle
// turns once while the body moves the loop's metres and stands still while the body does; the held cycle keeps the
// strikes and passings where they are, runs slower there and quicker between, never goes back and wraps into 0 .. 1;
// a clip at rest gives the bind pose, and its rise lifts the hips straight up in model space.
// Returns 1 when a check fails.
#include "check.h"
#include "core/Config.h"
#include "render/SkinClip.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>

namespace
{

using dl::Affine;
using dl::Quat;

constexpr char kFigure[] = "data/test/figure.dls";
constexpr float kPi = 3.14159265f;

bool Near(float a, float b, float tolerance = 1.0e-4f)
{
    return std::fabs(a - b) <= tolerance;
}

bool SameMatrix(const Affine& a, const Affine& b, float tolerance = 1.0e-4f)
{
    for (int r = 0; r < 4; ++r)
    {
        for (int c = 0; c < 3; ++c)
        {
            if (!Near(a.m[r][c], b.m[r][c], tolerance))
            {
                return false;
            }
        }
    }
    return true;
}

Quat AxisAngle(const float axis[3], float radians)
{
    const float s = std::sin(radians / 2);
    return Quat{axis[0] * s, axis[1] * s, axis[2] * s, std::cos(radians / 2)};
}

/// The angle (radians) of the turn from a to b.
float AngleBetween(const Quat& a, const Quat& b)
{
    const float d = std::fabs(a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w);
    return 2.0f * std::acos(std::fmin(d, 1.0f));
}

/// Builds a .dla in memory as tools/skin/clips.py writes it.
struct ClipFile
{
    std::vector<std::uint8_t> bytes;
    std::uint32_t version = 2;  ///< 1: no travel and heading per frame
    float travelStep = 0.0f;    ///< metres ahead a frame (version 2)
    float headingStep = 0.0f;   ///< radians a frame (version 2)

    void Raw(const void* p, std::size_t n)
    {
        const auto* b = static_cast<const std::uint8_t*>(p);
        bytes.insert(bytes.end(), b, b + n);
    }
    void U32(std::uint32_t v) { Raw(&v, 4); }
    void F32(float v) { Raw(&v, 4); }
    void Name(const char* s)
    {
        char buf[32] = {};
        std::memcpy(buf, s, std::min<std::size_t>(std::strlen(s), 31));
        Raw(buf, 32);
    }
    void Header(std::uint32_t clips)
    {
        Raw("DLCL", 4);
        U32(version);
        U32(clips);
    }
    /// A clip of `frames` frames on `tracks`: frame f turns every track by f * step round `axis`, rises f * riseStep.
    void Clip(const char* name, std::uint32_t frames, const std::vector<const char*>& tracks, float loopMetres,
              float sync, const float axis[3], float step, float riseStep)
    {
        Name(name);
        U32(frames);
        U32(static_cast<std::uint32_t>(tracks.size()));
        F32(30.0f);
        F32(loopMetres);
        F32(sync);
        for (const char* t : tracks)
        {
            Name(t);
        }
        for (std::uint32_t f = 0; f < frames; ++f)
        {
            F32(riseStep * static_cast<float>(f));
            if (version >= 2)
            {
                F32(travelStep * static_cast<float>(f));
                F32(headingStep * static_cast<float>(f));
            }
            for (std::size_t k = 0; k < tracks.size(); ++k)
            {
                const Quat q = AxisAngle(axis, step * static_cast<float>(f));
                F32(q.x);
                F32(q.y);
                F32(q.z);
                F32(q.w);
            }
        }
    }
};

void TestQuaternions()
{
    const float axis[3] = {0.48f, 0.6f, 0.64f};
    CHECK(SameMatrix(dl::QuatToAffine(AxisAngle(axis, 0.9f)), dl::RotationAxis(axis, 0.9f)));
    const float z[3] = {0, 0, 1};
    const Quat a = AxisAngle(z, 0.2f);
    const Quat b = AxisAngle(z, 1.4f);
    CHECK(AngleBetween(dl::Slerp(a, b, 0.0f), a) < 1.0e-3f);
    CHECK(AngleBetween(dl::Slerp(a, b, 1.0f), b) < 1.0e-3f);
    // an even angular speed: a quarter of the way is a quarter of the angle (a straight line would not be)
    CHECK(Near(AngleBetween(a, dl::Slerp(a, b, 0.25f)), 0.3f, 1.0e-3f));
    CHECK(SameMatrix(dl::QuatToAffine(dl::Slerp(a, b, 0.5f)), dl::RotationAxis(z, 0.8f)));
    // -b is the same turn as b: the way from a stays the short one, through 0.8, not round the long side
    const Quat negB{-b.x, -b.y, -b.z, -b.w};
    CHECK(SameMatrix(dl::QuatToAffine(dl::Slerp(a, negB, 0.5f)), dl::RotationAxis(z, 0.8f)));
    // nearly the same turn: still a unit quaternion
    const Quat c = dl::Slerp(a, AxisAngle(z, 0.2001f), 0.5f);
    CHECK(Near(c.x * c.x + c.y * c.y + c.z * c.z + c.w * c.w, 1.0f));
}

void TestFile(const dl::SkinModel& model)
{
    const float z[3] = {0, 0, 1};
    ClipFile file;
    file.Header(1);
    file.Clip("walk", 4, {"spine", "tail"}, 2.0f, 1.0f, z, 0.1f, 0.01f);
    std::vector<dl::SkinClip> clips;
    std::string error;
    CHECK(dl::ParseSkinClips(file.bytes, model, clips, error));
    CHECK(clips.size() == 1 && clips[0].name == "walk" && clips[0].frames == 4 && Near(clips[0].loopMetres, 2.0f));
    CHECK(clips.size() == 1 && clips[0].joints.size() == 2 && clips[0].joints[0] == dl::FindJoint(model, "spine") &&
          clips[0].joints[1] == -1); // the figure has no tail

    const auto refused = [&](std::vector<std::uint8_t> bytes)
    {
        std::vector<dl::SkinClip> out(3);
        std::string why;
        return !dl::ParseSkinClips(bytes, model, out, why) && out.size() == 3 && !why.empty();
    };
    std::vector<std::uint8_t> bad = file.bytes;
    bad[0] = 'X';
    CHECK(refused(bad));
    CHECK(refused(std::vector<std::uint8_t>(file.bytes.begin(), file.bytes.end() - 5)));
    std::vector<std::uint8_t> extra = file.bytes;
    extra.push_back(0);
    CHECK(refused(extra));
    std::vector<std::uint8_t> future = file.bytes;
    future[4] = 3; // a version this reader does not know
    CHECK(refused(future));
    std::vector<std::uint8_t> huge = file.bytes;
    const std::uint32_t frames = 0x40000000u;
    std::memcpy(huge.data() + 12 + 32, &frames, 4); // after the header and the clip's name
    CHECK(refused(huge));
}

void TestMoves(const dl::SkinModel& model)
{
    const float z[3] = {0, 0, 1};
    ClipFile file; // a move: 0.1 m ahead and 0.2 radians round up a frame
    file.travelStep = 0.1f;
    file.headingStep = 0.2f;
    file.Header(1);
    file.Clip("stop", 5, {"spine"}, 0.0f, 0.0f, z, 0.2f, 0.0f);
    std::vector<dl::SkinClip> clips;
    std::string error;
    CHECK(dl::ParseSkinClips(file.bytes, model, clips, error) && clips.size() == 1);
    if (clips.size() != 1)
    {
        return;
    }
    const dl::SkinClip& clip = clips[0];
    CHECK(clip.travel.size() == 5 && Near(clip.travel[3], 0.3f) && Near(clip.heading[4], 0.8f));
    CHECK(Near(dl::FrameAtTravel(clip, 0.25f), 2.5f));  // between frames 2 and 3
    CHECK(Near(dl::FrameAtTravel(clip, -1.0f), 0.0f));  // before it begins
    CHECK(Near(dl::FrameAtTravel(clip, 9.0f), 4.0f));   // past its end: the last frame
    CHECK(Near(dl::ValueAt(clip.heading, 1.5f), 0.3f));
    CHECK(Near(dl::ValueAt(clip.heading, 7.0f), 0.8f)); // held at the end
    CHECK(Near(dl::ValueAt({}, 1.0f), 0.0f));
    // a move sampled at a frame: frame 2.5 turns the spine 0.5 round z; past the end the last frame (0.8)
    const std::size_t spine = static_cast<std::size_t>(dl::FindJoint(model, "spine"));
    const std::size_t n = model.joints.size();
    CHECK(SameMatrix(dl::QuatToAffine(dl::SampleClipAt(clip, 2.5f, n).turns[spine]), dl::RotationAxis(z, 0.5f)));
    CHECK(SameMatrix(dl::QuatToAffine(dl::SampleClipAt(clip, 9.0f, n).turns[spine]), dl::RotationAxis(z, 0.8f)));

    ClipFile old; // a file of version 1 still reads, its travel and heading 0
    old.version = 1;
    old.Header(1);
    old.Clip("walk", 3, {"spine"}, 2.0f, 0.0f, z, 0.1f, 0.01f);
    CHECK(dl::ParseSkinClips(old.bytes, model, clips, error) && clips.size() == 1 && clips[0].travel.size() == 3 &&
          Near(clips[0].travel[2], 0.0f) && Near(clips[0].heading[2], 0.0f) && Near(clips[0].rise[2], 0.02f));
}

void TestSample(const dl::SkinModel& model)
{
    const float z[3] = {0, 0, 1};
    ClipFile file;
    file.Header(1);
    file.Clip("walk", 4, {"spine"}, 2.0f, 1.0f, z, 0.2f, 0.01f); // frame f: spine turned f * 0.2 round z
    std::vector<dl::SkinClip> clips;
    std::string error;
    if (!dl::ParseSkinClips(file.bytes, model, clips, error))
    {
        CHECK(false);
        return;
    }
    const dl::SkinClip& clip = clips[0];
    const std::size_t spine = static_cast<std::size_t>(dl::FindJoint(model, "spine"));
    const std::size_t n = model.joints.size();
    // cycle 0 is the sync frame (1); an eighth of the loop later is half a frame on: 0.3 round z
    CHECK(SameMatrix(dl::QuatToAffine(dl::SampleClip(clip, 0.0f, n).turns[spine]), dl::RotationAxis(z, 0.2f)));
    CHECK(SameMatrix(dl::QuatToAffine(dl::SampleClip(clip, 0.125f, n).turns[spine]), dl::RotationAxis(z, 0.3f)));
    CHECK(Near(dl::SampleClip(clip, 0.125f, n).rise, 0.015f));
    // half a frame after the last (3) is half way back to the first (0): 0.3 round z, the short way
    CHECK(SameMatrix(dl::QuatToAffine(dl::SampleClip(clip, 0.625f, n).turns[spine]), dl::RotationAxis(z, 0.3f)));
    CHECK(Near(dl::SampleClip(clip, 0.625f, n).rise, 0.015f));
    // a cycle past 1 or below 0 wraps
    CHECK(SameMatrix(dl::QuatToAffine(dl::SampleClip(clip, 1.125f, n).turns[spine]), dl::RotationAxis(z, 0.3f)));
    CHECK(SameMatrix(dl::QuatToAffine(dl::SampleClip(clip, -0.875f, n).turns[spine]), dl::RotationAxis(z, 0.3f)));
    // a joint the clip does not drive stays at rest
    CHECK(SameMatrix(dl::QuatToAffine(dl::SampleClip(clip, 0.3f, n).turns[0]), Affine{}));
}

void TestWeights()
{
    const std::vector<float> two = {1.4f, 4.0f};          // walk, run
    const std::vector<float> three = {1.4f, 4.0f, 7.0f};  // walk, run, sprint
    const auto is = [](const std::vector<float>& w, std::vector<float> want)
    {
        bool same = w.size() == want.size();
        for (std::size_t i = 0; same && i < w.size(); ++i)
        {
            same = Near(w[i], want[i]);
        }
        return same;
    };
    CHECK(is(dl::WeighGait(0.0f, two), {1, 0, 0}));
    CHECK(is(dl::WeighGait(0.7f, two), {0.5f, 0.5f, 0}));
    CHECK(is(dl::WeighGait(1.4f, two), {0, 1, 0}));
    CHECK(is(dl::WeighGait(2.7f, two), {0, 0.5f, 0.5f}));
    CHECK(is(dl::WeighGait(6.7f, two), {0, 0, 1}));             // no sprint: all run
    CHECK(is(dl::WeighGait(5.5f, three), {0, 0, 0.5f, 0.5f}));  // run gives way to the sprint
    CHECK(is(dl::WeighGait(9.0f, three), {0, 0, 0, 1}));
    CHECK(is(dl::WeighGait(1.0f, {}), {1}));                    // no gaits: idle
    bool sums = true;
    for (float v = 0.0f; v < 9.0f; v += 0.1f)
    {
        const std::vector<float> w = dl::WeighGait(v, three);
        float total = 0.0f;
        int shown = 0;
        for (std::size_t i = 0; i < w.size(); ++i)
        {
            total += w[i];
            sums = sums && w[i] >= 0.0f;
            shown += i > 0 && w[i] > 0.0f ? 1 : 0;
        }
        sums = sums && Near(total, 1.0f) && shown <= 2;
    }
    CHECK(sums);
}

void TestHeld()
{
    // the four slow points stay put; no hold is the even cycle
    for (float c : {0.0f, 0.25f, 0.5f, 0.75f})
    {
        CHECK(Near(dl::HeldCycle(c, 0.3f), c));
    }
    CHECK(Near(dl::HeldCycle(0.1f, 0.0f), 0.1f));
    // the speed at the right foot's strike is 1 - hold, half way to a passing 1 + hold
    const float d = 1.0e-3f;
    CHECK(Near((dl::HeldCycle(0.5f + d, 0.3f) - dl::HeldCycle(0.5f - d, 0.3f)) / (2 * d), 0.7f, 2e-3f));
    CHECK(Near((dl::HeldCycle(0.125f + d, 0.3f) - dl::HeldCycle(0.125f - d, 0.3f)) / (2 * d), 1.3f, 2e-3f));
    // it never goes back, even past the clamp (hold 5 is held at 0.9), and it wraps a cycle past 1
    bool rising = true;
    float last = -1.0f;
    for (int i = 0; i < 1000; ++i)
    {
        const float c = dl::HeldCycle(static_cast<float>(i) / 1000.0f, 5.0f);
        rising = rising && c >= last;
        last = c;
    }
    CHECK(rising);
    CHECK(Near(dl::HeldCycle(1.25f, 0.3f), 0.25f) && Near(dl::HeldCycle(-0.75f, 0.3f), 0.25f));
}

void TestGait(const dl::SkinModel& model)
{
    const float z[3] = {0, 0, 1};
    const float x[3] = {1, 0, 0};
    ClipFile file;
    file.Header(3);
    file.Clip("idle", 10, {"spine"}, 0.0f, 0.0f, z, 0.0f, 0.0f);              // at rest
    file.Clip("walk", 30, {"leftUpperArm"}, 1.5f, 0.0f, x, 0.05f, 0.0f);        // 1.5 m in 1 s: 1.5 m/s
    file.Clip("run", 20, {"leftUpperArm"}, 3.0f, 0.0f, x, -0.05f, 0.0f);        // 3 m in 2/3 s: 4.5 m/s
    std::vector<dl::SkinClip> clips;
    std::string error;
    dl::ClipGait gait;
    CHECK(dl::ParseSkinClips(file.bytes, model, clips, error) && gait.Set(model, clips, error));
    CHECK(gait.GaitSpeeds().size() == 2 && Near(gait.GaitSpeeds()[0], 1.5f) && Near(gait.GaitSpeeds()[1], 4.5f));

    // standing in the idle at rest: the bind pose, every skinning matrix the identity
    const std::vector<Affine> skin = dl::SkinMatrices(model, gait.Pose(model, 0.0f));
    bool identity = true;
    for (const Affine& a : skin)
    {
        identity = identity && SameMatrix(a, Affine{});
    }
    CHECK(identity);

    // at the walk's own speed the cycle turns once while the body moves 1.5 m, in any steps
    for (int i = 0; i < 10; ++i)
    {
        gait.Advance(1.5f, 0.15f, 0.1f);
    }
    CHECK(Near(gait.Cycle(), 0.0f, 1.0e-3f) || Near(gait.Cycle(), 1.0f, 1.0e-3f));
    gait.Advance(1.5f, 0.375f, 0.25f);
    CHECK(Near(gait.Cycle(), 0.25f, 1.0e-3f));
    // above the run's speed the run's loop sets the pace: 3 m a cycle
    gait.Advance(6.0f, 0.75f, 0.125f);
    CHECK(Near(gait.Cycle(), 0.5f, 1.0e-3f));
    // a body that does not move does not move the cycle (pushing into a wall)
    gait.Advance(0.0f, 0.0f, 0.5f);
    CHECK(Near(gait.Cycle(), 0.5f, 1.0e-3f));

    // with a sprint clip (6 m in 0.8 s: 7.5 m/s) the sprint's loop sets the pace past its speed: 6 m a cycle
    ClipFile withSprint;
    withSprint.Header(4);
    withSprint.Clip("idle", 10, {"spine"}, 0.0f, 0.0f, z, 0.0f, 0.0f);
    withSprint.Clip("walk", 30, {"leftUpperArm"}, 1.5f, 0.0f, x, 0.05f, 0.0f);
    withSprint.Clip("run", 20, {"leftUpperArm"}, 3.0f, 0.0f, x, -0.05f, 0.0f);
    withSprint.Clip("sprint", 24, {"leftUpperArm"}, 6.0f, 0.0f, x, 0.02f, 0.0f);
    dl::ClipGait fast;
    CHECK(dl::ParseSkinClips(withSprint.bytes, model, clips, error) && fast.Set(model, clips, error));
    CHECK(fast.GaitSpeeds().size() == 3 && Near(fast.GaitSpeeds()[2], 7.5f));
    fast.Advance(9.0f, 1.5f, 0.2f);
    CHECK(Near(fast.Cycle(), 0.25f, 1.0e-3f));
    // anchored to the body's paces (walk 0.85, jog 4.4, sprint 6.0) each pace shows its own gait whole; the cycle
    // still turns by the gait's own loop (the run's 3 m at the jog)
    fast.SetPaces({0.85f, 4.4f, 6.0f});
    CHECK(fast.Anchors().size() == 3 && Near(fast.Anchors()[0], 0.85f) && Near(fast.Anchors()[1], 4.4f));
    const float before = fast.Cycle();
    fast.Advance(4.4f, 0.75f, 0.2f);
    CHECK(Near(fast.Cycle() - before, 0.25f, 1.0e-3f) || Near(fast.Cycle() - before, -0.75f, 1.0e-3f));
    // the shipped paces ([player] stroll_speed, walk_speed and walk_speed x sprint_multiplier, as TownSessionDraw.cpp
    // hands them over) rise, so each one anchors its gait and none is refused
    dl::Config shipped;
    if (shipped.LoadFile("config/default.ini").errors.empty())
    {
        const float stroll = shipped.GetFloat("player", "stroll_speed", -1.0f);
        const float jog = shipped.GetFloat("player", "walk_speed", -1.0f);
        const float sprint = jog * shipped.GetFloat("player", "sprint_multiplier", -1.0f);
        CHECK(stroll > 0.0f && stroll < jog && jog < sprint);
        fast.SetPaces({stroll, jog, sprint});
        CHECK(Near(fast.Anchors()[0], stroll) && Near(fast.Anchors()[1], jog) && Near(fast.Anchors()[2], sprint));
    }
    else
    {
        CHECK(false); // run from the project root
    }
    // paces that do not rise, or too few, leave the clips' own speeds
    fast.SetPaces({1.4f, 6.0f, 4.4f});
    CHECK(Near(fast.Anchors()[1], 4.5f));
    fast.SetPaces({1.4f, 4.4f});
    CHECK(Near(fast.Anchors()[2], 7.5f));
    // without a sprint clip the first two paces are used
    gait.SetPaces({1.4f, 4.4f, 6.0f});
    CHECK(gait.Anchors().size() == 2 && Near(gait.Anchors()[1], 4.4f));
    // a sprint slower than the run is refused
    ClipFile slowSprint;
    slowSprint.Header(4);
    slowSprint.Clip("idle", 10, {"spine"}, 0.0f, 0.0f, z, 0.0f, 0.0f);
    slowSprint.Clip("walk", 30, {"leftUpperArm"}, 1.5f, 0.0f, x, 0.05f, 0.0f);
    slowSprint.Clip("run", 20, {"leftUpperArm"}, 3.0f, 0.0f, x, -0.05f, 0.0f);
    slowSprint.Clip("sprint", 30, {"leftUpperArm"}, 2.0f, 0.0f, x, 0.02f, 0.0f);
    dl::ClipGait wrong;
    CHECK(dl::ParseSkinClips(slowSprint.bytes, model, clips, error) && !wrong.Set(model, clips, error) && !wrong.Ready());

    std::vector<dl::SkinClip> none;
    dl::ClipGait empty;
    CHECK(!empty.Set(model, none, error) && !empty.Ready() && empty.Pose(model, 1.0f).empty());
}

void TestRise(const dl::SkinModel& model)
{
    const float z[3] = {0, 0, 1};
    ClipFile file;
    file.Header(3);
    file.Clip("idle", 2, {"hips"}, 0.0f, 0.0f, z, 0.0f, 0.0f);
    file.Clip("walk", 2, {"hips"}, 1.0f, 0.0f, z, 0.0f, 0.0f);
    file.Clip("run", 2, {"hips"}, 2.0f, 0.0f, z, 0.0f, 0.0f); // faster than the walk, as Set asks
    // the idle's rise: -0.05 m in both frames
    const std::size_t riseAt = 12 + 52 + 32; // the first frame's rise of the first clip
    const float drop = -0.05f;
    std::memcpy(file.bytes.data() + riseAt, &drop, 4);
    std::memcpy(file.bytes.data() + riseAt + 28, &drop, 4); // a frame: rise, travel, heading, one turn
    std::vector<dl::SkinClip> clips;
    std::string error;
    dl::ClipGait gait;
    CHECK(dl::ParseSkinClips(file.bytes, model, clips, error) && gait.Set(model, clips, error));
    const std::vector<Affine> skin = dl::SkinMatrices(model, gait.Pose(model, 0.0f));
    const std::vector<Affine> rest = dl::SkinMatrices(model, {});
    const int hips = dl::FindJoint(model, "hips");
    const int head = dl::FindJoint(model, "head");
    float a[3], b[3], h0[3], h1[3];
    CHECK(dl::JointPlace(model, rest, hips, a) && dl::JointPlace(model, skin, hips, b));
    CHECK(Near(b[0], a[0]) && Near(b[1], a[1] - 0.05f) && Near(b[2], a[2]));
    // the whole body above the hips goes down with them
    CHECK(dl::JointPlace(model, rest, head, h0) && dl::JointPlace(model, skin, head, h1));
    CHECK(Near(h1[1], h0[1] - 0.05f) && Near(h1[0], h0[0]) && Near(h1[2], h0[2]));
}

} // namespace

int main()
{
    TestQuaternions();
    TestWeights();
    TestHeld();
    dl::SkinModel model;
    std::string error;
    if (dl::ReadSkinModel(kFigure, model, error))
    {
        TestFile(model);
        TestMoves(model);
        TestSample(model);
        TestGait(model);
        TestRise(model);
    }
    else
    {
        CHECK(false);
        std::printf("  %s\n", error.c_str());
    }
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
