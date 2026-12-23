// sky.hlsli - the content of the sky of the look (docs/DESIGN.md 6.3, 6.11): the clouds of every moment, the banks over the horizon, the
//             stars and a falling star of the clear night, the rings round a low sun and the overcast of the storm night. Everything comes
//             from the direction of the ray of sight; the cumulus reads two noise textures (render/CloudNoise.h), the rest none.
// Clouds:     one layer of cumulus between SKY_CLOUD_FLOOR and SKY_CLOUD_TOP over the sea, drifting with the wind. Its shape follows
//             Schneider's real-time volumetric cloudscapes (2015, 2017): a Perlin-Worley base eroded by low Worley octaves, a height
//             gradient of the cumulus type (a flat floor, a rounded top), a coverage remap by a wide weather map (clouds in groups with
//             gaps), and Worley detail that eats the edge into billows (SkyCloudShape). The ray of sight is marched to the first point
//             inside a cloud (SkyCloudMarch); the light there is the sun left after the cloud toward it (Beer-Lambert), with three
//             octaves of multiple scattering (Hillaire 2016, SkyCloudLightShare) and the powder term (Schneider, SkyCloudPowder); the
//             rim is a thin band just inside the silhouette on the sun's side, in a colour of its own; and the result is cut into the
//             toon steps of the look, lit, shade and the rim (SkyCloudSteps).
// Banks:      the low clouds over the horizon, as backgrounds of the references paint them: soft flat banks with a billowing top, not
//             balls. Their shape is a sum of 3D value noise read on the direction of the ray round the horizon (so that it has no seam), squashed
//             upright (wider than tall), cut by a top that wanders round the ring; it is denser lower and fades out at the top, so the edge
//             billows by itself. The light is found by reading the density again a little toward the light (and up): a
//             soft gradient from a lit top to a shaded foot, and a bright rim where a thin edge faces the sun or the moon (none on the far side
//             of the sky: a rim of the sun's colour is the edge of a cloud on the sun's side, docs/DESIGN.md 6.3). Two banks: a far one,
//             low, fine and pale in the haze, and a near one, larger and stronger.
// Stars:      a grid of cells on the ray; a cell holds a star or not by a hash, at a place, a size and a tint of its own hash; it twinkles.
// Falling:    the time is cut into periods; a period holds a falling star or not by a hash, with its own start and way across the sky.
// Pure:       every function takes what it needs (the time, the size of a pixel on the sphere of rays): tests/test_style.cpp runs them as C++
//             through tests/hlsl_shim.h. The registers are read in shaders/atmosphere.hlsli (AtmosphereColour, SkyContent).
// Needs:      shaders/lighting.hlsli first (CloudNoise, the 2D value noise of the overcast deck), and SkyCloudBaseAt and SkyCloudDetailAt
//             (float4 of float3 uvw, one tile per unit): the two noise textures of the cumulus read wrapped and trilinear, from the
//             textures in shaders/models.hlsl, from the same bytes on the CPU in tests/test_style.cpp.
#ifndef DL_SKY_HLSLI
#define DL_SKY_HLSLI

#define SKY_SUN_CORE 220.0f // the power of the cosine of the bright core of the halo round the sun or the moon (atmosphere.hlsli) ...
#define SKY_SUN_DISC 0.8f   // ... and the part of its light where it reads as the disc: the sun's width the column on the water is measured by
                            // (reflect.hlsli COLUMN_ACROSS)

