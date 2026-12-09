// reflect.hlsli - the arithmetic of the reflections in the water (docs/DESIGN.md 6.6): screen-space reflections, and the foam of the shore
//                 read from the same copy of the depth (ShoreFoam, at the end). The water is drawn
//                 after everything opaque; before it, the picture and its depth are copied (render/ModelsWater.cpp, CopyForReflection),
//                 and the water walks its reflected ray through that copy (models.hlsl, MarchReflection). What the ray meets
//                 in the copy is what the water shows; where it meets nothing on the screen, the water keeps its sky.
// Why:            a second drawing of the town seen from under the water cost too much, and a plane of the sea alone
//                 (screen-space planar reflections) would not follow waves or water at other heights. A ray from each pixel
//                 of the water uses that pixel's own place and normal, so it holds for the sea, the canal, a pool and
//                 waves alike.
// The walk:       SSR_STEPS steps along the ray, the first SSR_FIRST metres long, each SSR_GROW times the one before: fine
//                 near the water, where a mistake shows, coarse far away, where the fog hides it. When a step goes behind
//                 what the copy shows, SSR_REFINE halvings between the last two steps find the place where it went in.
// KEEP IN SYNC:   SSR_NEAR and SSR_FAR with kNearPlane and kFarPlane in src/render/Planes.h (tests/test_style.cpp checks).
// Needs:          nothing (scalar arithmetic: tests/test_style.cpp reads it as C++).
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
// at the time `t` (seconds).
float ShoreFoam(float depth, float wobble, float t)
{
    if (depth <= 0.0f)
    {
        return 0.0f; // the copy shows nothing behind the water (the edge of the screen): no shore here
    }
    const float band = 1.0f - smoothstep(0.0f, SHORE_REACH, depth);
    const float lines = smoothstep(0.6f, 0.9f, frac(depth * SHORE_LINES + t * SHORE_PACE + wobble * 0.8f));
    const float edge = band * band * band * band; // whole only in the last hand of water, so the band is a line and not a strip
    return saturate((edge * 0.75f + band * lines * 0.7f) * (0.6f + 0.4f * wobble));
}

#endif
