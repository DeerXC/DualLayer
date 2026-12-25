// paintwork.hlsli - what a surface of the town is made of, painted by hand (docs/DESIGN.md 6.2): the sweeps of a brush on plaster, the grain of wood, the
//                   speckle of stone, the courses of a roof, the brush on enamel, the bloom of iron. models.hlsl ScenePS asks it for the vertices that carry
//                   the code of a kind (knobs.x, scene/SceneData.h PaintCode) with the direction of their grain (knobs.y, z, scene/TownBake.h GivePaint).
// Method:           the pattern fills space, as in a block that the surface is cut from, so it goes round a corner without a seam and does not turn with the
//                   normal (a pattern laid on the wall drew rings on what is round). It is stretched along the grain. Rejected: a texture, because a polygon of
//                   the town file has no place on its wall, and because a tile of it is seen to repeat.
// Painted, no blur: a noise is cut into three flat tones (PaintTones); left smooth it looks like the airbrush on a toy.
// Weather:          rain runs and bare patches of plaster stand where the occlusion map is a little dark: under a ledge, at the foot of a wall and in its
//                   corners. The bake has no other mark of a ledge, and this one costs nothing; what has no map stays clean.
// Cost:             two noises a pixel, four more for plaster in the shade of a ledge, no texture; nothing where a pixel is wider than PAINT_FAR, and nothing for a vertex without a kind.
// Plain HLSL that is also C++ through tests/hlsl_shim.h (tests/test_style.cpp, TestPaintwork): scalars only.
#ifndef DL_PAINTWORK_HLSLI
#define DL_PAINTWORK_HLSLI

#define PAINT_CODES 16.0f     // the code of a kind is its number divided by this. KEEP IN SYNC: scene/SceneData.h kPaintCodes
#define PAINT_PLASTER 1       // the one kind that weathers (PaintWeather)
#define PAINT_ROOF 4          // the one kind with a pattern of its own (PaintTiles)
#define PAINT_FAR 0.13f       // UNITS: metres: a pixel this wide on the surface sees no paint
#define PAINT_TILE_WIDE 0.21f // UNITS: metres: a tile of a roof along the eave ...
#define PAINT_TILE_HIGH 0.24f // UNITS: metres: ... and what shows of it up the slope

struct PaintKind
{
    float broad;     // UNITS: metres: the size of the large patches, across the grain
    float broadTone; // how much lighter or darker they are, a part of the colour
    float fine;      // UNITS: metres: the size of the small marks, across the grain
    float fineTone;  // how much lighter or darker they are
    float slim;      // how many times longer than wide both are, along the grain
    float soft;      // how soft the edge of a mark is (0.01 cut, 0.2 washed out)
    float calm;      // 1: the small marks stand only on the light patches, the rest is left calm; 0: everywhere
    float warm;      // how much a light patch leans to yellow and a dark one to blue
    float shine;     // the strength of the highlight ...
    float power;     // ... and how sharp it is
};

// By the number of the kind. KEEP IN SYNC: scene/SceneData.h Paint
static const PaintKind PAINT_KINDS[7] = {
    // broad, tone,   fine,   tone,   slim,  soft,   calm, warm,   shine, power
    {1.00f, 0.000f, 1.000f, 0.000f, 1.0f, 0.100f, 0.0f, 0.000f, 0.04f, 8.0f},   // 0 none
    {0.85f, 0.050f, 0.110f, 0.055f, 3.0f, 0.045f, 1.0f, 0.015f, 0.00f, 8.0f},   // 1 plaster: a wash laid on with a wide brush, without a shine
    {0.45f, 0.045f, 0.050f, 0.050f, 1.5f, 0.080f, 0.0f, 0.012f, 0.02f, 8.0f},   // 2 stone: speckled
    {0.07f, 0.090f, 0.016f, 0.100f, 22.0f, 0.060f, 0.0f, 0.030f, 0.03f, 8.0f},  // 3 wood: bands and lines along the board
    {0.90f, 0.050f, 0.210f, 1.000f, 1.0f, 0.120f, 0.0f, 0.030f, 0.04f, 10.0f},  // 4 roof: its marks are the tiles, which have their own tones (PaintTiles)
    {0.16f, 0.035f, 0.022f, 0.045f, 14.0f, 0.080f, 0.0f, 0.000f, 0.08f, 18.0f}, // 5 enamel on wood: the hairs of the brush
    {0.14f, 0.080f, 0.030f, 0.050f, 1.0f, 0.080f, 0.0f, 0.050f, 0.12f, 20.0f},  // 6 iron: a little rust
};

struct Paint
{
    float tone;  // what the colour is multiplied by, 1 on the mean
    float warm;  // what red gains and blue loses, a part of the colour
    float shine;
    float power;
};

// A number 0 .. 1 of a whole number: fractions and products only, no sine.
float PaintHash(float n)
{
    float h = frac(n * 0.1031f);
    h *= h + 33.33f;
    return frac(h * (h + h));
}

