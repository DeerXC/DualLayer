// models.hlsl - the shaders of the scene: the town, the ground, the sky, the sea, the plants, the grass and the characters.
// Slots:   b0 Frame (the camera and the light, once per frame), b1 Object (once per draw call), b2 Lamps (the point lights of the
//          moment, once per moment); t0 and s0 the shadow map and its comparison sampler; t3, t4 and s1 the copy of the picture
//          and of its depth that the water reflects (reflect.hlsli), bound for the water only. b4 Material, t6 and s3 (wrapped): the
//          base colour of a model drawn with a material (VSTextured, PSTextured; render/ModelsMaterials.cpp). b5 Joints, b7 Toon
//          and t8 .. t13: the skinned characters (character_pass.hlsli; render/ModelsSkinned.cpp).
// Light:   everything is worked out in LINEAR space (common.hlsli): the colours that arrive are linear, this shader returns linear colour
//          before the grade into a float picture (it may be far over 1), alpha the grade it takes (gradeMoment.x); the last pass
//          grades it onto the screen (shaders/post.hlsl). Do not apply a gamma curve or the grade here.
//          The light colour, the light direction and the sky colours come from the set of light of the scenery being drawn (two sets are never mixed).
// Faces:   only the stone of the city (color.a = 1) takes the tint, the weathering, the paint and the damp (surface.hlsli CityAlbedo); everything
//          else keeps its own colour. The fog hides less of what glows (atmosphere.hlsli ThroughAir).
// Batched: the fixed town comes baked into one vertex buffer for both moments (render/StaticBatch.h): VSBatched takes
//          the world position, normal, colour and parameters from the vertex (the colour and the glow before or after
//          the storm, StormLook), VSMain from the constant buffer Object. Both hand them to the same ScenePS, so a baked
//          box looks exactly like a box drawn alone.
// Water:   knobs.x 4 is the sea (src/scene/SceneData.h kMatSea), drawn after everything else that is solid (render/ModelsWater.cpp):
//          its grid is moved by Gerstner waves (VSMain, seawaves.hlsli), it mirrors the sky and the town by the Fresnel term and the
//          sun, the moon and the lamps in one microfacet lobe (water.hlsli WaterLights, reflect.hlsli), and it is drawn whole, its bed
//          composed from the copy of the picture. `time` (in Frame) drives it all.
// Materials: VSTextured takes a TexturedVertex (render/MeshData.h: a place in the texture, colourUv); PSTextured multiplies the colour
//          by the base colour texture (sRGB, so it arrives linear) and its factor, throws away a cutout pixel below the cutoff (or
//          gives the share of the pixel it covers, for alpha-to-coverage: CoverageOf), turns the normal of a back face round (a
//          two-sided material: its back is lit as a front), then shades it as PSMain does.
//          PSCutoutShadow does the same cut in the shadow pass, so a cut-out leaf casts the shadow of the leaf, not of its square.
// Plants:  plants.hlsli: VSPlant moves a copy of a prototype by its row of the instance stream (render/Plants.h); PSPlant, PSLeaf and
//          PSLeafShadow draw its solid part, its leaf cards (t21) and their shadow. grass.hlsli: VSGrass makes the blades of a tuft from its row
//          (render/Grass.h) and lights them as the ground, PSGrass adds the air.
// Skinned: character_pass.hlsli: VSSkinned takes a SkinnedVertex (render/SkinModel.h), blends the matrices of its four joints and
//          hands the moved vertex to VSTextured; an MToon material is lit by PSCharacter (docs/DESIGN.md 6.7, character.hlsli), a
//          plain one by PSTextured, and the game draws an outline round a figure (VSOutline, PSOutline).
// Light:   the sun or the moon lights a surface with a shadow map (t0, render/ShadowMath.h: the same shaders, VSMain and
//          VSBatched, draw into it with the matrix of the light and no pixel shader but the cut of leaves and cutouts), the lamps of the moment light it too (cbuffer
//          Lamps: up to MAX_LAMPS point lights chosen by render/Lights.h), and the sky and the glow of the surface are added; the
//          sum is bent by a soft shoulder (lighting.hlsli SoftShoulder) so that no lamp turns a wall into a white patch. What is far
//          goes toward the sky at the horizon behind it (atmosphere.hlsli ThroughAir). The glow of each lit lamp in the air (kMatHalo) is added, as far as the first surface.
// Style:   the light is not photographic (lighting.hlsli, "the style of the light"; docs/DESIGN.md 6.2 and 6.3): the sun falls in hard steps, the
//          sun-less side is lit by the zenith of the sky as it is drawn (SkyLightOf), clouds drift their shadows over the town, an edge has a rim,
//          rays of light stand in the air (LightShafts: a march along the ray of sight through the shadow map), and the picture is
//          graded (contrast, colour, a soft dark corner); the stone is painted with soft blotches and is damp near the water; the sky
//          at the horizon leans to a colour (StyleSky). In the rain of the storm night (docs/DESIGN.md 6.11, rain.hlsli) the
//          stone is wet (darker, a sheen, the sky reflected) and the sky is overcast: styleMore.z and .w. All of it comes from the registers of cbuffer Frame that
//          render/LightingSettings.h (MakeStyle) sets; with all of them 0 the light is the plain one (the debug view "plain").
// Art:     the hand-made town (docs/ARCHITECTURE.md, Hand-made art) comes in the batch with its place in the occlusion map (t5, s2: render/ModelsScene.cpp
//          SetArtMap; uv -1 for everything else). Occlusion is how much of the sky a point sees: it darkens the light of the sky and
//          of the lamps, and a part ([lighting] occlusion_sun) of the sun, so a reveal or the foot of a wall stays a little darker in the sun.
// Glass:   the glass of a window (knobs.x 1, src/scene/SceneData.h kMatGlass; docs/DESIGN.md 6.11, 6.12) is lit warm when its draw
//          (knobs.y, a hash of the window's place) is under the share of the set of light (cbuffer Frame windows); otherwise it
//          shows the curtain drawn behind it (a glass with no curtain: a dark room) and mirrors a part of the sky, more in a slanted band (lighting.hlsli GlassMirror). A glass that glows of its own (the church at the
//          storm night) keeps its glow. The panes of the lighthouse's lantern are clear (kMatPane, atmosphere.hlsli PanePS): blended over the picture.
// Ground:  the terrain (knobs.x -1, scene/SceneData.h kMatGround) takes its colour from the map of the kinds of ground (t7, b6: ground.hlsli GroundAlbedo,
//          docs/DESIGN.md 7.13), not from its vertices.
// Paint:   a surface of the town that is made of plaster, stone, wood, tile, enamel or iron has the kind in the fraction of knobs.x and the direction of its
//          grain in knobs.y and z (scene/TownBake.h GivePaint); its pattern is worked out here (paintwork.hlsli).
// Files:   this file holds the copy of the picture (t3, t4), the occlusion map (t5), cbuffer Object, the vertex structs,
//          the materials and the entry points (VSMain, VSTextured, VSBatched, VSTownShape, PSSky, PSMain, PSTown, PSTownHole, PSTextured, PSCutoutShadow;
//          character_pass.hlsli, included after the materials, holds those of the characters); the parts by job are
//          included after cbuffer Object: ground.hlsli (the kinds of ground), scenelight.hlsli
//          (the style, the shadow, the lamps), atmosphere.hlsli (the shafts, the sky on a ray, the fog, the halos) and
//          water.hlsli (the waves, the reflections, the glints), surface.hlsli (the light of a point, for the town, the ground and the grass).
//          wetground.hlsli (the town mirrored in the wet ground: PSWetGround) follows PSSkyMap.
// KEEP IN SYNC: struct FrameConstants, struct ObjectConstants, struct LampConstants, struct MaterialConstants and struct GroundConstants in
//          src/render/ModelsInternal.h (field for field; 880, 160, 2768, 80 and 368 bytes), struct TexturedVertex in src/render/MeshData.h, MAX_LAMPS with kMaxLamps in src/render/Lights.h, struct BatchVertex in
//          src/render/StaticBatch.h (80 bytes) and the batched input layout in ModelsShaders.cpp.
//          cbuffer Frame, cbuffer Lamps and the shadow map are declared in frame.hlsli, which the drops of the rain (rain_drops.hlsl) read too.

