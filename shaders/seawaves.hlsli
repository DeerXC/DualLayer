// seawaves.hlsli - the waves of the sea (docs/DESIGN.md 6.6): one swell and three smaller waves that move the sea's grid (Gerstner
//                  waves), the waves that run in parallel to the coast near it, the foam of their crests cut into short arcs, and the
//                  patches of broken water on the storm night's open sea.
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
// Needs:           shaders/lighting.hlsli first (CloudNoise); scalar arithmetic: tests/test_sea.cpp reads it as C++.
#ifndef DL_SEAWAVES_HLSLI
#define DL_SEAWAVES_HLSLI

#define SEA_WAVES 4
#define SEA_GRAVITY 9.81f         // UNITS: metres a second squared: the pace of a wave of deep water, omega = sqrt(g k)
#define SEA_GRID_FIRST 0.15f      // UNITS: metres: the side of the middle cells of the sea's grid (scene/TownEffects.h AddSea) ...
#define SEA_GRID_GROWTH 0.036f    // ... and the part each ring of cells is wider than the one inside it. KEEP IN SYNC: render/MeshData.h
                                  // kSeaGridFirst, kSeaGridGrowth (tests/test_sea.cpp checks)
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

// How much of a wave of `wavelength` metres the grid moves where a cell of it is `cell` metres: none where it would be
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

// ---- The far sea (DESIGN 6.6): the sea's grid ends (a square round the eye, and the far plane), the sea does not. Where the grid
// does not reach, the sky's pass draws the sea on to the horizon on the plane of its level (shaders/models.hlsl PSSky, water.hlsli
// SeaShade), with the same functions as the grid, so the two meet without a seam.
#define SEA_HALF 360.0f      // UNITS: metres: half the side of the grid's square. KEEP IN SYNC: scene/TownEffects.h kSeaHalf ...
#define SEA_SNAP 20.0f       // UNITS: metres: ... and the steps the grid moves in, kSeaSnap (tests/test_sea.cpp checks both)
#define SEA_FAR_MARGIN 20.0f // UNITS: metres inside the grid's edge and the far plane from which the far sea is drawn too, under the grid:
                             // the swell moves the grid's vertices by up to a metre, and no pixel may fall between the two

// The metres along the ray `ray` (unit) from an eye `above` metres over the sea's level to the plane of that level; 0 for a ray that
// never meets it (level or upward, or an eye under the water).
float SeaFarDistance(float above, float3 ray)
{
    return above > 0.0f && ray.y < 0.0f ? above / -ray.y : 0.0f;
}

// True where the grid of the sea draws the place `at` (x, z) of its plane, seen `ahead` metres along the view from the eye at `eye`
// (x, z): inside the grid's square round the eye (centred in steps of SEA_SNAP, scene/TownEffects.h AddSea) and nearer than the far
// plane `farPlane`, both by SEA_FAR_MARGIN.
bool SeaGridHolds(float2 eye, float2 at, float ahead, float farPlane)
{
    const float off = max(abs(at.x - SEA_SNAP * floor(eye.x / SEA_SNAP + 0.5f)), abs(at.y - SEA_SNAP * floor(eye.y / SEA_SNAP + 0.5f)));
    return off < SEA_HALF - SEA_FAR_MARGIN && ahead < farPlane - SEA_FAR_MARGIN;
}

// ---- The footprint of a pixel on the sea (DESIGN 6.6). A pixel covers an ellipse of the water: `across` metres across the view (the
// pixel's angle times the distance) and across / sin(the view's angle under the horizon) along it, since a low eye sees the water
// foreshortened. A wave is drawn as far as the ellipse is small beside its length measured along the wave's own direction, so a low eye
// loses the waves running toward it long before those running across its view (the anisotropic filtering of a texture does the same).
#define SEA_DOWN_LEAST 0.005f // the least sine of the view under the horizon the footprint is worked out for (along at most 200 times
                              // across)

// How much of a wave of `wavelength` metres a pixel `footprint` metres wide (along the wave's way) draws: none under three footprints, all
// from six. A wave needs two samples a period (the Nyquist limit); near that limit each period falls on the pixels otherwise than the one
// before it, and the few ripples still drawn far out cross in a net that is in no water: they go while they are still drawn well.
float SeaShown(float wavelength, float footprint)
{
    return saturate((wavelength / max(footprint, 1.0e-4f) - 3.0f) / 3.0f);
}

