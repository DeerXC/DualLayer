// SkinClip.cpp - reads the clip file, samples and blends the clips (render/SkinClip.h).
#include "render/SkinClip.h"

#include "render/ByteReader.h"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iterator>

namespace dl
{

Affine QuatToAffine(const Quat& q)
{
    // XMMatrixRotationQuaternion: the usual column-vector matrix of q, transposed for row vectors
    const float x = q.x;
    const float y = q.y;
    const float z = q.z;
    const float w = q.w;
    Affine out;
    out.m[0][0] = 1 - 2 * (y * y + z * z);
    out.m[0][1] = 2 * (x * y + z * w);
    out.m[0][2] = 2 * (x * z - y * w);
    out.m[1][0] = 2 * (x * y - z * w);
    out.m[1][1] = 1 - 2 * (x * x + z * z);
    out.m[1][2] = 2 * (y * z + x * w);
    out.m[2][0] = 2 * (x * z + y * w);
    out.m[2][1] = 2 * (y * z - x * w);
    out.m[2][2] = 1 - 2 * (x * x + y * y);
    return out;
}

Quat Slerp(const Quat& a, const Quat& b, float t)
{
    // the cosine of the angle between the two on the unit sphere of quaternions (half the angle of the turn between)
    float d = a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w;
    float sign = 1.0f;
    if (d < 0.0f)
    {
        // b and -b are the same turn; the one nearer a goes the short way round (less than half a turn)
        sign = -1.0f;
        d = -d;
    }
    float wa = 1.0f - t;
    float wb = t;
    if (d < 0.9995f)
    {
        // along the great circle from a to b: sin((1 - t) angle) a + sin(t angle) b, over sin(angle), at an even speed
        const float angle = std::acos(d);
        const float s = std::sin(angle);
        wa = std::sin((1.0f - t) * angle) / s;
        wb = std::sin(t * angle) / s;
    }
    // (nearly the same turn: sin(angle) is near 0, and the straight line between them is the arc to a float's
    // precision; it is normalised below)
    wb *= sign;
    Quat q{wa * a.x + wb * b.x, wa * a.y + wb * b.y, wa * a.z + wb * b.z, wa * a.w + wb * b.w};
    const float length = std::sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w);
    q.x /= length;
    q.y /= length;
    q.z /= length;
    q.w /= length;
    return q;
}

namespace
{

constexpr std::uint32_t kVersion = 1;
constexpr std::size_t kNameBytes = 32;    // tools/skin/clips.py NAME_BYTES
constexpr std::size_t kClipBytes = 52;    // name, frames, tracks, fps, loopMetres, syncFrame

} // namespace

