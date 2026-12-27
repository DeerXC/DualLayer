// sky.hlsli - the content of the sky of the look (docs/DESIGN.md 6.3, 6.11): the clouds of every moment, the banks over the horizon, the
//             stars and a falling star of the clear night, the rings round a low sun and the overcast of the storm night. Everything comes
//             from the direction of the ray of sight; no texture is read.
// Clouds:     the noon and the evening have heaps of cumulus in three rows (SkyHeap), the storm night three layers of heaps over all of it
//             (SkyStormHeaps). Both are unions of discs: one smooth number says how deep a pixel is in a cloud, and the line where it passes 0 is the
//             outline. Each is painted in flat tones.
// Banks:      the faint low clouds over the horizon of the clear night: soft flat banks with a billowing top, not
//             balls. Their shape is a sum of 3D value noise read on the direction of the ray round the horizon (so that it has no seam), squashed
//             upright (wider than tall), cut by a top that wanders round the ring; it is denser lower and fades out at the top, so the edge
//             billows by itself. The light is found by reading the density again a little toward the light (and up): a
//             soft gradient from a lit top to a shaded foot, and a bright rim where a thin edge faces the sun or the moon (none on the far side
//             of the sky: a rim of the sun's colour is the edge of a cloud on the sun's side, docs/DESIGN.md 6.3). Two banks: a far one,
//             low, fine and pale in the haze, and a near one, larger and stronger.
// Stars:      a grid of cells on the ray; a cell holds a star or not by a hash, at a place, a size and a tint of its own hash; it twinkles.
// Falling:    the time is cut into periods; a period holds a falling star or not by a hash, with its own start and way across the sky.
// Pure:       every function takes what it needs (the time, the size of a pixel on the sphere of rays): tests/test_sky.cpp runs them as C++
//             through tests/hlsl_shim.h. The registers are read in shaders/atmosphere.hlsli (AtmosphereColour, SkyContent).
// Needs:      shaders/lighting.hlsli first (AAStep; CloudNoise, the 2D value noise of the storm's layers).
#ifndef DL_SKY_HLSLI
#define DL_SKY_HLSLI

#define SKY_SUN_CORE 220.0f // the power of the cosine of the bright core of the halo round the sun or the moon (atmosphere.hlsli) ...
#define SKY_SUN_DISC 0.8f   // ... and the part of its light where it reads as the disc: the sun's width the column on the water is measured by
                            // (reflect.hlsli WATER_SUN_SPREAD)

// A number in 0 .. 1 of a point of space, the same for the same point.
float SkyHash3(float3 p)
{
    return frac(sin(p.x * 12.9898f + p.y * 78.233f + p.z * 37.719f) * 43758.5453f);
}

// Value noise in space: the hash of the eight corners of the cell of p, blended smoothly; 0 .. 1.
float SkyNoise3(float3 p)
{
    const float ix = floor(p.x);
    const float iy = floor(p.y);
    const float iz = floor(p.z);
    const float fx = p.x - ix;
    const float fy = p.y - iy;
    const float fz = p.z - iz;
    const float ux = fx * fx * (3.0f - 2.0f * fx);
    const float uy = fy * fy * (3.0f - 2.0f * fy);
    const float uz = fz * fz * (3.0f - 2.0f * fz);
    const float a = lerp(SkyHash3(float3(ix, iy, iz)), SkyHash3(float3(ix + 1.0f, iy, iz)), ux);
    const float b = lerp(SkyHash3(float3(ix, iy + 1.0f, iz)), SkyHash3(float3(ix + 1.0f, iy + 1.0f, iz)), ux);
    const float c = lerp(SkyHash3(float3(ix, iy, iz + 1.0f)), SkyHash3(float3(ix + 1.0f, iy, iz + 1.0f)), ux);
    const float d = lerp(SkyHash3(float3(ix, iy + 1.0f, iz + 1.0f)), SkyHash3(float3(ix + 1.0f, iy + 1.0f, iz + 1.0f)), ux);
    return lerp(lerp(a, b, uy), lerp(c, d, uy), uz);
}

// `octaves` octaves of SkyNoise3, each twice as fine and half as strong, each turned about the upright axis and moved so that the grids of
// the octaves never line up (cells of value noise are cubes on one grid, and octaves on the same grid add up to blocks that can be seen);
// 0 .. 1.
float SkyFbm3(float3 p, int octaves)
{
    float n = 0.0f;
    float amplitude = 0.5f;
    float3 q = p;
    for (int i = 0; i < octaves; ++i)
    {
        n += amplitude * SkyNoise3(q);
        q = float3(q.x * 1.6f - q.z * 1.2f, q.y * 2.0f, q.x * 1.2f + q.z * 1.6f) + float3(7.3f, 1.7f, 3.1f);
        amplitude *= 0.5f;
    }
    return n / (1.0f - 2.0f * amplitude); // the sum of the amplitudes, 1 - 0.5^octaves
}

