// ClipStates.cpp - the states of motion and their cross-fades, and the poses built in code (render/ClipStates.h).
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

bool IkOn(MotionState s)
{
    return s != MotionState::Air && s != MotionState::Clamber; // every state with the feet on the ground
}

bool OnTheGround(MotionState s)
{
    return s == MotionState::Ground || s == MotionState::Stop || s == MotionState::Start || s == MotionState::Turn;
}

float LastFrame(const SkinClip* clip)
{
    return clip != nullptr ? static_cast<float>(clip->frames - 1) : 0.0f;
}

bool CanTurn(const MotionInput& in, const MotionSettings& s)
{
    return in.turn != nullptr && in.turningBack && in.speed >= s.turnFromSpeed;
}

bool CanStop(const MotionInput& in, const MotionSettings& s)
{
    // and only once the brake has no further to go than the clip: before that the gaits slow down (a sprint)
    return in.stop != nullptr && in.wishSpeed <= 0.0f && in.brakeLeft > 0.0f && in.speed >= s.stopFromSpeed &&
           !in.stop->travel.empty() && in.brakeLeft <= in.stop->travel.back();
}

bool CanStart(const MotionInput& in, const MotionSettings& s, float lastSpeed)
{
    return in.start != nullptr && in.wishSpeed >= s.startToSpeed && lastSpeed < s.startStill;
}

} // namespace

bool ClipStates::Update(const MotionInput& in)
{
    m_lastDt = in.dt;
    m_airSeconds = in.grounded ? 0.0f : m_airSeconds + in.dt;
    MotionState next = m_state;
    if (in.clambering)
    {
        next = MotionState::Clamber; // from any state: the climb wins
    }
    else if (!in.grounded && (in.jumping || m_airSeconds >= m_s.airDelay))
    {
        next = MotionState::Air; // a jump at once; a fall only once it is more than the lip of a step
    }
    else if (in.grounded && m_state == MotionState::Air)
    {
        next = MotionState::Landing;
    }
    else if (m_state == MotionState::Landing && in.landWeight < m_s.landEnd)
    {
        next = MotionState::Ground;
    }
    else if (m_state == MotionState::Clamber)
    {
        next = MotionState::Ground; // the climb is over (if the body is in the air, the rule above takes it next)
    }
    else if (in.grounded && OnTheGround(m_state))
    {
        next = OnGround(in);
    }
    const bool changed = next != m_state;
    if (changed)
    {
        Enter(next);
    }
    else
    {
        m_fade = m_fadeSeconds > 0.0f ? std::min(1.0f, m_fade + in.dt / m_fadeSeconds) : 1.0f;
    }
    MoveOn(in, changed);
    // the push: keys going down while the body stands on the ground; it ends after its seconds or in the air
    if (in.grounded && in.wishSpeed > 0.0f && m_lastWish <= 0.0f && m_lastSpeed < m_s.startStill)
    {
        m_pushSeconds = 0.0f;
    }
    else if (m_pushSeconds >= 0.0f)
    {
        m_pushSeconds += in.dt;
        if (!in.grounded || m_pushSeconds >= m_s.pushSeconds)
        {
            m_pushSeconds = -1.0f;
        }
    }
    m_lastSpeed = in.speed;
    m_lastWish = in.wishSpeed;
    return changed;
}

MotionState ClipStates::OnGround(const MotionInput& in) const
{
    switch (m_state)
    {
    case MotionState::Stop:
        if (in.wishSpeed > 0.0f) // keys again: the stop gives way
        {
            return CanStart(in, m_s, m_lastSpeed) ? MotionState::Start : MotionState::Ground;
        }
        return m_moveFrame >= LastFrame(in.stop) ? MotionState::Ground : MotionState::Stop;
    case MotionState::Start:
        if (in.wishSpeed <= 0.0f)
        {
            return MotionState::Ground; // keys let go: the gaits slow down (or the stop takes it from there)
        }
        if (CanTurn(in, m_s))
        {
            return MotionState::Turn;
        }
        return m_moveFrame >= LastFrame(in.start) ? MotionState::Ground : MotionState::Start;
    case MotionState::Turn:
        if (in.wishSpeed <= 0.0f)
        {
            return MotionState::Ground; // keys let go: the turn is cancelled
        }
        return m_moveFrame >= LastFrame(in.turn) ? MotionState::Ground : MotionState::Turn;
    default:
        if (CanTurn(in, m_s))
        {
            return MotionState::Turn;
        }
        if (CanStop(in, m_s))
        {
            return MotionState::Stop;
        }
        return CanStart(in, m_s, m_lastSpeed) ? MotionState::Start : MotionState::Ground;
    }
}

