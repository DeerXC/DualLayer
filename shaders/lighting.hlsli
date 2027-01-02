// lighting.hlsli - the maths of the light that needs no texture and no constant buffer: the fall-off of a lamp, the shading of one
//                  lamp, the shoulder that bends a light that is too bright, the fade at the edge of the shadow map, the glow of a
//                  lamp in the air and the fog of the distance; and, since the style of the light (docs/DESIGN.md 6.2 and 6.3), the hard steps
//                  of the sun, the shadows of the clouds, the rim of an edge, the grade of the picture (contrast, saturation, vignette)
//                  and the phase of the light shafts; the cut of a threshold one pixel wide (AAStep) and the weight of a sample in a
//                  mean of light (KarisWeight).
// Why a file of its own: this is written in the part of HLSL that is also C++ (no swizzles, no out parameters, no textures), so
//                  tests/test_lighting.cpp includes it through a stand-in for the vector types (tests/hlsl_shim.h) and checks the
//                  numbers with the compiler of the tests: the shader file itself cannot be run without a GPU.
// Units:           metres; colours are linear (docs/CONVENTIONS.md).
// KEEP IN SYNC:    nothing in C++ depends on the numbers here except the defaults of render/LightingSettings.h (a lamp of strength 18
//                  under a street lamp, 3.4 m over the ground, lights it with 1.4).
#ifndef DL_LIGHTING_HLSLI
#define DL_LIGHTING_HLSLI

#define LAMP_SOFT 6.0f   // UNITS: square metres: how broad the source is: the light near a lamp is held down by it, so a wall a metre from a
                         // lantern has a soft pool and no white patch
#define LAMP_GAIN 1.345f // ... made up at the height of a street lamp: (3.4^2 + LAMP_SOFT) / (3.4^2 + 1.5), the light on the ground under it

// How much of its strength a lamp gives at `dist` metres: the inverse square, softened near the lamp (LAMP_SOFT) and multiplied by a
// smooth window that is exactly 0 at `range` (saturate(1 - (d / r)^4)^2: no hard edge to the circle of light). Rejected: a softening of
// 1.5, the heart of a small bulb: a wall a metre from a lantern then had five times the light of the ground under it and burnt out.
float LampAttenuation(float dist, float range)
{
    const float x = saturate(dist / max(range, 0.001f));
    const float x2 = x * x;
    const float window = saturate(1.0f - x2 * x2);
    return LAMP_GAIN * window * window / (dist * dist + LAMP_SOFT);
}

// How far the eye at a place `dist` metres from a lit lamp of the range `range` is used to its light, 0 .. 1: whole up to LAMP_USED of the range,
// none from the range on. There it sees with its cones and the stone keeps its own colour (NightBlue).
#define LAMP_USED 0.15f
float LampUsed(float dist, float range)
{
    return 1.0f - smoothstep(LAMP_USED * range, range, dist);
}

// UNITS: metres: a person as the lamps see them: an upright capsule over the feet
#define BODY_TALL 1.45f
#define BODY_WIDE 0.20f
#define BODY_SHADE 0.72f // how much of a lamp's light a body takes: the rest comes round it from the walls

// What a person whose feet stand at `feet` leaves of the light of a lamp at `lamp` on the point `p`, 1 - BODY_SHADE .. 1. The nearest way between the ray from the point to the
// lamp and the middle line of the body says it: shorter than the body is wide, the point lies in the shadow. The edge widens with the way from the body to the point, as that
// of a shadow does: sharp at the feet, soft at the head.
float BodyShade(float3 p, float3 lamp, float3 feet)
{
    const float3 ray = lamp - p;
    const float3 off = feet - p;
    const float flat2 = max(ray.x * ray.x + ray.z * ray.z, 1.0e-4f);
    const float t = (off.x * ray.x + off.z * ray.z) / flat2; // where the ray, seen from above, passes the feet
    if (t <= 0.0f || t >= 1.0f)
    {
        return 1.0f;
    }
    const float aside2 = max(off.x * off.x + off.z * off.z - t * t * flat2, 0.0f);
    const float high = p.y + t * ray.y - feet.y; // ... and how high over them
    const float soft = 0.03f + 0.05f * t * sqrt(flat2);
    const float over = max(high - BODY_TALL, max(-high, 0.0f));
    const float apart = sqrt(aside2 + over * over);
    return 1.0f - BODY_SHADE * (1.0f - smoothstep(BODY_WIDE - soft, BODY_WIDE + soft, apart)) / (1.0f + 0.25f * t * sqrt(flat2));
}

// What the cap of a lamp of the streets leaves of its light in the direction whose upward part is `up` (-1 .. 1, from the lamp): whole below and to the sides, a part of it above,
// so a wall is lit beside a lantern and under it, and darkens toward the eaves.
#define LAMP_CAP 0.30f
float LampCap(float up)
{
    return lerp(1.0f, LAMP_CAP, smoothstep(0.15f, 0.75f, up));
}

struct LampLight
{
    float3 diffuse;  // what it adds to a surface that has an albedo (multiply by it)
    float3 specular; // what it adds as a highlight (already has the strength of the shine)
};