// How deep the ray is in a bank (above 0: in it; it is 0 at the edge): the noise read round the horizon at `scale` (features of about
// 1 / scale radians across, a third of that upright), a top of `tall` radians that wanders round the ring, denser lower down.
float SkyBankDepth(float3 ray, float scale, float tall, float seed)
{
    const float flat = max(sqrt(ray.x * ray.x + ray.z * ray.z), 1.0e-4f);
    const float3 around = float3(ray.x / flat, 0.0f, ray.z / flat); // the direction round the horizon: no seam anywhere
    const float altitude = ray.y;
    const float top = tall * (0.4f + 0.6f * SkyFbm3(around * 1.5f + float3(seed, seed * 0.37f, 0.0f), 5));
    const float n = SkyFbm3(float3(around.x * scale, altitude * scale * 3.0f, around.z * scale) + float3(seed * 1.3f, 0.0f, seed), 5);
    return n + 0.5f - altitude / top;
}

// One bank of cloud on the ray: x how much of it covers the ray, y its light (0 shade .. 1 lit), z the bright rim of its thin edge toward
// the light. `scale`, `tall` and `seed` as for SkyBankDepth.
float3 SkyBank(float3 ray, float3 toLight, float scale, float tall, float seed)
{
    if (ray.y <= 0.0f)
    {
        return float3(0.0f, 0.0f, 0.0f);
    }
    const float depth = SkyBankDepth(ray, scale, tall, seed);
    if (depth <= -0.05f)
    {
        return float3(0.0f, 0.0f, 0.0f);
    }
    const float cover = smoothstep(-0.05f, 0.12f, depth);
    // a step toward the light across the sky (and a little up: lit tops), the length of a fifth of a feature
    float3 across = toLight - ray * dot(ray, toLight) + float3(0.0f, 0.6f, 0.0f);
    across = across / max(length(across), 1.0e-4f);
    const float3 toward = normalize(ray + across * (0.2f / scale));
    const float thinner = depth - SkyBankDepth(toward, scale, tall, seed); // > 0: the cloud thins toward the light, this side faces it
    const float height = saturate(ray.y / tall); // 0 at the horizon, 1 at the highest top of the bank
    float lit = saturate(0.15f + 0.55f * height + thinner * 6.0f);
    lit = lerp(lit, smoothstep(0.3f, 0.7f, lit), 0.5f); // a soft step, a little of the paint of the stone (6.10), no hard edge
    const float facing = saturate(dot(normalize(float3(ray.x, 0.0f, ray.z) + float3(0.0f, 0.001f, 0.0f)), normalize(float3(toLight.x, 0.0f, toLight.z) + float3(0.0f, 0.001f, 0.0f))));
    const float rim = (1.0f - smoothstep(0.0f, 0.25f, depth)) * cover * facing * facing; // on the side of the light only (6.3)
    return float3(cover, lit, rim);
}

// A bank painted over the sky `sky`: `light` the colour of its lit side, `shade` of its side away from the light, `rimLight` the colour of
// its rim toward the sun or the moon, `haze` the colour it goes into at its foot and the more the farther it is (`far`, 0 .. 1); `amount`
// 0 .. 1 of all of it.
float3 SkyBankPaint(float3 sky, float3 ray, float3 bank, float3 light, float3 shade, float3 rimLight, float3 haze, float far, float amount)
{
    float3 colour = lerp(shade, light, bank.y) + rimLight * (bank.z * 0.7f);
    colour = lerp(colour, haze, far + (1.0f - far) * (1.0f - smoothstep(0.0f, 0.05f, ray.y)) * 0.35f);
    return lerp(sky, colour, bank.x * amount);
}

#define SKY_STAR_CELL 0.021f // UNITS: radians: the height of a row of the stars' grid and about the width of its cells (22 pixels at 1080 lines)
#define SKY_STAR_SHARE 0.62f // the part of the cells that hold a star where the stars stand densest ...
#define SKY_STAR_GAP 0.17f   // ... and where they are fewest
#define SKY_STAR_GROUP 7.0f  // the size of the groups and the gaps between them: a noise of the ray times this (about 8 degrees)
#define SKY_STAR_GLOW 2.5f   // the radius of a star's soft glow over that of its core

