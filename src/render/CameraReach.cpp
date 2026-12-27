// CameraReach.cpp - the hand that takes the camera from her back (CameraReach.h).
#include "render/CameraReach.h"

#include "render/LimbSolve.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kDegree = 3.14159265f / 180.0f;
constexpr float kRound = 150.0f * kDegree; ///< UNITS: radians from her back to her front; at kSeen it is at her side
constexpr float kOut = 0.07f;              ///< UNITS: metres it stands further off the body at her side
constexpr float kUp = 0.16f;               ///< UNITS: metres it would rise on that way
constexpr float kTwist = 14.0f * kDegree;  ///< UNITS: radians the chest turns the right shoulder back for the reach
constexpr float kPull = 0.48f;              ///< the share at which the camera leaves her back: held for a moment first, so the grip is seen
constexpr float kPalm = 0.07f;              ///< UNITS: metres from the wrist to the middle of the palm
constexpr float kWrist = 70.0f * kDegree;  ///< UNITS: radians the wrist bends at most to hold on: past it the hand turns with the arm
constexpr float kTurned = 170.0f * kDegree; ///< .. and past 100 degrees it lets go of that turn: near half a turn there is no short way
constexpr float kBow = 0.05f;              ///< UNITS: metres the hand swings out round the hip on its way back

/// The grip in the camera's own axes (x to its upper ring, y up, z out of the lens): the wrist, by the lower end.
constexpr float kGrip[3] = {-0.085f, 0.010f, 0.030f};

