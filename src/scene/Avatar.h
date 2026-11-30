// Avatar.h - the traveller as a figure of parts (docs/DESIGN.md 6.7, 6.10): a slim hooded figure in a knee-long cape of
// blue-grey with a lining of dull ochre, a lantern in the right hand and a satchel on the left hip. Draw only: the
// walking body is scene/Player.h.
// Why:      one table of objects (scene/SceneData.h: a cube, a sphere, a cylinder or a ring each, tilted about X and
//           turned about Y) is all that the renderer needs, so the figure is made of 68 of them and has no mesh and
//           no bones. The parts are written in a fixed order (the kAvatar... indices) that the tests and the session
//           read. The skinned mesh of 6.10 replaces it later; the poses and the cape of this file are what that mesh
//           has to match.
// Look:     ink lines and flat colour (docs/DESIGN.md 6.10): the cape is blue-grey outside and ochre inside, so that
//           the figure is a cool silhouette in the warm light of A and a cool figure with a warm edge in B; the face
//           is the shadow of the hood (a dark void with a ring of lining round it, and no eyes); the lining is the
//           dull ochre of 6.10 and not the amber of the lantern, which is the one bright thing on the figure.
// Cape:     five gores (one at the back, two behind the shoulders, two at the sides) of three panels each. A panel is
//           two thin cubes back to back, blue-grey outside and ochre inside, and the last one is ochre a hand longer:
//           the hem. Each panel hangs from the one above it and swings out by an angle: a small one that gives the
//           bell; the wind of the walk, that lays the back of the cape out behind and presses the front against the
//           body; the lift of a fall; the lag of a turn; the poof of a landing.
// Pose:     two-bone legs and arms. Standing, walking and running as before (a stride, a lean, a swing); the air has
//           two poses (rising: one knee up and forward; falling: the legs reach down) that follow the speed of the
//           fall; a landing bends the knees by Player::LandWeight; a pull-up (Player::Mantling) reaches up with both
//           arms and climbs.
// Space:    local x right, y up, z ahead; the lantern is in the right hand. UNITS: metres, radians, seconds.
// Budget:   68 parts and the lantern (12) and its flame (4): about 25 more than the figure before it, and about 85
//           draws of a few hundred triangles each in a pass. TestAvatar in tests/test_town_player.cpp holds the
//           count.
#pragma once

#include "scene/Flame.h"
#include "scene/LanternModel.h"
#include "scene/Player.h"
#include "scene/SceneData.h"

#include <algorithm>
#include <cmath>

