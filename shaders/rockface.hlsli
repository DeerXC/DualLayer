// rockface.hlsli - the face of the natural rock (docs/DESIGN.md 7.13): the thin beds it is laid down in, the cracks across them, slabs that differ a little in tone, runs of rain and
//                  lichen. models.hlsl ScenePS asks it for the vertices of the kind PAINT_ROCK; knobs.y, z carry the level direction along the face (scene/TownBake.h GivePaint).
// Method:          the blocks (tools/map/island/parts/rockskin.py) are large and few, their fronts plain planes. What is smaller than a metre is painted: lines of the
//                  beds, level but for the dip that the blocks have too, and upright cracks, both broken off here and there, for a line that never ends reads as masonry. A line is a
//                  dark crack with a pale lip under it, so a plane seems to have relief. Rejected: more and smaller blocks, whose fronts looked every way and read as rubble.
// Far away:        a line is never thinner than a pixel, only fainter, and goes out by its own size (PaintSeen); the tones of the slabs stay the longest.
// Plain HLSL that is also C++ through tests/hlsl_shim.h (tests/test_style.cpp, TestRockface): scalars only.
// Needs:           paintwork.hlsli first.
#ifndef DL_ROCKFACE_HLSLI
#define DL_ROCKFACE_HLSLI

#define ROCK_DIP_X 0.05f     // metres that a bed rises to a metre along x and z. KEEP IN SYNC: ROCKSKIN dip of tools/map/island/land.py
#define ROCK_DIP_Z 0.03f
#define ROCK_BED 1.05f       // UNITS: metres: the mean thickness of a painted bed ...
#define ROCK_UNEVEN 0.90f    // ... and how far a line between two is moved by chance, a part of it
#define ROCK_SLAB 3.4f       // UNITS: metres: the mean distance of two upright cracks
#define ROCK_CRACK 0.030f    // UNITS: metres: the width of a crack where it is widest
#define ROCK_CRACK_TONE 0.30f // how much of the colour a crack takes
#define ROCK_LIP 0.10f       // UNITS: metres: the pale lip beside it ...
#define ROCK_LIP_TONE 0.20f  // ... and how much lighter it is
#define ROCK_LAYER_TONE 0.10f // how far apart the darkest and the lightest layer of three beds are, which is what is read of a face in the shade, ...
#define ROCK_BED_TONE 0.07f  // the beds within one, ...
#define ROCK_SLAB_TONE 0.04f // and the slabs: at more of it, a bed crossed by a slab read as a panel stuck on. TUNE
#define ROCK_SLAB_WARM 0.05f // and how much warmer or cooler
#define ROCK_SAG 0.07f       // how much darker a bed is at its foot, where the next one stands out under it
#define ROCK_TURN 0.05f      // how far apart the ways are that the beds look, off the plane of the block: one plane has one light, and read as cardboard beside the cut stones. TUNE
#define ROCK_EDGE 0.09f      // UNITS: metres: the worn edge of a bed over and under a line ...
#define ROCK_EDGE_TURN 0.28f // ... which looks up where the bed ends, down where the next begins
#define ROCK_DARKEST 0.40f   // where the marks meet they do not add up to black, nor to white
#define ROCK_LIGHTEST 1.32f
#define ROCK_SHADE_LIFT 1.42f   // how much lighter the side away from the sun or the moon is, by the light that the pale stone and the sea throw back ...
#define ROCK_SHADE_RELIEF 2.0f  // ... and the power that its tones are raised to: the light there is a third, and so was the step from bed to bed. TUNE: 1 a black mass in the evening
#define ROCK_SHADE_WARM 0.04f   // how much warmer that light is than the sky's, or the shade is a blue sheet
#define ROCK_MEAN 0.004f     // added so that the mean of a face is its own colour (TestRockface), and on a level top, which has no cracks ...
#define ROCK_MEAN_TOP -0.022f // ... but more lichen

// The light of the sky laid on by the brush: a block is read by its faces, so what looks up is pale, a worn edge the palest, an upright face a step under the
// rock's own colour and an underside dark. By the rise of the normal: the tones of an underside, an upright face, an edge of 45 degrees and a top.
#define ROCK_FACE_UNDER 0.62f
#define ROCK_FACE_SIDE 0.92f
#define ROCK_FACE_EDGE 1.30f
#define ROCK_FACE_TOP 1.16f
#define ROCK_FACE_WARM 0.05f // how much warmer a top is than a side

