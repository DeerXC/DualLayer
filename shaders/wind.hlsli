// wind.hlsli - the wind in the plants (docs/DESIGN.md 6.13): where a corner of a plant is at a moment. A pure function of the place and the time: nothing is kept from
//              frame to frame, so the picture and the shadow map agree, a lost device changes nothing and the tests run it (tests/test_plants.cpp).
// Gusts:       a field of noise carried down the wind over the island (WindGust): two plants in one line of the wind take the same gust one after the other. A gust comes at
//              once and dies away slowly, so where the wind comes from is seen in the order things rise. Between the gusts a light wind sleeps and a storm does not (WindLull).
//              Rejected: gusts a quarter deep in every wind; the grass of the noon trembled about one lean, and no gust was seen to pass.
// One wind:    everything that moves in the open asks this field: the cloth of the town (hanging.hlsli) here, the washing in C++ (src/scene/Wind.h, the same numbers).
// Corners:     the noise takes its corners from whole numbers (WindCorner), so the processor and the GPU have the same gust; the sine of Hash21 differs between them.
// Trunk:       the plant bends as an arc of one curvature (WindArc) from the top of its thick bare trunk (WindTrunk), or from its foot: the way along the trunk keeps its length and the foot does not move. Rejected: a
//              shift that grows with the height, which stretches a tall plant.
// Storm:       over a fresh wind (WindStorm) a gust does more than bend: the lean grows by WIND_STORM_LEAN and the crown is pressed to its lee side (WindPress), the
//              half that faces the wind flatter, the other drawn out. All of it comes and goes with the gust and asks only for the strength of the wind, so the calm
//              after the storm stands straight.
// Crown:       its masses swing by a few centimetres, each part a little after its neighbour (WindSwing).
// Leaves:      the corners of a card tremble along the normal of the crown (WindFlutter), less with the distance: a tremble under a pixel is only noise. In the storm a card
//              goes and turns as one stiff piece (WindCard): the wind is asked at its middle. Rejected: each corner asked for itself, as in the light winds; the press of the
//              storm drew a card out to 1.7 of its length, and its leaves to threads.
// Needs:       nothing. No register, no buffer. KEEP IN SYNC: the limits of src/render/Plants.h (kWind...) and the field of src/scene/Wind.h (tests/test_plants.cpp holds them together).
#ifndef DL_WIND_HLSLI
#define DL_WIND_HLSLI

#define WIND_GUST_LONG 16.0f  // UNITS: metres: a gust along the wind ...
#define WIND_GUST_WIDE 26.0f  // ... and across it
#define WIND_GUST_SPEED 7.0f  // UNITS: metres a second: how fast the gusts pass
#define WIND_LULL 0.75f       // the part of the storm that blows between its gusts ...
#define WIND_LULL_LIGHT 0.25f // ... and of a wind up to WIND_LIGHT
#define WIND_LIGHT 0.45f
#define WIND_CREST 1.35f     // the top of a gust of a wind up to WIND_LIGHT, in parts of the strength, so the mean stays near it; the storm's is 1
#define WIND_FRONT 0.70f      // a gust rises in this part of the time it takes to die away
#define WIND_STREAK_LONG 10.5f // UNITS: metres: the streaks of a gust on grass, along the wind: one in a second and a half; at a second the grass pulses, at half of it it flickers ...
#define WIND_STREAK_WIDE 9.0f  // ... and across it
#define WIND_STREAK 0.85f      // how much of the gust is gone between two of them
#define WIND_LEAN 0.30f       // UNITS: radians: the most the top of a plant turns over in a wind of 1; it goes with the square of the wind, as the push of the air does
#define WIND_STORM_LEAN 0.26f // UNITS: radians: this much more at the top of a gust of the storm
#define WIND_STORM_FROM 0.50f // the wind the storm begins at; it is whole at 1
#define WIND_LEE 0.55f        // the lee half of a crown is drawn out by this part ...
#define WIND_FACE 0.45f       // ... and the half that faces the wind is pressed in by this one
#define WIND_BEAT 4.6f        // the swing of a plant 1 m high (radians a second); a taller one swings slower, by the root of its height, as a pendulum does
#define WIND_SWING 0.100f     // UNITS: metres: the most a part of a crown swings in a wind of 1, along each of the wind and the height
#define WIND_BRANCH 0.15f     // UNITS: metres: a bough swings by so much more in the storm, each in its own time
#define WIND_FLUTTER 0.030f   // UNITS: metres: the most a leaf trembles in a wind of 1
#define WIND_FLAP 0.35f       // UNITS: radians: the most the storm turns a card about its middle, down the wind, each in its own time
#define WIND_TREMBLE 0.09f    // UNITS: radians: ... and it trembles by this much: a corner goes alone no more
#define WIND_WHOLE 4.0f       // a card is one stiff piece from this part of the storm on: 1 / WIND_WHOLE. Under the storm its corners go alone
#define WIND_NEAR 12.0f       // UNITS: metres from the eye: the tremble is whole ...
#define WIND_FAR 30.0f        // ... and gone

