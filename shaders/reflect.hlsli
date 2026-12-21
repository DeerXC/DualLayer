// reflect.hlsli - the arithmetic of the water (docs/DESIGN.md 6.6): screen-space reflections, the foam of the shore read from the
//                 same copy of the depth (ShoreFoam), the light the water mirrors (WaterSpecular, Fresnel) and the body of the
//                 sea composed from the copy (SeaUp). The water is drawn
//                 after everything opaque; before it, the picture and its depth are copied (render/ModelsWater.cpp, CopyForReflection),
//                 and the water walks its reflected ray through that copy (water.hlsli, MarchReflection). What the ray meets
//                 in the copy is what the water shows; where it meets nothing on the screen, the water keeps its sky.
// Why:            a second drawing of the town seen from under the water cost too much, and a plane of the sea alone
//                 (screen-space planar reflections) would not follow waves or water at other heights. A ray from each pixel
//                 of the water uses that pixel's own place and normal, so it holds for the sea, the canal, a pool and
//                 waves alike.
// The walk:       SSR_STEPS steps along the ray, the first SSR_FIRST metres long, each SSR_GROW times the one before: fine
//                 near the water, where a mistake shows, coarse far away, where the fog hides it. When a step goes behind
//                 what the copy shows, SSR_REFINE halvings between the last two steps find the place where it went in.
// KEEP IN SYNC:   SSR_NEAR and SSR_FAR with kNearPlane and kFarPlane in src/render/Planes.h (tests/test_style.cpp checks).
// Needs:          shaders/lighting.hlsli first (AAStep); scalar arithmetic: tests/test_style.cpp reads it as C++.
#ifndef DL_REFLECT_HLSLI
#define DL_REFLECT_HLSLI

#define SSR_NEAR 0.1f     // UNITS: metres
#define SSR_FAR 300.0f    // UNITS: metres
#define SSR_STEPS 24
#define SSR_FIRST 0.15f   // UNITS: metres
#define SSR_GROW 1.3f
#define SSR_REFINE 5

// The distance from the eye (metres, along the view) of a depth of the depth buffer (0 at the near plane .. 1 at the far plane): the
// inverse of the perspective of Projection.h, d = f / (f - n) - f n / ((f - n) z).
float SsrLinearDepth(float d)
{
    return SSR_FAR * SSR_NEAR / (SSR_FAR - d * (SSR_FAR - SSR_NEAR));
}

// The length of the step `i` (0 ..) of the walk.
float SsrStep(int i)
{
    float size = SSR_FIRST;
    for (int k = 0; k < i; ++k)
    {
        size *= SSR_GROW;
    }
    return size;
}

// How thick a thing on the screen is taken to be behind its front (metres): a step that ends less than this behind the front has gone
// into it; more than this, it has passed behind it (a post in front of a wall far away) and the walk goes on. At least the step, so that
// a long step far away cannot jump over a wall.
float SsrThickness(float stepLength)
{
    return max(0.5f, stepLength * 1.5f);
}

// How much of a reflection found at the place (u, v) of the screen (0 .. 1) is kept: none at the edge, where the picture ends and what
// is past it is unknown, all of it a tenth of the screen inside.
float SsrEdgeFade(float u, float v)
{
    const float edge = min(min(u, 1.0f - u), min(v, 1.0f - v));
    return smoothstep(0.0f, 0.1f, edge);
}

// The shore (docs/DESIGN.md 6.6): the same copy of the depth tells how deep the water is under each pixel of it, the distance from the
// water to what the copy shows behind it. Where that is shallow, the sea breaks into a band of foam: a line at the edge, thinning
// to nothing at SHORE_REACH, crossed by lines that run in toward the shore and broken up by a noise of the place. A wall that goes straight down gets a thin line, a
// gentle beach a wide band, without anything drawn for it on the map.
#define SHORE_REACH 0.6f  // UNITS: metres of water under the surface
#define SHORE_LINES 6.0f  // lines of foam per metre of depth
#define SHORE_PACE 0.35f  // how fast they run in (lines a second)

// How much foam at a place of the sea `depth` metres deep, `wobble` (0 .. 1) a smooth noise of the place that breaks the lines up,
// at the time `t` (seconds). Each line rises toward its back and ends there in a cut one pixel wide (AAStep): `width` is how much the
// depth changes over a pixel (fwidth in the pixel shader, 0 for a hard cut).
float ShoreFoam(float depth, float wobble, float t, float width)
{
    if (depth <= 0.0f)
    {
        return 0.0f; // the copy shows nothing behind the water (the edge of the screen): no shore here
    }
    const float band = 1.0f - smoothstep(0.0f, SHORE_REACH, depth);
    const float across = frac(depth * SHORE_LINES + t * SHORE_PACE + wobble * 0.8f);
    const float cut = max(width * SHORE_LINES, 1.0e-4f);
    const float lines = smoothstep(0.6f, 0.9f, across) * (1.0f - AAStep(1.0f - 0.5f * cut, across, cut));
    const float edge = band * band * band * band; // whole only in the last hand of water, so the band is a line and not a strip
    return saturate((edge * 0.75f + band * lines * 0.7f) * (0.6f + 0.4f * wobble));
}