#include "common.hlsli"
#include "lighting.hlsli"
#include "seethrough.hlsli"

// The samples of a pixel that are written (SV_Coverage) of a thing of which `share` is left, from the first on (post.hlsl PSNearestDepth). At one sample a pixel there is nothing to share out:
// whole pixels are left out in Bayer's order, which spreads the holes evenly over a square of 4 x 4. No blending, so nothing is sorted.
static const float kSeenOrder[16] = {0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5};
uint SamplesLeft(float share, float2 pixel)
{
    const int samples = (int)GetRenderTargetSampleCount();
    if (samples < 2)
    {
        const uint2 at = uint2(pixel) & 3;
        clip(share - (kSeenOrder[at.y * 4 + at.x] + 0.5) / 16.0);
        return 1;
    }
    const int left = SeeSamples(share, samples);
    clip(left - 0.5);
    return (1u << left) - 1u;
}
#include "rain.hlsli"

#include "frame.hlsli"

#include "sky.hlsli"

// The map of the sky of the picture drawn now (sky.hlsli SkyMapUv; written by PSSkyMap, render/ModelsSkyMap.cpp), with its mip chain: what
// the sea mirrors (atmosphere.hlsli SkyMapAt) and where the fog takes its colour (FogColour). The sampler wraps across (the bearing) and is clamped down (the height), trilinear.
Texture2D skyMap : register(t20);
SamplerState skyMapSampler : register(s5);
#include "reflect.hlsli"

