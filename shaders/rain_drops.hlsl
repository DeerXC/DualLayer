// rain_drops.hlsl - the rain of the storm night as drops in the world (docs/DESIGN.md 6.11): one quad for each drop, drawn instanced, after everything
//                   else of its picture, depth tested against what the picture has drawn (a wall hides the drops behind it) and not
//                   written.
// Instances:        0 .. n0 - 1: near streaks, then the middle ones, then the far ones (three boxes round the camera, each larger and
//                   sparser than the one before). A drop is a place in the world that its number gives; the
//                   fall moves it, and a box that follows the camera makes it come in on the far side when it leaves (rain.hlsli RainAxis).
// Streaks:          a quad along the fall, as wide in pixels as the drop is wide in the world (at least one pixel; thinner is fainter), so
//                   near drops are long and thick and far ones thin and faint, and the camera moving past them shows the parallax.
// Light:            the lamps of the moment (cbuffer Lamps) light a drop warm within a few metres of them (`glow_reach`); where the moon does
//                   not reach (the shadow map: the rain falls the way the moonlight travels) the drop is under cover and is not drawn.
// Distance:         a drop fades into the fog with its distance from the camera (`fade`): fainter and the colour of the fog, so far rain is a
//                   veil and not a line.
// Height:           when the camera is high over the ground the rain is thinned (`thin_from`, `thin_to`, `thin_keep`): each drop has a number
//                   of its own and is kept or not by it, so from the air the rain is a thin haze and not the strokes of the quay.
// Splashes:         VSSplash and PSSplash, a second instanced draw: one upright quad for each cell of the ground before the camera, set on the height that the
//                   map of the cover has there, so a splash lies where the rain meets the town and none is under a roof. Rejected: rings on the
//                   ground from a pass over the screen (they read as white rings, DESIGN 6.11); particles on the CPU, a state to keep for a
//                   pattern that place and time give.
// Slots:            b0 Frame, b2 Lamps, t0 and s0 the shadow map, as the scene left them (frame.hlsli); b3 = RainDrops; t22 the map of the cover, for VSSplash.
// Colour:           the blend is ONE, INV_SRC_ALPHA (render/ModelsRain.cpp, m_rainBlend): the pixel shader returns the colour times the alpha.
// KEEP IN SYNC:     struct RainDropConstants in src/render/RainSettings.h (field for field; 160 bytes, ten registers).
#include "common.hlsli"
#include "frame.hlsli"
#include "lighting.hlsli" // CloudNoise, which the film of water on stone (rain.hlsli RainFilm) reads
#include "rain.hlsli"

cbuffer RainDrops : register(b3)
{
    float4 dropView;   // x: width of the picture, y: height (pixels), z: tan of half the field of view up, w: the level of the sea (m)
    float4 dropFall;   // xyz: the direction that the rain falls in (world, unit), w: seconds (kept small)
    float4 dropCounts; // x, y, z: the streaks of the near, middle and far box, w: the cells of the splashes on a side of their square
    float4 dropBoxA;   // the near box: x: half its width (m), y: half its height, z: the length of a streak (m), w: its width (m)
    float4 dropBoxB;   // the middle box
    float4 dropBoxC;   // the far box
    float4 dropSpeed;  // x, y, z: the speed of fall in the three boxes (m/s)
    float4 dropLook;   // x, y, z: the strength of a streak in the three boxes, w: of a splash
    float4 dropTint;   // rgb: the colour of the rain (linear), a: how much of the light of the lamps a drop takes
    float4 dropMore;   // x: how far a lamp lights a drop (m), y: the rate of the fade into the fog (1/m), z: the share of the drops kept (0 .. 1),
                       // w: the shelter (0 .. 1)
}

struct VSOut
{
    float4 position : SV_Position;
    float3 shape : TEXCOORD0;  // x: across the streak -1 .. 1, y: along it 0 .. 1, z: its strength
    float3 colour : TEXCOORD1; // the colour of this drop (linear): the rain and the lamps on it, gone into the fog by its distance
    float3 world : TEXCOORD2;  // where the drop is (for the shelter)
};

