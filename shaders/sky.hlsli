// sky.hlsli - the content of the sky of the look (docs/DESIGN.md 6.3, 6.11): painted clouds in both moments, and the stars and a falling star
//             of the clear night of B. Everything comes from the direction of the ray of sight; there is no texture.
// Clouds:     the ray is followed to a plane SKY_CLOUD_HEIGHT over the island and a sum of value noise (four octaves) is read there; where it
//             is over a threshold there is cloud. They pile toward the horizon and leave the sky overhead open. The side that faces the light
//             is found by reading the noise a second time a little toward the light: where the cloud thins toward the light, that side is lit.
//             The light falls in two hard steps, as on the stone (6.10), with a bright rim at the edge of a cloud near the sun or the moon.
// Banks:      the low clouds over the horizon, as backgrounds of the references paint them: soft flat banks with a billowing top, not
//             balls. Their shape is a sum of 3D value noise read on the direction of the ray round the horizon (so that it has no seam), squashed
//             upright (wider than tall), cut by a top that wanders round the ring; it is denser lower and fades out at the top, so the edge
//             billows by itself. The light is found as on the high clouds, by reading the density again a little toward the light (and up): a
//             soft gradient from a lit top to a shaded foot, and a bright rim where a thin edge faces the sun or the moon (none on the far side
//             of the sky: a rim of the sun's colour is the edge of a cloud on the sun's side, docs/DESIGN.md 6.3). Two banks: a far one,
//             low, fine and pale in the haze, and a near one, larger and stronger.
// Milky Way:  the clear night of B over a small island with no town lights: a band of light along a great circle of the sky, clumped by
//             noise, cut by a dark lane of dust.
// Stars:      a grid of cells on the ray; a cell holds a star or not by a hash, at a place, a size and a tint of its own hash; it twinkles.
// Falling:    the time is cut into periods; a period holds a falling star or not by a hash, with its own start and way across the sky.
// Pure:       every function takes what it needs (the time, the size of a pixel on the sphere of rays): tests/test_style.cpp runs them as C++
//             through tests/hlsl_shim.h. The registers are read in shaders/atmosphere.hlsli (AtmosphereColour).
// Needs:      shaders/lighting.hlsli first (CloudNoise).
#ifndef DL_SKY_HLSLI
#define DL_SKY_HLSLI

// UNITS: metres: the height of the plane of the far clouds over the island
#define SKY_CLOUD_HEIGHT 900.0f

// A number in 0 .. 1 of a point of space, the same for the same point.
float SkyHash3(float3 p)
{
    return frac(sin(p.x * 12.9898f + p.y * 78.233f + p.z * 37.719f) * 43758.5453f);
}

// The noise of the clouds at (x, z) of their plane: four octaves of value noise, each twice as fine and half as strong; 0 .. 1. Each octave is
// turned by about 37 degrees from the one before: the cells of value noise are squares on one grid, and octaves on the same grid add up to
// blocks that can be seen; turned, their edges never line up.
float SkyCloudField(float x, float z)
{
    float n = 0.0f;
    float amplitude = 0.5f;
    float u = x;
    float w = z;
    for (int i = 0; i < 4; ++i)
    {
        n += amplitude * CloudNoise(u + 17.0f * i, w + 31.0f * i);
        const float nu = (0.8f * u - 0.6f * w) * 2.03f;
        const float nw = (0.6f * u + 0.8f * w) * 2.03f;
        u = nu;
        w = nw;
        amplitude *= 0.5f;
    }
    return n / 0.9375f;
}

// Where the ray meets the plane of the clouds, in the noise's units (a cloud is a few hundred metres), drifting with the time. A ray that is
// nearly level is held at an altitude of 0.02, so that the clouds at the horizon are long and flat and do not run to infinity.
float3 SkyCloudPoint(float3 ray, float time)
{
    const float k = SKY_CLOUD_HEIGHT / max(ray.y, 0.02f);
    return float3(ray.x * k * 0.0012f + time * 0.003f, 0.0f, ray.z * k * 0.0012f + time * 0.0011f);
}

