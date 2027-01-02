// paintwork.hlsli - what a surface of the town is made of, painted by hand (docs/DESIGN.md 6.2): the sweeps of a brush on plaster, the grain of wood, the
//                   speckle of stone, the courses of a roof, the brush on enamel, the bloom of iron. models.hlsl ScenePS asks it for the vertices that carry
//                   the code of a kind (knobs.x, scene/SceneData.h PaintCode) with the direction of their grain (knobs.y, z, scene/TownBake.h GivePaint).
// Method:           the pattern fills space, as in a block that the surface is cut from, so it goes round a corner without a seam and does not turn with the
//                   normal (a pattern laid on the wall drew rings on what is round). It is stretched along the grain. Rejected: a texture, because a polygon of
//                   the town file has no place on its wall, and because a tile of it is seen to repeat.
// Painted, no blur: a noise is cut into three flat tones (PaintTones); left smooth it looks like the airbrush on a toy.
// Plaster:          one calm colour with a few large patches; the strokes of the brush move the edges of the patches and show nowhere else (PaintWash).
//                   Rejected: small marks inside the patches, which read as clouds on a wall that fills the picture.
// Weather:          plaster is cooler and a little darker where the occlusion map grows darker upward, which is under a ledge, with a few runs of rain, and warm and
//                   dark in a ragged band where it grows darker downward, at a foot (PaintSide). Rejected: wherever the map is dark, runs then began in the
//                   middle of a wall beside a neighbour; round patches where the coat has gone, which read as stains without a cause.
// Far away:         a mark goes out by its own size before it is as small as a pixel (PaintSeen); else it is noise from pixel to pixel and shimmers.
// Cost:             two noises a pixel; for shaded plaster two samples of the occlusion map and up to four noises more. Nothing where a pixel is wider than
//                   PAINT_FAR, and nothing for a vertex without a kind.
// Plain HLSL that is also C++ through tests/hlsl_shim.h (tests/test_style.cpp, TestPaintwork): scalars only.
#ifndef DL_PAINTWORK_HLSLI
#define DL_PAINTWORK_HLSLI

#define PAINT_CODES 40.0f     // the code of a kind is its number divided by this. KEEP IN SYNC: scene/SceneData.h kPaintCodes
#define PAINT_PLASTER 1       // the one kind that weathers (PaintWeather)
#define PAINT_ROOF 4          // the one kind with a pattern of its own (PaintTiles)
#define PAINT_ROCK 7          // the one kind that rockface.hlsli draws
#define PAINT_SCULPTED 8      // rock with maps of its own (rockface.hlsli SculptedPaint)
#define PAINT_LIMEWASH 9      // the walls of the rooms
#define PAINT_FLOOR 10
#define PAINT_BOARDS 11
#define PAINT_BRASS 12
#define PAINT_ROOM_LIGHT 0.6f // the part of the shade of a limewashed wall that the light from the other walls takes away
#define PAINT_ROOM_HUE 0.75f  // ... and the part of the sky's hue (surface.hlsli RoomLight)
#define PAINT_FAR 0.13f       // UNITS: metres: a pixel this wide on the surface sees no paint
#define PAINT_HAND 0.15f      // UNITS: metres: how far above and below a point of plaster the occlusion map is read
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
    float gloss;     // how much of a mirror it is, 0 .. 1 (surface.hlsli Polish): 1 is as smooth as a film of water
};

