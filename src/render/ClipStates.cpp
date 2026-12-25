// ClipStates.cpp - the walk through the motion graph and the changes between its nodes (render/ClipStates.h).
#include "render/ClipStates.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

// 0 .. 1 eased at both ends (3t^2 - 2t^3): a fade that starts and ends without a kink, so a limb does not start or
// stop moving with a jolt
float Ease(float t)
{
    t = std::clamp(t, 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}


float LastFrame(const SkinClip* clip)
{
    return clip != nullptr ? static_cast<float>(clip->frames - 1) : 0.0f;
}

} // namespace

constexpr float kDriveDone = 0.06f; ///< share of a loop on the clock `drive` round its whole turns: a clip that goes on from there fits

bool ClipStates::Set(MotionGraph graph, const ClipGait& clips, std::string& error)
{
    std::vector<const SkinClip*> found;
    for (const MotionNode& node : graph.Nodes())
    {
        found.push_back(node.clip.empty() ? nullptr : clips.Find(node.clip));
        if (!node.clip.empty() && found.back() == nullptr)
        {
            error = "node " + node.name + ": no clip called " + node.clip;
            return false;
        }
    }
    const MotionSettings settings = m_s;
    *this = ClipStates{};
    m_s = settings;
    m_graph = std::move(graph);
    m_clips = std::move(found);
    m_hips = clips.Hips();
    return true;
}

bool ClipStates::Ended(const MotionInput& in) const
{
    if (Clip() == nullptr)
    {
        return false;
    }
    if (Node().clock == MotionClock::Drive) // a loop is done where the last and the first frame meet
    {
        return std::fabs(std::remainder(in.drive, 1.0f)) < kDriveDone;
    }
    // by the metres the end is known before it is shown: held on it for a frame, the figure would stand still at a run
    return Node().clock == MotionClock::Travel ? m_moveTravel + in.moved >= Clip()->travel.back()
                                               : m_moveFrame >= LastFrame(Clip());
}

GraphValues ClipStates::Values(const MotionInput& in, const MotionEdge& edge) const
{
    GraphValues v{};
    const auto set = [&v](GraphValue which, float value) { v[static_cast<std::size_t>(which)] = value; };
    const auto flag = [&set](GraphValue which, bool on) { set(which, on ? 1.0f : 0.0f); };
    flag(GraphValue::Grounded, in.grounded);
    flag(GraphValue::Back, in.turningBack);
    flag(GraphValue::Shift, in.shift);
    flag(GraphValue::Done, Ended(in));
    const SkinClip* next = m_clips[static_cast<std::size_t>(edge.to)];
    flag(GraphValue::Fits, next != nullptr && in.brakeLeft > 0.0f && in.brakeLeft <= next->travel.back());
    set(GraphValue::Air, m_airSeconds);
    set(GraphValue::Land, in.landWeight);
    set(GraphValue::Speed, in.speed);
    set(GraphValue::Last, m_lastSpeed);
    set(GraphValue::Wish, in.wishSpeed);
    set(GraphValue::Stance, static_cast<float>(in.stance));
    flag(GraphValue::Foot, in.cycle >= 0.25f && in.cycle < 0.75f); // the right foot lands at 1/2
    set(GraphValue::Cycle, in.cycle);
    set(GraphValue::Turn, in.turn * 57.29578f);
    set(GraphValue::Stair, std::fabs(in.stair));
    set(GraphValue::Act, static_cast<float>(in.act));
    return v;
}

bool ClipStates::Update(const MotionInput& in)
{
    if (m_graph.Nodes().empty())
    {
        return false;
    }
    m_lastDt = in.dt;
    m_airSeconds = in.grounded ? 0.0f : m_airSeconds + in.dt;
    const MotionEdge* edge = m_graph.Next(m_at, [&](const MotionEdge& e) { return Values(in, e); });
    if (edge != nullptr)
    {
        Enter(*edge, in);
    }
    else
    {
        m_fade = m_fadeSeconds > 0.0f ? std::min(1.0f, m_fade + in.dt / m_fadeSeconds) : 1.0f;
    }
    MoveOn(in, edge != nullptr);
    m_lastSpeed = in.speed;
    return edge != nullptr;
}