// One lamp at `lp` with the range `lr` and the colour `lc` (colour times strength), on a surface at `p` with the normal `n`, seen from
// the direction `v` (to the eye). `shine`: strength of the highlight, `power`: how sharp it is (params y and z of a surface). The pool
// falls off smoothly (LampAttenuation) in the lamp's own colour (docs/DESIGN.md 6.11).
LampLight LampShade(float3 p, float3 n, float3 v, float3 lp, float lr, float3 lc, float shine, float power)
{
    LampLight r;
    r.diffuse = float3(0.0f, 0.0f, 0.0f);
    r.specular = float3(0.0f, 0.0f, 0.0f);
    const float3 d = lp - p;
    const float dist = length(d);
    if (dist >= lr)
    {
        return r;
    }
    const float3 l = d / max(dist, 1.0e-4f);
    const float ndl = saturate(dot(n, l));
    const float3 received = lc * LampAttenuation(dist, lr);
    r.diffuse = received * ndl;
    if (shine > 0.0f)
    {
        const float3 h = normalize(l + v);
        r.specular = received * (pow(saturate(dot(n, h)), max(power, 1.0f)) * shine * step(0.0001f, ndl));
    }
    return r;
}

// The weight of a sample in a mean of light that is tone-mapped afterwards (Karis 2014, the weighting of his temporal and HDR
// resolves): 1 / (1 + luminance), `c` already times the exposure. A plain mean lets one very bright sample (a lamp, the sky beside a
// dark roof) carry the whole pixel, and the shoulder of the grade then bends the mean to as bright as the lamp: the edge stays a hard
// step. Weighted, each sample counts about as much as it shows after the tone curve; a flat colour is left as it is.
float KarisWeight(float3 c)
{
    return 1.0f / (1.0f + dot(c, float3(0.2126f, 0.7152f, 0.0722f)));
}

// A light that is brighter than `knee` is bent toward 1 (it never reaches it) instead of being cut off at 1 by the screen; one that
// is not is left as it is. The three colours are scaled together, so the hue of a bright lamp stays. The slope at the knee is 1:
// there is no visible start of the shoulder.
float3 SoftShoulder(float3 c, float knee)
{
    const float peak = max(c.x, max(c.y, c.z));
    if (peak <= knee)
    {
        return c;
    }
    const float room = 1.0f - knee;
    const float over = peak - knee;
    const float bent = knee + room * (over / (over + room));
    return c * (bent / peak);
}

// 1 inside the shadow map, falling to 0 over the last tenth of its width: the shadow ends softly at the edge of the box that follows
// the camera instead of with a line. (u, v): where the point is in the map, 0 .. 1.
float ShadowEdgeFade(float u, float v)
{
    const float edge = min(min(u, 1.0f - u), min(v, 1.0f - v));
    return saturate(edge * 10.0f);
}

// The filter of a shadow's edge: a tent over 5 x 5 texels in 3 x 3 compared samples, since the bilinear filter of the hardware adds up 2 x 2 texels
// at each. A sample stands between two texels where their weights in the tent ask it to. Along one axis: `s` (0 .. 1) the place of the point between
// two texels; TentPlace the three places in texels from the texel before it, TentWeight their weights, 12 together. A box of 3 x 3 left the stair of
// the texels in every slanting edge.
float3 TentPlace(float s)
{
    return float3((3.0f - 2.0f * s) / (4.0f - 3.0f * s) - 2.0f, (3.0f + s) / 7.0f, s / (1.0f + 3.0f * s) + 2.0f);
}
float3 TentWeight(float s)
{
    return float3(4.0f - 3.0f * s, 7.0f, 1.0f + 3.0f * s);
}

// The glow of a lamp in the air (DESIGN 6.3): the light a lamp scatters toward the eye from the air along one ray of sight, summed
// from the eye to the first surface. The light scattered at a point is taken as 1 / (core^2 + r^2), r its distance to the lamp: the
// inverse square, softened by `core` metres so it has a finite heart. Along a ray whose nearest point to the lamp is `along` metres from
// the eye and `across2` square metres off it, r^2 = across2 + (t - along)^2, and the sum from t = 0 to `end` has a closed form:
// (atan((end - along) / a) - atan(-along / a)) / a with a = sqrt(core^2 + across2). Multiplied by core / pi so that a ray straight
// through the lamp with nothing behind it gives 1. A surface before the lamp (a small `end`) ends the sum early: the glow is never
// drawn over what stands in front of the lamp, and a wall beside it keeps only the air in front of it, so no hard cut is seen.
float HaloScatter(float along, float across2, float end, float core)
{
    const float c = max(core, 0.001f);
    const float a = sqrt(c * c + max(across2, 0.0f));
    const float summed = atan((end - along) / a) - atan(-along / a);
    return max(summed, 0.0f) * c / (3.14159265f * a);
}

// ---- the fog (docs/DESIGN.md 6.3): one curve of density for everything, `density` at the sea and e times thinner every `height` metres
// over it, so the harbour lies in a thin haze and the heights are clear.

// UNITS: heights: how flat a ray is before the closed form gives way to its series (at 0 it is 0 / 0)
#define FOG_FLAT 1.0e-3f

// How much air, in metres of the air at the sea, a straight way of `metres` crosses from the height `from` to the height `to` over the
// sea. The integral of exp(-y / height) along the way in closed form (y changes evenly along it): the air at its start times
// (1 - exp(-d)) / d, where d is the rise in heights; for a level way that is 1.
float FogAir(float from, float to, float metres, float height)
{
    const float d = (to - from) / height;
    const float mean = abs(d) < FOG_FLAT ? 1.0f - 0.5f * d : (1.0f - exp(-d)) / d;
    return metres * exp(-from / height) * mean;
}

// The part of a point's light that gives way to the colour of the fog, for a point `metres` from the eye: the eye `from` and the point
// `to` metres over the sea. The first `start` metres are clear; the rest of the way loses exp(-density * air) (Beer-Lambert), and
// never more than `most`, so the farthest land keeps some of its own colour.
float FogAmount(float from, float to, float metres, float density, float height, float start, float most)
{
    if (metres <= start)
    {
        return 0.0f;
    }
    const float air = FogAir(lerp(from, to, start / metres), to, metres - start, height);
    return most * (1.0f - exp(-density * air));
}

