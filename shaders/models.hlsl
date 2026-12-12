// models.hlsl - the cube, the sphere, the cylinder, the torus and the floor: one directional light, a little sky light.
// Slots:   b0 Frame (the camera and the light, once per frame), b1 Object (once per draw call), b2 Lamps (the point lights of the
//          moment, once per moment); t0 and s0 the shadow map and its comparison sampler; t3, t4 and s1 the copy of the picture
//          and of its depth that the water reflects (reflect.hlsli), bound for the water only. b4 Material, t6 and s3 (wrapped): the
//          base colour of a model drawn with a material (VSTextured, PSTextured; render/ModelsMaterials.cpp). b5 Joints: the joint
//          palette of a skinned model (VSSkinned; render/ModelsSkinned.cpp).
// Light:   everything is worked out in LINEAR space (common.hlsli): the colours that arrive are linear, this shader returns linear colour
//          before the grade into a float picture (it may be far over 1), alpha the moment whose grade it takes (gradeMoment.x); the last pass
//          grades it onto the screen (shaders/post.hlsl). Do not apply a gamma curve or the grade here.
//          Since M2 the light colour, the light direction and the sky colours come from the theme of the layer being drawn (themes are never mixed).
// Faces:   the theme also brings fog (the colour of the background, thicker in B), the stone of the city (a tint) and its
//          weathering (uneven blocks, moss on what looks up). Only the city takes them (color.a = 1): the key objects of one
//          layer and everything that glows keep their own colours. Glowing things are seen through more of the fog.
// Batched: the fixed boxes of the map come baked into one vertex buffer per layer (render/StaticBatch.h): VSBatched takes
//          the world position, normal, colour and parameters from the vertex, VSMain from the constant buffer Object. Both
//          hand them to the same PSMain, so a baked box looks exactly like a box drawn alone.
// Water:   knobs.x from 2 on is water (src/scene/SceneData.h kMatWater ..), drawn after everything else with blending
//          (render/Models.cpp): its glow (knobs.w) is then its opacity. Still water and the sea move with waves (a sum of
//          travelling sines turns the normal of the surface), mirror the sky and the town by the Fresnel term, glitter with the sun
//          or the moon and draw the lamps out into streaks (WaterGlow, reflect.hlsli),
//          and are seen into where one looks down. Running water streaks along its flow and falls white. Foam breaks into
//          moving flecks. The wet band shows on its sides only. `time` (in Frame) drives it all.
// Materials: VSTextured takes a TexturedVertex (render/MeshData.h: a place in the texture, colourUv); PSTextured multiplies the colour
//          by the base colour texture (sRGB, so it arrives linear) and its factor, throws away a cutout pixel below the cutoff, turns
//          the normal of a back face round (a two-sided material: its back is lit as a front), then shades it as PSMain does.
//          PSCutoutShadow does the same cut in the shadow pass, so a cut-out leaf casts the shadow of the leaf, not of its square.
// Skinned: VSSkinned takes a SkinnedVertex (render/SkinModel.h), blends the matrices of its four joints from cbuffer Joints (b5) and
//          hands the moved vertex to VSTextured; the pixel shaders are those of the materials, in the picture and in the shadow pass.
// Lantern: the circle of the lantern set down in A (src/scene/Lantern.h) is a sphere in which B shows A. B is drawn without
//          its inside (lanternMode 1), then the town of A only inside it (lanternMode 2), with a warm rim at its edge.
// Light:   the sun of A and the moon of B light a surface with a shadow map (t0, render/ShadowMath.h: the same shaders, VSMain and
//          VSBatched, draw into it with the matrix of the light and no pixel shader), the lamps of the moment light it too (cbuffer
//          Lamps: up to MAX_LAMPS point lights chosen by render/Lights.h), and the sky and the glow of the surface are added; the
//          sum is bent by a soft shoulder (lighting.hlsli SoftShoulder) so that no lamp turns a wall into a white patch. A haze is
//          scattered toward the sun. The glow of each lit lamp in the air (kMatHalo) is added, as far as the first surface.
// Style:   the light is not photographic (lighting.hlsli, "the style of the light"; docs/DESIGN.md 6.3 and 6.10): the sun falls in hard steps, the
//          sun-less side is lit by the zenith of the sky as it is drawn (SkyLightOf), clouds drift their shadows over the town, an edge has a rim, a lamp has rings and a warm
//          edge, rays of light stand in the air (LightShafts: a march along the ray of sight through the shadow map), and the picture is
//          graded (contrast, colour, a soft dark corner); the stone is painted with soft blotches and is damp near the water; the far
//          haze leans to a colour and the far distance has more fog (StyleFarFog). In the rain of B (docs/DESIGN.md 6.11, rain.hlsli) the
//          stone is wet (darker, a sheen, the sky reflected) and the sky is overcast: styleMore.z and .w. All of it comes from the eight registers at the end of
//          cbuffer Frame (gradeParams2 and the seven after it), set by
//          render/LightingSettings.h (MakeStyle); with all of them 0 the light is the plain one (the debug view "plain").
// Art:     the hand-made town (docs/ARCHITECTURE.md, Hand-made art) comes in the batch with its place in the occlusion map (t5, s2: render/ModelsScene.cpp
//          SetArtMap; uv -1 for everything else). Occlusion is how much of the sky a point sees: it darkens the light of the sky and
//          of the lamps, and a part ([lighting] occlusion_sun) of the sun, so a reveal or the foot of a wall stays a little darker in the sun.
// Ground:  the terrain (knobs.x -1, scene/SceneData.h kMatGround) takes its colour from the map of the kinds of ground (t7, b6: GroundAlbedo,
//          docs/DESIGN.md 7.13), not from its vertices.
// KEEP IN SYNC: struct FrameConstants, struct ObjectConstants, struct LampConstants, struct MaterialConstants and struct GroundConstants in
//          src/render/ModelsInternal.h (field for field; 544, 160, 1040, 32 and 368 bytes), struct TexturedVertex in src/render/MeshData.h, MAX_LAMPS with kMaxLamps in src/render/Lights.h, struct BatchVertex in
//          src/render/StaticBatch.h (64 bytes) and the batched input layout in Models.cpp.
//          cbuffer Frame, cbuffer Lamps and the shadow map are declared in frame.hlsli, which the rain of B (rain_drops.hlsl) reads too.

#include "common.hlsli"
#include "lighting.hlsli"
#include "rain.hlsli"

#include "frame.hlsli"
#include "sky.hlsli"
#include "reflect.hlsli"

// The picture and its depth as they were before the water (render/ModelsWater.cpp, CopyForReflection): what the water reflects.
// For the halos t4 is the depth of the picture itself, with the water (render/ModelsScene.cpp DrawHalos).
Texture2D sceneColour : register(t3);
Texture2D<float> sceneDepth : register(t4);
SamplerState sceneSampler : register(s1);

// The occlusion map of the hand-made town (one channel used: 1 sees all the sky, 0 none of it), linear, mipmapped.
Texture2D artMap : register(t5);
SamplerState artSampler : register(s2);
// How much of the occlusion also darkens the sun is styleArt.x ([lighting] occlusion_sun): the sun is not hidden by a reveal, but a painted
// corner reads better a little dark (0: the sky only, physical; 1: all the light).

// ---- the ground (docs/DESIGN.md 7.13): the map of the kinds of ground (render/GroundMap.h, render/ModelsMeshes.cpp SetGround)

cbuffer Ground : register(b6)
{
    float4 groundColour[20]; // [moment * 10 + kind]: rgb the linear colour (the 8 kinds, then the grass high and the scrub); w unused
    float4 groundPlace;      // x0, z0 of the map, 1 / texel, texel (metres)
    float4 groundSize;       // nx, nz (texels), the width of the blend across an edge, the size of the lumps of the brush's noise (metres)
    float4 groundSlow;       // the height where the grass greys from, to, the size of a patch of scrub (metres), its share
};
Texture2D<uint2> groundMap : register(t7); // a texel: x its kind, y how far the brush may move an edge there (centimetres)

