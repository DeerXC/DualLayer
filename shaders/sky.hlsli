// sky.hlsli - the content of the sky of the look (docs/DESIGN.md 6.3, 6.11): painted clouds in both moments, and the stars and a falling star
//             of the clear night of B. Everything comes from the direction of the ray of sight; there is no texture.
// Clouds:     the ray is followed to a plane SKY_CLOUD_HEIGHT over the island and a sum of value noise (four octaves) is read there; where it
//             is over a threshold there is cloud. They pile toward the horizon and leave the sky overhead open. The side that faces the light
//             is found by reading the noise a second time a little toward the light: where the cloud thins toward the light, that side is lit.
//             The light falls in two hard steps, as on the stone (6.10), with a bright rim at the edge of a cloud near the sun or the moon.
// Stars:      a grid of cells on the ray; a cell holds a star or not by a hash, at a place and a brightness of its own hash; it twinkles.
// Falling:    the time is cut into periods; a period holds a falling star or not by a hash, with its own start and way across the sky.
// Pure:       every function takes what it needs (the time, the size of a pixel on the sphere of rays): tests/test_style.cpp runs them as C++
//             through tests/hlsl_shim.h. The registers are read in shaders/models.hlsl (AtmosphereColour).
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

// 0 .. 1: how much cloud the ray meets; none under the horizon. The edge is short, like a painted one.
float SkyCloudCover(float3 ray, float time)
{
    if (ray.y <= 0.0f)
    {
        return 0.0f;
    }
    const float3 p = SkyCloudPoint(ray, time);
    const float t = SkyCloudThreshold(ray.y);
    return smoothstep(t, t + 0.08f, SkyCloudField(p.x, p.z)) * smoothstep(0.0f, 0.05f, ray.y);
}

// 0 .. 1: how much of the light falls on the cloud the ray meets, in the painted steps of the look: 0.35 in the shade, 0.7 half lit, 1 lit. The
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
    return 0.35f + 0.35f * smoothstep(0.40f, 0.52f, slope) + 0.30f * smoothstep(0.60f, 0.74f, slope);
}

// The sky `sky` with the clouds painted over it. `cover` and `lit` are SkyCloudCover and SkyCloudLight of the ray; `light` the colour of the sun
// or the moon; `shade` the colour of the side of a cloud away from it; `glow` 0 .. 1, how near the ray is to the light (it brightens a rim at
// the edge); `amount` 0 .. 1 of all of it. Near the horizon the clouds go into the colour of the haze.
float3 SkyCloudPaint(float3 sky, float3 ray, float cover, float lit, float3 light, float3 shade, float3 haze, float glow, float amount)
{
    const float rim = cover * (1.0f - cover) * 4.0f * glow;
    float3 colour = lerp(shade, light, lit) + light * (rim * 0.8f);
    colour = lerp(colour, haze, (1.0f - smoothstep(0.02f, 0.30f, ray.y)) * 0.55f);
    return lerp(sky, colour, cover * amount);
}

// The light of one layer of stars on the ray: `cells` cells across the sphere of rays, a star in a share of them, `pixel` the size of a pixel on
// the sphere (a star is a pixel or two wide whatever the screen), `share` the share of the cells that hold one, `seed` a layer of its own. A few are bright, most are faint; each twinkles.
float SkyStarLayer(float3 ray, float cells, float share, float seed, float pixel, float time)
{
    const float3 q = ray * cells;
    const float3 c = float3(floor(q.x), floor(q.y), floor(q.z));
    const float h = SkyHash3(c + float3(seed, seed, seed));
    if (h > share)
    {
        return 0.0f;
    }
    const float3 at = c + float3(0.2f + 0.6f * SkyHash3(c + float3(1.7f, 0.0f, 0.0f)), 0.2f + 0.6f * SkyHash3(c + float3(0.0f, 3.1f, 0.0f)),
                                 0.2f + 0.6f * SkyHash3(c + float3(0.0f, 0.0f, 5.3f)));
    const float d = length(q - at) / cells;
    const float bright = pow(SkyHash3(c + float3(9.7f, 2.3f, 4.1f)), 4.0f);
    const float twinkle = 0.7f + 0.3f * sin(time * (1.3f + 3.0f * h) + h * 40.0f);
    return (1.0f - smoothstep(0.0f, pixel * 1.3f, d)) * (0.10f + 1.4f * bright) * twinkle;
}

// The stars on the ray: two layers (few and brighter, many and fainter), none near the horizon, where the haze is.
float SkyStars(float3 ray, float pixel, float time)
{
    if (ray.y <= 0.0f)
    {
        return 0.0f;
    }
    const float s = SkyStarLayer(ray, 120.0f, 0.10f, 0.0f, pixel, time) + 0.5f * SkyStarLayer(ray, 300.0f, 0.03f, 11.0f, pixel, time);
    return s * smoothstep(0.04f, 0.30f, ray.y);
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

#endif
