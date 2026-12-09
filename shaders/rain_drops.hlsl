// rain_drops.hlsl - the rain of B as drops in the world (docs/DESIGN.md 6.11): one quad for each drop, drawn instanced, after everything
//                   else of the picture of B, depth tested against what the picture has drawn (a wall hides the drops behind it) and not
//                   written.
// Instances:        0 .. n0 - 1: near streaks, then the middle ones, then the far ones (three boxes round the camera, each larger and
//                   sparser than the one before), then flat rings on the sea. A drop is a place in the world that its number gives; the
//                   fall moves it, and a box that follows the camera makes it come in on the far side when it leaves (rain.hlsli RainAxis).
// Streaks:          a quad along the fall, as wide in pixels as the drop is wide in the world (at least one pixel; thinner is fainter), so
//                   near drops are long and thick and far ones thin and faint, and the camera moving past them shows the parallax.
// Rings:            a flat quad on the sea at its level, with a ring that grows and fades; seen along the sea it is an ellipse.
// Light:            the lamps of the moment (cbuffer Lamps) light a drop warm within a few metres of them (`glow_reach`); where the moon does
//                   not reach (the shadow map: the rain falls the way the moonlight travels) the drop is under cover and is not drawn;
//                   inside the circle of the lantern there is no rain (3.2).
// Distance:         a drop fades into the fog with its distance from the camera (`fade`): fainter and the colour of the fog, so far rain is a
//                   veil and not a line.
// Height:           when the camera is high over the ground the rain is thinned (`thin_from`, `thin_to`, `thin_keep`): each drop has a number
//                   of its own and is kept or not by it, so from the air the rain is a thin haze and not the strokes of the quay.
// Slots:            b0 Frame, b2 Lamps, t0 and s0 the shadow map, as the scene left them (frame.hlsli); b3 = RainDrops.
// Colour:           the blend is ONE, INV_SRC_ALPHA (render/ModelsRain.cpp, m_rainBlend): the pixel shader returns the colour times the alpha.
// KEEP IN SYNC:     struct RainDropConstants in src/render/RainSettings.h (field for field; 176 bytes, eleven registers).
#include "common.hlsli"
#include "frame.hlsli"
#include "rain.hlsli"

cbuffer RainDrops : register(b3)
{
    float4 dropView;   // x: width of the picture, y: height (pixels), z: tan of half the field of view up, w: the level of the sea (m)
    float4 dropFall;   // xyz: the direction that the rain falls in (world, unit), w: seconds (kept small)
    float4 dropCounts; // x, y, z: the streaks of the near, middle and far box, w: the rings on the sea
    float4 dropBoxA;   // the near box: x: half its width (m), y: half its height, z: the length of a streak (m), w: its width (m)
    float4 dropBoxB;   // the middle box
    float4 dropBoxC;   // the far box
    float4 dropSpeed;  // x, y, z: the speed of fall in the three boxes (m/s)
    float4 dropLook;   // x, y, z: the strength of a streak in the three boxes, w: of a ring on the sea
    float4 dropTint;   // rgb: the colour of the rain (linear), a: how much of the light of the lamps a drop takes
    float4 dropSea;    // x: half the width of the box of the rings (m), y: the radius of a ring, z: its rate (cycles/s), w: the shelter (0 .. 1)
    float4 dropMore;   // x: how far a lamp lights a drop (m), y: the rate of the fade into the fog (1/m), z: the share of the drops kept (0 .. 1)
}

struct VSOut
{
    float4 position : SV_Position;
    float4 shape : TEXCOORD0;  // x, y: where on the quad (streak: across -1 .. 1 and along 0 .. 1; ring: -1 .. 1 both), z: 0 streak, 1 ring, w: strength
    float4 ring : TEXCOORD1;   // ring: x: its radius, y: the width of its line (both as parts of the half width of the quad)
    float3 colour : TEXCOORD2; // the colour of this drop (linear): the rain and the lamps on it, gone into the fog by its distance
    float3 world : TEXCOORD3;  // where the drop is (for the shelter)
};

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