// The stars on the ray (linear colour, to be added), as 6.11 asks: about 6 to 10 in 100 by 100 pixels at 1080 lines, of mixed size, 2 to 5
// pixels across (`pixel` the size of a pixel on the sphere of rays, so the same at any resolution), in groups with gaps between them, a
// large one with a soft glow; mostly white, one in twelve magenta and one in twelve cyan. Each twinkles; none near the horizon, where the haze is.
// The grid: rows of one height round the sky, each cut into a whole number of cells about as wide as high (fewer toward the zenith). A cell
// holds at most one star, and the ray is asked for its own cell only, so a star must lie in its cell whole: its place keeps the radius of
// its glow away from the cell's sides, measured on the sphere as the cell is. (Cells of space cut by the sphere do not do: a place inside such
// a cell, moved onto the sphere, is in the next cell in one case out of five, and its star was never seen.)
float3 SkyStars(float3 ray, float pixel, float time)
{
    if (ray.y <= 0.0f)
    {
        return float3(0.0f, 0.0f, 0.0f);
    }
    const float row = floor(asin(min(ray.y, 1.0f)) / SKY_STAR_CELL);
    const float middle = (row + 0.5f) * SKY_STAR_CELL; // the height of the middle of the row
    const float columns = max(floor(6.2831853f * cos(middle) / SKY_STAR_CELL), 1.0f);
    const float column = min(floor((atan2(ray.x, ray.z + 1.0e-7f) / 6.2831853f + 0.5f) * columns), columns - 1.0f);
    const float bearing = ((column + 0.5f) / columns - 0.5f) * 6.2831853f;
    // the share of the cells that hold a star, read at the middle of the cell: the same over all of it, so no star is cut
    const float around = SkyNoise3(float3(cos(middle) * sin(bearing), sin(middle), cos(middle) * cos(bearing)) * SKY_STAR_GROUP);
    const float3 c = float3(row, column, 0.0f);
    const float h = SkyHash3(c + float3(0.0f, 0.0f, 1.3f));
    if (h > lerp(SKY_STAR_GAP, SKY_STAR_SHARE, smoothstep(0.30f, 0.70f, around)))
    {
        return float3(0.0f, 0.0f, 0.0f);
    }
    const float bright = pow(SkyHash3(c + float3(0.0f, 0.0f, 4.1f)), 4.0f); // most small and faint, a few large
    const float radius = min(pixel * (1.3f + 1.7f * bright), 0.45f * SKY_STAR_CELL / SKY_STAR_GLOW); // a core 2 to 5 pixels across
    const float keep = radius * SKY_STAR_GLOW / SKY_STAR_CELL; // the part of the cell the star keeps from its sides
    const float height = (row + lerp(keep, 1.0f - keep, SkyHash3(c + float3(0.0f, 0.0f, 5.3f)))) * SKY_STAR_CELL;
    const float side = min(keep * SKY_STAR_CELL * columns / (6.2831853f * max(cos(height + SKY_STAR_CELL), 0.02f)), 0.5f); // the cell is narrower at its top
    const float turn = ((column + lerp(side, 1.0f - side, SkyHash3(c + float3(0.0f, 0.0f, 7.9f)))) / columns - 0.5f) * 6.2831853f;
    const float d = length(ray - float3(cos(height) * sin(turn), sin(height), cos(height) * cos(turn)));
    const float core = 1.0f - smoothstep(0.5f * radius, radius, d);
    const float glow = 1.0f - smoothstep(0.0f, SKY_STAR_GLOW * radius, d);
    const float twinkle = 0.85f + 0.15f * sin(time * (1.3f + 3.0f * h) + h * 40.0f);
    const float tintHash = SkyHash3(c + float3(0.0f, 0.0f, 2.2f));
    const float3 tint = tintHash < 0.08f ? float3(1.0f, 0.55f, 0.92f) : (tintHash < 0.16f ? float3(0.50f, 0.92f, 1.0f) : float3(0.9f, 0.94f, 1.0f));
    return tint * ((core * (0.16f + 1.04f * bright) + glow * glow * (0.05f + 0.25f * bright)) * twinkle * smoothstep(0.03f, 0.18f, ray.y));
}

// A falling star on the ray: the time is cut into periods of 6 s; about one period in three holds one, a streak that runs for 0.8 s from a
// place high in the sky, downward, bright at its head and fading along its tail.
float SkyFallingStar(float3 ray, float pixel, float time)
{
    const float period = 6.0f;
    const float k = floor(time / period);
    const float t = (time - k * period) / 0.8f;
    if (t > 1.0f || SkyHash3(float3(k, 7.7f, 0.0f)) > 0.34f || ray.y <= 0.0f)
    {
        return 0.0f;
    }
    const float3 start = normalize(float3(SkyHash3(float3(k, 1.0f, 0.0f)) - 0.5f, 0.55f + 0.5f * SkyHash3(float3(k, 2.0f, 0.0f)),
                                          SkyHash3(float3(k, 3.0f, 0.0f)) - 0.5f));
    // a way across the sky: a random direction made square to the start (on the sphere), turned to go down
    const float3 r = float3(SkyHash3(float3(k, 4.0f, 0.0f)) - 0.5f, SkyHash3(float3(k, 5.0f, 0.0f)) - 0.5f, SkyHash3(float3(k, 6.0f, 0.0f)) - 0.5f);
    float3 way = normalize(r - start * dot(r, start));
    way = way.y > 0.0f ? way * -1.0f : way;
    const float3 head = start + way * (0.30f * t);
    const float3 tail = start + way * (0.30f * max(t - 0.30f, 0.0f));
    const float3 along = head - tail;
    const float span = max(dot(along, along), 1.0e-8f);
    const float s = saturate(dot(ray - tail, along) / span);
    const float d = length(ray - (tail + along * s));
    return (1.0f - smoothstep(0.0f, pixel * 1.6f, d)) * s * sin(3.14159f * t) * 1.4f;
}

// 0 .. 1: how low the sun is for the colours of the evening (6.3): 1 under a height of 0.15 (a sine), none over 0.45, so that the
// noon and the high moon of the nights have none.
float SkySunLow(float3 toSun)
{
    return 1.0f - smoothstep(0.15f, 0.45f, toSun.y);
}