float RockFace(float ny)
{
    const float side = lerp(ROCK_FACE_UNDER, ROCK_FACE_SIDE, smoothstep(-0.55f, -0.10f, ny));
    const float edge = lerp(side, ROCK_FACE_EDGE, smoothstep(0.24f, 0.46f, ny));
    return lerp(edge, ROCK_FACE_TOP, smoothstep(0.80f, 0.93f, ny));
}

// How dark a crack is at `distance` metres from its middle where it is `width` metres wide.
float RockCrack(float distance, float width, float pixel)
{
    const float drawn = max(width, pixel);
    return (width / drawn) * (1.0f - smoothstep(0.35f * drawn, 0.75f * drawn, distance));
}

// How far a block is turned from the sun or the moon, 0 .. 1, by the cosine between them.
float RockAway(float facing)
{
    return 1.0f - smoothstep(-0.55f, -0.05f, facing);
}

// The paint of the rock where the cosine of its block to the sun or the moon is `facing`: as in the light, and on the side turned away lighter, warmer and with
// stronger steps. A face that the light only grazes has none of it: beside the lit ones it read as a glowing edge.
Paint RockShade(Paint o, float facing)
{
    const float shade = RockAway(facing);
    o.tone = lerp(o.tone, ROCK_SHADE_LIFT * pow(o.tone, ROCK_SHADE_RELIEF), shade);
    o.warm += ROCK_SHADE_WARM * shade;
    return o;
}

// How far the line under bed number `bed` is open: one in two is a mere change of tone, another is wide, since lines alike in weight and distance read as courses of a wall.
float RockOpen(float bed)
{
    return smoothstep(0.42f, 0.75f, PaintHash(3.0f * bed + 19.0f));
}

