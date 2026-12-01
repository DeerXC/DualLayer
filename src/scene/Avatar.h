// Avatar.h - the traveller (docs/DESIGN.md 6.7, 6.10): a slim hooded figure in a knee-long cloak of blue-grey lined
// with dull ochre, with a lantern in the right hand and a satchel at the left hip. Draw only: the walking body is
// scene/Player.h.
// Why:      one mesh of about 6,000 triangles in eight batches (one for each material), made on the CPU every frame
//           from a pose and given to the renderer (render/Models.h, SetFigure). The cloak and the hood are sheets of
//           cloth with an outer face, a lining and a rim; the limbs are capsules; the pieces are the tools of
//           scene/Figure.h. The lantern is still an object of its own (scene/LanternModel.h).
// Pose:     nothing is drawn from a clip: every frame is worked out. The legs are two-bone chains that are put on a
//           path of the ankle (IK): in a gait the foot stays on the ground at the speed of the body in the stance, and
//           swings in a curve in the flight; in a landing the hips come down and the knees bend because the feet stay
//           on the floor; in the air the feet are drawn up (rising) or reach down (falling). The arms swing against the
//           legs; the right arm holds the lantern; the body leans into a run and turns against the hips. The cloak
//           hangs from the shoulders and is moved by the wind of the run, the lift of a fall, the lag of a turn and the
//           poof of a landing. A jump begins with a push-off (straight legs, toes down: `launch`) that is drawn up
//           into the tuck, and the legs reach for the floor before it comes (`landSoon`); the body leans into a
//           start and back into a stop (`accel`) and into a turn at speed.
// Gait:     a cycle is one step of each leg. In a cycle of the phase p (0 .. 1) the right foot is on the ground for the
//           first part `stance` of it and in the air for the rest; the left leg is half a cycle behind. The length of a
//           cycle and the share of the stance come from the speed (Stride, Stance): the foot moves back under the body
//           at the speed of the body, so that it does not slide.
// Look:     ink lines and flat colour (docs/DESIGN.md 6.10): the cloak is blue-grey outside and ochre inside, so that
//           the figure is a cool silhouette in the warm light of A and a cool figure with a warm edge in B; the face is
//           the shadow of the hood and has no features; the lantern is the one bright thing on it.
// Space:    local x right, y up, z ahead; the lantern is in the right hand. UNITS: metres, radians, seconds.
#pragma once

#include "scene/Figure.h"
#include "scene/Flame.h"
#include "scene/LanternModel.h"
#include "scene/Player.h"
#include "scene/SceneData.h"

#include <algorithm>
#include <array>
#include <cmath>

namespace dl::town
{

inline constexpr float kAvatarStature = 1.72f; ///< UNITS: metres from the feet to the top of the hood (visual only)
inline constexpr int kFigureSlots = scene::kFigureShapes; ///< the batches of the figure, one for each material
// vertices that a batch may have (the renderer's buffers)
inline constexpr int kFigureVertexCap = scene::kFigureVertexCap;
inline constexpr int kFigureIndexCap = scene::kFigureIndexCap;   ///< indices that a batch may have

/// The materials of the figure, in the order of the batches.
enum class Slot
{
    Cloak = 0, ///< the outside of the cloak: blue-grey
    Lining,    ///< the inside of the cloak and of the hood, and the rims: dull ochre
    Hood,      ///< the outside of the hood: a little darker than the cloak
    Tunic,     ///< the jerkin, the sleeves, the trousers: dark blue
    Leather,   ///< belt, satchel, strap, gloves
    Boot,      ///< boots: dark brown
    Shadow,    ///< the face under the hood: nearly black
    Brass,     ///< buckles and the clasp
    Count
};

/// The batches of one figure.
struct TravellerMesh
{
    std::array<figure::Batch, kFigureSlots> batch;