#define GROUND_KINDS 8
#define GROUND_GRASS 0
#define GROUND_GRASS_HIGH 8
#define GROUND_SCRUB 9

// The texel (i, j) of the map (row 0 the south row), clamped to the map.
uint2 GroundTexel(int2 ij)
{
    return groundMap.Load(int3(clamp(ij, int2(0, 0), int2(groundSize.xy) - 1), 0));
}

// The four texels round the point p (x, z), each with its bilinear weight: the brush there in metres (their weighted mean),
// and the two kinds that weigh most, with their weights. The kinds are weighed one by one instead of filtering the texture:
// the mean of kind 2 and kind 4 would be kind 3, which is not there.
void GroundAround(float2 p, out float brush, out uint first, out float firstWeight, out uint second, out float secondWeight)
{
    const float2 t = (p - groundPlace.xy) * groundPlace.z - 0.5; // in texels, 0 at the centre of the first
    const int2 i = (int2)floor(t);
    const float2 f = t - floor(t);
    const uint2 texel[4] = {GroundTexel(i), GroundTexel(i + int2(1, 0)), GroundTexel(i + int2(0, 1)), GroundTexel(i + int2(1, 1))};
    const float w[4] = {(1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y};
    float weight[GROUND_KINDS] = {0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0};
    brush = 0.0;
    [unroll] for (int k = 0; k < 4; ++k)
    {
        weight[texel[k].x] += w[k];
        brush += w[k] * 0.01 * (float)texel[k].y;
    }
    first = 0;
    firstWeight = -1.0;
    second = 0;
    secondWeight = -1.0;
    [unroll] for (uint n = 0; n < GROUND_KINDS; ++n)
    {
        if (weight[n] > firstWeight)
        {
            second = first;
            secondWeight = firstWeight;
            first = n;
            firstWeight = weight[n];
        }
        else if (weight[n] > secondWeight)
        {
            second = n;
            secondWeight = weight[n];
        }
    }
}

// The colour of a kind at a point in `moment` (0 A, 1 B). Only the grass changes, and slowly: warm low and greyer high (by
// the height), with patches of scrub of about 10 m; nothing changes from cell to cell.
float3 GroundKindColour(uint kind, float3 position, uint moment)
{
    const uint base = moment * 10;
    float3 colour = groundColour[base + kind].rgb;
    if (kind == GROUND_GRASS)
    {
        colour = lerp(colour, groundColour[base + GROUND_GRASS_HIGH].rgb, smoothstep(groundSlow.x, groundSlow.y, position.y));
        const float2 s = position.xz / groundSlow.z;
        const float patch = 0.65 * CloudNoise(s.x, s.y) + 0.35 * CloudNoise(s.x * 2.0 + 17.0, s.y * 2.0 + 31.0);
        colour = lerp(colour, groundColour[base + GROUND_SCRUB].rgb, smoothstep(0.3, 0.7, patch) * groundSlow.w);
    }
    return colour;
}

// The colour of the ground at a point (DESIGN 7.13, edges like a brush): the point is moved by smooth noise in world space,
// as far as the brush there, and the map is read where it lands; the edge is where the two heaviest kinds weigh the same,
// a crisp blend `groundSize.z` wide (or a pixel, `pixel` metres, when that is wider: no stair-step of pixels).
float3 GroundAlbedo(float3 position, float pixel)
{
    const uint moment = gradeMoment.x > 0.5 ? 1 : 0;
    float brush;
    uint first, second;
    float firstWeight, secondWeight;
    GroundAround(position.xz, brush, first, firstWeight, second, secondWeight);
    // two sizes of lumps, the second a third of the first and half as strong: -1 .. 1 on each axis
    const float2 n = position.xz / groundSize.w;
    const float2 wobble = float2(CloudNoise(n.x, n.y) + 0.5 * CloudNoise(n.x * 3.0 + 5.2, n.y * 3.0 + 1.3),
                                 CloudNoise(n.x + 41.7, n.y + 12.9) + 0.5 * CloudNoise(n.x * 3.0 + 23.1, n.y * 3.0 + 7.7)) /
                              1.5 * 2.0 - 1.0;
    float unused;
    GroundAround(position.xz + wobble * brush, unused, first, firstWeight, second, secondWeight);
    // across a straight edge the difference of the two weights grows by 2 over one texel, so half of it times the texel is
    // the distance to the edge in metres (0 on it)
    const float distance = 0.5 * (firstWeight - secondWeight) * groundPlace.w;
    const float t = saturate(0.5 + distance / max(groundSize.z, pixel));
    return lerp(GroundKindColour(second, position, moment), GroundKindColour(first, position, moment), t);
}

// The style of the light of this frame (lighting.hlsli StyleParams), from the registers of cbuffer Frame.
StyleParams Style()
{
    StyleParams s;
    s.toon = gradeParams2.x;
    s.rim = gradeParams2.y;
    s.saturation = gradeParams2.z;
    s.vignette = gradeParams2.w;
    s.contrast = styleMisc.z;
    s.cloud = styleLight.x;
    s.lampRings = styleLight.y;
    s.shaft = styleLight.z;
    s.shaftSteps = styleLight.w;
    s.wash = styleMisc.x;
    s.damp = styleMisc.y;
    s.farTint = styleFar.rgb;
    s.farAmount = styleFar.a;
    s.farFog = styleMore.x;
    s.toonSteps = styleToon.xyz;
    s.highlight = styleMore.y;
    s.toonEdge = 0.0; // PSMain sets it from the change of the cosine over a pixel
    return s;
}

// What the sun or the moon leaves of a surface: 1 lit, down to 1 - strength in a shadow. `ndl`: how squarely the light falls on it.
float ShadowAt(float3 worldPos, float3 n, float ndl)
{
    if (shadowParams.w <= 0.0)
    {
        return 1.0;
    }
    // the surface is moved along its normal (more where the light grazes it) before it is compared with the map: no acne
    const float3 p = worldPos + n * (shadowParams.z * (1.5 - ndl));
    const float4 lp = mul(float4(p, 1.0), lightViewProj);
    const float2 uv = lp.xy * float2(0.5, -0.5) + float2(0.5, 0.5);
    const float fade = ShadowEdgeFade(uv.x, uv.y);
    if (fade <= 0.0 || lp.z >= 1.0 || lp.z <= 0.0)
    {
        return 1.0;
    }
    const float z = lp.z - shadowParams.y;
    float sum = 0.0;
    [unroll]
    for (int j = -1; j <= 1; ++j)
    {
        [unroll]
        for (int i = -1; i <= 1; ++i)
        {
            sum += shadowMap.SampleCmpLevelZero(shadowSampler, uv + float2(i, j) * shadowParams.x, z);
        }
    }
    const float lightAmount = lerp(1.0, sum / 9.0, fade);
    return 1.0 - shadowParams.w * (1.0 - lightAmount);
}

struct LampSum
{
    float3 diffuse;
    float3 specular;
};

// How many lamps of the moment are lit in this frame: none in the debug view without lamps (gradeParams.z 2).
int LitLampCount()
{
    return (gradeParams.z > 1.5 && gradeParams.z < 2.5) ? 0 : (int)lampCount.x;
}

// Every lamp of the moment on a surface (lighting.hlsli LampShadeStyled, added up); `rings` 0 .. 1: how much of the painted rings
// and the warmth of a pool the light has (the town: [lighting] lamp_rings; a character: none). (Not called Lamps: that is the name of the buffer.)
// The pool of a lamp reaches lampCount.y of its range ([lighting] lamp_pool, 6.10 step 4): warmth at its foot, not wide soft pools that
// run into one another; its glass, its halo and its streaks keep the whole range.
LampSum LampsAt(float3 p, float3 n, float3 v, float shine, float power, float rings)
{
    LampSum sum;
    sum.diffuse = float3(0.0, 0.0, 0.0);
    sum.specular = float3(0.0, 0.0, 0.0);
    const int count = LitLampCount();
    [loop]
    for (int i = 0; i < count; ++i)
    {
        const LampLight one = LampShadeStyled(p, n, v, lampPos[i].xyz, lampPos[i].w * lampCount.y, lampTint[i].xyz, shine, power, rings);
        sum.diffuse += one.diffuse;
        sum.specular += one.specular;
    }
    return sum;
}

// The place of a point of the world on the screen, -1 .. 1 (for the dark corner of the grade).
float2 NdcOf(float3 worldPos)
{
    const float4 clip = mul(float4(worldPos, 1.0), viewProjection);
    return clip.xy / max(clip.w, 1.0e-4);
}

// No colour is graded here: every shader writes its light as it is (linear, it may be far over 1) into the float picture, with the
// moment whose grade it takes (gradeMoment.x) in alpha, and the last pass grades the whole picture (shaders/post.hlsl, DESIGN 6.10).

float LowMist(float y)
{
    return 1.0 - smoothstep(skyUpRay.w, skyUpRay.w + skyBand.z, y);
}

#define SHAFT_REACH 48.0 // UNITS: metres: how far along the ray of sight the light shafts are looked for (the shadow map is 60 m round)

// A number 0 .. 1 that differs from pixel to pixel (interleaved gradient noise): it moves the samples along a ray, so that the steps of
// the march do not show as bands.
float PixelNoise(float2 pixel)
{
    return frac(52.9829189 * frac(dot(pixel, float2(0.06711056, 0.00583715))));
}

// The light of the sun (or the moon) that the air scatters toward the eye along a ray of sight: the ray is walked in `steps` samples from
// the eye for `metres` (at most SHAFT_REACH), and each sample counts the light that the shadow map lets through at that point of the air.
// Only a ray that crosses the edge of a shadow shows a shaft (lighting.hlsli ShaftEdge): the rays through the gaps between the buildings;
// a ray that is all in the light is left to the fog. The air is thicker near the sea (LowMist). Points outside the shadow map count as lit. 0 when the style has no shafts, when there is no shadow map (the lantern's circle) or for
// the debug views that show the light in parts.
float3 LightShafts(float3 dir, float metres, float2 pixel)
{
    const float strength = styleLight.z;
    const bool partView = (gradeParams.z > 0.5 && gradeParams.z < 1.5) || gradeParams.z > 2.5; // the views 1, 3, 4, 5 show no shafts
    if (strength <= 0.0 || shadowParams.w <= 0.0 || partView)
    {
        return float3(0.0, 0.0, 0.0);
    }
    const int steps = clamp((int)(styleLight.w + 0.5), 1, 32);
    const float reach = min(metres, SHAFT_REACH);
    const float jitter = PixelNoise(pixel);
    float sum = 0.0;
    [loop]
    for (int i = 0; i < steps; ++i)
    {
        const float3 p = eye + dir * (reach * ((float)i + jitter) / (float)steps);
        const float4 lp = mul(float4(p, 1.0), lightViewProj);
        const float2 uv = lp.xy * float2(0.5, -0.5) + float2(0.5, 0.5);
        const float fade = ShadowEdgeFade(uv.x, uv.y);
        float passed = 1.0;
        if (fade > 0.0 && lp.z < 1.0 && lp.z > 0.0)
        {
            passed = shadowMap.SampleCmpLevelZero(shadowSampler, uv, lp.z - shadowParams.y);
        }
        const float air = (skyZenith.w > 0.5) ? lerp(0.35, 1.0, LowMist(p.y)) : 1.0;
        sum += lerp(1.0, passed, fade) * air;
    }
    const float amount = strength * ShaftPhase(dot(dir, toLight)) * ShaftEdge(sum / (float)steps) * (reach / SHAFT_REACH);
    return lightColor * amount;
}

// The bands of the sky by the sine of the height of a ray: the horizon colour (fogColor) at the horizon, the zenith colour from the height
// skyBand.x up ([lighting] sky_band_a, sky_band_b: low for a sky that is mostly its zenith, the dense navy of B), and below the horizon
// the haze a little darker.
float3 SkyGradient(float altitude)
{
    const float up = smoothstep(0.0, skyBand.x, altitude);
    const float down = smoothstep(0.02, 0.75, -altitude);
    return lerp(lerp(fogColor, skyZenith.rgb, up), fogColor * 0.62, down);
}

float3 AtmosphereColour(float3 ray)
{
    const float alignment = saturate(dot(ray, toLight));
    // Broad glow and a soft bright core; no noise or sky textures.
    // in the rain of B (6.11) the moon is behind cloud: a soft glow and no disc (styleMore.w is 0 in A and in the plain view)
    const float halo = pow(alignment, 20.0) * 0.23 * RainMoonGlow(styleMore.w) + pow(alignment, 220.0) * 0.37 * RainMoonCore(styleMore.w);
    // the horizon of the sky has the hue that the far land fades to (StyleSky, 6.10 S3c): no band of the colour of the model over the pale hills
    const float3 gradient = RainOvercast(StyleSky(SkyGradient(ray.y), ray.y, Style()), styleMore.w);
    return gradient + lightColor * (skyForward.w * halo * smoothstep(-0.02, 0.10, ray.y));
}

// The sky on the ray `ray` (linear colour, before the shafts and the grade): the gradient and the halo, the clouds and the banks, and in B the
// stars and the Milky Way. `pixel` is the size of a pixel on the sphere of rays (a star is a pixel or two at any resolution). Read by the sky
// and by the sea, which mirrors it (WaterPS).
float3 SkyContent(float3 ray, float pixel)
{
    float3 sky = AtmosphereColour(ray);
    // the clouds of the look (shaders/sky.hlsli), lit by the sun of A or the moon of B, their shade between the zenith and the haze: a thin
    // high layer, then the banks over the horizon, the far one pale in the haze and the near one taller over it
    const float3 shade = lerp(skyZenith.rgb, fogColor, 0.35) * 0.85;
    // how much of the sun or the moon the high clouds take (skyBand.y, [lighting] sky_cloud_light_a, _b): in B little, so that over the town
    // they stay dark streaks of the navy and the sky is not paler than the key frame (6.10); the banks low over the sea keep their silver
    const float3 sunlit = lightColor * (0.95 * skyBand.y) + fogColor * 0.15;
    const float cover = SkyCloudCover(ray, time) * 0.55;
    float hidden = cover;
    if (skyClouds > 0.0)
    {
        if (cover > 0.0)
        {
            const float glow = pow(saturate(dot(ray, toLight)), 6.0);
            sky = SkyCloudPaint(sky, ray, cover, SkyCloudLight(ray, toLight, time), sunlit, shade, fogColor, glow, skyClouds);
        }
        const float3 farBank = SkyBank(ray, toLight, 8.0, 0.13, 0.0);
        const float3 bankShade = lerp(skyZenith.rgb, fogColor, 0.5) * 0.6;
        const float3 bankLit = lightColor * 1.25 + fogColor * 0.25;
        sky = SkyBankPaint(sky, ray, farBank, bankLit, bankShade, fogColor, 0.3, skyClouds);
        const float3 nearBank = SkyBank(ray, toLight, 4.5, 0.24, 17.0);
        sky = SkyBankPaint(sky, ray, nearBank, bankLit, bankShade, fogColor, 0.05, skyClouds);
        hidden = max(cover, max(farBank.x, nearBank.x)) * skyClouds;
    }
    // the stars, the Milky Way and a falling star of the clear night of B (none in A: `stars` is 0), behind the clouds, gone under an
    // overcast sky
    if (stars > 0.0)
    {
        const float open = (1.0 - hidden) * (1.0 - styleMore.w) * stars;
        sky += (float3(0.82, 0.88, 1.0) * (SkyStars(ray, pixel, time) + SkyFallingStar(ray, pixel, time)) + SkyMilkyWay(ray, pixel, time)) * open;
    }
    return sky;
}

float4 PSSky(float4 position : SV_Position, float2 uv : TEXCOORD0) : SV_Target
{
    const float2 ndc = uv * float2(2.0, -2.0) + float2(-1.0, 1.0);
    const float3 ray = normalize(skyForward.xyz + ndc.x * skyRight.xyz + ndc.y * skyUpRay.xyz);
    float3 sky = SkyContent(ray, length(fwidth(ray)));
    // the shafts of light seen against the open sky (through the gaps of the town), to the reach of the march
    sky += LightShafts(ray, SHAFT_REACH, position.xy);
    return float4(max(sky, 0.0), gradeMoment.x);
}

float SceneFog(float3 worldPos, out float3 colour)
{
    const float3 offset = worldPos - eye;
    const float metres = length(offset);
    float density = fogDensity;
    colour = fogColor;
    if (skyZenith.w > 0.5)
    {
        // Three midpoint samples avoid making a tall object fully fogged just because its foot is low.
        const float low = (LowMist(lerp(eye.y, worldPos.y, 1.0 / 6.0)) + LowMist(lerp(eye.y, worldPos.y, 0.5)) +
                           LowMist(lerp(eye.y, worldPos.y, 5.0 / 6.0))) / 3.0;
        density += low * skyRight.w;
        // the mist is lit: it scatters a part of the sun or the moon toward the eye (skyBand.w), so the low harbour of B goes a
        // moonlit grey-blue and not the dark navy of its horizon (6.10 step 5)
        colour = lerp(SkyGradient(offset.y / max(metres, 1.0e-4)), fogColor, low * 0.45) + lightColor * (skyBand.w * low);
    }
    // the light of the sun scattered by the haze: the fog glows toward the sun
    colour += SunScatter(lightColor, dot(offset / max(metres, 1.0e-4), toLight), gradeParams.w);
    return 1.0 - exp(-metres * density);
}

cbuffer Object : register(b1)
{
    float4x4 world;
    float4x4 normalMatrix; // the inverse transpose of the 3x3 of `world`: it keeps a normal at a right angle to the surface of a stretched object
    float4 color;          // rgb: linear albedo; a: 1 = part of the city (tint and weathering), 0 = keeps its own colour
    float4 params;         // x: 1 = a checkered floor, y: strength of the shine, z: how sharp the shine is, w: glow
};

struct VSIn
{
    float3 position : POSITION;
    float3 normal : NORMAL;
};

struct VSBatchIn
{
    float3 position : POSITION; // world space
    float3 normal : NORMAL;     // world space
    float4 color : COLOR;
    float4 params : TEXCOORD0;
    float2 uv : TEXCOORD1; // in the occlusion map; -1: none
};

struct VSTexturedIn
{
    float3 position : POSITION;
    float3 normal : NORMAL;
    float2 uv : TEXCOORD0; // in the base colour texture
};

struct VSOut
{
    float4 position : SV_Position;
    float3 worldPosition : TEXCOORD0;
    float3 worldNormal : TEXCOORD1;
    float4 tone : TEXCOORD2;  // the colour (a: the city flag)
    float4 knobs : TEXCOORD3; // checker, shine strength, shininess, glow
    float2 uv : TEXCOORD4;    // in the occlusion map; -1: none
    float2 colourUv : TEXCOORD5; // in the base colour texture of a material (VSTextured); 0 elsewhere
};

VSOut VSMain(VSIn input)
{
    VSOut output;
    const float4 worldPosition = mul(float4(input.position, 1.0), world);
    output.position = mul(worldPosition, viewProjection);
    output.worldPosition = worldPosition.xyz;
    output.worldNormal = mul(input.normal, (float3x3)normalMatrix);
    output.tone = color;
    output.knobs = params;
    output.uv = float2(-1.0, -1.0);
    output.colourUv = float2(0.0, 0.0);
    return output;
}

// A model drawn with a material: VSMain with a place in the texture.
VSOut VSTextured(VSTexturedIn input)
{
    VSOut output;
    const float4 worldPosition = mul(float4(input.position, 1.0), world);
    output.position = mul(worldPosition, viewProjection);
    output.worldPosition = worldPosition.xyz;
    output.worldNormal = mul(input.normal, (float3x3)normalMatrix);
    output.tone = color;
    output.knobs = params;
    output.uv = float2(-1.0, -1.0);
    output.colourUv = input.uv;
    return output;
}

// ---- skinned models (render/SkinModel.h, render/ModelsSkinned.cpp)

// The joint palette: the skinning matrix of every joint of the model being drawn (render/SkinModel.h SkinMatrices),
// 256 at most (kMaxJoints). row_major float3x4: three registers a joint, each a row of the matrix written for column
// vectors (p' = M p); the fourth row of an affine matrix is always (0, 0, 0, 1), so it is not sent. 256 x 48 bytes =
// 12 KB, well inside the 64 KB of a constant buffer.
cbuffer Joints : register(b5)
{
    row_major float3x4 jointPalette[256];
};

struct VSSkinnedIn
{
    float3 position : POSITION;
    float3 normal : NORMAL;
    float2 uv : TEXCOORD0;
    uint4 joints : BLENDINDICES;  // R8G8B8A8_UINT: the four joints
    float4 weights : BLENDWEIGHT; // R8G8B8A8_UNORM: their weights, summing to 1
};

// A skinned vertex: the four skinning matrices blended by the weights move it from where it was modelled to where the
// pose has taken it, in the model's space; from there on it is a textured vertex (the world matrix, the material).
VSOut VSSkinned(VSSkinnedIn input)
{
    const float3x4 skin = jointPalette[input.joints.x] * input.weights.x + jointPalette[input.joints.y] * input.weights.y +
                          jointPalette[input.joints.z] * input.weights.z + jointPalette[input.joints.w] * input.weights.w;
    VSTexturedIn textured;
    textured.position = mul(skin, float4(input.position, 1.0));
    // the turn of the blend (its 3 x 3) turns the normal; a blend of two turns is a little shorter than 1, so it is
    // made unit again
    textured.normal = normalize(mul((float3x3)skin, input.normal));
    textured.uv = input.uv;
    return VSTextured(textured);
}

VSOut VSBatched(VSBatchIn input)
{
    VSOut output;
    output.position = mul(float4(input.position, 1.0), viewProjection);
    output.worldPosition = input.position;
    output.worldNormal = input.normal;
    output.tone = input.color;
    output.knobs = input.params;
    output.uv = input.uv;
    output.colourUv = float2(0.0, 0.0);
    return output;
}

// ---- water

float Hash1(float2 p)
{
    return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453);
}

