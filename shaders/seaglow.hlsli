// seaglow.hlsli - the glowing sea of the clear night (docs/DESIGN.md 6.6): the crests of the small waves and the foam of the shore
//                 glow from inside, a faint layer lies in the water with a few soft sparkles, and the bloom (6.3) gives the halo. The
//                 sea's pixel (water.hlsli WaterPS) adds SeaGlowMask times the set's colour; nothing else runs this code, so the quays,
//                 posts and bridges never glow.
// The parts:      the shore from the distance of the sea from the coast that the map tool bakes (render/ShoreMap.h), so the band
//                 follows the island's outline whatever the camera does; the crests from the foam of the waves (seawaves.hlsli
//                 SeaCrests: a band past each crest of the swell and of the waves of the coast, cut into arcs), fewer on the open sea;
//                 the inner layer from two noises read below the surface along the view (SeaInnerGlow); the sparkles from rare
//                 cells of a coarse grid (SeaSparkles). Each mask is cut into steps with AAStep, so it reads as flat painted shapes
//                 with an edge one pixel soft.
// Needs:          shaders/lighting.hlsli first (AAStep, Hash21, CloudNoise); scalar arithmetic: tests/test_style.cpp reads it as C++.
#ifndef DL_SEAGLOW_HLSLI
#define DL_SEAGLOW_HLSLI

#define SEA_SHORE_NEAR 1.6f   // UNITS: metres from the coast: the whole glow of the shore reaches about this far
#define SEA_SHORE_FAR 4.5f    // UNITS: metres: the half glow beyond it, its edge moving in and out with the surf
#define SEA_SHORE_PACE 0.7f   // UNITS: radians a second: the surf's breath
#define SEA_HALF 0.45f        // the lower step of every mask (the upper is 1)
#define SEA_STEP_LOW 0.25f    // a mask over this is at the lower step ...
#define SEA_STEP_HIGH 0.7f    // ... and over this at the upper
#define SEA_INNER 0.08f       // the faint layer at its brightest, a part of the crests'
#define SEA_OPEN 0.3f         // the part of a crest left on the open sea, past SEA_NEAR of the coast: there only the lower step
#define SEA_NEAR 25.0f        // UNITS: metres from the coast over which the crests fade to that part
#define SEA_INNER_SIZE 6.0f   // UNITS: metres: the size of its patches
#define SEA_INNER_DEPTH 0.8f  // UNITS: metres under the surface: the first layer; the second lies twice as deep
#define SEA_SPARK_CELL 3.0f   // UNITS: metres: the grid of the sparkles
#define SEA_SPARK_SHARE 0.06f // the part of its cells that hold one
#define SEA_SPARK_RADIUS 0.07f // UNITS: metres: a few pixels across from the quay, never a disc
#define SEA_SPARK_PACE 1.3f   // UNITS: radians a second: how fast one swells and fades

#define SEA_DRIFT 0.15f      // UNITS: metres a second: how fast the lit water drifts along the swell's way (the energy, render/SeaEnergy.h)
#define SEA_SPREAD 4.0f      // UNITS: 1 / seconds: how fast the energy spreads to the neighbouring texels (a soft edge round a stamp)

// The drift of the lit water, metres a second over x and z, along the swell's bearing `heading` (radians from north toward east).
float2 SeaDrift(float heading)
{
    return float2(sin(heading) * SEA_DRIFT, cos(heading) * SEA_DRIFT);
}

// The part of the mean of its neighbours a texel of the energy takes in a frame of `dt` seconds (0 .. 1).
float SeaSpreadPart(float dt)
{
    return saturate(SEA_SPREAD * dt);
}

// How much of a crest is left at `metres` from the coast: all of it at the coast, SEA_OPEN from SEA_NEAR out, so the open sea stays
// dark with few, dimmer crests and the glow gathers toward the island.
float SeaNearShore(float metres)
{
    return lerp(SEA_OPEN, 1.0f, saturate(1.0f - metres / SEA_NEAR));
}

// A mask 0 .. 1 cut into three flat steps (0, SEA_HALF, 1), each edge `width` wide (the change of the mask over a pixel).
float SeaSteps(float m, float width)
{
    return SEA_HALF * AAStep(SEA_STEP_LOW, m, width) + (1.0f - SEA_HALF) * AAStep(SEA_STEP_HIGH, m, width);
}

