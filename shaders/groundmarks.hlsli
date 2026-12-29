// groundmarks.hlsli - what lies on the bare earth and the sand of the ways, painted (docs/DESIGN.md 7.13): trodden patches in flat tones with the edges of a brush, the worn middle of a way, small stones with
//                     a shade under them, and the damp rim where the earth meets the grass. ground.hlsli GroundAlbedo draws it on the kinds earth, sand and lane, and the patches alone, fainter, on the rest.
// Method:             a stone is a cell of a grid in the plan, there or not by its own chance, more of them where a slow noise is high, so they lie in drifts as rain leaves them.
//                     Rejected: more stones of geometry, because a stone of 4 cm is under a pixel a few metres off and shimmers; here it goes out by its own size (PaintSeen).
// Plain HLSL that is also C++ through tests/hlsl_shim.h (tests/test_style.cpp, TestGroundMarks): scalars only.
// Needs:              paintwork.hlsli first.
#ifndef DL_GROUNDMARKS_HLSLI
#define DL_GROUNDMARKS_HLSLI

#define EARTH_BROAD 2.2f        // UNITS: metres: the size of a trodden patch ...
#define EARTH_BROAD_TONE 0.095f // ... and how much lighter or darker it is
#define EARTH_STROKE 0.30f      // UNITS: metres: the size of the strokes that break the edges of the patches
#define EARTH_WORN_TONE 0.13f   // how much lighter the worn middle of a way is
#define EARTH_STONES 0.17f      // UNITS: metres: a square of the plan that holds at most one stone
#define EARTH_STONE_SHARE 0.40f // the share of the squares with a stone in the middle of a drift
#define EARTH_RIM 0.24f         // UNITS: metres: the width of the damp rim beside the grass ...
#define EARTH_RIM_TONE 0.20f    // ... and how much darker it is at the grass

struct GroundMark
{
    float tone; // what the colour is multiplied by
    float grey; // how far the colour goes to grey: a stone
};

// The large patches that every ground has, so that no wide floor is one flat colour: about 0. Their edges are broken by strokes and their inside is flat, as on the plaster of
// the houses (paintwork.hlsli PaintWash). Rejected: small marks inside the patches, which read as dirt.
float GroundTones(float x, float z, float pixel)
{
    const float stroke = lerp(0.5f, PaintNoise(x / EARTH_STROKE, 11.0f, z / EARTH_STROKE), PaintSeen(EARTH_STROKE, pixel));
    return EARTH_BROAD_TONE * PaintSeen(EARTH_BROAD, pixel) * PaintWash(PaintNoise(x / EARTH_BROAD, 3.0f, z / EARTH_BROAD), stroke, 0.015f + 0.5f * pixel);
}

// How much of the point is the worn middle of a way, 0 .. 1, from the share `worn` of the texels round it: a crisp edge, broken by the same strokes.
float GroundWorn(float x, float z, float worn, float pixel)
{
    if (worn <= 0.0f)
    {
        return 0.0f;
    }
    const float stroke = lerp(0.5f, PaintNoise(x / EARTH_STROKE, 31.0f, z / EARTH_STROKE), PaintSeen(EARTH_STROKE, pixel));
    const float edge = 0.15f + 0.7f * stroke;
    const float soft = 0.05f + pixel;
    return smoothstep(edge - soft, edge + soft, worn);
}

// The distance of (a, b) from the middle of a stone with five straight sides, no two alike: broken stone, where an oval read as a coin.
float EarthStone(float a, float b)
{
    const float upper = max(max(0.95f * a + 0.31f * b, 1.10f * b), -0.80f * a + 0.65f * b);
    return max(upper, max(-0.75f * a - 0.60f * b, 0.55f * a - 0.90f * b));
}

// The marks of bare earth at (x, z), `inside` metres from the edge of the kind, a pixel `pixel` metres wide.
GroundMark EarthMarks(float x, float z, float inside, float pixel)
{
    GroundMark o;
    o.tone = 1.0f + GroundTones(x, z, pixel);
    o.grey = 0.0f;
    o.tone -= EARTH_RIM_TONE * (1.0f - smoothstep(0.0f, EARTH_RIM, inside));
    const float seen = PaintSeen(0.45f * EARTH_STONES, pixel);
    if (seen > 0.0f)
    {
        const float cu = floor(x / EARTH_STONES);
        const float cv = floor(z / EARTH_STONES);
        const float chance = PaintHash(cu + 157.0f * cv + 4000.0f);
        const float drift = smoothstep(0.52f, 0.72f, PaintNoise(x / 0.9f, 23.0f, z / 0.9f));
        if (chance < EARTH_STONE_SHARE * drift)
        {
            const float own = PaintHash(cu + 157.0f * cv + 9000.0f);
            const float size = 0.06f + 0.18f * own * own;                   // parts of a square, few of them large; the shade reaches 0.08 further, and all of it stays in the square
            const float u = x / EARTH_STONES - cu - 0.4f - 0.2f * frac(own * 7.3f);
            const float v = z / EARTH_STONES - cv - 0.4f - 0.2f * frac(own * 13.7f);
            const float turn = 6.2832f * frac(own * 29.3f);
            const float a = u * cos(turn) + v * sin(turn);
            const float b = (v * cos(turn) - u * sin(turn)) * 1.45f;
            const float soft = max(0.02f, pixel / EARTH_STONES);
            const float stone = 1.0f - smoothstep(size - soft, size + soft, EarthStone(a, b));
            const float shade = 1.0f - smoothstep(size - soft, size + 0.03f + soft, EarthStone(a - 0.07f * cos(turn), b + 0.10f * sin(turn)));
            o.tone -= seen * 0.38f * shade * (1.0f - stone);
            o.tone += seen * (0.20f * frac(own * 3.1f) - 0.06f) * stone;
            o.grey = seen * 0.6f * stone;
        }
    }
    return o;
}

#endif