    void Clear()
    {
        for (figure::Batch& b : batch)
        {
            b.Clear();
        }
    }
    std::size_t Triangles() const
    {
        std::size_t n = 0;
        for (const figure::Batch& b : batch)
        {
            n += b.Triangles();
        }
        return n;
    }
};

/// What the figure needs to know that the walking body does not say: it is smoothed by the caller (the session), so
/// that the cape lags and settles. A figure without one is the figure of the walking body alone.
struct AvatarMotion
{
    float turn = 0.0f;   ///< rad/s: the turn of the figure, + to the right (the cloak lags behind it)
    float air = -1.0f;   ///< 0 .. 1: how much of a pose of the air (< 0: from the body: 1 when it is not on the ground)
    float billow = 0.0f; ///< -1 .. 1: the lift of the cloak: + while falling (it rises), - while rising (it sinks)
    float accel = 0.0f;  ///< -1 .. 1: the acceleration on the ground (+ at a start, - at a stop), smoothed
};

/// The lift that a vertical speed gives the cloak, before the caller smooths it: a fall of 10.5 m/s is 1 (the landing
/// of a jump of 1.5 m is at about 10 m/s).
inline float AvatarBillowOf(float verticalSpeed)
{
    const float v = -verticalSpeed / 10.5f;
    return v < -0.4f ? -0.4f : (v > 1.0f ? 1.0f : v);
}

// ---- the gait: how a leg moves for a speed (m/s)
// -------------------------------------------------------------------------

inline constexpr float kWalkRef = 4.4f;   ///< UNITS: m/s: the walking speed of the body (the gait is drawn for it)
inline constexpr float kSprintRef = 6.7f;  ///< UNITS: m/s: the sprint of the body
inline constexpr float kThigh = 0.42f; ///< UNITS: metres, hip to knee
inline constexpr float kShin = 0.42f;  ///< UNITS: metres, knee to ankle
inline constexpr float kAnkle = 0.085f; ///< UNITS: metres, the height of the ankle over the sole
inline constexpr float kStandHip = 0.90f; ///< UNITS: metres, the height of the hip joint when he stands

inline float Smooth(float e0, float e1, float v)
{
    const float t = std::clamp((v - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

/// A value that goes through the points (xs[k], ys[k]) and eases between them (xs rising).
inline float Prof(const float* xs, const float* ys, int n, float s)
{
    if (s <= xs[0])
    {
        return ys[0];
    }
    for (int k = 0; k + 1 < n; ++k)
    {
        if (s <= xs[k + 1])
        {
            return ys[k] + (ys[k + 1] - ys[k]) * Smooth(xs[k], xs[k + 1], s);
        }
    }
    return ys[n - 1];
}

/// UNITS: metres: how far a foot travels, from the body, while it is on the ground (it lands ahead and leaves behind):
/// the body goes that far in the stance of one foot.
inline float GaitSweep(float v)
{
    static const float xs[6] = {0.0f, 1.0f, 2.0f, 3.0f, kWalkRef, kSprintRef};
    static const float ys[6] = {0.45f, 0.62f, 0.78f, 0.88f, 0.85f, 0.90f};
    return Prof(xs, ys, 6, v);
}

/// The share of a cycle in which a foot is on the ground: more than a half when he walks (two feet down at times), less
/// when he runs (both feet up at times).
inline float GaitStance(float v)
{
    static const float xs[6] = {0.0f, 1.0f, 2.0f, 3.0f, kWalkRef, kSprintRef};
    static const float ys[6] = {0.65f, 0.62f, 0.58f, 0.46f, 0.28f, 0.22f};
    return Prof(xs, ys, 6, v);
}

/// UNITS: metres a cycle (a step of each foot) covers at the speed `v`: the sweep of a foot is its share of the cycle.
/// About a metre at a stroll, 2.8 m at 4.4 m/s (the walking speed of the body: a jog of 3.1 steps a second) and 4.1 m
/// at a sprint of 6.7 m/s (3.3 steps a second).
inline float GaitStride(float v)
{
    return GaitSweep(v) / GaitStance(v);
}

/// The phase after the body has moved `moved` metres at about `speed` m/s. The phase is in cycles, 0 .. 1.
inline float AdvanceGait(float phase, float moved, float speed)
{
    if (!(moved > 0.0f) || !std::isfinite(moved))
    {
        return phase;
    }
    const float next = phase + moved / GaitStride(speed < 0.3f ? 0.3f : speed);
    return next - std::floor(next);
}

/// One leg for the phase p of this leg (0 .. 1): where its ankle is, from the hip (z ahead, y up), and how its foot is
/// turned (toes up: +).
struct LegPath
{
    float z = 0.0f;
    float y = 0.0f; ///< UNITS: metres over the floor (not from the hip)
    float pitch = 0.0f;
};

inline LegPath GaitLegPath(float p, float v)
{
    const float sweep = GaitSweep(v);
    const float stance = GaitStance(v);
    const float zFront = 0.36f * sweep; // it lands ahead of the hip and leaves behind it (more behind: the push)
    const float zBack = 0.64f * sweep;
    const float lift = std::min(0.20f, 0.02f + 0.035f * v);       // how high the swinging foot is carried
    const float heel = std::min(0.15f, 0.05f + 0.022f * v);       // how high the heel is when the foot leaves
    const float footLength = 0.19f;
    LegPath path;
    p = p - std::floor(p);
    if (p < stance)
    {
        const float u = p / stance;
        path.z = zFront - (zFront + zBack) * u;
        const float h = heel * Smooth(0.55f, 1.0f, u);
        path.y = kAnkle + h;
        const float down = -std::asin(std::min(1.0f, h / footLength));
        path.pitch = down + 0.30f * (1.0f - Smooth(0.0f, 0.14f, u)); // heel first, then flat, then the toe
    }
    else
    {
        const float x = (p - stance) / (1.0f - stance);
        const float e = 0.5f - 0.5f * std::cos(3.1415927f * x);
        path.z = -zBack + (zBack + zFront) * e;
        path.y = kAnkle + heel * (1.0f - x) * (1.0f - x) + lift * std::pow(std::sin(3.1415927f * x), 0.9f);
        const float start = -std::asin(std::min(1.0f, heel / footLength));
        path.pitch = start * (1.0f - Smooth(0.0f, 0.45f, x)) + 0.30f * Smooth(0.72f, 1.0f, x);
    }
    return path;
}

/// The two bones of a leg that put the ankle `z` ahead of the hip and `depth` under it: the angle of the thigh from
/// straight down (forward: +) and the bend of the knee (>= 0), and whether the ankle could be reached (else it is as
/// near as the leg goes).
struct LegAngles
{
    float thigh = 0.0f;
    float knee = 0.0f;
    bool reached = true;
};

inline LegAngles SolveLeg(float z, float depth)
{
    const float reach = kThigh + kShin;
    float d = std::sqrt(z * z + depth * depth);
    LegAngles out;
    if (d > reach - 0.002f)
    {
        d = reach - 0.002f;
        out.reached = false;
    }
    if (d < 0.12f)
    {
        d = 0.12f;
    }
    const float cosHip = std::clamp((kThigh * kThigh + d * d - kShin * kShin) / (2.0f * kThigh * d), -1.0f, 1.0f);
    const float cosKnee = std::clamp((kThigh * kThigh + kShin * kShin - d * d) / (2.0f * kThigh * kShin), -1.0f, 1.0f);
    out.thigh = std::atan2(z, depth) + std::acos(cosHip);
    out.knee = 3.1415927f - std::acos(cosKnee);
    return out;
}

/// Everything a frame of the figure needs.
struct TravellerInput
{
    float yaw = 0.0f;          ///< radians: the way he faces
    float phase = 0.0f;        ///< 0 .. 1: the gait (the right foot lands at 0)
    float speed = 0.0f;        ///< UNITS: m/s: the speed on the ground
    bool grounded = true;
    float air = 0.0f;          ///< 0 .. 1: how much of a pose of the air (smoothed)
    float verticalSpeed = 0.0f;
    float landWeight = 0.0f;   ///< 0 .. 1 (Player::LandWeight)
    float turn = 0.0f;         ///< rad/s: the turn of the figure (smoothed)
    float billow = 0.0f;       ///< -1 .. 1: the lift of the cloak (smoothed)
    float launch = 0.0f;       ///< 1 .. 0: the push-off of a jump (Player::Launch)
    float landSoon = 0.0f;     ///< 0 .. 1: the ground is about to come (Player::LandingSoon)
    float accel = 0.0f;        ///< -1 .. 1: the acceleration on the ground (+ at a start, - at a stop), smoothed
    float raise = 0.0f;        ///< 0 .. 1: how high the lantern is held
    bool carried = true;       ///< the lantern is in the hand
    float seconds = 0.0f;      ///< the clock of the little movements (breath, flutter)
};

/// What the figure tells about itself besides its triangles.
struct TravellerFacts
{
    Vec3 hand{};     ///< the right hand in the world: the ring of the lantern hangs from it
    Vec3 leftFoot{}; ///< the ankles in the world
    Vec3 rightFoot{};
    float hipHeight = 0.0f; ///< UNITS: metres over the floor
};

namespace avatar_detail
{

struct Colour
{
    float r, g, b, shine, power;
};

/// The material of each batch (docs/DESIGN.md 6.7, 6.10): cloth is matte, leather a little smoother, brass a highlight.
inline Colour SlotColour(int slot)
{
    static const Colour table[kFigureSlots] = {
        {0.31f, 0.39f, 0.53f, 0.03f, 8.0f},  // the cloak
        {0.66f, 0.45f, 0.21f, 0.04f, 10.0f}, // the lining
        {0.27f, 0.34f, 0.47f, 0.03f, 8.0f},  // the hood
        {0.17f, 0.20f, 0.29f, 0.03f, 8.0f},  // the tunic
        {0.40f, 0.26f, 0.15f, 0.10f, 18.0f}, // leather
        {0.15f, 0.11f, 0.09f, 0.12f, 20.0f}, // boots
        {0.035f, 0.035f, 0.045f, 0.0f, 1.0f},// the face in the shadow
        {0.66f, 0.45f, 0.20f, 0.35f, 40.0f}, // brass
    };
    return table[std::clamp(slot, 0, kFigureSlots - 1)];
}

} // namespace avatar_detail

/// The triangles of the figure for one frame. The mesh is made in the local space of the figure and then put in the
/// world: turned by `yaw` and moved to `feet`.
inline void BuildTraveller(const TravellerInput& in, const Vec3& feet, TravellerMesh& mesh,
                           TravellerFacts* facts = nullptr)
{
    using namespace figure;
    mesh.Clear();
    Batch& cloakOuter = mesh.batch[static_cast<int>(Slot::Cloak)];
    Batch& lining = mesh.batch[static_cast<int>(Slot::Lining)];
    Batch& hoodOuter = mesh.batch[static_cast<int>(Slot::Hood)];
    Batch& tunic = mesh.batch[static_cast<int>(Slot::Tunic)];
    Batch& leather = mesh.batch[static_cast<int>(Slot::Leather)];
    Batch& boot = mesh.batch[static_cast<int>(Slot::Boot)];
    Batch& shadow = mesh.batch[static_cast<int>(Slot::Shadow)];
    Batch& brass = mesh.batch[static_cast<int>(Slot::Brass)];

    const float pi = 3.1415927f;
    const float v = std::max(0.0f, in.speed);
    const float gaitW = Smooth(0.25f, 1.6f, v) * (in.grounded ? 1.0f : 0.0f); // how much of a gait
    const float run01 = Smooth(2.0f, kWalkRef, v);
    const float speed01 = std::clamp(v / kSprintRef, 0.0f, 1.0f);
    const float air = std::clamp(in.air, 0.0f, 1.0f);
    const float crouch = std::clamp(in.landWeight, 0.0f, 1.0f) * (1.0f - air);
    const float rising = std::clamp(in.verticalSpeed / 9.0f, 0.0f, 1.0f);
    const float falling = std::clamp(-in.verticalSpeed / 10.0f, 0.0f, 1.0f);
    const float push = std::clamp(in.launch, 0.0f, 1.0f) * air;       // the push-off of a jump
    const float soon = std::clamp(in.landSoon, 0.0f, 1.0f) * air;     // the floor is about to come
    const float stance = GaitStance(v);

    // ---- the hips: the height of the pelvis (lower in a run, lower again in a landing), and a swing of the shoulders
    // against them
    const float pRight = in.phase;
    const float pLeft = in.phase + 0.5f;
    const float bob = (0.016f * (1.0f - run01) - 0.036f * run01) * std::cos(4.0f * pi * (in.phase - 0.5f * stance));
    float hipDesired = kStandHip + gaitW * bob;
    hipDesired -= 0.30f * crouch + 0.05f * soon;
    const float hipX = 0.092f;

    // ---- the legs: an ankle target for each leg, mixed from standing, the gait, the air and the landing; then the two
    // bones
    struct LegOut
    {
        Vec3 hip, knee, ankle;
        float pitch;
    };
    LegOut leg[2];
    float tzs[2] = {0.0f, 0.0f};
    float tys[2] = {kAnkle, kAnkle};
    float pitches[2] = {0.0f, 0.0f};
    for (int side = 0; side < 2; ++side) // 0: left, 1: right
    {
        const LegPath path = GaitLegPath(side == 1 ? pRight : pLeft, std::max(v, 0.3f));
        // standing: the foot under the hip, a little out
        float tz = 0.0f;
        float ty = kAnkle;
        float pitch = 0.0f;
        tz = path.z * gaitW;
        ty = kAnkle + (path.y - kAnkle) * gaitW;
        pitch = path.pitch * gaitW;
        // a landing: the feet stay, the hips come down (the knees bend by themselves); the feet are a little apart
        tz += (side == 0 ? 0.10f : -0.04f) * crouch;
        // the air: the left leg leads. Rising: the knee comes up and forward; falling: the legs reach down for the
        // floor
        const bool lead = side == 0;
        const float airZ = lead ? 0.30f + 0.10f * rising - 0.12f * falling : -0.16f + 0.08f * rising + 0.04f * falling;
        const float airY = lead ? kAnkle + 0.36f + 0.16f * rising - 0.34f * falling
                                : kAnkle + 0.22f + 0.14f * rising - 0.26f * falling;
        // the push-off: the legs are straight under the hip with the toes down and are drawn up in 0.14 s; the reach:
        // the feet go down and ahead, heel first, before the floor is there
        const float airZl =
            airZ * (1.0f - 0.9f * push) + (lead ? 0.05f : -0.10f) * 0.9f * push + (lead ? 0.10f : 0.04f) * soon;
        const float airYl = airY - (airY - (kAnkle + 0.05f)) * 0.85f * push - 0.10f * soon;
        const float airPitch =
            ((lead ? -0.35f : -0.55f) * (1.0f - falling)) * (1.0f - push) - 0.75f * push + 0.30f * soon;
        tz += (airZl - tz) * air;
        ty += (airYl - ty) * air;
        pitch += (airPitch - pitch) * air;
        tzs[side] = tz;
        tys[side] = ty;
        pitches[side] = pitch;
    }
    // the hips are as high as he wants them, and no higher than the legs reach the feet that stand: a foot far ahead of
    // or behind the hip pulls the hip down (the bob of a stride, with no hand-made curve)
    float hipY = hipDesired;
    for (int side = 0; side < 2; ++side)
    {
        const float r = kThigh + kShin - 0.022f;
        hipY = std::min(hipY, tys[side] + std::sqrt(std::max(0.0f, r * r - tzs[side] * tzs[side])));
    }
    for (int side = 0; side < 2; ++side)
    {
        const float sx = side == 0 ? -1.0f : 1.0f;
        LegOut& l = leg[side];
        l.hip = {sx * hipX, hipY, 0.0f};
        const LegAngles a = SolveLeg(tzs[side], hipY - tys[side]);
        l.knee = {l.hip.x, l.hip.y - kThigh * std::cos(a.thigh), l.hip.z + kThigh * std::sin(a.thigh)};
        const float shin = a.thigh - a.knee; // the shin turns back from the thigh
        l.ankle = {l.hip.x, l.knee.y - kShin * std::cos(shin), l.knee.z + kShin * std::sin(shin)};
        l.pitch = pitches[side];
    }

    // ---- the body: a lean into the run, a turn of the shoulders against the hips, a breath
    // a start leans the body forward and a stop back (the acceleration, on the ground); a turn at speed leans it into
    // the turn
    const float accelLean = 0.10f * std::clamp(in.accel, -1.0f, 1.0f) * (1.0f - air);
    const float lean =
        0.025f + 0.10f * run01 + 0.10f * Smooth(kWalkRef, kSprintRef, v) + 0.08f * air + 0.16f * crouch + accelLean;
    const float roll = std::clamp(in.turn * v * 0.011f, -0.13f, 0.13f) * gaitW;
    const float twist = gaitW * (0.10f + 0.12f * run01) * std::sin(2.0f * pi * in.phase);
    const float breath = 0.004f * std::sin(in.seconds * 1.8f) * (1.0f - gaitW);
    const Vec3 pivot{0.0f, 0.98f, 0.0f};
    const float lift = hipY - kStandHip;
    const auto torso = [&](const Vec3& p, float turnWeight) -> Vec3
    {
        Vec3 q = Sub(p, pivot);
        q = TurnX(q, lean * std::clamp((p.y - 0.55f) / 0.45f, 0.0f, 1.0f));
        q = TurnZ(q, roll * std::clamp((p.y - 0.55f) / 0.45f, 0.0f, 1.0f));
        q = TurnY(q, twist * turnWeight * std::clamp((p.y - 0.95f) / 0.45f, 0.0f, 1.0f));
        return {pivot.x + q.x, pivot.y + q.y + lift + breath * (p.y - 0.9f), pivot.z + q.z};
    };

    // the legs, as capsules: trousers, and boots
    for (int side = 0; side < 2; ++side)
    {
        const LegOut& l = leg[side];
        Capsule(tunic, l.hip, l.knee, 0.074f, 0.062f, 10, 3);
        Capsule(tunic, l.knee, l.ankle, 0.061f, 0.050f, 10, 3);
        // the boot: a shaft up the shin and a foot that is turned by the pitch about the ankle
        const Vec3 shaftTop = Add(l.ankle, Mul(Normalize(Sub(l.knee, l.ankle)), 0.19f));
        Capsule(boot, Add(l.ankle, Mul(Normalize(Sub(l.knee, l.ankle)), 0.01f)), shaftTop, 0.053f, 0.058f, 10, 3);
        const Vec3 footDir = TurnX(Vec3{0.0f, 0.0f, 1.0f}, -l.pitch); // toes forward (pitch: toes up)
        const Vec3 footUp = TurnX(Vec3{0.0f, 1.0f, 0.0f}, -l.pitch);
        const Vec3 footMid = Add(Add(l.ankle, Mul(footDir, 0.075f)), Mul(footUp, -0.045f));
        Ellipsoid(boot, footMid, footDir, {1.0f, 0.0f, 0.0f}, 0.108f, 0.054f, 0.046f, 10, 6);
    }

    // the jacket and the belt (under the cloak: seen through the opening of it)
    {
        const Vec3 c0 = torso({0.0f, 1.17f, -0.005f}, 1.0f);
        Ellipsoid(tunic, c0, TurnX(Vec3{0.0f, 1.0f, 0.0f}, lean), {1.0f, 0.0f, 0.0f}, 0.285f, 0.165f, 0.108f, 14, 8);
        const Vec3 b0 = torso({0.0f, 0.975f, 0.0f}, 1.0f);
        // a flat ring of leather: a short cylinder (a capsule that is nearly a disc)
        const Vec3 beltAxis = TurnX(Vec3{0.0f, 1.0f, 0.0f}, lean * 0.7f);
        Ellipsoid(leather, b0, beltAxis, {1.0f, 0.0f, 0.0f}, 0.026f, 0.178f, 0.126f, 18, 4);
        const Vec3 bk = torso({0.0f, 0.975f, 0.127f}, 1.0f);
        Ellipsoid(brass, bk, {0.0f, 0.0f, 1.0f}, {1.0f, 0.0f, 0.0f}, 0.010f, 0.030f, 0.026f, 8, 3);
    }

    // ---- the arms: shoulders under the cloak, the left arm free and swinging, the right arm holding the lantern
    Vec3 handR{};
    Vec3 handL{};
    {
        const float armA = 0.16f + 0.34f * run01 + 0.12f * Smooth(kWalkRef, kSprintRef, v);
        const LegPath rightLeg = GaitLegPath(pRight, std::max(v, 0.3f));
        const LegPath leftLeg = GaitLegPath(pLeft, std::max(v, 0.3f));
        const float sweepNorm = 1.0f / std::max(0.2f, GaitSweep(std::max(v, 0.3f)));
        // the left arm goes with the right leg
        const float swingL = std::clamp(rightLeg.z * sweepNorm * 1.6f, -1.0f, 1.0f);
        for (int side = 0; side < 2; ++side)
        {
            const float sx = side == 0 ? -1.0f : 1.0f;
            const bool holds = side == 1 && in.carried;
            float sa = 0.0f; // the angle of the upper arm from straight down, forward: +
            float ef = 0.0f; // the bend of the elbow
            if (side == 0)
            {
                sa = (0.08f + armA * swingL) * gaitW + 0.05f * (1.0f - gaitW);
                ef = 0.30f + 0.55f * run01 + 0.25f * Smooth(kWalkRef, kSprintRef, v);
            }
            else
            {
                const float swingR = std::clamp(leftLeg.z * sweepNorm * 1.6f, -1.0f, 1.0f);
                sa = holds ? 0.16f + 0.10f * swingR * gaitW : (0.08f + armA * swingR) * gaitW;
                ef = holds ? 1.20f + 0.18f * run01 : 0.30f + 0.55f * run01;
                if (holds)
                {
                    sa += (1.70f - sa) * in.raise;
                    ef += (0.45f - ef) * in.raise;
                }
            }
            // in the air the arms go up and out; in a landing they come forward for the balance
            const float saAir =
                side == 0 ? 0.80f + 0.80f * rising - 0.20f * falling : (holds ? 0.45f + 0.20f * rising : 0.55f);
            sa += (saAir - sa) * air * (holds ? 0.5f : 1.0f);
            sa += (0.55f - sa) * 0.5f * crouch;
            const Vec3 shoulder = torso({sx * 0.185f, 1.355f, 0.0f}, 1.0f);
            const Vec3 d1 = TurnX(Vec3{0.0f, -1.0f, 0.0f}, -sa);
            const Vec3 d2 = TurnX(Vec3{0.0f, -1.0f, 0.0f}, -(sa + ef));
            // the arm hangs a little out from the body, and the lean of the body carries it
            const Vec3 out1{sx * (0.022f + 0.10f * air * (holds ? 0.3f : 1.0f)), 0.0f, 0.0f};
            const Vec3 elbow = Add(Add(shoulder, Mul(d1, 0.285f)), out1);
            const float spread = 0.11f * air * (holds ? 0.3f : (0.5f + 0.5f * falling));
            const Vec3 wrist = Add(Add(elbow, Mul(d2, 0.255f)), Vec3{sx * spread, 0.0f, 0.0f});
            Capsule(tunic, shoulder, elbow, 0.052f, 0.043f, 9, 3);
            Capsule(tunic, elbow, wrist, 0.043f, 0.036f, 9, 3);
            const Vec3 palm = Add(wrist, Mul(d2, 0.055f));
            Ellipsoid(leather, palm, d2, {1.0f, 0.0f, 0.0f}, 0.052f, 0.034f, 0.028f, 9, 5);
            Capsule(leather, Sub(wrist, Mul(d2, 0.02f)), Add(wrist, Mul(d2, 0.03f)), 0.046f, 0.046f, 9, 2); // the cuff
            (holds ? handR : handL) = palm;
        }
    }

    // ---- the head: the shadow of a face, in a hood
    const Vec3 head = torso({0.0f, 1.560f, 0.005f}, 0.35f);
    {
        const Vec3 faceAt = Add(head, Vec3{0.0f, -0.014f, 0.040f});
        Ellipsoid(shadow, faceAt, {0.0f, 0.0f, 1.0f}, {1.0f, 0.0f, 0.0f}, 0.100f, 0.090f, 0.105f, 14, 8);
        Grid g;
        const int rows = 16;
        const int cols = 28;
        g.Resize(rows, cols);
        const float rx = 0.130f;
        const float ry = 0.152f;
        const float rz = 0.150f;
        const float thetaMax = 2.55f;
        const float thetaC = 1.50f;
        const float thetaH = 0.56f;
        const float lambdaMax = 0.66f;
        const float flutter = std::sin(in.seconds * 5.0f + 1.0f) * (0.004f + 0.012f * speed01);
        for (int r = 0; r < rows; ++r)
        {
            const float theta = thetaMax * static_cast<float>(r) / static_cast<float>(rows - 1);
            const float dv = (theta - thetaC) / thetaH;
            const float l0 = std::fabs(dv) < 1.0f ? lambdaMax * std::sqrt(1.0f - dv * dv) : 0.0f;
            for (int c = 0; c < cols; ++c)
            {
                const float u = static_cast<float>(c) / static_cast<float>(cols - 1);
                const float lambda = l0 + u * (2.0f * pi - 2.0f * l0);
                const float st = std::sin(theta);
                // below the face the hood becomes a cowl that spreads over the shoulders
                const float cowl = 1.0f + 0.75f * Smooth(1.75f, 2.55f, theta);
                const float brow = 0.040f * std::max(0.0f, std::cos(lambda)) *
                                   std::exp(-((theta - 0.90f) / 0.30f) * ((theta - 0.90f) / 0.30f));
                Vec3 p{rx * cowl * st * std::sin(lambda), ry * std::cos(theta),
                       (rz * cowl * st + brow) * std::cos(lambda)};
                // the peak: the cloth at the back of the crown is drawn out into a point that droops, and lifts a
                // little in a run
                const float back = std::exp(-((theta - 0.55f) / 0.40f) * ((theta - 0.55f) / 0.40f)) *
                                   std::exp(-((lambda - pi) / 0.60f) * ((lambda - pi) / 0.60f));
                p = Add(p, Mul(Vec3{0.0f, -0.55f + 0.55f * (run01 + 0.4f * in.billow), -1.0f}, 0.150f * back));
                p.z -= flutter * back;
                g.p[g.At(r, c)] = Add(head, p);
                Vec3 nn{p.x / (rx * rx), p.y / (ry * ry), p.z / (rz * rz)};
                g.n[g.At(r, c)] = Normalize(nn);
            }
        }
        // the hood goes on the head that the torso turns: the points are already in the world of the torso (head)
        AddSheet(hoodOuter, lining, lining, g, 0.020f, true, true, false, false);
    }

    // the clasp at the throat
    {
        const Vec3 clasp = torso({0.0f, 1.395f, 0.128f}, 1.0f);
        Ellipsoid(brass, clasp, {0.0f, 0.0f, 1.0f}, {1.0f, 0.0f, 0.0f}, 0.012f, 0.026f, 0.026f, 8, 3);
    }

    // ---- the cloak: a sheet from the shoulders to the knees, open at the front below the throat
    {
        Grid g;
        const int rows = 17;
        const int cols = 31;
        g.Resize(rows, cols);
        static const float sx[7] = {0.0f, 0.06f, 0.14f, 0.30f, 0.60f, 0.82f, 1.0f};
        static const float rxs[7] = {0.165f, 0.245f, 0.282f, 0.300f, 0.340f, 0.375f, 0.405f};
        static const float rzs[7] = {0.125f, 0.165f, 0.195f, 0.220f, 0.270f, 0.305f, 0.335f};
        static const float gaps[7] = {0.16f, 0.30f, 0.70f, 1.05f, 1.10f, 1.04f, 0.97f};
        const float wind = 0.03f + 0.42f * speed01 * speed01 + 0.09f * run01;
        const float flutterAmp = 0.010f + 0.030f * speed01;
        for (int r = 0; r < rows; ++r)
        {
            const float s = static_cast<float>(r) / static_cast<float>(rows - 1);
            const float gap = Prof(sx, gaps, 7, s) + (0.9f * wind + 0.10f * run01) * Smooth(0.15f, 0.7f, s);
            for (int c = 0; c < cols; ++c)
            {
                const float u = static_cast<float>(c) / static_cast<float>(cols - 1);
                // from the front, round the right side, the back, the left
                const float alpha = gap + u * (2.0f * pi - 2.0f * gap);
                const float sa = std::sin(alpha);
                const float ca = std::cos(alpha);
                const float back = std::pow(std::max(0.0f, -ca), 1.2f);
                const float front = std::max(0.0f, ca);
                const float hem = 0.50f + 0.065f * (ca + 1.0f) * 0.5f + 0.022f * std::sin(3.0f * alpha + 0.7f);
                float y = 1.445f - s * (1.445f - hem);
                // the folds: pleats that run down the cloth, deeper toward the hem (they are what the ink lines are
                // drawn on)
                const float fold =
                    1.0f + 0.075f * std::pow(s, 0.9f) * std::sin(7.0f * alpha + 0.9f * std::sin(2.5f * s));
                float rxv = Prof(sx, rxs, 7, s) * fold;
                float rzv = Prof(sx, rzs, 7, s) * fold;
                // the fall and the landing: out and up; the rise: in
                const float outward = 1.0f + 0.50f * in.billow * std::pow(s, 1.3f) + 0.34f * crouch * std::pow(s, 1.2f);
                rxv *= outward;
                rzv *= outward;
                y += 0.22f * in.billow * std::pow(s, 1.3f) - 0.05f * crouch * s;
                Vec3 p{rxv * sa, y, rzv * ca - 0.015f};
                // the wind of the run: the back goes out behind him and the hem lifts, the front edges are blown back
                p.z -= wind * std::pow(s, 1.6f) * back * 1.0f;
                p.y += 0.30f * wind * s * s * back;
                p.z -= wind * 0.55f * s * s * front;
                // the little waves that run down the cloth
                const float wave =
                    std::sin(in.seconds * 6.0f + 4.2f * s - 2.3f * alpha) * flutterAmp * s * (0.35f + back);
                p.x += wave * sa;
                p.z += wave * ca;
                // the lag of a turn: the lower cloth stays behind the way he turns
                p = TurnY(p, -in.turn * 0.055f * std::pow(s, 1.3f));
                // the top of the cloak goes with the body (the lean and the twist), the hem hangs
                const Vec3 carried = torso(p, 1.0f);
                g.p[g.At(r, c)] = Lerp(carried, Vec3{p.x, p.y + lift * 0.4f, p.z}, Smooth(0.08f, 0.85f, s));
            }
        }
        GridNormals(g, {0.0f, 0.0f, 0.0f});
        AddSheet(cloakOuter, lining, lining, g, 0.018f, true, true, false, true);
    }

    // ---- the satchel at the left hip on a strap over the shoulder: in front of the jacket, seen through the opening
    {
        const Vec3 sh = torso({0.115f, 1.375f, 0.112f}, 1.0f);
        const Vec3 ch = torso({0.020f, 1.185f, 0.122f}, 1.0f);
        const Vec3 hp = torso({-0.130f, 0.990f, 0.118f}, 1.0f);
        Capsule(leather, sh, ch, 0.0125f, 0.0125f, 6, 2);
        Capsule(leather, ch, hp, 0.0125f, 0.0125f, 6, 2);
        const float sway = 0.10f * std::sin(2.0f * pi * in.phase + 0.6f) * gaitW + 0.15f * run01 + 0.25f * in.billow;
        const Vec3 hinge = torso({-0.185f, 0.975f, 0.085f}, 1.0f);
        const Vec3 down = TurnX(Vec3{0.0f, -1.0f, 0.0f}, -sway);
        Ellipsoid(leather, Add(hinge, Mul(down, 0.085f)), down, {1.0f, 0.0f, 0.0f}, 0.092f, 0.072f, 0.048f, 10, 6);
        Ellipsoid(leather, Add(hinge, Mul(down, 0.028f)), down, {1.0f, 0.0f, 0.0f}, 0.040f, 0.078f, 0.054f, 10, 4);
        const Vec3 buckleAt = Add(Add(hinge, Mul(down, 0.050f)), Vec3{0.0f, 0.0f, 0.052f});
        Ellipsoid(brass, buckleAt, {0.0f, 0.0f, 1.0f}, {1.0f, 0.0f, 0.0f}, 0.008f, 0.016f, 0.020f, 6, 3);
    }

    // ---- into the world: turned by the yaw and moved to the feet
    const float sy = std::sin(in.yaw);
    const float cy = std::cos(in.yaw);
    const auto put = [&](const Vec3& p) -> Vec3
    { return {feet.x + cy * p.x + sy * p.z, feet.y + p.y, feet.z - sy * p.x + cy * p.z}; };
    for (figure::Batch& b : mesh.batch)
    {
        for (figure::Vertex& vx : b.v)
        {
            const Vec3 w = put({vx.p[0], vx.p[1], vx.p[2]});
            vx.p[0] = w.x;
            vx.p[1] = w.y;
            vx.p[2] = w.z;
            const float nx = cy * vx.n[0] + sy * vx.n[2];
            const float nz = -sy * vx.n[0] + cy * vx.n[2];
            vx.n[0] = nx;
            vx.n[2] = nz;
        }
    }
    if (facts != nullptr)
    {
        facts->hand = put(handR);
        facts->leftFoot = put(leg[0].ankle);
        facts->rightFoot = put(leg[1].ankle);
        facts->hipHeight = hipY;
    }
    (void)handL;
}

/// The smoothed state behind an AvatarMotion: the turn of the figure, how far it is in a pose of the air and how much
/// the cloak is lifted. One per figure; call Update once a frame with the yaw that the figure is drawn at.
class AvatarMotionState
{
  public:
    void Reset(float yaw)
    {
        m_motion = {};
        m_motion.air = 0.0f;
        m_lastYaw = std::isfinite(yaw) ? yaw : 0.0f;
        m_haveSpeed = false;
    }

    void Update(const Player& player, float yaw, float dt)
    {
        if (!(dt > 0.0f) || !std::isfinite(dt) || !std::isfinite(yaw))
        {
            return;
        }
        constexpr float twoPi = 6.2831853f;
        const float step = std::remainder(yaw - m_lastYaw, twoPi);
        m_lastYaw = yaw;
        const float rate = step / dt;
        m_motion.turn += (std::clamp(rate, -8.0f, 8.0f) - m_motion.turn) * (1.0f - std::exp(-10.0f * dt));
        // the acceleration on the ground, as the part of the acceleration of the controller: + at a start, - at a stop
        const float speed = player.WalkSpeedNow();
        if (!m_haveSpeed)
        {
            m_lastSpeed = speed;
            m_haveSpeed = true;
        }
        const float accelTarget =
            player.Grounded() ? std::clamp((speed - m_lastSpeed) / dt / kAccelRef, -1.0f, 1.0f) : 0.0f;
        m_lastSpeed = speed;
        m_motion.accel += (accelTarget - m_motion.accel) * (1.0f - std::exp(-12.0f * dt));
        const float airTarget = player.Grounded() ? 0.0f : 1.0f;
        // into a pose of the air quickly, out of it slower
        const float airRate = airTarget > m_motion.air ? 24.0f : 14.0f;
        m_motion.air += (airTarget - m_motion.air) * (1.0f - std::exp(-airRate * dt));
        const float billowTarget = AvatarBillowOf(player.VerticalSpeed());
        // the cloak lifts quickly, settles slowly
        const float billowRate = billowTarget > m_motion.billow ? 14.0f : 8.0f;
        m_motion.billow += (billowTarget - m_motion.billow) * (1.0f - std::exp(-billowRate * dt));
    }

    const AvatarMotion& Get() const
    {
        return m_motion;
    }

  private:
    static constexpr float kAccelRef = 36.0f; // UNITS: m/s^2: the acceleration of the ground that is "1"
    AvatarMotion m_motion{0.0f, 0.0f, 0.0f, 0.0f};
    float m_lastYaw = 0.0f;
    float m_lastSpeed = 0.0f;
    bool m_haveSpeed = false;
};

/// Adds the figure to the table of objects: a batch of the mesh for each material that has triangles (the shapes
/// Figure0 ..
/// Figure7 of scene/SceneData.h, drawn with the mesh that the owner gave to the renderer), the lantern in the hand and
/// its flame. `mesh` is filled (the owner gives it to the renderer: Models::SetFigure). Returns the new count; the
/// count as it was when the table has no room.
inline int AddTownAvatar(scene::SceneObject* out, int count, int capacity, const Player& player, float yaw, float phase,
                         float speed, bool carried, const Flame* flame, float raise, float seconds, Vec3* lamp,
                         const AvatarMotion* motion, TravellerMesh* mesh)
{
    const int flameParts = carried && flame != nullptr ? kFlameObjects : 0;
    if (out == nullptr || mesh == nullptr || count < 0 || count > capacity ||
        capacity - count < kFigureSlots + (carried ? kLanternModelObjects : 0) + flameParts)
    {
        return count;
    }
    const AvatarMotion m = motion != nullptr ? *motion : AvatarMotion{};
    TravellerInput in;
    in.yaw = yaw;
    in.phase = phase;
    in.speed = speed;
    in.grounded = player.Grounded();
    in.air = m.air >= 0.0f ? std::clamp(m.air, 0.0f, 1.0f) : (player.Grounded() ? 0.0f : 1.0f);
    in.verticalSpeed = player.VerticalSpeed();
    in.landWeight = player.LandWeight();
    in.turn = m.turn;
    in.billow = motion != nullptr ? m.billow : AvatarBillowOf(player.VerticalSpeed());
    in.launch = player.Launch();
    in.landSoon = player.LandingSoon();
    in.accel = m.accel;
    in.raise = std::clamp(raise, 0.0f, 1.0f);
    in.carried = carried;
    in.seconds = seconds;
    TravellerFacts facts;
    BuildTraveller(in, player.Feet(), *mesh, &facts);
    for (int slot = 0; slot < kFigureSlots; ++slot)
    {
        if (mesh->batch[static_cast<std::size_t>(slot)].Triangles() == 0)
        {
            continue;
        }
        const avatar_detail::Colour c = avatar_detail::SlotColour(slot);
        scene::SceneObject o{};
        o.shape = static_cast<scene::ShapeKind>(static_cast<int>(scene::ShapeKind::Figure0) + slot);
        o.scale[0] = o.scale[1] = o.scale[2] = 1.0f;
        o.colorSrgb[0] = c.r;
        o.colorSrgb[1] = c.g;
        o.colorSrgb[2] = c.b;
        o.shineStrength = c.shine;
        o.shininess = c.power;
        o.layerMask = scene::kLayerBoth;
        // not "the city": the figure keeps its colours and takes no tint or moss of the stone of the layer
        o.glow = 0.002f;
        out[count++] = o;
    }
    if (carried)
    {
        const float pace = std::clamp(speed / kWalkRef, 0.0f, 1.2f);
        const float swingBack = 0.30f * std::cos(6.2831853f * phase) * pace * (1.0f - in.raise) +
                                0.10f * std::clamp(speed / kSprintRef, 0.0f, 1.0f) + 0.03f * std::sin(seconds * 1.7f) +
                                0.30f * in.billow * (1.0f - in.raise);
        Vec3 flameBase{};
        Vec3 glass{};
        const Vec3 hook{facts.hand.x, facts.hand.y - 0.03f, facts.hand.z};
        count = AddLanternModel(out, count, capacity, hook, yaw, swingBack, seconds, &flameBase, &glass);
        if (lamp != nullptr)
        {
            *lamp = glass;
        }
        if (flame != nullptr)
        {
            count = AddFlame(out, count, capacity, flameBase, *flame, seconds);
        }
    }
    return count;
}

} // namespace dl::town
