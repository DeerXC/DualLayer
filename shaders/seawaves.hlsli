// seawaves.hlsli - the waves of the sea (docs/DESIGN.md 6.6): one swell and three smaller waves that move the sea's grid (Gerstner
//                  waves), the waves that run in parallel to the coast near it, and the foam of their crests cut into short arcs.
// The swell:       a Gerstner wave moves each point of the water on a circle: up and down by sin(phase), forward and back along the
//                  wave's direction by cos(phase), so the points crowd together under a crest (it sharpens) and spread under a
//                  trough. phase = k (d . p) - omega t with k = 2 pi / length and omega = sqrt(g k), the pace of a wave of deep
//                  water. The swell's height, length and heading are the set of light's (`swell`, render/LightingSet.h); the three
//                  smaller waves follow it as parts of it (kSeaWaves), so one key makes a calm or a rough sea.
// The coast:       near the island the phase is read from the distance of the sea from the coast that the map tool bakes
//                  (render/ShoreMap.h): phase = k metres + omega t, so the lines of one phase are the lines of one distance and the
//                  crests run along the beach and the quay, toward it. They fade into the swell over SEA_COAST_FROM .. REACH.
// The crests:      the lines of one phase of a wave are its fronts. The foam is a band just past each crest on its down-wind side
//                  (SeaCrestBand, a lobe of the phase), cut into arcs by a noise read along the front (SeaArc). Stateless: every
//                  frame is the same function of the time, so a picture test sees what the game sees.
// Rejected:        FFT cascades of a wave spectrum (richer, but busier than the flat colour of 6.6 wants, and far more code than
//                  a bounded harbour needs); a baked looping tile of waves (one fetch, but no tuning per set of light).
// Needs:           shaders/lighting.hlsli first (CloudNoise); scalar arithmetic: tests/test_style.cpp reads it as C++.
#ifndef DL_SEAWAVES_HLSLI
#define DL_SEAWAVES_HLSLI

#define SEA_WAVES 4
#define SEA_GRAVITY 9.81f         // UNITS: metres a second squared: the pace of a wave of deep water, omega = sqrt(g k)
#define SEA_GRID_FIRST 0.15f      // UNITS: metres: the side of the middle cells of the sea's grid (scene/TownEffects.h AddSea) ...
#define SEA_GRID_GROWTH 0.036f    // ... and the part each ring of cells is wider than the one inside it. KEEP IN SYNC: render/MeshData.h
                                  // kSeaGridFirst, kSeaGridGrowth (tests/test_style.cpp checks)
#define SEA_COAST_LENGTH 6.0f     // UNITS: metres: the length of the waves that run in to the coast
#define SEA_COAST_RISE 0.8f       // their height at the coast, a part of the swell's (half of it where they begin)
#define SEA_COAST_FROM 4.0f       // UNITS: metres from the coast: whole up to here ...
#define SEA_COAST_REACH 12.0f     // ... and gone from here out (the baked distance ends at 25.5 m)
#define SEA_CREST_PAST 0.5f       // UNITS: radians of phase: the middle of the foam past the top of a crest, on its down-wind side
#define SEA_CREST_HALF 0.45f      // UNITS: radians of phase: half the width of the band of foam (a seventh of a wavelength in all)
#define SEA_ARC 1.6f              // UNITS: metres: the size of the pieces the noise along a front cuts the band into
#define SEA_ARC_CUT 0.6f          // the noise under which a front is taken away (the gaps between the arcs)
#define SEA_BEND 0.5f             // UNITS: radians of phase: how far a slow noise bends the fronts of the foam, so an arc curves ...
#define SEA_BEND_SIZE 14.0f       // UNITS: metres: ... over patches this large. The bend's own slope stays far under the swell's k:
                                  // where the two cancel the band widens into a flat island

// The waves after the swell, each as parts of it: x its length, y its heading turned from the swell's (radians), z its height. The
// swell itself is the first row. A shorter wave is also lower, so each is about as steep as the swell (k A within a third of it).
static const float3 kSeaWaves[SEA_WAVES] = {float3(1.0f, 0.0f, 1.0f), float3(0.61f, 0.49f, 0.45f), float3(0.37f, -0.58f, 0.25f),
                                            float3(0.23f, 0.21f, 0.12f)};