// The colour of the rings round a low sun at `angle` radians from it: white, cream, peach and pink, each a band with a short step to
// the next, as a painted sky has them. White is a small field round the sun (cream from about 17 degrees out: a wider white ring
// left most of a view toward the sun near-white); the other bands are wide (cream at about 25 degrees, peach at about 45, pink at
// about 60), so that the view of the harbour from the pier, which looks about 33 degrees to the right of the evening sun, holds all four.
float3 SkyRingColour(float angle)
{
    const float3 white = float3(0.95f, 0.90f, 0.82f);
    const float3 cream = float3(0.88f, 0.71f, 0.49f);
    const float3 peach = float3(0.95f, 0.58f, 0.42f);
    const float3 pink = float3(0.84f, 0.48f, 0.55f);
    float3 ring = lerp(white, cream, smoothstep(0.10f, 0.30f, angle));
    ring = lerp(ring, peach, smoothstep(0.50f, 0.68f, angle));
    return lerp(ring, pink, smoothstep(0.80f, 1.20f, angle));
}

// The sky round a low sun (6.3, the evening): the rings of SkyRingColour laid over the sky `sky` (linear colour), whole up to about 60
// degrees from the sun and fading into the sky by 86 degrees.
float3 SkySunRings(float3 sky, float3 ray, float3 toSun)
{
    const float low = SkySunLow(toSun);
    if (low <= 0.0f || ray.y <= -0.05f)
    {
        return sky;
    }
    const float angle = acos(saturate(dot(ray, toSun))); // radians from the sun
    const float weight = (1.0f - smoothstep(1.05f, 1.50f, angle)) * low;
    return lerp(sky, SkyRingColour(angle), weight);
}

// ---- The clouds of the storm night (6.3, 6.11): three layers of heaps one before the other, each a flat shape with a scalloped outline, painted
// in four close steps of slate. They are seen from under only and as flat tones, so they are drawn on a plane and not marched: the outline
// is the line where one smooth number passes a value, worked out for the pixel itself, so its edge is a pixel wide anywhere.
#define SKY_STORM_BEND 0.6f    // the sky plane is met at 1 / (sin(height) + this): 0 is a flat layer, whose far clouds are thin stripes
#define SKY_STORM_WIND 0.0012f // the plane's units a second: about a pixel a second
#define SKY_STORM_DARK 0.30f   // the darkest step, a part of the bare sky
#define SKY_STORM_RATIO 1.55f   // each step this many times the one under it: equal ratios are equal steps to the eye
#define SKY_STORM_MASS 0.55f   // cells of the slow noise to a billow: a heap is about two billows across
#define SKY_STORM_SMALL 0.28f  // how much the small billows on the large ones push the outline
#define SKY_STORM_CLOSE 0.6f    // how near two billows are, in depth, where the corner between them closes
#define SKY_STORM_SOLID 0.15f   // this deep inside a heap nothing behind it shows, its edge and its corners being past
#define SKY_STORM_LIT 0.045f    // how far the light reaches round a heap from the side of the moon, in the plane's units
#define SKY_STORM_SIDE 1.4f    // a billow's side toward the moon is up to this many steps lighter
#define SKY_STORM_EDGE 0.8f     // the open sky beside a heap is this part of a step lighter than it ...
#define SKY_STORM_OPEN 3.6f     // ... and comes to this step where the nearest heap is
#define SKY_STORM_WIDE 0.30f    // this far off: a wide opening is lit from within, a small one stays near the tone of the cloud. TUNE
#define SKY_STORM_HAZE 0.40f   // from this height (a sine) down to the horizon the steps draw together ...
#define SKY_STORM_FAR 0.95f    // ... by this part, into the tone of the air

// The larger of a and b, and up to SKY_STORM_CLOSE / 4 more where the two are near each other: above 0 in the sharp corner between two shapes too.
float SkyJoin(float a, float b)
{
    const float near = saturate(1.0f - abs(a - b) / SKY_STORM_CLOSE);
    return max(a, b) + 0.25f * SKY_STORM_CLOSE * near * near;
}

// How deep the point (x, z) is in a heap of round billows, cells of side 1: above 0 inside, 0 on the outline. Every cell holds one place, and a
// billow stands there if the slow noise is above `cut` at that place: a disc of its own size, r^2 - distance^2 deep. The deepest of the
// discs is the heap (x), so its outline is a row of arcs that bulge out, and a billow is there whole or not at all; y is the same with its
// corners filled in (SkyJoin). The 4 x 4 cells round the point hold every disc nearer than 1.6: with 3 x 3 the light along a large billow, which
// reaches 1.2 from its middle, ended at the border of a cell in a straight line.
float2 SkyBillows(float x, float z, float cut, float seed)
{
    const float ix = floor(x - 0.5f);
    const float iz = floor(z - 0.5f);
    float2 deepest = float2(-1.0f, -1.0f);
    for (int i = -1; i <= 2; ++i)
    {
        for (int j = -1; j <= 2; ++j)
        {
            const float cx = ix + (float)i;
            const float cz = iz + (float)j;
            const float dx = cx + 0.1f + 0.8f * SkyHash3(float3(cx, cz, seed + 5.0f)) - x;
            if (abs(dx) < 1.35f)
            {
                const float dz = cz + 0.1f + 0.8f * SkyHash3(float3(cx, cz, seed + 9.0f)) - z;
                const float away = dx * dx + dz * dz;
                if (away < 1.8f)
                {
                    // a disc deeper outside than this is past every use of the depth, and its noise is not read
                    const float deep = lerp(0.4f, 1.1f, SkyHash3(float3(cx, cz, seed))) - away;
                    if (deep > -0.72f && (cut <= 0.0f || CloudNoise((x + dx) * SKY_STORM_MASS + seed, (z + dz) * SKY_STORM_MASS - seed) > cut))
                    {
                        deepest = float2(max(deepest.x, deep), SkyJoin(deepest.y, deep));
                    }
                }
            }
        }
    }
    return deepest;
}

