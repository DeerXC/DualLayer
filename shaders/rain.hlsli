// rain.hlsli - the maths of the rain of the storm night (docs/DESIGN.md 6.11): drops that live in the world, the wet look of stone and sky, and the sea
//              and the halos in the rain.
//              No texture and no constant buffer.
// Why:         the first rain was three layers of streaks fixed to the screen: it did not change with the distance, did not move against
//              the town when the camera moved and was not hidden by anything. A drop here is a place in the world: a box round the camera
//              holds thousands of them, each fixed in the world while it falls, so that near ones are long and thick, far ones thin and
//              faint (a line under a pixel is drawn a pixel wide and fainter), the camera moving past them gives the parallax, the depth
//              buffer hides them behind what is nearer, and the shadow map of the moon says where a roof stands over them.
// Drops:       shaders/rain_drops.hlsl draws one quad for each drop (a streak along the fall) and calls these.
// Plain HLSL that is also C++ through tests/hlsl_shim.h: only scalars and float3, no float2, no ddx, no texture (the tests of
//              tests/test_rain.cpp, TestRain, run these functions). The names `near` and `far` are not used (windows.h defines them).
#ifndef DL_RAIN_HLSLI
#define DL_RAIN_HLSLI

// A number 0 .. 1 that differs from cell to cell. Made of fractions and products only (no sine
// of a big number: its last bits are the number, and a GPU and a CPU do not agree on them), so that it is the same on any machine
// within a rounding and good for cell indices up to a thousand.
float RainHash(float a, float b)
{
    float x = frac(a * 0.1031f);
    float y = frac(b * 0.1030f);
    float z = frac(a * 0.0973f);
    const float d = x * (y + 33.33f) + y * (z + 33.33f) + z * (x + 33.33f);
    x += d;
    y += d;
    z += d;
    return frac((x + y) * z);
}

// ---- the drops in the world ------------------------------------------------------------------------------------------------------------
// A hash of the number of a drop: the number is cut into a column and a row so that what RainHash gets stays small (it is good for cell
// numbers up to a thousand), and `channel` (0 .. 6) gives the several numbers that a drop needs, one after the other independent.
float RainIndexHash(float index, float channel)
{
    const float row = floor(index / 128.0f);
    const float col = index - 128.0f * row;
    return RainHash(col + 128.0f * channel, row);
}

// One axis of a drop, relative to the camera. `base` is its place in the world (the hashed place plus what its fall has moved it by),
// `eye` the camera on this axis, `size` the width of the box that follows the camera. The result is in [-size / 2, size / 2): a drop that
// the fall or the camera carries out of the box comes in on the other side. While it does not wrap it is fixed in the world: when `eye`
// moves by d the result moves by -d.
float RainAxis(float base, float eye, float size)
{
    return (frac((base - eye) / size) - 0.5f) * size;
}

// How much of a drop is left at the edge of its box: all of it in the middle 60% of each axis, none at the edge, so that a drop does not
// pop in or out where the box ends. `rel` is the place from RainAxis, `size` the width of the box on that axis.
float RainBoxFade(float relX, float relY, float relZ, float sizeX, float sizeY, float sizeZ)
{
    const float fx = 1.0f - smoothstep(0.30f, 0.50f, abs(relX / sizeX));
    const float fy = 1.0f - smoothstep(0.30f, 0.50f, abs(relY / sizeY));
    const float fz = 1.0f - smoothstep(0.30f, 0.50f, abs(relZ / sizeZ));
    return fx * fy * fz;
}

// How many pixels a metre is at `viewDepth` metres from the camera, on a screen `heightPixels` high with `tanUp` the tangent of half the
// field of view up.
float RainPixelsPerMetre(float viewDepth, float heightPixels, float tanUp)
{
    return heightPixels / (2.0f * tanUp * max(viewDepth, 0.01f));
}

// The width of a streak on the screen, in pixels: its width in the world times the pixels in a metre, never under 1 (a line thinner than a
// pixel is drawn one pixel wide and fainter: RainStreakCoverage) and never over `maxPixels` (a drop at arm's length is a soft blur, not a bar).
float RainStreakPixels(float widthMetres, float ppm, float maxPixels)
{
    return min(max(widthMetres * ppm, 1.0f), maxPixels);
}

// How much of the strength of a streak is left when it is thinner than a pixel: its width in pixels, up to 1.
float RainStreakCoverage(float widthMetres, float ppm)
{
    return saturate(widthMetres * ppm);
}