// Wave `i` of the sea whose swell is `height` metres high (its amplitude), `length` metres long and runs toward `heading` (radians
// from north, +z, turned toward east, +x): x, y its direction (unit, over x and z), z its wavenumber k (radians a metre), w its
// height (metres).
float4 SeaWaveOf(int i, float height, float length, float heading)
{
    const float3 part = kSeaWaves[i];
    const float a = heading + part.y;
    return float4(sin(a), cos(a), 6.2831853f / max(length * part.x, 0.1f), height * part.z);
}

// The phase of wave `w` (SeaWaveOf) at the place (x, z) of the water at rest and the time t (seconds).
float SeaPhase(float4 w, float x, float z, float t)
{
    return w.z * (w.x * x + w.y * z) - t * sqrt(SEA_GRAVITY * w.z);
}

// How much of a wave of `wavelength` metres is kept where a cell of the grid or a pixel is `cell` metres: none where it would be
// under four cells long (it could only flicker), all from eight, as a texture fades into its smaller mips.
float SeaSeen(float wavelength, float cell)
{
    return saturate((wavelength / max(cell, 1.0e-4f) - 4.0f) / 4.0f);
}

// The side of a cell of the sea's grid `metres` from its middle: the middle cells are SEA_GRID_FIRST, each ring SEA_GRID_GROWTH wider
// (a geometric row, so the side grows in a straight line with the distance, as the footprint of a pixel does).
float SeaGridCell(float metres)
{
    return SEA_GRID_FIRST + SEA_GRID_GROWTH * metres;
}

// How far the water at rest at (x, z) has moved at the time t (metres; y up): the sum of the Gerstner waves, each kept as far as the
// grid can draw it (`cell` metres a cell there). The points run on circles of the wave's height: a crest sharpens, a trough widens,
// and since every wave's k A is far under 1 / SEA_WAVES the surface never loops over itself.
float3 SeaMove(float x, float z, float t, float height, float length, float heading, float cell)
{
    float3 move = float3(0.0f, 0.0f, 0.0f);
    for (int i = 0; i < SEA_WAVES; ++i)
    {
        const float4 w = SeaWaveOf(i, height, length, heading);
        const float a = w.w * SeaSeen(6.2831853f / w.z, cell);
        const float phase = SeaPhase(w, x, z, t);
        move = move + float3(w.x * a * cos(phase), a * sin(phase), w.y * a * cos(phase));
    }
    return move;
}

// The normal of the moved surface over the place at rest (x, z), not made unit length: (-sum d.x k A cos, 1 - sum k A sin, -sum d.z k A
// cos), the derivative of the move across and along the waves. Each wave kept as far as a pixel of `footprint` metres shows it.
float3 SeaSwellNormal(float x, float z, float t, float height, float length, float heading, float footprint)
{
    float3 n = float3(0.0f, 1.0f, 0.0f);
    for (int i = 0; i < SEA_WAVES; ++i)
    {
        const float4 w = SeaWaveOf(i, height, length, heading);
        const float ka = w.z * w.w * SeaSeen(6.2831853f / w.z, footprint);
        const float phase = SeaPhase(w, x, z, t);
        n = n - float3(w.x * ka * cos(phase), ka * sin(phase), w.y * ka * cos(phase));
    }
    return n;
}

// ---- The ripples and the roughness (DESIGN 6.6). The ripples are short waves that only turn the normal. A wave a pixel cannot draw
// (SeaSeen) leaves the normal, but its slopes are still there inside the pixel: they become roughness. A sine of slope amplitude s
// has the slope variance s^2 / 2; the variance taken out of the normal is added to the variance of the lobe of the light (reflect.hlsli
// WaterSpecular), so the sum stays the same at every distance (as LEAN mapping and Bruneton et al. 2010 keep it). Near the eye the
// ripples are drawn and the sun's light breaks on them into dashes and dots; far away the same slopes widen the lobe into a smooth path.
#define SEA_RIPPLES 9
#define SEA_CAPILLARY 0.0015f // the slope variance of the waves shorter than any ripple (a sea of chop 1), never drawn: always roughness

