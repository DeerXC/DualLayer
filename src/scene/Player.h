// Player.h - a walking body for the camera: it walks, sprints, falls, lands and stands on the solid of the town.
// Plain maths, no Windows, no Direct3D: tested without a window (tests/test_player.cpp).
// Body:      three balls of the collision radius, one above the other: at the feet, at the eye (the camera) and one
//            halfway, so that the body cannot slip between thin parts. The camera is the eye; the feet are the point on
//            the ground.
// Solid:     SetTown gives the body the solid of the town in its four prop states (scene/Moments.h). The state is a parameter of
//            every Update, so a body standing on something that is not in the new state falls at once. Without a town nothing
//            is solid.
// Feel:      numbers of docs/DESIGN.md 3.7. There is no jump and no climb: what is higher than a step is a wall, and an
//            edge is walked off. On the ground a body at rest answers at once: `startShare` of the wished speed comes at
//            `groundAccel` (0.07 s), the rest at `driveAccel` (full speed after 0.35 s), as long as the first step takes to
//            push the weight off. Turned back out of a run, the body stands `turnHoldSeconds` between the brake and
//            the way back: the feet stay down and the figure turns over them. A
//            brake (the keys let go or pointing back) takes `stopSeconds` from any speed: its deceleration is the speed
//            it began with over that time, kept until the end, so the distance left is always v^2 / (2 a) and the
//            figure can play its stop clip at the frame that has as far to go (BrakeLeft, render/ClipStates.h). A jog
//            stops in 0.53 m.
//            In the air the body keeps the speed it left the edge with (momentum), up to `airSpeedMax` (a sprint gives
//            some of its speed back at the edge, a walk gives none); the keys only bend it, at `airAccel`. Keys let go
//            in the air do not stop the body: the air only drags a little. A landing keeps about four fifths of the
//            speed. A fall of more than 2.6 m costs a short recovery (slow walk, no sprint); every landing leaves a
//            `LandWeight` that the figure and the camera show. The body also tells the figure when the ground is about
//            to come (`LandingSoon`), so that the pose can lead the contact and not follow it.
// Method:    per small step: the speed on the ground moves toward the wish of the keys; gravity; move; push the
//            three balls out of the solid. A body that stood is pushed straight up by ground (so it does not creep
//            down a slope it stands on); anything else, and a body in the air, is pushed along the normal of what was
//            hit. The part of the speed that goes into the push is removed and the rest stays, so a floor ends a fall
//            and a slope that is too steep turns the fall into a slide. The walk is taken away only by pushes that are
//            not ground (AddWallPush): a ramp keeps the walk, a wall takes the part into it, also when the floor pushes
//            in the same step. Then a probe a few centimetres below the feet tells whether the body stands on
//            something (the surface must face up: a slope limit of about 53 degrees).
// Tiles:     a pitched tiled roof (TriMesh::Add `slides`) is a slope too steep to stand on, whatever its pitch: the body
//            on it is in the air, gravity takes it down the fall line, and the keys push it across or down, never up. The
//            slide and the walk together stay within airSpeedMax, so a body leaves the eave no faster than it runs off
//            any other edge (tests/reach.h). In a trough between a roof and a wall it neither stands nor falls: the
//            keys take it along the trough, or the game brings it back (app/TownSession.cpp ReturnFromFall).
// Snap:      a body that stood in the last step is kept on the ground when the ground drops away by at
//            most kSnapDown in one step (walking down a ramp or off a low step), so that it does not fly off in small
//            hops: that was the shaking of the camera on the way down. The reach of the snap is the larger of
//            kSnapDown and the step height, so that a stair is walked down as it is walked up.
// Step:      the step up of a character controller (as the step offset of the engines): a body that stood and walks
//            into a step (a riser, a kerb, the lip where a stair meets a street: a level floor at most `stepHeight`
//            over its feet, with the ground under the front of its foot still at its own level) goes up onto it in the
//            same step, one step at a time. The whole body must fit there (a beam or a low ceiling
//            refuses it), and the move must get further than the plain move did; the speed of the walk is kept. A ramp
//            is not a step (the ground in front of the foot rises with it), so a wall beside a ramp never lifts the
//            body. Anything higher than the step is a wall.
// Shown:     the solid body goes up a step in one step of the simulation, as in the engines; what is shown (Feet,
//            Eye: the figure and the camera) follows it smoothly (the step smoothing of the view in Source): a step up
//            or a snap down leaves the shown body where it was, and the difference dies away with a time constant of
//            kShownSeconds. A stair of risers then looks like a ramp. Ball, the collision and SolidFeet are the solid
//            body.
// Time:      Update takes the real frame time, limited to 0.1 s, and cuts it into steps that move the body by less than
//            the radius, so that nothing is passed through.
// Falling:   a body that falls below kFallBelow goes back to the spawn point (JustRespawned tells it).
// Space:     left-handed, +Y up. With the forward direction f on the ground, right = (f.z, 0, -f.x).
// UNITS:     metres, seconds, metres per second.
// Note:      std::max stands in brackets here: windows.h may define max as a macro (docs/CONVENTIONS.md).
// Files:     the step up and the hold on its lip are defined in scene/PlayerStep.h, included at the end of this header
//            (header-only: the tests build it with g++ alone).
#pragma once

#include "scene/Camera.h" // Vec3
#include "scene/Moments.h"

#include <algorithm>
#include <cmath>

