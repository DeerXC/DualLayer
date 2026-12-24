// SkinClip.cpp - reads the clip file, samples and blends the clips (render/SkinClip.h).
#include "render/SkinClip.h"

#include "render/ByteReader.h"

#include <algorithm>
#include <array>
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

Quat AffineToQuat(const Affine& a)
{
    // the trace of QuatToAffine is 3 - 4 (x^2 + y^2 + z^2) = 4 w^2 - 1; the differences across the diagonal give
    // 4 w x, 4 w y, 4 w z. When w is small that divides by nearly 0, so the largest of the four is found first and
    // the others are read against it (Shepperd's method).
    const float(&m)[4][3] = a.m;
    const float trace = m[0][0] + m[1][1] + m[2][2];
    Quat q;
    if (trace > 0.0f)
    {
        const float s = 2.0f * std::sqrt(1.0f + trace); // 4 w
        q.w = 0.25f * s;
        q.x = (m[1][2] - m[2][1]) / s;
        q.y = (m[2][0] - m[0][2]) / s;
        q.z = (m[0][1] - m[1][0]) / s;
    }
    else if (m[0][0] > m[1][1] && m[0][0] > m[2][2])
    {
        const float s = 2.0f * std::sqrt(1.0f + m[0][0] - m[1][1] - m[2][2]); // 4 x
        q.x = 0.25f * s;
        q.w = (m[1][2] - m[2][1]) / s;
        q.y = (m[0][1] + m[1][0]) / s;
        q.z = (m[2][0] + m[0][2]) / s;
    }
    else if (m[1][1] > m[2][2])
    {
        const float s = 2.0f * std::sqrt(1.0f + m[1][1] - m[0][0] - m[2][2]); // 4 y
        q.y = 0.25f * s;
        q.w = (m[2][0] - m[0][2]) / s;
        q.x = (m[0][1] + m[1][0]) / s;
        q.z = (m[1][2] + m[2][1]) / s;
    }
    else
    {
        const float s = 2.0f * std::sqrt(1.0f + m[2][2] - m[0][0] - m[1][1]); // 4 z
        q.z = 0.25f * s;
        q.w = (m[0][1] - m[1][0]) / s;
        q.x = (m[2][0] + m[0][2]) / s;
        q.y = (m[1][2] + m[2][1]) / s;
    }
    // WHY of length 1 again: a follower turns its matrix to this and back every frame, and in a turn past a right angle each
    // round made a rounding error larger: a bent forearm grew by half in a second
    const float length = std::sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w);
    const float k = (q.w < 0.0f ? -1.0f : 1.0f) / length; // -q is the same turn
    return Quat{q.x * k, q.y * k, q.z * k, q.w * k};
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

constexpr std::uint32_t kVersion = 3;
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
        error = "not a clip file of version 3";
        return false;
    }
    constexpr std::uint64_t frameValues = 4; // rise, side, travel, heading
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
                                   static_cast<std::uint64_t>(frames) *
                                       (4 * frameValues + 16 * static_cast<std::uint64_t>(tracks));
        if (frames == 0 || tracks > static_cast<std::uint32_t>(kMaxJoints) || !(clip.fps > 0.0f) || !std::isfinite(clip.fps) ||
            !std::isfinite(clip.loopMetres) || !std::isfinite(clip.syncFrame) ||
            need > bytes.size() - read.at)
        {
            error = "clip '" + clip.name + "' has counts the file cannot hold";
            return false;
        }
        clip.frames = static_cast<int>(frames);
        bool sound = true;
        for (std::uint32_t t = 0; t < tracks; ++t)
        {
            const std::string name = read.Text(kNameBytes);
            clip.joints.push_back(FindJoint(model, name.c_str())); // -1: this model has no such joint
        }
        clip.rise.reserve(frames);
        clip.side.reserve(frames);
        clip.travel.reserve(frames);
        clip.heading.reserve(frames);
        clip.turns.reserve(static_cast<std::size_t>(frames) * tracks);
        for (std::uint32_t f = 0; f < frames; ++f)
        {
            clip.rise.push_back(read.F32());
            clip.side.push_back(read.F32());
            clip.travel.push_back(read.F32());
            clip.heading.push_back(read.F32());
            sound = sound && std::isfinite(clip.rise.back() + clip.side.back() + clip.travel.back() + clip.heading.back());
            for (std::uint32_t t = 0; t < tracks; ++t)
            {
                Quat q;
                q.x = read.F32();
                q.y = read.F32();
                q.z = read.F32();
                q.w = read.F32();
                // a turn is a quaternion of length 1; the comparison is false for one that is not a number
                sound = sound && std::fabs(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w - 1.0f) < 0.01f;
                clip.turns.push_back(q);
            }
        }
        if (read.ok && !sound)
        {
            error = "clip '" + clip.name + "' has a value that is not a number or a turn that is none";
            return false;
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
    if (!clip.side.empty())
    {
        pose.side = clip.side[static_cast<std::size_t>(f0)] * (1.0f - t) + clip.side[static_cast<std::size_t>(f1)] * t;
    }
    return pose;
}

