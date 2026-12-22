// models.hlsl - the cube, the sphere, the cylinder, the torus and the floor: one directional light, a little sky light.
// Slots:   b0 Frame (the camera and the light, once per frame), b1 Object (once per draw call), b2 Lamps (the point lights of the
//          moment, once per moment); t0 and s0 the shadow map and its comparison sampler; t3, t4 and s1 the copy of the picture
//          and of its depth that the water reflects (reflect.hlsli), bound for the water only. b4 Material, t6 and s3 (wrapped): the
//          base colour of a model drawn with a material (VSTextured, PSTextured; render/ModelsMaterials.cpp). b5 Joints, b7 Toon
//          and t8 .. t13: the skinned characters (character_pass.hlsli; render/ModelsSkinned.cpp). t16, t17 and s4: the noise of the
//          cumulus (sky.hlsli), bound with the scene's pipeline.
// Light:   everything is worked out in LINEAR space (common.hlsli): the colours that arrive are linear, this shader returns linear colour
//          before the grade into a float picture (it may be far over 1), alpha the moment whose grade it takes (gradeMoment.x); the last pass
//          grades it onto the screen (shaders/post.hlsl). Do not apply a gamma curve or the grade here.
//          Since M2 the light colour, the light direction and the sky colours come from the theme of the layer being drawn (themes are never mixed).
// Faces:   the theme also brings fog (the colour of the background), the stone of the city (a tint) and its
//          weathering (uneven blocks, moss on what looks up). Only the city takes them (color.a = 1): the key objects of one
//          layer and everything that glows keep their own colours. Glowing things are seen through more of the fog.
// Batched: the fixed town comes baked into one vertex buffer for both moments (render/StaticBatch.h): VSBatched takes
//          the world position, normal, colour and parameters from the vertex (the colour and the glow of the moment it
//          draws, gradeMoment.x), VSMain from the constant buffer Object. Both hand them to the same PSMain, so a baked
//          box looks exactly like a box drawn alone.
// Water:   knobs.x from 2 on is water (src/scene/SceneData.h kMatWater ..), drawn after everything else with blending
//          (render/Models.cpp): its glow (knobs.w) is then its opacity. Still water moves with waves (a sum of travelling
//          sines turns the normal of the surface); the sea's grid is moved by Gerstner waves (VSMain, seawaves.hlsli). Both mirror the
//          sky and the town by the Fresnel term and the sun, the moon and the lamps in one microfacet lobe (water.hlsli WaterLights,
//          reflect.hlsli); the sea is drawn whole, its bed composed from the copy of the picture, other water is seen into where one
//          looks down. Running water streaks along its flow and falls white. Foam breaks into
//          moving flecks. The wet band shows on its sides only. `time` (in Frame) drives it all.
// Materials: VSTextured takes a TexturedVertex (render/MeshData.h: a place in the texture, colourUv); PSTextured multiplies the colour
//          by the base colour texture (sRGB, so it arrives linear) and its factor, throws away a cutout pixel below the cutoff (or
//          gives the share of the pixel it covers, for alpha-to-coverage: CoverageOf), turns the normal of a back face round (a
//          two-sided material: its back is lit as a front), then shades it as PSMain does.
//          PSCutoutShadow does the same cut in the shadow pass, so a cut-out leaf casts the shadow of the leaf, not of its square.
// Plants:  plants.hlsli: VSPlant moves a copy of a prototype by its row of the instance stream (render/Plants.h); PSPlant, PSLeaf and
//          PSLeafShadow draw its solid part, its leaf cards (t21) and their shadow.
// Skinned: character_pass.hlsli: VSSkinned takes a SkinnedVertex (render/SkinModel.h), blends the matrices of its four joints and
//          hands the moved vertex to VSTextured; an MToon material is lit by PSCharacter (docs/DESIGN.md 6.7, character.hlsli), a
//          plain one by PSTextured, and the game draws an outline round a figure (VSOutline, PSOutline).
// Light:   the sun of A and the moon of B light a surface with a shadow map (t0, render/ShadowMath.h: the same shaders, VSMain and
//          VSBatched, draw into it with the matrix of the light and no pixel shader), the lamps of the moment light it too (cbuffer
//          Lamps: up to MAX_LAMPS point lights chosen by render/Lights.h), and the sky and the glow of the surface are added; the
//          sum is bent by a soft shoulder (lighting.hlsli SoftShoulder) so that no lamp turns a wall into a white patch. A haze is
//          scattered toward the sun. The glow of each lit lamp in the air (kMatHalo) is added, as far as the first surface.
// Style:   the light is not photographic (lighting.hlsli, "the style of the light"; docs/DESIGN.md 6.3 and 6.10): the sun falls in hard steps, the
//          sun-less side is lit by the zenith of the sky as it is drawn (SkyLightOf), clouds drift their shadows over the town, an edge has a rim,
//          rays of light stand in the air (LightShafts: a march along the ray of sight through the shadow map), and the picture is
//          graded (contrast, colour, a soft dark corner); the stone is painted with soft blotches and is damp near the water; the far
//          haze leans to a colour and the far distance has more fog (StyleFarFog). In the rain of B (docs/DESIGN.md 6.11, rain.hlsli) the
//          stone is wet (darker, a sheen, the sky reflected) and the sky is overcast: styleMore.z and .w. All of it comes from the eight registers at the end of
//          cbuffer Frame (gradeParams2 and the seven after it), set by
//          render/LightingSettings.h (MakeStyle); with all of them 0 the light is the plain one (the debug view "plain").
// Art:     the hand-made town (docs/ARCHITECTURE.md, Hand-made art) comes in the batch with its place in the occlusion map (t5, s2: render/ModelsScene.cpp
//          SetArtMap; uv -1 for everything else). Occlusion is how much of the sky a point sees: it darkens the light of the sky and
//          of the lamps, and a part ([lighting] occlusion_sun) of the sun, so a reveal or the foot of a wall stays a little darker in the sun.
// Glass:   the glass of a window (knobs.x 1, src/scene/SceneData.h kMatGlass; docs/DESIGN.md 6.11, 6.12) is lit warm when its draw
//          (knobs.y, a hash of the window's place) is under the share of the set of light (cbuffer Frame windows); otherwise it
//          mirrors the sky on the mirrored ray (lighting.hlsli GlassMirror). A glass that glows of its own (the church at the
//          storm night) keeps its glow.
// Ground:  the terrain (knobs.x -1, scene/SceneData.h kMatGround) takes its colour from the map of the kinds of ground (t7, b6: ground.hlsli GroundAlbedo,
//          docs/DESIGN.md 7.13), not from its vertices.
// Files:   this file holds the copy of the picture (t3, t4), the occlusion map (t5), the cloud noise (t16, t17, s4), cbuffer Object, the vertex structs,
//          the materials and the entry points (VSMain, VSTextured, VSBatched, PSSky, PSMain, PSTextured, PSCutoutShadow;
//          character_pass.hlsli, included after the materials, holds those of the characters); the parts by job are
//          included after cbuffer Object: ground.hlsli (the kinds of ground), scenelight.hlsli
//          (the style, the shadow, the lamps), atmosphere.hlsli (the mist, the shafts, the sky on a ray, the fog, the halos) and
//          water.hlsli (the waves, the reflections, the glints).
// KEEP IN SYNC: struct FrameConstants, struct ObjectConstants, struct LampConstants, struct MaterialConstants and struct GroundConstants in
//          src/render/ModelsInternal.h (field for field; 672, 160, 1040, 32 and 368 bytes), struct TexturedVertex in src/render/MeshData.h, MAX_LAMPS with kMaxLamps in src/render/Lights.h, struct BatchVertex in
//          src/render/StaticBatch.h (80 bytes) and the batched input layout in ModelsShaders.cpp.
//          cbuffer Frame, cbuffer Lamps and the shadow map are declared in frame.hlsli, which the rain of B (rain_drops.hlsl) reads too.