#define RAIN_NUMBERS 4096.0 // KEEP IN SYNC: kRainNumbers of src/render/RainSettings.h: no near or middle box has more drops

static const uint kCorner[6] = {0, 1, 2, 2, 1, 3};

// The clip position moved along the segment to a, b until it is in front of the camera (w of at least 0.05).
float4 ClipFront(float4 a, float4 b)
{
    if (a.w >= 0.05)
    {
        return a;
    }
    const float t = (0.05 - a.w) / (b.w - a.w);
    return lerp(a, b, t);
}

// The colour of the rain at a place: it turns toward the colour of the lamps near it (not added to: a lit drop is warm, not white),
// then into the fog as far as `fade` says (RainDistanceFade).
float3 RainColour(float3 at, float fade)
{
    float3 hueSum = float3(0.0, 0.0, 0.0);
    float lightSum = 0.0;
    const int lamps = min(int(lampCount.x), MAX_LAMPS);
    [loop]
    for (int i = 0; i < lamps; ++i)
    {
        const float3 toLamp = lampPos[i].xyz - at;
        const float light = RainLampLight(dot(toLamp, toLamp), lampPos[i].w, dropMore.x);
        hueSum += RainLampHue(lampTint[i].rgb) * light;
        lightSum += light;
    }
    const float3 lit = lerp(dropTint.rgb, RainLampMix(hueSum, lightSum), saturate(RainLampShare(lightSum) * dropTint.a));
    return RainFogMix(lit, fogColor, fade);
}

VSOut VSMain(uint vertexId : SV_VertexID, uint instanceId : SV_InstanceID)
{
    VSOut o = (VSOut)0;
    o.position = float4(0.0, 0.0, 2.0, 1.0); // outside the view unless it is set below
    const uint corner = kCorner[vertexId];
    const float inst = float(instanceId);
    const float n0 = dropCounts.x;
    const float n1 = n0 + dropCounts.y;
    const float t = dropFall.w;
    float tier = 2.0;
    float local = inst - n1;
    if (inst < n0)
    {
        tier = 0.0;
        local = inst;
    }
    else if (inst < n1)
    {
        tier = 1.0;
        local = inst - n0;
    }
    const float number = local + RAIN_NUMBERS * tier; // one numbering for all the drops: no two boxes have the same pattern

    const float keep = RainKeep(dropMore.z, RainIndexHash(number, 6.0)); // thinned when the camera is high over the ground
    if (keep <= 0.002)
    {
        return o;
    }
    const float4 box = tier < 0.5 ? dropBoxA : (tier < 1.5 ? dropBoxB : dropBoxC);
    const float speedOfTier = tier < 0.5 ? dropSpeed.x : (tier < 1.5 ? dropSpeed.y : dropSpeed.z);
    const float strength = tier < 0.5 ? dropLook.x : (tier < 1.5 ? dropLook.y : dropLook.z);
    const float sizeXZ = 2.0 * box.x;
    const float sizeY = 2.0 * box.y;
    const float3 velocity = dropFall.xyz * (speedOfTier * (0.85 + 0.30 * RainIndexHash(number, 3.0)));
    const float relX = RainAxis(RainIndexHash(number, 0.0) * sizeXZ + velocity.x * t, eye.x, sizeXZ);
    const float relY = RainAxis(RainIndexHash(number, 1.0) * sizeY + velocity.y * t, eye.y, sizeY);
    const float relZ = RainAxis(RainIndexHash(number, 2.0) * sizeXZ + velocity.z * t, eye.z, sizeXZ);
    const float3 head = eye + float3(relX, relY, relZ);
    const float streakLength = box.z * (0.75 + 0.5 * RainIndexHash(number, 4.0));
    const float3 tail = head - dropFall.xyz * streakLength;
    const float3 middle = 0.5 * (head + tail);

    float4 clipHead = mul(float4(head, 1.0), viewProjection);
    float4 clipTail = mul(float4(tail, 1.0), viewProjection);
    if (clipHead.w < 0.05 && clipTail.w < 0.05)
    {
        return o; // behind the camera
    }
    const float4 headFront = ClipFront(clipHead, clipTail);
    const float4 tailFront = ClipFront(clipTail, clipHead);
    const float2 halfView = 0.5 * dropView.xy;
    const float2 pixelHead = headFront.xy / headFront.w * halfView;
    const float2 pixelTail = tailFront.xy / tailFront.w * halfView;
    const float2 along = pixelHead - pixelTail;
    const float alongLength = length(along);
    const float2 dir = alongLength > 0.001 ? along / alongLength : float2(0.0, 1.0);
    const float2 across = float2(-dir.y, dir.x);
    const float viewDepth = 0.5 * (headFront.w + tailFront.w);
    const float ppm = RainPixelsPerMetre(viewDepth, dropView.y, dropView.z);
    const float widthPixels = RainStreakPixels(box.w, ppm, 2.2);

    const bool atHead = (corner & 1u) != 0u;
    const float side = (corner & 2u) != 0u ? 1.0 : -1.0;
    float2 pixel = atHead ? pixelHead : pixelTail;
    pixel += across * (side * 0.5 * widthPixels) + dir * (atHead ? 0.5 : -0.5); // half a pixel of cap at each end
    const float4 clip = atHead ? headFront : tailFront;
    o.position = float4(pixel / halfView * clip.w, clip.z, clip.w);

    const float fade = RainDistanceFade(viewDepth, dropMore.y);
    const float alpha = RainDropAlpha(strength * fade * keep, RainBoxFade(relX, relY, relZ, sizeXZ, sizeY, sizeXZ),
                                      RainStreakCoverage(box.w, ppm), RainNearFade(viewDepth), RainSeaFade(middle.y, dropView.w));
    o.shape = float3(side, atHead ? 1.0 : 0.0, alpha);
    o.colour = RainColour(middle, fade);
    o.world = middle;
    return o;
}