ClipPose SampleClipAt(const SkinClip& clip, float frame, std::size_t jointCount)
{
    const float frames = static_cast<float>(clip.frames);
    const float at = std::clamp(frame, 0.0f, std::max(0.0f, frames - 1.0f));
    return SampleClip(clip, frames > 0.0f ? (at - clip.syncFrame) / frames : 0.0f, jointCount);
}

float ValueAt(const std::vector<float>& perFrame, float frame)
{
    if (perFrame.empty())
    {
        return 0.0f;
    }
    const float last = static_cast<float>(perFrame.size() - 1);
    const float at = std::clamp(frame, 0.0f, last);
    const std::size_t f0 = static_cast<std::size_t>(at);
    const std::size_t f1 = std::min(f0 + 1, perFrame.size() - 1);
    const float t = at - static_cast<float>(f0);
    return perFrame[f0] + (perFrame[f1] - perFrame[f0]) * t;
}

float FrameAtTravel(const SkinClip& clip, float metres)
{
    const std::vector<float>& travel = clip.travel;
    for (std::size_t k = 0; k < travel.size(); ++k)
    {
        if (travel[k] >= metres)
        {
            if (k == 0)
            {
                return 0.0f;
            }
            // the travel never goes back (the cooker made it so), so the frame before is short of the metres
            const float span = travel[k] - travel[k - 1];
            const float t = span > 0.0f ? (metres - travel[k - 1]) / span : 1.0f;
            return static_cast<float>(k - 1) + t;
        }
    }
    return std::max(0.0f, static_cast<float>(clip.frames - 1));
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
    out.side = a.side * (1.0f - t) + b.side * t;
    return out;
}

float NaturalSpeed(const SkinClip& clip)
{
    return clip.frames > 0 ? clip.loopMetres * clip.fps / static_cast<float>(clip.frames) : 0.0f;
}