// A drop at the lens is not drawn: none within 0.35 m, all from 1.4 m.
float RainNearFade(float viewDepth)
{
    return smoothstep(0.35f, 1.4f, viewDepth);
}

// A drop that has fallen into the sea is gone: all of it from 0.1 m over the sea, none from 0.15 m under it.
float RainSeaFade(float y, float seaY)
{
    return smoothstep(seaY - 0.15f, seaY + 0.10f, y);
}

// How much a lamp lights a drop at `distanceSquared` from it, 0 .. 1: a soft sphere of `reach` metres (never wider than the range of the lamp),
// full at the lamp and exactly 0 at its edge. The lamps of the scene reach 13 m and more; a drop is lit only near them, a few metres, so that the
// rain of a whole street is not warm because of one lamp (6.11).
float RainLampLight(float distanceSquared, float range, float reach)
{
    const float radius = max(min(range, reach), 0.1f);
    const float x = saturate(1.0f - distanceSquared / (radius * radius));
    return x * x;
}

// The colour of a lamp as a hue: its colour times its strength divided by its brightest channel, so that a lamp of strength 18 and one of
// strength 4 light a drop alike (the amount is RainLampLight). A lamp of no light has no hue.
float3 RainLampHue(float3 tint)
{
    const float peak = max(tint.x, max(tint.y, tint.z));
    return peak > 1.0e-4f ? tint / peak : float3(0.0f, 0.0f, 0.0f);
}

// How much of a drop's colour is the colour of the lamps, from the sum `lightSum` of the RainLampLight of all the lamps: 0 with no lamp, 0.6 at
// the middle of one, more with more lamps and never 1 (two lamps do not make a bonfire): k / (1 + k) with k = 1.5 * lightSum.
float RainLampShare(float lightSum)
{
    const float k = 1.5f * max(lightSum, 0.0f);
    return k / (1.0f + k);
}

// The hue of the lamps on a drop: the mean of their hues weighted by their lights (`hueSum` is the sum of each RainLampHue times its
// RainLampLight, `lightSum` the sum of the lights). With no light there is none.
float3 RainLampMix(float3 hueSum, float lightSum)
{
    return lightSum > 1.0e-4f ? hueSum / lightSum : float3(0.0f, 0.0f, 0.0f);
}

// How much of a drop is left at `viewDepth` metres from the camera when the air takes `rate` of the light of a drop per metre (6.11): 1 near,
// falling away with the distance until the far rain is a veil and not a line. 1 / (the series of e^x to the third power): near e^(-x), and it
// goes on falling. A rate of 0 is no fade.
float RainDistanceFade(float viewDepth, float rate)
{
    const float x = max(viewDepth, 0.0f) * max(rate, 0.0f);
    return 1.0f / (1.0f + x + 0.5f * x * x + x * x * x * (1.0f / 6.0f));
}

// The colour of a drop that has gone into the fog: the colour of the fog where the drop is all gone (`fade` 0), its own where it is whole (1).
float3 RainFogMix(float3 colour, float3 fogColour, float fade)
{
    return lerp(fogColour, colour, saturate(fade));
}

// Whether a drop is kept when the rain is thinned to `share` (0 .. 1): each drop has a number of its own between 0 and 1 (`hash`) and is kept
// while the share is over it, with a soft edge so that none pops in or out when the share moves. A share of 1 keeps every drop and 0 none, and
// of a flat crowd of drops exactly `share` are kept, the same ones every time: the edge is a smoothstep that is narrower the nearer the share
// is to 0 or 1 (a width of 1.5 s (1 - s), at most 2 for it to lie inside), so that it lies wholly inside 0 .. 1 and is symmetric, and the mean of the keeps is the share.
// The rain is thinned when the camera is high over the ground (6.11).
float RainKeep(float share, float hash)
{
    if (share >= 1.0f)
    {
        return 1.0f;
    }
    if (share <= 0.0f)
    {
        return 0.0f;
    }
    const float window = max(1.5f * share * (1.0f - share), 1.0e-4f);
    return smoothstep(0.0f, 1.0f, (share - hash) / window + 0.5f);
}

// The shape of a streak: `across` -1 .. 1 over its width (soft at the edge), `along` 0 at the tail to 1 at the head (faint at the tail, full
// near the head, ending softly).
float RainStreakShape(float across, float along)
{
    const float side = 1.0f - smoothstep(0.30f, 1.0f, abs(across));
    return side * (0.15f + 0.85f * along) * (1.0f - smoothstep(0.90f, 1.0f, along));
}