// How deep the place `at` of the sky's plane is in the heaps of one layer (SkyBillows): billows `size` units of the plane apart, with small ones on
// them that make their arcs uneven; `cut` 0 .. 1 is how much of the layer is open. `round`: how far the corners between the small ones are filled in too: at 1 the
// outline is a soft bay and a heap loses its billows, at 0 an opening has thorns.
float2 SkyStormHeap(float2 at, float size, float cut, float seed, float round)
{
    const float x = at.x / size;
    const float z = at.y / size;
    const float2 large = SkyBillows(x, z, cut, seed);
    // open sky far from any heap: the small billows change nothing there
    if (large.x < -0.72f)
    {
        return large;
    }
    const float2 small = SkyBillows(2.7f * x, 2.7f * z, 0.0f, seed + 1.0f);
    return float2(large.x + SKY_STORM_SMALL * small.x, large.y + SKY_STORM_SMALL * lerp(small.x, small.y, round));
}

// The place of the ray `ray` on the sky's plane at the time `time`: straight up its middle, the far clouds nearer than on a flat layer
// (SKY_STORM_BEND), so they keep a round shape down to the sea.
float2 SkyStormPlace(float3 ray, float time)
{
    const float k = 1.0f / (max(ray.y, 0.0f) + SKY_STORM_BEND);
    return float2(ray.x * k + time * SKY_STORM_WIND, ray.z * k + time * 0.37f * SKY_STORM_WIND);
}

// The three layers at the place `at`, their cells of billows and their cuts: the nearer, the larger and the more open.
float2 SkyStormFar(float2 at)
{
    return SkyStormHeap(at, 0.15f, 0.54f, 6.0f, 0.5f);
}
float2 SkyStormMiddle(float2 at)
{
    return SkyStormHeap(at, 0.22f, 0.62f, 19.0f, 0.25f);
}
float2 SkyStormNear(float2 at)
{
    return SkyStormHeap(at, 0.32f, 0.68f, 83.0f, 0.25f);
}

// The fields the storm's sky is cut from at the place `at`: `heaps` x, y, z how deep it is in the heaps of the far, the middle and the near
// layer (SkyStormHeap). `closed` is the same with the corners filled in, those that a layer leaves with the nearer ones too. A layer hidden
// behind the inside of a nearer one is not worked out and takes its depth: most of the sky costs one or two layers of the three.
struct SkyStormFields
{
    float3 heaps;
    float3 closed;
};
SkyStormFields SkyStormHeaps(float2 at)
{
    const float2 near = SkyStormNear(at);
    float2 middle = near;
    float2 far = near;
    if (near.x < SKY_STORM_SOLID)
    {
        middle = SkyStormMiddle(at);
        middle.y = SkyJoin(middle.y, near.y);
        far = middle;
        if (middle.x < SKY_STORM_SOLID)
        {
            far = SkyStormFar(at);
            far.y = SkyJoin(far.y, middle.y);
        }
    }
    SkyStormFields fields;
    fields.heaps = float3(far.x, middle.x, near.x);
    fields.closed = float3(far.y, middle.y, near.y);
    return fields;
}

// How much of the moon's light each layer takes at the place `at`, 0 .. 1 (`heaps` and `closed` of SkyStormHeaps there): a billow is lit on its side toward
// the moon, where the heap gets shallower that way, read again a step `moonward` nearer the moon. Only for the layers that are seen there.
float3 SkyStormLit(float2 at, float2 moonward, float3 heaps, float3 closed)
{
    float3 change = float3(0.0f, 0.0f, 0.0f);
    if (closed.z > 0.0f)
    {
        change.z = heaps.z - SkyStormNear(at + moonward).x;
    }
    if (closed.y > 0.0f && heaps.z < SKY_STORM_SOLID)
    {
        change.y = heaps.y - SkyStormMiddle(at + moonward).x;
    }
    if (closed.x > -SKY_STORM_WIDE && max(heaps.y, heaps.z) < SKY_STORM_SOLID)
    {
        change.x = heaps.x - SkyStormFar(at + moonward).x;
    }
    return smoothstep(-0.10f, 0.45f, change);
}