// The footprint of a pixel on the sea seen along v (unit, toward the eye), `across` metres across the view: x, y the way away from the
// eye over the water (unit, over x and z), z the metres across the view, w along it.
float4 SeaFootprint(float3 v, float across)
{
    const float flat = sqrt(v.x * v.x + v.z * v.z);
    const float ax = flat > 1.0e-5f ? -v.x / flat : 1.0f;
    const float az = flat > 1.0e-5f ? -v.z / flat : 0.0f;
    return float4(ax, az, across, across / max(v.y, SEA_DOWN_LEAST));
}

// The width of the footprint `foot` (SeaFootprint) in the direction (dx, dz) (unit): the ellipse seen along that way, the cell a wave
// running that way is measured against.
float SeaFootAlong(float4 foot, float dx, float dz)
{
    const float along = (dx * foot.x + dz * foot.y) * foot.w;
    const float across = (dx * foot.y - dz * foot.x) * foot.z;
    return sqrt(along * along + across * across);
}

// The normal of the moved surface over the place at rest (x, z), not made unit length: (-sum d.x k A cos, 1 - sum k A sin, -sum d.z k A
// cos), the derivative of the move across and along the waves. Each wave kept as far as a pixel of footprint `foot` shows it.
float3 SeaSwellNormal(float x, float z, float t, float height, float length, float heading, float4 foot)
{
    float3 n = float3(0.0f, 1.0f, 0.0f);
    for (int i = 0; i < SEA_WAVES; ++i)
    {
        const float4 w = SeaWaveOf(i, height, length, heading);
        const float ka = w.z * w.w * SeaShown(6.2831853f / w.z, SeaFootAlong(foot, w.x, w.y));
        const float phase = SeaPhase(w, x, z, t);
        n = n - float3(w.x * ka * cos(phase), ka * sin(phase), w.y * ka * cos(phase));
    }
    return n;
}

// ---- The ripples and the roughness (DESIGN 6.6). The ripples are short waves that only turn the normal. A wave a pixel cannot draw
// (SeaShown) leaves the normal, but its slopes are still there inside the pixel: they become roughness. A sine of slope amplitude s
// has the slope variance s^2 / 2, all of it along the wave's direction d: (d . a)^2 of it along the view (a the way away from the eye)
// and the rest across it. The variance taken out of the normal is added to the variance of the lobe of the light on its own axis
// (reflect.hlsli WaterSpecular), so the sum stays the same at every distance (anisotropic LEAN mapping, Olano and Baker 2010; Bruneton
// et al. 2010). A low eye loses the waves running toward it first (its footprint is long along the view): the lobe grows long along the
// view and stays narrow across, so a light's image stretches toward the eye, and the longer waves still drawn break it into rows.
// The wind:        ripples are raised by the wind, so they run round its way: the variance of a ripple at the angle phi from the wind
//                  is cos^2s(phi) of what it would be along it, s = 2 (the directional spread of a wind sea), and the slopes across the
//                  wind are a fifth of those along it. The wind is the set's own (`wind`): the swell comes from far off. A low eye looking along the wind then sees few
//                  slopes across its view, and a light's image stays a narrow column; the roughness the pixel cannot draw takes the
//                  same spread.
#define SEA_RIPPLES 12
#define SEA_CAPILLARY 0.0015f // the slope variance of the waves shorter than any ripple (a sea of chop 1), never drawn: always roughness
#define SEA_SPREAD_ACROSS 0.1667f // the part of a wind sea's slope variance across the wind (cos^4 spread: 1/6 across, 5/6 along)
#define SEA_SPREAD_GAIN 1.389f    // the tilts' gain that keeps the ripples' whole slope variance that of the table along the wind
                                  // (sum of w^2 over sum of (w cos^2 phi)^2, under the root; tests/test_sea.cpp checks)