// one travelling wave: its height (sin) and its slope along its direction (cos), added into h and slope
void Wave(float2 p, float2 dir, float frequency, float speed, float amplitude, inout float h, inout float2 slope)
{
    const float phase = dot(dir, p) * frequency + time * speed;
    h += amplitude * sin(phase);
    slope += dir * (amplitude * frequency * cos(phase));
}

// the surface of water at p (metres): four waves; `scale` stretches them (the sea: long swells), `strength` tilts them
void Waves(float2 p, float scale, float strength, out float h, out float2 slope)
{
    h = 0.0;
    slope = float2(0.0, 0.0);
    const float2 q = p / scale;
    Wave(q, float2(0.96, 0.28), 1.0, 1.1, 1.0, h, slope);
    Wave(q, float2(-0.37, 0.93), 1.9, 1.7, 0.5, h, slope);
    Wave(q, float2(0.66, -0.75), 3.3, 2.4, 0.25, h, slope);
    Wave(q, float2(-0.98, -0.2), 5.7, 3.1, 0.12, h, slope);
    h /= 1.87;
    slope *= strength / 1.87;
}

// One wave of the sea at p (metres), added into h (metres) and slope: `wavelength` metres long, running along `dir` at the pace of a
// wave of deep water of that length (omega = sqrt(g k)), tilting the surface by at most `tilt`. It fades out where it is shorter than
// eight pixels of the view (`footprint`: metres a pixel there), as a texture fades into its smaller mips: a wave of two or three pixels
// would only flicker.
void SeaWave(float2 p, float2 dir, float wavelength, float tilt, float footprint, inout float h, inout float2 slope)
{
    const float k = 6.2831853 / wavelength;
    const float phase = dot(dir, p) * k - time * sqrt(9.81 * k);
    const float seen = saturate((wavelength / max(footprint, 1.0e-4) - 4.0) / 4.0);
    h += seen * (tilt / k) * sin(phase);
    slope += dir * (seen * tilt * cos(phase));
}

