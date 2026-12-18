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

// ---- the stamps: where the water is stirred this frame (energy a second, added by the step of seaenergy.hlsl)
#define SEA_LUCK 1.8f          // the spread of a stamp's brightness: exp(SEA_LUCK (sum of four noises - 2)), a log-normal law
#define SEA_LUCK_SIZE 3.0f     // UNITS: metres: the pieces of a crest that share one brightness
#define SEA_PATCH_SIZE 28.0f   // UNITS: metres: the patches of the bloom of the plankton (more light in some, less in others)
#define SEA_PATCH_LOW 0.3f     // the part of the light left in the thinnest patch
#define SEA_SET_SECONDS 10.0f  // UNITS: seconds: the waves of the coast come in sets: a big wave, then smaller ones, over this
#define SEA_SET_SIZE 20.0f     // UNITS: metres: the stretches of the coast that share the moment of a set
#define SEA_SET_LOW 0.3f       // the height of the smallest wave of a set, a part of the biggest's
#define SEA_SET_BREAKS 0.45f   // a wave lower than this part of the biggest runs up the coast whole and stirs no light
#define SEA_BREAK_AT 2.5f      // UNITS: metres from the coast: where the biggest wave breaks (a smaller one nearer the coast) ...
#define SEA_BREAK_SIZE 6.0f    // UNITS: metres: ... moved in and out by a noise of pieces this long along the coast
#define SEA_BREAK_EDGE 0.4f    // UNITS: metres: the soft edge of the line where a wave breaks
#define SEA_PLUNGE 1.5f        // the extra light where the wave plunges, at the line where it breaks ...
#define SEA_PLUNGE_WIDTH 0.8f  // UNITS: metres: ... falling over this toward the coast, where the broken wave runs up as a bore
#define SEA_BREAK_RATE 9.0f    // energy a second in the middle of a breaking crest of the biggest wave
#define SEA_CAP_LENGTH 2.5f    // UNITS: metres: the piece of a swell's crest that may break on the open sea
#define SEA_CAP_SHARE 0.05f    // the part of those pieces that break in a moment of SEA_CAP_SECONDS
#define SEA_CAP_SECONDS 1.0f   // UNITS: seconds: how long a piece breaks
#define SEA_CAP_RATE 2.5f      // energy a second in the middle of a breaking piece: faint
#define SEA_STIR_RADIUS 0.5f   // UNITS: metres: the size of the light round the traveller's feet in the water

// The brightness of a stamp at (x, z) on crest `index`: the exponential of a sum of four value noises (close to a normal law, as a sum
// of a few independent parts is), so the law is log-normal: most stamps are about 1, a few are several times brighter, none is 0. The
// noise is read elsewhere for each crest and changes along a crest over SEA_LUCK_SIZE, so the pieces of one crest differ.
float SeaLuck(float x, float z, float index)
{
    const float u = x / SEA_LUCK_SIZE + index * 7.31f;
    const float v = z / SEA_LUCK_SIZE + index * 3.17f;
    const float sum = CloudNoise(u, v) + CloudNoise(u * 1.7f + 13.1f, v * 1.7f - 5.3f) + CloudNoise(u * 0.6f - 9.7f, v * 0.6f + 21.9f) +
                      CloudNoise(u * 2.3f + 41.3f, v * 2.3f + 2.9f);
    return exp(SEA_LUCK * (sum - 2.0f));
}

// The bloom of the plankton at (x, z), SEA_PATCH_LOW .. 1: large slow patches, so the light gathers in some stretches of the sea.
float SeaPatch(float x, float z)
{
    return lerp(SEA_PATCH_LOW, 1.0f, smoothstep(0.3f, 0.7f, CloudNoise(x / SEA_PATCH_SIZE + 3.7f, z / SEA_PATCH_SIZE - 8.1f)));
}