std::vector<float> WeighGait(float speed, const std::vector<float>& gaitSpeeds)
{
    const std::size_t n = gaitSpeeds.size();
    std::vector<float> w(n + 1, 0.0f);
    if (n == 0 || speed <= 0.0f || gaitSpeeds[0] <= 0.0f)
    {
        w[0] = 1.0f; // all idle
        return w;
    }
    if (speed < gaitSpeeds[0])
    {
        w[1] = speed / gaitSpeeds[0]; // the idle gives way to the slowest gait
        w[0] = 1.0f - w[1];
        return w;
    }
    for (std::size_t i = 0; i + 1 < n; ++i)
    {
        if (speed < gaitSpeeds[i + 1])
        {
            // between two gaits' own speeds: a straight line from the slower to the faster
            const float t = (speed - gaitSpeeds[i]) / (gaitSpeeds[i + 1] - gaitSpeeds[i]);
            w[1 + i] = 1.0f - t;
            w[2 + i] = t;
            return w;
        }
    }
    w[n] = 1.0f; // past the fastest gait's own speed: all of it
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
                c = SkinClip{};
                return true;
            }
        }
        return false;
    };
    m_gaits.clear();
    m_speeds.clear();
    if (!take("idle_l", m_idle[0]) || !take("idle_r", m_idle[1]))
    {
        error = "no clip called idle_l or idle_r";
        return false;
    }
    for (const char* name : {"walk", "run", "sprint"})
    {
        SkinClip gait;
        if (!take(name, gait))
        {
            if (std::string(name) == "sprint")
            {
                break; // the sprint is optional: without it the run turns faster
            }
            error = std::string("no clip called ") + name;
            return false;
        }
        const float speed = NaturalSpeed(gait);
        if (!(gait.loopMetres > 0.0f) || (!m_speeds.empty() && !(speed > m_speeds.back())))
        {
            error = std::string("the ") + name + " needs the length of its loop, faster than the gait before";
            m_gaits.clear();
            m_speeds.clear();
            return false;
        }
        m_gaits.push_back(std::move(gait));
        m_speeds.push_back(speed);
    }
    m_hips = FindJoint(model, "hips");
    m_strides.clear();
    for (const SkinClip& gait : m_gaits)
    {
        m_strides.push_back(MeasureStride(model, gait, m_hips));
    }
    for (int way = 0; way < 2; ++way)
    {
        m_stairGaits[way].clear();
        m_stairStrides[way].clear();
        for (const char* name : {"walk", "run", "sprint"})
        {
            SkinClip gait;
            if (!take((std::string(name) + (way == 0 ? "_up" : "_down")).c_str(), gait) || !(gait.loopMetres > 0.0f))
            {
                break; // a character without them goes up a stair with the gaits of level ground
            }
            m_stairStrides[way].push_back(MeasureStride(model, gait, m_hips));
            m_stairGaits[way].push_back(std::move(gait));
        }
    }
    m_others.clear();
    for (SkinClip& c : clips)
    {
        if (c.frames > 0) // the ones taken above were moved out
        {
            m_others.push_back(std::move(c));
        }
    }
    m_anchors = m_speeds;
    m_cycle = 0.0f;
    m_idleSeconds = 0.0f;
    m_ready = true;
    return true;
}

void ClipGait::SetPaces(const std::vector<float>& paces)
{
    m_anchors = m_speeds;
    if (paces.size() < m_speeds.size())
    {
        return;
    }
    for (std::size_t i = 0; i < m_speeds.size(); ++i)
    {
        if (!(paces[i] > (i == 0 ? 0.0f : paces[i - 1])))
        {
            return; // they must rise, or two gaits would claim one speed
        }
    }
    m_anchors.assign(paces.begin(), paces.begin() + static_cast<std::ptrdiff_t>(m_speeds.size()));
}

void ClipGait::Advance(float speed, float moved, float dt)
{
    if (!m_ready)
    {
        return;
    }
    m_idleSeconds += dt;
    if (!(speed > 0.0f))
    {
        // standing: the middle of the standing leg's stride, so setting off the free foot steps first
        m_cycle = m_stance == 0 ? 0.3f : 0.8f;
        return;
    }
    m_cycle += moved / Loop(speed);
    m_cycle -= std::floor(m_cycle);
    if (!m_anchors.empty() && speed >= m_anchors[0])
    {
        // the leg that bears the weight now; slower, when the idle begins to show, it stays the last one
        m_stance = m_cycle < 0.5f ? 0 : 1;
    }
}

const SkinClip* ClipGait::Find(const std::string& name) const
{
    const auto it = std::find_if(m_others.begin(), m_others.end(), [&](const SkinClip& c) { return c.name == name; });
    return it != m_others.end() ? &*it : nullptr;
}

void ClipGait::SetCycle(float phase, float metres, float speed)
{
    if (m_ready)
    {
        m_cycle = phase - metres / Loop(speed);
        m_cycle -= std::floor(m_cycle);
    }
}

float StairStretch(float keyed, float going)
{
    constexpr float kLongest = 1.45f;
    float treads = std::max(1.0f, std::round(keyed / kKeyedGoing));
    float stretch = treads * going / keyed;
    while (stretch > kLongest && treads > 1.0f)
    {
        treads -= 1.0f;
        stretch = treads * going / keyed;
    }
    return std::clamp(stretch, 0.6f, 2.0f);
}