void ClipStates::Enter(const MotionEdge& edge, const MotionInput& in)
{
    // what is shown now is kept as it is (also in the middle of a fade), and the new node takes over from it
    m_ikFrom = IkWeight();
    m_dipFrom = m_dipFrom + ((Node().dip ? 1.0f : 0.0f) - m_dipFrom) * Ease(m_fade);
    m_offsetsDue = m_shownSet;
    const SkinClip* left = Clip();
    m_phase = left != nullptr ? Node().phase : -1.0f;
    m_phaseMetres = 0.0f;
    if (m_phase >= 0.0f)
    {
        // by the time left and not the clip's travel: a turn goes back over its own way; a loop has no end to wait for
        const float seconds = Node().clock == MotionClock::Loop || Node().clock == MotionClock::Drive ? 0.0f : (LastFrame(left) - m_moveFrame) / left->fps;
        m_phaseMetres = std::max(0.0f, seconds) * in.speed;
        if (Node().clock == MotionClock::Travel && Ended(in))
        {
            m_phaseMetres = left->travel.back() - m_moveTravel - in.moved; // past the end: the gait is as far on
        }
    }
    m_at = edge.to;
    m_fade = 0.0f;
    m_fadeSeconds = edge.fade;
}

bool ClipStates::TakePhase(float& phase, float& metres)
{
    if (m_phase < 0.0f)
    {
        return false;
    }
    phase = m_phase;
    metres = m_phaseMetres;
    m_phase = -1.0f;
    return true;
}

void ClipStates::MoveOn(const MotionInput& in, bool entered)
{
    if (entered)
    {
        m_moveFrame = 0.0f;
        m_moveTravel = 0.0f;
        m_turnYaw = in.yaw;
        m_turnWhole = in.turn;
    }
    m_extraYaw = 0.0f;
    const SkinClip* clip = Clip();
    if (clip == nullptr)
    {
        return;
    }
    switch (Node().clock)
    {
    case MotionClock::Brake:
        if (in.brakeLeft > 0.0f)
        {
            // distance matching; never back (a frame's rounding)
            m_moveFrame = std::max(m_moveFrame, FrameAtTravel(*clip, clip->travel.back() - in.brakeLeft));
        }
        else
        {
            m_moveFrame += in.dt * clip->fps; // the body is still: the clip settles by time
        }
        break;
    case MotionClock::Travel:
        m_moveTravel += in.moved;
        m_moveFrame = std::max(m_moveFrame, FrameAtTravel(*clip, m_moveTravel));
        break;
    case MotionClock::Drive:
        m_moveFrame = (in.drive - std::floor(in.drive)) * static_cast<float>(clip->frames);
        break;
    default:
        m_moveFrame += entered ? 0.0f : in.dt * clip->fps;
        break;
    }
    if (clip->heading.back() != 0.0f)
    {
        float turned = ValueAt(clip->heading, m_moveFrame);
        if (Node().clock == MotionClock::Travel) // a start: the keys may point anywhere near the clip's way, and move on
        {
            if (in.wishSpeed > 0.0f)
            {
                m_turnWhole += std::remainder(in.yaw + in.turn - m_turnYaw - m_turnWhole, 6.2831853f);
            }
            turned *= m_turnWhole / clip->heading.back();
        }
        m_extraYaw = std::remainder(m_turnYaw + turned - in.yaw, 6.2831853f);
    }
}