namespace dl
{
class Player
{
  public:
    struct Settings
    {
        float radius = 0.35f;          ///< UNITS: metres, the radius of the three balls
        float eyeHeight = 1.55f;       ///< UNITS: metres, from the feet to the eye (the camera)
        float sprintMultiplier = 1.6f; ///< ground speed multiplier when sprint is held
        float walkSpeed = 4.4f;        ///< UNITS: metres per second (a jog: the body's usual pace)
        float strollSpeed = 1.04f;     ///< UNITS: m/s: the walk that Input::stroll asks for (the walk clip's own pace)
        float groundAccel = 36.0f;     ///< UNITS: m/s^2 toward the wished speed on the ground (4.4 m/s in about 0.12 s)
        float startShare = 0.55f;      ///< 0 .. 1: of the wished speed, that comes at groundAccel
        float driveAccel = 7.0f;       ///< UNITS: m/s^2 the speed grows by over that share (the push of the first step)
        float backShare = 0.36f;       ///< of startShare, for a body that sets off with its back to the way (it turns first)
        float turnRate = 5.24f;        ///< UNITS: radians a second the way of a moving body turns toward the keys (300 degrees)
        float turnHoldSeconds = 0.04f; ///< UNITS: seconds a body turned back out of a run stands before it goes back
        float stopSeconds = 0.24f;     ///< UNITS: seconds of a brake from any speed (a jog of 4.4 m/s in 0.53 m)
        // UNITS: m/s^2 of steering in the air (a fall is committed: a third of the ground)
        float airAccel = 12.0f;
        // UNITS: m/s: the most speed the body keeps in the air (a sprint over it gives the rest back at the edge)
        float airSpeedMax = 4.6f;
        float gravity = 34.0f;    ///< UNITS: m/s^2 of a fall (1 m takes 0.24 s)
        float stepHeight = 0.45f; ///< UNITS: metres the body walks up (0 .. 0.6; 0: no step)
    };

    static constexpr float kNoHeading = 1.0e9f; ///< Input::heading: none, every start is straight ahead
    struct Input
    {
        float moveForward = 0.0f; ///< -1 .. +1
        float moveRight = 0.0f;   ///< -1 .. +1
        bool sprint = false;      ///< optional, enabled by the town runtime only
        float heading = kNoHeading; ///< UNITS: radians: where the figure faces (atan2(x, z)): a start behind it begins slower
        bool stroll = false;      ///< walk at strollSpeed, not jog (the town runtime turns it on and off); sprint wins
    };

    static constexpr float kGroundFacing =
        0.6f; ///< the push of the ground points up by at least this part (about 53 degrees)
    static constexpr float kSnapDown =
        0.35f; ///< UNITS: metres the ground may drop away in one step and still hold the body
    static constexpr float kSnapStep = 0.025f; ///< UNITS: metres; the snap looks for the ground in steps this small
    static constexpr float kLipProbe = 0.06f;  ///< UNITS: metres past the front of the foot where a step is looked for
    static constexpr float kLipLevel = 0.06f;  ///< UNITS: metres: a floor of a step is level within this over kLipProbe
    static constexpr float kLipFlat = 0.03f;   ///< UNITS: metres: under the front of the foot the ground is this level
    static constexpr int kLipLooks = 2;         ///< looks for a step: past the front of the foot, then half a tread on
    static constexpr float kLipSpacing = 0.14f; ///< UNITS: metres between two of those looks (half a tread)
    static constexpr float kShownSeconds = 0.07f; ///< UNITS: seconds: the time constant of the step smoothing
    static constexpr float kRiserRise = 0.04f;    ///< UNITS: metres: more rise than this in kRiserSpacing is a riser
    static constexpr float kRiserSpacing = 0.04f; ///< UNITS: metres between two looks for a riser
    static constexpr float kSoftDrop = 2.6f; // UNITS: metres; a longer fall costs a recovery

    /// Values that make no sense are pulled back into a range that works (NaN gets the default).
    void SetSettings(const Settings& settings)
    {
        const Settings defaults{};
        m_s.radius = Clamp(Finite(settings.radius, defaults.radius), 0.05f, 1.0f);
        m_s.eyeHeight = Clamp(Finite(settings.eyeHeight, defaults.eyeHeight), m_s.radius + 0.1f, 3.0f);
        m_s.sprintMultiplier = Clamp(Finite(settings.sprintMultiplier, defaults.sprintMultiplier), 1.0f, 2.0f);
        m_s.walkSpeed = Clamp(Finite(settings.walkSpeed, defaults.walkSpeed), 0.0f, 20.0f);
        m_s.strollSpeed = Clamp(Finite(settings.strollSpeed, defaults.strollSpeed), 0.0f, m_s.walkSpeed);
        m_s.groundAccel = Clamp(Finite(settings.groundAccel, defaults.groundAccel), 1.0f, 1000.0f);
        m_s.startShare = Clamp(Finite(settings.startShare, defaults.startShare), 0.0f, 1.0f);
        m_s.driveAccel = Clamp(Finite(settings.driveAccel, defaults.driveAccel), 1.0f, 1000.0f);
        m_s.backShare = Clamp(Finite(settings.backShare, defaults.backShare), 0.05f, 1.0f);
        m_s.turnRate = Clamp(Finite(settings.turnRate, defaults.turnRate), 1.0f, 100.0f);
        m_s.turnHoldSeconds = Clamp(Finite(settings.turnHoldSeconds, defaults.turnHoldSeconds), 0.0f, 0.5f);
        m_s.stopSeconds = Clamp(Finite(settings.stopSeconds, defaults.stopSeconds), 0.02f, 2.0f);
        m_s.airAccel = Clamp(Finite(settings.airAccel, defaults.airAccel), 0.0f, 1000.0f);
        m_s.airSpeedMax = Clamp(Finite(settings.airSpeedMax, defaults.airSpeedMax), 1.0f, 20.0f);
        m_s.gravity = Clamp(Finite(settings.gravity, defaults.gravity), 1.0f, 100.0f);
        m_s.stepHeight = Clamp(Finite(settings.stepHeight, defaults.stepHeight), 0.0f, 0.6f);
    }

    const Settings& GetSettings() const
    {
        return m_s;
    }

    /// The solid of the town in its four prop states (BORROWS; null: none, the default).
    void SetTown(const town::Moments* moments)
    {
        m_town = moments;
    }

    /// Where the body starts and where it goes back to after a fall (the point on the ground).
    void SetSpawn(const Vec3& feet)
    {
        if (std::isfinite(feet.x) && std::isfinite(feet.y) && std::isfinite(feet.z))
        {
            m_spawn = feet;
        }
    }

    void Respawn()
    {
        m_feet = m_spawn;
        ResetMotion();
    }

    /// Puts the body so that its eye is at `eye` (used when the camera flew somewhere and walking starts again).
    void Place(const Vec3& eye)
    {
        if (std::isfinite(eye.x) && std::isfinite(eye.y) && std::isfinite(eye.z))
        {
            m_feet = {eye.x, eye.y - m_s.eyeHeight, eye.z};
            ResetMotion();
        }
    }