// The part of the blue air of a night (the set's fog_sky over 0) that a ray keeps by its slope, the y of its unit direction: all of it level and
// up, none from 30 degrees down on. The air of the clear night is blue against the sky behind a tower; over dark land looked down on from a
// height the same blue is a pale veil, which greyed the red roofs under the lighthouse (6.3). By day the haze lies before everything alike.
float FogUnderSky(float slope)
{
    return smoothstep(-0.5f, 0.0f, slope);
}

// ---- the style of the light --------------------------------------------------------------------------------------------------
// The light of the town is not photographic. The sun falls on a face in hard steps (the faces of a low-poly town read as separate
// planes, and a flat fill in three tones is the look of docs/DESIGN.md 6.2), the sun-less side of everything is lit by the sky
// (render/LightingSettings.h SkyLightOf), clouds drift their shadows over the stone, an edge
// that faces the light has a rim, rays of light stand in the air, and the picture is graded (the
// contrast, a little more colour, a soft dark corner; no hue is moved: that is the palette's). Every amount below is 0 .. 1 and 0 is the
// plain light that was before: the master `style` and the debug view "plain" of the game (key L) set all of them to 0.

struct StyleParams
{
    float toon;       // 0 .. 1: how much of the sun falls in hard steps (ToonRampEdge)
    float rim;        // the strength of the rim of an edge (RimTerm); 0: none
    float saturation; // 1 = as it is; the grade (StyleGrade)
    float vignette;   // 0 .. 1: how much darker the corners of the picture are
    float contrast;   // 1 = as it is: the light is raised to this power round the middle grey (StyleGrade)
    float cloud;      // 0 .. 1: how much of the sun a cloud takes (CloudShade)
    float shaft;      // the strength of the light shafts; 0: none
    float shaftSteps; // how many samples along a ray of sight
    float wash;       // 0 .. 1: the painted blotches of the stone (PaintAlbedo)
    float damp;       // 0 .. 1: how much darker and cooler the stone is near the water (PaintAlbedo)
    float3 farTint;   // the colour whose hue the sky leans to at the horizon (StyleSky); only its hue counts
    float farAmount;  // 0 .. 1: how far
    float highlight;  // 0 .. 1: how far a light that is over the knee goes toward the grey of its own brightness (StyleGrade)
    float black;      // 0 .. 1: the light the darkest place of the picture keeps (StyleGrade): a neutral veil, as of the air in the eye
    float toonEdge;   // UNITS: cosine: the soft edge of a step of the sun (ToonRampEdge); 0: hard. The pixel shader sets it from fwidth
    float3 toonSteps; // x, y: the cosines of the two steps of the sun, z: the part of the sun between them (ToonRampEdge)
};

// The analytic anti-aliasing of a hard threshold: 0 below `edge`, 1 above it, and between edge - width / 2 and edge + width / 2 a smooth
// rise (smoothstep). A pixel shader passes as `width` how much x changes over one pixel (fwidth(x), the sum of its screen-space
// derivatives across and down), so the cut is one pixel wide at any distance and any slope: the coverage of the pixel by the bright
// side, which MSAA cannot give (it shades a pixel once; only the edges of triangles get more samples). 0: a hard step (the narrowest
// that is divided by is a millionth).
float AAStep(float edge, float x, float width)
{
    const float k = saturate((x - edge) / max(width, 1.0e-6f) + 0.5f);
    return k * k * (3.0f - 2.0f * k);
}

// The occlusion of the hand-made town in three flat tones (docs/DESIGN.md 6.12: 2 to 3 steps on each face, a soft shadow under the eaves): the
// map's value rounded to the nearest of 1, `mid` and `deep` ([lighting] occlusion_middle, occlusion_deep), the cuts halfway between them, each
// `edge` wide in the map's units (AAStep; the map changes slowly over a wall, so a cut is soft over some centimetres). A face open to the sky keeps
// all its light, the band under an eave and the foot of a wall take the middle tone, a deep corner the deep one. `mid` 0 leaves the map as it is.
float OcclusionSteps(float occlusion, float mid, float deep, float edge)
{
    if (mid <= 0.0f)
    {
        return occlusion;
    }
    return deep + (mid - deep) * AAStep(0.5f * (mid + deep), occlusion, edge) + (1.0f - mid) * AAStep(0.5f * (1.0f + mid), occlusion, edge);
}

// How much of a surface's cosine to the sun remains after the hard steps of the sun (docs/DESIGN.md 6.3): three tones. None of the sun below a
// cosine of steps.x (0.14: the face is turned from it and has only the sky), steps.z of it from steps.x (0.46: a roof or the ground under a low
// sun), all of it from steps.y (0.52: a wall that faces the sun); the numbers are [lighting] toon_low, toon_middle and toon_high. Each edge is `edge` wide, in cosine units: the pixel shader passes the change of the cosine over one or two
// pixels, so that the edge of a step on a round thing is as soft as the edge of a drawn line and a flat face (which has no change) is flat.
// `amount` 0 leaves the cosine as it is. 0 at 0, 1 at 1 (to a rounding), only rising.
float ToonRampEdge(float x, float amount, float edge, float3 steps)
{
    const float banded = steps.z * AAStep(steps.x, x, edge) + (1.0f - steps.z) * AAStep(steps.y, x, edge);
    return lerp(x, banded, amount);
}

// The same with hard steps (the reference of the tests).
float ToonRamp(float x, float amount, float3 steps)
{
    return ToonRampEdge(x, amount, 0.0f, steps);
}

// A hash of a point of a grid, 0 .. 1.
float Hash21(float x, float z)
{
    return frac(sin(x * 127.1f + z * 311.7f) * 43758.5453f);
}