// Each ripple: x, y its direction (unit, over x and z), z its length (metres), w its tilt (slope amplitude) on a sea of chop 1. Nine
// lengths in no simple ratio and headings spread round the compass, so their sum repeats nowhere a view can see (five drew a lattice).
static const float4 kSeaRipples[SEA_RIPPLES] = {float4(0.259f, 0.966f, 5.1f, 0.05f),
                                                float4(0.788f, -0.616f, 3.7f, 0.05f),
                                                float4(-0.921f, 0.391f, 2.9f, 0.045f),
                                                float4(-0.342f, -0.940f, 2.2f, 0.045f),
                                                float4(0.891f, 0.454f, 1.7f, 0.04f),
                                                float4(-0.500f, -0.866f, 1.3f, 0.04f),
                                                float4(0.996f, -0.087f, 1.0f, 0.035f),
                                                float4(-0.342f, 0.940f, 0.77f, 0.035f),
                                                float4(0.259f, -0.966f, 0.6f, 0.03f)};

// The chop of a sea whose ripples are `strength` (0 .. 2, the set's `sea`): a calm sea keeps a third of them.
float SeaChop(float strength)
{
    return 0.35f + 0.65f * strength;
}

// The slope of the ripples at the place (x, z) at the time t, a sea of ripples `strength`: each runs at the pace of a wave of deep water
// of its length (omega = sqrt(g k)) and is kept as far as a pixel of `footprint` metres shows it (SeaSeen).
float2 SeaRipples(float x, float z, float t, float strength, float footprint)
{
    float2 slope = float2(0.0f, 0.0f);
    const float chop = SeaChop(strength);
    for (int i = 0; i < SEA_RIPPLES; ++i)
    {
        const float4 r = kSeaRipples[i];
        const float k = 6.2831853f / r.z;
        const float tilt = r.w * chop * SeaSeen(r.z, footprint) * cos(k * (r.x * x + r.y * z) - t * sqrt(SEA_GRAVITY * k));
        slope.x += r.x * tilt;
        slope.y += r.y * tilt;
    }
    return slope;
}

// How much of the drawn ripples' tilt across the view a low eye drops, seen at the sine `down` under the horizon (0 .. 1): a ripple
// that tilts the water toward the eye moves a light's image up or down the picture and cuts the column into rows, one that tilts it
// sideways only blurs the column into round blobs, so seen low its share is left out (a licence of the style: the image keeps the
// lobe's narrow width and breaks into short horizontal dashes). Looking straight down nothing is left out: a pool broken both ways.
float SeaAcrossShare(float down)
{
    return saturate(1.0f - down);
}

// The least height (a sine) of the ray the rough sea mirrors toward the eye, for the slope variance m2: seen at a grazing angle only
// the facets leaning toward the eye show, and they mirror the sky about two slope deviations up; at least just over the horizon.
float SeaMirrorLift(float m2)
{
    return max(2.0f * sqrt(m2), 0.004f);
}

// The slope variance inside a pixel of `footprint` metres that the normal does not draw (both axes together, the Beckmann m^2 of
// reflect.hlsli): the part of the swell's waves and of the ripples a pixel leaves out (1 - seen^2 of each one's s^2 / 2), and the
// capillary waves. It grows with the footprint and the drawn variance falls by as much.
float SeaSlopeVariance(float strength, float height, float length, float heading, float footprint)
{
    const float chop = SeaChop(strength);
    float variance = SEA_CAPILLARY * chop;
    for (int i = 0; i < SEA_WAVES; ++i)
    {
        const float4 w = SeaWaveOf(i, height, length, heading);
        const float seen = SeaSeen(6.2831853f / w.z, footprint);
        variance += 0.5f * w.z * w.w * w.z * w.w * (1.0f - seen * seen);
    }
    for (int i = 0; i < SEA_RIPPLES; ++i)
    {
        const float seen = SeaSeen(kSeaRipples[i].z, footprint);
        const float s = kSeaRipples[i].w * chop;
        variance += 0.5f * s * s * (1.0f - seen * seen);
    }
    return variance;
}

// How much of the waves of the coast there is `metres` from it: all of it up to SEA_COAST_FROM, none from SEA_COAST_REACH.
float SeaCoastShare(float metres)
{
    return 1.0f - smoothstep(SEA_COAST_FROM, SEA_COAST_REACH, metres);
}