// The picture and its depth as they were before the water (render/ModelsWater.cpp, CopyForReflection): what the water reflects.
// The halos read the same copy of the depth (render/ModelsScene.cpp DrawHalos); the water writes none.
Texture2D sceneColour : register(t3);
Texture2D<float> sceneDepth : register(t4);
SamplerState sceneSampler : register(s1);
// The distance of the sea over the island (render/ShoreMap.h; 0 .. 1 of seaGlow.w metres), read with sceneSampler: x from the coast,
// y from the island without its mole.
Texture2D<float2> shoreDistance : register(t18);
// The energy of the glowing sea over the map of the shore (render/SeaEnergy.h, written by shaders/seaenergy.hlsl; placed as Frame
// shoreMap), read with sceneSampler by the water and by what stands at its edge.
Texture2D<float> seaEnergyMap : register(t19);

// The distance from the eye, along the view, of what the depth at t4 shows at `pixel` (a place on the screen in pixels; Load drops the
// fraction, and a pixel off the texture reads 0). The one read of that depth: the walk of the reflection and the shore (water.hlsli)
// and the end of a halo (atmosphere.hlsli HaloPS).
float SceneDepthAt(float2 pixel)
{
    return SsrLinearDepth(sceneDepth.Load(int3(pixel, 0)), lens.x);
}

// The occlusion map of the hand-made town (one channel used: 1 sees all the sky, 0 none of it), linear, mipmapped.
Texture2D artMap : register(t5);
SamplerState artSampler : register(s2);
// UNITS: levels: how much coarser than a pixel asks the occlusion is read. The bake has a grain of a few steps of eight bits; where its slow
// shade crosses a cut between two flat tones (OcclusionSteps) the grain came out as dots of both. Three texels each way are its mean.
#define ART_MAP_BIAS 1.5
// The maps of the sculpted rock (scene/TownTypes.h kRockNormal, kRockPaint), in the texture coordinates that the other art has in artMap.
Texture2D<float2> rockNormal : register(t23); // x, y of the normal in the frame of the texture, 0 .. 1 for -1 .. 1
Texture2D<float2> rockPaint : register(t24);  // x: the paint (rockface.hlsli SculptedPaint), y: the sky it sees
#define ROCK_GREEN float3(0.150, 0.175, 0.062) // the grass on its ledges, linear. KEEP IN SYNC: tools/map/island/palette.py GROUND grass

// The normal that a map gives a surface without tangents in its vertices. The two directions in which the texture's x and y grow come from how the place and
// the texture coordinates change to the next pixel across and down; art/rock/bake.py wrote the map in the same frame. `turn` is under 0 where the screen sees the
// surface mirrored, which changes the sign of both.
float3 MappedNormal(float3 n, float3 across, float3 down, float2 uvAcross, float2 uvDown, float2 texel)
{
    const float3 a = cross(down, n);
    const float3 b = cross(n, across);
    const float turn = dot(cross(across, down), n) < 0.0 ? -1.0 : 1.0;
    const float3 t = a * uvAcross.x + b * uvDown.x;
    const float3 s = a * uvAcross.y + b * uvDown.y;
    const float scale = turn / sqrt(max(max(dot(t, t), dot(s, s)), 1.0e-24));
    const float2 m = texel * 2.0 - 1.0;
    return normalize(t * (m.x * scale) + s * (m.y * scale) + n * sqrt(saturate(1.0 - dot(m, m))));
}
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
    float4 color : COLOR;   // the colour before the storm (a: the city flag)
    float4 params : TEXCOORD0; // material code, shine strength, shininess, glow before the storm
    float4 colorB : COLOR1; // the colour after the storm, its glow then (StormLook)
    float2 uv : TEXCOORD1; // in the occlusion map; -1: none
};

struct VSTexturedIn
{
    float3 position : POSITION;
    float3 normal : NORMAL;
    float2 uv : TEXCOORD0; // in the base colour texture
};