// The sky of the storm on the ray: `closed` and `lit` of SkyStormHeaps and SkyStormLit on its place, `width` how much `heaps` changes over a
// pixel, `bare` the sky without clouds. Four steps, counted from 0: the near heaps, the middle ones, the far ones, the open sky, each heap
// up to SKY_STORM_SIDE lighter where it is lit. The outlines are those of `closed`, whose corners between two billows are round: what is left open between
// discs has a thorn at every corner, and with its hard pale edge it read as torn paper. The open sky is a little lighter than the heap beside it and
// brightest in the middle of an opening. Brightest along the heaps, it drew a pale loop round each; with no edge at all it was a smear before the cloud. The moon itself never shows (`toMoon`): near it the
// open sky is half a step lighter.
float3 SkyStormClouds(float3 bare, float3 ray, float3 toMoon, float3 closed, float3 lit, float3 width)
{
    const float nearMoon = pow(saturate(dot(ray, toMoon)), 6.0f);
    const float3 tone = float3(2.0f, 1.0f, 0.0f) + lit * SKY_STORM_SIDE;
    float steps = lerp(tone.x + SKY_STORM_EDGE, SKY_STORM_OPEN + 0.5f * nearMoon, smoothstep(0.0f, SKY_STORM_WIDE, -closed.x));
    steps = lerp(steps, tone.x, AAStep(0.0f, closed.x, width.x));
    steps = lerp(steps, tone.y, AAStep(0.0f, closed.y, width.y));
    steps = lerp(steps, tone.z, AAStep(0.0f, closed.z, width.z));
    const float far = SKY_STORM_FAR * (1.0f - smoothstep(0.0f, SKY_STORM_HAZE, ray.y));
    return bare * (SKY_STORM_DARK * pow(SKY_STORM_RATIO, lerp(steps, 1.7f, far)));
}

// ---- The clouds of the day (6.3): heaps of cumulus drawn as a painter draws them, in three rows one behind the other. Each is a flat
// shape of two tones with a round, billowed top and a nearly level foot, worked out for the pixel itself, so its edges are a pixel wide.
// Where:      a heap lies on a map of the sky with the bearing across and ln((1 + sin h) / cos h) of the height h up (Mercator's), on which a
//             small circle of the sky is a circle everywhere: the billows stay round at any height.
// What:       a row is a ring of equal cells, and a cell holds one heap or none, whole inside it. A heap is a union of discs, one place in
//             each square of a grid finer than it; a disc stands there if its middle lies under the heap's roof, two bumps of its own width.
#define SKY_HEAP_SMALL 0.22f     // how much the small billows on the large ones push the outline
#define SKY_HEAP_LEAST -0.7f     // the depth taken for all that lies farther outside: no use of it reaches there, and it changes evenly
#define SKY_HEAP_WIND 0.00003f   // turns a second round the ring: about a pixel in seven seconds
#define SKY_HEAP_RIM 3.0f        // UNITS: pixels: the width of the rim inside the outline
#define SKY_HEAP_CURTAIN 0.5f    // the light hangs down from the roof by up to this part of its height ...
#define SKY_HEAP_CAP 0.8f        // ... and this many squares of the grid, so that every top is lit
#define SKY_HEAP_LIFT 0.25f      // UNITS: squares of the grid: a lit disc stands this much nearer the sun than its billow: the shade is left under it
#define SKY_HEAP_FOOT 0.35f      // how far the foot of a heap goes into the air behind it
#define SKY_HEAP_DOME 0.67f      // the half width of the main bump of a roof, a part of the heap's own half width
#define SKY_HEAP_SHOULDER 0.5f   // the lower bump beside it: its height, a part of the main one's ...
#define SKY_HEAP_SIDE 0.4f       // ... how far to the side it stands ...
#define SKY_HEAP_BROAD 0.6f      // ... and its half width, both parts of the heap's own half width
#define SKY_HEAP_LEAST_ROOF 0.8f // UNITS: squares of the grid: no disc stands under a lower roof
#define SKY_HEAP_HANG 0.4f       // UNITS: squares of the grid: how far under the foot the middle of a disc may lie
#define SKY_HEAP_LEVEL 6.0f      // how sharply the outline is pushed in under the foot: the more, the more level it is

// The place of the ray `ray` on the map at the time `time`: x in turns round the horizon, y as above (about the height in radians, low down).
float2 SkyHeapPlace(float3 ray, float time)
{
    const float flat = max(sqrt(ray.x * ray.x + ray.z * ray.z), 1.0e-3f);
    return float2(atan2(ray.x, ray.z + 1.0e-7f) / 6.2831853f + 0.5f + time * SKY_HEAP_WIND, log((1.0f + ray.y) / flat));
}

// One row of heaps.
struct SkyHeapRow
{
    float count;   // the cells round the horizon
    float share;   // the part of them that holds a heap
    float billows; // the squares of the grid across a cell: the more, the smaller the billows
    float base;    // the height of the feet on the map
    float low;     // the least and the most a heap stands over its foot, on the map
    float high;
    float seed;
};

