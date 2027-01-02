// frame.hlsli - what the pixel and vertex shaders of the scene read of the frame: cbuffer Frame (b0), cbuffer Lamps (b2) and the shadow map
//               (t0, s0). One place for the shaders/models.hlsl and the passes that draw into the same picture with the same buffers
//               (shaders/rain_drops.hlsl), so that they cannot disagree about a register.
// KEEP IN SYNC: struct FrameConstants and struct LampConstants in src/render/ModelsInternal.h (field for field; 880 and 2080 bytes),
//               MAX_LAMPS with kMaxLamps in src/render/Lights.h. cbuffer Object (b1) is read by models.hlsl only.
// Needs:        shaders/common.hlsli first (the matrices are row-major).
#ifndef DL_FRAME_HLSLI
#define DL_FRAME_HLSLI

#define MAX_SUN_WINDOWS 8 // KEEP IN SYNC: kMaxSunWindows of src/scene/TownTypes.h
#define MAX_SUN_THINGS 12 // KEEP IN SYNC: kMaxSunThings of src/scene/TownTypes.h
#ifndef MAX_LAMPS
#define MAX_LAMPS 64
#endif

#define CONTACT_OTHERS 10 // KEEP IN SYNC: kContactOthers in src/render/ModelsInternal.h
cbuffer Frame : register(b0)
{
    float4x4 viewProjection; // View * Projection
    float3 eye;              // the camera, in the world
    float time;              // UNITS: seconds since the start: the waves, the streaks, the foam
    float3 toLight; // the direction FROM a surface TO the light (unit length)
    float ambient;  // how strong the sky light is: 1 in every set of light (render/ModelsScene.cpp MakeFrame)
    float3 lightColor;
    float skyCover; // 0 .. 1: how much of the rows of heaps stands in the sky (sky.hlsli SkyHeap: the set's sky_cloud_cover); 0: none
    float3 skyUp; // the sky light on a surface that looks up (the zenith of the sky: render/LightingSettings.h SkyLightOf)
    float stars;     // 0 .. 2: the stars and falling stars of the sky (sky.hlsli): the set's `stars`, 0 by day
    float3 skyDown; // the ground light on a surface that looks down
    float skyClouds; // 0 .. 1: the clouds and the banks of the sky, how strong (shaders/sky.hlsli)
    float3 fogColor; // the sky at the horizon before its lean and its clouds (SkyGradient)
    float fogDensity; // UNITS: 1 / metres: the part of the light lost per metre at the height of the sea (lighting.hlsli FogAmount)
    float3 tint;      // multiplies the colour of the city's stone: white, the town has its own colours (MakeFrame)
    float weathering; // 0 .. 1: uneven blocks, moss on what looks up (surface.hlsli CityAlbedo): 0 (MakeFrame)
    float4 skyRight;  // xyz: perspective-scaled camera right; w: the metres over which the fog thins by e (the set's fog_height)
    float4 skyUpRay;  // xyz: perspective-scaled camera up; w: the height up to which the stone is damp ([lighting] damp_from)
    float4 skyForward; // xyz: camera forward; w: halo weight
    float4 skyZenith; // rgb: linear zenith; w: the value of the shaded side of a cloud, a part of the sky's (sky_cloud_shade)
    float4x4 lightViewProj; // the world into the shadow map of the sun or the moon (render/ShadowMath.h)
    float4 shadowParams;    // x: one texel of the map (uv), y: depth bias (0 .. 1 along the light), z: normal offset (metres), w: strength (0: no shadow)
    float4 gradeParams;     // x: exposure, y: knee of the shoulder, z: debug view (0 normal, 1 no shadow, 2 no lamps, 3 the shadow, 4 the lamps, 5 plain: render/Models.h SetDebugView), w: 1 in the prop state after the storm (StormLook)
    float4 gradeParams2;    // x: sun in bands (0 .. 1), y: rim strength, z: saturation, w: vignette
    float4 skyBand;         // x: the sine of the height at which the sky has turned from its horizon colour to its zenith
                            // (the set of light: sky_band), y: how much of the sun or the moon the clouds take
                            // (sky_cloud_light), z: the metres over which the damp of
                            // the stone ends ([lighting] damp_depth), w: the metres before the fog begins (the set's fog_start)
    float4 styleLight;      // x: the shadow of the clouds, y: 1 when the map of the cover is there (coverMap), z: strength of the light shafts, w: their samples
    float4 styleFar;        // rgb: the colour whose hue the sky leans to at the horizon, a: how far
    float4 styleMisc;       // x: the painted blotches of the stone, y: the damp near the water, z: the contrast, w: the soft edge of a step of the sun, in pixels (0: 1.5)
    float4 styleMore;       // x: the most the fog takes of a point's light (the set's fog_most), y: how far a light over the knee goes to grey, z: the wet look of stone in rain, w: the overcast sky
    float4 seaParams;       // x: the ripples of the sea (water.hlsli SeaRipples: 0 a mirror), y: the swell's height, z: its length (metres), w: the bearing
                            // it runs toward (radians from north toward east; the set's `sea` and `swell`, seawaves.hlsli)
    float4 styleToon;       // x, y: the cosines of the two steps of the sun, z: the part of the sun between them, w: the rim of the city ([lighting] toon_low ..)
    float4 styleArt;        // x: how much of the occlusion map also darkens the sun ([lighting] occlusion_sun); y, z: its middle and deep tones, w: the cuts' width (OcclusionSteps)
    float4 contact;         // xyz: the feet of the traveller (world), w: the radius of their contact shadow in metres (0: none: first person, no figure)
    float4 contactShape;    // x: its strength, y: its soft edge, z: its stretch away from the sun, w: the height it fades over ([lighting] character_contact_*)
    float4 gradeMoment;     // x: the grade the last pass gives what is drawn now (0 the picture on the screen, 1 the one behind the ripple), written to alpha (shaders/post.hlsl); y: the
                            // strength of the wind (the set's wind_strength; wind.hlsli), z: the size of a pixel one metre from the eye (metres), w: the quality of the grass, 0 .. 1 (grassblade.hlsli)
    float4 waterGlow;       // x: the image of the sun or the moon on the water, y: the images of the lamps on it (the set of light: glint,
                            // water_lamps; water.hlsli WaterLights), z: the bearing the wind runs toward (radians from north toward
                            // east; the set's wind: the ripples spread round it, seawaves.hlsli SeaSpread), w: the level of the sea (metres)
    float4 windows;         // rgb: the light of a lit window (window_colour times window_glow, linear), w: the share of the windows lit (the set's windows)
    float4 cloudRim;        // rgb: the rim of a heap of cloud round a low sun (the set's sky_cloud_rim, linear, divided by the exposure; sky.hlsli), w: the tangent of
                            // the height at which the fog reads the colour of the sky (the set's fog_sky; atmosphere.hlsli FogColour)
    float4 seaGlow;         // rgb: the white-cyan core of the glow of the sea (the set's sea_glow_colour times sea_glow, linear, divided by the
                            // exposure; 0: none; seaglow.hlsli), w: the metres of a whole byte of the map of the shore (0: the town has none)
    float4 shoreMap;        // the map of the distance from the coast (render/ShoreMap.h) over the ground: x, z its south-west corner, then 1 / its
                            // width and 1 / its depth in metres (texture coordinates = (place - corner) times them)
    float4 seaDeep;         // rgb: the sea's own colour toward the horizon (the set's sea_deep, linear, divided by the exposure, so it reaches
                            // the screen as named; reflect.hlsli SeaBody), w: the pale patches of broken water on the open sea (the set's
                            // sea_crests; seawaves.hlsli SeaOpenCrests)
    float4 seaEnergy;       // the energy of the glowing sea (render/SeaEnergy.h, t19, over the map of the shore: read through shoreMap): x the
                            // seconds over which it falls by e (the set's sea_glow_fade), y what it counts for
                            // (1; the set's sea_glow_dark once the island's lights are out), z the seconds since the surge began (surge.hlsli; 0: none), w: 1 where
                            // what stands before the traveller is seen through (seethrough.hlsli)
    float4 skyFlat;         // rgb: the sky light on a surface that looks straight up (render/LightingSettings.h SkyLightOf: it keeps more of the
                            // zenith's hue than skyUp, the set's sky_light_hue_flat), w: the brightness at
                            // which half of a grey turns to nightBlue ([lighting] night_dim)
    float4 seaShallow;      // rgb: the sea's own colour seen steeply (the set's sea_shallow, as seaDeep), w: how bright its foam is (sea_foam)
    float4 nightBlue;       // rgb: the blue a dim grey turns to at night ([lighting] night_blue, linear, luminance 1; lighting.hlsli NightBlue), w: how
                            // much of it (the set's look_night_blue, 0 by day)
    float4 contactOthers[CONTACT_OTHERS]; // the feet of the other people nearest to the eye, as `contact`; the first with w 0 ends the list
    float4 shadowNear;      // from the clip place in the wide shadow map to that in the near one: xyz the offset, w the scale
    float4 lens;            // x: the near plane (metres), farther out while a wall before the camera is cut away (scene/Boom.h Cut)
};

