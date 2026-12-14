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
//          or the moon and draw the lamps out into streaks (water.hlsli WaterGlow, reflect.hlsli),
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
// Rock:    the beds of the cliffs (knobs.x -2, kMatRock) keep their colour and are drawn as rock (ground.hlsli RockAlbedo).
// Ground:  the terrain (knobs.x -1, scene/SceneData.h kMatGround) takes its colour from the map of the kinds of ground (t7, b6: ground.hlsli GroundAlbedo,
//          docs/DESIGN.md 7.13), not from its vertices.
// Files:   this file holds the copy of the picture (t3, t4), the occlusion map (t5), cbuffer Object, the vertex structs, the joints,
//          the materials and the entry points (VSMain, VSTextured, VSSkinned, VSBatched, PSSky, PSMain, PSTextured, PSCharacter,
//          PSCutoutShadow); the parts by job are included after cbuffer Object: ground.hlsli (the kinds of ground), scenelight.hlsli
//          (the style, the shadow, the lamps), atmosphere.hlsli (the mist, the shafts, the sky on a ray, the fog, the halos) and
//          water.hlsli (the waves, the reflections, the glints).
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

// The distance from the eye, along the view, of what the depth at t4 shows at `pixel` (a place on the screen in pixels; Load drops the
// fraction, and a pixel off the texture reads 0). The one read of that depth: the walk of the reflection and the shore (water.hlsli)
// and the end of a halo (atmosphere.hlsli HaloPS).
float SceneDepthAt(float2 pixel)
{
    return SsrLinearDepth(sceneDepth.Load(int3(pixel, 0)));
}

// The occlusion map of the hand-made town (one channel used: 1 sees all the sky, 0 none of it), linear, mipmapped.
Texture2D artMap : register(t5);
SamplerState artSampler : register(s2);
// How much of the occlusion also darkens the sun is styleArt.x ([lighting] occlusion_sun): the sun is not hidden by a reveal, but a painted
// corner reads better a little dark (0: the sky only, physical; 1: all the light).

cbuffer Object : register(b1)
{
    float4x4 world;
    float4x4 normalMatrix; // the inverse transpose of the 3x3 of `world`: it keeps a normal at a right angle to the surface of a stretched object
    float4 color;          // rgb: linear albedo; a: 1 = part of the city (tint and weathering), 0 = keeps its own colour
    float4 params;         // x: the material code (scene/SceneData.h), y: strength of the shine, z: how sharp the shine is, w: glow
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
    float4 knobs : TEXCOORD3; // material code, shine strength, shininess, glow
    float2 uv : TEXCOORD4;    // in the occlusion map; -1: none
    float2 colourUv : TEXCOORD5; // in the base colour texture of a material (VSTextured); 0 elsewhere
};

// The parts of the shader by job (each says what it needs first):
#include "ground.hlsli"     // the colour of the terrain from the map of the kinds of ground (GroundAlbedo)
#include "scenelight.hlsli" // the style of the frame, the shadow of the sun or the moon, the lamps (Style, ShadowAt, LampsAt)
#include "atmosphere.hlsli" // the mist, the shafts, the sky on a ray, the fog, the halos (SkyContent, SceneFog, HaloPS, ThroughAir)
#include "water.hlsli"      // the waves, the reflections, the glints and the streaks (WaterPS, LampStreaksAt)

// No colour is graded here: every shader writes its light as it is (linear, it may be far over 1) into the float picture, with the
// moment whose grade it takes (gradeMoment.x) in alpha, and the last pass grades the whole picture (shaders/post.hlsl, DESIGN 6.10).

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

float4 PSSky(float4 position : SV_Position, float2 uv : TEXCOORD0) : SV_Target
{
    const float2 ndc = uv * float2(2.0, -2.0) + float2(-1.0, 1.0);
    const float3 ray = normalize(skyForward.xyz + ndc.x * skyRight.xyz + ndc.y * skyUpRay.xyz);
    float3 sky = SkyContent(ray, length(fwidth(ray)));
    // the shafts of light seen against the open sky (through the gaps of the town), to the reach of the march
    sky += LightShafts(ray, SHAFT_REACH, position.xy);
    return float4(max(sky, 0.0), gradeMoment.x);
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
    if (input.knobs.x < -1.5) // the rock (kMatRock): its own colour, drawn as rock
    {
        albedo = RockAlbedo(albedo * GroundDrift(input.worldPosition), input.worldPosition, n);
    }
    else if (input.knobs.x < -0.5) // the ground (scene/SceneData.h kMatGround): its colour from the map of its kinds
    {
        albedo = GroundAlbedo(input.worldPosition, groundPixel);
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
        const float nearWater = LowMist(input.worldPosition.y);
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