#include "common.hlsli"
#include "lighting.hlsli"
#include "rain.hlsli"

#include "frame.hlsli"

// The noise textures of the layer of cumulus (render/CloudNoise.h, made at start-up; render/ModelsScene.cpp BindScenePipeline): the base
// and the detail of its shape, read by sky.hlsli SkyCloudShape. Wrapped and trilinear; the march has no derivatives, so the level is 0.
Texture3D cloudBase : register(t16);
Texture3D cloudDetail : register(t17);
SamplerState cloudSampler : register(s4);
float4 SkyCloudBaseAt(float3 uvw)
{
    return cloudBase.SampleLevel(cloudSampler, uvw, 0);
}
float4 SkyCloudDetailAt(float3 uvw)
{
    return cloudDetail.SampleLevel(cloudSampler, uvw, 0);
}

#include "sky.hlsli"

// The map of the sky of the picture drawn now (sky.hlsli SkyMapUv; written by PSSkyMap, render/ModelsSkyMap.cpp), with its mip chain: what
// the sea mirrors (atmosphere.hlsli SkyMapAt). The sampler wraps across (the bearing) and is clamped down (the height), trilinear.
Texture2D skyMap : register(t20);
SamplerState skyMapSampler : register(s5);
#include "reflect.hlsli"