// The rows, near to far: the farther, the smaller, the more of them and the nearer the horizon.
SkyHeapRow SkyHeapNear()
{
    SkyHeapRow row;
    row.count = 7.0f;
    row.share = 0.8f;
    row.billows = 11.0f;
    row.base = 0.075f;
    row.low = 0.16f;
    row.high = 0.40f;
    row.seed = 23.0f;
    return row;
}
SkyHeapRow SkyHeapMiddle()
{
    SkyHeapRow row;
    row.count = 11.0f;
    row.share = 0.6f;
    row.billows = 13.0f;
    row.base = 0.05f;
    row.low = 0.08f;
    row.high = 0.17f;
    row.seed = 41.0f;
    return row;
}
SkyHeapRow SkyHeapFar()
{
    SkyHeapRow row;
    row.count = 19.0f;
    row.share = 0.5f;
    row.billows = 11.0f;
    row.base = 0.022f;
    row.low = 0.04f;
    row.high = 0.075f;
    row.seed = 67.0f;
    return row;
}

// The height of a heap's roof over its foot at `across` from the heap's middle, `high` at the top: a half ellipse and a lower shoulder on the side `side`
// (-1 or 1). All in squares of the grid; `wide` the heap's own half width.
float SkyHeapRoof(float across, float high, float wide, float side)
{
    const float u = across / (SKY_HEAP_DOME * wide);
    const float s = (across - side * SKY_HEAP_SIDE * wide) / (SKY_HEAP_BROAD * wide);
    return high * max(sqrt(saturate(1.0f - u * u)), SKY_HEAP_SHOULDER * sqrt(saturate(1.0f - s * s)));
}

// The heap of the row `row` at the place `at` of the map: x how deep it is inside (above 0 in it, 0 on the outline), y how deep in its lit
// part, z how far the billow there faces the sun (its middle 0, its edge toward the sun about 1), w the height over the foot in squares of
// the grid. `toward` is the way to the sun on the map (unit); `cover` 0 .. 1 thins the row.
// The light: the discs near the roof are lit, down to a depth of each column's own, and each is drawn again a little nearer the sun. The union
// of these is the lit part: its lower edge is a row of arcs too, and where no lit disc reaches is the shade.
float4 SkyHeap(float2 at, SkyHeapRow row, float2 toward, float cover)
{
    const float cells = at.x * row.count;
    const float cell = floor(cells);
    const float id = cell - row.count * floor(cell / row.count); // the ring closes: the last cell is beside the first
    const float size = 6.2831853f / (row.count * row.billows);   // a square of the grid on the map
    const float y = (at.y - row.base) / size;
    float4 heap = float4(SKY_HEAP_LEAST, SKY_HEAP_LEAST, 0.0f, y);
    const float top = lerp(row.low, row.high, SkyHash3(float3(id, 1.0f, row.seed))) / size;
    if (y < -1.0f || y > top * 1.15f + 1.5f || SkyHash3(float3(id, 2.0f, row.seed)) > row.share * cover)
    {
        return heap; // under its foot, over its top or no heap: the open sky costs three hashes
    }
    const float x = (cells - cell) * row.billows;
    // its half width and middle: the widest heap with its largest disc ends inside the cell, so no cell asks its neighbour for a heap
    const float wide = lerp(0.20f, 0.33f, SkyHash3(float3(id, 3.0f, row.seed))) * row.billows;
    const float middle = lerp(0.45f, 0.55f, SkyHash3(float3(id, 4.0f, row.seed))) * row.billows;
    const float side = SkyHash3(float3(id, 5.0f, row.seed)) < 0.5f ? -1.0f : 1.0f;
    const float ix = floor(x - 0.5f);
    const float iy = floor(y - 0.5f);
    for (int i = -1; i <= 2; ++i)
    {
        const float cx = ix + (float)i;
        const float column = cx + id * row.billows;
        const float turret = lerp(0.72f, 1.12f, SkyHash3(float3(column, 3.0f, row.seed))); // the roof of each column a little higher or lower
        const float curtain = lerp(0.3f, 0.8f, SkyHash3(float3(column, 4.0f, row.seed)));
        for (int j = -1; j <= 2; ++j)
        {
            const float3 c = float3(column, iy + (float)j, row.seed);
            const float px = cx + 0.1f + 0.8f * SkyHash3(c + float3(0.0f, 0.0f, 5.0f));
            const float py = iy + (float)j + 0.1f + 0.8f * SkyHash3(c + float3(0.0f, 0.0f, 9.0f));
            const float roof = SkyHeapRoof(px - middle, top * turret, wide, side);
            if (py < roof && py > -SKY_HEAP_HANG && roof > SKY_HEAP_LEAST_ROOF)
            {
                const float dx = x - px;
                const float dy = y - py;
                const float r2 = lerp(0.5f, 1.15f, SkyHash3(c));
                const float deep = r2 - dx * dx - dy * dy;
                if (deep > heap.x)
                {
                    heap.x = deep;
                    heap.z = dx * toward.x + dy * toward.y;
                }
                const float sunward = 0.5f * roof * (px - middle) / wide * toward.x; // a low sun lights the side toward it farther down
                if (roof - py < SKY_HEAP_CAP + SKY_HEAP_CURTAIN * roof * curtain + sunward)
                {
                    const float lx = dx - SKY_HEAP_LIFT * toward.x;
                    const float ly = dy - SKY_HEAP_LIFT * toward.y;
                    heap.y = max(heap.y, r2 - lx * lx - ly * ly);
                }
            }
        }
    }
    const float small = SKY_HEAP_SMALL * SkyBillows(3.0f * x + 3.0f * id * row.billows, 3.0f * y, 0.0f, row.seed + 1.0f).x;
    const float under = max(-y, 0.0f); // the discs that hang under the foot are cut nearly level
    heap.x = max(heap.x + small - SKY_HEAP_LEVEL * under * under, SKY_HEAP_LEAST);
    heap.y = max(heap.y + 1.6f * small, SKY_HEAP_LEAST);
    return heap;
}