// The same hash, the same number for a corner from whichever cell it is reached. WHY: the compiler folds the + 1 of the next corner into the
// constants, so (ix + 1) * 127.1 of one cell and ix * 127.1 of the next can differ in their last bit, and the sine times 43758 makes
// another number of it: the two cells disagree about the corner they share, and a soft field has a straight step along the cell's side.
// `precise` keeps the sum as it is written.
float Hash21Exact(float x, float z)
{
    precise const float turn = x * 127.1f + z * 311.7f;
    return frac(sin(turn) * 43758.5453f);
}

// The smooth value at the place (fx, fz), 0 .. 1, of a cell between its four corners: a and b at z 0, c and d at z 1.
float CellNoise(float a, float b, float c, float d, float fx, float fz)
{
    const float ux = fx * fx * (3.0f - 2.0f * fx);
    const float uz = fz * fz * (3.0f - 2.0f * fz);
    return lerp(lerp(a, b, ux), lerp(c, d, ux), uz);
}

// Smooth value noise, 0 .. 1, on the fast hash: a step along a cell's side can appear (Hash21Exact), hidden where the pattern is small or broken up.
float CloudNoise(float x, float z)
{
    const float ix = floor(x);
    const float iz = floor(z);
    return CellNoise(Hash21(ix, iz), Hash21(ix + 1.0f, iz), Hash21(ix, iz + 1.0f), Hash21(ix + 1.0f, iz + 1.0f), x - ix, z - iz);
}

// The same noise without a step from cell to cell (Hash21Exact), for a pattern as large as the shade of the clouds.
float CloudNoiseExact(float x, float z)
{
    const float ix = floor(x);
    const float iz = floor(z);
    return CellNoise(Hash21Exact(ix, iz), Hash21Exact(ix + 1.0f, iz), Hash21Exact(ix, iz + 1.0f), Hash21Exact(ix + 1.0f, iz + 1.0f),
                     x - ix, z - iz);
}

// 1 where a cloud stands over the point (x, z) of the plane of the clouds, 0 where the sky is open; the edge is soft but short, like a
// painted one. Patches of about 25 m that drift by 0.5 m a second.
float CloudCover(float x, float z, float time)
{
    const float u = x * 0.045f + time * 0.022f;
    const float w = z * 0.045f + time * 0.009f;
    const float n = CloudNoiseExact(u, w) * 0.65f + CloudNoiseExact(u * 2.3f + 7.1f, w * 2.3f + 3.7f) * 0.35f;
    return smoothstep(0.48f, 0.64f, n);
}

// What is left of the sun at the point `p` when the clouds take `amount` of it: the point is moved along the light to the plane of the
// clouds (y = 0, with a light that is never lower than 0.3 of vertical so that a low sun does not stretch the patches without end).
float CloudShade(float3 p, float3 toLight, float time, float amount)
{
    const float k = p.y / max(toLight.y, 0.3f);
    return 1.0f - amount * CloudCover(p.x - toLight.x * k, p.z - toLight.z * k, time);
}

// The rim of an edge: 1 where the surface is seen edge-on (`ndv`, the cosine to the eye, near 0), 0 where it is seen squarely; the
// more where the light falls on it (`ndl`) and none on a floor (`ny`, the y of the normal: a floor seen from afar is all edge).
float RimTerm(float ndv, float ndl, float ny)
{
    const float edge = pow(saturate(1.0f - ndv), 3.0f);
    const float towardLight = 0.3f + 0.7f * saturate(ndl);
    const float notFloor = 1.0f - saturate(abs(ny) * 1.25f);
    return edge * towardLight * notFloor;
}

// The contact shadow of the traveller (docs/DESIGN.md 6.7): how much of the light (0 .. 1) a point of the ground loses
// near the feet, where the shadow map is too coarse to show the body standing on it. `offset` is the point minus the
// feet (metres), `ny` the y of its normal, `away` the unit direction on the ground away from the sun or the moon
// (0, 0, 0 when the light is overhead: then it is round). Its shape is an ellipse in the ground plane: `radius` across,
// (1 + stretch) times that along `away`, its centre moved along `away` so that its near end stays at the feet. Its
// edge fades over the outer `softness` of it (smoothstep of the elliptical distance), only on what faces up (a wall
// or a step's riser keeps its light), and it fades over `fade` metres above or below the feet (a fall lifts it away).
// The caller multiplies the light by 1 minus it, so the hue stays and, at a strength under 1, it is never black (6.3).
// 0 when the radius or the strength is 0.
float ContactShade(float3 offset, float ny, float3 away, float radius, float strength, float softness, float stretch,
                   float fade)
{
    if (radius <= 0.0f || strength <= 0.0f)
    {
        return 0.0f;
    }
    const float s = dot(away, away) > 0.5f ? stretch : 0.0f;
    const float flat2 = (offset.x * offset.x + offset.z * offset.z) / (radius * radius); // squared distance on the ground, in radii
    const float along = dot(float3(offset.x, 0.0f, offset.z), away) / radius;
    const float across2 = max(flat2 - along * along, 0.0f);
    const float a = (along - s) / (1.0f + s); // along the long axis, from its centre, in its own half-length
    const float r = sqrt(a * a + across2);    // 1 on the edge of the ellipse
    const float disc = 1.0f - smoothstep(1.0f - softness, 1.0f, r);
    const float up = smoothstep(0.5f, 0.8f, ny);
    const float level = 1.0f - smoothstep(0.0f, fade, abs(offset.y));
    return strength * disc * up * level;
}