// By the number of the kind. KEEP IN SYNC: scene/SceneData.h Paint
static const PaintKind PAINT_KINDS[15] = {
    // broad, tone,   fine,   tone,   slim,  soft,   calm, warm,   shine, power, gloss
    {1.00f, 0.000f, 1.000f, 0.000f, 1.0f, 0.100f, 0.0f, 0.000f, 0.04f, 8.0f, 0.00f},   // 0 none
    {2.20f, 0.085f, 0.130f, 0.000f, 1.6f, 0.012f, 0.0f, 0.018f, 0.00f, 8.0f, 0.00f},   // 1 plaster: a few wide patches, without a shine; fine is the width of the strokes at their edges (PaintWash)
    {0.45f, 0.045f, 0.050f, 0.050f, 1.5f, 0.080f, 0.0f, 0.012f, 0.02f, 8.0f, 0.00f},   // 2 stone: speckled
    {0.07f, 0.090f, 0.016f, 0.100f, 22.0f, 0.060f, 0.0f, 0.030f, 0.03f, 8.0f, 0.06f},  // 3 wood: bands and lines along the board
    {0.90f, 0.050f, 0.210f, 1.000f, 1.0f, 0.120f, 0.0f, 0.030f, 0.04f, 10.0f, 0.10f},  // 4 roof: its marks are the tiles, which have their own tones (PaintTiles)
    {0.16f, 0.035f, 0.022f, 0.045f, 14.0f, 0.080f, 0.0f, 0.000f, 0.08f, 18.0f, 0.26f}, // 5 enamel on wood: the hairs of the brush
    {0.14f, 0.080f, 0.030f, 0.050f, 1.0f, 0.080f, 0.0f, 0.050f, 0.12f, 20.0f, 0.30f},  // 6 iron: a little rust
    {0.80f, 0.000f, 0.070f, 0.000f, 1.0f, 0.050f, 0.0f, 0.000f, 0.02f, 8.0f, 0.00f},   // 7 rock: RockfaceAt alone
    {0.80f, 0.000f, 0.070f, 0.000f, 1.0f, 0.050f, 0.0f, 0.000f, 0.02f, 8.0f, 0.00f},   // 8 sculpted rock: SculptedPaint alone
    {1.70f, 0.035f, 0.320f, 0.022f, 2.0f, 0.160f, 1.0f, 0.020f, 0.00f, 8.0f, 0.00f},   // 9 limewash of a room: wide and faint, for a wall is what the things of a room stand before
    {1.00f, 0.000f, 1.000f, 0.000f, 1.0f, 0.100f, 0.0f, 0.000f, 0.04f, 8.0f, 0.15f},   // 10 a floor of stone: one flat colour, worn smooth by feet
    {0.07f, 0.060f, 0.016f, 0.070f, 22.0f, 0.060f, 0.0f, 0.022f, 0.06f, 14.0f, 0.26f}, // 11 the boards of a room, oiled: the marks of wood, calmer
    {0.14f, 0.050f, 0.030f, 0.000f, 1.0f, 0.080f, 0.0f, 0.030f, 0.30f, 26.0f, 0.60f},  // 12 brass and copper: what it mirrors takes its colour
    {0.16f, 0.035f, 0.022f, 0.045f, 14.0f, 0.080f, 0.0f, 0.000f, 0.02f, 10.0f, 0.00f}, // 13 colour: cloth, books, the plain trim of a house
    {1.00f, 0.000f, 1.000f, 0.000f, 1.0f, 0.100f, 0.0f, 0.000f, 0.08f, 18.0f, 0.24f},  // 14 the varnish of a boat: without a mark, for the boat moves through the noise
};

struct Paint
{
    float tone;  // what the colour is multiplied by, 1 on the mean
    float warm;  // what red gains and blue loses, a part of the colour
    float shine;
    float power;
    float gloss;
    float up;    // how far the surface leans to the sky (under 0: to the ground) ...
    float side;  // ... and along its level direction: what is added to its normal (rock alone)
};

// The number of the kind that a vertex carries in `knob` (knobs.x), 0 for a vertex with a code of another sort: glass, a lamp, dry stone, the ground.
int PaintKindOf(float knob)
{
    return knob > 0.0f && knob < 0.5f ? (int)(knob * PAINT_CODES + 0.5f) : 0;
}

// Whether the surface of that code lies in a room. KEEP IN SYNC: scene/SceneData.h kPaintIndoors, a quarter of a step over the number
bool PaintIndoors(float knob)
{
    return knob * PAINT_CODES - (float)PaintKindOf(knob) > 0.125f;
}

// How much of a mark `size` metres wide is left where a pixel is `pixel` metres wide: all up to a quarter of the mark, nothing from 0.6 of it on.
float PaintSeen(float size, float pixel)
{
    return 1.0f - smoothstep(0.25f, 0.6f, pixel / size);
}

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