float Ease(float t)
{
    t = std::clamp(t, 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

float Mix(float a, float b, float t)
{
    return a + (b - a) * t;
}

/// UNITS: radians: how far the turns of `a` and `b` are apart.
float AngleBetween(const Affine& a, const Affine& b)
{
    float trace = 0.0f;
    for (int r = 0; r < 3; ++r)
    {
        trace += a.m[r][0] * b.m[r][0] + a.m[r][1] * b.m[r][1] + a.m[r][2] * b.m[r][2];
    }
    return std::acos(std::clamp((trace - 1.0f) * 0.5f, -1.0f, 1.0f));
}

/// The turn of `a` led by the share `t` to the turn of `b`, the short way: the axis and the angle of the turn between.
Affine TurnBetween(const Affine& a, const Affine& b, float t)
{
    Affine from = a;
    from.m[3][0] = from.m[3][1] = from.m[3][2] = 0.0f;
    Affine to = b;
    to.m[3][0] = to.m[3][1] = to.m[3][2] = 0.0f;
    const Affine d = Compose(Inverse(from), to);
    const float angle = std::acos(std::clamp((d.m[0][0] + d.m[1][1] + d.m[2][2] - 1.0f) * 0.5f, -1.0f, 1.0f));
    float axis[3] = {d.m[1][2] - d.m[2][1], d.m[2][0] - d.m[0][2], d.m[0][1] - d.m[1][0]};
    const float size = std::sqrt(axis[0] * axis[0] + axis[1] * axis[1] + axis[2] * axis[2]);
    if (size < 1.0e-5f)
    {
        return t < 0.5f ? from : to; // the same turn, or half a turn apart: no axis of its own
    }
    for (float& v : axis)
    {
        v /= size;
    }
    return Compose(from, RotationAxis(axis, angle * t));
}

void SetPlaced(const SkinModel& model, const std::vector<Affine>& globals, std::vector<Affine>& turns, int joint,
               const Affine& placed)
{
    const std::size_t j = static_cast<std::size_t>(joint);
    const int parent = model.joints[j].parent;
    const Affine local = parent < 0 ? placed : Compose(placed, Inverse(globals[static_cast<std::size_t>(parent)]));
    turns[j] = Compose(local, Inverse(model.joints[j].localBind));
}

/// The hand `joint` with the turn of `turn`, where it is.
void SetHand(const SkinModel& model, std::vector<Affine>& globals, std::vector<Affine>& turns, int joint, Affine turn)
{
    for (int k = 0; k < 3; ++k)
    {
        turn.m[3][k] = globals[static_cast<std::size_t>(joint)].m[3][k];
    }
    SetPlaced(model, globals, turns, joint, turn);
    globals = PoseGlobals(model, turns);
}

/// `joint` turned round the upright through its own place.
void TurnUpright(const SkinModel& model, std::vector<Affine>& globals, std::vector<Affine>& turns, int joint, float radians)
{
    const float up[3] = {0.0f, 1.0f, 0.0f};
    const Affine& now = globals[static_cast<std::size_t>(joint)];
    Affine placed = Compose(now, RotationAxis(up, radians));
    for (int k = 0; k < 3; ++k)
    {
        placed.m[3][k] = now.m[3][k];
    }
    SetPlaced(model, globals, turns, joint, placed);
    globals = PoseGlobals(model, turns);
}

} // namespace

bool CameraReach::Set(const SkinModel& model)
{
    m_right = {FindJoint(model, "rightUpperArm"), FindJoint(model, "rightLowerArm"), FindJoint(model, "rightHand")};
    m_camera = FindJoint(model, "camera");
    if (m_right.hand >= 0)
    {
        m_handRest = RestGlobals(model)[static_cast<std::size_t>(m_right.hand)];
        m_handRest.m[3][0] = m_handRest.m[3][1] = m_handRest.m[3][2] = 0.0f;
    }
    m_chest = FindJoint(model, "chest");
    m_neck = FindJoint(model, "neck");
    const bool all = m_right.upper >= 0 && m_right.lower >= 0 &&
                     m_right.hand >= 0 && m_chest >= 0 && m_neck >= 0;
    if (!all)
    {
        m_camera = -1;
    }
    return m_camera >= 0;
}

bool CameraReach::Apply(const SkinModel& model, std::vector<Affine>& turns, float share) const
{
    if (m_camera < 0 || !(share > 0.0f))
    {
        return false;
    }
    share = std::min(share, kSeen);
    const float take = Ease(share / kHold);
    const float bring = Ease((share - kPull) / (1.0f - kPull));
    std::vector<Affine> globals = PoseGlobals(model, turns);
    const auto placed = [&globals](int j) -> const Affine& { return globals[static_cast<std::size_t>(j)]; };
    // the right shoulder back for the reach, then forward with the camera; the head keeps its way
    const float twist = kTwist * take * (1.0f - 1.5f * bring);
    TurnUpright(model, globals, turns, m_chest, twist);
    TurnUpright(model, globals, turns, m_neck, -twist);

    // the camera round the upright through the chest, from the back over her right side (+x)
    const float up[3] = {0.0f, 1.0f, 0.0f};
    const float middle[3] = {placed(m_chest).m[3][0], 0.0f, placed(m_chest).m[3][2]};
    const Affine hung = placed(m_camera);
    Affine away = hung;
    for (int k = 0; k < 3; ++k)
    {
        away.m[3][k] -= middle[k];
    }
    away = Compose(away, RotationAxis(up, -kRound * bring * std::sqrt(bring)));
    const float flat = std::max(std::hypot(away.m[3][0], away.m[3][2]), 1.0e-4f);
    const float further = 1.0f + kOut * std::sin(3.14159265f * std::min(bring * 1.2f, 1.0f)) / flat + 0.08f * bring / flat;
    away.m[3][0] = away.m[3][0] * further + middle[0];
    away.m[3][1] += kUp * bring;
    away.m[3][2] = away.m[3][2] * further + middle[2];
    if (bring > 0.0f)
    {
        SetPlaced(model, globals, turns, m_camera, away);
        globals = PoseGlobals(model, turns);
    }

    // the right hand: its palm on the camera's face, the fingers over its lower end, the thumb under it. At rest the arm
    // lies along +x, the palm down and the thumb ahead, so the rows below are where x, y and z of the hand go.
    Affine grip;
    const float fingers[3] = {0.766f, -0.643f, 0.0f};
    const float palm[3] = {0.0f, 0.0f, -1.0f};
    const float thumb[3] = {-0.643f, -0.766f, 0.0f};
    for (int k = 0; k < 3; ++k)
    {
        grip.m[0][k] = fingers[k];
        grip.m[1][k] = -palm[k];
        grip.m[2][k] = thumb[k];
        grip.m[3][k] = kGrip[k];
    }
    grip = Compose(Compose(m_handRest, grip), away);
    const Affine free = placed(m_right.hand);
    float to[3];
    for (int k = 0; k < 3; ++k)
    {
        to[k] = Mix(free.m[3][k], grip.m[3][k], take);
    }
    const float bow = kBow * std::sin(3.14159265f * take);
    to[0] += bow;
    to[2] -= 0.4f * bow;
    // The elbow: where the clip has it, then out to her side and back for the reach, more to her side with the
    // camera in hand.
    // Never along the arm: there it has no side to be on, and it went over from one to the other in a frame.
    const Affine forearm = placed(m_right.lower);
    const float leave = 1.0f - Ease(share / (0.6f * kHold));
    const float draw = Ease((share - 0.7f * kHold) / (0.45f * kHold));
    float elbow[3];
    for (int k = 0; k < 3; ++k)
    {
        constexpr float kReach[3] = {0.8f, -0.2f, -0.6f};
        constexpr float kDraw[3] = {1.0f, -0.4f, -0.4f};
        const float clip = 10.0f * (forearm.m[3][k] - 0.5f * (placed(m_right.upper).m[3][k] + free.m[3][k]));
        elbow[k] = Mix(Mix(kReach[k], kDraw[k], draw), clip, leave);
    }
    const auto solve = [&](const float wrist[3]) {
        SetLimb(model, globals, turns, m_right.upper, m_right.lower, m_right.hand, wrist, elbow, elbow, free);
        const Affine carried = Compose(Compose(free, Inverse(forearm)), placed(m_right.lower)); // as the forearm turned it
        const float bent = AngleBetween(carried, grip);
        SetHand(model, globals, turns, m_right.hand,
                TurnBetween(carried, grip, take * std::min(1.0f, kWrist / std::max(bent, kWrist)) * Ease((kTurned - bent) / kWrist)));
    };
    solve(to);
    // the palm is what has to be on the camera: where the wrist does not bend all the way, the arm gives the rest
    const float inHand[3] = {m_handRest.m[0][0] * kPalm, m_handRest.m[1][0] * kPalm, m_handRest.m[2][0] * kPalm};
    float wanted[3];
    float is[3];
    TransformPoint(grip, inHand, wanted);
    TransformPoint(placed(m_right.hand), inHand, is);
    for (int k = 0; k < 3; ++k)
    {
        to[k] += (wanted[k] - is[k] - (grip.m[3][k] - to[k])) * take;
    }
    solve(to);
    return true;
}

} // namespace dl