    /// Moves the body with a thing its hands hold (scene/Shove.h): the solid feet are at `feet` and stay on the ground.
    void Carry(const Vec3& feet)
    {
        if (std::isfinite(feet.x) && std::isfinite(feet.y) && std::isfinite(feet.z))
        {
            m_feet = feet;
            ResetMotion();
            m_grounded = true;
        }
    }

    /// Someone stood in the way of the last step: it ends `x`, `z` off where it did, and the walk keeps only what goes along the edge.
    void PushAside(float x, float z)
    {
        const float length = std::sqrt(x * x + z * z);
        if (!(length > 0.0f) || !std::isfinite(length))
        {
            return;
        }
        m_feet.x += x;
        m_feet.z += z;
        const float into = std::min(0.0f, (m_moveX * x + m_moveZ * z) / length);
        m_moveX -= into * x / length;
        m_moveZ -= into * z / length;
    }

    /// Where the feet are shown (the figure, the camera): the solid feet, eased over a step (Shown in the header).
    Vec3 Feet() const
    {
        return {m_feet.x, m_feet.y + m_shown, m_feet.z};
    }

    /// Where the eye is shown: the camera.
    Vec3 Eye() const
    {
        return {m_feet.x, m_feet.y + m_shown + m_s.eyeHeight, m_feet.z};
    }

    /// The solid feet: what collides (the same as Feet when no step is being eased).
    Vec3 SolidFeet() const
    {
        return m_feet;
    }

    /// The centre of ball i (0 = at the feet, 1 = halfway, 2 = at the eye).
    Vec3 Ball(int i) const
    {
        return BallCentre(m_feet, i);
    }

    bool Grounded() const
    {
        return m_grounded;
    }

    float VerticalSpeed() const
    {
        return m_vy;
    }

    /// The speed on the ground that comes from the keys (it follows the keys with the accelerations of the settings).
    float WalkSpeedNow() const
    {
        return std::sqrt(m_moveX * m_moveX + m_moveZ * m_moveZ);
    }

    /// The speed on the ground that does not come from the keys: what a slide has gathered (0 while standing).
    float SlideSpeed() const
    {
        return std::sqrt(m_vx * m_vx + m_vz * m_vz);
    }

    /// Where the keys wanted to go in the last Update, on the ground (x, z), as a unit direction; (0, 0) when no key
    /// was held. The figure turns toward it (app/TownSession.cpp).
    Vec3 WishDirection() const
    {
        return m_wish;
    }

    /// The way the figure should face for the wish: along a wall that the walk runs into at a slant, since that is where the body goes;
    /// facing the wall, the legs ran one way and the body went another. The wish itself off a wall, or more or less straight into one.
    Vec3 Facing() const
    {
        const float into = m_wish.x * m_hitX + m_wish.z * m_hitZ;
        const float x = m_wish.x - into * m_hitX;
        const float z = m_wish.z - into * m_hitZ;
        const float along = std::sqrt(x * x + z * z);
        return into < 0.0f && along > kAlongWall ? Vec3{x / along, 0.0f, z / along} : m_wish;
    }

    /// The share of every pace that the ground allows (a stair, whose treads set the length of a step); 1 on level ground.
    void SetPace(float share)
    {
        m_pace = Clamp(Finite(share, 1.0f), 0.2f, 1.5f);
    }

    /// UNITS: m/s: the pace the keys asked for in the last Update (the stroll, the jog or the sprint); 0 without a key.
    float WishSpeed() const
    {
        return m_wishSpeed;
    }

    /// True while the body brakes on the ground (the keys let go or pointing back) and still moves.
    bool Braking() const
    {
        return m_grounded && m_brake > 0.0f && WalkSpeedNow() > 0.0f;
    }

    /// UNITS: metres the brake still takes the body: v^2 / (2 a) with the brake's own deceleration; 0 when not braking.
    float BrakeLeft() const
    {
        const float v = WalkSpeedNow();
        return Braking() ? v * v / (2.0f * m_brake) : 0.0f;
    }

    /// True while the body brakes because the keys point back (it is about to run the other way).
    bool TurningBack() const
    {
        return Braking() && m_wish.x * m_moveX + m_wish.z * m_moveZ < 0.0f;
    }

    /// 0 .. 1: how heavily the body has just landed; 1 right after a long fall, falling to 0 in kLandWeightSeconds. Drawn only
    /// (the figure bends its knees, the camera dips): the body itself does not read it.
    float LandWeight() const
    {
        return m_landWeight;
    }

    /// 0 .. 1: how near the ground is while the body falls (1 when it will touch in under 0.06 s, 0 when it is more
    /// than 0.20 s away): the figure reaches for the floor before the contact. Drawn only.
    float LandingSoon() const
    {
        return m_landingSoon;
    }
    /// True while the body recovers from a fall of more than kSoftDrop: it walks slowly and cannot sprint.
    bool Recovering() const
    {
        return m_recover > 0.0f;
    }

    /// UNITS: metres, how far the body fell in its last landing (from the highest point of the flight to the floor).
    float LastDrop() const
    {
        return m_lastDrop;
    }

    /// True after the Update in which the body fell too far and was put back at the spawn point.
    bool JustRespawned() const
    {
        return m_respawned;
    }

    /// True once after the body came down on something it can stand on at more than kImpactMin; `speed` is the falling
    /// speed at the moment it hit (m/s). The camera uses it for a small dip, so a landing is felt.
    bool ConsumeImpact(float& speed)
    {
        if (!m_impactPending)
        {
            return false;
        }
        m_impactPending = false;
        speed = m_impactSpeed;
        return true;
    }

