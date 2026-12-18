// seaglow.hlsli - the glowing sea of the clear night (docs/DESIGN.md 6.6): the crests of the small waves and the foam of the shore
//                 glow from inside, a faint layer lies in the water with a few soft sparkles, and the bloom (6.3) gives the halo. The
//                 sea's pixel (water.hlsli WaterPS) adds SeaGlowMask times the set's colour; nothing else runs this code, so the quays,
//                 posts and bridges never glow.
// The parts:      the shore from the distance of the sea from the coast that the map tool bakes (render/ShoreMap.h), so the band
//                 follows the island's outline whatever the camera does; the crests from the fold of four Gerstner waves (SeaFold),
//                 used only as a mask (the surface is not moved); the inner layer from two noises read below the surface along
//                 the view (SeaInnerGlow); the sparkles from rare cells of a coarse grid (SeaSparkles). Each mask is cut into steps
//                 with AAStep, so it reads as flat painted shapes with an edge one pixel soft.
// Why the fold:   a Gerstner wave moves the water toward its crest; where the moved surface is squeezed (the Jacobian of the
//                 move under 1) a crest sharpens, and where it reaches 0 the wave would fold over and break. That is where
//                 foam forms, so the glow sits on the crests and moves with them. Rejected: a crest from the normal maps' slope
//                 (no normal map here) and a crest from screen-space curvature, which shimmers far away.
// Needs:          shaders/lighting.hlsli first (AAStep, Hash21, CloudNoise); scalar arithmetic: tests/test_style.cpp reads it as C++.
#ifndef DL_SEAGLOW_HLSLI
#define DL_SEAGLOW_HLSLI

#define SEA_SHORE_NEAR 1.6f   // UNITS: metres from the coast: the whole glow of the shore reaches about this far
#define SEA_SHORE_FAR 4.5f    // UNITS: metres: the half glow beyond it, its edge moving in and out with the surf
#define SEA_SHORE_PACE 0.7f   // UNITS: radians a second: the surf's breath
#define SEA_HALF 0.45f        // the lower step of every mask (the upper is 1)
#define SEA_FOLD_FROM 0.445f  // the Jacobian under which a crest begins to glow ...
#define SEA_FOLD_SPAN 0.22f   // ... and how much lower it is whole
#define SEA_STEP_LOW 0.25f    // a mask over this is at the lower step ...
#define SEA_STEP_HIGH 0.7f    // ... and over this at the upper
#define SEA_INNER 0.08f       // the faint layer at its brightest, a part of the crests'
#define SEA_OPEN 0.55f        // the part of a crest left on the open sea, past SEA_NEAR of the coast: there only the lower step
#define SEA_NEAR 25.0f        // UNITS: metres from the coast over which the crests fade to that part
#define SEA_GROUP 14.0f       // UNITS: metres: the size of the groups the crests gather in
#define SEA_TORN 0.7f         // how much of a crest the tearing noise may take away
#define SEA_INNER_SIZE 6.0f   // UNITS: metres: the size of its patches
#define SEA_INNER_DEPTH 0.8f  // UNITS: metres under the surface: the first layer; the second lies twice as deep
#define SEA_SPARK_CELL 3.0f   // UNITS: metres: the grid of the sparkles
#define SEA_SPARK_SHARE 0.06f // the part of its cells that hold one
#define SEA_SPARK_RADIUS 0.07f // UNITS: metres: a few pixels across from the quay, never a disc
#define SEA_SPARK_PACE 1.3f   // UNITS: radians a second: how fast one swells and fades

// The waves whose fold makes the crests: x, y the direction (unit), z the length in metres, w the steepness (Q k A of a Gerstner wave,
// the share of a full fold). The steepness sums to under 1, so the sea folds nowhere outright and the crests are only squeezed.
// They run within about 40 degrees of north, toward the town's shore, so their crests line up into short fronts.
static const float4 kSeaFoldWaves[4] = {float4(0.26f, 0.966f, 8.0f, 0.30f), float4(-0.34f, 0.940f, 5.5f, 0.25f),
                                        float4(0.62f, 0.785f, 4.2f, 0.20f), float4(-0.05f, 0.999f, 11.0f, 0.22f)};

// The Jacobian of the Gerstner move at (x, z) metres and t seconds: 1 where the surface is as it was, under 1 where it is squeezed
// toward a crest. The move of a wave is D = -Q A d sin(k d.p - w t), so its derivative along a and b is -Q A k d_a d_b cos(..), and
// J = (1 + Dxx)(1 + Dzz) - Dxz^2. Each wave runs at the pace of deep water (w = sqrt(g k)) and fades where it is shorter than eight
// pixels (`footprint`: metres a pixel), as the waves of the sea do (water.hlsli SeaWave): far away the crests go and the sea is dark.
float SeaFold(float x, float z, float t, float footprint)
{
    float xx = 0.0f;
    float zz = 0.0f;
    float xz = 0.0f;
    for (int i = 0; i < 4; ++i)
    {
        const float4 w = kSeaFoldWaves[i];
        const float k = 6.2831853f / w.z;
        const float phase = (w.x * x + w.y * z) * k - t * sqrt(9.81f * k);
        const float seen = saturate((w.z / max(footprint, 1.0e-4f) - 4.0f) / 4.0f);
        const float squeeze = w.w * seen * cos(phase);
        xx += squeeze * w.x * w.x;
        zz += squeeze * w.y * w.y;
        xz += squeeze * w.x * w.y;
    }
    return (1.0f - xx) * (1.0f - zz) - xz * xz;
}

// How much of a crest the fold makes: 0 where the surface is not squeezed enough, 1 where it nearly folds.
float SeaCrest(float fold)
{
    return saturate((SEA_FOLD_FROM - fold) / SEA_FOLD_SPAN);
}

// The crest `crest` (SeaCrest) at (x, z) torn and gathered: a large noise gathers the crests into groups and thins them between,
// and a small noise stretched along the fronts (east-west, across the waves' run) and drifting with them tears each edge, so a crest
// is a ragged strip of foam and not a smooth oval. Both noises are larger than a few pixels where the crests are seen at all.
float SeaCrestShape(float crest, float x, float z, float t)
{
    const float group = smoothstep(0.3f, 0.7f, CloudNoise(x / SEA_GROUP + 3.0f, (z - t * 0.5f) / SEA_GROUP));
    const float torn = CloudNoise(x / 1.4f + 11.0f, (z - t * 1.5f) / 0.45f);
    return saturate(crest * lerp(0.3f, 1.3f, group) * (1.2f - SEA_TORN * torn)); // a tear only takes away: a calm sea stays dark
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