// The surface of the sea at p (metres), `strength` 0 .. 2 (seaParams.x): a long swell from the open sea, two waves of 31 and 19 m,
// and a chop of four short waves across it, which breaks the mirror into streaks along the view. `swell` is how high on the swell p
// is (-1 trough .. 1 crest), for the white of its crests.
void SeaWaves(float2 p, float strength, float footprint, out float swell, out float2 slope)
{
    float h = 0.0;
    slope = float2(0.0, 0.0);
    SeaWave(p, float2(0.96, 0.28), 31.0, 0.05 * strength, footprint, h, slope);
    SeaWave(p, float2(0.83, 0.56), 19.0, 0.035 * strength, footprint, h, slope);
    swell = h / (0.05 * 31.0 / 6.2831853 + 0.035 * 19.0 / 6.2831853) / max(strength, 1.0e-3);
    const float chop = 0.35 + 0.65 * strength; // a calm sea keeps a little chop: the streaks of the lamps
    SeaWave(p, float2(-0.37, 0.93), 4.3, 0.035 * chop, footprint, h, slope);
    SeaWave(p, float2(0.66, -0.75), 2.7, 0.03 * chop, footprint, h, slope);
    SeaWave(p, float2(-0.98, -0.2), 1.6, 0.025 * chop, footprint, h, slope);
    SeaWave(p, float2(0.2, 0.98), 1.05, 0.02 * chop, footprint, h, slope);
}