// The curtains of the windows (linear): three cloths, cream on most, and the part of a lit window's light that comes through one
#define CURTAIN_CREAM float3(0.78, 0.69, 0.53)
#define CURTAIN_SAGE float3(0.42, 0.50, 0.33)
#define CURTAIN_ROSE float3(0.66, 0.41, 0.35)
#define CURTAIN_LIT 0.72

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
#include "paintwork.hlsli"  // the paint of plaster, wood, stone, tile, enamel and iron (PaintworkAt)
#include "groundmarks.hlsli" // the dust and the small stones of the bare earth (EarthMarks)
#include "wind.hlsli"       // the gusts, and where they move a corner of a plant (WindAt, WindStreaks, WindArc, WindSwing, WindFlutter)
#include "ground.hlsli"     // the colour of the terrain from the map of the kinds of ground (GroundAlbedo)
#include "masonry.hlsli"    // the stones of a dry-stone wall (MasonryAt)
#include "rockface.hlsli"   // the beds, cracks and lichen of the natural rock (RockfaceAt)
#include "scenelight.hlsli" // the style of the frame, the shadow of the sun or the moon, the lamps (Style, ShadowAt, LampsAt)
#include "atmosphere.hlsli" // the shafts, the sky on a ray, the fog, the halos, clear panes (SkyContent, SceneFog, HaloPS, PanePS, ThroughAir)
#include "seawaves.hlsli"   // the waves of the sea: the swell that moves its grid, the waves of the coast, the foam of the crests
#include "hanging.hlsli"    // what hangs in the open: flags, awnings, lanterns (HangMove)
#include "surge.hlsli"      // the bank of water that runs over the quay in the opening (SurgeHeight, SurgeFoam)
#include "seaglow.hlsli"    // the glowing sea of the clear night: the stamps of its energy and the light of it (SeaGlowLight)
#include "water.hlsli"      // the waves, the reflections, the lights in it (WaterPS)
#include "surface.hlsli"    // the light of a point of the town or the ground (SurfaceShade)

// No colour is graded here: every shader writes its light as it is (linear, it may be far over 1) into the float picture, with the
// grade it takes (gradeMoment.x) in alpha, and the last pass grades the whole picture (shaders/post.hlsl, DESIGN 6.2).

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
        worldPosition.y += SurgeHeight(rest.x, rest.y, seaEnergy.z);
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

// A vertex of the town on the water (surge.hlsli SurgeRide and SwellRide): a boat (`ride`: StaticBatch.h Rides) is turned about the middle
// of its waterline until its up stands on the slope of the water, then lifted. True for a boat.
bool RideSurge(float2 ride, inout float3 position, inout float3 normal)
{
    const bool boat = ride.x < 0.5 * SURGE_RIDES_FROM;
    if (boat)
    {
        const float2 held = RideShare(ride.x);
        const float2 middle = float2(held.x, ride.y);
        const float3 rise = SurgeRide(middle.x, middle.y, seaEnergy.z) + held.y * SwellRide(middle.x, middle.y, time, seaParams.yzw);
        const float3 up = normalize(float3(-rise.y, 1.0, -rise.z));
        // (0, 1, 0) x up: v + axis x v + axis x (axis x v) / (1 + up.y) turns the one onto the other
        const float3 axis = float3(up.z, 0.0, -up.x);
        const float3 from = position - float3(middle.x, 0.0, middle.y);
        const float3 once = cross(axis, from);
        position += once + cross(axis, once) / (1.0 + up.y);
        position.y += rise.x;
        const float3 turned = cross(axis, normal);
        normal += turned + cross(axis, turned) / (1.0 + up.y);
    }
    return boat;
}

// A vertex of the town that moves: what hangs in the wind (hanging.hlsli; `ride`: StaticBatch.h Hangs), then what lies on the water, on which the lanterns of the stage ride too.
// True for both.
bool MoveTown(float2 ride, inout float3 position, inout float3 normal)
{
    const bool hung = Hangs(ride);
    [branch]
    if (hung)
    {
        normal = HangNormal(normal, ride, position.x, position.z, time, waterGlow.z, gradeMoment.y);
        position += HangMove(ride, position.x, position.z, time, waterGlow.z, gradeMoment.y);
        const float aboard = HangsAboard(ride);
        const float2 lost = float2(SURGE_RIDES_FROM * (1.0 + SURGE_STEPS * SURGE_LOST_SHARE) + SURGE_LOST_X, SURGE_LOST_Z);
        ride = aboard > 1.5 ? lost : aboard > 0.5 ? float2(SURGE_RIDES_FROM + SURGE_STAGE_X, SURGE_STAGE_Z) : float2(0.0, 0.0);
    }
    return RideSurge(ride, position, normal) || hung;
}