// UNITS: kilometres over the sea: the flat floor of the layer of cumulus and its top (the eye is at most a few tens of metres up: the
// march starts at the sea)
#define SKY_CLOUD_FLOOR 1.2f
#define SKY_CLOUD_TOP 2.4f
// UNITS: kilometres: the most of a ray's way through the layer that is marched; a ray near the horizon crosses it for tens of kilometres,
// where the haze hides the clouds anyway
#define SKY_CLOUD_REACH 14.0f
// UNITS: 1 / kilometre: the light a cloud of full density takes per kilometre (the extinction coefficient of Beer-Lambert)
#define SKY_CLOUD_EXTINCTION 8.0f
// The samples of the march across the layer (SkyCloudMarch)
#define SKY_CLOUD_STEPS 12
// UNITS: kilometres: the side of one tile of the base noise (a heap of about a third of it), of the detail noise (its billows), and of
// the weather map (a group of clouds and the gap beside it)
#define SKY_CLOUD_BASE_TILE 10.0f
#define SKY_CLOUD_DETAIL_TILE 1.3f
#define SKY_CLOUD_WEATHER_TILE 31.0f
// How much of the edge the detail may eat (Schneider's 0.2 is for soft volumes; a toon edge needs deeper billows to show them)
#define SKY_CLOUD_ERODE 0.35f
// UNITS: kilometres: the detail fades out between half of this and this from the eye (farther, a billow is under a pixel)
#define SKY_CLOUD_DETAIL_FAR 10.0f
// The density of the cloud is its shape times this, up to 1: dense a short way inside the edge (a cumulus has a skin)
#define SKY_CLOUD_SKIN 6.0f
// The forward scattering of the droplets (the g of Henyey-Greenstein)
#define SKY_CLOUD_G 0.6f
// UNITS: kilometres: the walk toward the sun
#define SKY_CLOUD_SUN_WALK 0.6f
// UNITS: kilometres: the half step of the central differences of the normal of the rim
#define SKY_CLOUD_NORMAL_STEP 0.05f
// UNITS: pixels: the width of the rim inside the silhouette
#define SKY_CLOUD_RIM_PIXELS 3.0f
// The narrow lobe of the silver lining: its g and its weight against the broad lobe of SKY_CLOUD_G
#define SKY_CLOUD_SILVER_G 0.9f
#define SKY_CLOUD_SILVER 0.3f
// The probe along the ray of sight at the surface, as a part of the distance to it (the same number of pixels near and far)
#define SKY_CLOUD_EDGE_PROBE 0.016f
// How far the powder darkens the light where the ray only grazes the cloud (0 none)
#define SKY_CLOUD_POWDER 0.6f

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
// `v` moved from the range lo .. hi to newLo .. newHi, straight, not clamped (a value under lo lands under newLo).
float SkyRemap(float v, float lo, float hi, float newLo, float newHi)
{
    return newLo + (v - lo) * (newHi - newLo) / (hi - lo);
}

// UNITS: kilometres: how far the field of cloud has drifted with the wind after `time` seconds (a wind of about 7 metres a second)
float3 SkyCloudWind(float time)
{
    return float3(time * 0.0067f, 0.0f, time * 0.0025f);
}

// The height gradient of the cumulus type: 0 at the floor of the layer, 1 within its lowest 7 percent (a flat floor), falling from a
// third of the way up to 0 at the top, so that only the strongest heaps reach high (a rounded top). `h` 0 at the floor, 1 at the top.
float SkyCumulusGradient(float h)
{
    return smoothstep(0.0f, 0.07f, h) * (1.0f - smoothstep(0.35f, 1.0f, h));
}