// How much of the rain reaches a point that the moon reaches by `lightAmount` (the share of the moon that is seen from it: 1 in the open,
// 0 under a roof): the rain falls the way the moonlight travels, so what is in the shadow of the moon is under cover. `strength` 0: none
// of it counts, 1: all of it.
float RainShelter(float lightAmount, float strength)
{
    return lerp(1.0f, saturate(lightAmount), saturate(strength));
}

// The strength of a drop: the product of what makes it less, never over 1.
float RainDropAlpha(float tierAlpha, float boxFade, float coverage, float lensFade, float seaFade)
{
    return saturate(tierAlpha * boxFade * coverage * lensFade * seaFade);
}

// ---- the drops that hang (docs/DESIGN.md 3.1) ----------------------------------------------------------------------------------------------
// The radius of a hanging drop from its number 0 .. 1: most are small, a few large enough to be looked into. A streak is a drop smeared by its
// fall while the shutter is open; at no speed the drop itself is left.
float RainBeadRadius(float hash)
{
    return 0.010f + 0.050f * hash * hash * hash;
}

// ---- the cover -------------------------------------------------------------------------------------------------------------------------
// The map of the cover is the town seen from straight above (surface.hlsli RainOpen): what is higher than a point by COVER_OVER keeps it dry.
// KEEP IN SYNC: kCoverTop and kCoverDeep in src/render/Planes.h.
#define COVER_TOP 120.0f     // UNITS: metres: the height at depth 0 ...
#define COVER_DEEP 160.0f    // UNITS: metres: ... and how far under it depth 1 lies
#define COVER_OVER 0.4f      // UNITS: metres: what is less than this over a point (its own kerb, a board) is no roof
#define COVER_THIN 0.35f     // UNITS: metres: what is narrower than about twice this is no roof either
#define COVER_MOON 0.3f     // what is left of the storm's thin moonlight on ground under a roof: bright, it would read as snow beside the wet
#define COVER_OFF_WALL 0.8f  // UNITS: metres: how far off a wall the point is asked, past the eaves over it

// The depth in the map of the cover of the height `y`.
float CoverDepth(float y)
{
    return (COVER_TOP - y) / COVER_DEEP;
}

// ---- the splashes on the ground (shaders/rain_drops.hlsl VSSplash) ----------------------------------------------------------------------
// A splash is a function of its place and of the time, nothing is kept from frame to frame: the ground is cut into cells, in each cell one drop
// falls every SPLASH_EVERY seconds, each cell at a moment of its own, and the number of the fall gives the splash another place in its cell.
#define SPLASH_CELL 0.45f   // UNITS: metres: the side of a cell
#define SPLASH_EVERY 0.75f  // UNITS: seconds: from one splash of a cell to its next; the clock of the rain (300 s) holds a whole number of them
#define SPLASH_LIFE 0.2f    // UNITS: seconds: how long a splash is seen
#define SPLASH_HALF 0.05f   // UNITS: metres: half the width of a crown ...
#define SPLASH_TALL 0.07f   // UNITS: metres: ... and its height
#define SPLASH_LEAST 0.8f   // the size of the smallest splash, a part of those two numbers ...
#define SPLASH_MOST 1.4f    // ... and of the largest
#define SPLASH_TICK 0.008f  // UNITS: metres: the thickness of its ticks
#define SPLASH_AHEAD 4.0f   // UNITS: metres: the square of cells round the camera lies this far before it
#define SPLASH_FAR 10.0f    // UNITS: metres: no splash is drawn from here on
#define SPLASH_LEVEL 0.10f  // UNITS: metres: a place whose surroundings differ more in height is an edge, a cord or a pitched roof: no splash

// The number of the fall that a cell is in at `seconds`, `phase` (0 .. 1) the moment of the cell.
float SplashRound(float seconds, float phase)
{
    return floor(seconds / SPLASH_EVERY + phase);
}

// The age of the splash of a cell in parts of its life: 0 as the drop falls, 1 and more when nothing is left of it.
float SplashAge(float seconds, float phase)
{
    return frac(seconds / SPLASH_EVERY + phase) * (SPLASH_EVERY / SPLASH_LIFE);
}

// How much of a splash is left at `age`: whole at first, gone at the end of its life.
float SplashLeft(float age)
{
    return 1.0f - smoothstep(0.5f, 1.0f, age);
}