// The picture and its depth as they were before the water (render/ModelsWater.cpp, CopyForReflection): what the water reflects.
// For the halos t4 is the depth of the picture itself, with the water (render/ModelsScene.cpp DrawHalos).
Texture2D sceneColour : register(t3);
Texture2D<float> sceneDepth : register(t4);
SamplerState sceneSampler : register(s1);
// The distance of the sea from the coast over the island (render/ShoreMap.h; 0 .. 1 of seaGlow.w metres), read with sceneSampler.
Texture2D<float> shoreDistance : register(t18);
// The energy of the glowing sea over the map of the shore (render/SeaEnergy.h, written by shaders/seaenergy.hlsl; placed as Frame
// shoreMap), read with sceneSampler by the water and by what stands at its edge.
Texture2D<float> seaEnergyMap : register(t19);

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
    float4 color : COLOR;   // the colour in A (a: the city flag)
    float4 params : TEXCOORD0; // material code, shine strength, shininess, glow in A
    float4 colorB : COLOR1; // the colour in B, its glow in B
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
    float2 colourUv : TEXCOORD5; // in the base colour texture of a material (VSTextured); the sea's place at rest, x and z (VSMain); 0 elsewhere
};

// The parts of the shader by job (each says what it needs first):
#include "ground.hlsli"     // the colour of the terrain from the map of the kinds of ground (GroundAlbedo)
#include "scenelight.hlsli" // the style of the frame, the shadow of the sun or the moon, the lamps (Style, ShadowAt, LampsAt)
#include "atmosphere.hlsli" // the mist, the shafts, the sky on a ray, the fog, the halos (SkyContent, SceneFog, HaloPS, ThroughAir)
#include "seawaves.hlsli"   // the waves of the sea: the swell that moves its grid, the waves of the coast, the foam of the crests
#include "seaglow.hlsli"    // the glowing sea of the clear night: the stamps of its energy and the light of it (SeaGlowLight)
#include "water.hlsli"      // the waves, the reflections, the glints and the streaks (WaterPS)

// No colour is graded here: every shader writes its light as it is (linear, it may be far over 1) into the float picture, with the
// moment whose grade it takes (gradeMoment.x) in alpha, and the last pass grades the whole picture (shaders/post.hlsl, DESIGN 6.10).