// The base shape of the layer of cumulus at the point p (kilometres, the eye at the origin), before the detail: above 0 inside a cloud,
// the more the deeper, below 0 outside. `cover` 0 .. 1 is the coverage before the weather map (0 none); the field drifts with the wind
// (`time`, seconds). A smooth field (its features a few kilometres across): the rim takes its normal from it (SkyCloudRim).
// 1. the base: the Perlin-Worley (R) eroded by the low Worley octaves (G, B, A): remapped from (their sum - 1) .. 1, so that where the
//    Worley sum is high the Perlin-Worley must be higher to stay (separate heaps, not one sheet);
// 2. the height gradient: a flat floor and a rounded top;
// 3. the coverage remap: only a base over 1 - coverage is cloud, stretched back to 0 .. 1; the coverage is `cover` times the weather
//    map, a wide Worley field, so clouds stand in groups with open sky between.
float SkyCloudBaseShape(float3 p, float cover, float time)
{
    const float h = (p.y - SKY_CLOUD_FLOOR) / (SKY_CLOUD_TOP - SKY_CLOUD_FLOOR); // 0 at the floor, 1 at the top
    if (h <= 0.0f || h >= 1.0f)
    {
        return -1.0f;
    }
    const float3 q = p + SkyCloudWind(time);
    const float weather = SkyCloudBaseAt(float3(q.x, 0.0f, q.z) / SKY_CLOUD_WEATHER_TILE).y;
    const float coverage = saturate(cover * SkyRemap(weather, 0.2f, 0.7f, 0.6f, 1.4f));
    const float4 base = SkyCloudBaseAt(q / SKY_CLOUD_BASE_TILE);
    const float low = base.y * 0.625f + base.z * 0.25f + base.w * 0.125f;
    // the eroded base spends about 0.6 .. 0.9 (tests/test_style.cpp prints it): stretched to 0 .. 1, so a coverage is about a share
    const float eroded = SkyRemap(base.x, low - 1.0f, 1.0f, 0.0f, 1.0f);
    const float heap = SkyRemap(eroded, 0.6f, 0.9f, 0.0f, 1.0f) * SkyCumulusGradient(h);
    return SkyRemap(heap, 1.0f - coverage, 1.0f, 0.0f, 1.0f);
}

// The shape of the layer of cumulus at p: the base shape (SkyCloudBaseShape) with the detail, inverted Worley octaves at a small tile
// taken off the edge, as round billows on the sides and the top and as wisps (the inverse) at the floor; a point that the base leaves
// outside is not read (the detail only takes away).
float SkyCloudShape(float3 p, float cover, float time)
{
    const float cloud = SkyCloudBaseShape(p, cover, time);
    if (cloud <= 0.0f)
    {
        return cloud;
    }
    const float h = (p.y - SKY_CLOUD_FLOOR) / (SKY_CLOUD_TOP - SKY_CLOUD_FLOOR);
    const float4 detail = SkyCloudDetailAt((p + SkyCloudWind(time)) / SKY_CLOUD_DETAIL_TILE);
    const float fine = detail.x * 0.625f + detail.y * 0.25f + detail.z * 0.125f;
    const float near = 1.0f - smoothstep(0.5f, 1.0f, length(p) / SKY_CLOUD_DETAIL_FAR);
    const float erode = lerp(fine, 1.0f - fine, saturate(h * 10.0f)) * SKY_CLOUD_ERODE * near;
    return SkyRemap(cloud, erode, 1.0f, 0.0f, 1.0f);
}

// The density of the cloud at p: 0 outside, 1 from a short way inside the edge on (a cumulus is dense to its skin).
float SkyCloudDensity(float3 p, float cover, float time)
{
    return saturate(SkyCloudShape(p, cover, time) * SKY_CLOUD_SKIN);
}

// The optical depth (the extinction times the density, summed over the way) from p along `dir` for `reach` kilometres, in `samples`
// pieces whose lengths double (the first an eighth of the next three together for four): fine near p, where a small fold casts its
// shadow, coarse far off.
float SkyCloudDepth(float3 p, float3 dir, float reach, int samples, float cover, float time)
{
    float piece = reach / (float)((1 << samples) - 1); // 1 + 2 + 4 + .. = 2^samples - 1 pieces of the first's length
    float start = 0.0f;
    float depth = 0.0f;
    for (int j = 0; j < samples; ++j)
    {
        depth += SkyCloudDensity(p + dir * (start + 0.5f * piece), cover, time) * piece;
        start += piece;
        piece *= 2.0f;
    }
    return depth * SKY_CLOUD_EXTINCTION;
}

