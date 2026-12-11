// frame.hlsli - what the pixel and vertex shaders of the scene read of the frame: cbuffer Frame (b0), cbuffer Lamps (b2) and the shadow map
//               (t0, s0). One place for the shaders/models.hlsl and the passes that draw into the same picture with the same buffers
//               (shaders/rain_drops.hlsl, shaders/rain.hlsl), so that they cannot disagree about a register.
// KEEP IN SYNC: struct FrameConstants and struct LampConstants in src/render/ModelsInternal.h (field for field; 592 and 1040 bytes),
//               MAX_LAMPS with kMaxLamps in src/render/Lights.h. cbuffer Object (b1) is read by models.hlsl only.
// Needs:        shaders/common.hlsli first (the matrices are row-major).
#ifndef DL_FRAME_HLSLI
#define DL_FRAME_HLSLI

#ifndef MAX_LAMPS
#define MAX_LAMPS 32
#endif

cbuffer Frame : register(b0)
{
    float4x4 viewProjection; // View * Projection
    float3 eye;              // the camera, in the world
    float time;              // UNITS: seconds since the start: the waves, the streaks, the foam
    float3 toLight; // the direction FROM a surface TO the light (unit length)
    float ambient;  // 1 = the sky light as the theme says
    float3 lightColor;
    float lanternMode; // 0: none; 1: B, the inside of the circle of the lantern is not drawn; 2: A, only its inside is
    float3 skyUp; // the sky light on a surface that looks up (the zenith of the sky: render/LightingSettings.h SkyLightOf)
    float stars;     // 0 .. 2: the stars and the falling stars of the sky (shaders/sky.hlsli): 0 in A
    float3 skyDown; // the ground light on a surface that looks down
    float skyClouds; // 0 .. 1: the painted clouds of the sky (shaders/sky.hlsli)
    float3 fogColor; // the colour of the fog (the background)
    float fogDensity; // the part of the light lost per metre
    float3 tint;      // the stone of the city in this layer
    float weathering; // 0 .. 1: uneven blocks, moss on what looks up
    float4 lantern;   // xyz: the centre of the circle of the lantern; w: its radius
    float4 skyRight;  // xyz: perspective-scaled camera right; w: extra low-mist density
    float4 skyUpRay;  // xyz: perspective-scaled camera up; w: low-mist base
    float4 skyForward; // xyz: camera forward; w: halo weight
    float4 skyZenith; // rgb: linear zenith; w: gradient enabled
    float4x4 lightViewProj; // the world into the shadow map of the sun or the moon (render/ShadowMath.h)
    float4 shadowParams;    // x: one texel of the map (uv), y: depth bias (0 .. 1 along the light), z: normal offset (metres), w: strength (0: no shadow)
    float4 gradeParams;     // x: exposure, y: knee of the shoulder, z: debug view (0 normal, 1 no shadow, 2 no lamps, 3 the shadow, 4 the lamps), w: sun scatter
    float4 gradeParams2;    // x: sun in bands (0 .. 1), y: rim strength, z: saturation, w: vignette
    float4 skyBand;         // x: the sine of the height at which the sky has turned from its horizon colour to its zenith
                            // ([lighting] sky_band_a, sky_band_b), y: how much of the sun or the moon the high clouds take
                            // (sky_cloud_light_a, _b), z: the metres over which the low mist thins
                            // ([lighting] mist_depth), w: the part of the sun or the moon the mist scatters (mist_light_a, _b)
    float4 styleLight;      // x: the shadow of the clouds, y: the rings of a lamp, z: strength of the light shafts, w: their samples
    float4 styleFar;        // rgb: what the haze is multiplied by far away, a: how far
    float4 styleMisc;       // x: the painted blotches of the stone, y: the damp near the water, z: the contrast, w: the soft edge of a step of the sun, in pixels (0: 1.5)
    float4 styleMore;       // x: the extra fog of the far distance, y: how far a light over the knee goes to grey, z: the wet look of stone in rain, w: the overcast sky
    float4 seaParams;       // x: the waves of the sea (models.hlsl SeaWaves: 0 a mirror, 1 the long swell of A), y: the streaks of the
                            // lamps on wet stone ([lighting] wet_lamps; 0 in A, which is dry), zw: unused
    float4 styleToon;       // x, y: the cosines of the two steps of the sun, z: the part of the sun between them, w: the rim of the city ([lighting] toon_low ..)
    float4 styleArt;        // x: how much of the occlusion map also darkens the sun ([lighting] occlusion_sun), y: the rim of a character
                            // (character_rim), z: its width as a cosine to the eye (character_rim_width), w: unused
    float4 lanternEdge;     // rgb: the colour of the edge of the circle of the lantern, linear ([lighting] lantern_edge_r ..), a: unused
    float4 styleCharacter;  // x: how much of its own colour a character's texture keeps (character_saturation), y: the sky's colour
                            // in its shade (character_sky_fill), z: the least edge of a step of its sun, a cosine (character_terminator), w: unused
    float4 contact;         // xyz: the feet of the traveller (world), w: the radius of their contact shadow in metres (0: none: first person, no figure)
    float4 contactShape;    // x: its strength, y: its soft edge, z: its stretch away from the sun, w: the height it fades over ([lighting] character_contact_*)
    float4 gradeMoment;     // x: the moment whose grade the last pass gives what is drawn now (0 A, 1 B), written to alpha (shaders/post.hlsl); yzw: unused
    float4 waterGlow;       // x: the glints of the sun or the moon on the water, y: the streaks of the lamps on it, z: the height of the moon for the
                            // water, a sine (0: the sky's own), w: the spread of the glitter, a slope variance ([lighting] glint_a .., models.hlsl WaterPS)
};

cbuffer Lamps : register(b2)
{
    float4 lampCount;           // x: how many of the lamps below are on, y: the part of its range a lamp's pool reaches ([lighting] lamp_pool)
    float4 lampPos[MAX_LAMPS];  // xyz: where (world), w: its range (metres)
    float4 lampTint[MAX_LAMPS]; // rgb: its colour times its strength (linear)
};

Texture2D<float> shadowMap : register(t0);
SamplerComparisonState shadowSampler : register(s0);

// The share of the moon (or the sun) that reaches a point: 1 in the open, 0 under a roof, an arch or in the lee of a wall. The point is
// compared with the shadow map as it is: a point on a surface should be lifted a little off it by the caller (the surface is in the map
// itself). The map covers a box round the camera: outside it, and in its last tenth, the point is in the open. 1 when the frame has no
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
    const float reach = shadowMap.SampleCmpLevelZero(shadowSampler, uv, lightClip.z - shadowParams.y);
    return lerp(1.0, reach, inside);
}

#endif
