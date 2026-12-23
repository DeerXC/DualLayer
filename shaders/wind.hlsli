// wind.hlsli - the wind in the plants (docs/DESIGN.md 6.13): where a corner of a plant is at a moment. A pure function of the place and the time: nothing is kept from
//              frame to frame, so the picture and the shadow map agree, a lost device changes nothing and the tests run it (tests/test_plants.cpp).
// Gusts:       a field of noise carried down the wind over the island (WindAt): two plants in one line of the wind take the same gust one after the other.
// Trunk:       the plant bends as an arc of one curvature from its foot (WindArc): the way along the trunk keeps its length and the foot does not move. Rejected: a
//              shift that grows with the height, which stretches a tall plant.
// Storm:       over a fresh wind (WindStorm) a gust does more than bend: the lean grows by WIND_STORM_LEAN and the crown is pressed to its lee side (WindPress), the
//              half that faces the wind flatter, the other drawn out. All of it comes and goes with the gust and asks only for the strength of the wind, so the calm
//              after the storm stands straight.
// Crown:       its masses swing by a few centimetres, each part a little after its neighbour (WindSwing).
// Leaves:      the corners of a card tremble along the normal of the crown (WindFlutter), less with the distance: a tremble under a pixel is only noise.
// Needs:       lighting.hlsli first (CloudNoise). No register, no buffer. KEEP IN SYNC: the limits of src/render/Plants.h (kWind...).
#ifndef DL_WIND_HLSLI
#define DL_WIND_HLSLI

#define WIND_GUST_LONG 16.0f  // UNITS: metres: a gust along the wind ...
#define WIND_GUST_WIDE 26.0f  // ... and across it
#define WIND_GUST_SPEED 7.0f  // UNITS: metres a second: how fast the gusts pass
#define WIND_LULL 0.75f       // the part of the wind that blows between the gusts
#define WIND_LEAN 0.30f       // UNITS: radians: the most the top of a plant turns over in a wind of 1; it goes with the square of the wind, as the push of the air does
#define WIND_STORM_LEAN 0.26f // UNITS: radians: this much more at the top of a gust of the storm
#define WIND_STORM_FROM 0.50f // the wind the storm begins at; it is whole at 1
#define WIND_LEE 0.55f        // the lee half of a crown is drawn out by this part ...
#define WIND_FACE 0.45f       // ... and the half that faces the wind is pressed in by this one
#define WIND_BEAT 4.6f        // the swing of a plant 1 m high (radians a second); a taller one swings slower, by the root of its height, as a pendulum does
#define WIND_SWING 0.100f     // UNITS: metres: the most a part of a crown swings in a wind of 1, along each of the wind and the height
#define WIND_FLUTTER 0.030f   // UNITS: metres: the most a leaf trembles in a wind of 1
#define WIND_NEAR 12.0f       // UNITS: metres from the eye: the tremble is whole ...
#define WIND_FAR 30.0f        // ... and gone

// The wind at the place (x, z) at the time t: WIND_LULL * strength to strength. `heading`: the bearing it runs toward (radians from north, +z, toward east, +x).
float WindAt(float x, float z, float t, float heading, float strength)
{
    const float along = x * sin(heading) + z * cos(heading);
    const float across = x * cos(heading) - z * sin(heading);
    const float gust = CloudNoise((along - WIND_GUST_SPEED * t) / WIND_GUST_LONG, across / WIND_GUST_WIDE);
    return strength * lerp(WIND_LULL, 1.0f, smoothstep(0.25f, 0.75f, gust));
}

// A number of its own for the plant at (x, z), in radians: neighbours do not swing together.
float WindPhase(float x, float z)
{
    return 6.2831853f * frac(x * 0.731f + z * 0.417f);
}

// How much of a storm the wind is: 0 up to WIND_STORM_FROM, 1 at the top of its gusts.
float WindStorm(float wind)
{
    return smoothstep(WIND_STORM_FROM, 1.0f, wind);
}

// The curvature of a plant `height` metres high: x along the wind, y across it. It leans with the wind and swings about that lean, never against the wind; the swing
// across is a quarter. A tall trunk is a thick one, so the angle at the top is the same for every height and the curvature goes with 1 / height.
float2 WindCurve(float wind, float t, float phase, float height)
{
    const float most = (WIND_LEAN * wind * wind + WIND_STORM_LEAN * WindStorm(wind)) / height;
    const float beat = WIND_BEAT / sqrt(height);
    return float2(most * (0.75f + 0.25f * sin(beat * t + phase)), 0.25f * most * sin(0.65f * beat * t + 1.9f * phase));
}

// `p` (metres from the foot, y up) in a crown the wind presses to its lee side: what lies down the wind from the axis goes farther out, what faces the wind comes in. The
// axis and the ground stay, so the trunk and the foot do not move.
float3 WindPress(float3 p, float heading, float wind)
{
    const float along = p.x * sin(heading) + p.z * cos(heading);
    const float push = along * (along > 0.0f ? WIND_LEE : -WIND_FACE) * WindStorm(wind) * smoothstep(0.0f, 0.8f, p.y);
    return float3(p.x + push * sin(heading), p.y, p.z + push * cos(heading));
}

// `p` (metres from the foot, y up) on a plant bent to `curve`: the axis is an arc of a circle that leaves the foot upright, what stands off the axis turns with it.
// What is under the foot stays.
float3 WindArc(float3 p, float heading, float2 curve)
{
    const float bend = sqrt(curve.x * curve.x + curve.y * curve.y);
    if (bend < 1.0e-5f || p.y <= 0.0f)
    {
        return p;
    }
    // the way the plant leans, over x and z
    const float dx = (curve.x * sin(heading) + curve.y * cos(heading)) / bend;
    const float dz = (curve.x * cos(heading) - curve.y * sin(heading)) / bend;
    const float turn = bend * p.y; // UNITS: radians: the arc's angle at this height
    const float halfSine = sin(0.5f * turn);
    const float off = p.x * dx + p.z * dz; // from the axis, along the lean
    const float moved = 2.0f * halfSine * halfSine / bend + off * cos(turn);
    return float3(p.x + (moved - off) * dx, sin(turn) / bend - off * sin(turn), p.z + (moved - off) * dz);
}

// How far the part of a crown at `p` (from the foot) swings: a smooth field over the crown, so a card moves whole. 0 at the ground.
float3 WindSwing(float3 p, float heading, float wind, float t, float phase)
{
    const float held = WIND_SWING * wind * smoothstep(0.0f, 1.5f, p.y);
    const float a = 0.8f * p.x + 0.5f * p.y + phase;
    const float b = 0.8f * p.z - 0.6f * p.y + 1.7f * phase;
    const float s = held * (0.6f * sin(2.3f * t + a) + 0.4f * sin(3.7f * t + b));
    return float3(s * sin(heading), 0.5f * held * sin(2.9f * t + b), s * cos(heading));
}

// How far a corner of a card trembles along its normal, `metres` from the eye.
float WindFlutter(float3 p, float wind, float t, float phase, float metres)
{
    const float held = WIND_FLUTTER * wind * smoothstep(0.0f, 0.5f, p.y) * (1.0f - smoothstep(WIND_NEAR, WIND_FAR, metres));
    return held * (0.6f * sin(7.9f * t + 5.0f * (p.x + p.z) + phase) + 0.4f * sin(11.3f * t + 6.0f * (p.y - p.x)));
}

#endif