    /// lookForward: where the camera looks (only its direction on the ground counts; straight up or down gives no
    /// walking). state: the prop state whose solid the body meets.
    void Update(const Input& input, const Vec3& lookForward, int state, float dtSeconds)
    {
        m_respawned = false;
        if (!(dtSeconds > 0.0f) || !std::isfinite(dtSeconds))
        {
            return;
        }
        const float dt = dtSeconds > kMaxFrameSeconds ? kMaxFrameSeconds : dtSeconds;
        m_landWeight = m_landWeight > dt / kLandWeightSeconds ? m_landWeight - dt / kLandWeightSeconds : 0.0f;
        m_recover = m_recover > dt ? m_recover - dt : 0.0f;

        // ---- the wish: a speed on the ground from the keys and from where the camera looks
        float wishX = 0.0f;
        float wishZ = 0.0f;
        m_wish = {};
        m_hitX = 0.0f;
        m_hitZ = 0.0f;
        m_wishSpeed = 0.0f;
        const float flat = std::sqrt(lookForward.x * lookForward.x + lookForward.z * lookForward.z);
        if (std::isfinite(flat) && flat > 1.0e-4f) // (a NaN direction gives a NaN length: false)
        {
            const float fx = lookForward.x / flat;
            const float fz = lookForward.z / flat;
            const float rx = fz;
            const float rz = -fx;
            float forward = Clamp(Finite(input.moveForward, 0.0f), -1.0f, 1.0f);
            float right = Clamp(Finite(input.moveRight, 0.0f), -1.0f, 1.0f);
            const float length = std::sqrt(forward * forward + right * right);
            if (length > 1.0f) // two keys together are not faster than one
            {
                forward /= length;
                right /= length;
            }
            const float dirX = fx * forward + rx * right;
            const float dirZ = fz * forward + rz * right;
            const float dirLength = std::sqrt(dirX * dirX + dirZ * dirZ);
            if (dirLength > 1.0e-4f)
            {
                m_wish = {dirX / dirLength, 0.0f, dirZ / dirLength};
            }
            const bool sprints = input.sprint && m_grounded && m_recover <= 0.0f;
            // three paces: the walk (stroll), the jog (walkSpeed) and the sprint, which wins over the walk
            const float pace = sprints ? m_s.walkSpeed * m_s.sprintMultiplier
                                       : (input.stroll ? m_s.strollSpeed : m_s.walkSpeed);
            const float speed = pace * m_pace * (m_recover > 0.0f ? kRecoverSpeed : 1.0f);
            wishX = dirX * speed;
            wishZ = dirZ * speed;
            m_wishSpeed = dirLength > 1.0e-4f ? speed : 0.0f;
            // up to 30 degrees aside is ahead; from there to a half turn it falls to 0
            const float aside = std::fabs(std::remainder(std::atan2(m_wish.x, m_wish.z) - input.heading, 6.2831853f));
            m_facing = input.heading == kNoHeading ? 1.0f : 1.0f - Clamp((aside - 0.52f) / 2.62f, 0.0f, 1.0f);
        }

        // ---- cut the frame into steps that move the body by less than a part of the radius
        float fastest = m_s.walkSpeed;
        if (input.sprint || WalkSpeedNow() > m_s.walkSpeed)
        {
            const float lateral = (std::max)(WalkSpeedNow(), m_s.walkSpeed * m_s.sprintMultiplier);
            fastest = (std::max)(fastest, lateral);
        }
        const float falling = std::fabs(m_vy) + m_s.gravity * dt;
        fastest = falling > fastest ? falling : fastest;
        int steps = static_cast<int>(std::ceil(fastest * dt / (m_s.radius * 0.7f)));
        steps = steps < 1 ? 1 : (steps > kMaxSteps ? kMaxSteps : steps);
        const float h = dt / static_cast<float>(steps);
        for (int i = 0; i < steps && !m_respawned; ++i)
        {
            Step(h, wishX, wishZ, state);
        }
        // the shown body follows the solid one (Shown); never more than a step behind
        m_shown = Clamp(m_shown * std::exp(-dt / kShownSeconds), -m_s.stepHeight, m_s.stepHeight);
        m_shown = std::fabs(m_shown) < 1.0e-4f ? 0.0f : m_shown;
        UpdateLandingSoon(state);
    }

  private:
    static constexpr float kMaxFrameSeconds = 0.1f;
    static constexpr float kMaxFallSpeed = 40.0f; // UNITS: metres per second
    static constexpr float kTurnHoldFrom = 2.0f; // UNITS: m/s: turned back from less, the body goes back at once; from it on the clip of the turn plays (data/motion/player.graph)
    static constexpr float kArcFrom = 0.8f; // UNITS: m/s: slower, the way turns to the keys at once
    static constexpr float kAlongWall = 0.35f; // the share of the wish along a wall from which the figure faces along it (20 degrees)
    static constexpr float kMinBrake = 1.0f; // UNITS: m/s^2: a brake from almost no speed still ends
    static constexpr float kLandWeightSeconds = 0.42f; // UNITS: seconds for LandWeight to fall from 1 to 0
    static constexpr float kAirDrag = 1.5f;            // UNITS: m/s^2 that the air takes from keys that are let go
    static constexpr float kAirOverspeedBrake = 18.0f; // UNITS: m/s^2 that takes a sprint down to airSpeedMax
    // a landing keeps this much less of the speed at the most (at an impact of kLandFull and more)
    static constexpr float kLandKeepLoss = 0.22f;
    static constexpr float kLandFrom = 3.0f;  // UNITS: m/s: a softer touch costs no speed
    static constexpr float kLandFull = 11.0f; // UNITS: m/s: the impact that costs the whole kLandKeepLoss
    static constexpr float kRecoverBase = 0.10f;      // UNITS: seconds of recovery after a fall of kSoftDrop ..
    static constexpr float kRecoverPerMetre = 0.06f;  // .. and this much more for each metre beyond it ..
    static constexpr float kRecoverMax = 0.40f;       // .. at most
    static constexpr float kRecoverSpeed = 0.45f;     // the part of the walking speed that a recovering body has
    static constexpr float kProbe = 0.03f; // UNITS: metres, how far below the feet the ground is looked for
    // UNITS: metres: lower than any ground a body can reach. The town returns a body from the sea (at -0.2) long before
    // (app/TownSession.cpp ReturnFromFall): this is for a body without a town or under it.
    static constexpr float kFallBelow = -21.0f;
    static constexpr float kTouch = 1.0e-5f; // UNITS: metres: a push of less than this counts as no contact
    static constexpr float kRising = 0.01f;  // UNITS: m/s: a body that goes up faster than this stands on nothing
    static constexpr float kStoodStill = 0.5f;     // UNITS: m/s: under it the brake of a turn has taken the run away
    static constexpr float kWeightDrop = 0.6f;     // UNITS: metres: a shorter fall leaves no LandWeight
    static constexpr float kWeightBase = 0.30f;    // the LandWeight of a longer one ..
    static constexpr float kWeightPerMetre = 0.22f; // .. and this much more for each metre of it
    static constexpr float kImpactMin = 2.0f;      // UNITS: metres per second; a softer landing is not reported
    // the step up (scene/PlayerStep.h)
    static constexpr float kFootPart = 0.6f;    // the front of the round foot that bears, as a part of the radius
    static constexpr float kLookDown = 0.3f;    // UNITS: metres under the feet that the looks for a riser still see
    static constexpr float kStepLift = 0.002f;  // UNITS: metres the body is set over the floor of the step
    static constexpr float kStepRoom = 0.01f;   // UNITS: metres: pushed down by more, the body has no room over the step
    static constexpr float kStepGain = 0.25f;   // the part of the move by which the step up has to get further ..
    static constexpr float kStepNearlyAll = 0.95f; // .. or this part of the whole move, when that is less
    static constexpr int kMaxSteps = 32;
    static constexpr int kBalls = 3;

