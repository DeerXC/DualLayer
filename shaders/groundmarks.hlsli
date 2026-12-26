// groundmarks.hlsli - what lies on the bare earth and the sand of the ways, painted (docs/DESIGN.md 7.13): trodden and dusty patches in flat tones, small stones with
//                     a shade under them, and the damp rim where the earth meets the grass. ground.hlsli GroundAlbedo draws it on the kinds earth, sand and lane, and the patches alone, fainter, on the rest.
// Method:             a stone is a cell of a grid in the plan, there or not by its own chance, more of them where a slow noise is high, so they lie in drifts as rain leaves them.
//                     Rejected: more stones of geometry, because a stone of 4 cm is under a pixel a few metres off and shimmers; here it goes out by its own size (PaintSeen).
// Plain HLSL that is also C++ through tests/hlsl_shim.h (tests/test_style.cpp, TestGroundMarks): scalars only.
// Needs:              paintwork.hlsli first.
#ifndef DL_GROUNDMARKS_HLSLI
#define DL_GROUNDMARKS_HLSLI

#define EARTH_BROAD 1.5f        // UNITS: metres: the size of a trodden patch ...
#define EARTH_BROAD_TONE 0.075f // ... and how much lighter or darker it is
#define EARTH_DUST 0.34f        // UNITS: metres: the size of the marks in it ...
#define EARTH_DUST_TONE 0.045f
#define EARTH_STONES 0.17f      // UNITS: metres: a square of the plan that holds at most one stone
#define EARTH_STONE_SHARE 0.34f // the share of the squares with a stone in the middle of a drift
#define EARTH_RIM 0.12f         // UNITS: metres: the width of the damp rim beside the grass ...
#define EARTH_RIM_TONE 0.14f    // ... and how much darker it is at the grass

struct GroundMark
{
    float tone; // what the colour is multiplied by
    float grey; // how far the colour goes to grey: a stone
};

// The large patches and the smaller marks in them that every ground has, so that no wide floor is one flat colour: about 0.
float GroundTones(float x, float z, float pixel)
{
    return EARTH_BROAD_TONE * PaintSeen(EARTH_BROAD, pixel) * PaintTones(PaintNoise(x / EARTH_BROAD, 3.0f, z / EARTH_BROAD), 0.06f) +
           EARTH_DUST_TONE * PaintSeen(EARTH_DUST, pixel) * PaintTones(PaintNoise(x / EARTH_DUST, 11.0f, z / EARTH_DUST), 0.06f);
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
        const float drift = smoothstep(0.35f, 0.70f, PaintNoise(x / 0.9f, 23.0f, z / 0.9f));
        if (chance < EARTH_STONE_SHARE * drift)
        {
            const float own = PaintHash(cu + 157.0f * cv + 9000.0f);
            const float size = 0.13f + 0.17f * own;                         // parts of a square; the shade reaches 0.08 further, and all of it stays in the square
            const float u = x / EARTH_STONES - cu - 0.4f - 0.2f * frac(own * 7.3f);
            const float v = z / EARTH_STONES - cv - 0.4f - 0.2f * frac(own * 13.7f);
            const float turn = 6.2832f * frac(own * 29.3f);
            const float a = u * cos(turn) + v * sin(turn);
            const float b = (v * cos(turn) - u * sin(turn)) * 1.45f;
            const float soft = max(0.02f, pixel / EARTH_STONES);
            const float stone = 1.0f - smoothstep(size - soft, size + soft, sqrt(a * a + b * b));
            const float sa = a - 0.05f * cos(turn);
            const float sb = b + 0.05f * sin(turn);
            const float shade = 1.0f - smoothstep(size - soft, size + 0.03f + soft, sqrt(sa * sa + sb * sb));
            o.tone -= seen * 0.22f * shade * (1.0f - stone);
            o.tone += seen * (0.20f * frac(own * 3.1f) - 0.06f) * stone;
            o.grey = seen * 0.6f * stone;
        }
    }
    return o;
}

#endif