// ---- The light the water mirrors (DESIGN 6.6): one microfacet model for the sun, the moon and the lamps. The surface is taken as
// many small facets whose slopes spread with the variance `m2` (seawaves.hlsli SeaSlopeVariance: the waves a pixel cannot draw, the
// capillary waves, the size of the light's disc). A facet mirrors the light toward the eye where its normal is the half vector h
// between the two; the Beckmann distribution says how many facets face h. The same lobe gives the low eye a long path toward it
// (the water foreshortened along the view) and the high eye a round pool, without a rule for either.
#define WATER_F0 0.02f          // the mirror of water seen straight on (index of refraction 1.33)
#define WATER_SUN_SPREAD 0.0005f // the slope variance of the sun's or the moon's disc: a disc of radius r (0.045 rad, the sky's halo core,
                                 // SKY_SUN_CORE at SKY_SUN_DISC) spreads the half vector by r / 2, r^2 / 4 over both axes
#define WATER_LAMP_GLASS 0.15f  // UNITS: metres: the half width of a lamp's glass, which spreads its image the same way

// The share of the light water mirrors where the light meets a facet at the cosine `c` (Schlick 1994).
float WaterFresnel(float c)
{
    return WATER_F0 + (1.0f - WATER_F0) * pow(saturate(1.0f - c), 5.0f);
}

// The same for the sky over a rough surface seen at the cosine `nv`: at a grazing view the tilted facets face the eye more, so the
// mirror falls short of whole, by the perceptual roughness (the square root of the slopes' spread sqrt(m2)), as the roughness-aware
// Schlick of image-based lighting takes it.
float WaterFresnelRough(float nv, float m2)
{
    const float top = max(1.0f - sqrt(sqrt(m2)), WATER_F0);
    return WATER_F0 + (top - WATER_F0) * pow(saturate(1.0f - nv), 5.0f);
}

// The Beckmann distribution of the facets' normals at the cosine `nh` from the surface's normal, slope variance m2: the slopes are a
// Gaussian, exp(-tan^2 / m2), over pi m2 cos^4; its integral times nh over the hemisphere is 1.
float WaterBeckmann(float nh, float m2)
{
    const float c2 = max(nh * nh, 1.0e-6f);
    return exp((c2 - 1.0f) / (c2 * m2)) / (3.1415927f * m2 * c2 * c2);
}

// The share of the facets seen from a direction at the cosine `c` that no other facet hides (Smith, the rational fit of Walter et
// al. 2007): 1 seen from above, falling toward a grazing view.
float WaterMasking(float c, float m2)
{
    const float cc = saturate(c);
    if (cc <= 0.0f)
    {
        return 0.0f;
    }
    const float a = cc / (sqrt(m2) * sqrt(max(1.0f - cc * cc, 1.0e-8f)));
    return a >= 1.6f ? 1.0f : (3.535f * a + 2.181f * a * a) / (1.0f + 2.276f * a + 2.577f * a * a);
}

// Where in the lobe of the facets the half vector between v and l (unit, toward the eye and the light) lies for the normal n:
// 1 at its middle (the mirror direction), falling as exp(-tan^2 / m2), the shape of WaterBeckmann without its scale.
float WaterLobe(float3 n, float3 v, float3 l, float m2)
{
    if (dot(n, l) <= 0.0f || dot(n, v) <= 0.0f)
    {
        return 0.0f;
    }
    const float nh = dot(n, normalize(v + l));
    const float c2 = max(nh * nh, 1.0e-6f);
    return exp((c2 - 1.0f) / (c2 * m2));
}

// The light the water at normal n sends toward the eye (v, unit, toward it) from a light in the direction l (unit, toward it), as a
// part of that light's strength (the strength a face square to it receives, as the model lighting takes it: pi times the
// radiance a white wall would send): F D G / (4 n.v) times pi. 0 for a light under the surface or a facet turned away.
float WaterSpecular(float3 n, float3 v, float3 l, float m2)
{
    const float nl = dot(n, l);
    const float nv = dot(n, v);
    if (nl <= 0.0f || nv <= 0.0f)
    {
        return 0.0f;
    }
    const float3 h = normalize(v + l);
    const float g = WaterMasking(nv, m2) * WaterMasking(nl, m2);
    return 3.1415927f * WaterFresnel(dot(v, h)) * WaterBeckmann(dot(n, h), m2) * g / (4.0f * nv);
}