    static float Finite(float v, float fallback)
    {
        return std::isfinite(v) ? v : fallback;
    }

    static float Clamp(float v, float lo, float hi)
    {
        return v < lo ? lo : (v > hi ? hi : v);
    }

    void ResetMotion()
    {
        m_moveX = 0.0f;
        m_moveZ = 0.0f;
        m_vx = 0.0f;
        m_vz = 0.0f;
        m_vy = 0.0f;
        m_grounded = false;
        m_wish = {};
        m_wishSpeed = 0.0f;
        m_brake = 0.0f;
        m_hold = 0.0f;
        m_impactPending = false;
        m_recover = 0.0f;
        m_landWeight = 0.0f;
        m_landingSoon = 0.0f;
        m_airPeak = m_feet.y;
        m_lip = false;
        m_onTiles = false;
        m_shown = 0.0f;
    }
    /// How near the ground is, while the body falls: the floor below the feet (the same solid that the body meets) and
    /// the speed of the fall give the time to the contact.
    void UpdateLandingSoon(int state)
    {
        m_landingSoon = 0.0f;
        if (m_grounded || m_vy >= -0.5f || m_town == nullptr || !scene::HasState(scene::kAllStates, state))
        {
            return;
        }
        float floorY = 0.0f;
        if (!m_town->FloorAt(m_feet.x, m_feet.z, m_feet.y + 0.05f, m_feet.y - 3.0f, state, floorY))
        {
            return;
        }
        const float gap = m_feet.y - floorY;
        const float seconds = gap > 0.0f ? gap / -m_vy : 0.0f;
        const float t = 1.0f - Clamp((seconds - 0.06f) / (0.20f - 0.06f), 0.0f, 1.0f);
        m_landingSoon = t * t * (3.0f - 2.0f * t);
    }

    /// The centre of ball i (0 = feet, 2 = eye) for a body whose feet are at `feet`.
    Vec3 BallCentre(const Vec3& feet, int i) const
    {
        const float low = m_s.radius;
        const float high = m_s.eyeHeight;
        const float t = static_cast<float>(i) / static_cast<float>(kBalls - 1);
        return {feet.x, feet.y + low + (high - low) * t, feet.z};
    }

    struct BallResult
    {
        Vec3 position;
        bool pushed = false;
    };

    /// The ball at `centre`, pushed out of the solid of `state`.
    BallResult ResolveBall(const Vec3& centre, int state) const
    {
        BallResult r;
        r.position = centre;
        if (m_town != nullptr && m_town->PushOut(r.position, m_s.radius, state) > kTouch)
        {
            r.pushed = true;
        }
        return r;
    }

    /// Adds to the wall push the part of the push on the ball at `centre` that comes from walls and from slopes too
    /// steep to stand on. Each contact is asked on its own (Moments::WallPush), so that a floor and a wall touched
    /// together are told apart.
    void AddWallPush(const Vec3& centre, int state)
    {
        if (m_town != nullptr)
        {
            m_town->WallPush(centre, m_s.radius, state, kGroundFacing, m_wallX, m_wallZ);
        }
    }

    /// Pushes the three balls out of the solids of `state`; each push moves the whole body. A few rounds, because a
    /// push of one ball can put another one into something. `wall`: add the wall part of every push to m_wallX /
    /// m_wallZ. `upright` (a body on the ground, not in the air): ground (a push that faces up by at least
    /// kGroundFacing) pushes straight up, by depth / n.y: that is the height that takes a ball of depth `depth` along
    /// the normal n out of a plane, with no move along the slope. A push along n would move the feet down the slope by
    /// depth * n.y * sin(angle) every step (a standing body slid). A wall or a slope that is too steep still pushes
    /// along its normal (a slide). A body in the air always takes the push along the normal: it lands as before, and
    /// the round edge of a ledge it only grazes still pushes it off (tests/reach.h).
    void ResolveBody(int state, bool wall, bool upright)
    {
        for (int round = 0; round < 8; ++round)
        {
            bool any = false;
            for (int i = 0; i < kBalls; ++i)
            {
                const Vec3 centre = BallCentre(m_feet, i);
                const BallResult r = ResolveBall(centre, state);
                if (r.pushed)
                {
                    if (wall)
                    {
                        AddWallPush(centre, state);
                    }
                    const float px = r.position.x - centre.x;
                    const float py = r.position.y - centre.y;
                    const float pz = r.position.z - centre.z;
                    const float depth2 = px * px + py * py + pz * pz;
                    if (upright && py > 0.0f && py * py > kGroundFacing * kGroundFacing * depth2 &&
                        !m_town->OnTiles(centre, m_s.radius, state, kGroundFacing))
                    {
                        m_feet.y += depth2 / py; // depth / n.y, with n.y = py / depth
                    }
                    else
                    {
                        m_feet.x += px;
                        m_feet.y += py;
                        m_feet.z += pz;
                    }
                    any = true;
                }
            }
            if (!any)
            {
                break;
            }
        }
    }

    /// True when a tiled roof, and no ground beside it, is just below the feet.
    bool OnTiles(int state) const
    {
        Vec3 lowered = m_feet;
        lowered.y -= kProbe;
        return m_town != nullptr && m_town->OnTiles(BallCentre(lowered, 0), m_s.radius, state, kGroundFacing);
    }