// The shaded side of a heap: the light of the sky there, `value` of it (the set's sky_cloud_shade), and a little of the light `sun`, of which the
// lit side takes `take` (sky_cloud_light). By day the cyan of the low sky, round a low sun (`low` 1, SkySunLow) the violet of the zenith.
float3 SkyHeapShade(float3 zenith, float3 horizon, float value, float3 sun, float take, float low)
{
    return lerp(lerp(zenith, horizon, lerp(0.8f, 0.15f, low)) * value, sun, 0.17f * take);
}

// The sky `sky` with a heap of SkyHeap over it, `width` how much each number of `heap` changes over a pixel (every cut is one pixel wide, AAStep):
// `lit` and `shade` its two tones; `rim` the colour of the band inside its outline toward a low sun, laid on by `rimAmount` 0 .. 1; `air` the bare
// sky behind it, which its foot goes into a part of the way and the whole of it by `far` 0 .. 1. `amount` 0 .. 1 of all of it.
float3 SkyHeapPaint(float3 sky, float4 heap, float4 width, float3 lit, float3 shade, float3 rim, float rimAmount, float3 air, float far, float amount)
{
    float3 colour = lerp(shade, lit, AAStep(0.0f, heap.y, width.y));
    const float low = 1.0f - smoothstep(-0.4f, 1.6f, heap.w);
    colour = lerp(colour, air, far + (1.0f - far) * SKY_HEAP_FOOT * low);
    // the pixels from the outline inward: the depth over its change per pixel
    const float band = 1.0f - AAStep(SKY_HEAP_RIM * (1.0f - far), heap.x / max(width.x, 1.0e-4f), 1.0f);
    colour = lerp(colour, rim, band * smoothstep(0.1f, 0.5f, heap.z) * (1.0f - low) * rimAmount * (1.0f - far));
    return lerp(sky, colour, AAStep(0.0f, heap.x, width.x) * amount);
}

// ---- The map of the sky (DESIGN 6.6): the sky over the horizon drawn once a picture into a texture with its mip chain, for the sea to
// mirror (atmosphere.hlsli SkyMapAt, shaders/models.hlsl PSSkyMap, render/ModelsSkyMap.cpp). Across: the bearing of the ray, all round
// (the texture wraps, so there is no seam). Down: the root of its angle over the horizon, 0 at the horizon and 1 straight up, so the rows
// lie closest at the horizon, whose sky a low eye sees in the sea.
#define SKY_MAP_WIDTH 1024      // UNITS: texels. KEEP IN SYNC: render/SkyMap.h kSkyMapWidth ...
#define SKY_MAP_HEIGHT 256      // ... and kSkyMapHeight (tests/test_sky.cpp checks both)
#define SKY_MAP_TEXEL 0.006136f // UNITS: radians: a texel across at the horizon, 2 pi / SKY_MAP_WIDTH

// The place of the ray `ray` (unit, over the horizon) in the map (texture coordinates).
float2 SkyMapUv(float3 ray)
{
    const float flat = sqrt(ray.x * ray.x + ray.z * ray.z);
    const float bearing = atan2(ray.x, ray.z + 1.0e-7f); // (straight up: any bearing, never 0 / 0)
    const float height = atan2(max(ray.y, 0.0f), flat);
    return float2(bearing / 6.2831853f + 0.5f, sqrt(height / 1.5707963f));
}

// The ray at the place `uv` of the map: SkyMapUv turned round.
float3 SkyMapRay(float2 uv)
{
    const float bearing = (uv.x - 0.5f) * 6.2831853f;
    const float height = 1.5707963f * uv.y * uv.y;
    return float3(sin(bearing) * cos(height), sin(height), cos(bearing) * cos(height));
}

// The level of the map (0 the whole one, each next half as fine) that is the mean of the sky over rays spread by `spread` radians (their
// deviation): a texel of level n is the mean of 2^n texels each way, and the linear filter between texels widens it to a deviation of half
// a texel of that level. The level taken is where a texel is as wide as the spread, half the blur of a real sea: at the whole of it (a
// texel twice the spread) the clouds in the noon sea seen from the lighthouse were a haze without form.
float SkyMapLevel(float spread)
{
    return max(log2(max(spread, 1.0e-6f) / SKY_MAP_TEXEL), 0.0f);
}

#endif