namespace
{

Quat Multiply(const Quat& a, const Quat& b)
{
    return {a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y, a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
            a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w, a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z};
}

Quat Conjugate(const Quat& q) { return {-q.x, -q.y, -q.z, q.w}; }

/// The turn from `to` to `from` (from = offset * to), the shorter way round (w >= 0).
Quat OffsetOf(const Quat& from, const Quat& to)
{
    Quat q = Multiply(from, Conjugate(to));
    if (q.w < 0.0f)
    {
        q = {-q.x, -q.y, -q.z, -q.w};
    }
    return q;
}

/// A turn (w >= 0) as one vector: along its axis, as long as its angle in radians.
void TurnVector(const Quat& q, float out[3])
{
    const float half = std::sqrt(q.x * q.x + q.y * q.y + q.z * q.z);
    const float longer = half > 1.0e-6f ? 2.0f * std::atan2(half, q.w) / half : 2.0f;
    out[0] = q.x * longer;
    out[1] = q.y * longer;
    out[2] = q.z * longer;
}

/// The same turn as `v`, told the other way round its axis (its angle less a whole turn) when that lies nearer to `to`.
/// WHY: a vector goes from +pi to -pi as the turn passes half a round, and the difference of the two over a frame was
/// a speed of a whole turn a frame: the hips spun once round when a turn back was let go just then.
void NearTurn(float v[3], const float to[3])
{
    const float angle = std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
    if (angle < 1.5707963f)
    {
        return; // the other way is over 1.5 pi long, and `to` is at most pi
    }
    const float other = (angle - 6.2831853f) / angle;
    float here = 0.0f;
    float there = 0.0f;
    for (int i = 0; i < 3; ++i)
    {
        here += (v[i] - to[i]) * (v[i] - to[i]);
        there += (v[i] * other - to[i]) * (v[i] * other - to[i]);
    }
    if (there < here)
    {
        for (int i = 0; i < 3; ++i)
        {
            v[i] *= other;
        }
    }
}

} // namespace

float TurnHeading(float yaw, float target, float dt, float rate, float maxRate, float rise, float& speed)
{
    if (!(dt > 0.0f))
    {
        return yaw;
    }
    const float error = std::remainder(target - yaw, 6.2831853f);
    float turn = error * (1.0f - std::exp(-rate * dt));
    const float grown = rise > 0.0f ? speed * (turn < 0.0f ? -1.0f : 1.0f) + maxRate * dt / rise : maxRate;
    const float most = std::clamp(grown, 0.0f, maxRate) * dt;
    turn = std::clamp(turn, -most, most);
    speed = turn / dt;
    return yaw + turn;
}

float InertialOffset(float x0, float v0, float t1, float t)
{
    if (t1 <= 0.0f || t >= t1)
    {
        return 0.0f;
    }
    const float u = t / t1;
    const float left = 1.0f - u;
    const float place = 1.0f - u * u * u * (u * (u * 6.0f - 15.0f) + 10.0f);
    const float speed = u * left * left * left * (1.0f + 3.0f * u);
    return x0 * place + v0 * t1 * speed;
}

float ClipStates::Offset::At(int i, float fade, float t, float first) const
{
    return InertialOffset(x0[i], v0[i], fade, t) - InertialOffset(0.0f, w0[i], fade - first, t - first);
}

/// WHY: the offset alone kept the whole speed of what was shown, and the new clip's own speed came on top of it: a leg
/// that swung ahead in both went twice as fast for the first frames, up to 19 cm per frame per frame at a foot.
void ClipStates::MeasureTargetSpeed(const ClipPose& target)
{
    if (m_lastDt <= 0.0f || m_firstTarget.turns.size() != target.turns.size())
    {
        return;
    }
    for (std::size_t j = 0; j < m_offsets.size() && j < target.turns.size(); ++j)
    {
        TurnVector(OffsetOf(target.turns[j], m_firstTarget.turns[j]), m_offsets[j].w0);
        for (float& w : m_offsets[j].w0)
        {
            w /= m_lastDt;
        }
    }
    if (m_extraYaw != 0.0f && m_hips >= 0 && static_cast<std::size_t>(m_hips) < m_offsets.size())
    {
        m_offsets[static_cast<std::size_t>(m_hips)].w0[1] = 0.0f; // the drawn heading's turn taken back, no motion
    }
    m_riseOffset.w0[0] = (target.rise - m_firstTarget.rise) / m_lastDt;
    m_sideOffset.w0[0] = (target.side - m_firstTarget.side) / m_lastDt;
}