    /// Down a tiled roof: the slide and the walk together keep to airSpeedMax. Over the eave the slide becomes the speed
    /// of the body itself, which the air then holds to the same limit (Steer).
    void SlideOnTiles(int state)
    {
        const bool was = m_onTiles;
        m_onTiles = !m_grounded && OnTiles(state);
        if (m_onTiles)
        {
            const float speed = std::hypot(m_moveX + m_vx, m_moveZ + m_vz);
            const float keep = speed > m_s.airSpeedMax ? m_s.airSpeedMax / speed : 1.0f;
            m_moveX *= keep;
            m_moveZ *= keep;
            m_vx *= keep;
            m_vy *= keep;
            m_vz *= keep;
            m_airPeak = m_feet.y; // the fall that a landing counts begins at the eave
        }
        else if (was && !m_grounded)
        {
            m_moveX += m_vx;
            m_moveZ += m_vz;
            m_vx = 0.0f;
            m_vz = 0.0f;
        }
    }

    /// True when something solid is just below the feet, faces up and is no tiled roof.
    bool StandsOnSomething(int state) const
    {
        Vec3 lowered = m_feet;
        lowered.y -= kProbe;
        const Vec3 centre = BallCentre(lowered, 0);
        const BallResult r = ResolveBall(centre, state);
        if (!r.pushed)
        {
            return false;
        }
        const float dx = r.position.x - centre.x;
        const float dy = r.position.y - centre.y;
        const float dz = r.position.z - centre.z;
        const float length = std::sqrt(dx * dx + dy * dy + dz * dz);
        return dy > 0.005f && dy > kGroundFacing * length && !OnTiles(state);
    }

    /// Keeps a body that stood in the last step on the ground when the ground dropped away by at most the reach of the
    /// snap (kSnapDown, or the step height when it is more): the feet are lowered straight down in small steps until
    /// the probe finds ground that faces up, then settled on it. When there is no such ground within the reach, nothing
    /// changes (an edge: the body falls).
    bool SnapToGround(int state)
    {
        const Vec3 before = m_feet;
        const float reach = m_s.stepHeight > kSnapDown ? m_s.stepHeight : kSnapDown;
        for (float down = kSnapStep; down <= reach + 1.0e-4f; down += kSnapStep)
        {
            m_feet.y = before.y - down;
            if (StandsOnSomething(state))
            {
                // the height itself between this step and the last: whole steps alone let the body go down a slope
                // in jerks of up to kSnapStep
                float air = down - kSnapStep;
                float ground = down;
                for (int i = 0; i < 5; ++i)
                {
                    const float mid = 0.5f * (air + ground);
                    m_feet.y = before.y - mid;
                    (StandsOnSomething(state) ? ground : air) = mid;
                }
                m_feet.y = before.y - ground;
                ResolveBody(state, false, true); // settle on it: the probe found it a few centimetres below
                if (StandsOnSomething(state) && m_feet.y < before.y)
                {
                    return true;
                }
                break;
            }
        }
        m_feet = before;
        return false;
    }

    /// The step up (see Step in the header). The plain move of this step met something; the floor just in front of the
    /// body (a ray down at its front, `stepHeight` high at most) says whether it is a step: a floor that rises by more
    /// than a centimetre and not more than the step, and that is level enough to stand on. Then the body is lifted onto
    /// it (it must fit there: a beam or a low ceiling refuses it), the move is made again from there, and the body is
    /// held on the lip (HoldOnLip) until its round foot is over the step. True when it went up.
    bool StepUp(const Vec3& start, float dx, float dz, int state);

    /// The floor of a step ahead of a body at `start` that moves `along` metres the way (ux, uz): `lip`, its height.
    /// False when the way ahead is level, a ramp or a wall.
    bool FindLip(const Vec3& start, float ux, float uz, float along, int state, float& lip) const;

    /// The move (dx, dz) made again from `start` at the height `lip`. False, with the body where the plain move left it, when it does
    /// not fit there or gets no further than the plain move did.
    bool ClimbOnto(const Vec3& start, float dx, float dz, float lip, int state);

    /// True when the ground between the front of the foot and the floor of a step rises somewhere by a riser (more than
    /// kRiserRise over kRiserSpacing: steeper than 45 degrees), and not by a slope: a ramp of the town is at most 32.
    bool RiserBetween(const Vec3& start, float ux, float uz, float along, float lip, int state) const;

    /// While the body is on the lip of a step that it went up (StepUp), its round foot does not yet touch the floor of
    /// the step: it is held at the height of that floor for as long as the floor is under the front of its foot or
    /// where StepUp looked for it (a stair with treads narrower than the foot is held along the noses of its steps).
    /// Ends (false) when the foot stands by itself or the floor is no longer there.
    bool HoldOnLip(int state);

    /// Moves the speed on the ground toward (targetX, targetZ) by at most the acceleration of this moment.
    void Steer(float targetX, float targetZ, float h)
    {
        float accel = m_s.airAccel;
        const bool steers = m_grounded ? SteerGround(targetX, targetZ, h, accel) : SteerAir(targetX, targetZ, h);
        if (steers)
        {
            MoveToward(targetX, targetZ, accel, h);
        }
    }

    /// On the ground: `accel` is that of the start, or of the brake when the keys are let go or point back. False while the body
    /// stands between the brake and the way back (turnHoldSeconds).
    bool SteerGround(float targetX, float targetZ, float h, float& accel)
    {
        const bool wantsToMove = targetX * targetX + targetZ * targetZ > 1.0e-6f;
        const bool goesOn = targetX * m_moveX + targetZ * m_moveZ >= 0.0f;
        if (wantsToMove && goesOn)
        {
            accel = m_s.groundAccel;
            m_brake = 0.0f;
            if (m_hold > 0.0f && WalkSpeedNow() < kStoodStill) // the brake has taken the run away: stand
            {
                m_hold -= h;
                m_moveX = 0.0f;
                m_moveZ = 0.0f;
                return false;
            }
            m_hold = 0.0f; // turned aside: it never stood
            return true;
        }
        // a brake: set once, from the speed it begins with, so it ends after stopSeconds whatever the speed
        if (!(m_brake > 0.0f))
        {
            m_brake = (std::max)(WalkSpeedNow() / m_s.stopSeconds, kMinBrake);
            m_hold = 0.0f;
        }
        if (wantsToMove && m_brake * m_s.stopSeconds >= kTurnHoldFrom) // (the speed the brake began with)
        {
            m_hold = m_s.turnHoldSeconds;
        }
        accel = m_brake;
        return true;
    }