// The glow of the shore at `metres` from the coast: whole near it, half a little farther, each edge moved by `wobble` (0 .. 1, a slow
// noise of the place) so the bands are no drawn lines, and the far one breathing with the surf. `width` the change of the metres over
// a pixel.
float SeaShoreGlow(float metres, float wobble, float t, float width)
{
    const float surge = 0.5f + 0.5f * sin(t * SEA_SHORE_PACE + wobble * 6.0f);
    const float nearEdge = SEA_SHORE_NEAR * (0.6f + 0.8f * wobble);
    const float farEdge = SEA_SHORE_FAR * (0.7f + 0.6f * wobble) * (0.75f + 0.25f * surge);
    const float whole = 1.0f - AAStep(nearEdge, metres, width);
    const float outer = SEA_HALF * (1.0f - AAStep(farEdge, metres, width));
    return max(whole, outer);
}

// The faint layer inside the water at (x, z), seen along `v` (unit, toward the eye): two noises of large patches read where the view
// ray is SEA_INNER_DEPTH and twice that under the surface. They slide against the surface and each other when the camera moves, which
// reads as depth (parallax, as a layer under glass). Soft, 0 .. 1.
float SeaInnerGlow(float x, float z, float3 v, float t)
{
    const float lean = 1.0f / max(v.y, 0.2f); // metres along the ground a metre down, as a part of v's own
    const float d1 = SEA_INNER_DEPTH;
    const float d2 = SEA_INNER_DEPTH * 2.0f;
    const float n1 = CloudNoise((x - v.x * lean * d1) / SEA_INNER_SIZE + t * 0.03f, (z - v.z * lean * d1) / SEA_INNER_SIZE);
    const float n2 = CloudNoise((x - v.x * lean * d2) / (SEA_INNER_SIZE * 1.7f) + 17.0f, (z - v.z * lean * d2) / (SEA_INNER_SIZE * 1.7f) - t * 0.02f);
    return 0.6f * smoothstep(0.5f, 0.85f, n1) + 0.4f * smoothstep(0.45f, 0.85f, n2);
}

// A few soft sparkles at (x, z): one cell in about sixteen of a grid of SEA_SPARK_CELL metres holds a round spot of SEA_SPARK_RADIUS
// that swells and fades at a pace of its own. Where a spot would be under three pixels across (`footprint` metres a pixel) it is
// left out: far away a spot is a dot, and scattered dots are what the glow must not be.
float SeaSparkles(float x, float z, float t, float footprint)
{
    const float seen = saturate((SEA_SPARK_RADIUS * 2.0f / max(footprint, 1.0e-4f) - 3.0f) / 3.0f);
    if (seen <= 0.0f)
    {
        return 0.0f;
    }
    const float cx = floor(x / SEA_SPARK_CELL);
    const float cz = floor(z / SEA_SPARK_CELL);
    const float pick = Hash21(cx, cz);
    if (pick < 1.0f - SEA_SPARK_SHARE)
    {
        return 0.0f;
    }
    const float sx = (cx + 0.25f + 0.5f * Hash21(cx + 7.0f, cz + 3.0f)) * SEA_SPARK_CELL;
    const float sz = (cz + 0.25f + 0.5f * Hash21(cx + 1.0f, cz + 11.0f)) * SEA_SPARK_CELL;
    const float r = sqrt((x - sx) * (x - sx) + (z - sz) * (z - sz));
    const float pulse = smoothstep(0.2f, 1.0f, 0.5f + 0.5f * sin(t * SEA_SPARK_PACE + pick * 97.0f));
    const float spot = 1.0f - AAStep(SEA_SPARK_RADIUS, r, max(footprint, 1.0e-4f));
    return SEA_HALF * spot * pulse * seen; // at most the lower step: a sparkle is fainter than a crest
}

// The whole mask of the glow: the brighter of the shore and the crests, or the faint layer with its sparkles where neither is.
float SeaGlowMask(float shore, float crest, float inner, float spark)
{
    return max(max(shore, crest), SEA_INNER * inner + spark);
}

#endif