float4 PSMain(VSOut input) : SV_Target
{
    float strength = input.shape.z * RainStreakShape(input.shape.x, input.shape.y);
    if (strength <= 0.003)
    {
        discard;
    }
    if (dropMore.w > 0.0)
    {
        strength *= RainShelter(MoonReach(input.world), dropMore.w); // under a roof, where the moon does not reach, there is no rain
    }
    return float4(input.colour * strength, strength);
}

// ---- the splashes on the ground (rain.hlsli, "the splashes on the ground")

Texture2D<float> coverMap : register(t22); // the town seen from straight above (surface.hlsli RainOpen reads it in the scene)

struct VSSplashOut
{
    float4 position : SV_Position;
    float2 place : TEXCOORD0;   // metres from the foot of the splash: across, up
    float3 splash : TEXCOORD1;  // x: its age, y: its strength, z: the metres of a pixel
    float4 shape : TEXCOORD3;   // x: half its width (metres, under 0 the crown is mirrored), y: its height (metres), z, w: the lengths of the second and the
                                // middle tick (parts of the first, 0: no middle one)
    float3 colour : TEXCOORD2;
};

// The lowest (x) and the highest (y) of four heights COVER_THIN round a place of the ground, from the map of the cover.
float2 CoverHeights(float2 xz)
{
    float2 size;
    coverMap.GetDimensions(size.x, size.y);
    float2 heights = float2(1.0e6, -1.0e6);
    for (int i = 0; i < 4; ++i)
    {
        const float2 side = float2((i & 1) != 0 ? COVER_THIN : -COVER_THIN, (i & 2) != 0 ? COVER_THIN : -COVER_THIN);
        const float2 uv = (xz + side - shoreMap.xy) * shoreMap.zw;
        const float height = CoverHeight(coverMap.Load(int3(uv * size, 0)));
        heights = float2(min(heights.x, height), max(heights.y, height));
    }
    return heights;
}