    /// In the air the target gives only the direction (and the speed, when it is more than the body has): the body keeps its
    /// speed, up to airSpeedMax, and the keys bend it. False without a key: the air only drags a little.
    bool SteerAir(float& targetX, float& targetZ, float h)
    {
        m_brake = 0.0f; // a brake begins again on the ground
        // a sprint gives its speed back to the limit of the air, at once but not in one step
        float cur = std::sqrt(m_moveX * m_moveX + m_moveZ * m_moveZ);
        if (cur > m_s.airSpeedMax)
        {
            const float to = (std::max)(m_s.airSpeedMax, cur - kAirOverspeedBrake * h);
            m_moveX *= to / cur;
            m_moveZ *= to / cur;
            cur = to;
        }
        const float tgt = std::sqrt(targetX * targetX + targetZ * targetZ);
        if (tgt < 1.0e-3f)
        {
            if (cur > 1.0e-4f)
            {
                const float to = (std::max)(0.0f, cur - kAirDrag * h);
                m_moveX *= to / cur;
                m_moveZ *= to / cur;
            }
            return false;
        }
        // the keys give the direction; the speed that the body has is kept (or raised to the wish)
        const float keep = cur > tgt ? cur : tgt;
        targetX = targetX / tgt * keep;
        targetZ = targetZ / tgt * keep;
        return true;
    }

    /// The speed on the ground goes toward the target by at most `accel` * `h`, held back at the start of a run (Drive).
    void MoveToward(float targetX, float targetZ, float accel, float h)
    {
        const float before = WalkSpeedNow();
        const float wish = std::sqrt(targetX * targetX + targetZ * targetZ);
        if (m_grounded && before > kArcFrom && wish > kArcFrom && targetX * m_moveX + targetZ * m_moveZ >= 0.0f) // at speed the way bends to the keys and keeps its pace
        {
            const float off = std::atan2(m_moveZ * targetX - m_moveX * targetZ, m_moveX * targetX + m_moveZ * targetZ);
            const float turn = Clamp(off, -m_s.turnRate * h, m_s.turnRate * h);
            const float c = std::cos(turn);
            const float s = std::sin(turn);
            const float x = m_moveX;
            m_moveX = c * x + s * m_moveZ;
            m_moveZ = c * m_moveZ - s * x;
            targetX = m_moveX / before * wish;
            targetZ = m_moveZ / before * wish;
        }
        const float dx = targetX - m_moveX;
        const float dz = targetZ - m_moveZ;
        const float gap = std::sqrt(dx * dx + dz * dz);
        const float most = accel * h;
        if (gap <= most || gap < 1.0e-6f)
        {
            m_moveX = targetX;
            m_moveZ = targetZ;
        }
        else
        {
            m_moveX += dx * (most / gap);
            m_moveZ += dz * (most / gap);
        }
        Drive(before, wish, h);
    }

    /// Over `startShare` of the wished speed the speed on the ground grows by driveAccel only; its direction is free.
    void Drive(float before, float wish, float h)
    {
        const float now = WalkSpeedNow();
        const float most = (std::max)(before, m_startShare * wish) + m_s.driveAccel * h;
        if (m_grounded && now > most)
        {
            m_moveX *= most / now;
            m_moveZ *= most / now;
        }
    }

    /// One small step of `h` seconds, in the order of the Method in the header.
    void Step(float h, float wishX, float wishZ, int state)
    {
        const bool stood = m_grounded;
        if (WalkSpeedNow() < 0.5f) // a start: the more the figure has to turn, the slower its first moment
        {
            m_startShare = m_s.startShare * (m_s.backShare + (1.0f - m_s.backShare) * m_facing);
            // on a stair (SetPace) the push is weaker by its pace: at the whole of it the first foot was a tread up in two frames
            m_startShare *= m_pace < 1.0f ? m_pace : 1.0f;
        }
        Steer(wishX, wishZ, h);
        const Vec3 start = m_feet; // the step up tries this step's move again from here (StepUp)
        const float moveDx = (m_moveX + m_vx) * h;
        const float moveDz = (m_moveZ + m_vz) * h;
        Fly(h);

        const float vyBeforeContact = m_vy;
        const Vec3 moved = m_feet;
        m_wallX = 0.0f;
        m_wallZ = 0.0f;
        ResolveBody(state, true, stood); // on the ground: its push is straight up
        TakeContactSpeed(moved);
        const float keptMoveX = m_moveX;
        const float keptMoveZ = m_moveZ;
        const bool wall = TakeWallSpeed();

        // a riser, a kerb or a lip that the walk met: up onto it, and the walk keeps its speed
        const float beforeStep = m_feet.y;
        if (stood && wall && StepUp(start, moveDx, moveDz, state))
        {
            m_moveX = keptMoveX;
            m_moveZ = keptMoveZ;
            m_vy = 0.0f;
            m_shown -= m_feet.y - beforeStep; // shown where it was: the rise is eased in (Shown)
        }
        FindGround(stood, state);
        SlideOnTiles(state);
        if (m_grounded)
        {
            m_vx = 0.0f; // standing: the friction of the ground stops a slide
            m_vz = 0.0f;
            if (!stood) // the moment of contact (a body that already stood, or that was snapped down, has no landing)
            {
                Land(vyBeforeContact);
            }
            m_airPeak = m_feet.y;
        }
        else if (m_feet.y > m_airPeak)
        {
            m_airPeak = m_feet.y; // the highest point since the feet left the ground
        }
        if (m_feet.y < kFallBelow)
        {
            Respawn();
            m_respawned = true;
        }
    }

    /// Gravity and the move of `h` seconds, through everything: the push out of the solid comes after it. The height moves by the
    /// average speed of the step, so that a fall of H takes sqrt(2H / g) at any frame rate.
    void Fly(float h)
    {
        float newVy = m_vy - m_s.gravity * h;
        newVy = newVy < -kMaxFallSpeed ? -kMaxFallSpeed : newVy;
        m_feet.x += (m_moveX + m_vx) * h;
        m_feet.z += (m_moveZ + m_vz) * h;
        m_feet.y += 0.5f * (m_vy + newVy) * h;
        m_vy = newVy;
    }