bool ParseSkinClips(const std::vector<std::uint8_t>& bytes, const SkinModel& model, std::vector<SkinClip>& out,
                    std::string& error)
{
    ByteReader read{bytes};
    char magic[4] = {};
    read.Raw(magic, sizeof(magic));
    const std::uint32_t version = read.U32();
    const std::uint32_t count = read.U32();
    if (!read.ok || std::string(magic, 4) != "DLCL" || version != kVersion)
    {
        error = "not a clip file of version 1";
        return false;
    }
    std::vector<SkinClip> clips;
    for (std::uint32_t c = 0; c < count; ++c)
    {
        if (bytes.size() - read.at < kClipBytes)
        {
            error = "cut short";
            return false;
        }
        SkinClip clip;
        clip.name = read.Text(kNameBytes);
        const std::uint32_t frames = read.U32();
        const std::uint32_t tracks = read.U32();
        clip.fps = read.F32();
        clip.loopMetres = read.F32();
        clip.syncFrame = read.F32();
        // the counts are checked against the bytes left before anything is made of that size
        const std::uint64_t need = static_cast<std::uint64_t>(tracks) * kNameBytes +
                                   static_cast<std::uint64_t>(frames) * (4 + 16 * static_cast<std::uint64_t>(tracks));
        if (frames == 0 || tracks > static_cast<std::uint32_t>(kMaxJoints) || !(clip.fps > 0.0f) ||
            need > bytes.size() - read.at)
        {
            error = "clip '" + clip.name + "' has counts the file cannot hold";
            return false;
        }
        clip.frames = static_cast<int>(frames);
        for (std::uint32_t t = 0; t < tracks; ++t)
        {
            const std::string name = read.Text(kNameBytes);
            clip.joints.push_back(FindJoint(model, name.c_str())); // -1: this model has no such joint
        }
        clip.rise.reserve(frames);
        clip.turns.reserve(static_cast<std::size_t>(frames) * tracks);
        for (std::uint32_t f = 0; f < frames; ++f)
        {
            clip.rise.push_back(read.F32());
            for (std::uint32_t t = 0; t < tracks; ++t)
            {
                Quat q;
                q.x = read.F32();
                q.y = read.F32();
                q.z = read.F32();
                q.w = read.F32();
                clip.turns.push_back(q);
            }
        }
        clips.push_back(std::move(clip));
    }
    if (!read.ok)
    {
        error = "cut short";
        return false;
    }
    if (read.at != bytes.size())
    {
        error = std::to_string(bytes.size() - read.at) + " bytes left over";
        return false;
    }
    out = std::move(clips);
    return true;
}