VSSplashOut VSSplash(uint vertexId : SV_VertexID, uint instanceId : SV_InstanceID)
{
    VSSplashOut o = (VSSplashOut)0;
    o.position = float4(0.0, 0.0, 2.0, 1.0); // outside the view unless it is set below
    // the cell of this instance: a square of cells before the camera, each cell fixed in the world
    const float side = dropCounts.w;
    const float2 ahead = normalize(skyForward.xz + float2(1.0e-5, 0.0));
    const float2 centre = eye.xz + ahead * SPLASH_AHEAD;
    const float2 cell = floor(centre / SPLASH_CELL) + float2(instanceId % (uint)side, instanceId / (uint)side) - floor(0.5 * side);
    const float phase = RainHash(cell.x, cell.y);
    const float age = SplashAge(dropFall.w, phase);
    if (age >= 1.0)
    {
        return o; // between two drops
    }
    const float turn = SplashRound(dropFall.w, phase);
    const float2 inCell = float2(RainHash(cell.x + 3.0 * turn, cell.y + 17.0), RainHash(cell.x + 41.0, cell.y + 5.0 * turn));
    const float2 xz = (cell + inCell) * SPLASH_CELL;
    const float2 heights = CoverHeights(xz);
    if (!SplashLands(heights.x, heights.y, dropView.w))
    {
        return o;
    }
    const float3 foot = float3(xz.x, heights.x, xz.y);
    const float viewDepth = dot(foot - eye, normalize(skyForward.xyz));
    if (viewDepth < 0.3)
    {
        return o;
    }
    const float ppm = RainPixelsPerMetre(viewDepth, dropView.y, dropView.z);
    const float2 inSquare = abs(xz - centre) / (side * SPLASH_CELL); // 0.5 at the edge of the square: no splash pops in or out there
    const float edge = 1.0 - smoothstep(0.4, 0.5, max(inSquare.x, inSquare.y));
    const float strength = dropLook.w * dropMore.z * edge * SplashFade(length(foot - eye), ppm);
    if (strength <= 0.003)
    {
        return o;
    }
    // an upright quad that faces the camera, a pixel wider than the crown all round
    const uint corner = kCorner[vertexId];
    const float big = lerp(SPLASH_LEAST, SPLASH_MOST, RainHash(cell.y + 29.0, cell.x + 7.0 * turn));
    const float lean = RainHash(cell.y, cell.x + turn) * 2.0 - 1.0;
    const float pixel = 1.0 / ppm;
    const float2 place = float2((corner & 2u) != 0u ? 1.0 : -1.0, (corner & 1u) != 0u ? 1.0 : 0.0) * (float2(SPLASH_HALF, SPLASH_TALL) * big + pixel);
    const float2 across = normalize(float2(foot.z - eye.z, eye.x - foot.x));
    const float3 at = foot + float3(across.x * place.x, place.y, across.y * place.x);
    o.position = mul(float4(at, 1.0), viewProjection);
    o.place = place;
    o.splash = float3(age, strength * SplashLeft(age), pixel);
    const float spread = lean < 0.0 ? lerp(-0.6, -1.0, -lean) : lerp(0.6, 1.0, lean);
    // no two crowns alike: the second tick is shorter than the first, and only every other crown has a middle one
    const float uneven = RainHash(cell.x + 11.0 * turn, cell.y + 53.0);
    o.shape = float4(SPLASH_HALF * big * spread, SPLASH_TALL * big, lerp(0.35, 1.0, uneven), frac(2.0 * uneven) < 0.5 ? 0.0 : lerp(0.5, 1.0, uneven));
    o.colour = RainColour(foot, RainDistanceFade(viewDepth, dropMore.y));
    return o;
}

float4 PSSplash(VSSplashOut input) : SV_Target
{
    // ticks that fly out of the foot: one to each side, and in some crowns a middle one, higher and leaning
    const float x = input.place.x;
    const float y = input.place.y;
    const float wide = input.shape.x;
    const float tall = input.shape.y;
    const float second = input.shape.z;
    const float third = input.shape.w;
    const float age = input.splash.x;
    float nearest = min(SplashTickDistance(x, y, wide, 0.7 * tall, age), SplashTickDistance(x, y, -wide * second, 0.6 * tall * second, age));
    if (third > 0.0)
    {
        nearest = min(nearest, SplashTickDistance(x, y, 0.35 * wide * third, tall * third, age));
    }
    const float pixel = input.splash.z;
    const float shape = saturate((0.5 * SPLASH_TICK - nearest) / pixel + 0.5); // a flat shape with an edge one pixel wide
    const float strength = shape * input.splash.y;
    if (strength <= 0.003)
    {
        discard;
    }
    return float4(input.colour * strength, strength);
}