    /// The push from `moved` to where the body is now points away from what was hit: the part of the fall and of the slide that goes
    /// into it is taken away (a floor ends a fall, a ceiling ends a rise, a slope turns the fall into a slide).
    void TakeContactSpeed(const Vec3& moved)
    {
        const float px = m_feet.x - moved.x;
        const float py = m_feet.y - moved.y;
        const float pz = m_feet.z - moved.z;
        const float push = std::sqrt(px * px + py * py + pz * pz);
        if (push > kTouch)
        {
            const float nx = px / push;
            const float ny = py / push;
            const float nz = pz / push;
            const float into = m_vx * nx + m_vy * ny + m_vz * nz;
            if (into < 0.0f)
            {
                m_vx -= into * nx;
                m_vy -= into * ny;
                m_vz -= into * nz;
            }
        }
    }

    /// The walk: only the pushes of solids that are not ground (AddWallPush) take the part into them away. True when there was one.
    bool TakeWallSpeed()
    {
        const float wallPush = std::sqrt(m_wallX * m_wallX + m_wallZ * m_wallZ);
        if (!(wallPush > kTouch))
        {
            return false;
        }
        const float hx = m_wallX / wallPush;
        const float hz = m_wallZ / wallPush;
        m_hitX = hx;
        m_hitZ = hz;
        const float walkInto = m_moveX * hx + m_moveZ * hz;
        if (walkInto < 0.0f)
        {
            m_moveX -= walkInto * hx;
            m_moveZ -= walkInto * hz;
        }
        return true;
    }

    /// Whether the body is on the ground now: it stands by itself, is held on the lip of a step, or (when it stood in the last
    /// step) follows ground that dropped away by no more than the snap.
    void FindGround(bool stood, int state)
    {
        const bool stands = m_vy <= kRising && StandsOnSomething(state);
        if (stands)
        {
            m_lip = false;
        }
        m_grounded = stands || (stood && m_vy <= kRising && HoldOnLip(state));
        const float beforeSnap = m_feet.y;
        if (!m_grounded && stood && m_vy <= kRising && SnapToGround(state))
        {
            m_shown += beforeSnap - m_feet.y; // a step down is eased too
            m_grounded = true;
            m_vy = 0.0f; // it walked down: no fall speed is gathered, so there is no landing and no dip
        }
    }

    /// The landing of a fall that touched the ground at `vyBeforeContact`: the recovery and the weight go by the metres fallen, the dip
    /// of the camera and the speed that is lost by the speed of the impact.
    void Land(float vyBeforeContact)
    {
        const float drop = m_airPeak - m_feet.y;
        m_lastDrop = drop > 0.0f ? drop : 0.0f;
        if (drop > kSoftDrop)
        {
            const float seconds = kRecoverBase + kRecoverPerMetre * (drop - kSoftDrop);
            m_recover = seconds < kRecoverMax ? seconds : kRecoverMax;
        }
        if (drop > kWeightDrop)
        {
            const float weight = kWeightBase + kWeightPerMetre * drop;
            m_landWeight = weight < 1.0f ? weight : 1.0f;
        }
        if (vyBeforeContact < -kImpactMin)
        {
            m_impactSpeed = -vyBeforeContact;
            m_impactPending = true;
        }
        // a landing keeps most of the speed: a hard one costs a part of it, a soft one nothing
        const float hit = Clamp((-vyBeforeContact - kLandFrom) / (kLandFull - kLandFrom), 0.0f, 1.0f);
        const float keepSpeed = 1.0f - kLandKeepLoss * hit;
        m_moveX *= keepSpeed;
        m_moveZ *= keepSpeed;
    }

    const town::Moments* m_town = nullptr;
    Vec3 m_feet{0.0f, 0.0f, 0.0f};
    Vec3 m_spawn{0.0f, 0.0f, 0.0f};
    Vec3 m_wish{};
    float m_wishSpeed = 0.0f; // UNITS: m/s (WishSpeed)
    float m_pace = 1.0f;      // SetPace
    Settings m_s;
    float m_moveX = 0.0f; // UNITS: metres per second, the speed on the ground that comes from the keys
    float m_moveZ = 0.0f;
    float m_facing = 1.0f;       // 0 .. 1: how far the figure faces the way of the keys (Input::heading)
    float m_startShare = 0.55f;  // Settings::startShare for the start under way
    float m_brake = 0.0f; // UNITS: m/s^2 of the brake under way (0: none), set when it began (Steer)
    float m_hold = 0.0f;  // UNITS: seconds the body still stands before it goes back (turnHoldSeconds)
    float m_wallX = 0.0f; // UNITS: metres, the push of this step from solids that are not ground (AddWallPush)
    float m_wallZ = 0.0f;
    float m_hitX = 0.0f;  // away from the wall that the walk touched in the last Update, as a unit direction; (0, 0): none (Facing)
    float m_hitZ = 0.0f;
    float m_vx = 0.0f; // UNITS: metres per second, the slide on the ground that does not come from the keys
    float m_vy = 0.0f;
    float m_vz = 0.0f;
    float m_impactSpeed = 0.0f;
    float m_airPeak = 0.0f;    // UNITS: metres, the highest the feet have been since they left the ground
    float m_lastDrop = 0.0f;   // UNITS: metres, the fall of the last landing
    float m_recover = 0.0f;    // UNITS: seconds left of the recovery after a long fall
    float m_landWeight = 0.0f; // 0 .. 1, drawn only (LandWeight)
    bool m_grounded = false;
    bool m_onTiles = false; // on a tiled roof after the last step (SlideOnTiles)
    bool m_lip = false;   // on the lip of a step that it went up (StepUp, HoldOnLip)
    float m_shown = 0.0f; // UNITS: metres the shown body is over the solid one (Shown): eased to 0
    float m_lipX = 0.0f;  // the direction it went up in, on the ground plane
    float m_lipZ = 0.0f;
    float m_lipY = 0.0f;  // UNITS: metres: the height of the floor of that step
    float m_landingSoon = 0.0f; // 0 .. 1, drawn only (LandingSoon)
    bool m_impactPending = false;
    bool m_respawned = false;
};
} // namespace dl

#include "scene/PlayerStep.h"