float ClipGait::StairSpeed(std::size_t i, float stair, float going) const
{
    const std::vector<SkinClip>& twins = m_stairGaits[stair > 0.0f ? 0 : 1];
    if (!m_ready || twins.empty() || i >= m_speeds.size())
    {
        return 0.0f;
    }
    const std::size_t own = std::min(i, twins.size() - 1); // a sprint takes the run's steps, a little quicker
    return NaturalSpeed(twins[own]) * StairStretch(0.5f * twins[own].loopMetres, going) *
           std::min(m_speeds[i] / m_speeds[own], 1.2f);
}

float ClipGait::LoopAt(float speed, bool stretched) const
{
    // the loop of the gait shown: the metres of the gaits shown mixed as their weights, so that the cycle turns exactly
    // once while the body moves that far and a foot on the ground keeps its place (standing: the walk's loop)
    const std::vector<float> w = WeighGait(speed, m_anchors);
    float gait = 0.0f;
    float loop = 0.0f;
    for (std::size_t i = 0; i < m_gaits.size(); ++i)
    {
        gait += w[1 + i];
        float metres = m_gaits[i].loopMetres;
        if (const SkinClip* twin = OnStair(i))
        {
            const float own = twin->loopMetres * (stretched ? StairStretch(0.5f * twin->loopMetres, m_going) : 1.0f);
            metres += (own - metres) * std::fabs(m_stair);
        }
        loop += w[1 + i] * metres;
    }
    return gait > 0.0f ? loop / gait : m_gaits[0].loopMetres;
}

const SkinClip* ClipGait::OnStair(std::size_t i) const
{
    const std::vector<SkinClip>& twins = m_stairGaits[m_stair > 0.0f ? 0 : 1];
    return m_stair == 0.0f || twins.empty() ? nullptr : &twins[std::min(i, twins.size() - 1)];
}

ClipPose ClipGait::GaitPose(std::size_t i, std::size_t joints) const
{
    ClipPose pose = SampleClip(m_gaits[i], m_cycle, joints);
    if (const SkinClip* twin = OnStair(i))
    {
        pose = BlendPoses(pose, SampleClip(*twin, m_cycle, joints), std::fabs(m_stair));
    }
    return pose;
}

Stride ClipGait::StrideNow(float speed) const
{
    const std::vector<float> w = WeighGait(speed, m_anchors);
    Stride out;
    out.loop = m_ready ? Loop(speed) : 1.0f;
    out.keyed = m_ready ? LoopAt(speed, false) : 1.0f;
    out.contact = out.across = out.duty = out.grade = 0.0f;
    float sum = 0.0f;
    const auto add = [&](const Stride& s, float share)
    {
        out.contact += share * s.contact;
        out.across += share * s.across;
        out.duty += share * s.duty;
        out.grade += share * s.grade;
        sum += share;
    };
    for (std::size_t i = 0; i < m_strides.size(); ++i)
    {
        const std::vector<Stride>& twins = m_stairStrides[m_stair > 0.0f ? 0 : 1];
        const float stair = OnStair(i) != nullptr ? std::fabs(m_stair) : 0.0f;
        add(m_strides[i], w[1 + i] * (1.0f - stair));
        if (stair > 0.0f)
        {
            add(twins[std::min(i, twins.size() - 1)], w[1 + i] * stair);
        }
    }
    if (sum > 0.0f)
    {
        out.contact /= sum;
        out.across /= sum;
        out.duty /= sum;
        out.grade /= sum;
    }
    return out;
}

void ClipGait::HoldBack(float metres, float moved, float speed)
{
    if (m_ready)
    {
        // WHY: at the end of a stop the correction was longer than the way, a foot just lifted was back in its stance,
        // and it stood on the tread of its next step in one frame
        const float most = 0.5f * std::max(moved, 0.0f);
        metres = std::clamp(metres, -most, most);
        m_cycle -= metres / Loop(speed);
        m_cycle -= std::floor(m_cycle);
    }
}