// The stone of the city painted by hand: large soft blotches in value and in hue (patches of about 10 m; on a wall they are tall, like
// stains where the rain runs), and the damp of the foot of the town (`lowMist`, 0 .. 1: how near the water the point is, from the
// shader's NearSea): darker and cooler. Returns the new albedo; a `wash` and a `damp` of 0 give it back as it was.
#define PAINT_HUE 0.06f // how far a blotch leans to warm or cool, red against blue: at 0.22 one wall was a warm grey and the next, of the same stone, a cold one
float3 PaintAlbedo(float3 albedo, float3 p, float3 n, float lowMist, StyleParams s)
{
    const bool floorLike = abs(n.y) > 0.6f;
    const float u = floorLike ? p.x : p.x + p.z;
    const float w = floorLike ? p.z : p.y * 0.5f;
    const float raw = CloudNoise(u * 0.09f, w * 0.09f) * 0.65f + CloudNoise(u * 0.31f + 11.3f, w * 0.31f + 5.1f) * 0.35f;
    const float big = smoothstep(0.30f, 0.70f, raw); // value noise stays near 0.5: stretch it so that the blotches can be seen
    const float hue = smoothstep(0.25f, 0.75f, CloudNoise(u * 0.06f + 3.7f, w * 0.06f + 9.2f)) - 0.5f;
    const float value = lerp(1.0f, lerp(0.80f, 1.14f, big), s.wash);
    const float3 shift = float3(1.0f + PAINT_HUE * hue * s.wash, 1.0f, 1.0f - PAINT_HUE * hue * s.wash);
    const float wet = lowMist * s.damp;
    const float3 damp = lerp(float3(1.0f, 1.0f, 1.0f), float3(0.62f, 0.74f, 0.86f), wet);
    return albedo * shift * damp * value;
}

// The hue of the colour `c` moved toward the hue of `tint` by `amount` (0 .. 1), its brightness kept: only the hue moves. (A multiplier cannot do
// this: an orange horizon would stay orange.)
float3 LeanToHue(float3 c, float3 tint, float amount)
{
    const float3 grey = float3(0.2126f, 0.7152f, 0.0722f);
    const float3 leaning = tint * (dot(c, grey) / max(dot(tint, grey), 1.0e-4f));
    return lerp(c, leaning, amount);
}

#define LAMP_GREEN 0.3f  // a surface whose red is this part under its green, or more, is a green one (a pale mint wall: 0.31)
#define LAMP_PALER 0.45f // on it the light of a lamp goes this part of the way to a grey as bright

// The light `light` of the lamps as the surface of colour `albedo` takes it (6.11: a wall keeps its hue): the hue `tint` (LeanToHue), paler on a
// green surface. WHY: the light multiplies a surface channel by channel, and the lamp's strong red times a colour that is mostly green is a
// yellow: a mint wall turns lemon. The eye takes a part of the lamp's own colour out of what it sees there. Grey stone, wood, warm and violet
// walls (their red not under their green) take the whole peach: it warms them and leaves their hue in its family.
float3 LampOnSurface(float3 light, float3 tint, float3 albedo)
{
    const float green = saturate((1.0f - albedo.x / max(max(albedo.x, albedo.y), 1.0e-5f)) / LAMP_GREEN);
    const float bright = dot(tint, float3(0.2126f, 0.7152f, 0.0722f));
    return LeanToHue(light, lerp(tint, float3(bright, bright, bright), LAMP_PALER * green), 1.0f);
}

// Whether a lamp of the colour `tint` keeps its own hue on a surface: a red lamp, its green under a quarter of its red (the darkroom's safelight, DESIGN 5.2; the
// amber of the town's lamps has 0.6). In the peach of LampOnSurface a red room would be a warm one.
#define LAMP_RED 0.25f
#define LAMP_RED_ROOM 2.0f // TUNE: how many times more of a red lamp the paints of its room take than of another: at 1 the walls were brown behind an orange figure
bool LampIsRed(float3 tint)
{
    return tint.y < LAMP_RED * tint.x;
}

// How far a figure `dist` metres from a red lamp of the range `range` stands in its closed room, 0 .. 1: 1 to the far corner of the room, none
// from 0.6 of the range on. There the sky reaches nobody, and the light on a figure keeps its whole red (character_pass.hlsli).
float InRedRoom(float dist, float range)
{
    return 1.0f - smoothstep(0.45f, 0.60f, dist / max(range, 0.001f));
}

// How much of the lean of the far distance the sky has at `altitude` (the y of the ray of sight, -1 .. 1): all of it at the horizon and below it, where
// the far land melts into the sky, falling to none from 0.55 up (about 33 degrees), so that the sky overhead keeps its own colour.
float SkyHorizonWeight(float altitude)
{
    return 1.0f - smoothstep(0.08f, 0.55f, altitude);
}

// The sky leaning to the hue of the far distance (6.3): the fog takes its colour from the
// sky (atmosphere.hlsli FogColour), so the far land has that hue too. The brightness of the sky is kept. With a farAmount of 0 (the plain view) the sky is as it was.
float3 StyleSky(float3 sky, float altitude, StyleParams s)
{
    return LeanToHue(sky, s.farTint, SkyHorizonWeight(altitude) * s.farAmount);
}

// The sky light on a face of normal `n` while the sky is brighter on the side of the low sun `l` (the set's sky_side, `side`): an upright face on
// that side gets the part `side` more of it, leaning to the hue of the horizon there; one turned away gets less, leaning to the hue of the zenith.
// It is the first order of a sky that is not even, as skyUp and skyDown are along the height: a street in the shade keeps its planes apart by it.
#define SKY_SIDE_FAR 0.5f // what is lost on the far side, a part of what the near side wins: at 1 a wall there was near black
float3 SkySide(float3 skyLight, float3 n, float3 l, float3 horizon, float3 zenith, float side)
{
    const float level = max(sqrt(l.x * l.x + l.z * l.z), 1.0e-3f);
    const float toward = side * (n.x * l.x + n.z * l.z) / level; // 0 on the level, where the whole sky is seen
    const float3 sky = toward > 0.0f ? horizon : zenith;
    const float grey = max(0.2126f * sky.x + 0.7152f * sky.y + 0.0722f * sky.z, 1.0e-4f);
    const float3 hue = lerp(float3(1.0f, 1.0f, 1.0f), sky * (1.0f / grey), saturate(abs(toward)));
    return skyLight * hue * (1.0f + toward * (toward > 0.0f ? 1.0f : SKY_SIDE_FAR));
}

