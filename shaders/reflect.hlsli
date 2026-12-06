// reflect.hlsli - the arithmetic of the reflections in the water (docs/DESIGN.md 6.6): screen-space reflections. The water is drawn
//                 after everything opaque; before it, the picture and its depth are copied (render/Models.cpp, CopyForReflection),
//                 and the water walks its reflected ray through that copy (models.hlsl, MarchReflection). What the ray meets
//                 in the copy is what the water shows; where it meets nothing on the screen, the water keeps its sky.
// Why:            a second drawing of the town seen from under the water cost too much, and a plane of the sea alone
//                 (screen-space planar reflections) would not follow waves or water at other heights. A ray from each pixel
//                 of the water uses that pixel's own place and normal, so it holds for the sea, the canal, a pool and
//                 waves alike.
// The walk:       SSR_STEPS steps along the ray, the first SSR_FIRST metres long, each SSR_GROW times the one before: fine
//                 near the water, where a mistake shows, coarse far away, where the fog hides it. When a step goes behind
//                 what the copy shows, SSR_REFINE halvings between the last two steps find the place where it went in.
// KEEP IN SYNC:   SSR_NEAR and SSR_FAR with kNearPlane and kFarPlane in src/render/Projection.h (tests/test_style.cpp checks).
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

#endif