// Henyey-Greenstein: how much of the light a cloud scatters at the angle whose cosine is `cosine` from its way (1: straight on),
// (1 - g^2) / (1 + g^2 - 2 g cos)^1.5, scaled so that a cloud that scatters evenly everywhere gives 1 (the 4 pi of the sphere left out).
// With g 0.6 water droplets throw most of it forward: about 10 looking at the sun, 1 at 60 degrees from it, 0.4 at a right angle.
float SkyCloudPhase(float cosine, float g)
{
    const float k = 1.0f + g * g - 2.0f * g * cosine;
    return (1.0f - g * g) / (k * sqrt(k));
}

// The share of the light of a fully lit point that reaches a point `depth` (optical depth) inside the cloud toward the sun, seen at the
// angle `cosine` from the sun. Beer-Lambert alone, exp(-depth), leaves a thick cloud black; the light that has scattered more than once
// is counted by Hillaire's octaves (2016): each octave takes half the extinction, half the scattering and half the eccentricity of the
// phase of the one before, so the higher octaves reach deep and spread evenly. Three octaves; the sum divided by that of a point in the
// open (depth 0), so 1 is fully lit.
float SkyCloudLightShare(float depth, float cosine)
{
    float lit = 0.0f;
    float all = 0.0f;
    float extinction = 1.0f;
    float scattering = 1.0f;
    float g = SKY_CLOUD_G;
    for (int i = 0; i < 3; ++i)
    {
        const float w = scattering * SkyCloudPhase(cosine, g);
        lit += w * exp(-depth * extinction);
        all += w;
        extinction *= 0.5f;
        scattering *= 0.5f;
        g *= 0.5f;
    }
    return lit / all;
}

// The powder term (Schneider 2015): light reaches the eye from a point by scattering in the cloud round it, so where there is little cloud
// round it (the limb of a heap, where the ray only grazes it) less comes: 1 - exp(-2 depth), `depth` the optical depth of the cloud
// round the point. It darkens the folds between the heaps; it is a sight away from the sun's effect (looking toward the sun the forward
// scattering of the thin limb wins: the rim), so it fades as the ray turns to the sun.
float SkyCloudPowder(float depth)
{
    return 1.0f - exp(-2.0f * depth);
}

// How strongly the cloud at the point p of its surface on the ray of sight `ray` shows a rim (0 .. about 3; SkyCloudSteps cuts it at 0.6
// and keeps it to a band SKY_CLOUD_RIM_PIXELS wide inside the silhouette): the product of two gates, once per pixel at the surface.
// 1. the side: the normal of the smooth base shape (SkyCloudBaseShape; the billows of the detail would turn it from pixel to pixel and
//    break the band into patches), the way the shape falls off fastest, its gradient by central differences (six reads); the rim is on
//    the side of the silhouette toward the sun across the picture (the normal and the way to the sun both taken across the ray), and
//    within a few degrees of the sun, where that way is lost, all round.
// 2. the forward scattering: the phase of two Henyey-Greenstein lobes (Schneider's silver lining), the broad one of the cloud's light and
//    a narrow one (g SKY_CLOUD_SILVER_G) that opens round the sun, over the phase 60 degrees from the sun: 1 there, under 0.3 on the
//    side of the sky away from the sun (no rim there), more toward the sun.
float SkyCloudRim(float3 p, float3 ray, float3 toLight, float cover, float time)
{
    const float e = SKY_CLOUD_NORMAL_STEP;
    const float3 dx = float3(e, 0.0f, 0.0f);
    const float3 dy = float3(0.0f, e, 0.0f);
    const float3 dz = float3(0.0f, 0.0f, e);
    const float3 slope = float3(SkyCloudBaseShape(p + dx, cover, time) - SkyCloudBaseShape(p - dx, cover, time),
                                SkyCloudBaseShape(p + dy, cover, time) - SkyCloudBaseShape(p - dy, cover, time),
                                SkyCloudBaseShape(p + dz, cover, time) - SkyCloudBaseShape(p - dz, cover, time));
    const float3 normalAcross = slope * -1.0f - ray * dot(slope * -1.0f, ray); // outward (the shape grows inward), across the ray
    const float3 sunAcross = toLight - ray * dot(toLight, ray);
    const float sunOff = length(sunAcross); // the sine of the angle between the ray and the sun
    const float sunSide = saturate(dot(normalAcross, sunAcross) / max(length(normalAcross) * sunOff, 1.0e-6f));
    const float side = lerp(1.0f, sunSide, smoothstep(0.03f, 0.12f, sunOff));
    const float cosine = dot(ray, toLight);
    const float forward = max(SkyCloudPhase(cosine, SKY_CLOUD_G), SKY_CLOUD_SILVER * SkyCloudPhase(cosine, SKY_CLOUD_SILVER_G)) /
                          SkyCloudPhase(0.5f, SKY_CLOUD_G);
    return side * forward;
}