// Each ripple: x its angle from the wind (radians), y its length (metres), z its tilt (slope amplitude) on a sea of chop 1 before the
// spread. Twelve lengths in no simple ratio and angles in no order, so their sum repeats nowhere a view can see (five drew a lattice);
// the three under half a metre are the ones a low eye still draws across the near water, where they cut a light's image into thin rows.
static const float3 kSeaRipples[SEA_RIPPLES] = {float3(0.35f, 5.1f, 0.05f),   float3(-0.6f, 3.7f, 0.05f),   float3(0.1f, 2.9f, 0.045f),
                                                float3(0.9f, 2.2f, 0.045f),   float3(-0.25f, 1.7f, 0.04f),  float3(-1.1f, 1.3f, 0.04f),
                                                float3(0.55f, 1.0f, 0.035f),  float3(-0.45f, 0.77f, 0.035f), float3(1.2f, 0.6f, 0.03f),
                                                float3(-0.8f, 0.45f, 0.03f),  float3(0.2f, 0.34f, 0.028f),  float3(-1.3f, 0.26f, 0.025f)};

#define SEA_SHELTER 20.0f       // UNITS: metres from the coast: the open water over which the ripples grow to the set's whole ...
#define SEA_SHELTER_LEAST 0.3f  // ... from this part of it at the coast (the lee of the quays and the beach)

// The ripples' share `metres` from the coast: the wind raises ripples over the open water it blows across (its fetch), so the water
// of the harbour, close to the quays and in their lee, is calmer than the open sea. Smooth, so no line shows where it ends.
float SeaShelter(float metres)
{
    return SEA_SHELTER_LEAST + (1.0f - SEA_SHELTER_LEAST) * smoothstep(0.0f, SEA_SHELTER, metres);
}

// The chop of a sea whose ripples are `strength` (0 .. 2, the set's `sea`): a calm sea keeps a third of them.
float SeaChop(float strength)
{
    return 0.35f + 0.65f * strength;
}

// The share of a ripple's tilt at the angle `phi` (radians) from the wind: the root of the cos^4 spread, cos^2, times the gain.
float SeaSpread(float phi)
{
    const float c = cos(phi);
    return SEA_SPREAD_GAIN * c * c;
}

// Ripple `i` on a sea whose wind runs toward `heading` (radians from north toward east): x, y its direction (unit, over x and z), z
// its length (metres), w its tilt on a sea of chop 1, spread round the wind.
float4 SeaRippleOf(int i, float heading)
{
    const float3 r = kSeaRipples[i];
    const float a = heading + r.x;
    return float4(sin(a), cos(a), r.y, r.z * SeaSpread(r.x));
}

// The groups of the ripples. WHY: a sine runs in straight crests without an end, and where a pixel draws only two or three of the twelve their
// crests cross in a net or stand as a comb. A wind sea has short crests in groups that come and go, so a slow noise bends the crests of each
// ripple and swells and stills them; no ripple is drawn less sharply, and the whole slope variance stays the same.
#define SEA_GROUP_LONG 14.0f  // UNITS: metres: the size of the patches of the noise for the ripples over SEA_GROUP_PART ...
#define SEA_GROUP_SHORT 4.5f  // ... and for the shorter ones: some of their lengths each
#define SEA_GROUP_PART 1.2f   // UNITS: metres
#define SEA_GROUP_BEND 0.10f  // how far the noise moves the place of a crest, a part of a patch: the crests turn by up to a dozen degrees
#define SEA_GROUP_TURNS 8.0f  // UNITS: radians: how fast a ripple swells and stills over the noise: about one group in a patch

// The noise of the patches of `size` metres at (x, z) at the time t, two numbers about -0.5 .. 0.5. The patches run with the wind (its way `way`)
// at half the pace of a ripple a fifth of their size, as a group of waves of deep water does.
float2 SeaGroups(float x, float z, float t, float2 way, float size)
{
    const float run = 0.5f * t * sqrt(SEA_GRAVITY * 0.2f * size / 6.2831853f);
    const float u = (x - way.x * run) / size;
    const float w = (z - way.y * run) / size;
    return float2(CloudNoise(u + 3.7f, w - 8.1f) - 0.5f, CloudNoise(u - 12.9f, w + 5.3f) - 0.5f);
}