void ClipStates::MoveOn(const MotionInput& in, bool entered)
{
    if (entered)
    {
        m_moveFrame = 0.0f;
        m_moveTravel = 0.0f;
        m_turnYaw = in.yaw;
    }
    switch (m_state)
    {
    case MotionState::Stop:
        if (in.brakeLeft > 0.0f)
        {
            // distance matching: the frame with as far to go to the clip's end as the body has to its stop; never
            // back (a frame's rounding)
            const float clipLeft = in.stop->travel.back() - in.brakeLeft;
            m_moveFrame = std::max(m_moveFrame, FrameAtTravel(*in.stop, clipLeft));
        }
        else
        {
            m_moveFrame += in.dt * in.stop->fps; // the body is still: the clip settles by time
        }
        break;
    case MotionState::Start:
        m_moveTravel += in.moved;
        m_moveFrame = std::max(m_moveFrame, FrameAtTravel(*in.start, m_moveTravel));
        break;
    case MotionState::Turn:
    {
        if (!entered)
        {
            m_moveFrame += in.dt * in.turn->fps;
        }
        // the clip's turn stretched to half a circle (its own is less: the cut keeps the quick middle of it)
        const float end = in.turn->heading.empty() ? 0.0f : in.turn->heading.back();
        const float stretch = std::fabs(end) > 0.1f ? 3.14159265f / std::fabs(end) : 1.0f;
        const float shown = m_turnYaw + ValueAt(in.turn->heading, m_moveFrame) * stretch;
        m_extraYaw = std::remainder(shown - in.yaw, 6.2831853f);
        break;
    }
    default:
        break;
    }
}

void ClipStates::Enter(MotionState next)
{
    // what is shown now is frozen as it is (also in the middle of a fade), and the new state fades in from it
    m_ikFrom = IkWeight();
    m_offsetsDue = m_shownSet;
    m_previous = m_state;
    m_state = next;
    m_fade = 0.0f;
    m_fadeSeconds = next == MotionState::Landing ? m_s.landFadeSeconds : m_s.fadeSeconds;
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

} // namespace

float TurnHeading(float yaw, float target, float dt, float rate, float maxRate)
{
    const float error = std::remainder(target - yaw, 6.2831853f);
    float turn = error * (1.0f - std::exp(-rate * dt));
    const float most = maxRate * dt;
    turn = std::clamp(turn, -most, most);
    return yaw + turn;
}

float InertialOffset(float x0, float v0, float t1, float t)
{
    if (x0 < 0.0f)
    {
        return -InertialOffset(-x0, -v0, t1, t);
    }
    if (x0 <= 0.0f || t1 <= 0.0f)
    {
        return 0.0f;
    }
    v0 = std::min(v0, 0.0f); // moving away from 0: taken as still
    if (v0 < 0.0f)
    {
        t1 = std::min(t1, -5.0f * x0 / v0);
    }
    if (t >= t1)
    {
        return 0.0f;
    }
    const float t2 = t1 * t1;
    const float a0 = std::max(0.0f, (-8.0f * v0 * t1 - 20.0f * x0) / t2);
    const float A = -(a0 * t2 + 6.0f * v0 * t1 + 12.0f * x0) / (2.0f * t2 * t2 * t1);
    const float B = (3.0f * a0 * t2 + 16.0f * v0 * t1 + 30.0f * x0) / (2.0f * t2 * t2);
    const float C = -(3.0f * a0 * t2 + 12.0f * v0 * t1 + 20.0f * x0) / (2.0f * t2 * t1);
    return (((((A * t + B) * t + C) * t + 0.5f * a0) * t + v0) * t) + x0;
}