// The ray of sight through the layer of cumulus: x how deep the ray goes into a cloud, the most of SkyCloudShape over the samples, held at
// the skin (1 / SKY_CLOUD_SKIN): above 0 where the ray meets a cloud, 0 or below where it does not (a field that runs on across the
// silhouette, so that its change over a pixel gives the edge its width: SkyCloudSteps); y the light of the first point of the cloud
// (SkyCloudLightShare with the powder, 0 .. 1); z the strength of the rim (SkyCloudRim). SKY_CLOUD_STEPS samples across the layer find the
// first point inside a cloud, and six halvings between it and the sample before it set it on the cloud's surface (to a sixty-fourth of a
// step: a coarser point would stipple the line between the lit side and the shade); the samples go on past it until one is at the skin,
// and a ray that meets nothing costs all of them. None under 1.7 degrees over the horizon, where the haze hides the layer.
// The rim (SkyCloudRim) only when `rim`, round a low sun.
float3 SkyCloudMarch(float3 ray, float3 toLight, float cover, float time, bool rim)
{
    if (ray.y < 0.03f || cover <= 0.0f)
    {
        return float3(0.0f, 0.0f, 0.0f);
    }
    const float near = SKY_CLOUD_FLOOR / ray.y;
    const float far = min(SKY_CLOUD_TOP / ray.y, near + SKY_CLOUD_REACH);
    const float stride = (far - near) / (float)SKY_CLOUD_STEPS;
    const float skin = 1.0f / SKY_CLOUD_SKIN;
    float outside = near;  // the last sample outside a cloud
    float inside = -1.0f;  // the first sample inside one (none yet)
    float deepest = -1.0f; // the most of the shape over the samples so far
    for (int i = 0; i <= SKY_CLOUD_STEPS; ++i)
    {
        const float t = near + stride * (float)i;
        const float shape = SkyCloudShape(ray * t, cover, time);
        deepest = max(deepest, shape);
        if (inside < 0.0f)
        {
            if (shape > 0.0f)
            {
                inside = t;
            }
            else
            {
                outside = t;
            }
        }
        // held at the skin, the field is the same whether the march stops here or goes on: it stops
        if (deepest >= skin)
        {
            break;
        }
    }
    if (inside < 0.0f)
    {
        return float3(deepest, 0.0f, 0.0f);
    }
    for (int k = 0; k < 6; ++k)
    {
        const float middle = 0.5f * (outside + inside);
        if (SkyCloudShape(ray * middle, cover, time) > 0.0f)
        {
            inside = middle;
        }
        else
        {
            outside = middle;
        }
    }
    const float3 p = ray * inside;
    const float cosine = dot(ray, toLight);
    const float share = SkyCloudLightShare(SkyCloudDepth(p, toLight, SKY_CLOUD_SUN_WALK, 4, cover, time), cosine);
    // the mean density of the probe along the ray (0 .. 1) and the optical depth it stands for over a tenth of a kilometre
    const float probe = SKY_CLOUD_EDGE_PROBE * inside;
    const float density = SkyCloudDepth(p, ray, probe, 2, cover, time) / (SKY_CLOUD_EXTINCTION * probe);
    const float powder = lerp(1.0f, SkyCloudPowder(density * SKY_CLOUD_EXTINCTION * 0.1f), SKY_CLOUD_POWDER * (1.0f - saturate(cosine)));
    const float edge = rim ? SkyCloudRim(p, ray, toLight, cover, time) : 0.0f;
    return float3(min(deepest, skin), share * powder, edge);
}