// Smooth noise in space, 0 .. 1, one cell a unit.
float PaintNoise(float x, float y, float z)
{
    const float ix = floor(x);
    const float iy = floor(y);
    const float iz = floor(z);
    const float n = ix + 157.0f * iy + 113.0f * iz; // one number a corner, whole and so the same from every cell that shares it
    const float fx = x - ix;
    const float fz = z - iz;
    const float fy = y - iy;
    const float low = CellNoise(PaintHash(n), PaintHash(n + 1.0f), PaintHash(n + 113.0f), PaintHash(n + 114.0f), fx, fz);
    const float high = CellNoise(PaintHash(n + 157.0f), PaintHash(n + 158.0f), PaintHash(n + 270.0f), PaintHash(n + 271.0f), fx, fz);
    return lerp(low, high, fy * fy * (3.0f - 2.0f * fy));
}

// Noise cut into three flat tones, -1, 0 and 1, with edges `soft` wide.
float PaintTones(float noise, float soft)
{
    return smoothstep(0.38f - soft, 0.38f + soft, noise) + smoothstep(0.62f - soft, 0.62f + soft, noise) - 1.0f;
}

// The tiles of a roof whose normal rises by `ny`, at `eave` metres along the eave and the height y: each a tone of its own, dark under the lip of the
// course above and in the joint beside the next one.
float PaintTiles(float eave, float y, float ny)
{
    const float course = y / (sqrt(1.0f - ny * ny) * PAINT_TILE_HIGH);
    const float row = floor(course);
    const float across = eave / PAINT_TILE_WIDE + 0.5f * row; // each course half a tile on
    const float own = PaintHash(floor(across) + 157.0f * row) - 0.5f;
    const float lip = smoothstep(0.76f, 0.92f, course - row);
    const float joint = smoothstep(0.43f, 0.49f, abs(frac(across) - 0.5f));
    return 0.24f * own - 0.42f * lip - 0.14f * joint + 0.08f; // the last makes the mean 0
}

// What the weather takes from the tone of plaster at (x, y, z) where the occlusion map is `open` (1 sees all the sky): x the runs of rain, narrow and
// tall, y the patches where the coat has gone. Both are few, and none where the wall is open.
float2 PaintWeather(float x, float y, float z, float open)
{
    const float shade = smoothstep(0.02f, 0.22f, 1.0f - open);
    const float run = smoothstep(0.64f, 0.74f, PaintNoise(x / 0.10f, y / 2.2f, z / 0.10f)) * smoothstep(0.40f, 0.60f, PaintNoise(x / 0.9f, y / 9.0f, z / 0.9f));
    // the shade moves the edge of a patch, so it closes in a curve where the shade ends; the small noise makes that edge ragged
    const float coat = PaintNoise(x / 0.8f + 40.0f, y / 0.5f, z / 0.8f) + 0.16f * PaintNoise(x / 0.09f, y / 0.07f, z / 0.09f);
    const float bare = smoothstep(0.74f, 0.755f, coat - 0.45f * (1.0f - shade));
    return float2(shade * run, bare);
}

// The paint of kind number `kind` at the point (x, y, z), on a surface whose normal rises by `ny`; (gx, gz) are the level parts of the unit
// direction of the grain, which never falls; a pixel is `pixel` metres wide there; `open` is the occlusion map, 1 where there is none.
Paint PaintworkAt(int kind, float x, float y, float z, float ny, float gx, float gz, float open, float pixel)
{
    const PaintKind k = PAINT_KINDS[kind];
    Paint o;
    o.tone = 1.0f;
    o.warm = 0.0f;
    o.shine = k.shine;
    o.power = k.power;
    if (pixel < PAINT_FAR)
    {
        // the place with the grain pressed together, so that the noise is drawn out along it
        const float gy = sqrt(saturate(1.0f - gx * gx - gz * gz));
        const float press = (x * gx + y * gy + z * gz) * (1.0f - 1.0f / k.slim);
        const float px = x - gx * press;
        const float py = y - gy * press;
        const float pz = z - gz * press;
        const float near = 1.0f - smoothstep(0.5f * PAINT_FAR, PAINT_FAR, pixel);
        const float wide = PaintNoise(px / k.broad, py / k.broad, pz / k.broad);
        const float broad = near * PaintTones(wide, 2.0f * k.soft);
        o.tone += k.broadTone * broad;
        o.warm = k.warm * broad;
        const float seen = 1.0f - smoothstep(0.25f, 0.6f, pixel / k.fine); // a mark goes out before it is as small as a pixel
        if (seen > 0.0f)
        {
            const float mark = kind == PAINT_ROOF ? PaintTiles(x * gx + z * gz, y, ny)
                                                  : PaintTones(PaintNoise(px / k.fine, py / k.fine, pz / k.fine), k.soft);
            const float shown = lerp(1.0f, smoothstep(0.50f, 0.62f, wide), k.calm); // the patches of the first noise tell where
            o.tone += seen * shown * k.fineTone * mark;
        }
        if (kind == PAINT_PLASTER && open < 0.98f)
        {
            const float2 weather = PaintWeather(x, y, z, open) * near;
            o.tone -= 0.13f * weather.x + 0.16f * weather.y;
            o.warm += 0.06f * weather.y - 0.02f * weather.x; // earth under the coat, grey water in the runs
        }
    }
    return o;
}

#endif
