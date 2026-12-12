// rain.hlsli - the maths of the rain of B (docs/DESIGN.md 6.11): drops that live in the world, small rings where they fall, the water that
//              runs downhill, the dry circle of the lantern, the wet look of stone and sky, and the sea and the halos in the rain.
//              No texture and no constant buffer.
// Why:         the first rain was three layers of streaks fixed to the screen: it did not change with the distance, did not move against
//              the town when the camera moved and was not hidden by anything. A drop here is a place in the world: a box round the camera
//              holds thousands of them, each fixed in the world while it falls, so that near ones are long and thick, far ones thin and
//              faint (a line under a pixel is drawn a pixel wide and fainter), the camera moving past them gives the parallax, the depth
//              buffer hides them behind what is nearer, and the shadow map of the moon says where a roof stands over them.
// Drops:       shaders/rain_drops.hlsl draws one quad for each drop (a streak along the fall, or a flat ring on the sea) and calls these.
// Rings:       cells of the ground plane (metres) seen from the depth of the picture (shaders/rain.hlsl).
// Plain HLSL that is also C++ through tests/hlsl_shim.h: only scalars and float3, no float2, no ddx, no texture (the tests of
//              tests/test_style.cpp, TestRain, run these functions). The names `near` and `far` are not used (windows.h defines them).
#ifndef DL_RAIN_HLSLI
#define DL_RAIN_HLSLI

// A number 0 .. 1 that differs from cell to cell, and a second one that does not follow it. Made of fractions and products only (no sine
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

float RainHash2(float a, float b)
{
    float x = frac(a * 0.1099f);
    float y = frac(b * 0.1060f);
    float z = frac(a * 0.0937f + b * 0.0371f);
    const float d = x * (y + 41.77f) + y * (z + 41.77f) + z * (x + 41.77f);
    x += d;
    y += d;
    z += d;
    return frac((x + y) * z);
}

// A cell index kept small (0 .. 1023): the hash of a large number loses its bits.
float RainWrap(float i)
{
    return i - 1024.0f * floor(i / 1024.0f);
}

// The dry circle of the lantern (3.2): 0 inside the sphere of `radius` round (cx, cy, cz), 1 outside it, a soft edge of `soft` metres.
// A radius of 0 or less is no circle.
float RainDry(float px, float py, float pz, float cx, float cy, float cz, float radius, float soft)
{
    if (radius <= 0.0f)
    {
        return 1.0f;
    }
    const float dx = px - cx;
    const float dy = py - cy;
    const float dz = pz - cz;
    return smoothstep(radius, radius + max(soft, 0.01f), sqrt(dx * dx + dy * dy + dz * dz));
}

// A face is ground when its normal, turned to the eye, is within about 30 degrees of straight up (`cosUp`: the cosine to the up direction).
float RainGround(float cosUp)
{
    return smoothstep(0.70f, 0.90f, cosUp);
}

// The inverse depth (1 / z, 1 / metres) of a depth buffer value d: the pass of the rings (shaders/rain.hlsl) reads how far
// away what a pixel shows is. Depth buffer values are D3D ones (0 at the near plane, 1 at the far, not reversed, as
// Projection.h).
float InverseViewDepth(float d, float nearZ, float farZ)
{
    const float a = 1.0f / nearZ;
    return a - d * (a - 1.0f / farZ);
}

// How far the rings reach: all of them to 0.55 of `reach` metres, none from `reach`.
float RainRingReach(float metres, float reach)
{
    return 1.0f - smoothstep(0.55f * reach, reach, max(metres, 0.0f));
}

// The width of the line of a ring, in metres: thin near, never thinner than a pixel is far (`slope`: the size of a pixel at one metre).
float RainRingWidth(float metres, float slope)
{
    return max(0.018f, 1.1f * metres * slope);
}