Stride MeasureStride(const SkinModel& model, const SkinClip& clip, int hips)
{
    Stride out;
    out.loop = clip.loopMetres;
    out.keyed = clip.loopMetres;
    const int ball = FindJoint(model, "leftToes");
    if (ball < 0 || hips < 0 || clip.frames < 2)
    {
        return out;
    }
    const auto at = [&](int frame)
    {
        const float cycle = static_cast<float>(frame) / static_cast<float>(clip.frames);
        const Affine g = PoseGlobals(model, PoseTurns(model, SampleClip(clip, cycle, model.joints.size()), hips))[static_cast<std::size_t>(ball)];
        return std::array<float, 3>{g.m[3][0], g.m[3][1], g.m[3][2]};
    };
    const std::array<float, 3> lands = at(0);
    out.contact = lands[2];
    out.across = std::fabs(lands[0]);
    // it stands as long as it goes back with the ground: no more than half a frame's way off it
    const float back = clip.loopMetres / static_cast<float>(clip.frames);
    int stands = 1;
    while (stands < clip.frames && std::fabs(at(stands)[2] - (lands[2] - back * static_cast<float>(stands))) < 0.5f * back + 0.01f)
    {
        ++stands;
    }
    out.duty = static_cast<float>(stands - 1) / static_cast<float>(clip.frames);
    // the slope between two places well inside that: the foot rolls on and off at the ends
    const std::array<float, 3> early = at(std::max(1, (stands - 1) / 5));
    const std::array<float, 3> late = at(std::max(2, (stands - 1) * 7 / 10));
    if (early[2] - late[2] > 0.05f)
    {
        out.grade = (early[1] - late[1]) / (early[2] - late[2]);
        out.grade = std::fabs(out.grade) < 0.1f ? 0.0f : out.grade; // level ground, but for the roll of the foot
    }
    return out;
}

ClipPose ClipGait::GroundPose(const SkinModel& model, float speed) const
{
    const std::size_t joints = model.joints.size();
    if (!m_ready)
    {
        return ClipPose{std::vector<Quat>(joints), 0.0f};
    }
    const std::vector<float> w = WeighGait(speed, m_anchors);
    const SkinClip& idle = m_idle[m_stance];
    ClipPose pose = SampleClip(idle, m_idleSeconds * idle.fps / static_cast<float>(idle.frames), joints);
    // at most two gaits have weight, side by side: the first with weight and the one after it
    std::size_t first = 0;
    while (first < m_gaits.size() && w[1 + first] <= 0.0f)
    {
        ++first;
    }
    if (first < m_gaits.size())
    {
        const float a = w[1 + first];
        const float b = first + 1 < m_gaits.size() ? w[2 + first] : 0.0f;
        ClipPose stride = GaitPose(first, joints);
        if (b > 0.0f)
        {
            // both start at the left foot's strike, so they are in step at the same cycle
            stride = BlendPoses(stride, GaitPose(first + 1, joints), b / (a + b));
        }
        pose = BlendPoses(pose, stride, a + b);
    }
    return pose;
}

std::vector<Affine> ClipGait::Pose(const SkinModel& model, float speed) const
{
    if (!m_ready)
    {
        return {};
    }
    return PoseTurns(model, GroundPose(model, speed), m_hips);
}

std::vector<Affine> PoseTurns(const SkinModel& model, const ClipPose& pose, int hips)
{
    const std::size_t joints = model.joints.size();
    std::vector<Affine> turns(joints);
    for (std::size_t j = 0; j < joints && j < pose.turns.size(); ++j)
    {
        turns[j] = QuatToAffine(pose.turns[j]);
    }
    if (hips >= 0 && static_cast<std::size_t>(hips) < joints)
    {
        // the rise is up in model space; the turn is in the hips' own axes, so model up is said in them by the
        // turning rows of the hips' inverse bind ((0, rise, 0) times those rows is rise times the second row), and
        // the side across by the first row
        const Affine& toHips = model.joints[static_cast<std::size_t>(hips)].inverseBind;
        for (int c = 0; c < 3; ++c)
        {
            turns[static_cast<std::size_t>(hips)].m[3][c] = pose.rise * toHips.m[1][c] + pose.side * toHips.m[0][c];
        }
    }
    return turns;
}

} // namespace dl
