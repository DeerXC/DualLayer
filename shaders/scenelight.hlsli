// scenelight.hlsli - the light of a surface as the registers of the frame set it: the style of this frame (Style), the shadow of the
//                    sun or the moon from the shadow map (ShadowAt) and the lamps of the moment (LampsAt). The maths of each is in
//                    shaders/lighting.hlsli, which has no buffer and runs as C++ in the tests; this file reads cbuffer Frame, cbuffer
//                    Lamps and the shadow map (shaders/frame.hlsli) and hands their numbers to it. Part of shaders/models.hlsl.
// Needs:             shaders/lighting.hlsli and shaders/frame.hlsli first.
#ifndef DL_SCENELIGHT_HLSLI
#define DL_SCENELIGHT_HLSLI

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
    s.shaft = styleLight.z;
    s.shaftSteps = styleLight.w;
    s.wash = styleMisc.x;
    s.damp = styleMisc.y;
    s.farTint = styleFar.rgb;
    s.farAmount = styleFar.a;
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
    float used; // how far the eye is used to the light of the nearest lamp there, 0 .. 1 (lighting.hlsli LampUsed)
};

// How many lamps of the moment are lit in this frame: none in the debug view without lamps (gradeParams.z 2).
int LitLampCount()
{
    return (gradeParams.z > 1.5 && gradeParams.z < 2.5) ? 0 : (int)lampCount.x;
}

// Every lamp of the moment on a surface of colour `albedo` (lighting.hlsli LampShade, added up). (Not called Lamps: that is the name of the buffer.)
// The pool of a lamp reaches lampCount.y of its range ([lighting] lamp_pool, 6.10 step 4): warmth at its foot, not wide soft pools that
// run into one another; its glass, its halo and its streaks keep the whole range.
// The torch is a beam held at the ground ahead: a point at the hand lights the feet and the body most and the ground a few metres off
// at a grazing angle, hardly at all. For the town it stands TORCH_LIFT higher and shines lampCount.w times as bright, so the pool is
// wide and even; the figure holding it takes the light of the hand as it is (character_pass.hlsli).
#define TORCH_LIFT 2.0 // UNITS: metres
LampSum LampsAt(float3 p, float3 n, float3 v, float3 albedo, float shine, float power)
{
    LampSum sum;
    sum.diffuse = float3(0.0, 0.0, 0.0);
    sum.specular = float3(0.0, 0.0, 0.0);
    sum.used = 0.0;
    float3 ownLight = float3(0.0, 0.0, 0.0);
    const int count = LitLampCount();
    [loop]
    for (int i = 0; i < count; ++i)
    {
        // a lamp out of reach adds nothing, and most lamps are out of reach of most pixels: they are left on the square of the distance alone,
        // before the roots, the falloff and the highlight are worked out (the church's candles cost 0.6 to 1 ms a picture without it)
        const float3 off = lampPos[i].xyz - p;
        const float reach = lampPos[i].w + TORCH_LIFT;
        if (dot(off, off) >= reach * reach)
        {
            continue;
        }
        const bool torch = i == 0 && lampCount.w > 1.0;
        const bool own = torch || LampIsRed(lampTint[i].xyz);
        const LampLight one = LampShade(p, n, v, lampPos[i].xyz + float3(0.0, torch ? TORCH_LIFT : 0.0, 0.0), lampPos[i].w * lampCount.y,
                                        lampTint[i].xyz * (torch ? lampCount.w : 1.0), shine, power);
        sum.diffuse += own ? float3(0.0, 0.0, 0.0) : one.diffuse;
        ownLight += own ? one.diffuse : float3(0.0, 0.0, 0.0);
        sum.specular += one.specular;
        sum.used = max(sum.used, LampUsed(distance(lampPos[i].xyz, p), lampPos[i].w));
    }
    // on a surface the light of every lamp of the town has one hue, softer than the amber of the glass and paler on a green (LampOnSurface). The
    // glass, the glow in the air and the image on the water keep the amber: they are the lamp itself. The torch keeps its own warm white
    // (src/scene/Lamps.h kTorchSrgb): in the peach of the street lamps a wall it lights looked lit by a lamp that was out; a red lamp its red (LampIsRed)
    sum.diffuse = LampOnSurface(sum.diffuse, lampLight.rgb, albedo) + ownLight;
    return sum;
}

#endif