// The part of its way, 0 (the ground) .. 1, that the head of a tick has gone at `age`, fast at first; its tail follows later, so the tick leaves the ground.
float SplashHead(float age)
{
    return 1.0f - (1.0f - age) * (1.0f - age);
}

float SplashTail(float age)
{
    return 0.85f * age * age;
}

// How far (x, y) lies from the tick that flies from the foot of the splash toward (tipX, tipY), all in metres. The tip sinks with the age, so the
// tick rises, opens to the side and falls.
float SplashTickDistance(float x, float y, float tipX, float tipY, float age)
{
    const float sunk = tipY * (1.0f - 0.85f * age * age);
    const float along = saturate((x * tipX + y * sunk) / (tipX * tipX + sunk * sunk));
    const float at = clamp(along, SplashTail(age), SplashHead(age));
    const float dx = x - at * tipX;
    const float dy = y - at * sunk;
    return sqrt(dx * dx + dy * dy);
}

// What the picture shows of a splash `metres` away where a metre is `ppm` pixels: none at SPLASH_FAR, and none where the crown is so few pixels high
// that it would be a dot that blinks.
float SplashFade(float metres, float ppm)
{
    return (1.0f - smoothstep(0.6f * SPLASH_FAR, SPLASH_FAR, metres)) * smoothstep(8.0f, 14.0f, SPLASH_TALL * ppm);
}

// Whether rain that falls on a place makes a splash there, from the lowest and the highest of the heights round it in the map of the cover: on level
// things over the sea only. The map holds the highest thing over each place, so what lies under a roof or an arch is never asked.
bool SplashLands(float lowest, float highest, float seaY)
{
    return highest - lowest < SPLASH_LEVEL && lowest > seaY + 0.2f;
}

// The height that the depth `depth` of the map of the cover stands for: the inverse of CoverDepth.
float CoverHeight(float depth)
{
    return COVER_TOP - depth * COVER_DEEP;
}

// ---- the wet look ----------------------------------------------------------------------------------------------------------------------
// How wet a face is: `wet` (0 .. 1) on a face that looks up, 0.35 of it on a wall. (`ny`: the y of its normal.)
float RainWetness(float ny, float wet)
{
    return wet * (0.35f + 0.65f * saturate(ny));
}

// Wet stone is darker: its colour is multiplied by 0.82 at full wetness. The hue is kept.
float3 RainDarken(float3 albedo, float wetness)
{
    return albedo * lerp(1.0f, 0.82f, saturate(wetness));
}

// A wet face mirrors the sky above it (`sky`: its zenith as it is drawn): a part of it is added, whatever the colour of the face, so that a
// shadow is not lost in the rain. The sky as drawn and not the sky light: the shade of the storm night is lit far above its dark sky (6.3), and a mirror
// of that lifted light made a wet stone lighter than a dry one (more than this part lifts its deepest dark out of the numbers of 6.11).
float3 RainReflect(float3 sky, float wetness)
{
    return sky * (0.3f * saturate(wetness));
}

#define RAIN_FILM_SIZE 5.0f   // UNITS: metres: the size of the places where more or less water stands on level stone ...
#define RAIN_FILM_LEAST 0.45f // ... and the film between them, a part of that in them
#define RAIN_FILM_DARK 0.08f  // the part of the stone's own light the water takes
#define RAIN_FILM_LAMP 0.50f  // the strength of a lamp's image on the film ...
#define RAIN_FILM_MOST 0.60f  // ... the brightness it comes near and never passes (RainFilmLimit) ...
#define RAIN_FILM_LONG 0.014f // ... and its spread, the slope variance of the film along the view ...
#define RAIN_FILM_WIDE 0.0015f // ... and across it: seen low over the ground the image is a long streak toward the eye

// How much of a film of water stands on the stone at (x, z), 0 .. 1: on level ground only (`ny`: the y of its normal), everywhere there in
// the rain, more of it in broad places without an edge, `wetness` that of the face (RainWetness). The film is a dark mirror: the stone
// under it is darker, and the sky and the lamps lie on it.
float RainFilm(float x, float z, float ny, float wetness)
{
    const float level = saturate((ny - 0.96f) * 40.0f);
    const float n = CloudNoise(x / RAIN_FILM_SIZE + 5.3f, z / RAIN_FILM_SIZE - 2.9f);
    return saturate(wetness) * level * lerp(RAIN_FILM_LEAST, 1.0f, smoothstep(0.2f, 0.8f, n));
}