// The number of a corner of the noise, 0 .. 1 (a mix of the bits of its two whole numbers).
float WindCorner(float x, float z)
{
    uint h = (uint)(int)x * 0x9E3779B1u + (uint)(int)z * 0x85EBCA77u;
    h = (h ^ (h >> 15u)) * 0x2C1B3C6Du;
    h = (h ^ (h >> 12u)) * 0x297A2D39u;
    return (float)((h ^ (h >> 15u)) & 0xFFFFu) / 65535.0f;
}

// The gust at the place (x, z) at the time t, 0 a lull .. 1 its top. `heading`: the bearing it runs toward (radians from north, +z, toward east, +x).
float WindGust(float x, float z, float t, float heading)
{
    const float along = x * sin(heading) + z * cos(heading);
    const float across = x * cos(heading) - z * sin(heading);
    // the front is bowed: a straight one crosses a slope as a bar
    const float a = (along - WIND_GUST_SPEED * t) / WIND_GUST_LONG + 0.22f * sin(0.19f * across);
    const float b = across / WIND_GUST_WIDE;
    const float ia = floor(a);
    const float ib = floor(b);
    const float side = smoothstep(0.0f, 1.0f, b - ib);
    const float behind = lerp(WindCorner(ia, ib), WindCorner(ia, ib + 1.0f), side);           // what comes next to this place ...
    const float ahead = lerp(WindCorner(ia + 1.0f, ib), WindCorner(ia + 1.0f, ib + 1.0f), side); // ... and what has just passed it
    const float gust = lerp(behind, ahead, smoothstep(behind > ahead ? 1.0f - WIND_FRONT : 0.0f, 1.0f, a - ia));
    return smoothstep(0.35f, 0.75f, gust);
}

// The same gust as grass shows it, 0 .. 1: in streaks across the wind that run with it. A gust is wider than most of the meadows, whose grass would grow light and dark as
// a whole, as under a cloud.
float WindStreaks(float x, float z, float t, float heading)
{
    const float along = x * sin(heading) + z * cos(heading);
    const float across = x * cos(heading) - z * sin(heading);
    const float run = along - WIND_GUST_SPEED * t;
    // no two are as far apart as the next two, or they beat like a clock; a slope is not crossed by straight bars
    const float a = run / WIND_STREAK_LONG + 0.15f * sin(0.37f * run) + 0.5f * sin(0.41f * across) + 0.3f * sin(0.17f * along);
    const float b = across / WIND_STREAK_WIDE + 0.37f * floor(a);
    const float ia = floor(a);
    const float ib = floor(b);
    const float height = WindCorner(ia + 71.0f, ib);           // each streak has a strength of its own ...
    const float next = WindCorner(ia + 71.0f, ib + 1.0f);
    const float tall = lerp(height, next, smoothstep(0.0f, 1.0f, b - ib));
    const float cut = a - ia;                                  // ... a sharp front, a long back and a gap behind it
    const float streak = smoothstep(0.30f, 0.80f, cut) * (1.0f - smoothstep(0.88f, 1.0f, cut)) * (0.40f + 0.60f * tall);
    return WindGust(x, z, t, heading) * (1.0f - WIND_STREAK + WIND_STREAK * streak);
}

