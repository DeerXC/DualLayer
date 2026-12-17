// reflect.hlsli - the arithmetic of the reflections in the water (docs/DESIGN.md 6.6): screen-space reflections, and the foam of the shore
//                 read from the same copy of the depth (ShoreFoam, at the end). The water is drawn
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

// ---- The glow on the water (DESIGN 6.6, 6.10): the glitter of the sun or the moon, and the streaks of the lamps.
// The waves drawn in the normal (water.hlsli SeaWaves) are only the long ones; the water is also covered in ripples far smaller
// than a pixel. Each tiny facet of them is a mirror tilted a little, and the sun is seen in the water wherever a facet is tilted
// just so. So the light is not one sharp disc but a band of sparks: GlintPath is how likely a facet here is tilted that way (a
// slope distribution of the ripples, Beckmann's), GlintSpark lights a hashed cell of the surface with that likelihood. A lamp is
// a point near the water: its image is drawn out into a streak (LampStreak), long up and down the screen, narrow across it.
#define GLINT_SHEEN 0.12f     // the share of the glitter that is a soft sheen under the sparks (so the path reads from far away)
#define STREAK_ACROSS 0.015f  // UNITS: radians: half the width of a lamp's streak, sideways (0.035 before 6.10 step 4: soft wide smears)
#define STREAK_ALONG 0.10f    // its half length up and down, as a difference of the sine of the height, for a sea of chop 1

// The direction the water takes for its light: `l` (unit, toward the sun or the moon) as it is when `lift` is 0, else turned down
// to the height whose sine is `lift`, along the same compass bearing. Why: the moon of B stands 53 degrees up, and the water
// shows its path only at the viewer's feet; the painted nights of the references have a low moon whose path runs to the horizon.
float3 WaterLightDirection(float3 l, float lift)
{
    if (lift <= 0.0f)
    {
        return l;
    }
    const float across = sqrt(l.x * l.x + l.z * l.z);
    const float flat = sqrt(saturate(1.0f - lift * lift));
    if (across < 1.0e-4f)
    {
        return float3(flat, lift, 0.0f); // straight overhead: any bearing
    }
    return float3(l.x / across * flat, lift, l.z / across * flat);
}

// How likely a ripple facet of the water with normal `n` (unit) sends the light from `l` to the eye at `v` (both unit, away from
// the water): 1 where the half vector is the normal itself, falling as exp(-tan^2 / spread) as it tilts away. `spread` is the
// slope variance of the ripples (Beckmann's m^2): larger, a wider band. Not normalised: it is a likelihood 0 .. 1, not energy.
float GlintPath(float3 n, float3 l, float3 v, float spread)
{
    const float3 h = normalize(l + v);
    const float c = saturate(dot(n, h));
    if (c <= 1.0e-3f || l.y <= 0.0f)
    {
        return 0.0f; // the light under the horizon, or the facet turned away
    }
    const float tan2 = (1.0f - c * c) / (c * c);
    return exp(-tan2 / max(spread, 1.0e-4f));
}

// The glitter of one cell of the surface: `path` (GlintPath) is how many cells should be lit there, `chance` (0 .. 1) the cell's
// own hashed number, `twinkle` (0 .. 1) where it is in its slow breath. A cell flashes while its number is under the path times
// its breath, so the share of flashing cells is about `path`; the soft edge keeps a flash from popping on in one frame.
float GlintSpark(float path, float chance, float twinkle)
{
    return smoothstep(chance, chance + 0.08f, path * twinkle);
}

// How much of a lamp in the direction `toLamp` (unit, from the water toward the lamp) the water sends along its reflected ray `r`
// (unit): 1 where they are one, falling sideways within `across` radians and up and down within `along`. Why longer up and down:
// seen from a low eye, a wave that tilts the water toward or away from the eye swings the reflected ray up or down far more than a
// wave that tilts it sideways swings it across, so the lamp's image smears into a column running down the water toward the eye.
float LampStreak(float3 r, float3 toLamp, float across, float along)
{
    const float rFlat = sqrt(r.x * r.x + r.z * r.z);
    const float lFlat = sqrt(toLamp.x * toLamp.x + toLamp.z * toLamp.z);
    if (rFlat < 1.0e-4f || lFlat < 1.0e-4f || toLamp.y <= 0.0f)
    {
        return 0.0f; // straight up or down, or a lamp under the water
    }
    const float facing = (r.x * toLamp.x + r.z * toLamp.z) / (rFlat * lFlat); // the cosine of the bearing between them
    if (facing <= 0.0f)
    {
        return 0.0f;
    }
    const float side = (r.x * toLamp.z - r.z * toLamp.x) / (rFlat * lFlat); // the sine of that bearing
    const float rise = r.y - toLamp.y;
    return exp(-(side * side) / (across * across) - (rise * rise) / (along * along));
}

#endif