// What a surface looks like in the style: the light that is the sum of the plain one (the sky light, the sun in hard steps, the highlight, the
// glow of the surface and the lamps) and the rim. `sun`: what the shadow and the clouds leave of the sun (0 ..
// 1); `shine`: the highlight (already with its strength); `glow`: the light of its own; `lampDiffuse` and `lampSpecular`: the lamps
// (LampShade); `rimScale`: 1 for the things that keep their own colour, less for the stone of the city.
float3 StyleShade(float3 albedo, float3 n, float3 l, float3 v, float3 skyLight, float3 lightColor, float sun, float shine, float glow,
                  float3 lampDiffuse, float3 lampSpecular, float rimScale, StyleParams s)
{
    const float diffuse = saturate(dot(n, l));
    const float litAmount = ToonRampEdge(diffuse, s.toon, s.toonEdge, s.toonSteps) * sun;
    const float3 plain = albedo * skyLight + albedo * lightColor * litAmount + lightColor * (shine * sun) + albedo * glow +
                         albedo * lampDiffuse + lampSpecular;
    const float rim = RimTerm(saturate(dot(n, v)), diffuse, n.y) * s.rim * rimScale * (0.4f + 0.6f * sun);
    return plain + lightColor * rim;
}

// The blue of the night (docs/DESIGN.md 6.11). In dim light the eye sees with its rods, which tell no colours apart, and the brain reads
// what they send as blue; in bright light the cones see the colours. As a step of the light (Krawczyk, Myszkowski and Seidel 2005) the
// colour `c` (linear, after the exposure) goes toward `blue`, a colour of luminance 1, at its own brightness: by dim / (dim + brightness),
// half of the way at a brightness of `dim`. Only what is nearly grey goes: from NIGHT_GREY of the saturation (largest less smallest over
// largest) on it goes less, from NIGHT_COLOUR not at all, so the stone under the moon turns blue and the stone under a lamp, a flower and
// a painted wall stay as they are. `amount` 0 (by day, or where the eye is used to a lamp: LampUsed) gives `c` back.
#define NIGHT_GREY 0.20f
#define NIGHT_COLOUR 0.60f
float3 NightBlue(float3 c, float3 blue, float dim, float amount)
{
    const float brightness = dot(c, float3(0.2126f, 0.7152f, 0.0722f));
    const float peak = max(c.x, max(c.y, c.z));
    const float least = min(c.x, min(c.y, c.z));
    const float saturation = (peak - least) / max(peak, 1.0e-5f);
    const float over = brightness / dim;
    const float rods = 1.0f / (1.0f + over * over);
    const float grey = 1.0f - smoothstep(NIGHT_GREY, NIGHT_COLOUR, saturation);
    return lerp(c, blue * brightness, amount * rods * grey);
}

// How far a material has a colour of its own, 0 .. 1, by the saturation of its albedo (linear): brown wood, a painted door, a red roof have one; the
// stones, the earth and the pale walls (0.58 and less, by the caps of tools/map/island/palette.py) have none. It is asked of the material and not
// of its light, because brown wood under a blue sky sends out a grey, which NightBlue alone takes for stone.
#define OWN_GREY 0.59f
#define OWN_COLOUR 0.63f
float OwnColour(float3 albedo)
{
    const float peak = max(albedo.x, max(albedo.y, albedo.z));
    const float least = min(albedo.x, min(albedo.y, albedo.z));
    return smoothstep(OWN_GREY, OWN_COLOUR, (peak - least) / max(peak, 1.0e-5f));
}

// The contrast of the picture: the colour is raised to the power `contrast` round the middle grey of 0.18 (linear), so that what is
// darker than that gets darker and what is lighter gets lighter; 1 leaves it as it is. Per channel, so that a colour keeps its hue.
float3 StyleContrast(float3 c, float contrast)
{
    const float k = 0.18f;
    return float3(pow(max(c.x, 0.0f) / k, contrast) * k, pow(max(c.y, 0.0f) / k, contrast) * k, pow(max(c.z, 0.0f) / k, contrast) * k);
}

// The grade of the picture: the contrast, the colour pushed away from grey by `saturation`, the corners darkened by `vignette` and the darks lifted to `black` (ndcX and ndcY: the place on the screen, -1 .. 1). With the defaults
// of a plain light (amounts 0, saturation 1, vignette 0) the colour is returned as it is.
float3 StyleGrade(float3 c0, StyleParams s, float ndcX, float ndcY)
{
    const float3 grey = float3(0.2126f, 0.7152f, 0.0722f);
    float3 g = StyleContrast(c0, s.contrast);
    const float after = dot(g, grey);
    g = lerp(float3(after, after, after), g, s.saturation);
    g = float3(max(g.x, 0.0f), max(g.y, 0.0f), max(g.z, 0.0f));
    // A light that is far over the knee (a lamp on a pale ground, the sun on a lit wall) goes toward the grey of its own
    // brightness, as a bright light does on film: the soft shoulder that follows keeps the hue and so turned every such light into one flat
    // orange, with no grade left in it (6.3). From 0.9 to 2.4 of the brightest channel; with a highlight of 0 (the plain view) nothing.
    const float peak = max(g.x, max(g.y, g.z));
    const float toGrey = smoothstep(0.9f, 2.4f, peak) * s.highlight;
    const float own = dot(g, grey);
    g = lerp(g, float3(own, own, own), toGrey);
    const float corner = smoothstep(0.55f, 1.45f, sqrt(ndcX * ndcX + ndcY * ndcY));
    // the black level (docs/DESIGN.md 6.2): black becomes the grey `black`, white stays, and between them everything moves less and less
    return lerp(g * (1.0f - s.vignette * corner), float3(1.0f, 1.0f, 1.0f), s.black);
}