// The part of a wind of the given strength that blows between its gusts.
float WindLull(float strength)
{
    return lerp(WIND_LULL_LIGHT, WIND_LULL, smoothstep(WIND_LIGHT, 1.0f, strength));
}

// ... and on the top of a gust.
float WindCrest(float strength)
{
    return lerp(WIND_CREST, 1.0f, smoothstep(WIND_LIGHT, 1.0f, strength));
}

// The wind of the given strength where the gust is `gust`: WindLull to WindCrest times the strength.
float WindOf(float strength, float gust)
{
    return strength * lerp(WindLull(strength), WindCrest(strength), gust);
}

// The wind at the place (x, z) at the time t.
float WindAt(float x, float z, float t, float heading, float strength)
{
    return WindOf(strength, WindGust(x, z, t, heading));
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
// across is a quarter. A tall trunk is a thick one, so the angle at the top is the same for every height and the curvature goes with 1 / height, of what is over the `stiff`
// metres of thick wood at the foot (WindTrunk).
float2 WindCurve(float wind, float t, float phase, float height, float stiff)
{
    const float most = (WIND_LEAN * wind * wind + WIND_STORM_LEAN * WindStorm(wind)) / (height - stiff);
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

// The way a plant bent to `curve` leans, over x and z (unit; 0 where it stands straight).
float2 WindLeanWay(float heading, float2 curve)
{
    const float bend = max(sqrt(curve.x * curve.x + curve.y * curve.y), 1.0e-5f);
    return float2((curve.x * sin(heading) + curve.y * cos(heading)) / bend, (curve.x * cos(heading) - curve.y * sin(heading)) / bend);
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
    const float2 way = WindLeanWay(heading, curve);
    const float turn = bend * p.y; // UNITS: radians: the arc's angle at this height
    const float halfSine = sin(0.5f * turn);
    const float off = p.x * way.x + p.z * way.y; // from the axis, along the lean
    const float moved = 2.0f * halfSine * halfSine / bend + off * cos(turn);
    return float3(p.x + (moved - off) * way.x, sin(turn) / bend - off * sin(turn), p.z + (moved - off) * way.y);
}

// `p` on a plant whose lowest `stiff` metres are wood too thick to bend: the arc begins over them, as upright as they stand.
float3 WindTrunk(float3 p, float heading, float2 curve, float stiff)
{
    const float3 foot = float3(0.0f, stiff, 0.0f);
    return WindArc(p - foot, heading, curve) + foot;
}

// How much of its swing a crown has in a wind: leaves are light, so a light air already moves them well, and the calm between two gusts leaves them stirring; nothing in still air,
// all of it in the storm. Rejected: the wind itself, by which the trees of noon stood still for most of the time.
float WindLively(float wind)
{
    return wind * (2.0f - wind);
}

// How far the part of a crown at `p` (from the foot) swings: a smooth field over the crown, so a card moves whole. 0 at the ground.
float3 WindSwing(float3 p, float heading, float wind, float t, float phase)
{
    const float held = WIND_SWING * WindLively(wind) * smoothstep(0.0f, 1.5f, p.y);
    const float a = 0.8f * p.x + 0.5f * p.y + phase;
    const float b = 0.8f * p.z - 0.6f * p.y + 1.7f * phase;
    const float s = held * (0.6f * sin(2.3f * t + a) + 0.4f * sin(3.7f * t + b));
    return float3(s * sin(heading), 0.5f * held * sin(2.9f * t + b), s * cos(heading));
}

// What the storm adds to the swing: the boughs beat against each other, those half a crown apart in opposite time. `wind`: at the bough and not at the foot, so a gust goes
// through a crown from side to side. Rejected: a stronger swing of the whole, by which a crown slides over the street as one lump.
float3 WindBranch(float3 p, float heading, float wind, float t, float phase)
{
    const float held = WIND_BRANCH * WindStorm(wind) * smoothstep(0.0f, 1.5f, p.y);
    const float a = 1.3f * p.x + 0.8f * p.y + phase;
    const float b = 1.3f * p.z - 1.0f * p.y + 1.7f * phase;
    const float s = held * (0.6f * sin(3.1f * t + a) + 0.4f * sin(4.7f * t + b));
    return float3(s * sin(heading), 0.5f * held * sin(3.7f * t + 0.5f * (a + b)), s * cos(heading));
}

// How far a corner of a card trembles along its normal, `metres` from the eye.
float WindFlutter(float3 p, float wind, float t, float phase, float metres)
{
    const float held = WIND_FLUTTER * WindLively(wind) * smoothstep(0.0f, 0.5f, p.y) * (1.0f - smoothstep(WIND_NEAR, WIND_FAR, metres));
    return held * (0.6f * sin(7.9f * t + 5.0f * (p.x + p.z) + phase) + 0.4f * sin(11.3f * t + 6.0f * (p.y - p.x)));
}

// How much a card is one stiff piece in a wind: not at all in the light winds, whole in the storm, also between its gusts.
float WindWhole(float wind)
{
    return saturate(WIND_WHOLE * WindStorm(wind));
}

// `d` turned by `turn` radians toward the way `way` a plant leans, over: what stands up falls down the wind.
float3 WindTurned(float3 d, float2 way, float turn)
{
    const float off = d.x * way.x + d.z * way.y;
    const float moved = off * cos(turn) + d.y * sin(turn);
    return float3(d.x + (moved - off) * way.x, d.y * cos(turn) - off * sin(turn), d.z + (moved - off) * way.y);
}

// `d`, from the middle of a card whose plane has the normal `face`, with the card turned toward the eye that looks along `look` (both unit): of the cosine between the two it shows the root.
// A card the storm has swung nearly edge on is a comb of lines before the sky; this leaves two in five of them. It goes with the cosine without a step, so no card snaps round.
float3 WindShown(float3 d, float3 face, float3 look)
{
    const float side = dot(face, look) < 0.0f ? -1.0f : 1.0f;
    const float shown = min(abs(dot(face, look)), 1.0f);
    const float3 axis = cross(face, look) * side;
    const float size = length(axis);
    if (size < 1.0e-3f)
    {
        return d;
    }
    const float turn = acos(shown) - acos(sqrt(shown));
    const float3 a = axis * (1.0f / size);
    return d * cos(turn) + cross(a, d) * sin(turn) + a * (dot(a, d) * (1.0f - cos(turn)));
}

// Where the storm puts a corner `d` metres from the middle `middle` (from the foot) of a card whose plane has the normal `face`: the middle goes as the crown does, and `d` turns
// with the arc of the plant, by a flap and a tremble of its own and toward the eye, so it keeps its length. `wind`: at the foot, `there`: at the middle, `curve` and `stiff`: of the plant (WindTrunk),
// `look`: from the eye to the middle.
float3 WindCard(float3 middle, float3 d, float3 face, float3 look, float heading, float wind, float there, float2 curve, float stiff, float t, float phase)
{
    const float3 pressed = WindPress(middle, heading, there);
    const float2 way = WindLeanWay(heading, curve);
    const float beat = 1.3f * (middle.x + middle.z) + 2.0f * middle.y + phase;
    const float flap = WindStorm(there) * (WIND_FLAP * (0.5f + 0.5f * sin(5.1f * t + beat)) + WIND_TREMBLE * sin(11.3f * t + 3.1f * beat));
    const float turn = sqrt(curve.x * curve.x + curve.y * curve.y) * max(pressed.y - stiff, 0.0f) + flap;
    const float metres = length(look);
    const float3 turned = WindShown(WindTurned(d, way, turn), WindTurned(face, way, turn), look * (1.0f / metres));
    const float3 tremble = float3(way.x, 0.0f, way.y) * WindFlutter(middle, wind, t, phase, metres);
    return WindTrunk(pressed, heading, curve, stiff) + turned + tremble + WindSwing(middle, heading, wind, t, phase) + WindBranch(middle, heading, there, t, phase);
}

#endif