// The slope of the ripples at the place (x, z) at the time t, a sea of ripples `strength` with the wind toward `wind`: each runs at
// the pace of a wave of deep water of its length (omega = sqrt(g k)) and is kept as far as a pixel of footprint `foot` shows it
// (SeaShown).
float2 SeaRipples(float x, float z, float t, float strength, float wind, float4 foot)
{
    float2 slope = float2(0.0f, 0.0f);
    const float chop = SeaChop(strength);
    const float2 way = float2(sin(wind), cos(wind));
    const float2 longer = SeaGroups(x, z, t, way, SEA_GROUP_LONG);
    const float2 shorter = SeaGroups(x, z, t, way, SEA_GROUP_SHORT);
    for (int i = 0; i < SEA_RIPPLES; ++i)
    {
        const float4 r = SeaRippleOf(i, wind);
        const float k = 6.2831853f / r.z;
        const float shown = SeaShown(r.z, SeaFootAlong(foot, r.x, r.y));
        const float2 group = r.z > SEA_GROUP_PART ? longer : shorter;
        const float bend = SEA_GROUP_BEND * (r.z > SEA_GROUP_PART ? SEA_GROUP_LONG : SEA_GROUP_SHORT);
        const float crests = cos(k * (r.x * (x + bend * group.x) + r.y * (z + bend * group.y)) - t * sqrt(SEA_GRAVITY * k));
        // the swelling is a cosine of its own for each ripple: times the root of 2 its mean square is 1
        const float swelling = 1.4142136f * cos(SEA_GROUP_TURNS * (group.x + group.y) + 2.4f * (float)i);
        const float tilt = r.w * chop * shown * swelling * crests;
        slope.x += r.x * tilt;
        slope.y += r.y * tilt;
    }
    return slope;
}

// The least height (a sine) of the ray the rough sea mirrors toward the eye, for the slope variance `along` the view (one axis): seen
// at a grazing angle only the facets leaning toward the eye show, and they mirror the sky about two of their slope deviations along
// the view up (a tilt of s turns the ray by 2 s); at least just over the horizon.
float SeaMirrorLift(float along)
{
    return max(2.0f * sqrt(2.0f * along), 0.004f);
}

// The angle (radians) over which the facets of slope variance `across` (one axis, across the view) spread the rays the sea mirrors
// toward a pixel: a tilt of s turns the ray by 2 s, so twice the slopes' deviation.
float SeaMirrorSpread(float across)
{
    return 2.0f * sqrt(across);
}

// The slope variance of the capillary waves, x along the view of the footprint `foot` and y across it, with the wind's spread
// (SEA_SPREAD_ACROSS of it across the wind toward `wind`). No pixel draws them.
float2 SeaCapillaryVariance(float strength, float wind, float4 foot)
{
    const float windCos = sin(wind) * foot.x + cos(wind) * foot.y; // the cosine between the wind and the way along the view
    const float windAlong = windCos * windCos;
    const float all = SEA_CAPILLARY * SeaChop(strength);
    const float along = all * ((1.0f - SEA_SPREAD_ACROSS) * windAlong + SEA_SPREAD_ACROSS * (1.0f - windAlong));
    return float2(along, all - along);
}