// The paint of the rock at (x, y, z) on a face whose normal rises by `ny`, with the level unit direction (gx, gz) along it; a pixel is `pixel` metres wide. `facing`: as in RockShade.
Paint RockfaceAt(float x, float y, float z, float ny, float gx, float gz, float pixel, float facing)
{
    Paint o;
    o.tone = 1.0f;
    o.warm = 0.0f;
    o.shine = 0.02f;
    o.power = 8.0f;
    o.up = 0.0f;
    o.side = 0.0f;
    const float near = 1.0f - smoothstep(1.0f * PAINT_FAR, 2.0f * PAINT_FAR, pixel);
    const float face = RockFace(ny);
    if (near <= 0.0f)
    {
        o.tone = face;
        return o;
    }
    const float along = x * gx + z * gz;
    const float upright = 1.0f - smoothstep(0.55f, 0.85f, abs(ny));
    // the bed: its number, how far the lines under and over it are
    const float level = (y - ROCK_DIP_X * x - ROCK_DIP_Z * z) / ROCK_BED + 0.22f * PaintNoise(x / 2.4f, y / 3.0f, z / 2.4f);
    float bed = floor(level);
    if (level < bed + ROCK_UNEVEN * (PaintHash(bed) - 0.5f))
    {
        bed -= 1.0f;
    }
    else if (level >= bed + 1.0f + ROCK_UNEVEN * (PaintHash(bed + 1.0f) - 0.5f))
    {
        bed += 1.0f;
    }
    const float under = (level - bed - ROCK_UNEVEN * (PaintHash(bed) - 0.5f)) * ROCK_BED;
    const float over = (bed + 1.0f + ROCK_UNEVEN * (PaintHash(bed + 1.0f) - 0.5f) - level) * ROCK_BED;
    // the slab: a crack runs up through two or three beds, not straight
    const float storey = floor((bed + 0.5f) / 3.0f);
    const float place = along / ROCK_SLAB + 5.3f * PaintHash(storey + 31.0f) + 0.09f * PaintNoise(along / 0.9f, y / 0.42f, 3.0f);
    const float slab = floor(place);
    const float left = 0.36f * PaintHash(slab + 57.0f * storey);
    const float right = 1.0f + 0.36f * PaintHash(slab + 1.0f + 57.0f * storey);
    const float own = place - slab < left ? slab - 1.0f : slab;
    const float beside = min(abs(place - slab - left), abs(place - slab - right)) * ROCK_SLAB;
    // tones: of the slab, of the bed within it, and patches laid on by a wide brush
    o.tone += upright * (ROCK_LAYER_TONE * (PaintHash(storey + 11.0f) - 0.5f) + ROCK_BED_TONE * (PaintHash(bed + 5.0f) - 0.5f) + ROCK_SLAB_TONE * (PaintHash(own + 57.0f * storey + 11.0f) - 0.5f));
    o.tone -= upright * ROCK_SAG * (1.0f - smoothstep(0.0f, 0.35f, under) - 0.28f);
    o.warm += upright * ROCK_SLAB_WARM * (PaintHash(own + 57.0f * storey + 23.0f) - 0.5f);
    // and each its own way to the light
    const float turned = near * upright * PaintSeen(0.5f * ROCK_BED, pixel);
    o.up = turned * ROCK_TURN * (PaintHash(bed + 71.0f) - 0.5f);
    o.side = turned * ROCK_TURN * (PaintHash(bed + 83.0f) - 0.5f);
    const float lit = 1.0f - RockAway(facing); // the brush's patches and the lichen stay in the light: with the wider steps of the shade they were stains
    const float patch = lit * PaintTones(PaintNoise(x / 0.8f, y / 0.55f, z / 0.8f), 0.05f);
    o.tone += near * 0.02f * patch;
    o.warm += near * 0.02f * patch;
    const float seen = PaintSeen(3.0f * ROCK_LIP, pixel) * upright;
    if (seen > 0.0f)
    {
        // where a line is there at all, and how wide
        const float runLow = smoothstep(0.42f, 0.62f, PaintNoise(along / 1.9f, 9.0f * bed, 1.0f)) * RockOpen(bed);
        const float runHigh = smoothstep(0.42f, 0.62f, PaintNoise(along / 1.9f, 9.0f * bed + 9.0f, 1.0f)) * RockOpen(bed + 1.0f);
        const float runUp = smoothstep(0.52f, 0.66f, PaintNoise(y / 1.1f, 7.0f * own, 40.0f + storey));
        const float dark = max(max(runLow * RockCrack(under, ROCK_CRACK * (0.1f + 1.3f * runLow), pixel), runHigh * RockCrack(over, ROCK_CRACK * (0.1f + 1.3f * runHigh), pixel)),
                               0.8f * runUp * RockCrack(beside, ROCK_CRACK, pixel));
        o.tone -= seen * ROCK_CRACK_TONE * dark;
        o.tone += seen * ROCK_LIP_TONE * runHigh * (1.0f - smoothstep(0.4f * ROCK_LIP, ROCK_LIP, over)) * (1.0f - dark); // the worn edge under the crack takes the light
        o.up += seen * ROCK_EDGE_TURN * (runHigh * (1.0f - smoothstep(0.0f, ROCK_EDGE, over)) - runLow * (1.0f - smoothstep(0.0f, ROCK_EDGE, under)));
        // rain runs down from the lines, in places
        const float run = smoothstep(0.62f, 0.72f, PaintNoise(along / 0.13f, y / 2.6f, 17.0f)) * smoothstep(0.48f, 0.66f, PaintNoise(along / 1.7f, y / 6.0f, 23.0f));
        o.tone -= seen * PaintSeen(0.13f, pixel) * 0.04f * run;
    }
    // lichen: pale patches with a ragged edge, more of it on what looks up
    const float ragged = lerp(0.5f, PaintNoise(x / 0.07f, y / 0.07f, z / 0.07f), PaintSeen(0.07f, pixel));
    const float lichen = lit * smoothstep(0.80f, 0.83f, PaintNoise(x / 0.38f + 9.0f, y / 0.38f, z / 0.38f) + 0.18f * ragged + 0.10f * saturate(ny)) * PaintSeen(0.3f, pixel);
    o.tone += near * 0.05f * lichen;
    o.warm += near * 0.045f * lichen;
    o.tone += near * lerp(ROCK_MEAN_TOP, ROCK_MEAN, upright);
    o.tone = min(max(o.tone, ROCK_DARKEST), ROCK_LIGHTEST);
    o = RockShade(o, facing);
    o.tone *= face; // after the shade: raised to its power there, the faces would part into black and white
    o.warm += ROCK_FACE_WARM * (smoothstep(0.24f, 0.93f, ny) - 0.5f);
    return o;
}

#endif