bool ReadSkinClips(const std::string& path, const SkinModel& model, std::vector<SkinClip>& out, std::string& error)
{
    std::ifstream file(path, std::ios::binary);
    if (!file)
    {
        error = path + ": cannot be opened";
        return false;
    }
    const std::vector<std::uint8_t> bytes((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
    if (!ParseSkinClips(bytes, model, out, error))
    {
        error = path + ": " + error;
        return false;
    }
    return true;
}

ClipPose SampleClip(const SkinClip& clip, float cycle, std::size_t jointCount)
{
    ClipPose pose;
    pose.turns.assign(jointCount, Quat{});
    if (clip.frames <= 0)
    {
        return pose;
    }
    // the place in the loop in frames, from the sync frame, wrapped into 0 .. frames
    const float frames = static_cast<float>(clip.frames);
    float at = std::fmod(clip.syncFrame + (cycle - std::floor(cycle)) * frames, frames);
    at = at < 0.0f ? at + frames : at;
    const int f0 = std::min(static_cast<int>(at), clip.frames - 1);
    const int f1 = (f0 + 1) % clip.frames; // the last frame runs on into the first: the loop has no seam
    const float t = at - static_cast<float>(f0);
    const std::size_t tracks = clip.joints.size();
    for (std::size_t k = 0; k < tracks; ++k)
    {
        const int joint = clip.joints[k];
        if (joint < 0 || static_cast<std::size_t>(joint) >= jointCount)
        {
            continue;
        }
        pose.turns[static_cast<std::size_t>(joint)] =
            Slerp(clip.turns[static_cast<std::size_t>(f0) * tracks + k], clip.turns[static_cast<std::size_t>(f1) * tracks + k], t);
    }
    pose.rise = clip.rise[static_cast<std::size_t>(f0)] * (1.0f - t) + clip.rise[static_cast<std::size_t>(f1)] * t;
    return pose;
}

ClipPose BlendPoses(const ClipPose& a, const ClipPose& b, float t)
{
    ClipPose out;
    out.turns.resize(a.turns.size());
    for (std::size_t j = 0; j < a.turns.size(); ++j)
    {
        out.turns[j] = j < b.turns.size() ? Slerp(a.turns[j], b.turns[j], t) : a.turns[j];
    }
    out.rise = a.rise * (1.0f - t) + b.rise * t;
    return out;
}

float NaturalSpeed(const SkinClip& clip)
{
    return clip.frames > 0 ? clip.loopMetres * clip.fps / static_cast<float>(clip.frames) : 0.0f;
}

GaitWeights WeighGait(float speed, float walkSpeed, float runSpeed)
{
    GaitWeights w;
    if (speed <= 0.0f || walkSpeed <= 0.0f)
    {
        return w; // all idle
    }
    if (speed < walkSpeed)
    {
        w.walk = speed / walkSpeed;
        w.idle = 1.0f - w.walk;
        return w;
    }
    w.idle = 0.0f;
    w.run = runSpeed > walkSpeed ? std::clamp((speed - walkSpeed) / (runSpeed - walkSpeed), 0.0f, 1.0f) : 1.0f;
    w.walk = 1.0f - w.run;
    return w;
}

bool ClipGait::Set(const SkinModel& model, std::vector<SkinClip> clips, std::string& error)
{
    m_ready = false;
    const auto take = [&](const char* name, SkinClip& into)
    {
        for (SkinClip& c : clips)
        {
            if (c.name == name)
            {
                into = std::move(c);
                return true;
            }
        }
        error = std::string("no clip called ") + name;
        return false;
    };
    if (!take("idle", m_idle) || !take("walk", m_walk) || !take("run", m_run))
    {
        return false;
    }
    if (!(m_walk.loopMetres > 0.0f) || !(m_run.loopMetres > 0.0f))
    {
        error = "walk and run need the length of their loop";
        return false;
    }
    m_hips = FindJoint(model, "hips");
    m_cycle = 0.0f;
    m_idleSeconds = 0.0f;
    m_ready = true;
    return true;
}

void ClipGait::Advance(float speed, float moved, float dt)
{
    if (!m_ready)
    {
        return;
    }
    m_idleSeconds += dt;
    // the loop of the gait shown: the walk's and the run's metres mixed as their weights, so that the cycle turns
    // exactly once while the body moves that far and a foot on the ground keeps its place
    const GaitWeights w = WeighGait(speed, WalkSpeed(), RunSpeed());
    const float gait = w.walk + w.run;
    const float runShare = gait > 0.0f ? w.run / gait : 0.0f;
    const float loop = m_walk.loopMetres * (1.0f - runShare) + m_run.loopMetres * runShare;
    m_cycle += moved / loop;
    m_cycle -= std::floor(m_cycle);
}

std::vector<Affine> ClipGait::Pose(const SkinModel& model, float speed) const
{
    std::vector<Affine> turns;
    if (!m_ready)
    {
        return turns;
    }
    const std::size_t joints = model.joints.size();
    const GaitWeights w = WeighGait(speed, WalkSpeed(), RunSpeed());
    const float idleCycle = m_idleSeconds * m_idle.fps / static_cast<float>(m_idle.frames);
    ClipPose pose = SampleClip(m_idle, idleCycle, joints);
    const float gait = w.walk + w.run;
    if (gait > 0.0f)
    {
        // walk and run at the same cycle (both start at the left foot's strike), then the idle under them
        const ClipPose stride =
            BlendPoses(SampleClip(m_walk, m_cycle, joints), SampleClip(m_run, m_cycle, joints), w.run / gait);
        pose = BlendPoses(pose, stride, gait);
    }
    turns.resize(joints);
    for (std::size_t j = 0; j < joints; ++j)
    {
        turns[j] = QuatToAffine(pose.turns[j]);
    }
    if (m_hips >= 0)
    {
        // the rise is up in model space; the turn is in the hips' own axes, so model up is said in them by the
        // turning rows of the hips' inverse bind ((0, rise, 0) times those rows is rise times the second row)
        const Affine& toHips = model.joints[static_cast<std::size_t>(m_hips)].inverseBind;
        for (int c = 0; c < 3; ++c)
        {
            turns[static_cast<std::size_t>(m_hips)].m[3][c] = pose.rise * toHips.m[1][c];
        }
    }
    return turns;
}

} // namespace dl