// The waves of the coast breaking at (x, z), `metres` from the coast, at the time t, energy a second. A crest of the waves of the coast
// (seawaves.hlsli SeaCoastPhase, the waves drawn) breaks once it is nearer the coast than its line of breaking: a big wave of the set
// breaks farther out and brighter, a smaller one nearer the coast, the smallest not at all, and the line moves in and out along the
// coast. The broken crest runs on
// to the coast (the bore) and lights the water it passes; the energy stays behind it and fades, so a lit band follows each breaker.
float SeaBreakers(float x, float z, float metres, float t)
{
    if (metres > SEA_BREAK_AT * 2.0f + SEA_BREAK_EDGE)
    {
        return 0.0f; // past the farthest line of breaking: the waves there are whole
    }
    // the set: the stretch's own moment (a noise of the place), a big wave in the middle of the set, small ones at its ends
    const float moment = t / SEA_SET_SECONDS + 2.0f * CloudNoise(x / SEA_SET_SIZE + 11.0f, z / SEA_SET_SIZE - 4.0f);
    const float set = 0.5f + 0.5f * sin(6.2831853f * moment);
    const float size = lerp(SEA_SET_LOW, 1.0f, set * set);
    const float breaks = smoothstep(SEA_SET_BREAKS - 0.1f, SEA_SET_BREAKS + 0.1f, size);
    const float breakAt = SEA_BREAK_AT * size * (0.5f + CloudNoise(x / SEA_BREAK_SIZE + 3.0f, z / SEA_BREAK_SIZE + 7.0f));
    const float broken = 1.0f - smoothstep(breakAt - SEA_BREAK_EDGE, breakAt + SEA_BREAK_EDGE, metres);
    if (broken <= 0.0f)
    {
        return 0.0f;
    }
    const float turned = 3.1415927f - SeaCoastPhase(metres, t); // the band on the face toward the coast, as SeaCrests draws it
    const float band = SeaCrestBand(turned);
    const float plunge = 1.0f + SEA_PLUNGE * exp(-max(breakAt - metres, 0.0f) / SEA_PLUNGE_WIDTH);
    return SEA_BREAK_RATE * size * breaks * band * broken * plunge * SeaLuck(x, z, SeaCrestIndex(turned));
}

// A rare crest of the swell breaking on the open sea at (x, z), `metres` from the coast, at the time t: the swell of `height`, `length`
// and `heading` (seawaves.hlsli SeaWaveOf), energy a second. The crest is cut into pieces SEA_CAP_LENGTH long along its front; in each
// moment of SEA_CAP_SECONDS (each piece's moments begin at a time of its own) a piece breaks by a draw of SEA_CAP_SHARE, and only then.
// Faint, and none where the waves of the coast take over.
float SeaWhitecaps(float x, float z, float metres, float t, float height, float length, float heading)
{
    const float4 w = SeaWaveOf(0, height, length, heading);
    const float phase = SeaPhase(w, x, z, t);
    const float band = SeaCrestBand(phase);
    if (band <= 0.0f)
    {
        return 0.0f;
    }
    const float index = SeaCrestIndex(phase);
    const float along = (w.y * x - w.x * z) / SEA_CAP_LENGTH; // along the front, in pieces
    const float piece = floor(along);
    const float moment = floor(t / SEA_CAP_SECONDS + Hash21(piece, index + 0.5f));
    if (Hash21(piece + moment * 17.0f, index * 3.1f + 1.7f) < 1.0f - SEA_CAP_SHARE)
    {
        return 0.0f;
    }
    const float middle = sin(3.1415927f * (along - piece)); // 0 at the ends of the piece, 1 in its middle
    return SEA_CAP_RATE * band * middle * middle * (1.0f - SeaCoastShare(metres)) * SeaLuck(x, z, index);
}

// Every stamp at (x, z) of the water at rest, `metres` from the coast, at the time t, for the swell of the set: energy a second, in the
// patches of the plankton.
float SeaStamps(float x, float z, float metres, float t, float height, float length, float heading)
{
    return (SeaBreakers(x, z, metres, t) + SeaWhitecaps(x, z, metres, t, height, length, heading)) * SeaPatch(x, z);
}

// The traveller in the water: `energy` (render/SeaEnergy.h SeaStirEnergy) at the feet, falling off as a bell over SEA_STIR_RADIUS;
// (dx, dz) metres from the feet.
float SeaStir(float dx, float dz, float energy)
{
    return energy * exp(-(dx * dx + dz * dz) / (SEA_STIR_RADIUS * SEA_STIR_RADIUS));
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