// Whether the prop state drawn now is the one after the storm: the second colours of the batch and the ground, the torn leaves, the
// flattened grass. (The light is not asked: the calm of the ending is this state under the clear night.)
bool StormLook()
{
    return gradeParams.w > 0.5;
}

cbuffer Lamps : register(b2)
{
    float4 lampCount;           // x: how many of the lamps below are on, y: the part of its range a lamp's pool reaches ([lighting] lamp_pool),
                                // z: how far the island's lights are out (render/IslandLights.h: 0 on .. 1 out; -1: they stay),
                                // w: how many times brighter the torch, the first lamp, lights the town than the hand that holds it (1: no torch)
    float4 lampPos[MAX_LAMPS];  // xyz: where (world), w: its range (metres)
    float4 lampTint[MAX_LAMPS]; // rgb: its colour times its strength (linear), w: its image on the water, 0 .. 1: what is left of it while it goes out (in rgb already), 0 for a lamp in a room
    float4 lampLight;           // rgb: the hue of their light on a surface ([lighting] lamp_light, linear), w: how much brighter the sky is on the sun's side (the set's sky_side; lighting.hlsli SkySide)
    float4 sailLight;           // x: how bright the lamps behind the sail of the festival's stage are, 0 .. 1; yzw: the middle of the lit place of the cloth (world)
    float4 sailAcross;          // xyz: from that middle to its side, along the cloth (level), w: from the middle to its top (metres), 0: a town without a stage
    float4 sunWindows;          // x: how many of the windows below the sun of noon falls in at (lighting.hlsli WindowSun), y: how many of the things below
    float4 windowAt[MAX_SUN_WINDOWS];    // xyz: the middle of one (world), w: half its height
    float4 windowAlong[MAX_SUN_WINDOWS]; // xyz: from it to its side (level), w: how many metres into the room the sun is its alone
    float4 thingLow[MAX_SUN_THINGS];     // xyz: the lower corner of a thing that stands in that sun (lighting.hlsli BoxShade) ...
    float4 thingHigh[MAX_SUN_THINGS];    // ... and its upper one
};

Texture2DArray<float> shadowMap : register(t0); // slice 0: the wide box round the camera, 1: the near one
SamplerComparisonState shadowSampler : register(s0);

// The share of the moon (or the sun) that reaches a point: 1 in the open, 0 under a roof, an arch or in the lee of a wall. The point is
// compared with the shadow map as it is: a point on a surface should be lifted a little off it by the caller (the surface is in the map
// itself). The map covers a box round the camera: outside it the point is in the open, and the shadow fades out over the last 0.08 of its side. 1 when the frame has no
// shadow (shadowParams.w is 0).
float MoonReach(float3 p)
{
    if (shadowParams.w <= 0.0)
    {
        return 1.0;
    }
    const float4 lightClip = mul(float4(p, 1.0), lightViewProj);
    const float2 uv = lightClip.xy * float2(0.5, -0.5) + float2(0.5, 0.5);
    const float inside = saturate(min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y)) / 0.08);
    if (inside <= 0.0 || lightClip.z >= 1.0 || lightClip.z <= 0.0)
    {
        return 1.0;
    }
    const float reach = shadowMap.SampleCmpLevelZero(shadowSampler, float3(uv, 0.0), lightClip.z - shadowParams.y);
    return lerp(1.0, reach, inside);
}

#endif
