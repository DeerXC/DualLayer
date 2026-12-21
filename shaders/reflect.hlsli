// reflect.hlsli - the arithmetic of the reflections in the water (docs/DESIGN.md 6.6): screen-space reflections, and the foam of the shore
//                 read from the same copy of the depth (ShoreFoam, SeaSeenThrough, at the end). The water is drawn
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

// How much of what lies behind the sea shows through it where the water is `depth` metres deep (the same depth as ShoreFoam's): all of it
// at the edge, falling by e every SEA_CLEAR_DEPTH metres (the light is absorbed on its way down and back). The deep sea hides what is
// under it, so the sea is one colour over the ground of the island, the bed beyond it and nothing at all past the bed.
#define SEA_CLEAR_DEPTH 0.9f // UNITS: metres
float SeaSeenThrough(float depth)
{
    return exp(-max(depth, 0.0f) / SEA_CLEAR_DEPTH);
}

// ---- The light on the water (DESIGN 6.6, 6.10): the column under the sun or the moon, and the columns of the lamps.
// The surface without its ripples (the swell, the waves of the coast) mirrors the light into an envelope (LightColumn): narrow across
// the view and long toward the eye, as a low eye sees the light swing up and down far more than sideways when a wave tilts the water.
// The ripples cut it into dashes: bands across the view, lit and dark by turns (water.hlsli StreakBreak), so a column breaks downward
// into short horizontal dashes as wide as itself; seen from above the dashes are cut across too (DashCut). LightSteps keeps two values: the dash at half inside the column's edge, whole in its
// middle; no soft sheen, no scattered dots.
#define COLUMN_ACROSS 0.0533f // UNITS: radians: across the view, so the column's lower step is 1.5 times the sun's width (the core of the sky's
                              // halo, SKY_SUN_CORE, at SKY_SUN_DISC of its light: 0.090 rad), 0.75 x 0.090 / sqrt(-ln COLUMN_LOW) each side
#define COLUMN_ALONG 0.30f    // up and down, as a difference of the sine of the height, for a sea of chop 1: from the horizon to the feet
#define COLUMN_LOW 0.2f       // the column's envelope over this is its lower step ...
#define COLUMN_HIGH 0.6f      // ... and over this its upper
#define COLUMN_HALF 0.5f      // the light of the lower step, a part of the upper
#define DASH_CUT 0.5f         // a band whose light (StreakBreak) is over this is a dash ...
#define DASH_SOFT 0.15f       // ... with an edge this soft in its value, so a dash does not pop on in one frame
#define STREAK_ACROSS 0.015f  // UNITS: radians: half the width of a lamp's column, sideways (a lamp is a point)
#define STREAK_ALONG 0.10f    // its half length up and down, as a difference of the sine of the height, for a sea of chop 1

// How much an eye `height` metres over the water cuts the bands of a column across (water.hlsli StreakBreak): 0 for an eye on the
// quay or the pier, which sees the ripples edge on, so a band runs across the whole column; 1 from the lighthouse, which sees the
// ripples from above, where whole bands would stack into a comb of long rings round the eye.
#define DASH_CUT_LOW 4.0f   // UNITS: metres: an eye under this cuts nothing ...
#define DASH_CUT_HIGH 12.0f // ... and one over this cuts in full
#define DASH_DARK 0.5f      // the share of the cut pieces left dark, cut in full
float DashCut(float height)
{
    return smoothstep(DASH_CUT_LOW, DASH_CUT_HIGH, height);
}

// How wide a dash of a cut band is across the view, in metres on the water, for bands `band` metres deep seen with the view's sine
// `down` below the horizon. On the screen a band is band x down deep (the water is foreshortened along the view) and a dash is its
// width wide, so a dash is DASH_WIDE / down^2 times as wide as deep: about three where the lighthouse looks down (down 0.7), more
// toward its horizon.
#define DASH_WIDE 1.5f
float DashWidth(float band, float down)
{
    return DASH_WIDE * band / max(down, 0.01f);
}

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

// How much of a light in the direction `toLight` (unit, from the water toward the sun, the moon or a lamp) the water sends along its
// reflected ray `r` (unit): 1 where they are one, falling sideways within `across` radians and up and down within `along`.
float LightColumn(float3 r, float3 toLight, float across, float along)
{
    const float rFlat = sqrt(r.x * r.x + r.z * r.z);
    const float lFlat = sqrt(toLight.x * toLight.x + toLight.z * toLight.z);
    if (rFlat < 1.0e-4f || lFlat < 1.0e-4f || toLight.y <= 0.0f)
    {
        return 0.0f; // straight up or down, or a light under the water
    }
    const float facing = (r.x * toLight.x + r.z * toLight.z) / (rFlat * lFlat); // the cosine of the bearing between them
    if (facing <= 0.0f)
    {
        return 0.0f;
    }
    const float side = (r.x * toLight.z - r.z * toLight.x) / (rFlat * lFlat); // the sine of that bearing
    const float rise = r.y - toLight.y;
    return exp(-(side * side) / (across * across) - (rise * rise) / (along * along));
}

// The light of a column at a pixel, 0, COLUMN_HALF or 1: `column` its envelope (LightColumn), `dash` the band of ripples across the view
// there (0 .. 1). Two steps of the envelope times the dash; both edges soft over a few hundredths of their values.
float LightSteps(float column, float dash)
{
    const float steps = COLUMN_HALF * AAStep(COLUMN_LOW, column, 0.05f) + (1.0f - COLUMN_HALF) * AAStep(COLUMN_HIGH, column, 0.05f);
    return steps * smoothstep(DASH_CUT - DASH_SOFT, DASH_CUT + DASH_SOFT, dash);
}

#endif