// How much of the light the air scatters toward the eye, by the cosine between the ray of sight and the direction to the light: a floor
// of 0.04 all round (a shaft is hardly seen away from the light), up to 1 straight toward it.
float ShaftPhase(float cosine)
{
    return 0.04f + 0.96f * pow(saturate(cosine), 5.0f);
}

// What of a ray of sight is a shaft: `litShare` (0 .. 1) is the part of the samples along it that the light reaches. A ray that is all
// in the light is plain haze (the fog has that already: the sky and the distance keep their gradient), a ray that is all in the
// shadow of a building has nothing, and a ray that crosses the edge of a shadow is where a shaft is seen: 4 m (1 - m), 1 at one half,
// 0 at both ends.
float ShaftEdge(float litShare)
{
    const float m = saturate(litShare);
    return 4.0f * m * (1.0f - m);
}

// The windows (docs/DESIGN.md 6.11, 6.12). A window is lit when its draw (0 .. 1, src/scene/SceneData.h WindowDraw) is under the
// share of the set of light; 1 lit, 0 dark.
float WindowLit(float draw, float share)
{
    return draw < share ? 1.0f : 0.0f;
}

// The part of its light a light has whose moment of going out is `moment` when the island's lights are `gone` of the way out (DESIGN 5.1
// beat 4): 1 before it, 0 from it on. KEEP IN SYNC: LightLeft and kOutFade in src/render/IslandLights.h.
#define OUT_FADE 0.06f
float LightLeft(float moment, float gone)
{
    return 1.0f - smoothstep(moment - OUT_FADE, moment, gone);
}

// The same for the glass of a lamp: a light of the festival's stage (the moment SAIL_MOMENT) has the share `sail`, whatever the island does.
// KEEP IN SYNC: LampLeft and kSailMoment in src/render/IslandLights.h.
#define SAIL_MOMENT 4.0f
float LampLeft(float moment, float gone, float sail)
{
    return moment < SAIL_MOMENT - 1.0f ? LightLeft(moment, gone) : sail; // the moment comes interpolated, a hair off its number
}

// The glass of a lamp of the warm colour `warm` with the part `left` of its light: out, a dark grey glass before an empty lantern (its
// amber alone, dimmed, reads as a faint light).
float3 LampGlass(float3 warm, float left)
{
    return lerp(float3(0.035f, 0.040f, 0.048f), warm, saturate(left));
}

// UNITS: 0 .. 1: how much of the sky a glass mirrors when seen straight on, and in the band of its shine: the rest of what the eye gets is the
// curtain behind it. TUNE: 0.18 and 0.60 laid a blue sheet over the cloth. Toward a grazing view it mirrors all of it (Schlick's curve, (1 - cos)^5)
#define GLASS_MIRROR 0.08f
#define GLASS_MIRROR_BAND 0.30f

// The glass of a window that is not lit: `shaded` the curtain behind it, lit as any surface, `sky` the sky on the ray it mirrors (linear),
// `facing` the cosine between the ray of sight and the glass's normal, `band` (0 .. 1) GlassBand there. The sky alone, flat over every pane, read by
// day as a hole through the house.
float3 GlassMirror(float3 shaded, float3 sky, float facing, float band)
{
    const float straight = GLASS_MIRROR + (GLASS_MIRROR_BAND - GLASS_MIRROR) * band;
    const float grazing = pow(1.0f - saturate(facing), 5.0f);
    return lerp(shaded, sky, straight + (1.0f - straight) * grazing);
}

// UNITS: metres: from one band of shine to the next, measured upright; GLASS_BAND_WIDE and _THIN are parts of it
#define GLASS_BAND_EVERY 2.4f
#define GLASS_BAND_WIDE 0.24f
#define GLASS_BAND_THIN 0.06f
#define GLASS_BAND_SHARE (GLASS_BAND_WIDE + GLASS_BAND_THIN)

// The slanted shine on a pane, a broad stripe and a thin one beside it: 1 in it, 0 outside. `slant` the place on the pane in metres (up plus a part of
// along), `draw` the window's own number, so that no two in a row have it at one place, `pixel` the size of a pixel there in metres: the stripes'
// edges are one pixel wide, and far away, where a pane is some pixels wide and they would be white flecks, first the thin one and then the broad
// one goes over into its mean.
float GlassBand(float slant, float draw, float pixel)
{
    const float at = slant / GLASS_BAND_EVERY + draw * 5.0f;
    const float wide = 2.0f * pixel / GLASS_BAND_EVERY;
    const float broad = 1.0f - AAStep(GLASS_BAND_WIDE, abs(frac(at) - 0.5f) * 2.0f, wide);
    const float thin = 1.0f - AAStep(GLASS_BAND_THIN, abs(frac(at + 0.22f) - 0.5f) * 2.0f, wide);
    return saturate(lerp(broad, GLASS_BAND_WIDE, saturate((pixel - 0.015f) / 0.025f)) + lerp(thin, GLASS_BAND_THIN, saturate((pixel - 0.008f) / 0.012f)));
}

