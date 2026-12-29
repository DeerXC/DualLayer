// reflect.hlsli - the arithmetic of the water (docs/DESIGN.md 6.6): screen-space reflections, the foam of the shore read from the
//                 same copy of the depth (ShoreFoam), the light the water mirrors (WaterSpecular, Fresnel) and the body of the
//                 sea composed from the copy (SeaUp). The water is drawn
//                 after everything opaque; before it, the picture and its depth are copied (render/ModelsWater.cpp, CopyForReflection),
//                 and the water walks its reflected ray through that copy (water.hlsli, MarchReflection). What the ray meets
//                 in the copy is what the water shows; where it meets nothing on the screen, the water keeps its sky.
// Why:            a second drawing of the town seen from under the water cost too much, and a plane of the sea alone
//                 (screen-space planar reflections) would not follow waves or water at other heights. A ray from each pixel
//                 of the water uses that pixel's own place and normal, so it holds for
//                 waves too.
// The walk:       SSR_STEPS steps along the ray, the first SSR_FIRST metres long, each SSR_GROW times the one before: fine
//                 near the water, where a mistake shows, coarse far away, where the fog hides it. When a step goes behind
//                 what the copy shows, SSR_REFINE halvings between the last two steps find the place where it went in, and the depth there
//                 says whether the ray went into the thing or passed behind it (SsrInside). WHY 56 steps: over the 10 to 20 m to what hangs
//                 over the quay a step is 1 to 2 m, some 20 pixels, about a lantern; with 24 steps, each 1.3
//                 times the last, they were 3 to 6 m long and met it in one row of the water and missed it in the next.
//                 The wet ground, whose image is drawn out anyway, walks with fewer and longer ones (rain.hlsli WET_STEPS).
// KEEP IN SYNC:   SSR_NEAR and SSR_FAR with kNearPlane and kFarPlane in src/render/Planes.h (tests/test_sea.cpp checks).
// Needs:          shaders/lighting.hlsli first (AAStep); scalar arithmetic: tests/test_sea.cpp reads it as C++.
#ifndef DL_REFLECT_HLSLI
#define DL_REFLECT_HLSLI

#define SSR_NEAR 0.1f     // UNITS: metres
#define SSR_FAR 300.0f    // UNITS: metres
#define SSR_STEPS 56
#define SSR_FIRST 0.15f   // UNITS: metres
#define SSR_GROW 1.1f
#define REFLECT_ROUND 20.0f // UNITS: metres: how far off the ground of the shore map something may stand that the water mirrors (a boat) ...
#define REFLECT_TOP 80.0f   // ... and how high over the sea (the lantern of the lighthouse; tests/test_town.cpp checks both)
#define SSR_REFINE 5
#define SSR_HIDDEN 3.0f // the steps a ray may be behind a nearer thing and still meet what the thing hides from its last point in front

// The distance from the eye (metres, along the view) of a depth of the depth buffer (0 at the near plane .. 1 at the far plane): the
// inverse of the perspective of Projection.h, d = f / (f - n) - f n / ((f - n) z).
// `nearest`: the near plane of the picture (frame.hlsli lens), SSR_NEAR unless a wall before the camera is cut away.
float SsrLinearDepth(float d, float nearest)
{
    return SSR_FAR * nearest / (SSR_FAR - d * (SSR_FAR - nearest));
}