// The town in a pass of depth alone, from the places of its vertices (StaticBatch.h ShapeOf). `precise` here and in VSBatched: the compiler
// may not order the sums of one in another way than those of the other, so the depth written here is the depth VSBatched is tested with.
struct VSShapeIn
{
    float3 position : POSITION;
    float2 ride : TEXCOORD1; // the uv of the vertex of a boat or of what hangs, 0 for all others
};

float4 VSTownShape(VSShapeIn input) : SV_Position
{
    float3 position = input.position;
    float3 normal = float3(0.0, 1.0, 0.0); // asked by nobody
    MoveTown(input.ride, position, normal);
    precise const float4 place = mul(float4(position, 1.0), viewProjection);
    return place;
}

VSOut VSBatched(VSBatchIn input)
{
    VSOut output;
    float3 position = input.position;
    float3 normal = input.normal;
    const bool moves = MoveTown(input.uv, position, normal);
    precise const float4 place = mul(float4(position, 1.0), viewProjection);
    output.position = place;
    output.worldPosition = position;
    output.worldNormal = normal;
    // the colour and the glow of the prop state this picture draws, before or after the storm
    const bool storm = StormLook();
    output.tone = float4(storm ? input.colorB.rgb : input.color.rgb, input.color.a);
    output.knobs = float4(input.params.xyz, storm ? input.colorB.a : input.params.w);
    output.uv = moves ? float2(-1.0, -1.0) : input.uv;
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
            SeaShore offshore;
            offshore.coast = SeaCoastAt(at.xz);
            offshore.depth = SEA_NO_BED;
            offshore.bed = float3(0.0, 0.0, 0.0);
            offshore.foam = 0.0;
            const float3 sea = SeaShade(at, at.xz, -ray, normalize(toLight), seaPixel, position.xy, offshore, false);
            return float4(max(sea, 0.0), gradeMoment.x);
        }
        return float4(AtmosphereColour(ray, 1.0), gradeMoment.x);
    }
    // the size of one pixel on the sphere of rays: the step of the ray to the next pixel across (fwidth would add the steps across and
    // down, about one and a half pixels, and draw every star that much larger than tests/test_sky.cpp counts it)
    const float skyPixel = length(ddx(ray));
    float open;
    float3 sky = SkyContent(ray, skyPixel, 1.0, open);
    sky += StarsOn(ray, skyPixel, open);
    // the shafts of light seen against the open sky (through the gaps of the town), to the reach of the march
    sky += LightShafts(ray, SHAFT_REACH, position.xy);
    return float4(max(sky, 0.0), gradeMoment.x);
}

// The map of the sky (sky.hlsli SkyMapRay): SkyContent on the ray of each texel, without the disc of the sun or the moon, whose image on the
// sea is drawn apart (water.hlsli WaterLights), and without the stars (SkyMapAt).
float4 PSSkyMap(float4 position : SV_Position, float2 uv : TEXCOORD0) : SV_Target
{
    float open;
    const float3 sky = SkyContent(SkyMapRay(uv), SKY_MAP_TEXEL, 0.0, open);
    return float4(max(sky, 0.0), 1.0);
}

#include "wetground.hlsli" // the town mirrored in the wet ground of the storm night (PSWetGround)