void ClipStates::MeasureOffsets(const ClipPose& target)
{
    const std::size_t n = target.turns.size();
    const bool before = m_shownBefore.turns.size() == n && m_shownDt > 0.0f;
    m_offsets.assign(n, Offset{});
    for (std::size_t j = 0; j < n && j < m_shown.turns.size(); ++j)
    {
        Offset& o = m_offsets[j];
        TurnVector(OffsetOf(m_shown.turns[j], target.turns[j]), o.x0);
        if (before)
        {
            // the offset a frame before against the same target: its change is the speed
            float last[3];
            TurnVector(OffsetOf(m_shownBefore.turns[j], target.turns[j]), last);
            NearTurn(last, o.x0);
            for (int i = 0; i < 3; ++i)
            {
                o.v0[i] = (o.x0[i] - last[i]) / m_shownDt;
            }
        }
    }
    m_riseOffset = Offset{};
    m_riseOffset.x0[0] = m_shown.rise - target.rise;
    if (before)
    {
        m_riseOffset.v0[0] = (m_shown.rise - m_shownBefore.rise) / m_shownDt;
    }
    m_sideOffset = Offset{};
    m_sideOffset.x0[0] = m_shown.side - target.side;
    if (before)
    {
        m_sideOffset.v0[0] = (m_shown.side - m_shownBefore.side) / m_shownDt;
    }
    m_firstDt = m_lastDt;
}

ClipPose ClipStates::Blend(const ClipPose& target)
{
    if (m_offsetsDue && m_shown.turns.size() == target.turns.size())
    {
        MeasureOffsets(target);
        m_firstTarget = target;
        m_speedDue = true;
    }
    else if (m_speedDue)
    {
        MeasureTargetSpeed(target);
        m_speedDue = false;
    }
    m_offsetsDue = false;
    ClipPose out = target;
    if (m_shownSet && m_fade < 1.0f && m_offsets.size() == target.turns.size())
    {
        // one frame on from the change already in its first frame: at 0 the offset gave back the pose of the frame
        // before, and the figure stood still for a frame at every change
        const float t = m_fade * m_fadeSeconds + m_firstDt;
        for (std::size_t j = 0; j < out.turns.size(); ++j)
        {
            const Offset& o = m_offsets[j];
            float v[3];
            for (int i = 0; i < 3; ++i)
            {
                v[i] = o.At(i, m_fadeSeconds, t, m_firstDt);
            }
            const float angle = std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
            if (angle < 1.0e-6f)
            {
                continue;
            }
            const float s = std::sin(0.5f * angle) / angle;
            const Quat turn{v[0] * s, v[1] * s, v[2] * s, std::cos(0.5f * angle)};
            out.turns[j] = Multiply(turn, target.turns[j]);
        }
        out.rise += m_riseOffset.At(0, m_fadeSeconds, t, m_firstDt);
        out.side += m_sideOffset.At(0, m_fadeSeconds, t, m_firstDt);
    }
    m_shownBefore = m_shown;
    m_shown = out;
    m_shownDt = m_lastDt;
    m_shownSet = true;
    return out;
}

float ClipStates::IkWeight() const
{
    const float target = m_graph.Nodes().empty() || Node().ik ? 1.0f : 0.0f;
    return m_ikFrom + (target - m_ikFrom) * Ease(m_fade);
}

float ClipStates::Dip(float landWeight) const
{
    // out over the fade when the landing gives way to the ground, so the last of the weight does not drop out at once
    const float target = !m_graph.Nodes().empty() && Node().dip ? 1.0f : 0.0f;
    return std::max(0.0f, landWeight) * m_s.landingDip * (m_dipFrom + (target - m_dipFrom) * Ease(m_fade));
}

void TurnFigure(const SkinModel& model, ClipPose& pose, int hips, float yaw)
{
    if (hips < 0 || static_cast<std::size_t>(hips) >= pose.turns.size() || yaw == 0.0f)
    {
        return;
    }
    // F = G0 Y G0^-1 after the hips' turn (row vectors): turn * F * G0 = turn * G0 * Y, the hips as posed and then
    // turned round the model's up (Lean puts its F before the turn, round the axis the pose carries along)
    const float up[3] = {0.0f, 1.0f, 0.0f};
    const Affine f = TurnInModelSpace(model, hips, up, yaw);
    const std::size_t h = static_cast<std::size_t>(hips);
    pose.turns[h] = AffineToQuat(Compose(QuatToAffine(pose.turns[h]), f));
}

} // namespace dl