// What of the picture the ray from the water at p in the direction r (unit) meets (reflect.hlsli): rgb the colour of the picture there
// (already finished: exposed, graded, as on the screen), a how much of it to take (0 where the ray meets nothing on the screen).
float4 MarchReflection(float3 p, float3 r)
{
    if (r.y <= 0.0)
    {
        return float4(0.0, 0.0, 0.0, 0.0); // a ray into the water: it meets nothing of the town
    }
    float width;
    float height;
    sceneDepth.GetDimensions(width, height);
    float3 before = p; // the last point in front of the picture
    float3 q = p;
    float stepLength = SSR_FIRST;
    for (int i = 0; i < SSR_STEPS; ++i)
    {
        q += r * stepLength;
        const float4 clip = mul(float4(q, 1.0), viewProjection);
        if (clip.w <= SSR_NEAR)
        {
            break; // behind the eye
        }
        const float2 uv = clip.xy / clip.w * float2(0.5, -0.5) + float2(0.5, 0.5);
        if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0 || clip.w >= SSR_FAR)
        {
            break; // off the screen or past the far plane: what it meets is not in the picture
        }
        const float front = SsrLinearDepth(sceneDepth.Load(int3(uv * float2(width, height), 0)));
        const float behind = clip.w - front;
        if (behind > 0.0 && behind < SsrThickness(stepLength))
        {
            // in: halve between the last point in front and this one to find where it went in
            float3 a = before;
            float3 b = q;
            for (int k = 0; k < SSR_REFINE; ++k)
            {
                const float3 m = (a + b) * 0.5;
                const float4 mc = mul(float4(m, 1.0), viewProjection);
                const float2 muv = mc.xy / mc.w * float2(0.5, -0.5) + float2(0.5, 0.5);
                const float mFront = SsrLinearDepth(sceneDepth.Load(int3(saturate(muv) * float2(width - 1.0, height - 1.0), 0)));
                if (mc.w > mFront)
                {
                    b = m;
                }
                else
                {
                    a = m;
                }
            }
            const float4 hc = mul(float4(b, 1.0), viewProjection);
            const float2 huv = hc.xy / hc.w * float2(0.5, -0.5) + float2(0.5, 0.5);
            const float3 seen = sceneColour.SampleLevel(sceneSampler, huv, 0.0).rgb;
            const float late = smoothstep(0.75, 1.0, (float)i / (float)SSR_STEPS); // the last steps fade: no hard end of the reach
            return float4(seen, SsrEdgeFade(huv.x, huv.y) * (1.0 - late));
        }
        before = q;
        stepLength *= SSR_GROW;
    }
    return float4(0.0, 0.0, 0.0, 0.0);
}

#define GLINT_BRIGHT 3.0  // a spark of the sun at glint 1: three times the sun's own light, so the bloom catches it (the flare)
#define STREAK_BRIGHT 4.0 // a lamp's streak at water_lamps 1: about as bright as the lamp's glass seen in the water
#define GLINT_CELL 0.15   // UNITS: metres: the smallest cell of the surface that flashes on its own
#define STREAK_BAND 0.3   // UNITS: metres: the least depth of a band of ripples that breaks a streak (StreakBreak)

// How much of a lamp's streak is left at `metres` from the eye (6.10 step 4): the image of a lamp in water or wet stone is broken by
// ripples into bands across the view, a little bright patch, then a dark gap; far away a band is a few pixels deep (`footprint`
// metres a pixel), so the streak is a column of dots, as in the key frame. `drift` moves the bands toward the eye (water), 0 for stone.
float StreakBreak(float metres, float footprint, float drift)
{
    const float band = max(STREAK_BAND, footprint * 3.0);
    const float t = metres / band + drift;
    const float k = floor(t);
    const float lit = step(0.4, Hash1(float2(k, 7.0)));            // about three bands in five are lit
    const float inside = smoothstep(0.0, 0.25, frac(t)) * smoothstep(1.0, 0.75, frac(t)); // a soft edge to each band
    return lit * inside;
}

// The images of the lit lamps along the reflected ray `r` from p (reflect.hlsli LampStreak), each `across` radians wide and `along`
// long, broken by StreakBreak: what water and wet stone add of the lamps. A lamp far beyond its own light is left out.
float3 LampStreaksAt(float3 p, float3 r, float across, float along, float footprint, float drift)
{
    float3 streaks = float3(0.0, 0.0, 0.0);
    const int count = LitLampCount();
    [loop]
    for (int i = 0; i < count; ++i)
    {
        const float3 toLamp = lampPos[i].xyz - p;
        const float metres = length(toLamp);
        const float reach = saturate(1.0 - metres / (lampPos[i].w * 4.0));
        if (reach > 0.0)
        {
            streaks += lampTint[i].xyz * (LampStreak(r, toLamp / metres, across, along) * reach);
        }
    }
    return streaks * StreakBreak(length(p - eye), footprint, drift);
}

// The glow of the light on water at p (reflect.hlsli, DESIGN 6.6 and 6.10): the glitter of the sun or the moon, sparks over a soft
// sheen along its path, and on lying water the streaks of the lit lamps. `nn` is the normal with its waves, `r` the reflected ray,
// `l` toward the sun or the moon, `footprint` metres a pixel here, `fresnel` how much the water mirrors at this angle.
float3 WaterGlow(float3 p, float3 nn, float3 v, float3 r, float3 l, float footprint, bool sea, float fresnel, bool lying)
{
    const float chop = sea ? 0.35 + 0.65 * seaParams.x : 0.35; // the ripples of a calm sea or a puddle stay
    // the glitter: a cell flashes as GlintSpark says, cells doubling in size where a pixel covers more than one (as a texture's
    // smaller mips), so far away a spark is still about a pixel and not a flicker of many cells in one pixel
    const float3 toLight = WaterLightDirection(l, waterGlow.z);
    const float path = GlintPath(nn, toLight, v, waterGlow.w * chop);
    float3 glow = float3(0.0, 0.0, 0.0);
    if (path > 1.0e-3)
    {
        const float cellSize = GLINT_CELL * exp2(ceil(log2(max(footprint * 1.5 / GLINT_CELL, 1.0))));
        const float2 cell = floor(p.xz / cellSize + float2(time * 0.25, time * 0.1)); // drifting with the chop
        const float twinkle = 0.55 + 0.45 * sin(time * 1.3 + Hash1(cell + float2(17.0, 5.0)) * 6.2831853);
        const float spark = GlintSpark(path, Hash1(cell), twinkle);
        // under cloud there is no glint of the moon on the water: the sky of B in the rain has no moon disc (RainGlint)
        glow += lightColor * ((GLINT_SHEEN * path + (1.0 - GLINT_SHEEN) * spark) * GLINT_BRIGHT * waterGlow.x * RainGlint(styleMore.w));
    }
    // the streaks of the lamps: each lit lamp near enough, its image drawn out along the waves; longer on a rougher sea
    if (lying && waterGlow.y > 0.0)
    {
        const float along = STREAK_ALONG * (0.4 + chop);
        const float3 streaks = LampStreaksAt(p, r, STREAK_ACROSS, along, footprint, time * 0.6);
        glow += streaks * (STREAK_BRIGHT * waterGlow.y * lerp(0.25, 1.0, fresnel));
    }
    return glow;
}