// The length of the step `i` (0 ..) of a walk whose steps grow by `grow`, for the tests: the walk itself (water.hlsli MarchHit) carries the length
// from step to step, one product each.
float SsrStep(int i, float grow)
{
    float size = SSR_FIRST;
    for (int k = 0; k < i; ++k)
    {
        size *= grow;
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

// How far behind the front of what the copy shows (metres) the place found by the halvings of a step may lie for the ray to have gone into
// the thing: the depth of a lantern or a post, and a few lengths of the last halving. Behind by more, the ray passed at the back of it and the
// halvings only found the edge of its outline: taken for a hit, a hanging lantern stood in the water three times too tall and in fine lines,
// one for each step of the walk and each ripple.
float SsrInside(float stepLength)
{
    return max(0.4f, 3.0f * stepLength / (float)(1 << SSR_REFINE));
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
#define SHORE_GAP 0.15f    // the part of the foam left where the water is calm: no even strip round every hull and wall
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
    const float broken = lerp(SHORE_GAP, 1.0f, smoothstep(0.20f, 0.55f, wobble)); // the line comes and goes along a wall or a hull
    return saturate((edge * 0.75f + band * lines * 0.7f) * broken);
}

// The foam near the shore in broken water (the storm night: ShoreFoam and the crests near the coast), torn into froth: bubbles in three sizes that drift and turn over, and what is thin of the
// foam keeps only the densest of them, so a sheet ends in crumbs and not in a cut. WHY: the floor of the swamped boat lies level just under the
// water, all of it as near to the surface as a shore, and the foam lay on it in white plates with the outline of its planks.
#define FROTH_WHOLE 0.8f // the part of the water that the thickest foam covers
#define FROTH_VEIL 0.22f // ... and what of the thickest stays between the bubbles: a thin one has none, or its cut edge would show
float ShoreFroth(float foam, float x, float z, float t)
{
    if (foam <= 0.02f)
    {
        return 0.0f;
    }
    const float bentX = x + 0.35f * CloudNoise(1.7f * x + 0.11f * t, 1.7f * z); // a slow swirl, or the cells of the noise show
    const float bentZ = z + 0.35f * CloudNoise(1.7f * x + 9.2f, 1.7f * z - 0.13f * t);
    const float froth = 0.40f * CloudNoise(4.3f * bentX + 0.20f * t, 4.3f * bentZ) + 0.35f * CloudNoise(11.0f * bentX - 0.18f * t, 11.0f * bentZ + 0.10f * t) +
                        0.25f * CloudNoise(27.0f * bentX, 27.0f * bentZ + 0.20f * t);
    const float much = saturate(foam);
    const float cut = lerp(0.70f, 0.24f, much);
    return max(FROTH_WHOLE * smoothstep(cut, cut + 0.22f, froth) * lerp(0.5f, 1.0f, much), FROTH_VEIL * much * much * much * much);
}

// ---- The light the water mirrors (DESIGN 6.6): one microfacet model for the sun, the moon and the lamps. The surface is taken as
// many small facets whose slopes spread round the drawn normal with a variance on each of two axes, `variance` x along the view and y
// across it (seawaves.hlsli SeaSlopeVariance: the waves a pixel cannot draw, the capillary waves, the size of the light's disc). A
// facet mirrors the light toward the eye where its normal is the half vector h between the two; the two-axis Beckmann distribution
// says how many facets face h. A low eye leaves more slopes along the view than across (its pixel is long along the view), so the
// lobe is long toward the eye and narrow across, and the same formula gives a high eye a round pool.
#define WATER_F0 0.02f          // the mirror of water seen straight on (index of refraction 1.33)
#define WATER_SUN_SPREAD 0.0005f // the slope variance of the sun's or the moon's disc: a disc of radius r (0.045 rad, the sky's halo core,
                                 // SKY_SUN_CORE at SKY_SUN_DISC) spreads the half vector by r / 2, r^2 / 4 over both axes
#define WATER_LAMP_GLASS 0.15f  // UNITS: metres: the half width of a lamp's glass, which spreads its image the same way

// The share of the light water mirrors where the light meets a facet at the cosine `c` (Schlick 1994).
float WaterFresnel(float c)
{
    return WATER_F0 + (1.0f - WATER_F0) * pow(saturate(1.0f - c), 5.0f);
}

// The same for the sky over a rough surface seen at the cosine `nv`, the slopes' variance m2 over both axes: at a grazing view the
// tilted facets face the eye more, so the mirror falls short of whole, by the perceptual roughness (the square root of the slopes'
// spread sqrt(m2)), as the roughness-aware Schlick of image-based lighting takes it.
float WaterFresnelRough(float nv, float m2)
{
    const float top = max(1.0f - sqrt(sqrt(m2)), WATER_F0);
    return WATER_F0 + (top - WATER_F0) * pow(saturate(1.0f - nv), 5.0f);
}

// The way along the surface of normal n (unit) away from the eye seen along v (unit, toward it): the first axis of the lobe. Looking
// straight down any way along the surface does.
float3 WaterAlong(float3 n, float3 v)
{
    const float3 t = n * dot(v, n) - v;
    const float s = dot(t, t);
    if (s > 1.0e-8f)
    {
        return t / sqrt(s);
    }
    const float3 side = abs(n.y) > 0.5f ? float3(1.0f, 0.0f, 0.0f) : float3(0.0f, 1.0f, 0.0f);
    return normalize(cross(cross(n, side), n));
}

// Where in the lobe of the facets the half vector h lies for the normal n seen along v: 1 at its middle (h = n, the mirror direction),
// falling as a Gaussian of h's slope from n on the two axes, exp(-(a^2 / variance.x + c^2 / variance.y) / 2), the shape of the
// distribution without its scale.
float WaterLobeOf(float3 n, float3 v, float3 h, float2 variance)
{
    const float nh = dot(n, h);
    if (nh <= 0.0f)
    {
        return 0.0f;
    }
    const float3 along = WaterAlong(n, v);
    const float a = dot(h, along) / nh;
    const float c = dot(h, cross(n, along)) / nh;
    return exp(-0.5f * (a * a / variance.x + c * c / variance.y));
}

// The two-axis Beckmann distribution of the facets' normals (h at the cosine nh from n, `lobe` its WaterLobeOf): the slopes are a
// Gaussian of variance `variance` per axis over 2 pi sqrt(variance.x variance.y) cos^4; its integral times nh over the hemisphere is
// 1 (with both axes alike, the Beckmann exp(-tan^2 / m2) / (pi m2 cos^4) of m2 = variance.x + variance.y).
float WaterBeckmann(float lobe, float nh, float2 variance)
{
    const float c2 = max(nh * nh, 1.0e-6f);
    return lobe / (6.2831853f * sqrt(variance.x * variance.y) * c2 * c2);
}

// The share of the facets seen from a direction at the cosine `c` that no other facet hides (Smith, the rational fit of Walter et
// al. 2007), m2 twice the slope variance in that direction: 1 seen from above, falling toward a grazing view.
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

// Twice the slope variance the facets have in the direction of w (unit) over the surface of normal n seen along v: the two axes'
// variances mixed by how much of w's way along the surface lies along each (the m2 of WaterMasking).
float WaterSpreadToward(float3 n, float3 v, float3 w, float2 variance)
{
    const float3 along = WaterAlong(n, v);
    const float a = dot(w, along);
    const float c = dot(w, cross(n, along));
    const float flat = a * a + c * c;
    return flat > 1.0e-8f ? 2.0f * (variance.x * a * a + variance.y * c * c) / flat : variance.x + variance.y;
}

// Where in the lobe the half vector between v and l (unit, toward the eye and the light) lies for the normal n (WaterLobeOf); 0 for a
// light under the surface or a facet turned away.
float WaterLobe(float3 n, float3 v, float3 l, float2 variance)
{
    if (dot(n, l) <= 0.0f || dot(n, v) <= 0.0f)
    {
        return 0.0f;
    }
    return WaterLobeOf(n, v, normalize(v + l), variance);
}

// The light the water at normal n sends toward the eye (v, unit, toward it) from a light in the direction l (unit, toward it), as a
// part of that light's strength (the strength a face square to it receives, as the model lighting takes it: pi times the
// radiance a white wall would send): F D G / (4 n.v) times pi. 0 for a light under the surface or a facet turned away.
float WaterSpecular(float3 n, float3 v, float3 l, float2 variance)
{
    const float nl = dot(n, l);
    const float nv = dot(n, v);
    if (nl <= 0.0f || nv <= 0.0f)
    {
        return 0.0f;
    }
    const float3 h = normalize(v + l);
    const float g = WaterMasking(nv, WaterSpreadToward(n, v, v, variance)) * WaterMasking(nl, WaterSpreadToward(n, v, l, variance));
    const float d = WaterBeckmann(WaterLobeOf(n, v, h, variance), dot(n, h), variance);
    return 3.1415927f * WaterFresnel(dot(v, h)) * d * g / (4.0f * nv);
}

#define GLINT_LOW 1.0f             // the lower step of a light's image, a part of the light (the set's glint scales both) ...
#define GLINT_HIGH 3.0f            // ... and the upper, three times it, so the bloom catches the core (the flare)
#define GLINT_LOW_AT 0.06f         // the place in the lobe (WaterLobe, 1 its middle) from which the lower step is lit ...
#define GLINT_HIGH_AT 0.45f        // ... and the upper (so the lower step of a low sun is 1.5 times its width across, the upper its core)
#define GLINT_SOFT 0.01f           // the soft edge of a step, in the lobe's value (about a pixel where the image breaks into dashes) ...
#define GLINT_SOFT_FOOT 0.03f      // UNITS: metres: ... up to this footprint of a pixel (the water of the quay, out to about 30 m), and
                                   // from it wider in proportion to the footprint (0.1 at 0.3 m, the far sea toward a low sun)
#define GLINT_FULL 4.0f            // the mirrored light (WaterSpecular at the lobe's middle) from which the image is whole; under it fainter

// A light's image on the water (DESIGN 6.6) painted from the microfacet lobe: its shape (WaterLobe) in two steps, none, GLINT_LOW,
// GLINT_HIGH, so the path or pool has the lobe's outline; its strength the physical light at the lobe's middle (`centre`) up to
// GLINT_FULL, so the steep pool seen from above (little Fresnel) is fainter than the path toward a low eye. The steps come after the
// physical value: where the ripples are drawn the lobe moves from pixel to pixel, and the image breaks into dashes and dots.
float GlintSteps(float lobe, float centre, float soft)
{
    // each edge no wider than the step under it, so the lower step never lights the lobe's outside (0)
    const float low = min(soft, GLINT_LOW_AT);
    const float high = min(soft, GLINT_HIGH_AT - GLINT_LOW_AT);
    const float steps = GLINT_LOW * smoothstep(GLINT_LOW_AT - low, GLINT_LOW_AT + low, lobe) +
                        (GLINT_HIGH - GLINT_LOW) * smoothstep(GLINT_HIGH_AT - high, GLINT_HIGH_AT + high, lobe);
    return steps * saturate(centre / GLINT_FULL);
}

// The half width of a step's soft edge (GlintSteps) for a pixel whose footprint on the water is `footprint` metres across. Far out a
// pixel holds many ripples and the lobe is that of all their slopes: it changes slowly over the screen, and a step of one pixel's
// width cuts it into large blocks with hard edges. The edge widens with the footprint, so the far image grades softly from step to
// step while the near one, where the drawn ripples move the lobe from pixel to pixel, keeps its hard dashes.
float GlintSoft(float footprint)
{
    return GLINT_SOFT * max(1.0f, footprint / GLINT_SOFT_FOOT);
}

// One light's image at the normal n seen along v: `l` toward the light (unit), `variance` the slope variance on the two axes with its
// disc or glass, `soft` the steps' soft edge (GlintSoft).
float WaterImage(float3 n, float3 v, float3 l, float2 variance, float soft)
{
    const float lobe = WaterLobe(n, v, l, variance);
    return lobe > 0.0f ? GlintSteps(lobe, WaterSpecular(n, v, l, variance) / lobe, soft) : 0.0f;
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

// UNITS: metres: the distance over which the far sea's flat colour takes over by e
#define SEA_FAR 200.0f

// How far the sea `metres` from the eye has gone into its one deep colour, 0 near to 1 at the horizon. Without it the sky's pale horizon,
// mirrored ever more toward a grazing view, lays a bright band on the middle distance, and the day's sea is to be light near and deep far.
float SeaFar(float metres)
{
    return 1.0f - exp(-metres / SEA_FAR);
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