// The rings on the ground plane at (x, z) metres: cells of `cell` metres, `density` 0 .. 1 of them with a ring; a ring grows from a point
// of its cell to `maxRadius` metres in 1 / `rate` seconds and fades as it grows. The cells round the pixel's are looked at as well, so
// a ring that crosses the edge of its cell is whole (`maxRadius` is less than `cell`). Returns the coverage 0 .. 1.
float RainRing(float x, float z, float time, float density, float cell, float maxRadius, float lineWidth, float rate)
{
    const float cx = floor(x / cell);
    const float cz = floor(z / cell);
    float best = 0.0f;
    for (int j = -1; j <= 1; ++j)
    {
        for (int i = -1; i <= 1; ++i)
        {
            const float gx = RainWrap(cx + float(i));
            const float gz = RainWrap(cz + float(j));
            if (RainHash(gx, gz) >= density)
            {
                continue;
            }
            const float centreX = (cx + float(i) + RainHash2(gx, gz)) * cell;
            const float centreZ = (cz + float(j) + RainHash2(gz + 7.0f, gx)) * cell;
            const float phase = frac(time * rate + RainHash(gz + 3.0f, gx + 5.0f));
            const float dx = x - centreX;
            const float dz = z - centreZ;
            const float distance = sqrt(dx * dx + dz * dz);
            const float ring = saturate(1.0f - abs(distance - phase * maxRadius) / max(lineWidth, 0.001f));
            best = max(best, ring * (1.0f - phase));
        }
    }
    return best;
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

// The line of a ring on the sea: 1 at `radius` from its middle, falling to 0 at `width` either side.
float RainRingProfile(float distance, float radius, float width)
{
    return saturate(1.0f - abs(distance - radius) / max(width, 1.0e-4f));
}

// How much of the rain reaches a point that the moon reaches by `lightAmount` (the share of the moon that is seen from it: 1 in the open,
// 0 under a roof): the rain falls the way the moonlight travels, so what is in the shadow of the moon is under cover. `strength` 0: none
// of it counts, 1: all of it.
float RainShelter(float lightAmount, float strength)
{
    return lerp(1.0f, saturate(lightAmount), saturate(strength));
}

// The strength of a drop: the product of what makes it less, never over 1.
float RainDropAlpha(float tierAlpha, float boxFade, float coverage, float lensFade, float seaFade, float dry)
{
    return saturate(tierAlpha * boxFade * coverage * lensFade * seaFade * dry);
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
// shadow is not lost in the rain. The sky as drawn and not the sky light: the shade of B is lit far above its dark sky (6.3), and a mirror
// of that lifted light made a wet stone lighter than a dry one (more than this part lifts the deepest dark of B out of the numbers of 6.10).
float3 RainReflect(float3 sky, float wetness)
{
    return sky * (0.3f * saturate(wetness));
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

// The sky under cloud: its colour leans toward the grey of its own brightness, a little cool and a little darker (`overcast`: 0 .. 1).
float3 RainOvercast(float3 sky, float overcast)
{
    const float grey = dot(sky, float3(0.2126f, 0.7152f, 0.0722f));
    const float3 flat = float3(grey * 0.94f, grey * 0.98f, grey * 1.06f);
    return lerp(sky, flat, saturate(overcast) * 0.65f);
}

// The moon behind cloud is a soft glow and not a disc: the sharp core goes, the broad glow grows.
float RainMoonCore(float overcast)
{
    return 1.0f - saturate(overcast);
}

float RainMoonGlow(float overcast)
{
    return 1.0f + 0.6f * saturate(overcast);
}

// ---- the sea and the lamps in the rain, and the water that runs downhill (docs/DESIGN.md 6.11) -------------------------------------
// The glint of the sun or the moon on water. Under cloud there is none: 1 in the clear (an overcast of 0: A, and the plain view), 0 from 0.4 (the
// overcast of B in the rain is 0.6). The sky of B in the rain has no moon disc (RainMoonCore), so the water must not show one: at 0.16, which the
// first version left at 0.6, a few hundred dashes of it were still on the sea from the air (75% of the 834 small bright marks measured on the
// picture were long and thin, and none was round, as a ring is).
float RainGlint(float overcast)
{
    return 1.0f - smoothstep(0.0f, 0.4f, saturate(overcast));
}

// How much of the white of the crests of the sea is left `metres` from the camera: all of it in the clear (A is not changed), and under cloud less
// and less with the distance, from 12 m to 70 m (to 1 - 1.4 x overcast: 0.16 at 0.6). The crests are patches of about 7 m, so from 60 m up they are
// white blobs of 50 pixels; in rain a far sea is grey and stippled, not blotched.
float RainSeaCrest(float metres, float overcast)
{
    return 1.0f - saturate(1.4f * overcast) * smoothstep(12.0f, 70.0f, max(metres, 0.0f));
}

// Wet air holds light: the halo of a lamp is 30% stronger at a wet look of 1 (6.11, "light in rain").
float RainHaloBoost(float wet)
{
    return 1.0f + 0.3f * saturate(wet);
}

// A normal in the view space of the camera (x right, y up, z forward) in the world, from the world axes of the camera.
float3 RainNormalToWorld(float3 n, float3 right, float3 up, float3 forward)
{
    return right * n.x + up * n.y + forward * n.z;
}

// How steep a face is: the horizontal part of its world normal, the sine of its angle from level (0 on a level floor, 1 on a wall).
float RainSlope(float nx, float nz)
{
    return sqrt(nx * nx + nz * nz);
}

// How much a slope carries a rill: none under about 3 degrees (a level paving holds a sheen and rings, not a stream), the whole of it from 6 to 30
// degrees (a street, a stair, a hillside) and none again from 40 (a wall).
float RainRillSlope(float slope)
{
    return smoothstep(0.05f, 0.11f, slope) * (1.0f - smoothstep(0.50f, 0.64f, slope));
}

// The way the water runs on a face, downhill: the horizontal part of its normal as a unit vector (x and z); 0 on a level face. A ramp that rises
// toward +x has the normal (-s, 1, 0), and the water runs to -x.
float RainFlowX(float nx, float nz)
{
    const float s = sqrt(nx * nx + nz * nz);
    return s > 1.0e-4f ? nx / s : 0.0f;
}

float RainFlowZ(float nx, float nz)
{
    const float s = sqrt(nx * nx + nz * nz);
    return s > 1.0e-4f ? nz / s : 0.0f;
}

// The half width of a rill in metres: thin near, never thinner than a pixel and a fifth far (`slope`: the size of a pixel at one metre).
float RainRillWidth(float metres, float pixelSlope)
{
    return max(0.03f, 1.2f * metres * pixelSlope);
}

// The rills at (x, z) metres on a face where the water runs along the unit vector (fx, fz): lanes of `cell` metres across the flow, `density` of the
// segments of each lane present; a segment is `length` metres long, `width` (half) wide, and runs downhill at `speed` m/s, so that the pattern at
// time t + dt is the pattern at t moved by speed x dt along the flow. Faint at the tail, full at the head (RainStreakShape). 0 .. 1.
float RainRill(float x, float z, float fx, float fz, float time, float speed, float cell, float period, float length, float width,
               float density)
{
    const float u = z * fx - x * fz;                    // across the flow
    const float v = x * fx + z * fz - time * speed;     // along it (downhill positive), moving with the water
    const float col = floor(u / cell);
    const float row = floor(v / period);
    const float c = RainWrap(col);
    const float r = RainWrap(row);
    if (RainHash(c, r) >= density)
    {
        return 0.0f;
    }
    const float centre = (0.25f + 0.5f * RainHash2(c, r)) * cell;
    const float across = min(max((u - col * cell - centre) / max(width, 1.0e-4f), -1.0f), 1.0f);
    const float start = RainHash2(r + 13.0f, c) * max(period - length, 0.0f);
    const float t = (v - row * period - start) / max(length, 1.0e-4f);
    if (t < 0.0f || t > 1.0f)
    {
        return 0.0f;
    }
    return RainStreakShape(across, t);
}

// Two coverages laid one over the other: never more than 1, never less than the larger.
float RainOver(float a, float b)
{
    return 1.0f - (1.0f - saturate(a)) * (1.0f - saturate(b));
}

#endif