// How much the noise must reach to be a cloud at the altitude `altitude` of the ray (its y): low over the horizon (banks of cloud), high overhead
// (an open sky).
float SkyCloudThreshold(float altitude)
{
    return lerp(0.47f, 0.62f, smoothstep(0.04f, 0.55f, altitude));
}

// 0 .. 1: how much cloud the ray meets; none under the horizon. The edge is short and fairly hard, like a painted one (6.3).
float SkyCloudCover(float3 ray, float time)
{
    if (ray.y <= 0.0f)
    {
        return 0.0f;
    }
    const float3 p = SkyCloudPoint(ray, time);
    const float t = SkyCloudThreshold(ray.y);
    return smoothstep(t, t + 0.006f, SkyCloudField(p.x, p.z)) * smoothstep(0.0f, 0.05f, ray.y);
}

// 0 .. 1: how much of the light falls on the cloud the ray meets, in the two painted steps of the clouds (6.3): 0.25 in the shade, 1 lit. The
// noise is read again a little toward the light (along the plane): where it is thinner there, the side of the cloud turned to the light is
// seen.
float SkyCloudLight(float3 ray, float3 toLight, float time)
{
    const float3 p = SkyCloudPoint(ray, time);
    float lx = toLight.x;
    float lz = toLight.z;
    const float flat = sqrt(lx * lx + lz * lz);
    lx = flat > 1.0e-4f ? lx / flat : 0.0f;
    lz = flat > 1.0e-4f ? lz / flat : 0.0f;
    const float here = SkyCloudField(p.x, p.z);
    const float there = SkyCloudField(p.x + lx * 0.18f, p.z + lz * 0.18f);
    const float slope = saturate((here - there) * 5.0f + 0.5f); // 1: thinning toward the light
    return 0.25f + 0.75f * smoothstep(0.495f, 0.505f, slope);
}

// 0 .. 1: the band just inside the edge of a cloud, where its rim is: the noise a little over the threshold of SkyCloudCover (a band of
// a few pixels), none deeper in the cloud.
float SkyCloudRim(float3 ray, float time)
{
    const float3 p = SkyCloudPoint(ray, time);
    const float inside = SkyCloudField(p.x, p.z) - SkyCloudThreshold(ray.y);
    return smoothstep(0.0f, 0.004f, inside) * (1.0f - smoothstep(0.008f, 0.014f, inside));
}