// The light of a pixel of the scene; `solid`: it is no water and no halo (known when the shader is compiled, so their code is left out).
float4 ScenePS(VSOut input, bool solid)
{
    // first, before any return: how fast the cosine to the sun changes from one pixel to the next (the soft edge of a step of the sun, 6.3)
    const float ndlWidth = fwidth(saturate(dot(normalize(input.worldNormal), normalize(toLight))));
    // ... and the size of a pixel on the sphere of rays of the view
    const float viewPixel = length(fwidth(normalize(input.worldPosition - eye)));
    // ... and on a wall, in metres
    const float wallPixel = max(length(ddx(input.worldPosition)), length(ddy(input.worldPosition)));
    // ... and how much of the ground a pixel takes, in metres (the least width of an edge between kinds of ground)
    const float2 groundPixel = fwidth(input.worldPosition.xz);
    const float3 n = normalize(input.worldNormal);
    const float3 l = normalize(toLight);
    const float3 v = normalize(eye - input.worldPosition);
    // ... and how the place in the occlusion map and the place on a wall (along it, up it) change to the next pixel across and down
    const float2 mapAcross = ddx(input.uv);
    const float2 mapDown = ddy(input.uv);
    const float3 placeAcross = ddx(input.worldPosition);
    const float3 placeDown = ddy(input.worldPosition);
    const float2 wallAcross = float2(dot(ddx(input.worldPosition).xz, float2(-n.z, n.x)), ddx(input.worldPosition.y));
    const float2 wallDown = float2(dot(ddy(input.worldPosition).xz, float2(-n.z, n.x)), ddy(input.worldPosition.y));

    if (!solid && input.knobs.x > 8.5)
    {
        return PanePS(input);
    }
    if (!solid && input.knobs.x > 6.5)
    {
        return HaloPS(input);
    }
    if (!solid && input.knobs.x > 3.5) // the sea (scene/SceneData.h kMatSea)
    {
        return WaterPS(input, l, v, viewPixel);
    }
    [branch]
    if (solid && SurgeHides(input.worldPosition, waterGlow.w, seaEnergy.z))
    {
        return float4(SeaBody(seaShallow.rgb, seaDeep.rgb, v.y), gradeMoment.x); // the water's own colour: at an edge a part of it is seen
    }

    const StyleParams style = StyleAt(ndlWidth);
    const bool city = input.tone.a > 0.5;
    Surface surface;
    if (input.knobs.x < -0.5) // the ground (scene/SceneData.h kMatGround): its colour from the map of its kinds
    {
        float joint, rock, paved;
        const float3 albedo = GroundAlbedo(input.worldPosition, groundPixel, joint, rock, paved);
        surface = GroundSurface(input.worldPosition, n, albedo, ndlWidth, city);
        surface.joint = joint;
        surface.gloss = PAINT_KINDS[PAINT_FLOOR].gloss * paved * (1.0 - joint) * saturate((n.y - 0.9) * 20.0);
        rock *= 1.0 - smoothstep(0.5, 0.72, n.y); // (on a gentle slope the marks would be drawn out)
        [branch]
        if (rock > 0.0) // the bare rock of the plan's surface, where a way leaves no room for blocks: painted as they are
        {
            const float2 along = float2(-n.z, n.x) / length(n.xz);
            const Paint paint = RockfaceAt(input.worldPosition.x, input.worldPosition.y, input.worldPosition.z, n.y, along.x, along.y, wallPixel, dot(n, normalize(toLight)));
            surface.albedo *= lerp(float3(1.0, 1.0, 1.0), paint.tone * float3(1.0 + paint.warm, 1.0, 1.0 - paint.warm), rock);
            surface.normal = normalize(n + rock * float3(paint.side * along.x, paint.up, paint.side * along.y));
        }
    }
    else
    {
        surface.position = input.worldPosition;
        surface.normal = n;
        surface.relief = float3(0.0, 0.0, 0.0);
        surface.room = 0.0;
        // the style: the stone painted by hand and damp near the water (the city only: what keeps its own colour is left as it is)
        surface.own = OwnColour(input.tone.rgb);
        surface.albedo = city ? CityAlbedo(input.tone.rgb, input.worldPosition, n, style) : input.tone.rgb;
        if (abs(input.knobs.x - 3.0) < 0.5) // a dry-stone wall (scene/SceneData.h kMatMasonry): its stones, their joints and their edges
        {
            const Paint laid = MasonryAt(input.knobs.y, input.worldPosition.y, n.y, wallPixel);
            const float2 axis = float2(-n.z, n.x) / max(length(n.xz), 0.001);
            surface.albedo *= laid.tone * float3(1.0 + laid.warm, 1.0, 1.0 - laid.warm);
            surface.relief = float3(laid.side * axis.x, laid.up, laid.side * axis.y);
        }
        surface.shine = abs(input.knobs.x - 3.0) < 0.5 ? 0.04 : input.knobs.y; // (of a dry-stone wall knobs.y is the place along it)
        surface.power = input.knobs.z;
        surface.gloss = 0.0;
        surface.metal = false;
        surface.indoor = false;
        const int kind = PaintKindOf(input.knobs.x);
        const float2 sculpted = kind == PAINT_SCULPTED ? rockPaint.SampleGrad(artSampler, input.uv, mapAcross, mapDown) : float2(0.5, 1.0);
        const float open = kind == PAINT_SCULPTED ? sculpted.y : input.uv.x >= 0.0 ? artMap.SampleBias(artSampler, input.uv, ART_MAP_BIAS).r : 1.0; // how much of the sky the bake saw from here
        [branch]
        if (kind > 0) // a painted surface (scene/SceneData.h PaintCode): in the place of the shine it carries the direction of its grain
        {
            float2 side = float2(0.0, 0.0);
            const float turn = wallAcross.x * wallDown.y - wallDown.x * wallAcross.y; // 0 on a floor, which has no up
            if (kind == PAINT_PLASTER && wallPixel < PAINT_FAR && open < 0.98 && abs(n.y) < 0.5 && abs(turn) > 1.0e-9)
            {
                // the map a hand above and a hand below; the step in the map for a metre up solves (across, down) = along * wall.x + up * wall.y
                const float2 up = (mapDown * wallAcross.x - mapAcross * wallDown.x) / turn * PAINT_HAND;
                const float coarse = exp2(ART_MAP_BIAS);
                side = PaintSide(artMap.SampleGrad(artSampler, input.uv + up, mapAcross * coarse, mapDown * coarse).r,
                                 artMap.SampleGrad(artSampler, input.uv - up, mapAcross * coarse, mapDown * coarse).r);
            }
            Paint paint;
            [branch]
            if (kind == PAINT_ROCK)
            {
                paint = RockfaceAt(input.worldPosition.x, input.worldPosition.y, input.worldPosition.z, n.y, input.knobs.y, input.knobs.z, wallPixel, dot(n, normalize(toLight)));
            }
            else if (kind == PAINT_SCULPTED)
            {
                paint = SculptedPaint(sculpted.x, dot(n, normalize(toLight)));
            }
            else
            {
                paint = PaintworkAt(kind, input.worldPosition.x, input.worldPosition.y, input.worldPosition.z, n.y, input.knobs.y, input.knobs.z, side, wallPixel);
            }
            surface.albedo *= paint.tone * float3(1.0 + paint.warm, 1.0, 1.0 - paint.warm);
            surface.normal = normalize(n + float3(paint.side * input.knobs.y, paint.up, paint.side * input.knobs.z));
            if (kind == PAINT_SCULPTED)
            {
                surface.normal = MappedNormal(n, placeAcross, placeDown, mapAcross, mapDown, rockNormal.SampleGrad(artSampler, input.uv, mapAcross, mapDown));
                surface.albedo = lerp(surface.albedo, ROCK_GREEN * (0.8 + 0.4 * sculpted.x), SculptedGreen(input.worldPosition.x, input.worldPosition.y, input.worldPosition.z, surface.normal.y, sculpted.x));
            }
            surface.shine = paint.shine;
            surface.power = paint.power;
            surface.gloss = paint.gloss;
            surface.metal = kind == PAINT_BRASS;
            surface.indoor = PaintIndoors(input.knobs.x);
        }
        surface.glow = input.knobs.w;
        // the pale walls of a room throw the light on to each other: the bake, which counts the sky alone, left them as black as a shed
        surface.room = kind == PAINT_LIMEWASH ? PAINT_ROOM_HUE : 0.0;
        const float seen = kind == PAINT_LIMEWASH ? lerp(open, 1.0, PAINT_ROOM_LIGHT) : open;
        surface.occlusion = input.uv.x >= 0.0 ? OcclusionSteps(seen, styleArt.y, styleArt.z, styleArt.w) : 1.0;
        surface.rim = city ? styleToon.w : 1.0;
        surface.ndlWidth = kind == PAINT_SCULPTED ? max(ndlWidth, SCULPTED_EDGE) : ndlWidth;
        surface.wet = 1.0;
        surface.open = 1.0;
        surface.joint = 0.0;
        // a window's glass (src/scene/SceneData.h kMatGlass, DESIGN 6.11): lit when its draw (knobs.y) is under the share of the set,
        // with the set's warm light as its own; it has the faint shine of a plain surface
        surface.glass = abs(input.knobs.x - 1.0) < 0.5;
        if (surface.glass)
        {
            const float lit = WindowLit(input.knobs.y, windows.w) * LightLeft(input.knobs.z, lampCount.z);
            const float3 toEye = eye - input.worldPosition;
            const float metres = length(toEye);
            const float pixel = metres * gradeMoment.z / max(abs(dot(n, toEye)) / metres, 0.1);
            const float3 along = float3(-n.z, 0.0, n.x);
            // the band slides over the pane as the eye goes past, as a reflection does
            surface.band = GlassBand(input.worldPosition.y + 0.6 * dot(input.worldPosition, along) + 0.8 * dot(toEye, along) / metres, input.knobs.y, pixel);
            const float rise = GlassRise(input.knobs.x);
            float3 behind = windows.rgb;
            if (rise > -0.15) // (between no curtain, -0.33, and the sill, 0)
            {
                const float cloth = frac(input.knobs.y * 13.0);
                const float folds = CurtainFolds(dot(input.worldPosition, along), rise, input.knobs.y, pixel);
                surface.albedo = (cloth < 0.66 ? CURTAIN_CREAM : cloth < 0.84 ? CURTAIN_SAGE : CURTAIN_ROSE) * folds;
                behind *= CURTAIN_LIT * folds;
            }
            surface.albedo = lerp(surface.albedo, behind, lit);
            surface.glow = max(surface.glow, lit);
            surface.shine = 0.04;
            surface.power = 8.0;
        }
        else if (abs(input.knobs.x - 2.0) < 0.5) // the glass of a lamp (kMatLamp): it goes out with its lamp (knobs.z: its moment)
        {
            surface.glow *= LampLeft(input.knobs.z, lampCount.z, sailLight.x);
            surface.power = 8.0;
            surface.albedo = LampGlass(surface.albedo, surface.glow / 0.9);
        }
    }
    if (styleMore.z > 0.0)
    {
        surface.open = RainOpen(input.worldPosition, n);
    }
    float sun;
    const float3 shaded = SurfaceShade(surface, sun);
    if ((int)(gradeParams.z + 0.5) == 3) // (the debug view of the shadow)
    {
        return float4(sun, sun, sun, gradeMoment.x);
    }
    return float4(ThroughAir(shaded, input.worldPosition, surface.glow, input.position.xy, style), GlossAlpha(gradeMoment.x, surface.gloss * surface.occlusion));
}