VSOut VSMain(VSIn input)
{
    VSOut output;
    float4 worldPosition = mul(float4(input.position, 1.0), world);
    output.colourUv = float2(0.0, 0.0);
    if (abs(params.x - 4.0) < 0.5)
    {
        // the sea (scene::kMatSea): the swell moves its grid (seawaves.hlsli SeaMove), each wave kept as far as the cells there can
        // draw it; the pixel reads its waves at the place at rest, where the move is a function of the place
        const float2 rest = worldPosition.xz;
        const float cell = SeaGridCell(length(rest - world[3].xz));
        worldPosition.xyz += SeaMove(rest.x, rest.y, time, seaParams.y, seaParams.z, seaParams.w, cell);
        output.colourUv = rest;
    }
    output.position = mul(worldPosition, viewProjection);
    output.worldPosition = worldPosition.xyz;
    output.worldNormal = mul(input.normal, (float3x3)normalMatrix);
    output.tone = color;
    output.knobs = params;
    output.uv = float2(-1.0, -1.0);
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

VSOut VSBatched(VSBatchIn input)
{
    VSOut output;
    output.position = mul(float4(input.position, 1.0), viewProjection);
    output.worldPosition = input.position;
    output.worldNormal = input.normal;
    // the colour and the glow of the moment this picture draws (gradeMoment.x: 0 A, 1 B)
    const bool inB = gradeMoment.x > 0.5;
    output.tone = float4(inB ? input.colorB.rgb : input.color.rgb, input.color.a);
    output.knobs = float4(input.params.xyz, inB ? input.colorB.a : input.params.w);
    output.uv = input.uv;
    output.colourUv = float2(0.0, 0.0);
    return output;
}

float4 PSSky(float4 position : SV_Position, float2 uv : TEXCOORD0) : SV_Target
{
    const float2 ndc = uv * float2(2.0, -2.0) + float2(-1.0, 1.0);
    const float3 ray = normalize(skyForward.xyz + ndc.x * skyRight.xyz + ndc.y * skyUpRay.xyz);
    // the size of a pixel on the sphere of rays as the water takes it (PSMain viewPixel), before any branch
    const float seaPixel = length(fwidth(ray));
    // under the horizon the ray meets the sea's plane: where the grid of the sea does not reach (past its square or the far plane), the
    // far sea is drawn here on to the horizon by the grid's own SeaShade (no bed under it, no town in it, no depth written); where the
    // grid does reach, it draws over this pixel, which keeps only the sky's bare colour
    const float far = SeaFarDistance(eye.y - waterGlow.w, ray);
    if (far > 0.0)
    {
        const float3 at = eye + ray * far;
        if (!SeaGridHolds(eye.xz, at.xz, far * dot(ray, skyForward.xyz), SSR_FAR))
        {
            const float3 sea = SeaShade(at, at.xz, -ray, normalize(toLight), seaPixel, position.xy, SeaCoastAt(at.xz), SEA_NO_BED,
                                        float3(0.0, 0.0, 0.0), 0.0, false);
            return float4(max(sea, 0.0), gradeMoment.x);
        }
        return float4(AtmosphereColour(ray, 1.0), gradeMoment.x);
    }
    // the size of one pixel on the sphere of rays: the step of the ray to the next pixel across (fwidth would add the steps across and
    // down, about one and a half pixels, and draw every star that much larger than tests/test_style.cpp counts it)
    const float skyPixel = length(ddx(ray));
    float open;
    float3 sky = SkyContent(ray, skyPixel, 1.0, open);
    sky += StarsOn(ray, skyPixel, open);
    // the shafts of light seen against the open sky (through the gaps of the town), to the reach of the march
    sky += LightShafts(ray, SHAFT_REACH, position.xy);
    return float4(max(sky, 0.0), gradeMoment.x);
}

// The map of the sky (sky.hlsli SkyMapRay): SkyContent on the ray of each texel, without the disc of the sun or the moon, whose image on the
// sea is drawn apart (water.hlsli WaterLights), and in alpha how much of the stars shows there (SkyMapAt draws them).
float4 PSSkyMap(float4 position : SV_Position, float2 uv : TEXCOORD0) : SV_Target
{
    float open;
    const float3 sky = SkyContent(SkyMapRay(uv), SKY_MAP_TEXEL, 0.0, open);
    return float4(max(sky, 0.0), open);
}

float4 PSMain(VSOut input) : SV_Target
{
    // first, before any return: how fast the cosine to the sun changes from one pixel to the next (the soft edge of a step of the sun, 6.10)
    const float ndlWidth = fwidth(saturate(dot(normalize(input.worldNormal), normalize(toLight))));
    // ... and the size of a pixel on the sphere of rays of the view: a flat mirror keeps it, so the stars in the sea are as fine as in the sky
    const float viewPixel = length(fwidth(normalize(input.worldPosition - eye)));
    // ... and the size of a pixel on the ground, in metres (the least width of an edge between kinds of ground)
    const float groundPixel = length(fwidth(input.worldPosition.xz));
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

    // a window's glass (src/scene/SceneData.h kMatGlass, DESIGN 6.11): lit when its draw (knobs.y) is under the share of the set,
    // with the set's warm light as its own; it has the faint shine of a plain surface
    const bool glass = abs(input.knobs.x - 1.0) < 0.5;
    float glow = input.knobs.w;
    float shineStrength = input.knobs.y;
    if (glass)
    {
        const float lit = WindowLit(input.knobs.y, windows.w);
        albedo = lerp(albedo, windows.rgb, lit);
        glow = max(glow, lit);
        shineStrength = 0.04;
    }

    // a sky above and a ground below: a surface that looks up gets more light than one that looks down, and a face turned away from the light is dark but not black
    const float occlusion = input.uv.x >= 0.0 ? OcclusionSteps(artMap.Sample(artSampler, input.uv).r, styleArt.y, styleArt.z, styleArt.w) : 1.0;
    // a face that looks up takes more of the sky's hue (skyFlat) than an upright one (skyUp): the night's ultramarine on the ground, the walls' own
    // hues kept. It comes in from a tilt of 26 degrees (n.y 0.9) to flat, so the pitched roofs (30 degrees and more) keep their own colour too
    const float3 above = lerp(skyUp, skyFlat.rgb, saturate((n.y - 0.9) * 10.0));
    float3 skyLight = lerp(skyDown, above, n.y * 0.5 + 0.5) * ambient * occlusion;
    const float diffuse = saturate(dot(n, l));
    // wet stone in the rain of B (6.11): darker, with a sheen, and it reflects the sky; not where the thing glows (styleMore.z is 0 in A)
    const float wetness = RainWetness(n.y, styleMore.z) * (1.0 - saturate(glow));
    albedo = RainDarken(albedo, wetness);
    // the sheen ends where the light leaves the face, in a cut one pixel wide (AAStep) just on the lit side
    const float sheenEnd = max(ndlWidth, 1.0e-4);
    const float shine = pow(saturate(dot(n, h)), max(RainSheenPower(input.knobs.z, wetness), 1.0)) *
                        RainSheenStrength(shineStrength, wetness) * AAStep(0.5 * sheenEnd, diffuse, sheenEnd);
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
    LampSum lamps = LampsAt(input.worldPosition, n, v, shineStrength, input.knobs.z);
    lamps.diffuse *= occlusion * open;
    skyLight *= open;
    // glow: light of its own (a lamp, a hint, an orb), the same in both layers and on every side. The city has less rim than what keeps its own colour.
    const float rimScale = input.tone.a > 0.5 ? styleToon.w : 1.0;
    float3 shaded = StyleShade(albedo, n, l, v, skyLight, lightColor, sun, shine, glow, lamps.diffuse, lamps.specular, rimScale, style);
    // a glass that is not lit mirrors the sky of the moment (6.12): the sky on the mirrored ray, held a little over the horizon (the street
    // it would mirror below is about as dark as the room behind), in the shade of what overhangs it
    if (glass)
    {
        const float3 mirrored = reflect(-v, n);
        const float3 sky = AtmosphereColour(normalize(float3(mirrored.x, max(mirrored.y, 0.15), mirrored.z)), 1.0) * occlusion;
        shaded = lerp(GlassMirror(shaded, sky, saturate(dot(n, v))), shaded, saturate(glow));
    }
    shaded += RainReflect(skyZenith.rgb * (open * occlusion), wetness); // the sky as drawn, where the face sees it
    if (view == 4)
    {
        shaded = albedo * lamps.diffuse + lamps.specular;
    }
    shaded += albedo * SeaSpillAt(input.worldPosition, n); // the glowing sea lights the foot of a quay or a hull a little
    return float4(ThroughAir(shaded, input.worldPosition, glow, input.position.xy, style), gradeMoment.x);
}

// ---- materials (render/Material.h, render/ModelsMaterials.cpp)

cbuffer Material : register(b4)
{
    float4 baseColourFactor; // linear rgb and alpha, times the texture
    float4 materialAlpha;    // x: the cutoff (0: opaque, nothing is cut); y: 1 = alpha-to-coverage (CoverageOf); z: 1 = blended by its alpha; w: unused
    float4 faceSphere;       // xyz: the centre of the face's sphere in the world (render/SkinModel.h FaceCentre); w: 1 = the face
};

Texture2D baseColour : register(t6); // sRGB: a sample arrives in linear light
SamplerState colourSampler : register(s3); // wrapped, anisotropic

// The base colour of a pixel of a material; a cutout pixel below the cutoff is thrown away here (clip: nothing of it is written,
// not even its depth), unless its edge is drawn by alpha-to-coverage (CoverageOf).
float4 BaseColour(float2 uv)
{
    const float4 base = baseColour.Sample(colourSampler, uv) * baseColourFactor;
    if (materialAlpha.x > 0.0 && materialAlpha.y < 0.5)
    {
        clip(base.a - materialAlpha.x);
    }
    return base;
}

// The share of a pixel's samples a cut-out texel covers (DESIGN 12.1, the blend of Models::CoverageBlend). The alpha is
// sharpened round the cutoff over the width of one pixel (fwidth): 0.5 at the cutoff, 0 and 1 half a pixel either side, so
// the edge is as wide as a triangle's at any distance and the texture's own soft ramp does not blur it. At one sample a
// share of 0.5 or more covers the pixel: the same cut as clip.
float CoverageOf(float alpha)
{
    return saturate((alpha - materialAlpha.x) / max(fwidth(alpha), 1.0e-4) + 0.5);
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
    const float covered = CoverageOf(base.a); // (before any branch: fwidth needs the pixels round it)
    float4 colour = PSMain(input);
    if (materialAlpha.y > 0.5)
    {
        colour.a = covered; // the picture's alpha is not written (CoverageBlend): it keeps the moment
    }
    return colour;
}

// The skinned characters: the joints, VSSkinned, the MToon light (PSCharacter) and the outline (VSOutline, PSOutline).
#include "character_pass.hlsli"

// The shadow pass of a cutout material: no colour, only the cut, so the map holds the shape of the leaf.
void PSCutoutShadow(VSOut input)
{
    BaseColour(input.colourUv);
}

// The plants: instances of a few prototypes (VSPlant, PSPlant, PSLeaf, PSLeafShadow).
#include "wind.hlsli" // where the wind moves a corner of a plant (WindArc, WindSwing, WindFlutter)
#include "plants.hlsli"
