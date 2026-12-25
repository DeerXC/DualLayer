#pragma once

// StepPlan.h - where the feet come down on a stair (docs/DESIGN.md 6.7; ARCHITECTURE, Foot IK). Plain maths, tested
//              without a window (tests/test_stepplan.cpp).
// Why:     a gait puts a foot down where its stride ends, which on a stair is as often the nose of a tread or the riser
//          behind it as the middle. A foot corrected after it lands slides or hangs over the edge, so the place is
//          chosen while the foot is still in the air, as a walker looks ahead.
// Method:  the gait says when a foot lands (its phase reaches 0) and how far ahead of the body (`contact`), and the
//          body moves `loop` metres a cycle, so the landing place is known during the whole swing: the body's place
//          plus the metres left plus the contact. From there the nearest place ahead or behind is searched where the
//          heel, the ball and the tip of the shoe stand on one tread (Support). The foot's offset from the clip runs
//          from what it had as it left the ground to what the landing needs along smootherstep of the swing; the
//          landing is fixed in the world for the last part of it and while the foot stands.
// Turned:  a body that turns on the stair, or slides along a wall that it faces, does not go the way it faces: the
//          landing is looked for from where it will be, and no further than the ramp can be walked: the top of a wall
//          beside her is no landing. In a turn the landing is chosen again, and the foot goes the share of the way
//          still left to it that the time gone in the frame is of the time left. (Begun anew in each frame of a turn,
//          the swing went nowhere, and the foot dropped the whole way as it landed.)
//          A foot that stands is left behind to the side by a turn. Over `aside` it slides after her, along its own
//          tread, so that it goes through no edge. Where the tread runs along her way it cannot, and over twice that,
//          or out of the leg's reach, it is given up: the foot IK takes it back to the clip's until its next swing.
// In time: a landing is one that the foot gets to: across at twice the body's pace, up or down at its pace. Late in a swing
//          that leaves places near the foot. (A lower tread chosen in the last frames of a turn took the foot and the hips
//          down a whole riser in one.) What a landing may be and what a standing foot is given up by is one rule (Holds).
// Height:  the body goes up the ramp under the noses and the stair clips are keyed on that ramp (`grade` metres up a
//          metre ahead), so a foot's lift is only what the tread's height differs from the ramp: half a riser at the
//          most.
// Rhythm:  Early() says how far the landings fall short of the treads; the gait's cycle is held back or hurried by it
//          (ClipGait::HoldBack), so after a step or two the strides meet the treads by themselves.
// Space:   the world, left-handed, +Y up; the way ahead is (sin yaw, cos yaw).
#include "render/FootIk.h"
#include "render/SkinClip.h" // Stride

namespace dl
{

struct StepPlanSettings
{
    float search = 0.18f;   ///< UNITS: metres a landing is moved ahead or back at most (over half a tread)
    float heel = 0.13f;     ///< UNITS: metres the heel is behind the ball of the foot
    float tip = 0.06f;      ///< UNITS: metres the tip of the shoe is ahead of it
    float level = 0.02f;    ///< UNITS: metres: heights this near each other are one tread
    float fixedFrom = 0.6f; ///< 0 .. 1 of the swing after which the landing place is not chosen again
    float aside = 0.12f;    ///< UNITS: metres a foot that stands is off the clip's to its side at most: over it, it slides
    float climb = 0.42f;    ///< UNITS: metres: the most a landing is over or under the foot that stands: two treads
    float behind = 0.6f;    ///< UNITS: metres a foot that stands is behind the hips at most: from there on it pulled them down
};

struct StepPlanInput
{
    float feet[3] = {};       ///< the body's feet, on the ramp
    float yaw = 0.0f;         ///< UNITS: radians
    float way[2] = {};        ///< UNITS: metres (x, z) the body moved in this frame; (0, 0): the way it faces
    float cycle = 0.0f;       ///< 0 .. 1, the left foot landing at 0
    Stride stride;
    bool stair = false;       ///< the gait is shown and a stair is under it or ahead
};

/// Moves (x, z) along (dx, dz) by the least metres, at most s.search either way, to where a whole foot stands on one
/// height, given in `y`. Returns the metres (0 where there is no such place, with the height under the ball).
float Support(const FloorProbe& floor, float x, float z, float dx, float dz, float yTop, float yBottom,
              const StepPlanSettings& s, float& y);

class StepPlan
{
public:
    struct Foot
    {
        bool planned = false;
        float x = 0.0f, z = 0.0f; ///< UNITS: metres: the offset from the clip's foot in the world
        float lift = 0.0f;        ///< UNITS: metres the foot is over the clip's
    };
    void SetSettings(const StepPlanSettings& s) { m_s = s; }
    /// `floor`: what a foot stands on (the treads); `ramp`: what the body walks.
    void Update(const StepPlanInput& in, const FloorProbe& floor, const FloorProbe& ramp);
    const Foot& Of(int side) const { return m_foot[side]; }
    /// UNITS: metres the last chosen landing lies ahead of the clip's (below 0: behind it); 0 off a stair.
    float Early() const { return m_early; }

private:
    struct Swing
    {
        float left = 0.0f;    ///< 0 .. 1: the phase it left the ground at
        float last = 0.0f;    ///< the phase of the frame before
        bool stands = false;
        bool met = false;     ///< the other foot has stood since this one left the ground
        float yaw = 0.0f;     ///< UNITS: radians: her heading as the landing was chosen
        bool givenUp = false; ///< it stood too far from her: the foot IK has it until it leaves the ground
        float toGo[3] = {};   ///< UNITS: metres (x, z, up) from `ground` to where it is, once it has landed
        float ground[3] = {}; ///< the place of the ball of the foot in the world, chosen or stood on
    };
    struct Now;
    struct Leg;
    // The steps of Update for the foot k: it stands, or it goes over to its landing.
    void Stand(const Now& now, const Leg& leg, int k);
    void GoOver(const Now& now, const Leg& leg, int k);
    /// Chooses the landing of the foot k: its hip is over (x, z) then, the body at the height `body`.
    /// `leaves`: it leaves the ground in this frame.
    void Land(const Now& now, const Leg& leg, float x, float z, float body, bool leaves, int k);
    /// Slides the place `ground` along its tread, by `most` metres at the most, until it is within `aside` of (x, z) to her side.
    /// Returns how far it is to her right then.
    float FollowAlongTread(const Now& now, float x, float z, float most, float ground[3]) const;
    /// Whether a leg holds a foot that stands `along` metres before the body, `aside` to her right of where the clip has it and
    /// `height` over the body's feet. A landing is chosen by the same rule as a foot is given up by.
    bool Holds(const Now& now, float along, float aside, float height) const;

    StepPlanSettings m_s;
    Foot m_foot[2];
    Swing m_swing[2];
    float m_early = 0.0f;
};

} // namespace dl