float4 WaterPS(VSOut input, float3 n, float3 l, float3 v, float viewPixel)
{
    const float kind = input.knobs.x;
    const float opacity = saturate(input.knobs.w);
    const float3 p = input.worldPosition;
    const float2 pixel = input.position.xy;
    const float3 albedo = input.tone.rgb;
    const float diffuse = saturate(dot(n, l));
    const float3 skyLight = lerp(skyDown, skyUp, n.y * 0.5 + 0.5) * ambient;
    const StyleParams waterStyle = Style();
    float3 colour;
    float alpha;
    float3 seen = float3(0.0, 0.0, 0.0); // what of the picture the water reflects (MarchReflection), and how much of it
    float seenAmount = 0.0;
    if (kind > 5.5)
    {
        // foam: moving flecks, thinner at their edges
        const float2 cell = floor(p.xz * 6.0 + float2(time * 0.7, time * 0.4));
        const float fleck = Hash1(cell);
        const float drift = 0.5 + 0.5 * sin(time * 3.0 + fleck * 6.2831);
        colour = albedo * (skyLight + lightColor * (0.4 + 0.6 * diffuse)) + albedo * 0.15;
        alpha = opacity * lerp(0.35, 1.0, fleck * drift);
    }
    else if (kind > 4.5)
    {
        // the wet band: on the walls only (its top and bottom are inside the water and the air); darker toward its foot
        if (abs(n.y) > 0.5)
        {
            discard;
        }
        colour = albedo * skyLight;
        alpha = opacity * 0.5;
    }
    else
    {
        const bool sea = kind > 3.5;
        const bool flow = kind > 2.5 && !sea;
        float3 nn = n;
        float crest = 0.0;
        float streak = 0.0;
        float shore = 0.0;
        if (n.y > 0.5)
        {
            float h;
            float2 slope;
            float2 q = p.xz;
            if (flow)
            {
                // running along the longer side of the box, toward -x or -z
                const float2 along = length(world[0].xyz) >= length(world[2].xyz) ? float2(1.0, 0.0) : float2(0.0, 1.0);
                q += along * time * 2.5;
                const float lane = floor(dot(p.xz, float2(along.y, along.x)) * 5.0);
                streak = smoothstep(0.75, 1.0, frac(dot(q, along) * 0.6 + Hash1(float2(lane, 3.0))));
            }
            if (sea)
            {
                SeaWaves(q, seaParams.x, viewPixel * length(p - eye), h, slope);
            }
            else
            {
                Waves(q, 1.0, flow ? 0.35 : 0.18, h, slope);
            }
            nn = normalize(float3(-slope.x, 1.0, -slope.y));
            // the white of the crests of the swell: rare (restrained foam, 6.6), none on a calm sea, damped far away under cloud
            // (RainSeaCrest: A has an overcast of 0)
            crest = sea ? smoothstep(0.8, 1.0, h) * saturate(seaParams.x - 0.4) * RainSeaCrest(length(p - eye), styleMore.w) : 0.0;
            // the foam of the shore (ShoreFoam): the depth of the water here from the copy of the depth under it, the distance along the
            // view turned into metres straight down; on a calm sea a thinner band
            if (sea)
            {
                const float behind = SsrLinearDepth(sceneDepth.Load(int3(pixel, 0)));
                const float down = (behind - SsrLinearDepth(input.position.z)) * v.y / max(dot(-v, skyForward.xyz), 0.1);
                const float wobble = CloudNoise(p.x * 1.3 + time * 0.15, p.z * 1.3);
                shore = ShoreFoam(down, wobble, time) * (0.4 + 0.6 * saturate(seaParams.x));
            }
        }
        else if (flow)
        {
            // falling: white streaks run down the face, each column at its own pace
            const float column = floor((p.x + p.z) * 6.0);
            const float pace = 0.8 + 0.6 * Hash1(float2(column, 7.0));
            streak = smoothstep(0.6, 1.0, frac(p.y * 0.9 + time * 2.6 * pace + Hash1(float2(column, 1.0))));
            nn = normalize(n + 0.25 * float3(sin(p.y * 7.0 + time * 9.0), 0.0, cos(p.y * 5.0 + time * 7.0)));
        }
        // the sky in the water (Fresnel: more of it the flatter one looks), the sun as a glint, the body of the water below
        const float facing = saturate(dot(nn, v));
        const float fresnel = 0.02 + 0.98 * pow(saturate(1.0 - facing), 5.0);
        const float3 r = reflect(-v, nn);
        // the sky in the water is the sky of the picture (StyleWaterSky): the sea meets the horizon in its colour
        // the sea is a mirror of the whole sky (SkyContent: the clouds, the banks, the stars); the ray is kept just over the horizon, as a
        // wave can turn it under it
        const float3 mirrored = normalize(float3(r.x, max(r.y, 0.004), r.z));
        float3 skyColour = sea ? SkyContent(mirrored, viewPixel)
                               : RainOvercast(StyleWaterSky(fogColor, skyUp, r.y, waterStyle), styleMore.w);
        // the town in the water, where the ray meets it on the screen (a lying surface only: a fall does not mirror)
        const float4 town = n.y > 0.5 ? MarchReflection(p, r) : float4(0.0, 0.0, 0.0, 0.0);
        skyColour *= 1.0 - town.a; // that part of the mirror holds the town instead of the sky (added below, after the fog)
        const float3 body = albedo * (skyLight + lightColor * (0.25 + 0.5 * diffuse)) * lerp(1.0, 0.55, facing);
        colour = lerp(body, skyColour, fresnel) + WaterGlow(p, nn, v, r, l, viewPixel * length(p - eye), sea, fresnel, n.y > 0.5);
        const float3 white = (skyLight + lightColor * 0.8) * 0.95;
        const float foam = saturate(crest * 0.7 + streak * 0.8 + shore);
        colour = lerp(colour, white, foam);
        seen = town.rgb;
        seenAmount = town.a * fresnel * (1.0 - foam);
        // seen into where one looks down (the bed shows through), less where one looks across; the sea and falls are dense
        const float clear = sea ? 0.2 : (flow ? 0.3 : 0.55);
        alpha = opacity * saturate(lerp(1.0 - clear, 1.0, fresnel) + crest * 0.5 + streak * 0.5 + shore);
    }
    float3 haze;
    const float fogOfModel = SceneFog(p, haze);
    const float waterMetres = length(p - eye);
    haze = RainOvercast(StyleHaze(haze, waterMetres, waterStyle), styleMore.w);
    const float fog = StyleFog(fogOfModel, waterMetres, waterStyle);
    const float3 shafts = LightShafts((p - eye) / max(length(p - eye), 1.0e-4), length(p - eye), pixel) * (1.0 - fog);
    // the reflected town is a piece of the same picture before the grade, so it is added as it is and graded once with the water
    return float4(lerp(colour, haze, fog) + shafts + seen * (seenAmount * (1.0 - fog)), alpha);
}

// The part of the light of the rim of the circle of the lantern: 1 at its edge, 0 a hand's breadth inside it. Discards
// what is on the wrong side of the circle in lanternMode 1 and 2.
float LanternClip(float3 p)
{
    if (lanternMode < 0.5)
    {
        return 0.0;
    }
    const float inside = lantern.w - length(p - lantern.xyz); // > 0 inside the circle
    if (lanternMode < 1.5)
    {
        clip(-inside); // B: nothing inside the circle
        return 0.0;
    }
    clip(inside); // A: nothing outside it
    return 1.0 - saturate(inside / 0.12);
}