void ClipStates::MeasureOffsets(const ClipPose& target)
{
    const std::size_t n = target.turns.size();
    const bool before = m_shownBefore.turns.size() == n && m_lastDt > 0.0f;
    m_offsets.assign(n, Offset{});
    for (std::size_t j = 0; j < n && j < m_shown.turns.size(); ++j)
    {
        Offset& o = m_offsets[j];
        const Quat q = OffsetOf(m_shown.turns[j], target.turns[j]);
        const float half = std::sqrt(q.x * q.x + q.y * q.y + q.z * q.z);
        if (half < 1.0e-6f)
        {
            continue; // no offset: o stays 0
        }
        o.axis[0] = q.x / half;
        o.axis[1] = q.y / half;
        o.axis[2] = q.z / half;
        o.x0 = 2.0f * std::atan2(half, q.w);
        if (before)
        {
            // the offset a frame before against the same target, about the same axis: its change is the speed
            const Quat p = OffsetOf(m_shownBefore.turns[j], target.turns[j]);
            const float along = p.x * o.axis[0] + p.y * o.axis[1] + p.z * o.axis[2];
            o.v0 = (o.x0 - 2.0f * std::atan2(along, p.w)) / m_lastDt;
        }
    }
    m_riseOffset = Offset{};
    m_riseOffset.x0 = m_shown.rise - target.rise;
    m_liftOffset = Offset{};
    m_liftOffset.x0 = m_shown.lift - target.lift;
    if (before)
    {
        m_riseOffset.v0 = (m_shown.rise - m_shownBefore.rise) / m_lastDt;
        m_liftOffset.v0 = (m_shown.lift - m_shownBefore.lift) / m_lastDt;
    }
}

ClipPose ClipStates::Blend(const ClipPose& target)
{
    if (m_offsetsDue && m_shown.turns.size() == target.turns.size())
    {
        MeasureOffsets(target);
    }
    m_offsetsDue = false;
    ClipPose out = target;
    if (m_shownSet && m_fade < 1.0f && m_offsets.size() == target.turns.size())
    {
        const float t = m_fade * m_fadeSeconds;
        for (std::size_t j = 0; j < out.turns.size(); ++j)
        {
            const Offset& o = m_offsets[j];
            const float angle = InertialOffset(o.x0, o.v0, m_fadeSeconds, t);
            if (angle == 0.0f)
            {
                continue;
            }
            const float s = std::sin(0.5f * angle);
            const Quat turn{o.axis[0] * s, o.axis[1] * s, o.axis[2] * s, std::cos(0.5f * angle)};
            out.turns[j] = Multiply(turn, target.turns[j]);
        }
        out.rise += InertialOffset(m_riseOffset.x0, m_riseOffset.v0, m_fadeSeconds, t);
        out.lift += InertialOffset(m_liftOffset.x0, m_liftOffset.v0, m_fadeSeconds, t);
    }
    m_shownBefore = m_shown;
    m_shown = out;
    m_shownSet = true;
    return out;
}

float ClipStates::IkWeight() const
{
    const float target = IkOn(m_state) ? 1.0f : 0.0f;
    return m_ikFrom + (target - m_ikFrom) * Ease(m_fade);
}

float ClipStates::Dip(float landWeight) const
{
    // in at the landing's own fade; out over a fade when the landing gives way to the ground, so the last of the
    // weight (under landEnd) does not drop out in one frame
    float share = 0.0f;
    if (m_state == MotionState::Landing)
    {
        share = Ease(m_fade);
    }
    else if (m_state == MotionState::Ground && m_previous == MotionState::Landing)
    {
        share = 1.0f - Ease(m_fade);
    }
    return std::max(0.0f, landWeight) * m_s.landingDip * share + PushDip();
}

float ClipStates::PushDip() const
{
    if (m_pushSeconds < 0.0f || !(m_s.pushSeconds > 0.0f))
    {
        return 0.0f;
    }
    const float s = std::sin(3.14159265f * std::min(1.0f, m_pushSeconds / m_s.pushSeconds));
    return m_s.pushDip * s * s;
}

namespace
{

// The unit axis that turns direction `from` toward `to` (their cross product, as RotationAxis turns x toward y round
// z): false when they are parallel.
bool AxisToward(const float from[3], const float to[3], float axis[3])
{
    axis[0] = from[1] * to[2] - from[2] * to[1];
    axis[1] = from[2] * to[0] - from[0] * to[2];
    axis[2] = from[0] * to[1] - from[1] * to[0];
    const float length = std::sqrt(axis[0] * axis[0] + axis[1] * axis[1] + axis[2] * axis[2]);
    if (length < 1.0e-6f)
    {
        return false;
    }
    for (int k = 0; k < 3; ++k)
    {
        axis[k] /= length;
    }
    return true;
}

// Turns joint `name` by `radians` from the line of its bone at rest (toward joint `childName`) toward `toward`.
void BendBone(const SkinModel& model, const std::vector<Affine>& rest, const char* name, const char* childName,
              const float toward[3], float radians, std::vector<Quat>& turns)
{
    const int joint = FindJoint(model, name);
    const int child = FindJoint(model, childName);
    if (joint < 0 || child < 0 || radians == 0.0f)
    {
        return;
    }
    float bone[3];
    for (int k = 0; k < 3; ++k)
    {
        bone[k] = rest[static_cast<std::size_t>(child)].m[3][k] - rest[static_cast<std::size_t>(joint)].m[3][k];
    }
    float axis[3];
    if (AxisToward(bone, toward, axis))
    {
        // the axis is taken at rest and said in the joint's own axes, which its parent's turn carries along
        turns[static_cast<std::size_t>(joint)] = AffineToQuat(TurnInModelSpace(model, joint, axis, radians));
    }
}

} // namespace