VSOut VSMain(uint vertexId : SV_VertexID, uint instanceId : SV_InstanceID)
{
    VSOut o = (VSOut)0;
    o.position = float4(0.0, 0.0, 2.0, 1.0); // outside the view unless it is set below
    const uint corner = kCorner[vertexId];
    const float inst = float(instanceId);
    const float n0 = dropCounts.x;
    const float n1 = n0 + dropCounts.y;
    const float n2 = n1 + dropCounts.z;
    const float t = dropFall.w;
    float tier = 3.0;
    float local = inst - n2;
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
    else if (inst < n2)
    {
        tier = 2.0;
        local = inst - n1;
    }
    const float number = local + 4096.0 * tier; // one numbering for all the drops: no two boxes have the same pattern

    if (tier < 2.5)
    {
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

        float dry = 1.0;
        if (lanternMode > 0.5 && lantern.w > 0.0)
        {
            dry = RainDry(middle.x, middle.y, middle.z, lantern.x, lantern.y, lantern.z, lantern.w, 0.8);
        }
        const float fade = RainDistanceFade(viewDepth, dropMore.y);
        const float alpha = RainDropAlpha(strength * fade * keep, RainBoxFade(relX, relY, relZ, sizeXZ, sizeY, sizeXZ),
                                          RainStreakCoverage(box.w, ppm), RainNearFade(viewDepth), RainSeaFade(middle.y, dropView.w), dry);
        float3 hueSum = float3(0.0, 0.0, 0.0);
        float lightSum = 0.0;
        const int lamps = min(int(lampCount.x), MAX_LAMPS);
        [loop]
        for (int i = 0; i < lamps; ++i)
        {
            const float3 toLamp = lampPos[i].xyz - middle;
            const float light = RainLampLight(dot(toLamp, toLamp), lampPos[i].w, dropMore.x);
            hueSum += RainLampHue(lampTint[i].rgb) * light;
            lightSum += light;
        }
        o.shape = float4(side, atHead ? 1.0 : 0.0, 0.0, alpha);
        o.ring = float4(0.0, 0.0, 0.0, 0.0);
        // the rain turns toward the colour of the lamps near it (not added to: a lit drop is warm, not white), then into the fog
        const float3 lit = lerp(dropTint.rgb, RainLampMix(hueSum, lightSum), saturate(RainLampShare(lightSum) * dropTint.a));
        o.colour = RainFogMix(lit, fogColor, fade);
        o.world = middle;
        return o;
    }

    // a ring on the sea
    const float sizeSea = 2.0 * dropSea.x;
    const float relX = RainAxis(RainIndexHash(number, 0.0) * sizeSea, eye.x, sizeSea);
    const float relZ = RainAxis(RainIndexHash(number, 2.0) * sizeSea, eye.z, sizeSea);
    const float3 centre = float3(eye.x + relX, dropView.w + 0.02, eye.z + relZ);
    const float4 clipCentre = mul(float4(centre, 1.0), viewProjection);
    if (clipCentre.w < 0.5)
    {
        return o;
    }
    const float phase = frac(t * dropSea.z + RainIndexHash(number, 5.0));
    const float halfQuad = 1.25 * dropSea.y;
    const float cornerX = (corner & 1u) != 0u ? 1.0 : -1.0;
    const float cornerZ = (corner & 2u) != 0u ? 1.0 : -1.0;
    const float3 at = centre + float3(cornerX * halfQuad, 0.0, cornerZ * halfQuad);
    o.position = mul(float4(at, 1.0), viewProjection);
    const float lineWidth = RainRingWidth(clipCentre.w, 2.0 * dropView.z / dropView.y);
    const float fade = RainDistanceFade(clipCentre.w, dropMore.y);
    const float alpha = RainDropAlpha(dropLook.w * (1.0 - phase) * fade, RainBoxFade(relX, 0.0, relZ, sizeSea, 1.0, sizeSea), 1.0,
                                      RainNearFade(clipCentre.w), 1.0, 1.0);
    o.shape = float4(cornerX, cornerZ, 1.0, alpha);
    o.ring = float4(phase * dropSea.y / halfQuad, lineWidth / halfQuad, 0.0, 0.0);
    o.colour = RainFogMix(dropTint.rgb, fogColor, fade);
    o.world = centre;
    return o;
}

float4 PSMain(VSOut input) : SV_Target
{
    float strength = 0.0;
    if (input.shape.z < 0.5)
    {
        strength = input.shape.w * RainStreakShape(input.shape.x, input.shape.y);
    }
    else
    {
        const float d = length(input.shape.xy);
        strength = input.shape.w * RainRingProfile(d, input.ring.x, input.ring.y) * (1.0 - smoothstep(0.85, 1.0, d));
    }
    if (strength <= 0.003)
    {
        discard;
    }
    if (dropSea.w > 0.0)
    {
        strength *= RainShelter(MoonReach(input.world), dropSea.w); // under a roof, where the moon does not reach, there is no rain
    }
    return float4(input.colour * strength, strength);
}