// The phase of the waves of the coast `metres` from it at the time t: a line of one distance is a front, and a front runs in toward the
// coast (the phase of a place grows with the time, so a given phase lies nearer the coast as time goes on).
float SeaCoastPhase(float metres, float t)
{
    const float k = 6.2831853f / SEA_COAST_LENGTH;
    return k * metres + t * sqrt(SEA_GRAVITY * k);
}

// The slope of the waves of the coast down their way in (along the distance's gradient, toward the sea), as metres a metre, for a swell
// `height` metres high: the waves rise as they reach the shallows (half the height where they begin, SEA_COAST_RISE of the swell's at
// the coast) and fade out to sea.
float SeaCoastSlope(float metres, float t, float height)
{
    const float share = SeaCoastShare(metres);
    const float rise = SEA_COAST_RISE * height * (1.0f - 0.5f * saturate(metres / SEA_COAST_REACH));
    return share * rise * (6.2831853f / SEA_COAST_LENGTH) * cos(SeaCoastPhase(metres, t));
}

// The band of foam of a wave at `phase` (SeaPhase, the crest at pi / 2, the wave running toward a growing phase): a lobe 0 .. 1 whose
// middle lies SEA_CREST_PAST past the crest, on the face the wave runs toward, and which is 0 from SEA_CREST_HALF away.
float SeaCrestBand(float phase)
{
    const float edge = cos(SEA_CREST_HALF);
    return saturate((cos(phase - 1.5707963f - SEA_CREST_PAST) - edge) / (1.0f - edge));
}

// The number of the crest whose band `phase` lies in: the same over the whole band (it changes at the trough, where there is no foam),
// so each crest gets a noise of its own.
float SeaCrestIndex(float phase)
{
    return floor((phase - 1.5707963f - SEA_CREST_PAST + 3.1415927f) / 6.2831853f);
}

// How much of crest `index` is kept at (u, v) metres (u along its front): a noise of pieces SEA_ARC long, cut at SEA_ARC_CUT with a soft
// edge, so a crest is a row of short arcs with gaps between and never a line across the sea. Each crest reads the noise elsewhere.
float SeaArc(float u, float v, float index)
{
    const float n = CloudNoise(u / SEA_ARC + index * 7.31f, v / SEA_ARC + index * 3.17f);
    return smoothstep(SEA_ARC_CUT - 0.1f, SEA_ARC_CUT + 0.1f, n);
}

// The foam of the crests at the place at rest (x, z), `metres` from the coast, at the time t, 0 .. 1 before its steps: the swell and the
// waves of the coast, each a band past its crests cut into arcs, its fronts bent a little by a slow noise of the place (SEA_BEND) so an
// arc curves; a wave whose band would be under three pixels (`footprint` metres a pixel) is left out. The swell's crests give way to
// those of the coast near it. One family of fronts: the smaller waves only move the surface, as crossing fronts drew a lattice.
float SeaCrests(float x, float z, float metres, float t, float height, float length, float heading, float footprint)
{
    const float coast = SeaCoastShare(metres);
    const float bend = SEA_BEND * (2.0f * CloudNoise(x / SEA_BEND_SIZE + 5.0f, z / SEA_BEND_SIZE) - 1.0f);
    const float4 w = SeaWaveOf(0, height, length, heading);
    const float phase = SeaPhase(w, x, z, t) + bend;
    const float along = w.y * x - w.x * z; // across the wave's way: along its fronts
    const float band = 2.0f * SEA_CREST_HALF / 6.2831853f; // the band's width, a part of the wavelength
    const float seen = saturate((band * 6.2831853f / w.z / max(footprint, 1.0e-4f) - 3.0f) / 3.0f);
    const float crest = SeaCrestBand(phase) * SeaArc(along, 0.0f, SeaCrestIndex(phase)) * seen * (1.0f - coast);
    // the coast's fronts have no straight line to run along: the noise is read at the place, its pieces each crest's own
    const float shore = 3.1415927f - SeaCoastPhase(metres, t) + bend; // turned, so that the band lies on the face toward the coast
    const float seenShore = saturate((band * SEA_COAST_LENGTH / max(footprint, 1.0e-4f) - 3.0f) / 3.0f);
    return max(crest, SeaCrestBand(shore) * SeaArc(x, z, SeaCrestIndex(shore)) * coast * seenShore);
}

#endif