// The sky `sky` with the clouds painted over it. `cover` and `lit` are SkyCloudCover and SkyCloudLight of the ray; `light` the colour of the lit
// side of a cloud; `shade` the colour of the side away from it; `rimLight` the colour of the sun or the moon on the rim of an edge, laid over
// the body by `rim` 0 .. 1 (the band of SkyCloudRim on the lit side, as near the light as the ray is: a dark cloud of the sunset keeps a coral
// or gold rim, 6.3); `amount` 0 .. 1 of all of it. Near the horizon the clouds go into the colour of the haze.
float3 SkyCloudPaint(float3 sky, float3 ray, float cover, float lit, float3 light, float3 shade, float3 rimLight, float3 haze, float rim,
                     float amount)
{
    float3 colour = lerp(lerp(shade, light, lit), rimLight * 1.4f, saturate(rim)); // the rim takes the place of the body
    colour = lerp(colour, haze, (1.0f - smoothstep(0.02f, 0.30f, ray.y)) * 0.55f);
    return lerp(sky, colour, cover * amount);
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

// Five octaves of SkyNoise3, each twice as fine and half as strong, each turned about the upright axis and moved so that the grids of the
// octaves never line up (as SkyCloudField does in the plane); 0 .. 1.
float SkyFbm3(float3 p)
{
    float n = 0.0f;
    float amplitude = 0.5f;
    float3 q = p;
    for (int i = 0; i < 5; ++i)
    {
        n += amplitude * SkyNoise3(q);
        q = float3(q.x * 1.6f - q.z * 1.2f, q.y * 2.0f, q.x * 1.2f + q.z * 1.6f) + float3(7.3f, 1.7f, 3.1f);
        amplitude *= 0.5f;
    }
    return n / 0.96875f;
}

// How deep the ray is in a bank (above 0: in it; it is 0 at the edge): the noise read round the horizon at `scale` (features of about
// 1 / scale radians across, a third of that upright), a top of `tall` radians that wanders round the ring, denser lower down.
float SkyBankDepth(float3 ray, float scale, float tall, float seed)
{
    const float flat = max(sqrt(ray.x * ray.x + ray.z * ray.z), 1.0e-4f);
    const float3 around = float3(ray.x / flat, 0.0f, ray.z / flat); // the direction round the horizon: no seam anywhere
    const float altitude = ray.y;
    const float top = tall * (0.4f + 0.6f * SkyFbm3(around * 1.5f + float3(seed, seed * 0.37f, 0.0f)));
    const float n = SkyFbm3(float3(around.x * scale, altitude * scale * 3.0f, around.z * scale) + float3(seed * 1.3f, 0.0f, seed));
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

// The stars on the ray (linear colour, to be added), sparse as 6.11 asks: about 8 in 100 by 100 pixels at 1080 lines (cells of 1/40 of a
// radian, about three in ten holding a star), of mixed size, 2 to 5 pixels across (`pixel` the size of a pixel on the sphere of rays, so the
// same at any resolution), with a little soft glow; mostly white, one in twelve magenta and one in twelve cyan. Each twinkles; none near the
// horizon, where the haze is.
float3 SkyStars(float3 ray, float pixel, float time)
{
    if (ray.y <= 0.0f)
    {
        return float3(0.0f, 0.0f, 0.0f);
    }
    const float cells = 40.0f;
    const float3 q = ray * cells;
    const float3 c = float3(floor(q.x), floor(q.y), floor(q.z));
    const float h = SkyHash3(c);
    if (h > 0.30f)
    {
        return float3(0.0f, 0.0f, 0.0f);
    }
    const float3 at = c + float3(0.3f + 0.4f * SkyHash3(c + float3(1.7f, 0.0f, 0.0f)), 0.3f + 0.4f * SkyHash3(c + float3(0.0f, 3.1f, 0.0f)),
                                 0.3f + 0.4f * SkyHash3(c + float3(0.0f, 0.0f, 5.3f)));
    // the star on the sphere of rays (its direction): every star of a cell is seen whole, and its glow ends well inside the cell
    const float d = length(ray - normalize(at));
    const float bright = pow(SkyHash3(c + float3(9.7f, 2.3f, 4.1f)), 3.0f); // most small, a few large
    const float radius = pixel * (1.3f + 1.2f * bright); // a diameter of 2 to 5 pixels as the eye takes the core
    const float core = 1.0f - smoothstep(0.5f * radius, radius, d);
    const float glow = 1.0f - smoothstep(radius, 2.0f * radius, d);
    const float twinkle = 0.85f + 0.15f * sin(time * (1.3f + 3.0f * h) + h * 40.0f);
    const float tintHash = SkyHash3(c + float3(13.1f, 7.9f, 2.2f));
    const float3 tint = tintHash < 0.083f ? float3(1.0f, 0.62f, 0.95f) : (tintHash < 0.167f ? float3(0.62f, 0.95f, 1.0f) : float3(0.9f, 0.94f, 1.0f));
    return tint * ((core * (0.6f + 0.6f * bright) + glow * 0.08f) * twinkle * smoothstep(0.04f, 0.30f, ray.y));
}

// a x b
float3 SkyCross(float3 a, float3 b)
{
    return float3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
}

// The light of the Milky Way on the ray (linear colour, to be added): a band about 15 degrees wide along a great circle that crosses the sky
// high and aslant, brighter and bluer-white in its middle, clumped, cut by a lane of dust; none at the horizon.
float3 SkyMilkyWay(float3 ray)
{
    if (ray.y <= 0.0f)
    {
        return float3(0.0f, 0.0f, 0.0f);
    }
    const float3 n = normalize(float3(0.42f, 0.38f, -0.82f)); // the normal of the plane of the galaxy
    const float3 e1 = normalize(float3(-n.z, 0.0f, n.x));
    const float3 e2 = SkyCross(n, e1);
    const float d = dot(ray, n);
    const float u = dot(ray, e1);
    const float v = dot(ray, e2);
    const float width = 0.12f + 0.06f * CloudNoise(u * 2.5f + 3.0f, v * 2.5f + 1.0f);
    const float t = abs(d) / width;
    const float core = 1.0f - smoothstep(0.0f, 1.0f, t);
    const float clumps = SkyCloudField(u * 4.0f + 2.0f, v * 4.0f + d * 3.0f);
    float glow = core * core * (0.3f + 0.9f * smoothstep(0.35f, 0.75f, clumps));
    const float lane = smoothstep(0.5f, 0.66f, SkyCloudField(u * 7.0f + 5.0f, v * 7.0f + d * 18.0f)) * (1.0f - smoothstep(0.0f, 0.5f, t));
    glow *= 1.0f - 0.8f * lane;
    const float3 colour = lerp(float3(0.30f, 0.34f, 0.78f), float3(0.86f, 0.80f, 0.96f), core * clumps);
    return colour * (glow * 0.45f) * smoothstep(0.03f, 0.35f, ray.y);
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
// the next, as a painted sky has them. The bands are wide (cream at about 25 degrees, peach at about 45, pink at about 60), so
// that the view of the harbour, which looks about 60 degrees away from the evening sun, holds the last of the cream and the rest.
float3 SkyRingColour(float angle)
{
    const float3 white = float3(0.95f, 0.90f, 0.82f);
    const float3 cream = float3(0.88f, 0.71f, 0.49f);
    const float3 peach = float3(0.95f, 0.58f, 0.42f);
    const float3 pink = float3(0.84f, 0.48f, 0.55f);
    float3 ring = lerp(white, cream, smoothstep(0.30f, 0.42f, angle));
    ring = lerp(ring, peach, smoothstep(0.54f, 0.62f, angle));
    return lerp(ring, pink, smoothstep(0.94f, 1.04f, angle));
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

// The overcast of the storm night (6.11): one deck of slate cloud over the whole sky in four steps of value (the cloud field read a
// little larger than the high clouds and cut into quarters) round the value of the bare sky `bare`. Each step is a constant ratio
// brighter than the one under it: the lightness the eye sees goes about as the cube root of the light, so equal ratios are equal steps
// to the eye (1.6 is about 0.06 of OKLab L on the night's sky, 0.03 to 0.04 after the rain's overcast and the grade). Laid over
// the painted sky `sky` (its clouds and banks) by `amount` 0 .. 1; no disc of the moon: near it (`toMoon`) only the upper edge of
// each step is lighter, a brighter edge of cloud.
float3 SkyOvercastDeck(float3 sky, float3 bare, float3 ray, float3 toMoon, float time, float amount)
{
    if (amount <= 0.0f || ray.y <= 0.0f)
    {
        return sky;
    }
    const float3 p = SkyCloudPoint(ray, time);
    const float field = saturate((SkyCloudField(p.x * 0.6f, p.z * 0.6f) - 0.5f) * 2.2f + 0.5f); // spread over the four steps
    const float steps = floor(field * 4.0f);                          // 0 .. 3 (4 only at a field of exactly 1)
    const float tone = 0.55f * pow(1.6f, min(steps, 3.0f));           // the four steps, each 1.6 times the one under it
    const float edge = smoothstep(0.80f, 0.97f, field * 4.0f - steps); // the top of each step
    const float nearMoon = pow(saturate(dot(ray, toMoon)), 12.0f);
    const float3 deck = bare * (tone + 0.35f * edge * nearMoon);
    return lerp(sky, deck, saturate(amount));
}

#endif