// The part of what the film mirrors that the eye sees, at the cosine `nv` of the view on it: Schlick's curve with a lower power, for the
// tilted grains of wet stone mirror toward the eye before a level film would; never the whole of it.
float RainFilmMirror(float nv)
{
    return 0.14f + 0.56f * pow(1.0f - saturate(nv), 2.5f);
}

// The same for a smooth dry thing of gloss 1: Schlick's curve with the power 3, for worn stone is a little rough. Looked down on it mirrors nearly nothing and keeps its own colour; low
// over it, some metres ahead of the walker, the image comes. With the film's curve the slabs at the feet were grey in the evening's gold and spotted with pieces of houses.
float PolishMirror(float nv)
{
    return 0.03f + 0.80f * pow(1.0f - saturate(nv), 3.0f);
}

// ---- the town in the wet ground (shaders/wetground.hlsli) ------------------------------------------------------------------------------
#define WET_PUDDLE_SIZE 1.6f    // UNITS: metres: the size of a puddle ...
#define WET_PUDDLE_IMAGE 1.4f    // ... how much stronger than on the film (RainFilmMirror) the image stands in it ...
#define WET_STONE_IMAGE 0.3f     // ... and what the stone between the puddles still shows of it
#define WET_STREAK 0.16f        // UNITS: radians: how far the wet grain spreads a point of the image up and down (one sigma)
#define WET_WAVER 0.015f        // the tilt of the film that bends the image sideways, as a hand paints it ...
#define WET_WAVER_SIZE 0.22f    // UNITS: metres: ... over this length
#define WET_BREAK 0.012f        // the tilt toward the eye and away, which breaks the ends of the image into short strokes across the view ...
#define WET_BREAK_SIZE 0.09f    // UNITS: metres: ... over this length
#define WET_ROUGH 0.04f         // ... and the tilt either way of the outer two of the three rays of a pixel: their mean has no hard edge where one misses
#define WET_STEPS 36            // the steps of each of the three rays (reflect.hlsli), fewer than the water's ...
#define WET_GROW 1.16f          // ... and how much longer each is than the last: the image is drawn out up and down, so a step may be coarser here
#define WET_TOP 0.16f           // the part of the height of the screen over which the image fades toward its top, where the walls go on unseen

// Smooth value noise, 0 .. 1, on RainHash. WHY not CloudNoise: a corner reached from two cells can round to two numbers there (lighting.hlsli
// Hash21Exact); under the hard edge of a puddle the grid of the noise then showed as straight cuts on the ground.
float WetNoise(float x, float z)
{
    const float ix = floor(x);
    const float iz = floor(z);
    return CellNoise(RainHash(ix, iz), RainHash(ix + 1.0f, iz), RainHash(ix, iz + 1.0f), RainHash(ix + 1.0f, iz + 1.0f), x - ix, z - iz);
}

// How much of a puddle stands at (x, z), 0 (stone) .. 1 (water): places of about two sizes with soft edges.
float WetPuddle(float x, float z)
{
    const float broad = WetNoise(x / RAIN_FILM_SIZE + 5.3f, z / RAIN_FILM_SIZE - 2.9f);
    const float fine = WetNoise(x / WET_PUDDLE_SIZE - 7.1f, z / WET_PUDDLE_SIZE + 3.7f);
    return smoothstep(0.40f, 0.60f, 0.45f * broad + 0.55f * fine);
}

// How much of the image a face takes by the y of its normal: all of it up to a tilt of 14 degrees, none from 20 on. Wider than the level of
// RainFilm, since this normal is that of a flat triangle (from the depth): the film's own bounds drew the triangles of the square as patches.
float WetLevel(float ny)
{
    return smoothstep(0.94f, 0.97f, ny);
}

// What a pattern of `size` metres is worth where a pixel covers `footprint` metres of the ground: whole up to a quarter of it, nothing
// from the whole on, so that a pattern finer than a pixel is not drawn as dots that change with every step of the walker.
float WetDetail(float footprint, float size)
{
    return 1.0f - smoothstep(0.25f, 1.0f, footprint / size);
}

// How far up and down the screen (a part of its height) the streak of what lies `beyond` metres behind the mirror reaches, seen from
// `metres` away, with `tanUp` the tangent of half the field of view up: nothing at the foot of a wall, long for what stands far behind it.
float WetSpread(float metres, float beyond, float tanUp)
{
    return WET_STREAK * beyond / ((metres + beyond) * 2.0f * tanUp);
}