// The glow of a lit lamp in the air (DESIGN 6.10): drawn on the back faces of a sphere round the lamp (so each pixel once, the eye
// outside or inside it), with the depth of the picture bound at t4 instead of as the depth buffer (render/ModelsScene.cpp DrawHalos).
// HaloScatter sums the light the air scatters along the ray up to the first surface, so a post, a wall or the traveller in front of
// the lamp is never covered; `core` (knobs.y) metres more let the lamp's own glass and frame not hide its heart. It fades to 0 at the
// sphere's rim, is added to the picture (the blend state adds) and lost in the fog like everything far away. knobs.w is its strength.
float4 HaloPS(VSOut input)
{
    const float3 centre = world[3].xyz;                // row vectors: the last row of the world matrix is the place
    const float radius = 0.5 * length(world[0].xyz);  // the sphere is 1 m across before its scale
    const float3 ray = normalize(input.worldPosition - eye);
    const float3 toLamp = centre - eye;
    const float along = dot(toLamp, ray);
    const float across2 = max(dot(toLamp, toLamp) - along * along, 0.0);
    // the depth buffer holds depth along the camera's forward axis: divided by the cosine of the ray to it, a distance along the ray
    const float depth = SsrLinearDepth(sceneDepth.Load(int3(input.position.xy, 0)));
    const float end = depth / max(dot(ray, skyForward.xyz), 1.0e-3) + input.knobs.y;
    const float edge = saturate(1.0 - across2 / (radius * radius));
    float3 haze;
    const float fog = SceneFog(centre, haze);
    // wet air holds light: the glow is stronger in the rain (styleMore.z is the wet look of B, 0 in A and in the plain view)
    const float strength = input.knobs.w * RainHaloBoost(styleMore.z) * (1.0 - fog);
    return float4(input.tone.rgb * (strength * HaloScatter(along, across2, end, input.knobs.y) * edge * edge), 1.0);
}

// The air between the eye and a lit point, then the grade: fog (what is far melts into the background; a thing that
// glows, `glow` 0 .. 1, is seen through more of it, as a lamp in the mist), overcast like the sky in rain (6.11), the
// light shafts of the air in front of the fog. The grade comes in the last pass (shaders/post.hlsl). `pixel`: SV_Position.xy (the
// noise of the shafts).
float3 ThroughAir(float3 shaded, float3 worldPos, float glow, float2 pixel, StyleParams style)
{
    float3 haze;
    const float fogOfModel = SceneFog(worldPos, haze);
    const float3 offset = worldPos - eye;
    const float metres = length(offset);
    haze = RainOvercast(StyleHaze(haze, metres, style), styleMore.w);
    const float fog = StyleFog(fogOfModel, metres, style) * (1.0 - 0.75 * saturate(glow));
    const float3 shafts = LightShafts(offset / max(metres, 1.0e-4), metres, pixel) * (1.0 - fog);
    return lerp(shaded, haze, fog) + shafts;
}

// The warm edge of the circle of the lantern, the past seen through it.
float4 LanternEdgeColour()
{
    return float4(lanternEdge.rgb * (1.2 + 0.3 * sin(time * 3.0)), gradeMoment.x);
}

float4 PSMain(VSOut input) : SV_Target
{
    // first, before any return: how fast the cosine to the sun changes from one pixel to the next (the soft edge of a step of the sun, 6.10)
    const float ndlWidth = fwidth(saturate(dot(normalize(input.worldNormal), normalize(toLight))));
    // ... and the size of a pixel on the sphere of rays of the view: a flat mirror keeps it, so the stars in the sea are as fine as in the sky
    const float viewPixel = length(fwidth(normalize(input.worldPosition - eye)));
    // ... and the size of a pixel on the ground, in metres (the least width of an edge between kinds of ground)
    const float groundPixel = length(fwidth(input.worldPosition.xz));
    const float rim = LanternClip(input.worldPosition);
    if (rim > 0.0)
    {
        return LanternEdgeColour();
    }
    const float3 n = normalize(input.worldNormal);
    const float3 l = normalize(toLight);
    const float3 v = normalize(eye - input.worldPosition);
    const float3 h = normalize(l + v);

    if (input.knobs.x > 6.5)
    {
        return HaloPS(input);
    }
    if (input.knobs.x > 1.5)
    {
        return WaterPS(input, n, l, v, viewPixel);
    }

    float3 albedo = input.tone.rgb;
    if (input.knobs.x < -0.5) // the ground (scene/SceneData.h kMatGround): its colour from the map of its kinds
    {
        albedo = GroundAlbedo(input.worldPosition, groundPixel);
    }
    if (input.knobs.x > 0.5)
    {
        // a floor of one-metre tiles: every second tile is darker, and a thin lighter line runs along the edge of the tiles
        const float2 p = input.worldPosition.xz;
        const float tile = fmod(abs(floor(p.x) + floor(p.y)), 2.0);
        albedo *= lerp(0.55, 1.0, tile);
        const float2 edge = min(frac(p), 1.0 - frac(p));
        const float2 width = max(fwidth(p), float2(1.0e-4, 1.0e-4));
        // (not called "line": that is a reserved word of HLSL and fxc refuses it)
        const float gridLine = 1.0 - saturate(min(edge.x / (width.x * 1.5), edge.y / (width.y * 1.5)));
        albedo = lerp(albedo, albedo * 2.2, gridLine * 0.35);
    }

    // the city: the stone of this layer, in blocks of about 0.7 m that are a little uneven, with moss on what looks up
    if (input.tone.a > 0.5)
    {
        const float3 cell = floor(input.worldPosition * 1.4 + n * 0.01);
        const float grain = frac(sin(dot(cell, float3(12.9898, 78.233, 37.719))) * 43758.5453);
        albedo *= tint * lerp(1.0, lerp(0.62, 1.0, grain), weathering);
        const float up = saturate(n.y * 2.0 - 1.0);
        albedo = lerp(albedo, float3(0.035, 0.07, 0.03), up * weathering * 0.55 * grain);
    }
    // the style: the stone painted by hand and damp near the water (the city only: what keeps its own colour is left as it is)
    StyleParams style = Style();
    // the edge of a step of the sun is toon_edge pixels wide; a flat face has no change of the cosine, so its step is hard
    style.toonEdge = ndlWidth * (styleMisc.w > 0.0 ? styleMisc.w : 1.5);
    if (input.tone.a > 0.5)
    {
        const float nearWater = (skyZenith.w > 0.5) ? LowMist(input.worldPosition.y) : 0.0;
        albedo = PaintAlbedo(albedo, input.worldPosition, n, nearWater, style);
    }

    // a sky above and a ground below: a surface that looks up gets more light than one that looks down, and a face turned away from the light is dark but not black
    const float occlusion = input.uv.x >= 0.0 ? artMap.Sample(artSampler, input.uv).r : 1.0;
    float3 skyLight = lerp(skyDown, skyUp, n.y * 0.5 + 0.5) * ambient * occlusion;
    const float diffuse = saturate(dot(n, l));
    // wet stone in the rain of B (6.11): darker, with a sheen, and it reflects the sky; not where the thing glows (styleMore.z is 0 in A)
    const float wetness = RainWetness(n.y, styleMore.z) * (1.0 - saturate(input.knobs.w));
    albedo = RainDarken(albedo, wetness);
    const float shine = pow(saturate(dot(n, h)), max(RainSheenPower(input.knobs.z, wetness), 1.0)) *
                        RainSheenStrength(input.knobs.y, wetness) * step(0.0001, diffuse);
    // the shadow of the sun or the moon and of the clouds, and the lamps of the moment (the debug views of gradeParams.z leave one of them out)
    const int view = (int)(gradeParams.z + 0.5);
    float sun = 1.0;
    if (view != 1)
    {
        sun = ShadowAt(input.worldPosition, n, diffuse) * CloudShade(input.worldPosition, l, time, style.cloud);
    }
    sun *= lerp(1.0, occlusion, styleArt.x);
    // the contact shadow under the traveller's feet (6.7): the sun, the sky and the lamps are taken by one amount, so
    // what is left is the sky's colour; contact.w (the radius) is 0 in first person and the light stays as it was
    const float3 lightFlat = float3(-l.x, 0.0, -l.z);
    const float3 away = dot(lightFlat, lightFlat) > 0.0025 ? normalize(lightFlat) : float3(0.0, 0.0, 0.0);
    const float open = 1.0 - ContactShade(input.worldPosition - contact.xyz, n.y, away, contact.w, contactShape.x,
                                          contactShape.y, contactShape.z, contactShape.w);
    sun *= open;
    if (view == 3)
    {
        return float4(sun, sun, sun, gradeMoment.x);
    }
    LampSum lamps = LampsAt(input.worldPosition, n, v, input.knobs.y, input.knobs.z, styleLight.y);
    lamps.diffuse *= occlusion * open;
    skyLight *= open;
    // glow: light of its own (a lamp, a hint, an orb), the same in both layers and on every side. The city has less rim than what keeps its own colour.
    const float rimScale = input.tone.a > 0.5 ? styleToon.w : 1.0;
    float3 shaded = StyleShade(albedo, n, l, v, skyLight, lightColor, sun, shine, input.knobs.w, lamps.diffuse, lamps.specular, rimScale, style);
    shaded += RainReflect(skyZenith.rgb * (open * occlusion), wetness); // the sky as drawn, where the face sees it
    // the lamps seen in wet stone that lies flat (6.10 step 4): short, sharp, broken images instead of a soft pool (seaParams.y,
    // [lighting] wet_lamps; 0 in A and in the plain view)
    const float lyingWet = wetness * smoothstep(0.7, 0.95, n.y) * seaParams.y;
    if (lyingWet > 0.0 && view != 2)
    {
        const float3 r = reflect(-v, n);
        const float footprint = length(fwidth(input.worldPosition));
        shaded += LampStreaksAt(input.worldPosition, r, STONE_STREAK_ACROSS, STONE_STREAK_ALONG, footprint, 0.0) *
                  (STREAK_BRIGHT * lyingWet * occlusion);
    }
    if (view == 4)
    {
        shaded = albedo * lamps.diffuse + lamps.specular;
    }
    return float4(ThroughAir(shaded, input.worldPosition, input.knobs.w, input.position.xy, style), gradeMoment.x);
}