// Which way the occlusion map darkens on a wall, from its values `above` and `below` a point (1 sees all the sky): x 1 under a ledge, y 1 at a foot.
float2 PaintSide(float above, float below)
{
    return float2(smoothstep(0.03f, 0.12f, below - above), smoothstep(0.03f, 0.12f, above - below));
}

// The large patches of plaster, -1, 0 and 1, from their noise `wide` and that of the strokes `stroke`: two thirds of a wall keep its own colour. A stroke moves the
// noise by a little, so it changes the tone only where the noise is near a border: the edge of a patch is drawn by the brush, its inside stays flat.
float PaintWash(float wide, float stroke, float soft)
{
    const float moved = wide + 0.10f * (stroke - 0.5f);
    return smoothstep(0.31f - soft, 0.31f + soft, moved) + smoothstep(0.69f - soft, 0.69f + soft, moved) - 1.0f;
}

// The weather of plaster at (x, y, z), `side` from PaintSide, a pixel `pixel` metres wide: x under a ledge, the shade that the brush left there and the runs of
// rain, narrow and tall; y the dark band at a foot, its upper edge in tall strokes and higher in some places than in others.
float2 PaintWeather(float x, float y, float z, float2 side, float pixel)
{
    const float run = smoothstep(0.64f, 0.74f, PaintNoise(x / 0.10f, y / 2.2f, z / 0.10f)) * smoothstep(0.40f, 0.60f, PaintNoise(x / 0.9f, y / 9.0f, z / 0.9f));
    const float stroke = lerp(0.5f, PaintNoise(x / 0.13f, y / 0.55f, z / 0.13f), PaintSeen(0.13f, pixel));
    const float edge = 0.12f + 0.48f * stroke + 0.32f * PaintNoise(x / 1.3f + 40.0f, y / 4.0f, z / 1.3f); // where the band ends, a part of PaintSide
    const float soft = 0.06f + pixel;
    return float2(0.6f * smoothstep(edge - soft, edge + soft, side.x) + 0.4f * side.x * run * PaintSeen(0.10f, pixel), smoothstep(edge - soft, edge + soft, side.y));
}

// The paint of kind number `kind` at the point (x, y, z), on a surface whose normal rises by `ny`; (gx, gz) are the level parts of the unit
// direction of the grain, which never falls; a pixel is `pixel` metres wide there; `side` is PaintSide, 0 where there is no map.
Paint PaintworkAt(int kind, float x, float y, float z, float ny, float gx, float gz, float2 side, float pixel)
{
    const PaintKind k = PAINT_KINDS[kind];
    Paint o;
    o.tone = 1.0f;
    o.warm = 0.0f;
    o.up = 0.0f;
    o.side = 0.0f;
    o.shine = k.shine;
    o.power = k.power;
    o.gloss = k.gloss;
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
        const float seen = PaintSeen(k.fine, pixel);
        const float stroke = kind == PAINT_PLASTER && seen > 0.0f ? lerp(0.5f, PaintNoise(px / k.fine, py / (4.0f * k.fine), pz / k.fine), seen) : 0.5f;
        const float broad = near * PaintSeen(k.broad, pixel) * (kind == PAINT_PLASTER ? PaintWash(wide, stroke, k.soft + 0.5f * pixel) : PaintTones(wide, 2.0f * k.soft));
        o.tone += k.broadTone * broad;
        o.warm = k.warm * broad;
        if (seen > 0.0f && k.fineTone > 0.0f)
        {
            const float mark = kind == PAINT_ROOF ? PaintTiles(x * gx + z * gz, y, ny)
                                                  : PaintTones(PaintNoise(px / k.fine, py / k.fine, pz / k.fine), k.soft);
            const float shown = lerp(1.0f, smoothstep(0.50f, 0.62f, wide), k.calm); // the patches of the first noise tell where
            o.tone += seen * shown * k.fineTone * mark;
        }
        if (kind == PAINT_PLASTER && side.x + side.y > 0.0f)
        {
            const float2 weather = PaintWeather(x, y, z, side, pixel) * near;
            o.tone -= 0.12f * weather.x + 0.17f * weather.y;
            o.warm += 0.07f * weather.y - 0.03f * weather.x; // earth thrown up by the rain; the cool of a shade
        }
    }
    return o;
}

#endif