#define RAIN_GRAIN_COARSE 14.0f // the grain of the stone in the film: cells to a metre, a hand wide ...
#define RAIN_GRAIN_FINE 33.0f   // ... and a finger or two
#define RAIN_GRAIN_MEAN 0.447f  // what the grain leaves on average (test_rain adds it up)

// What the grain of the stone leaves of a lamp's streak at (x, z), 0.1 .. 1: the film dips between the grains. A size of grain fades to its
// average before its spots, half a cell across, are smaller than a pixel of `footprint` metres of the ground (WetDetail): finer ones are
// dots of one pixel, and the streak that moves over the ground with the walker sparkles.
float RainFilmGrain(float x, float z, float footprint)
{
    const float coarse = WetDetail(footprint, 0.5f / RAIN_GRAIN_COARSE);
    const float fine = WetDetail(footprint, 0.5f / RAIN_GRAIN_FINE);
    const float n = 0.5f * (lerp(0.5f, WetNoise(x * RAIN_GRAIN_COARSE, z * RAIN_GRAIN_COARSE), coarse) +
                            lerp(0.5f, WetNoise(x * RAIN_GRAIN_FINE + 4.7f, z * RAIN_GRAIN_FINE - 8.3f), fine));
    return lerp(RAIN_GRAIN_MEAN, lerp(0.1f, 1.0f, smoothstep(0.40f, 0.70f, n)), coarse);
}

// The image of a lamp `light` on the film, its brightness bent toward RAIN_FILM_MOST, its hue kept: under a lamp the image without a limit
// burns to one flat sheet of gold.
float3 RainFilmLimit(float3 light)
{
    return light / (1.0f + dot(light, float3(0.2126f, 0.7152f, 0.0722f)) / RAIN_FILM_MOST);
}

// The highlight of a wet face: a little shine where the surface had none, and a sharper one.
float RainSheenStrength(float shine, float wetness)
{
    return max(shine, 0.45f * saturate(wetness));
}

float RainSheenPower(float power, float wetness)
{
    return lerp(power, max(power, 28.0f), saturate(wetness));
}

#define RAIN_SHEEN_KNEE 0.10f // up to this part of the moon's light the sheen of a wet face stays as it is ...
#define RAIN_SHEEN_OVER 0.06f // ... and what is over it comes near this much more and never passes it

// The sheen `shine` of a face, its peak bent down as far as the face is wet. WHY: the moon behind the cloud has no disc (RainMoonCore), so it
// leaves no bright spot; with the whole peak, half the moon's light on top of the stone's own, the bends of a path and the
// foot of a slope that happen to lean toward it stood in the dark as patches of chalk.
float RainSheenLimit(float shine, float wetness)
{
    const float over = max(shine - RAIN_SHEEN_KNEE, 0.0f) * saturate(wetness);
    return shine - over + RAIN_SHEEN_OVER * over / (RAIN_SHEEN_OVER + over);
}

// The sky under cloud: its colour leans toward a cold blue of its own brightness, not a grey (`overcast`: 0 .. 1).
float3 RainOvercast(float3 sky, float overcast)
{
    const float grey = dot(sky, float3(0.2126f, 0.7152f, 0.0722f));
    const float3 flat = float3(grey * 0.58f, grey * 0.96f, grey * 1.45f);
    return lerp(sky, flat, saturate(overcast) * 0.65f);
}

// The moon behind the cloud of the storm (6.11) is only a brighter edge of cloud (sky.hlsli SkyStormClouds): its disc goes, and the broad
// glow round it, which would show through the cloud as a round light.
float RainMoonCore(float overcast)
{
    return 1.0f - saturate(overcast);
}

float RainMoonGlow(float overcast)
{
    return 1.0f - smoothstep(0.0f, 0.4f, saturate(overcast));
}

// ---- the sea and the lamps in the rain (docs/DESIGN.md 6.11) ----------------------------------------------------------------------
// The glint of the sun or the moon on water. Under cloud there is none: 1 in the clear (an overcast of 0: the dry sets of light, and the plain
// view), 0 from 0.4 on, as the glow round the moon. The sky of the storm night has no moon disc (RainMoonCore), so the water must not show one: a
// glint of 0.16 still drew a few hundred thin dashes on the sea seen from the air.
float RainGlint(float overcast)
{
    return RainMoonGlow(overcast);
}

// Wet air holds light: the halo of a lamp is 30% stronger at a wet look of 1 (6.11, "light in rain").
float RainHaloBoost(float wet)
{
    return 1.0f + 0.3f * saturate(wet);
}

#endif