namespace dl::town
{

// ---- the parts, in the order that AddTownAvatar writes them
inline constexpr float kAvatarStature = 1.72f; ///< UNITS: metres from the feet to the top of the hood (visual only)
inline constexpr int kAvatarChest = 0;         ///< the chest under the cape (a sphere that leans with the body)
inline constexpr int kAvatarSkirt = 1;         ///< the tunic to the knees (a cylinder)
inline constexpr int kAvatarBelt = 2;
inline constexpr int kAvatarBuckle = 3;
inline constexpr int kAvatarPelerine = 4; ///< the cape over the shoulders (a flat sphere)
inline constexpr int kAvatarCollar = 5;   ///< the lining at the neck
inline constexpr int kAvatarClasp = 6;
inline constexpr int kAvatarCowl = 7;
inline constexpr int kAvatarFace = 8;     ///< the shadow in the hood (a dark sphere)
inline constexpr int kAvatarHood = 9;     ///< the hood (a sphere): its top is the stature
inline constexpr int kAvatarHoodPeak = 10;
inline constexpr int kAvatarHoodRim = 11; ///< the lining round the opening of the hood (a ring)
inline constexpr int kAvatarHoodTail = 12; ///< the tassel on the tip of the hood: it swings
inline constexpr int kAvatarBag = 13;      ///< the satchel on the left hip, its flap, buckle, strap and pouch
inline constexpr int kAvatarBagFlap = 14;
inline constexpr int kAvatarBagBuckle = 15;
inline constexpr int kAvatarStrap = 16;
inline constexpr int kAvatarPouch = 17;
inline constexpr int kAvatarFirstLeg = 18;  ///< the first part of the legs (the left leg, then the right)
inline constexpr int kAvatarLegObjects = 6; ///< the parts of a leg: thigh, knee, shin, boot shaft, boot, toe cap
inline constexpr int kAvatarFirstArm = kAvatarFirstLeg + 2 * kAvatarLegObjects; ///< the left arm, then the right
inline constexpr int kAvatarArmObjects = 4;                                     ///< upper arm, forearm, cuff, hand
inline constexpr int kAvatarFirstGore = kAvatarFirstArm + 2 * kAvatarArmObjects;
// the gores of the cape: the back, two behind the shoulders, two at the sides
inline constexpr int kAvatarGores = 5;
// the panels of a gore, each a blue-grey cube and an ochre one behind it
inline constexpr int kAvatarGorePanels = 3;
// without the lantern
inline constexpr int kAvatarBodyObjects = kAvatarFirstGore + kAvatarGores * kAvatarGorePanels * 2;

/// What the figure needs to know that the walking body does not say: it is smoothed by the caller (the session), so
/// that the cape lags and settles. A figure without one is the figure of the walking body alone.
struct AvatarMotion
{
    float turn = 0.0f;   ///< rad/s: the turn of the figure, + to the right (the cape lags behind it)
    float air = -1.0f;   ///< 0 .. 1: how much of a pose of the air (< 0: from the body: 1 when it is not on the ground)
    float billow = 0.0f; ///< -1 .. 1: the lift of the cape: + while falling (it rises), - while rising (it sinks)
};

/// The lift that a vertical speed gives the cape, before the caller smooths it: a fall of 14 m/s is 1.
inline float AvatarBillowOf(float verticalSpeed)
{
    const float v = -verticalSpeed / 14.0f;
    return v < -0.4f ? -0.4f : (v > 1.0f ? 1.0f : v);
}

/// The smoothed state behind an AvatarMotion: the turn of the figure, how far it is in a pose of the air and how much
/// the cape is lifted. One per figure; call Update once a frame with the yaw that the figure is drawn at.
class AvatarMotionState
{
  public:
    void Reset(float yaw)
    {
        m_motion = {};
        m_motion.air = 0.0f;
        m_lastYaw = std::isfinite(yaw) ? yaw : 0.0f;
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
        const float airTarget = player.Grounded() || player.Mantling() ? 0.0f : 1.0f;
        // into a pose of the air quickly, out of it a little slower
        const float airRate = airTarget > m_motion.air ? 24.0f : 14.0f;
        m_motion.air += (airTarget - m_motion.air) * (1.0f - std::exp(-airRate * dt));
        const float billowTarget = AvatarBillowOf(player.VerticalSpeed());
        // the cape lifts quickly and settles slowly
        const float billowRate = billowTarget > m_motion.billow ? 14.0f : 8.0f;
        m_motion.billow += (billowTarget - m_motion.billow) * (1.0f - std::exp(-billowRate * dt));
    }

    const AvatarMotion& Get() const
    {
        return m_motion;
    }