float4 PSMain(VSOut input) : SV_Target
{
    return ScenePS(input, false);
}

// The town, which holds no water and no halo.
float4 PSTown(VSOut input) : SV_Target
{
    return ScenePS(input, true);
}

// The depth of the squares of the town between the eye and the traveller (render/ModelsTown.cpp DrawTown): what stands before her is seen
// through (seethrough.hlsli). The samples of the pixel that are left go out as its coverage (SamplesLeft), and the light
// (PSTown) is then worked out for the samples whose depth was written. The ground stays whole: the camera never lies behind it.
cbuffer Slim : register(b9)
{
    float4 slimA[SEE_SLIM]; // SeeSlim: one end and the radius (metres); KEEP IN SYNC: SlimConstants in render/ModelsInternal.h
    float4 slimB[SEE_SLIM]; // the other end and the share left out; those with none come last
    float4 slimRing;   // the ring that the camera looks out through: x, z of its middle, its radius, how thick it is outward (metres)
    float4 slimRingUp; // x, y: the heights between which it is left out, z: how much of it, 0 .. 1
    float4 slimRingWay; // x, z from the camera to her, level, of length 1, and the metres along it up to which it goes
};

void PSTownHole(VSOut input, out uint samples : SV_Coverage)
{
    float through = input.knobs.x < -0.5 ? 0.0 : SeeThrough(input.worldPosition, normalize(input.worldNormal), eye, contact.xyz, saturate((lens.x - SSR_NEAR) / 0.3));
    for (int i = 0; i < SEE_SLIM && slimB[i].w > 0.0; ++i)
    {
        through = max(through, SeeSlim(input.worldPosition, slimA[i].xyz, slimA[i].w, slimB[i].xyz, slimB[i].w));
    }
    through = max(through, SeeRing(input.worldPosition, eye, slimRing, slimRingUp, slimRingWay));
    samples = SamplesLeft(1.0 - through, input.position.xy);
}

// ---- materials (render/Material.h, render/ModelsMaterials.cpp)

cbuffer Material : register(b4)
{
    float4 baseColourFactor; // linear rgb and alpha, times the texture
    float4 materialAlpha;    // x: the cutoff (0: opaque, nothing is cut); y: 1 = alpha-to-coverage (CoverageOf); z: 1 = blended by its alpha; w: unused
    float4 faceSphere;       // xyz: the centre of the face's sphere in the world (render/SkinModel.h FaceCentre); w: 1 = the face
    float4 faceAhead;        // xyz: the way the head looks, in the world; w: 1 = the face has its drawn shade (t14)
    float4 faceSide;         // xyz: the head's +x, in the world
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

// The share of a pixel's samples a cut-out texel covers (DESIGN 12.1, the blend with alpha-to-coverage in Models.cpp). The alpha is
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
        colour.a = covered; // the picture's alpha is not written (the blend's write mask): it keeps the moment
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
#include "plants.hlsli"

// The grass: tufts of blades made in the vertex shader (VSGrass, PSGrass).
#include "grassblade.hlsli" // the shape of a blade, its bend and its share at a distance
#include "grass.hlsli"