#define GLINT_LOW 1.0f             // the lower step of a light's image, a part of the light (the set's glint scales both) ...
#define GLINT_HIGH 3.0f            // ... and the upper, three times it, so the bloom catches the core (the flare)
#define GLINT_LOW_AT 0.06f         // the place in the lobe (WaterLobe, 1 its middle) from which the lower step is lit ...
#define GLINT_HIGH_AT 0.45f        // ... and the upper (so the lower step of a low sun is 1.5 times its width across, the upper its core)
#define GLINT_SOFT 0.03f           // the soft edge of a step, in the lobe's value
#define GLINT_FULL 4.0f            // the mirrored light (WaterSpecular at the lobe's middle) from which the image is whole; under it fainter

// A light's image on the water (DESIGN 6.6) painted from the microfacet lobe: its shape (WaterLobe) in two steps, none, GLINT_LOW,
// GLINT_HIGH, so the path or pool has the lobe's outline; its strength the physical light at the lobe's middle (`centre`) up to
// GLINT_FULL, so the steep pool seen from above (little Fresnel) is fainter than the path toward a low eye. The steps come after the
// physical value: where the ripples are drawn the lobe moves from pixel to pixel, and the image breaks into dashes and dots.
float GlintSteps(float lobe, float centre)
{
    const float steps = GLINT_LOW * smoothstep(GLINT_LOW_AT - GLINT_SOFT, GLINT_LOW_AT + GLINT_SOFT, lobe) +
                        (GLINT_HIGH - GLINT_LOW) * smoothstep(GLINT_HIGH_AT - GLINT_SOFT, GLINT_HIGH_AT + GLINT_SOFT, lobe);
    return steps * saturate(centre / GLINT_FULL);
}

// One light's image at the normal n seen along v: `l` toward the light (unit), `m2` the slope variance with its disc or glass.
float WaterImage(float3 n, float3 v, float3 l, float m2)
{
    const float lobe = WaterLobe(n, v, l, m2);
    return lobe > 0.0f ? GlintSteps(lobe, WaterSpecular(n, v, l, m2) / lobe) : 0.0f;
}

// ---- The body of the sea (DESIGN 6.6): what comes up out of the water. Light that enters is scattered back by the water and what
// floats in it, in the set's colour, lighter seen steeply (a short way through the lit top of the water) and deeper toward the
// horizon (sea_shallow to sea_deep); and the bed shows through where the water is shallow, absorbed per channel on its way down and
// back up (Beer-Lambert: red first, so a shallow bed turns green-blue and a deep one is gone). Composed from the copy of the picture,
// so the sea is drawn whole (no blend): the copy's bed only shows where the water lets it through.
#define SEA_STEEP 0.9f      // the sine of the view under the horizon from which the sea shows its light colour whole
#define SEA_INDEX 1.333f    // the index of refraction of water: the view bends toward the vertical as it enters
#define SEA_ABSORB_R 1.4f   // UNITS: 1 / metres: how fast the water takes each channel (a stylised turbid harbour water: the level bed,
#define SEA_ABSORB_G 0.9f   // tools/map/island/land.py SEA floor -4 m, 3.8 m under the sea, sends back under one step of eight bits
#define SEA_ABSORB_B 0.8f   // of a light of 1, so the sea over the bed and over nothing past it is one colour)

// How light the sea's own colour is seen at the sine `down` of the view under the horizon: 1 looking down at least SEA_STEEP, 0 at
// the horizon.
float SeaSteep(float down)
{
    return saturate(down / SEA_STEEP);
}

// The sea's own colour seen at the sine `down` under the horizon: between `deep` (the horizon) and `shallow` (a steep view).
float3 SeaBody(float3 shallow, float3 deep, float down)
{
    return lerp(deep, shallow, SeaSteep(down));
}

// The way light from the bed travels through water `depth` metres deep to the eye, seen at the sine `down` under the horizon: down to
// the bed (straight, the light from above) and back up along the view bent into the water (Snell: its cosine there).
float SeaPath(float depth, float down)
{
    const float d = saturate(down);
    const float bent = sqrt(saturate(1.0f - (1.0f - d * d) / (SEA_INDEX * SEA_INDEX)));
    return max(depth, 0.0f) * (1.0f + 1.0f / max(bent, 0.1f));
}

// The share of the bed's light left after `path` metres of water, per channel.
float3 SeaThrough(float path)
{
    return float3(exp(-SEA_ABSORB_R * path), exp(-SEA_ABSORB_G * path), exp(-SEA_ABSORB_B * path));
}

// What comes up out of the sea: its own colour (SeaBody) where the water takes the light, the bed (`bed`, the copy of the picture
// under it) where the water lets it through.
float3 SeaUp(float3 body, float3 bed, float depth, float down)
{
    const float3 through = SeaThrough(SeaPath(depth, down));
    return float3(lerp(body.x, bed.x, through.x), lerp(body.y, bed.y, through.y), lerp(body.z, bed.z, through.z));
}

#endif