// The slope variance inside a pixel of footprint `foot` (SeaFootprint) that the normal does not draw, x along the view and y across it
// (the axes of reflect.hlsli WaterLobe): of the swell's waves and the ripples each the part the pixel leaves out (1 - seen^2 of its
// s^2 / 2) on the axes of its direction, and the capillary waves (SeaCapillaryVariance). It grows with the
// footprint and the drawn variance falls by as much.
float2 SeaSlopeVariance(float strength, float wind, float height, float length, float heading, float4 foot)
{
    const float chop = SeaChop(strength);
    const float2 capillary = SeaCapillaryVariance(strength, wind, foot);
    float along = capillary.x;
    float across = capillary.y;
    for (int i = 0; i < SEA_WAVES; ++i)
    {
        const float4 w = SeaWaveOf(i, height, length, heading);
        const float seen = SeaShown(6.2831853f / w.z, SeaFootAlong(foot, w.x, w.y));
        const float left = 0.5f * w.z * w.w * w.z * w.w * (1.0f - seen * seen);
        const float toward = w.x * foot.x + w.y * foot.y;
        along += left * toward * toward;
        across += left * (1.0f - toward * toward);
    }
    for (int j = 0; j < SEA_RIPPLES; ++j)
    {
        const float4 r = SeaRippleOf(j, wind);
        const float seen = SeaShown(r.z, SeaFootAlong(foot, r.x, r.y));
        const float s = r.w * chop;
        const float left = 0.5f * s * s * (1.0f - seen * seen);
        const float toward = r.x * foot.x + r.y * foot.y;
        along += left * toward * toward;
        across += left * (1.0f - toward * toward);
    }
    return float2(along, across);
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

// ---- The strokes of a light in the water (DESIGN 6.6: short horizontal dashes)
#define SEA_STROKE_LONG 1.6f   // UNITS: metres: the length of a stroke, across the view ...
#define SEA_STROKE_WIDE 0.20f  // UNITS: metres: ... and its width along it (a low eye sees it thinner still)
#define SEA_STROKE_PIXELS 3.0f // the pixels a cell of the noise is high on the screen: farther the strokes grow by octaves, nearer ...
#define SEA_STROKE_FINEST -4.0f // ... they shrink, by this many octaves at the most
#define SEA_STROKE_CUT 0.58f   // the noise over which there is a stroke: about a quarter of the water
#define SEA_STROKE_EDGE 0.05f  // the soft edge of a stroke, in the noise's value
#define SEA_STROKE_BEND 1.8f   // how far a slower noise moves the noise along and across, in its cells: strokes long and short, gaps wide and narrow
#define SEA_STROKE_GROUP 0.28f // ... and how far it lifts and lowers the noise: many strokes in one place, few in the next
#define SEA_STROKE_DRIFT 0.12f // UNITS: metres a second: two layers of the noise run apart, so the strokes grow, part and close

// The noise of the strokes at `u` metres along them and `w` across them at the time t, for strokes `size` times as large as the nearest.
float SeaStrokeNoise(float u, float w, float t, float size)
{
    float a = u / (SEA_STROKE_LONG * size);
    float b = w / (SEA_STROKE_WIDE * size);
    const float slow = CloudNoise(0.23f * a + 1.9f, 0.31f * b - 6.3f) - 0.5f;
    a += 2.0f * SEA_STROKE_BEND * slow;
    b += SEA_STROKE_BEND * (CloudNoise(0.41f * a - 4.4f, 0.17f * b + 2.7f) - 0.5f);
    const float drift = t * SEA_STROKE_DRIFT / SEA_STROKE_WIDE;
    return 0.5f * (CloudNoise(a + 3.7f, b + drift) + CloudNoise(1.37f * a - 8.1f, 1.37f * b - drift)) + SEA_STROKE_GROUP * slow;
}

// Whether the water at the place at rest (x, z) lies in a stroke at the time t, 0 .. 1: flat pieces of the surface between the ripples,
// their ends pointed as a noise cut at one value has them. They lie across the view, for a stroke seen from its end is a streak: one layer
// of them is long over x, one over z, both fixed to the water, and they are mixed by the way (`foot` SeaFootprint x, y) the eye looks. Where
// a cell of theirs would be under SEA_STROKE_PIXELS high (a pixel is `foot` w metres along the view) they are twice as large, and so on, the
// two nearest sizes mixed as the grain's: a stroke is a few pixels high near and far.
// A light broken by them is a row of dashes and not one blot.
// `more`: how far the cut is lowered, so the strokes stand closer: a broad light fills more of them than a lamp (shaders/water.hlsli SailImage).
float SeaStrokesMore(float x, float z, float t, float4 foot, float more)
{
    const float over = smoothstep(0.25f, 0.75f, foot.x * foot.x); // 0 looking along z, 1 along x
    const float level = max(log2(max(foot.w, 1.0e-5f) * SEA_STROKE_PIXELS / SEA_STROKE_WIDE), SEA_STROKE_FINEST);
    const float low = exp2(floor(level));
    const float part = level - floor(level);
    float n = lerp(SeaStrokeNoise(x, z, t, low), SeaStrokeNoise(z, x, t, low), over);
    if (part > 0.0f)
    {
        n = lerp(n, lerp(SeaStrokeNoise(x, z, t, 2.0f * low), SeaStrokeNoise(z, x, t, 2.0f * low), over), part);
    }
    return smoothstep(SEA_STROKE_CUT - more - SEA_STROKE_EDGE, SEA_STROKE_CUT - more + SEA_STROKE_EDGE, n);
}

float SeaStrokes(float x, float z, float t, float4 foot)
{
    return SeaStrokesMore(x, z, t, foot, 0.0f);
}

// ---- The broken water of the storm night's open sea (DESIGN 6.6): crests that have just tipped over, pale grey, gathered in clusters where
// a squall lies on the water (SeaSquall, a noise that runs down the wind). A crest lies across the way of the swell, short and bent, with
// thinner foam behind it. They are read from the place and never from the swell's phase: foam drawn on the swell's crests
// lies in rows along its fronts, and from the gallery the rows read as lines painted across the sea.
#define SEA_OPEN_NEAR 60.0f   // UNITS: metres from the eye: the crests are whole up to here ...
#define SEA_OPEN_FAR 700.0f   // ... and gone into the haze from here
#define SEA_OPEN_GROUP 70.0f  // UNITS: metres: the size of the clusters, the only places with crests: where a squall lies on the water
#define SEA_OPEN_LONG 7.0f    // UNITS: metres: a crest across the way of the swell ...
#define SEA_OPEN_WIDE 3.0f    // UNITS: metres: ... and along it
#define SEA_OPEN_BEND 2.5f    // UNITS: metres: how far a slow noise pushes a crest's line forward and back
#define SEA_OPEN_TRAIL 0.9f   // UNITS: metres: how far the thin foam lies behind its crest ...
#define SEA_OPEN_THIN 0.3f    // ... and how pale it is, a part of the crest
#define SEA_OPEN_PIXELS 3.0f // the pixels a crest is high on the screen at least: farther off the crests are larger ...
#define SEA_OPEN_LARGEST 2.5f // ... by up to this many octaves, nearer ...
#define SEA_OPEN_FINEST -1.0f // ... smaller, by up to this many
#define SEA_OPEN_LIFE 9.0f    // UNITS: seconds: from one birth of a crest to its next
#define SEA_OPEN_AGE 16.0f    // UNITS: metres: crests this far apart are at ages of their own
#define SEA_OPEN_CALM 0.06f   // how far the cut of the crests rises and falls in that time
#define SEA_OPEN_DRIFT 4.0f   // UNITS: metres a second: the crests run with the swell, a little over half as fast as its waves (the water that tips over falls behind) ...
#define SEA_OPEN_SQUALL 10.0f // ... and the clusters with the squalls, which overtake them: a crest breaks as the squall comes over it and dies behind it. KEEP over SEA_OPEN_DRIFT
#define SEA_OPEN_LULL 0.7f     // how strong the clusters are that break with no squall over them and run with the crests: a storm sea is never bare between two squalls
#define SEA_SPRAY 0.20f        // how pale the spray is that a squall tears off the water, a part of the crests' white
#define SEA_SPRAY_LONG 45.0f   // UNITS: metres: it lies in streaks along the way of the squall, about so long ...
#define SEA_SPRAY_WIDE 5.0f    // ... and so wide
#define SEA_SPRAY_BEND 9.0f    // UNITS: metres: how far a slow noise bends the streaks: straight ones side by side are the furrows of a field
#define SEA_SPRAY_FAR 1400.0f  // UNITS: metres from the eye: it is seen farther out than the crests, as a paler patch that runs over the sea

// Where a squall lies on the open sea, 0 .. 1, at `across` metres across the way of the swell and `down` metres along it, in the frame that runs with the squalls.
float SeaSquall(float across, float down)
{
    const float u = across / SEA_OPEN_GROUP;
    const float w = down / SEA_OPEN_GROUP;
    return smoothstep(0.46f, 0.72f, 0.65f * CloudNoise(u + 11.0f, w - 4.0f) + 0.35f * CloudNoise(2.7f * u - 5.0f, 2.7f * w + 13.0f));
}

// The spray of the squalls at the place at rest `rest`: arguments and result as those of SeaOpenCrests. Where a pixel is longer than a streak is wide the streaks give
// way to their mean.
float SeaOpenSpray(float2 rest, float away, float along, float t, float2 way, float amount)
{
    const float across = way.y * rest.x - way.x * rest.y;
    const float down = way.x * rest.x + way.y * rest.y;
    const float run = (down - SEA_OPEN_SQUALL * t) / SEA_SPRAY_LONG;
    const float bent = (across + SEA_SPRAY_BEND * CloudNoise(across / (4.0f * SEA_SPRAY_WIDE) - 3.0f, 2.0f * run + 6.0f)) / SEA_SPRAY_WIDE;
    const float streak = smoothstep(0.35f, 0.80f, 0.6f * CloudNoise(bent + 2.0f, run) + 0.4f * CloudNoise(2.6f * bent - 8.0f, 2.2f * run + 4.0f));
    const float near = 1.0f - smoothstep(SEA_OPEN_NEAR, SEA_SPRAY_FAR, away);
    return amount * SEA_SPRAY * SeaSquall(across, down - SEA_OPEN_SQUALL * t) * near * lerp(0.4f, streak, SeaShown(2.0f * SEA_SPRAY_WIDE, along));
}

// The noise a crest is cut from, at `across` and `down` metres across the swell and along its way: longer across, its edge frayed by two
// finer octaves.
float SeaOpenShape(float across, float down)
{
    const float u = across / SEA_OPEN_LONG;
    const float w = down / SEA_OPEN_WIDE;
    return 0.65f * CloudNoise(u, w) + 0.25f * CloudNoise(2.3f * u + 0.7f * w + 3.1f, 2.3f * w + 8.7f) +
           0.10f * CloudNoise(5.1f * u - 1.9f * w - 6.4f, 4.7f * w + 1.3f);
}

// The crests of one size at `across` and `down` metres across the swell and along its way, 0 .. 1, in a cluster `group` (0 .. 1) strong: the crest
// itself and the thin foam behind it. The cut is higher where the cluster thins out, so its last crests are small as well as faint; `calm` lifts
// it further, and a crest shrinks to nothing as it rises (SeaOpenCrests).
float SeaOpenBroken(float across, float down, float group, float calm)
{
    const float bent = down + 2.0f * SEA_OPEN_BEND * (CloudNoise(across / SEA_OPEN_LONG - 7.0f, down / (4.0f * SEA_OPEN_LONG)) - 0.5f);
    const float cut = 0.80f - 0.08f * group + calm;
    const float crest = smoothstep(cut - 0.03f, cut + 0.03f, SeaOpenShape(across, bent));
    const float trail = smoothstep(cut - 0.10f, cut + 0.08f, SeaOpenShape(across, bent + SEA_OPEN_TRAIL));
    return max(crest, SEA_OPEN_THIN * trail);
}

// How pale the open sea is at the place at rest `rest`, `away` metres from the eye, a pixel `along` metres long on the water
// (SeaFootprint w), at the time t, the swell running toward `way` (unit, over x and z): 0 .. `amount` (the set's sea_crests), a part of the
// foam's white. Where a crest would be under SEA_OPEN_PIXELS high the crests are twice as large, and so on, and nearer half, the two nearest sizes mixed (as
// SeaStrokes); past SEA_OPEN_LARGEST they fade (SeaShown), so a low eye far off sees no slivers.
float SeaOpenCrests(float2 rest, float away, float along, float t, float2 way, float amount)
{
    const float across = way.y * rest.x - way.x * rest.y;
    const float down = way.x * rest.x + way.y * rest.y - SEA_OPEN_DRIFT * t;
    const float squall = SeaSquall(across, down - (SEA_OPEN_SQUALL - SEA_OPEN_DRIFT) * t);
    const float group = max(squall, SEA_OPEN_LULL * SeaSquall(across + 5.3f * SEA_OPEN_GROUP, down)); // (the same noise at another place of it)
    const float near = 1.0f - smoothstep(SEA_OPEN_NEAR, SEA_OPEN_FAR, away);
    const float level = clamp(log2(max(along, 1.0e-5f) * SEA_OPEN_PIXELS / SEA_OPEN_WIDE), SEA_OPEN_FINEST, SEA_OPEN_LARGEST);
    const float size = exp2(floor(level));
    const float part = level - floor(level);
    // every crest grows and dies: the cut rises and falls once in SEA_OPEN_LIFE seconds, its phase from a noise of the place, so that
    // neighbours are at different ages and nothing appears at once
    const float phase = t / SEA_OPEN_LIFE + 3.0f * CloudNoise(across / SEA_OPEN_AGE + 5.0f, down / SEA_OPEN_AGE - 17.0f);
    const float calm = SEA_OPEN_CALM * sin(6.2831853f * phase) + 0.02f;
    const float broken = lerp(SeaOpenBroken(across / size, down / size, group, calm), SeaOpenBroken(0.5f * across / size, 0.5f * down / size, group, calm), part);
    const float bright = 0.4f + 0.6f * CloudNoise(across / (2.0f * SEA_OPEN_LONG) + 21.0f, down / (2.0f * SEA_OPEN_LONG) - 9.0f);
    return amount * group * broken * bright * near * SeaShown(2.0f * SEA_OPEN_WIDE * exp2(SEA_OPEN_LARGEST), along);
}

#endif