// The sky `sky` with the cloud of SkyCloudMarch (`cloud`) painted over it in the toon steps of the look (6.3): the silhouette where cloud.x
// passes 0, the light cut at a half into `lit` (the colour of the side toward the light) and `shade`; the rim cut at 0.6 into `rimLight` in
// a band SKY_CLOUD_RIM_PIXELS wide inside the silhouette, laid on by `rimAmount` 0 .. 1 (round a low sun: a white noon cloud has no warm
// rim); `amount` 0 .. 1 of all of it. Each cut is one pixel wide (AAStep): `width` is how much each of the three changes over a pixel
// (fwidth in the pixel shader, 0 for hard cuts); the silhouette's pixel lies just inside it, as the ray outside has no light of a cloud to
// show. Near the horizon the clouds go into the colour of the haze.
float3 SkyCloudSteps(float3 sky, float3 ray, float3 cloud, float3 width, float3 lit, float3 shade, float3 rimLight, float3 haze,
                     float rimAmount, float amount)
{
    const float silhouette = max(width.x, 1.0e-4f);
    const float covered = AAStep(0.5f * silhouette, cloud.x, silhouette);
    float3 colour = lerp(shade, lit, AAStep(0.5f, cloud.y, width.y));
    // the pixels from the silhouette inward: the field over its change per pixel (where it is held at the skin it has no change: far in).
    // The band is counted on the picture: the march finds the silhouette where a sample first lands in the cloud, where its surface is
    // seldom seen edge-on, so a rim from the angle of its normal (1 - |N.V|) would not follow the silhouette.
    const float inward = cloud.x / silhouette;
    const float band = 1.0f - AAStep(SKY_CLOUD_RIM_PIXELS, inward, 1.0f);
    colour = lerp(colour, rimLight, AAStep(0.6f, cloud.z, width.z) * band * rimAmount);
    colour = lerp(colour, haze, (1.0f - smoothstep(0.03f, 0.30f, ray.y)) * 0.55f);
    return lerp(sky, colour, covered * amount);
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
#define SKY_STAR_SHARE 0.48f // the part of the cells that hold a star where the stars stand densest ...
#define SKY_STAR_GAP 0.28f   // ... and where they are fewest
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
    const float bright = pow(SkyHash3(c + float3(0.0f, 0.0f, 4.1f)), 3.0f); // most small, a few large
    const float radius = min(pixel * (1.1f + 1.8f * bright), 0.45f * SKY_STAR_CELL / SKY_STAR_GLOW); // a core 2 to 5 pixels across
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
    return tint * ((core * (0.35f + 0.85f * bright) + glow * glow * (0.05f + 0.25f * bright)) * twinkle * smoothstep(0.03f, 0.18f, ray.y));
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
#define SKY_STORM_DARK 0.56f   // the darkest step, a part of the bare sky
#define SKY_STORM_RATIO 1.6f   // each step this many times the one under it: equal ratios are equal steps to the eye
#define SKY_STORM_MASS 0.55f   // cells of the slow noise to a billow: a heap is about two billows across
#define SKY_STORM_SMALL 0.28f  // how much the small billows on the large ones push the outline
#define SKY_STORM_CLOSE 0.5f    // how near two billows are, in depth, where the corner between them closes
#define SKY_STORM_SOLID 0.15f   // this deep inside a heap nothing behind it shows, its edge and its corners being past
#define SKY_STORM_LIT 0.045f    // how far the light reaches round a heap from the side of the moon, in the plane's units
#define SKY_STORM_SIDE 1.4f    // a billow's side toward the moon is up to this many steps lighter
#define SKY_STORM_RIM 0.8f     // the open sky along a heap is this part of a step lighter
#define SKY_STORM_HAZE 0.35f   // from this height (a sine) down to the horizon the steps draw together ...
#define SKY_STORM_FAR 0.3f     // ... by this part, into the tone of the air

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
// them that make their arcs uneven; `cut` 0 .. 1 is how much of the layer is open.
float2 SkyStormHeap(float2 at, float size, float cut, float seed)
{
    const float x = at.x / size;
    const float z = at.y / size;
    const float2 large = SkyBillows(x, z, cut, seed);
    // open sky far from any heap: the small billows change nothing there
    if (large.x < -0.72f)
    {
        return large;
    }
    const float small = SKY_STORM_SMALL * SkyBillows(2.7f * x, 2.7f * z, 0.0f, seed + 1.0f).x;
    return float2(large.x + small, large.y + small);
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
    return SkyStormHeap(at, 0.15f, 0.54f, 6.0f);
}
float2 SkyStormMiddle(float2 at)
{
    return SkyStormHeap(at, 0.22f, 0.62f, 19.0f);
}
float2 SkyStormNear(float2 at)
{
    return SkyStormHeap(at, 0.32f, 0.68f, 83.0f);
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
    if (closed.x > 0.0f && max(heaps.y, heaps.z) < SKY_STORM_SOLID)
    {
        change.x = heaps.x - SkyStormFar(at + moonward).x;
    }
    return smoothstep(-0.10f, 0.45f, change);
}

// The sky of the storm on the ray: `heaps`, `closed` and `lit` of SkyStormHeaps and SkyStormLit on its place, `width` how much `heaps` changes over a
// pixel, `bare` the sky without clouds. Four steps, counted from 0: the near heaps, the middle ones, the far ones, the open sky, each heap
// up to SKY_STORM_SIDE lighter where it is lit. The open sky is brightest along a heap, as light behind a cloud is, and fades into the heap in the
// sharp corners between two billows (`closed`): no splinter of light is left there. The moon itself never shows (`toMoon`): near it the
// open sky is half a step lighter.
float3 SkyStormClouds(float3 bare, float3 ray, float3 toMoon, float3 heaps, float3 closed, float3 lit, float3 width)
{
    const float nearMoon = pow(saturate(dot(ray, toMoon)), 6.0f);
    const float3 tone = float3(2.0f, 1.0f, 0.0f) + lit * SKY_STORM_SIDE;
    const float3 corner = smoothstep(0.0f, 0.12f, closed);
    float steps = 3.4f + 0.5f * nearMoon + SKY_STORM_RIM * smoothstep(-0.40f, 0.0f, max(heaps.x, max(heaps.y, heaps.z)));
    steps = lerp(lerp(steps, tone.x, corner.x), tone.x, AAStep(0.0f, heaps.x, width.x));
    steps = lerp(lerp(steps, tone.y, corner.y), tone.y, AAStep(0.0f, heaps.y, width.y));
    steps = lerp(lerp(steps, tone.z, corner.z), tone.z, AAStep(0.0f, heaps.z, width.z));
    const float far = SKY_STORM_FAR * (1.0f - smoothstep(0.0f, SKY_STORM_HAZE, ray.y));
    return bare * (SKY_STORM_DARK * pow(SKY_STORM_RATIO, lerp(steps, 1.7f, far)));
}

// ---- The map of the sky (DESIGN 6.6): the sky over the horizon drawn once a picture into a texture with its mip chain, for the sea to
// mirror (atmosphere.hlsli SkyMapAt, shaders/models.hlsl PSSkyMap, render/ModelsSkyMap.cpp). Across: the bearing of the ray, all round
// (the texture wraps, so there is no seam). Down: the root of its angle over the horizon, 0 at the horizon and 1 straight up, so the rows
// lie closest at the horizon, whose sky a low eye sees in the sea.
#define SKY_MAP_WIDTH 1024      // UNITS: texels. KEEP IN SYNC: render/SkyMap.h kSkyMapWidth ...
#define SKY_MAP_HEIGHT 256      // ... and kSkyMapHeight (tests/test_style.cpp checks both)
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