// TUNE: 0.45 .. 1.2: the tangent of the height at which the sun of noon falls in at a window. The sun of the streets stands at 2.2, and its light ended on the
// first boards behind the sill: by day no room had sun on its floor
#define WINDOW_SUN_STEEP 0.62f
#define WINDOW_SUN_ASKEW 0.38f // how far it goes along the wall for each metre into the room, so the patch lies aslant across the boards
#define WINDOW_BAR 0.035f      // UNITS: metres: half the width of a bar; one stands in the middle, two lie across

// The sun that falls in at a window, on a point `p` of the room: x how much of it gets there, 0 .. 1, y 1 where the window has the word, 0 elsewhere (behind the
// wall, deeper than along.w, on another floor). The ray from the point back toward the sun meets the plane of the window, and what counts is where: inside the
// frame, and not on a bar. The edge widens with the length of the ray, so the patch is sharp at the wall and soft deep in the room.
// `at`: the middle of the window, w half its height; `along`: from there to its side, level, w the depth.
float2 WindowSun(float3 p, float4 at, float4 along)
{
    const float wide = length(float3(along.x, along.y, along.z));
    const float3 side = float3(along.x, along.y, along.z) / wide;
    const float3 off = p - float3(at.x, at.y, at.z);
    const float deep = off.z * side.x - off.x * side.z;
    if (deep < 0.0f || deep > along.w || off.y > at.w + 0.3f || off.y < -at.w - 1.6f)
    {
        return float2(0.0f, 0.0f);
    }
    const float across = dot(off, side) - WINDOW_SUN_ASKEW * deep;
    const float up = off.y + WINDOW_SUN_STEEP * deep;
    const float soft = 0.012f + 0.022f * deep;
    const float inside = (1.0f - smoothstep(-soft, soft, abs(across) - wide)) * (1.0f - smoothstep(-soft, soft, abs(up) - at.w));
    const float bar = min(abs(across), abs(abs(up) - at.w / 3.0f));
    const float open = lerp(0.35f, 1.0f, smoothstep(-soft, soft, bar - WINDOW_BAR));
    return float2(inside * open, abs(dot(off, side)) < wide + 0.6f ? 1.0f : 0.0f);
}

// How much of the sun of a window gets to the point `p` of a room past a thing that stands in it, a box from `low` to `high` along the axes of the town: the ray back toward the sun
// (`toward`, as WindowSun has it) is cut by the three pairs of planes of the box, and the length it runs inside says how deep the point lies in its shadow.
float BoxShade(float3 p, float3 toward, float3 low, float3 high)
{
    const float ax = (low.x - p.x) / toward.x;
    const float ay = (low.y - p.y) / toward.y;
    const float az = (low.z - p.z) / toward.z;
    const float bx = (high.x - p.x) / toward.x;
    const float by = (high.y - p.y) / toward.y;
    const float bz = (high.z - p.z) / toward.z;
    const float enters = max(max(min(ax, bx), min(ay, by)), min(az, bz));
    const float leaves = min(min(max(ax, bx), max(ay, by)), max(az, bz));
    if (leaves <= 0.0f)
    {
        return 1.0f; // behind the point
    }
    const float from = max(enters, 0.0f);
    return 1.0f - smoothstep(0.0f, 0.02f + 0.06f * from, leaves - from);
}

// The gloss of a surface (0 .. 1) in the alpha of the picture beside the moment whose grade it takes (0 or 1): the grade holds alpha between 0 and 1, so what stands under 0 or over 1
// costs it nothing. WHY: the pass that lays the images on smooth floors (wetground.hlsli) has the picture and its depth and must know a slab from a rug; a second target would be
// 8 MB more at four samples, written by every pass of the town.
float GlossAlpha(float moment, float gloss)
{
    return moment > 0.5f ? moment + gloss : moment - gloss;
}

// ... and back.
float GlossOfAlpha(float alpha)
{
    return max(alpha - 1.0f, max(-alpha, 0.0f));
}

// KEEP IN SYNC: kGlassSill and kGlassRise of src/scene/SceneData.h (GlassCode)
#define GLASS_SILL 0.1f
#define GLASS_RISE 0.3f

// UNITS: metres: the width of one fold of a curtain, at the mean
#define CURTAIN_FOLD 0.15f
// UNITS: 0 .. 1: of the height of the window: the gathered head of the curtain and its hem
#define CURTAIN_HEAD 0.07f
#define CURTAIN_HEM 0.05f

// The height in its window (0 the sill, 1 the head) of a point of glass of the code `code`; under 0 on a glass without a curtain.
float GlassRise(float code)
{
    return (code - 1.0f - GLASS_SILL) / GLASS_RISE;
}

// How much light the cloth of a drawn curtain gives back at a place, about 1: the folds in two flat tones, each of its own width, a darker line where it is
// gathered at the head and one over the hem. `across` metres along the window, `rise` the height in it (GlassRise), `draw` the window's own number, `pixel` the
// size of a pixel there in metres: the folds go over into their mean where they are some pixels wide, or they would flicker.
float CurtainFolds(float across, float rise, float draw, float pixel)
{
    const float at = across / CURTAIN_FOLD + 9.0f * draw;
    const float wave = sin(6.2831853f * at + 1.3f * sin(2.1f * at + 20.0f * draw));
    const float soft = clamp(6.2831853f * pixel / CURTAIN_FOLD, 0.05f, 1.0f);
    const float lit = lerp(AAStep(-0.25f, wave, soft), 0.58f, saturate((pixel - 0.02f) / 0.04f));
    const float edge = max(AAStep(1.0f - CURTAIN_HEAD, rise, pixel), 1.0f - AAStep(CURTAIN_HEM, rise, pixel));
    return lerp(0.82f, 1.07f, lit) * (1.0f - 0.16f * edge);
}

#endif