  private:
    AvatarMotion m_motion{0.0f, 0.0f, 0.0f};
    float m_lastYaw = 0.0f;
};

inline int AddTownAvatar(scene::SceneObject* out, int count, int capacity, const Player& player, float yaw, float phase,
                         float gait, bool carried, const Flame* flame = nullptr, float raise = 0.0f,
                         float seconds = 0.0f, Vec3* lamp = nullptr, const AvatarMotion* motion = nullptr)
{
    const int flameParts = carried && flame != nullptr ? kFlameObjects : 0;
    if (out == nullptr || count < 0 || count > capacity ||
        capacity - count < kAvatarBodyObjects + (carried ? kLanternModelObjects : 0) + flameParts)
    {
        return count;
    }
    using scene::ShapeKind;
    struct Mat
    {
        float r, g, b, shine, power;
    };
    // Cloth is matte, leather a little smoother, brass a controlled highlight (docs/DESIGN.md 6.7).
    constexpr Mat cape{0.33f, 0.41f, 0.54f, 0.04f, 8.0f};     // blue-grey, the outside of the cape
    constexpr Mat hoodMat{0.27f, 0.34f, 0.46f, 0.04f, 8.0f};  // a little darker
    // dull ochre: the lining (docs/DESIGN.md 6.10: never as bright as the flame)
    constexpr Mat lining{0.60f, 0.44f, 0.22f, 0.04f, 10.0f};
    constexpr Mat tunic{0.20f, 0.23f, 0.31f, 0.03f, 8.0f};
    constexpr Mat leather{0.45f, 0.29f, 0.16f, 0.12f, 20.0f};
    constexpr Mat boot{0.19f, 0.13f, 0.10f, 0.14f, 22.0f};
    constexpr Mat brass{0.62f, 0.40f, 0.20f, 0.35f, 40.0f};
    constexpr Mat shadow{0.045f, 0.04f, 0.05f, 0.0f, 1.0f}; // the face in the shadow of the hood: no geometry of a face
    constexpr Mat trousers{0.17f, 0.19f, 0.24f, 0.04f, 10.0f};
    constexpr float halfPi = 1.5707963f;
    constexpr float pi = 3.1415927f;
    const auto clamp01 = [](float v) { return v < 0.0f ? 0.0f : (v > 1.0f ? 1.0f : v); };
    const auto mix = [](float a, float b, float t) { return a + (b - a) * t; };
    const auto smooth = [&](float e0, float e1, float v)
    {
        const float t = clamp01((v - e0) / (e1 - e0));
        return t * t * (3.0f - 2.0f * t);
    };

    const AvatarMotion m = motion != nullptr ? *motion : AvatarMotion{};
    const Vec3 feet = player.Feet();
    const float sy = std::sin(yaw);
    const float cy = std::cos(yaw);
    const bool pulling = player.Mantling();
    const float pull = pulling ? player.MantleProgress() : 0.0f;
    const float mantle = pulling ? 1.0f : 0.0f;
    const float run = std::clamp((gait - 1.0f) / 0.6f, 0.0f, 1.0f);
    const float g = (std::min)(gait, 1.0f);
    const float speed01 = clamp01(gait / 1.6f);
    const float swing = std::sin(phase) * (0.44f + 0.16f * run) * g;
    const float air = (m.air >= 0.0f ? clamp01(m.air) : (player.Grounded() || pulling ? 0.0f : 1.0f)) * (1.0f - mantle);
    const float lift = std::clamp(player.VerticalSpeed() / 12.0f, -1.0f, 1.0f); // + rising, - falling
    const float rising = clamp01(lift);
    const float falling = clamp01(-lift);
    const float crouch = clamp01(player.LandWeight()) * (1.0f - mantle);
    const float billow = motion != nullptr ? m.billow : AvatarBillowOf(player.VerticalSpeed());
    const float easeUp = smooth(0.50f, 1.0f, pull); // the last of the pull-up: he stands up
    const float lean = 0.16f * run + 0.07f * air + 0.10f * crouch + 0.35f * mantle * (1.0f - easeUp);
    const float raised = std::clamp(raise, 0.0f, 1.0f);
    const float lc = std::cos(lean);
    const float ls = std::sin(lean);

    // ---- the legs first: the body stands on whichever foot is lowest
    constexpr float thighLen = 0.36f;
    constexpr float shinLen = 0.36f;
    constexpr float hipRest = 0.82f;
    constexpr float ankleRest = 0.10f;
    struct Leg
    {
        float side, thigh, shin, hipX;
        float kneeY, kneeZ, ankleY, ankleZ; // relative to the hip
    };
    const auto legOf = [&](float side)
    {
        Leg l{};
        l.side = side;
        l.hipX = side * 0.115f;
        // + is a foot behind. On the ground a leg that swings forward bends its knee.
        const float forward = (std::max)(0.0f, -side * std::cos(phase)) * g;
        float thigh = side * swing;
        float shin = thigh + 0.95f * forward;
        // the air: the left leg leads. Rising, the knee comes up and forward; falling, the legs reach down for the
        // floor.
        const bool lead = side < 0.0f;
        const float thighAir =
            lead ? -0.45f - 0.35f * rising + 0.15f * falling : 0.25f + 0.15f * rising - 0.10f * falling;
        const float shinAir =
            thighAir +
            (lead ? 0.45f + 0.75f * rising - 0.25f * falling : 0.45f + 0.35f * rising - 0.30f * falling);
        thigh = mix(thigh, thighAir, air);
        shin = mix(shin, shinAir, air);
        // a landing bends both knees
        const float thighLand = -0.95f * crouch;
        thigh = mix(thigh, thighLand, crouch);
        shin = mix(shin, thighLand + 1.85f * crouch, crouch);
        // a pull-up: the left knee comes up onto the ledge, the right leg hangs and then follows
        const float thighPull = lead ? -1.15f + 0.90f * easeUp : -0.35f + 0.35f * easeUp;
        const float shinPull = thighPull + (lead ? 1.55f - 1.10f * easeUp : 0.90f - 0.70f * easeUp);
        thigh = mix(thigh, thighPull, mantle);
        shin = mix(shin, shinPull, mantle);
        l.thigh = thigh;
        l.shin = shin;
        l.kneeY = -thighLen * std::cos(l.thigh);
        l.kneeZ = -thighLen * std::sin(l.thigh);
        l.ankleY = l.kneeY - shinLen * std::cos(l.shin);
        l.ankleZ = l.kneeZ - shinLen * std::sin(l.shin);
        return l;
    };
    const Leg legs[2] = {legOf(-1.0f), legOf(1.0f)};
    // The lowest ankle is on the floor; the hips come down as the legs spread (a little less than that, so that a
    // stride is a stride and not a squat) and all the way down in a landing. In the air and in a pull-up the feet are
    // not on a floor.
    const float hipsLow = ankleRest - (std::min)(legs[0].ankleY, legs[1].ankleY);
    const float onFloor = (1.0f - air) * (1.0f - mantle);
    const float up = onFloor * (std::min)(0.0f, mix(0.75f, 1.0f, crouch) * (hipsLow - hipRest));

    const auto world = [&](const Vec3& p) -> Vec3
    { return {feet.x + cy * p.x + sy * p.z, feet.y + p.y, feet.z - sy * p.x + cy * p.z}; };
    const auto part =
        [&](ShapeKind shape, const Vec3& p, const Vec3& size, const Mat& mat, float tilt = 0.0f, float yawOffset = 0.0f)
    {
        scene::SceneObject o{};
        const Vec3 w = world(p);
        o.shape = shape;
        o.position[0] = w.x;
        o.position[1] = w.y;
        o.position[2] = w.z;
        o.scale[0] = size.x;
        o.scale[1] = size.y;
        o.scale[2] = size.z;
        o.colorSrgb[0] = mat.r;
        o.colorSrgb[1] = mat.g;
        o.colorSrgb[2] = mat.b;
        o.yaw = yaw + yawOffset;
        o.tilt = tilt;
        o.shineStrength = mat.shine;
        o.shininess = mat.power;
        o.layerMask = scene::kLayerBoth;
        out[count++] = o;
    };
    // The upper body leans about the waist (forward when he runs, forward again in a pull-up).
    constexpr float waistY = 0.98f;
    const auto onTorso = [&](float x, float y, float z) -> Vec3
    {
        const float dy = y - waistY;
        return {x, waistY + up + dy * lc - z * ls, dy * ls + z * lc};
    };
    // A cylinder between two points of the plane of the body (a limb): a is the upper end.
    const auto limb = [&](const Vec3& a, const Vec3& b, float diameter, const Mat& mat)
    {
        const float dy = b.y - a.y;
        const float dz = b.z - a.z;
        part(ShapeKind::Cylinder, {a.x, 0.5f * (a.y + b.y), 0.5f * (a.z + b.z)},
             {diameter, std::hypot(dy, dz), diameter}, mat, std::atan2(-dz, -dy));
    };
    // The centre of a strip of cloth that hangs from `hinge` and swings back by `angle`.
    const auto hung = [](const Vec3& hinge, float length, float angle) -> Vec3
    { return {hinge.x, hinge.y - 0.5f * length * std::cos(angle), hinge.z - 0.5f * length * std::sin(angle)}; };

    // ---- the body under the cape: the tunic, the belt with its buckle and a pouch
    const float breath = 0.004f * std::sin(seconds * 1.7f) * (1.0f - g);
    part(ShapeKind::Sphere, onTorso(0.0f, 1.20f + breath, 0.0f), {0.40f, 0.42f, 0.27f}, tunic, lean);
    part(ShapeKind::Cylinder, {0.0f, 0.72f + up, 0.0f}, {0.38f, 0.52f, 0.30f}, tunic);
    part(ShapeKind::Cylinder, onTorso(0.0f, 0.985f, 0.0f), {0.35f, 0.045f, 0.27f}, leather, lean);
    part(ShapeKind::Cube, onTorso(0.0f, 0.985f, 0.136f), {0.07f, 0.055f, 0.02f}, brass, lean);

    // ---- the shoulders and the head: a cape over the shoulders, a collar of lining and a brass clasp, a cowl at the
    // back of the neck, the shadow of a face in a round hood with a peak and a lining round the opening, and a tassel
    // on the hood
    part(ShapeKind::Sphere, onTorso(0.0f, 1.36f, -0.03f), {0.50f, 0.20f, 0.40f}, cape, lean);
    part(ShapeKind::Cylinder, onTorso(0.0f, 1.43f, 0.0f), {0.24f, 0.075f, 0.225f}, lining, lean);
    part(ShapeKind::Sphere, onTorso(0.0f, 1.395f, 0.125f), {0.055f, 0.055f, 0.055f}, brass, lean);
    part(ShapeKind::Sphere, onTorso(0.0f, 1.42f, -0.12f), {0.30f, 0.20f, 0.20f}, hoodMat, lean);
    part(ShapeKind::Sphere, onTorso(0.0f, 1.535f, 0.09f), {0.19f, 0.20f, 0.19f}, shadow, lean * 0.4f);
    part(ShapeKind::Sphere, onTorso(0.0f, kAvatarStature - 0.17f, -0.02f), {0.35f, 0.34f, 0.38f}, hoodMat, lean * 0.4f);
    // the peak of the hood: a cone of cloth that points back and a little down and lifts at a run; a tassel of lining
    // hangs from its tip and swings (it is the last of the parts of the head, after the eyes)
    const float peak = -2.25f + 0.40f * run + 0.30f * billow + lean * 0.4f;
    part(ShapeKind::Sphere, onTorso(0.0f, 1.57f, -0.235f), {0.14f, 0.28f, 0.14f}, hoodMat, peak);
    // (a ring stands in the plane of the face when it is tilted a quarter turn about X)
    part(ShapeKind::Torus, onTorso(0.0f, 1.535f, 0.115f), {0.15f, 0.085f, 0.15f}, lining, halfPi + lean * 0.4f);
    {
        const float tipY = 1.57f + 0.14f * std::cos(peak);
        const float tipZ = -0.235f + 0.14f * std::sin(peak);
        const float tassel =
            0.20f + 0.80f * run + 0.50f * billow + 0.10f * std::sin(seconds * 3.4f + 1.1f) * (0.4f + speed01);
        const Vec3 hinge = onTorso(0.0f, tipY, tipZ);
        part(ShapeKind::Sphere, hung(hinge, 0.13f, tassel), {0.065f, 0.13f, 0.065f}, lining, tassel);
    }

    // ---- the satchel on the left hip, on a strap over the left shoulder; it swings with the stride and the jump
    {
        const float sway = 0.10f * std::sin(phase + 0.6f) * g + 0.14f * run + 0.25f * billow;
        const Vec3 hinge = onTorso(-0.30f, 0.95f, 0.10f);
        part(ShapeKind::Cube, hung(hinge, 0.22f, sway), {0.15f, 0.22f, 0.10f}, leather, sway);
        part(ShapeKind::Cube, hung(hinge, 0.06f, sway * 0.8f), {0.16f, 0.07f, 0.11f}, leather, sway * 0.8f);
        Vec3 clasp = hung(hinge, 0.075f, sway);
        clasp.z += 0.055f;
        part(ShapeKind::Cube, clasp, {0.03f, 0.04f, 0.012f}, brass, sway);
        part(ShapeKind::Cube, onTorso(-0.255f, 1.16f, 0.105f), {0.04f, 0.46f, 0.02f}, leather, lean);
        part(ShapeKind::Cube, onTorso(0.17f, 0.96f, 0.16f), {0.07f, 0.085f, 0.05f}, leather, lean);
    }

    // ---- the legs: a thigh, a knee, a shin, the shaft of a boot, the boot and its cap
    for (const Leg& l : legs)
    {
        const Vec3 hip{l.hipX, hipRest + up, 0.0f};
        const Vec3 knee{l.hipX, hip.y + l.kneeY, l.kneeZ};
        const Vec3 ankle{l.hipX, hip.y + l.ankleY, l.ankleZ};
        limb(hip, knee, 0.135f, trousers);
        part(ShapeKind::Sphere, knee, {0.125f, 0.125f, 0.125f}, trousers);
        limb(knee, ankle, 0.11f, trousers);
        const float up2 = 0.075f; // the shaft stands on the shin
        part(ShapeKind::Cylinder, {ankle.x, ankle.y + up2 * std::cos(l.shin), ankle.z + up2 * std::sin(l.shin)},
             {0.145f, 0.20f, 0.145f}, boot, l.shin);
        const float toe = 0.4f * l.shin; // a foot behind lifts its heel, a foot ahead its toe
        part(ShapeKind::Cube, {ankle.x, ankle.y - 0.045f, ankle.z + 0.03f}, {0.145f, 0.10f, 0.20f}, boot, toe);
        part(ShapeKind::Sphere, {ankle.x, ankle.y - 0.05f, ankle.z + 0.15f}, {0.145f, 0.095f, 0.13f}, boot, toe);
    }

    // ---- the arms: an upper arm, a forearm, a cuff and a hand; the right hand holds the lantern
    Vec3 hand{};
    for (int i = -1; i <= 1; i += 2)
    {
        const float side = static_cast<float>(i);
        const bool holds = i == 1 && carried;
        const float swingAngle = -0.8f * side * swing;
        // in the air the arms go up and forward, higher while he rises, and out while he falls
        const float armAir =
            side < 0.0f ? -0.55f - 0.90f * rising - 0.60f * falling : -0.40f - 0.50f * rising - 0.30f * falling;
        float shoulderAngle = mix(swingAngle - 0.0f, armAir, air);
        float flex = mix(0.20f + 0.45f * run, 0.25f + 0.35f * rising, air);
        // a landing: the arms come forward a little for the balance
        shoulderAngle = mix(shoulderAngle, -0.55f, 0.6f * crouch);
        if (holds)
        {
            const float lanternAngle = mix(-0.42f - 0.20f * swing, -0.55f - 0.45f * rising, air);
            shoulderAngle = lanternAngle;
            flex = 1.0f;
            shoulderAngle += (-1.75f - shoulderAngle) * raised;
            flex += (0.85f - flex) * raised;
        }
        // a pull-up: the left hand reaches up for the ledge, the right one (with the lantern) forward
        const float reachAngle = side < 0.0f ? -2.75f + 1.45f * easeUp : -2.05f + 1.30f * easeUp;
        const float reachFlex = (side < 0.0f ? 0.10f : 0.60f) + 0.35f * easeUp;
        shoulderAngle = mix(shoulderAngle, reachAngle, mantle);
        flex = mix(flex, reachFlex, mantle);
        const float x = side * 0.285f;
        const Vec3 shoulder = onTorso(x, 1.34f, 0.0f);
        const float lowerAngle = shoulderAngle - flex;
        const Vec3 elbow{x, shoulder.y - 0.27f * std::cos(shoulderAngle), shoulder.z - 0.27f * std::sin(shoulderAngle)};
        const Vec3 wrist{x, elbow.y - 0.25f * std::cos(lowerAngle), elbow.z - 0.25f * std::sin(lowerAngle)};
        const Vec3 along{0.0f, -std::cos(lowerAngle), -std::sin(lowerAngle)};
        limb(shoulder, elbow, 0.105f, tunic);
        limb(elbow, wrist, 0.095f, tunic);
        part(ShapeKind::Cylinder, {x, wrist.y - 0.03f * along.y, wrist.z - 0.03f * along.z}, {0.115f, 0.06f, 0.115f},
             leather, lowerAngle);
        const Vec3 palm{x, wrist.y + 0.045f * along.y, wrist.z + 0.045f * along.z};
        part(ShapeKind::Sphere, palm, {0.095f, 0.095f, 0.095f}, leather);
        if (holds)
        {
            hand = palm;
        }
    }

    // ---- the cape: five gores of three panels. A gore hangs from the shoulders at its place on an ellipse; each panel
    // hangs from the one above it and swings out by its own angle, so the cape is a bell at rest and a banner behind
    // him at a run.
    {
        // 180, 140, 100
        const float azimuth[kAvatarGores] = {pi, pi * 0.7778f, -pi * 0.7778f, pi * 0.5556f, -pi * 0.5556f};
        const float widthTop[kAvatarGores] = {0.25f, 0.22f, 0.22f, 0.16f, 0.16f};
        // the hem is uneven: longest at the back
        const float hemLength[kAvatarGores] = {1.0f, 0.94f, 0.94f, 0.82f, 0.82f};
        // the bell of the cape at rest: out by this much each
        const float bell[kAvatarGorePanels] = {0.05f, 0.08f, 0.11f};
        const float windGain[kAvatarGorePanels] = {0.14f, 0.24f, 0.32f}; // the wind of the walk
        const float widen[kAvatarGorePanels] = {1.0f, 1.25f, 1.5f};
        constexpr float panelLength = 0.31f;
        // each panel is drawn a little longer than it hangs, so that no gap shows at a joint
        constexpr float overlap = 0.035f;
        constexpr float panelThick = 0.011f;
        const float sweep = 0.10f * speed01 + 0.85f * speed01 * speed01; // the cape streams behind him as he speeds up
        for (int gi = 0; gi < kAvatarGores; ++gi)
        {
            const float az0 = azimuth[gi];
            // the hinge stays where it is, but the wind turns the direction in which a gore swings toward the back: at
            // a run all five lay themselves out behind him in a row, not out to the sides like wings
            const float toBack = std::clamp(2.4f * sweep, 0.0f, 0.95f);
            const float az = az0 + ((az0 >= 0.0f ? pi : -pi) - az0) * toBack;
            const float ux = std::sin(az);
            const float uz = std::cos(az);
            const float wind = sweep * (-uz);
            Vec3 hinge = onTorso(std::sin(az0) * 0.245f, 1.37f, std::cos(az0) * 0.20f);
            float cumulative = 0.0f;
            for (int k = 0; k < kAvatarGorePanels; ++k)
            {
                const float gf = static_cast<float>(gi);
                const float kf = static_cast<float>(k);
                const float flutter = (0.03f + 0.05f * speed01) * std::sin(seconds * 5.7f + 1.9f * gf + 0.8f * kf);
                const float stride = 0.04f * std::sin(2.0f * phase + static_cast<float>(k)) * g;
                const float turned = -0.06f * m.turn * ux * (0.6f + 0.4f * static_cast<float>(k));
                const float poof = (0.10f + 0.12f * kf) * crouch + 0.30f * billow * (0.6f + 0.4f * kf);
                const float increment =
                    bell[k] + windGain[k] * wind + flutter + stride + turned + poof + 0.05f * mantle;
                cumulative = std::clamp(cumulative + increment, -0.10f, 1.45f);
                const float c = std::cos(cumulative);
                const float s = std::sin(cumulative);
                const float len = k == kAvatarGorePanels - 1 ? panelLength * hemLength[gi] : panelLength;
                const Vec3 centre{hinge.x + ux * 0.5f * len * s, hinge.y - 0.5f * len * c,
                                  hinge.z + uz * 0.5f * len * s};
                const Vec3 outward{c * ux, s, c * uz}; // the normal of the panel on its outer face
                const float w = widthTop[gi] * widen[k];
                const float yawOffset = std::atan2(-ux, -uz);
                part(ShapeKind::Cube,
                     {centre.x + outward.x * panelThick, centre.y + outward.y * panelThick,
                      centre.z + outward.z * panelThick},
                     {w, len + overlap, 2.0f * panelThick}, cape, cumulative, yawOffset);
                // the lining, behind it; the last panel's lining hangs a hand longer: the ochre hem
                const float extra = k == kAvatarGorePanels - 1 ? 0.045f : 0.0f;
                const Vec3 down{ux * s, -c, uz * s};
                part(ShapeKind::Cube,
                     {centre.x - outward.x * panelThick + down.x * 0.5f * extra,
                      centre.y - outward.y * panelThick + down.y * 0.5f * extra,
                      centre.z - outward.z * panelThick + down.z * 0.5f * extra},
                     {w * 0.97f, len + overlap + extra, 2.0f * panelThick}, lining, cumulative, yawOffset);
                hinge = {hinge.x + ux * len * s, hinge.y - len * c, hinge.z + uz * len * s};
            }
        }
    }

    // ---- the lantern, on the right hand; it swings a little as a lantern on a ring does
    if (carried)
    {
        const float swingBack = 0.28f * std::cos(phase) * g * (1.0f - raised) + 0.10f * run +
                                0.03f * std::sin(seconds * 1.7f) + 0.30f * billow * (1.0f - raised);
        const Vec3 hook = world({hand.x + 0.04f, hand.y - 0.02f, hand.z}); // the ring hangs a little outside the hand
        Vec3 flameBase{};
        Vec3 glass{};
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