// ---- materials (render/Material.h, render/ModelsMaterials.cpp)

cbuffer Material : register(b4)
{
    float4 baseColourFactor; // linear rgb and alpha, times the texture
    float4 materialAlpha;    // x: the cutoff (0: opaque, nothing is cut); yzw: unused
    float4 faceSphere;       // xyz: the centre of the face's sphere in the world (render/SkinModel.h FaceCentre); w: 1 = the face
};

Texture2D baseColour : register(t6); // sRGB: a sample arrives in linear light
SamplerState colourSampler : register(s3); // wrapped, anisotropic

// The base colour of a pixel of a material; a cutout pixel below the cutoff is thrown away here (clip: nothing of it is written,
// not even its depth).
float4 BaseColour(float2 uv)
{
    const float4 base = baseColour.Sample(colourSampler, uv) * baseColourFactor;
    if (materialAlpha.x > 0.0)
    {
        clip(base.a - materialAlpha.x);
    }
    return base;
}

float4 PSTextured(VSOut input, bool front : SV_IsFrontFace) : SV_Target
{
    const float4 base = BaseColour(input.colourUv);
    // a back face is drawn only when culling is off (a two-sided material): its normal points away from the eye, so it is
    // turned round, and the back of a leaf is lit like its front
    if (!front)
    {
        input.worldNormal = -input.worldNormal;
    }
    input.tone.rgb *= base.rgb;
    return PSMain(input);
}

// A character (Material Shading::Character and Face, render/ModelsSkinned.cpp): the light of the town on the colour of
// its texture: the sky light, the sun in the steps of [lighting] (ToonRampEdge) and its shadow, the lamps, the fog and
// the grade, so that a figure stands in the same painted light as the island. Left out, as what belongs to stone: the
// wet look of the rain, the shine, the painted blotches and the rim of the town; in its place a rim of its own
// (CharacterRim, [lighting] character_rim). The face is lit with the normals of a sphere round it (faceSphere): a
// modelled face has creases (the nose, the brows, the sockets) whose own normals throw the steps of the sun into
// blotches; on a sphere the shadow is one clean shape that moves with the light and with the head.
float4 PSCharacter(VSOut input, bool front : SV_IsFrontFace) : SV_Target
{
    // the normal: from the sphere for the face; else its own, turned round on a back face (a two-sided material)
    float3 n = normalize(front ? input.worldNormal : -input.worldNormal);
    if (faceSphere.w > 0.5)
    {
        n = normalize(input.worldPosition - faceSphere.xyz);
    }
    const float3 l = normalize(toLight);
    const float3 v = normalize(eye - input.worldPosition);
    const float ndl = dot(n, l);
    const float ndv = saturate(dot(n, v));
    // first, before anything is clipped: how fast the two cosines change from one pixel to the next (the soft edges of the
    // steps of the sun and of the rim, as in PSMain)
    const float ndlWidth = fwidth(saturate(ndl));
    const float ndvWidth = fwidth(ndv);
    const float4 base = BaseColour(input.colourUv);
    if (LanternClip(input.worldPosition) > 0.0)
    {
        return LanternEdgeColour();
    }
    StyleParams style = Style();
    // the edge of a step of the sun: as in the town, but never narrower than character_terminator (a cosine), so that
    // the terminator on a body is a soft band of a painted shade instead of a cut
    style.toonEdge = max(ndlWidth * (styleMisc.w > 0.0 ? styleMisc.w : 1.5), styleCharacter.z);
    const float3 albedo = CharacterAlbedo(base.rgb, styleCharacter.x);
    const float3 skyLight = lerp(skyDown, skyUp, n.y * 0.5 + 0.5) * ambient;
    const int view = (int)(gradeParams.z + 0.5);
    float sun = 1.0;
    if (view != 1)
    {
        sun = ShadowAt(input.worldPosition, n, saturate(ndl)) * CloudShade(input.worldPosition, l, time, style.cloud);
    }
    if (view == 3)
    {
        return float4(sun, sun, sun, gradeMoment.x);
    }
    // the lamps in their smooth fall-off, without the painted rings of a pool (rings 0): a lamp near the body, the
    // carried lantern above all, would lay the edges of its rings across the clothes as hard bands
    const LampSum lamps = LampsAt(input.worldPosition, n, v, 0.0, 1.0, 0.0);
    // the town's light with no shine, no glow and none of the town's rim (rimScale 0) ...
    float3 shaded = StyleShade(albedo, n, l, v, skyLight, lightColor, sun, 0.0, 0.0, lamps.diffuse, lamps.specular, 0.0, style);
    // ... the sky's own colour in the shade, whatever the colour of the garment (the same lit amount as StyleShade) ...
    const float litAmount = ToonRampEdge(saturate(ndl), style.toon, style.toonEdge, style.toonSteps) * sun;
    shaded += CharacterSkyFill(skyLight, litAmount, styleCharacter.y);
    // ... and the character's rim, in the colour of the sun and not where its shadow falls
    shaded += lightColor * (CharacterRim(ndv, ndl, styleArt.z, ndvWidth * 1.5) * styleArt.y * sun);
    if (view == 4)
    {
        shaded = albedo * lamps.diffuse + lamps.specular;
    }
    return float4(ThroughAir(shaded, input.worldPosition, 0.0, input.position.xy, style), gradeMoment.x);
}

// The shadow pass of a cutout material: no colour, only the cut, so the map holds the shape of the leaf.
void PSCutoutShadow(VSOut input)
{
    BaseColour(input.colourUv);
}