ClipPose BentPose(const SkinModel& model, const Bend& bend)
{
    ClipPose pose;
    pose.turns.assign(model.joints.size(), Quat{});
    const std::vector<Affine> rest = RestGlobals(model);
    const float front[3] = {0.0f, 0.0f, 1.0f};
    const float back[3] = {0.0f, 0.0f, -1.0f};
    for (const char* side : {"left", "right"})
    {
        const std::string s = side;
        BendBone(model, rest, (s + "UpperArm").c_str(), (s + "LowerArm").c_str(), bend.armToward, bend.armTurn,
                 pose.turns);
        BendBone(model, rest, (s + "LowerArm").c_str(), (s + "Hand").c_str(), front, bend.elbow, pose.turns);
        const bool left = s == "left";
        BendBone(model, rest, (s + "UpperLeg").c_str(), (s + "LowerLeg").c_str(), front,
                 left ? bend.hipLeft : bend.hipRight, pose.turns);
        BendBone(model, rest, (s + "LowerLeg").c_str(), (s + "Foot").c_str(), back,
                 left ? bend.kneeLeft : bend.kneeRight, pose.turns);
    }
    return pose;
}

ClipPose AirPose(const ClipGait& gait, const SkinModel& model, float airSeconds, float vy)
{
    const std::size_t joints = model.joints.size();
    // all jump above +1 m/s up, all fall under 2 m/s down: the change comes round the top of the arc
    const float fall = std::clamp((1.0f - vy) / 3.0f, 0.0f, 1.0f);
    ClipPose rising;
    if (gait.Jump() != nullptr)
    {
        rising = SampleClipOnce(*gait.Jump(), airSeconds, joints);
    }
    else
    {
        Bend tuck; // the knees drawn up, the left a little more, the arms a little out for balance
        tuck.armTurn = 0.96f;
        tuck.hipLeft = 0.75f;
        tuck.kneeLeft = 1.25f;
        tuck.hipRight = 0.45f;
        tuck.kneeRight = 0.95f;
        rising = BentPose(model, tuck);
    }
    ClipPose falling;
    if (gait.Fall() != nullptr)
    {
        const SkinClip& clip = *gait.Fall();
        falling = SampleClip(clip, airSeconds * clip.fps / static_cast<float>(clip.frames), joints);
    }
    else
    {
        Bend reach; // the legs let down toward the ground to come, the arms out
        reach.armTurn = 0.85f;
        reach.hipLeft = 0.30f;
        reach.kneeLeft = 0.45f;
        reach.hipRight = 0.15f;
        reach.kneeRight = 0.30f;
        falling = BentPose(model, reach);
    }
    ClipPose pose = BlendPoses(rising, falling, fall);
    pose.rise = 0.0f;
    return pose;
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

ClipPose ClamberPose(const SkinModel& model)
{
    Bend climb;
    climb.armTurn = 1.40f; // nearly the whole way from the T-pose line to up and forward
    climb.armToward[0] = 0.0f;
    climb.armToward[1] = 0.7071f;
    climb.armToward[2] = 0.7071f;
    climb.elbow = 0.30f;
    climb.hipLeft = 1.20f;
    climb.kneeLeft = 1.60f;
    climb.hipRight = 0.30f;
    climb.kneeRight = 0.40f;
    return BentPose(model, climb);
}

void ShallowCrouch(ClipPose& pose, float crouch)
{
    if (pose.rise >= 0.0f)
    {
        return;
    }
    const float keep = crouch < 0.0f ? 0.0f : (crouch > 1.0f ? 1.0f : crouch);
    pose.lift = (1.0f - keep) * -pose.rise;
    pose.rise += pose.lift;
}

} // namespace dl
