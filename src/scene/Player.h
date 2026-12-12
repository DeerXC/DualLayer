// Player.h - a walking body for the camera: it walks, sprints, falls, lands, jumps and stands on the solid of the town.
// Plain maths, no Windows, no Direct3D: tested without a window (tests/test_player.cpp).
// Body:      three balls of the collision radius, one above the other: at the feet, at the eye (the camera) and one
//            halfway, so that the body cannot slip between thin parts. The camera is the eye; the feet are the point on
//            the ground.
// Solid:     SetTown gives the body the solid of the town of the model in both moments, with the circle of the lantern
//            (scene/Moments.h). The moment is a parameter of every Update, so a body standing on something that is not
//            in the new moment falls at once. Without a town nothing is solid.
// Feel:      numbers of docs/DESIGN.md 3.7. The jump has one height: it is designed from a height and a time to the
//            top (v0 = 2h / t, g = 2h / t^2). The arc is round (the fall is only a little stronger than the rise and
//            the change is eased in round the top, so there is no hinge and no float) and letting the key go changes
//            nothing. Here: 1.5 m, the top after 0.33 s, over after 0.63 s, the landing at about 10 m/s.
//            On the ground full speed comes in about 0.12 s and a stop in 0.07 s (a body with weight, not a cursor).
//            In the air the body keeps the speed it left the ground with (momentum), up to `airSpeedMax` (a sprint
//            gives some of its speed back at take-off, a walk gives none); the keys only bend it, at `airAccel`, and a
//            body that is slower than its wish builds speed twice as fast as it bends (a jump from a stand gets
//            somewhere). Keys let go in the air do not stop the body: the air only drags a little. A landing keeps
//            about four fifths of the speed. Coyote time: a jump still works for 0.08 s after the body left an edge;
//            jump buffer: a jump pressed 0.12 s before the landing happens at the landing. A fall of more than 2.6 m
//            costs a short recovery (slow walk, no sprint); every landing leaves a `LandWeight` that the figure and
//            the camera show. The body also tells the figure when it has just left the ground (`Launch`) and when
//            the ground is about to come (`LandingSoon`), so that the pose can lead the contact and not follow it.
//            There is no wall climbing; a ledge that is high enough is clambered onto (see Clamber), and a marked
//            ledge is caught by a jump (see Grip).
// Method:    per small step: the speed on the ground moves toward the wish of the keys; gravity; jump; move; push the
//            three balls out of the solid. A body that stood is pushed straight up by ground (so it does not creep
//            down a slope it stands on); anything else, and a body in the air, is pushed along the normal of what was
//            hit. The part of the speed that goes into the push is removed and the rest stays, so a floor ends a fall
//            and a slope that is too steep turns the fall into a slide. The walk is taken away only by pushes that are
//            not ground (AddWallPush): a ramp keeps the walk, a wall takes the part into it, also when the floor pushes
//            in the same step. Then a probe a few centimetres below the feet tells whether the body stands on
//            something (the surface must face up: a slope limit of about 53 degrees).
// Snap:      a body that stood in the last step and did not jump is kept on the ground when the ground drops away by at
//            most kSnapDown in one step (walking down a ramp or off a low step), so that it does not fly off in small
//            hops: that was the shaking of the camera on the way down. The reach of the snap is the larger of
//            kSnapDown and the step height, so that a stair is walked down as it is walked up.
// Step:      the step up of a character controller (as the step offset of the engines): a body that stood and walks
//            into a step (a riser, a kerb, the lip where a stair meets a street: a level floor at most `stepHeight`
//            over its feet, with the ground under the front of its foot still at its own level) goes up onto it in the
//            same step, without a jump, one step at a time. The whole body must fit there (a beam or a low ceiling
//            refuses it), and the move must get further than the plain move did; the speed of the walk is kept. A ramp
//            is not a step (the ground in front of the foot rises with it), so a wall beside a ramp never lifts the
//            body. Anything higher than the step is a wall or a jump (the crates of the puzzles are 1.2 m, the step
//            0.45 m).
// Clamber:   walking or running into a ledge whose level top is more than a step and at most `clamberHeight` (2.0 m)
//            over the feet, and at least kClamberDepth deep, the body pulls itself up onto it in `clamberSeconds`
//            (0.6 s), with no key and no stamina: first up the face, then over the edge. A jump adds nothing to it: the
//            height is measured from where the body stood. It needs a level top (a pitched roof is no ledge), room for
//            the whole body on it and along the way over the edge, and a body that walks into the ledge, not past it.
//            While it lasts `Clambering` says so, and the town session keeps TAB waiting. docs/DESIGN.md 3.7 and 7.4.
// Grip:      the one exception to "a jump adds nothing": a ledge whose top edge is marked as a grip (scene/Moments.h
//            GripAt: pale worn stone and iron rings in the art) is caught by a body that jumps into it, up to
//            `gripHeight` (3.0 m) over where the jump began: while the body is in a jump and the keys push it on, a grip
//            in front within reach is caught (a reach, not a bump: a body under the edge of a landing catches it too).
//            The same tests as a clamber (level, deep, room); then the body rises to hang just outside the edge, hangs
//            a moment, and pulls itself up and over, in `gripSeconds` (1.1 s).
//            `Hanging` says when it hangs (the figure). An unmarked ledge over 2.0 m stays closed, to the jump as well.
// Shown:     the solid body goes up a step in one step of the simulation, as in the engines; what is shown (Feet,
//            Eye: the figure and the camera) follows it smoothly (the step smoothing of the view in Source): a step up
//            or a snap down leaves the shown body where it was, and the difference dies away with a time constant of
//            kShownSeconds. A stair of risers then looks like a ramp. Ball, the collision and SolidFeet are the solid
//            body.
// Time:      Update takes the real frame time, limited to 0.1 s, and cuts it into steps that move the body by less than
//            the radius, so that nothing is jumped over.
// Falling:   a body that falls below kFallBelow goes back to the spawn point (JustRespawned tells it).
// Space:     left-handed, +Y up. With the forward direction f on the ground, right = (f.z, 0, -f.x).
// UNITS:     metres, seconds, metres per second.
// Note:      no std::min / std::max here: windows.h may define them as macros (docs/CONVENTIONS.md).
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
        float strollSpeed = 1.4f;      ///< UNITS: m/s: the walk that Input::stroll asks for (the walk clip's own pace)
        float groundAccel = 36.0f;     ///< UNITS: m/s^2 toward the wished speed on the ground (4.4 m/s in about 0.12 s)
        float groundDecel = 60.0f;     ///< UNITS: m/s^2 when the keys are let go or point back (a stop in about 0.07 s)
        // UNITS: m/s^2 of steering in the air (a jump is committed: a third of the ground)
        float airAccel = 12.0f;
        // UNITS: m/s: the most speed the body keeps in the air (a sprint of 6.7 m/s is 4.6 in the air). With the jump's
        // 0.63 s this is what sets the furthest gap (docs/DESIGN.md 11).
        float airSpeedMax = 4.6f;
        float gravity = 27.5f;          ///< UNITS: m/s^2 while rising (the top after sqrt(2h / g) = 0.33 s for 1.5 m)
        float fallGravityScale = 1.25f; ///< gravity is this many times stronger while the body falls (1.2 .. 1.6)
        float jumpHeight = 1.5f;        ///< UNITS: metres that the feet rise in the jump (one height)
        float stepHeight = 0.45f;       ///< UNITS: metres the body walks up without a jump (0 .. 0.6; 0: no step)
        float clamberHeight = 2.0f;     ///< UNITS: metres of the highest ledge that is clambered onto (0: none)
        float clamberSeconds = 0.6f;    ///< UNITS: seconds a clamber takes
        float gripHeight = 3.0f;        ///< UNITS: metres of the highest grip that a jump catches (0: none)
        float gripSeconds = 1.1f;       ///< UNITS: seconds from the catch to standing on the top
    };

    struct Input
    {
        float moveForward = 0.0f; ///< -1 .. +1
        float moveRight = 0.0f;   ///< -1 .. +1
        bool jumpPressed = false; ///< true for the frame in which the key went down
        bool sprint = false;      ///< optional, enabled by the town runtime only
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
    // UNITS: m/s; round the top (|vy| below this) the gravity is eased from the rise's to the fall's: a round arc
    static constexpr float kApexBlend = 1.2f;
    static constexpr float kSoftDrop = 2.6f; // UNITS: metres; a longer fall costs a recovery (a full jump is 1.5 m)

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
        m_s.groundDecel = Clamp(Finite(settings.groundDecel, defaults.groundDecel), 1.0f, 1000.0f);
        m_s.airAccel = Clamp(Finite(settings.airAccel, defaults.airAccel), 0.0f, 1000.0f);
        m_s.airSpeedMax = Clamp(Finite(settings.airSpeedMax, defaults.airSpeedMax), 1.0f, 20.0f);
        m_s.gravity = Clamp(Finite(settings.gravity, defaults.gravity), 1.0f, 100.0f);
        m_s.fallGravityScale = Clamp(Finite(settings.fallGravityScale, defaults.fallGravityScale), 1.0f, 4.0f);
        m_s.jumpHeight = Clamp(Finite(settings.jumpHeight, defaults.jumpHeight), 0.0f, 5.0f);
        m_s.stepHeight = Clamp(Finite(settings.stepHeight, defaults.stepHeight), 0.0f, 0.6f);
        m_s.clamberHeight = Clamp(Finite(settings.clamberHeight, defaults.clamberHeight), 0.0f, 2.4f);
        m_s.clamberSeconds = Clamp(Finite(settings.clamberSeconds, defaults.clamberSeconds), 0.2f, 2.0f);
        m_s.gripHeight = Clamp(Finite(settings.gripHeight, defaults.gripHeight), 0.0f, 3.2f);
        m_s.gripSeconds = Clamp(Finite(settings.gripSeconds, defaults.gripSeconds), 0.4f, 3.0f);
    }

    const Settings& GetSettings() const
    {
        return m_s;
    }

    /// The town of the model in both moments, with the circle of the lantern (BORROWS; null: none, the default).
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
    /// was held. The puzzle reads it to know whether the body pushes against the block.
    Vec3 WishDirection() const
    {
        return m_wish;
    }

    bool Jumping() const
    {
        return m_jumping && !m_grounded;
    }

    /// True while the body pulls itself up onto a ledge (the town session keeps TAB waiting until it is over).
    bool Clambering() const
    {
        return m_clamber > 0.0f;
    }

    /// True while the body hangs under a grip that it caught (the first part of a grip climb, see Grip).
    bool Hanging() const
    {
        if (!(m_clamber > 0.0f) || !m_clGrip)
        {
            return false;
        }
        const float t = 1.0f - m_clamber / m_clamberTotal;
        return t >= kHangFrom && t < kPullFrom;
    }

    /// 0 .. 1: how heavily the body has just landed; 1 right after a long fall, falling to 0 in about 0.3 s. Drawn only
    /// (the figure bends its knees, the camera dips): the body itself does not read it.
    float LandWeight() const
    {
        return m_landWeight;
    }

    /// 1 .. 0 over 0.14 s after the feet left the ground by a jump (0 otherwise): the figure pushes off with straight
    /// legs and then draws them up. Drawn only.
    float Launch() const
    {
        if (!m_jumping || m_grounded)
        {
            return 0.0f;
        }
        const float t = 1.0f - m_airSeconds / kLaunchSeconds;
        return t > 0.0f ? t : 0.0f;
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

    /// True once after a jump has ended on something solid; `peak` is how high the feet rose above the take-off point.
    bool ConsumeLanding(float& peak)
    {
        if (!m_landed)
        {
            return false;
        }
        m_landed = false;
        peak = m_lastPeak;
        return true;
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
    /// walking). layer: 0 = A, 1 = B, the moment whose solid the body meets.
    void Update(const Input& input, const Vec3& lookForward, int layer, float dtSeconds)
    {
        m_respawned = false;
        if (!(dtSeconds > 0.0f) || !std::isfinite(dtSeconds))
        {
            return;
        }
        const float dt = dtSeconds > kMaxFrameSeconds ? kMaxFrameSeconds : dtSeconds;
        if (layer != m_lastLayer)
        {
            // a switch: a floor that went away with the moment gives no late jump (only one that was walked off does)
            m_coyote = m_lastLayer >= 0 ? 0.0f : m_coyote;
            m_lastLayer = layer;
        }

        if (input.jumpPressed)
        {
            m_jumpBuffer = kJumpBufferSeconds;
        }
        m_landWeight = m_landWeight > dt / kLandWeightSeconds ? m_landWeight - dt / kLandWeightSeconds : 0.0f;
        m_recover = m_recover > dt ? m_recover - dt : 0.0f;

        // ---- the wish: a speed on the ground from the keys and from where the camera looks
        float wishX = 0.0f;
        float wishZ = 0.0f;
        m_wish = {};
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
            const float speed = pace * (m_recover > 0.0f ? kRecoverSpeed : 1.0f);
            wishX = dirX * speed;
            wishZ = dirZ * speed;
        }

        // ---- cut the frame into steps that move the body by less than a part of the radius
        const float jumpSpeed = m_s.jumpHeight > 0.0f ? std::sqrt(2.0f * m_s.gravity * m_s.jumpHeight) : 0.0f;
        float fastest = m_s.walkSpeed > jumpSpeed ? m_s.walkSpeed : jumpSpeed;
        if (input.sprint || WalkSpeedNow() > m_s.walkSpeed)
        {
            const float lateral = (std::max)(WalkSpeedNow(), m_s.walkSpeed * m_s.sprintMultiplier);
            fastest = (std::max)(fastest, lateral);
        }
        const float falling = std::fabs(m_vy) + m_s.gravity * m_s.fallGravityScale * dt;
        fastest = falling > fastest ? falling : fastest;
        int steps = static_cast<int>(std::ceil(fastest * dt / (m_s.radius * 0.7f)));
        steps = steps < 1 ? 1 : (steps > kMaxSteps ? kMaxSteps : steps);
        const float h = dt / static_cast<float>(steps);
        for (int i = 0; i < steps && !m_respawned; ++i)
        {
            Step(h, wishX, wishZ, jumpSpeed, layer);
        }
        // the shown body follows the solid one (Shown); never more than a step behind
        m_shown = Clamp(m_shown * std::exp(-dt / kShownSeconds), -m_s.stepHeight, m_s.stepHeight);
        m_shown = std::fabs(m_shown) < 1.0e-4f ? 0.0f : m_shown;
        UpdateLandingSoon(layer);
    }

  private:
    static constexpr float kMaxFrameSeconds = 0.1f;
    static constexpr float kMaxFallSpeed = 40.0f; // UNITS: metres per second
    static constexpr float kCoyoteSeconds = 0.08f;
    static constexpr float kJumpBufferSeconds = 0.12f;
    static constexpr float kLandWeightSeconds = 0.30f; // UNITS: seconds for LandWeight to fall from 1 to 0
    static constexpr float kLaunchSeconds = 0.14f;     // UNITS: seconds of the push-off pose after a jump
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
    // in the air a body that is slower than its wish speeds up this much faster than it bends
    static constexpr float kAirBuildFactor = 2.0f;
    static constexpr float kProbe = 0.03f; // UNITS: metres, how far below the feet the ground is looked for
    static constexpr float kFallBelow =
        -21.0f;                              // UNITS: metres: lower than any ground a body can reach (the sea is at -8)
    static constexpr float kTouch = 1.0e-5f; // UNITS: metres: a push of less than this counts as no contact
    static constexpr float kMinAirSeconds = 0.05f; // a jump cannot end in the first 0.05 s
    static constexpr float kImpactMin = 2.0f;      // UNITS: metres per second; a softer landing is not reported
    static constexpr int kMaxSteps = 32;
    static constexpr int kBalls = 3;
    static constexpr float kClamberFit = 0.02f;       // UNITS: metres: a ball of the body at the top is pushed no more than this (else it does not fit there)
    static constexpr float kClamberDepth = 0.5f;      // UNITS: metres: the top of a ledge is at least this deep
    static constexpr float kClamberReach = 0.9f;      // UNITS: metres past the front of the foot where the top is looked for
    static constexpr float kClamberLook = 0.1f;       // UNITS: metres between two looks for the top
    static constexpr float kClamberSpeed = 1.5f;      // UNITS: m/s: the body walks into the ledge at least this fast
    static constexpr float kClamberLevelOver = 0.3f;  // UNITS: metres: the top is level (within kClamberLevel) over this
    static constexpr float kClamberLevel = 0.05f;     // UNITS: metres: about 10 degrees; a pitched roof is steeper
    static constexpr float kClamberInto = 0.6f;       // the part of the walk that goes into the wall, at least
    static constexpr float kGripReach = 0.4f;         // UNITS: metres in plan from the edge that was found to a grip line
    static constexpr float kHangDrop = 2.0f;          // UNITS: metres from the top down to the feet of a body that hangs
    static constexpr float kHangFrom = 0.2f;          // the parts of a grip climb: rising to hang until this,
    static constexpr float kPullFrom = 0.4f;          //   hanging until this, then the pull up (and over from kOverFrom)
    static constexpr float kOverFrom = 0.7f;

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
        m_coyote = 0.0f;
        m_jumpBuffer = 0.0f;
        m_jumping = false;
        m_airSeconds = 0.0f;
        m_wish = {};
        m_impactPending = false;
        m_recover = 0.0f;
        m_landWeight = 0.0f;
        m_landingSoon = 0.0f;
        m_airPeak = m_feet.y;
        m_lip = false;
        m_shown = 0.0f;
        m_clamber = 0.0f;
        m_clGrip = false;
    }
    /// How near the ground is, while the body falls: the floor below the feet (the same solid that the body meets) and
    /// the speed of the fall give the time to the contact.
    void UpdateLandingSoon(int layer)
    {
        m_landingSoon = 0.0f;
        if (m_grounded || m_vy >= -0.5f || m_town == nullptr || (layer != 0 && layer != 1))
        {
            return;
        }
        float floorY = 0.0f;
        if (!m_town->FloorAt(m_feet.x, m_feet.z, m_feet.y + 0.05f, m_feet.y - 3.0f, layer, floorY))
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

    /// The ball at `centre`, pushed out of the solid of `layer`.
    BallResult ResolveBall(const Vec3& centre, int layer) const
    {
        BallResult r;
        r.position = centre;
        if (m_town != nullptr && m_town->PushOut(r.position, m_s.radius, layer) > kTouch)
        {
            r.pushed = true;
        }
        return r;
    }

    /// Adds to the wall push the part of the push on the ball at `centre` that comes from walls and from slopes too
    /// steep to stand on. Each contact is asked on its own (Moments::WallPush), so that a floor and a wall touched
    /// together are told apart.
    void AddWallPush(const Vec3& centre, int layer)
    {
        if (m_town != nullptr)
        {
            m_town->WallPush(centre, m_s.radius, layer, kGroundFacing, m_wallX, m_wallZ);
        }
    }

    /// Pushes the three balls out of the solids of `layer`; each push moves the whole body. A few rounds, because a
    /// push of one ball can put another one into something. `wall`: add the wall part of every push to m_wallX /
    /// m_wallZ. `upright` (a body on the ground, not in the air): ground (a push that faces up by at least
    /// kGroundFacing) pushes straight up, by depth / n.y: that is the height that takes a ball of depth `depth` along
    /// the normal n out of a plane, with no move along the slope. A push along n would move the feet down the slope by
    /// depth * n.y * sin(angle) every step (a standing body slid). A wall or a slope that is too steep still pushes
    /// along its normal (a slide). A body in the air always takes the push along the normal: it lands as before, and
    /// the round edge of a ledge it only grazes still pushes it off (the reach of the jump, tests/reach.h).
    void ResolveBody(int layer, bool wall, bool upright)
    {
        for (int round = 0; round < 8; ++round)
        {
            bool any = false;
            for (int i = 0; i < kBalls; ++i)
            {
                const Vec3 centre = BallCentre(m_feet, i);
                const BallResult r = ResolveBall(centre, layer);
                if (r.pushed)
                {
                    if (wall)
                    {
                        AddWallPush(centre, layer);
                    }
                    const float px = r.position.x - centre.x;
                    const float py = r.position.y - centre.y;
                    const float pz = r.position.z - centre.z;
                    const float depth2 = px * px + py * py + pz * pz;
                    if (upright && py > 0.0f && py * py > kGroundFacing * kGroundFacing * depth2)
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

    /// True when something solid is just below the feet and faces up.
    bool StandsOnSomething(int layer) const
    {
        Vec3 lowered = m_feet;
        lowered.y -= kProbe;
        const Vec3 centre = BallCentre(lowered, 0);
        const BallResult r = ResolveBall(centre, layer);
        if (!r.pushed)
        {
            return false;
        }
        const float dx = r.position.x - centre.x;
        const float dy = r.position.y - centre.y;
        const float dz = r.position.z - centre.z;
        const float length = std::sqrt(dx * dx + dy * dy + dz * dz);
        return dy > 0.005f && dy > kGroundFacing * length;
    }

    /// Keeps a body that stood in the last step on the ground when the ground dropped away by at most the reach of the
    /// snap (kSnapDown, or the step height when it is more): the feet are lowered straight down in small steps until
    /// the probe finds ground that faces up, then settled on it. When there is no such ground within the reach, nothing
    /// changes (an edge: the body falls).
    bool SnapToGround(int layer)
    {
        const Vec3 before = m_feet;
        const float reach = m_s.stepHeight > kSnapDown ? m_s.stepHeight : kSnapDown;
        for (float down = kSnapStep; down <= reach + 1.0e-4f; down += kSnapStep)
        {
            m_feet.y = before.y - down;
            if (StandsOnSomething(layer))
            {
                ResolveBody(layer, false, true); // settle on it: the probe found it a few centimetres below
                if (StandsOnSomething(layer) && m_feet.y < before.y)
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
    bool StepUp(const Vec3& start, float dx, float dz, int layer)
    {
        const float along = std::sqrt(dx * dx + dz * dz);
        if (!(m_s.stepHeight > 0.0f) || along < 1.0e-5f || m_town == nullptr)
        {
            return false;
        }
        const float ux = dx / along;
        const float uz = dz / along;
        const Vec3 blocked = m_feet;
        const float made = (blocked.x - start.x) * ux + (blocked.z - start.z) * uz; // what the plain move made of it
        // a step and not a ramp: the ground under the front half of the foot is still at the level of the feet ...
        float under = 0.0f;
        const float nearX = start.x + ux * m_s.radius * 0.6f;
        const float nearZ = start.z + uz * m_s.radius * 0.6f;
        if (m_town->FloorAt(nearX, nearZ, start.y + m_s.stepHeight, start.y - 0.3f, layer, under) &&
            under > start.y + kLipFlat)
        {
            return false;
        }
        // ... and past the front of the foot there is a level floor within the step: the nearest one (one step at a
        // time: a tread narrower than the foot is looked for half a tread further on)
        float lip = -1.0e9f;
        for (int k = 0; k < kLipLooks && lip < -1.0e8f; ++k)
        {
            const float reach = m_s.radius + along + kLipProbe + kLipSpacing * static_cast<float>(k);
            const float px = start.x + ux * reach;
            const float pz = start.z + uz * reach;
            float y = 0.0f;
            float ahead = 0.0f;
            if (m_town->FloorAt(px, pz, start.y + m_s.stepHeight, start.y + kLipFlat, layer, y) &&
                m_town->FloorAt(px + ux * kLipProbe, pz + uz * kLipProbe, y + kLipLevel, y - kLipLevel, layer, ahead))
            {
                lip = y; // (a floor that is not level over kLipProbe is a slope too steep to be a step: a roof, a bank)
            }
        }
        if (lip < -1.0e8f || !RiserBetween(start, ux, uz, along, lip, layer))
        {
            return false;
        }
        m_feet = {start.x, lip + 0.002f, start.z};
        const float raised = m_feet.y;
        ResolveBody(layer, false, true);
        if (m_feet.y < raised - 0.01f)
        {
            m_feet = blocked; // no room over the step
            return false;
        }
        m_feet.x += dx;
        m_feet.z += dz;
        ResolveBody(layer, false, true);
        const float gained = (m_feet.x - start.x) * ux + (m_feet.z - start.z) * uz;
        const float wanted = made + 0.25f * along < 0.95f * along ? made + 0.25f * along : 0.95f * along;
        if (m_feet.y < start.y + 0.01f || gained < wanted) // further than the plain move, or nearly all the way
        {
            m_feet = blocked;
            return false;
        }
        m_lip = true;
        m_lipX = ux;
        m_lipZ = uz;
        m_lipY = lip;
        return true;
    }

    /// True when the ground between the front of the foot and the floor of a step rises somewhere by a riser (more than
    /// kRiserRise over kRiserSpacing: steeper than 45 degrees), and not by a slope: a ramp of the town is at most 32.
    bool RiserBetween(const Vec3& start, float ux, float uz, float along, float lip, int layer) const
    {
        float last = start.y;
        const float farthest = m_s.radius + along + kLipProbe + kLipSpacing * static_cast<float>(kLipLooks - 1);
        for (float d = m_s.radius * 0.6f; d <= farthest + 1.0e-4f; d += kRiserSpacing)
        {
            float y = 0.0f;
            if (!m_town->FloorAt(start.x + ux * d, start.z + uz * d, lip + 0.01f, start.y - 0.3f, layer, y))
            {
                continue;
            }
            if (y - last > kRiserRise)
            {
                return true;
            }
            last = y;
        }
        return false;
    }

    /// While the body is on the lip of a step that it went up (StepUp), its round foot does not yet touch the floor of
    /// the step: it is held at the height of that floor for as long as the floor is under the front of its foot or
    /// where StepUp looked for it (a stair with treads narrower than the foot is held along the noses of its steps).
    /// Ends (false) when the foot stands by itself or the floor is no longer there.
    bool HoldOnLip(int layer)
    {
        if (!m_lip || m_town == nullptr)
        {
            return false;
        }
        bool found = false;
        for (int k = 0; k < kLipLooks + 2 && !found; ++k)
        {
            const float d = k < 2 ? m_s.radius * 0.5f * static_cast<float>(k + 1)
                                  : m_s.radius + kLipProbe + kLipSpacing * static_cast<float>(k - 2);
            float y = 0.0f;
            const float x = m_feet.x + m_lipX * d;
            const float z = m_feet.z + m_lipZ * d;
            found = m_town->FloorAt(x, z, m_lipY + kLipLevel, m_lipY - kLipLevel, layer, y);
        }
        if (!found || m_feet.y > m_lipY + kLipLevel)
        {
            m_lip = false; // the floor of the step is behind it, or it is above it: it stands or falls by itself
            return false;
        }
        m_feet.y = m_lipY; // held at the height of the step it went up, never higher (a hold cannot climb a ramp)
        m_vy = 0.0f;
        return true;
    }

    /// Moves the speed on the ground toward (targetX, targetZ) by at most the acceleration of this moment. In the air
    /// the target gives only the direction (and the speed, when it is more than the body has): the body keeps its
    /// speed, up to airSpeedMax, and the keys bend it.
    void Steer(float targetX, float targetZ, float h)
    {
        float accel = m_s.airAccel;
        if (m_grounded)
        {
            const bool wantsToMove = targetX * targetX + targetZ * targetZ > 1.0e-6f;
            const bool goesOn = targetX * m_moveX + targetZ * m_moveZ >= 0.0f;
            accel = (wantsToMove && goesOn) ? m_s.groundAccel : m_s.groundDecel;
        }
        else
        {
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
                // no key: the body keeps going, with a little drag
                if (cur > 1.0e-4f)
                {
                    const float to = (std::max)(0.0f, cur - kAirDrag * h);
                    m_moveX *= to / cur;
                    m_moveZ *= to / cur;
                }
                return;
            }
            // the keys give the direction; the speed that the body has is kept (or raised to the wish)
            const float keep = cur > tgt ? cur : tgt;
            const float aimX = targetX / tgt * keep;
            const float aimZ = targetZ / tgt * keep;
            // a jump from a stand still has to get somewhere: while the body is slower than the wish and the wish does
            // not turn it round, it builds speed twice as fast as it bends
            const float along = aimX * m_moveX + aimZ * m_moveZ;
            if (tgt > 1.1f * cur && (cur < 1.0f || along > 0.85f * cur * keep))
            {
                accel = m_s.airAccel * kAirBuildFactor;
            }
            targetX = aimX;
            targetZ = aimZ;
        }
        const float dx = targetX - m_moveX;
        const float dz = targetZ - m_moveZ;
        const float gap = std::sqrt(dx * dx + dz * dz);
        const float most = accel * h;
        if (gap <= most || gap < 1.0e-6f)
        {
            m_moveX = targetX;
            m_moveZ = targetZ;
            return;
        }
        m_moveX += dx * (most / gap);
        m_moveZ += dz * (most / gap);
    }
    /// The clamber (see Clamber in the header). `start` is where the body stood at the beginning of this step (for a
    /// grip: under it, at the height where the jump began), (ux, uz) the direction it walks in. `grip`: only a marked
    /// ledge up to gripHeight (see Grip). True when a clamber began.
    bool TryClamber(const Vec3& start, float ux, float uz, int layer, bool grip = false)
    {
        const float most = grip ? m_s.gripHeight : m_s.clamberHeight;
        if (!(most > m_s.stepHeight + 0.05f) || m_town == nullptr)
        {
            return false;
        }
        const float low = start.y + m_s.stepHeight + 0.04f;
        const float high = start.y + most + 0.01f;
        float top = 0.0f;
        float at = 0.0f;
        bool found = false;
        for (float d = m_s.radius + 0.05f; d <= m_s.radius + kClamberReach && !found; d += kClamberLook)
        {
            float y = 0.0f;
            float ahead = 0.0f;
            const float px = start.x + ux * d;
            const float pz = start.z + uz * d;
            if (m_town->FloorAt(px, pz, high, low, layer, y) &&
                m_town->FloorAt(px + ux * kClamberLevelOver, pz + uz * kClamberLevelOver, y + kClamberLevel, y - kClamberLevel,
                                layer, ahead))
            {
                top = y; // (a floor that is not level over kClamberLevelOver is a slope: a roof is no ledge)
                at = d;
                found = true;
            }
        }
        Vec3 edge{};
        if (!found || (grip && !m_town->GripAt(start.x + ux * at, top, start.z + uz * at, layer, kGripReach, 0.1f, &edge) &&
                       !m_town->GripAt(start.x, top, start.z, layer, kGripReach + m_s.radius, 0.1f, &edge)))
        {
            return false;
        }
        // the top is deep enough to stand on, and level
        float deep = 0.0f;
        if (!m_town->FloorAt(start.x + ux * (at + kClamberDepth), start.z + uz * (at + kClamberDepth), top + kLipLevel,
                             top - kLipLevel, layer, deep))
        {
            return false;
        }
        // The whole body goes over the edge: along the way from the face to where it ends up, none of its three balls is pushed by more than
        // a hair. A ceiling too low, and a wall that stands over the top (even a thin one: a ball inside a wall of half a metre is pushed
        // only a little, but on the way into it the ball meets its face) refuse the clamber.
        const Vec3 saved = m_feet;
        const float endAt = at + m_s.radius * 0.6f;
        for (float d = at - m_s.radius; d <= endAt + 1.0e-4f; d += kClamberLook * 0.5f)
        {
            const Vec3 feet{start.x + ux * d, top + 0.002f, start.z + uz * d};
            for (int i = 0; i < kBalls; ++i)
            {
                Vec3 c = BallCentre(feet, i);
                if (m_town->PushOut(c, m_s.radius - 0.03f, layer) > kClamberFit)
                {
                    return false;
                }
            }
        }
        m_feet = {start.x + ux * endAt, top + 0.002f, start.z + uz * endAt};
        ResolveBody(layer, false, false);
        const Vec3 target = m_feet;
        m_feet = saved;
        m_clFrom = m_feet;
        m_clTo = target;
        m_clGrip = grip;
        m_clHang = {edge.x - ux * (m_s.radius + 0.05f), (std::max)(m_feet.y, top - kHangDrop), edge.z - uz * (m_s.radius + 0.05f)};
        m_clamberTotal = grip ? m_s.gripSeconds : m_s.clamberSeconds;
        m_clamber = m_clamberTotal;
        m_moveX = m_moveZ = m_vx = m_vz = m_vy = 0.0f;
        m_grounded = true;
        m_jumping = false;
        m_lip = false;
        return true;
    }

    /// One step of a clamber: up the face first, then over the edge; the last step puts the body on the top.
    void StepClamber(float h)
    {
        m_clamber = m_clamber > h ? m_clamber - h : 0.0f;
        const float t = 1.0f - m_clamber / m_clamberTotal;
        if (m_clGrip)
        {
            // rise to hang just outside the edge, hang, then pull up; over the edge in the last part
            const float rise = Smooth(Clamp(t / kHangFrom, 0.0f, 1.0f));
            const float pull = Smooth(Clamp((t - kPullFrom) / (0.9f - kPullFrom), 0.0f, 1.0f));
            const float over = Smooth(Clamp((t - kOverFrom) / (1.0f - kOverFrom), 0.0f, 1.0f));
            m_feet.y = m_clFrom.y + (m_clHang.y - m_clFrom.y) * rise + (m_clTo.y - m_clHang.y) * pull;
            m_feet.x = m_clFrom.x + (m_clHang.x - m_clFrom.x) * rise + (m_clTo.x - m_clHang.x) * over;
            m_feet.z = m_clFrom.z + (m_clHang.z - m_clFrom.z) * rise + (m_clTo.z - m_clHang.z) * over;
        }
        else
        {
            const float up = Smooth(Clamp(t / 0.65f, 0.0f, 1.0f));
            const float over = Smooth(Clamp((t - 0.45f) / 0.55f, 0.0f, 1.0f));
            m_feet.y = m_clFrom.y + (m_clTo.y - m_clFrom.y) * up;
            m_feet.x = m_clFrom.x + (m_clTo.x - m_clFrom.x) * over;
            m_feet.z = m_clFrom.z + (m_clTo.z - m_clFrom.z) * over;
        }
        if (m_clamber <= 0.0f)
        {
            m_feet = m_clTo;
            m_vy = 0.0f;
            m_grounded = true;
            m_airPeak = m_feet.y;
            m_coyote = kCoyoteSeconds;
        }
    }

    static float Smooth(float x)
    {
        return x * x * (3.0f - 2.0f * x);
    }

    void Step(float h, float wishX, float wishZ, float jumpSpeed, int layer)
    {
        if (m_clamber > 0.0f)
        {
            StepClamber(h);
            return;
        }
        const bool stood = m_grounded;
        bool jumpedNow = false;
        m_coyote = m_coyote > h ? m_coyote - h : 0.0f;
        m_jumpBuffer = m_jumpBuffer > h ? m_jumpBuffer - h : 0.0f;
        if (m_jumpBuffer > 0.0f && m_coyote > 0.0f && jumpSpeed > 0.0f)
        {
            m_vy = jumpSpeed;
            m_jumpBuffer = 0.0f;
            m_coyote = 0.0f;
            m_grounded = false;
            m_jumping = true;
            m_airSeconds = 0.0f;
            m_takeoffY = m_feet.y;
            m_peakY = m_feet.y;
            jumpedNow = true;
        }
        if (m_jumping)
        {
            m_airSeconds += h;
        }

        Steer(wishX, wishZ, h);
        const Vec3 start = m_feet; // the step up tries this step's move again from here (StepUp)
        const float moveDx = (m_moveX + m_vx) * h;
        const float moveDz = (m_moveZ + m_vz) * h;

        // gravity: the average speed of the step, so that a jump of height H rises to H and not a little less.
        // The fall is a little stronger than the rise, and the change is eased in round the top (|vy| < kApexBlend): a
        // round arc
        float g = m_s.gravity;
        {
            const float t = Clamp((kApexBlend - m_vy) / (2.0f * kApexBlend), 0.0f, 1.0f);
            g = m_s.gravity * (1.0f + (m_s.fallGravityScale - 1.0f) * t * t * (3.0f - 2.0f * t));
        }
        float newVy = m_vy - g * h;
        newVy = newVy < -kMaxFallSpeed ? -kMaxFallSpeed : newVy;
        m_feet.x += (m_moveX + m_vx) * h;
        m_feet.z += (m_moveZ + m_vz) * h;
        m_feet.y += 0.5f * (m_vy + newVy) * h;
        m_vy = newVy;
        const float vyBeforeContact = m_vy;

        const Vec3 moved = m_feet;
        m_wallX = 0.0f;
        m_wallZ = 0.0f;
        ResolveBody(layer, true, stood && !jumpedNow); // on the ground: its push is straight up

        // the push points away from what was hit: take the part of the speed that goes into it away (a floor ends a
        // fall, a ceiling ends a rise, a slope turns the fall into a slide)
        const float px = m_feet.x - moved.x;
        const float py = m_feet.y - moved.y;
        const float pz = m_feet.z - moved.z;
        const float push = std::sqrt(px * px + py * py + pz * pz);
        if (push > 1.0e-5f)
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
        // the walk: only the pushes of solids that are not ground (AddWallPush) take the part into them away
        const float keptMoveX = m_moveX;
        const float keptMoveZ = m_moveZ;
        const float wallPush = std::sqrt(m_wallX * m_wallX + m_wallZ * m_wallZ);
        if (wallPush > 1.0e-5f)
        {
            const float hx = m_wallX / wallPush;
            const float hz = m_wallZ / wallPush;
            const float walkInto = m_moveX * hx + m_moveZ * hz;
            if (walkInto < 0.0f)
            {
                m_moveX -= walkInto * hx;
                m_moveZ -= walkInto * hz;
            }
        }
        // a riser, a kerb or a lip that the walk met: up onto it without a jump, and the walk keeps its speed
        const float beforeStep = m_feet.y;
        bool clambered = false;
        if (stood && !jumpedNow && wallPush > 1.0e-5f)
        {
            if (StepUp(start, moveDx, moveDz, layer))
            {
                m_moveX = keptMoveX;
                m_moveZ = keptMoveZ;
                m_vy = 0.0f;
                m_shown -= m_feet.y - beforeStep; // shown where it was: the rise is eased in (Shown)
            }
            else
            {
                // a ledge: the body walks into the wall (not along it, not just touching it) and clambers up
                const float walk = std::sqrt(keptMoveX * keptMoveX + keptMoveZ * keptMoveZ);
                const float intoWall = -(keptMoveX * m_wallX + keptMoveZ * m_wallZ) / (walk * wallPush + 1.0e-9f);
                if (walk > kClamberSpeed && intoWall > kClamberInto)
                {
                    clambered = TryClamber(start, keptMoveX / walk, keptMoveZ / walk, layer);
                }
            }
        }
        else if (!stood && m_jumping && m_s.gripHeight > 0.0f)
        {
            // a grip: a body in a jump that the keys push on reaches for one in front; the height counts from where the jump began
            const float wish = std::sqrt(wishX * wishX + wishZ * wishZ);
            if (wish > kClamberSpeed)
            {
                const Vec3 under{start.x, m_takeoffY, start.z};
                clambered = TryClamber(under, wishX / wish, wishZ / wish, layer, true);
            }
        }
        if (clambered)
        {
            m_feet = m_clFrom; // the clamber carries the body from where it stood (the push of this step is dropped)
            return;
        }
        const bool stands = m_vy <= 0.01f && StandsOnSomething(layer);
        if (stands || jumpedNow)
        {
            m_lip = false;
        }
        m_grounded = stands || (stood && m_vy <= 0.01f && HoldOnLip(layer));
        const float beforeSnap = m_feet.y;
        if (!m_grounded && stood && !jumpedNow && m_vy <= 0.01f && SnapToGround(layer))
        {
            m_shown += beforeSnap - m_feet.y; // a step down is eased too
            m_grounded = true;
            m_vy = 0.0f; // it walked down: no fall speed is gathered, so there is no landing and no dip
        }
        if (m_grounded)
        {
            m_coyote = kCoyoteSeconds;
            m_vx = 0.0f; // standing: the friction of the ground stops a slide
            m_vz = 0.0f;
            if (!stood) // the moment of contact (a body that already stood, or that was snapped down, has no landing)
            {
                const float drop = m_airPeak - m_feet.y;
                m_lastDrop = drop > 0.0f ? drop : 0.0f;
                if (drop > kSoftDrop)
                {
                    const float seconds = kRecoverBase + kRecoverPerMetre * (drop - kSoftDrop);
                    m_recover = seconds < kRecoverMax ? seconds : kRecoverMax;
                }
                if (drop > 0.6f)
                {
                    const float weight = 0.15f + 0.17f * drop;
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
            m_airPeak = m_feet.y;
        }
        else if (m_feet.y > m_airPeak)
        {
            m_airPeak = m_feet.y; // the highest point since the feet left the ground
        }
        if (m_jumping)
        {
            m_peakY = m_feet.y > m_peakY ? m_feet.y : m_peakY;
            if (m_grounded && m_airSeconds > kMinAirSeconds)
            {
                m_lastPeak = m_peakY - m_takeoffY;
                m_landed = true;
                m_jumping = false;
            }
        }
        if (m_feet.y < kFallBelow)
        {
            Respawn();
            m_respawned = true;
        }
    }

    const town::Moments* m_town = nullptr;
    Vec3 m_feet{0.0f, 0.0f, 0.0f};
    Vec3 m_spawn{0.0f, 0.0f, 0.0f};
    Vec3 m_wish{};
    Settings m_s;
    float m_moveX = 0.0f; // UNITS: metres per second, the speed on the ground that comes from the keys
    float m_moveZ = 0.0f;
    float m_wallX = 0.0f; // UNITS: metres, the push of this step from solids that are not ground (AddWallPush)
    float m_wallZ = 0.0f;
    float m_vx = 0.0f; // UNITS: metres per second, the slide on the ground that does not come from the keys
    float m_vy = 0.0f;
    float m_vz = 0.0f;
    float m_coyote = 0.0f;
    int m_lastLayer = -1; ///< the moment of the last Update (a switch takes the coyote time away)
    float m_jumpBuffer = 0.0f;
    float m_airSeconds = 0.0f;
    float m_takeoffY = 0.0f;
    float m_peakY = 0.0f;
    float m_lastPeak = 0.0f;
    float m_impactSpeed = 0.0f;
    float m_airPeak = 0.0f;    // UNITS: metres, the highest the feet have been since they left the ground
    float m_lastDrop = 0.0f;   // UNITS: metres, the fall of the last landing
    float m_recover = 0.0f;    // UNITS: seconds left of the recovery after a long fall
    float m_landWeight = 0.0f; // 0 .. 1, drawn only (LandWeight)
    bool m_grounded = false;
    bool m_lip = false;   // on the lip of a step that it went up (StepUp, HoldOnLip)
    float m_shown = 0.0f; // UNITS: metres the shown body is over the solid one (Shown): eased to 0
    float m_lipX = 0.0f;  // the direction it went up in, on the ground plane
    float m_lipZ = 0.0f;
    float m_lipY = 0.0f;  // UNITS: metres: the height of the floor of that step
    bool m_jumping = false;
    float m_landingSoon = 0.0f; // 0 .. 1, drawn only (LandingSoon)
    bool m_landed = false;
    bool m_impactPending = false;
    bool m_respawned = false;
    float m_clamber = 0.0f;      // UNITS: seconds left of a clamber (0: none)
    float m_clamberTotal = 1.0f; // UNITS: seconds the clamber takes
    Vec3 m_clFrom{};             // where the clamber began and where it ends (the feet)
    Vec3 m_clTo{};
    bool m_clGrip = false; // the clamber is a grip climb (see Grip)
    Vec3 m_clHang{};       // the feet of the body while it hangs: just outside the edge, kHangDrop under its top
};
} // namespace dl
