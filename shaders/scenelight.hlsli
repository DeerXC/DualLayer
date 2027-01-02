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

// The part of the light that reaches a point of the shadow map, 0 .. 1: the compared samples round `clip` (its place in the clip space of `slice`) under
// a tent of 5 x 5 texels (lighting.hlsli TentPlace, TentWeight).
float ShadowTaps(float3 clip, float slice, float bias)
{
    const float2 at = (clip.xy * float2(0.5, -0.5) + float2(0.5, 0.5)) / shadowParams.x + 0.5; // in texels
    const float2 texel = floor(at);
    const float2 between = at - texel;
    const float3 placeX = TentPlace(between.x);
    const float3 placeY = TentPlace(between.y);
    const float3 weightX = TentWeight(between.x);
    const float3 weightY = TentWeight(between.y);
    float sum = 0.0;
    [unroll]
    for (int j = 0; j < 3; ++j)
    {
        [unroll]
        for (int i = 0; i < 3; ++i)
        {
            const float2 uv = (texel - 0.5 + float2(placeX[i], placeY[j])) * shadowParams.x;
            sum += weightX[i] * weightY[j] * shadowMap.SampleCmpLevelZero(shadowSampler, float3(uv, slice), clip.z - bias);
        }
    }
    return sum / 144.0;
}

// 1 inside a box of the map, falling to 0 at its sides (ShadowEdgeFade) and outside its depth.
float ShadowInside(float3 clip)
{
    return clip.z < 1.0 && clip.z > 0.0 ? ShadowEdgeFade(clip.x * 0.5 + 0.5, clip.y * 0.5 + 0.5) : 0.0;
}

// What the sun or the moon leaves of a surface: 1 lit, down to 1 - strength in a shadow, by the wide map. `ndl`: how squarely the light falls on
// it. The figures and the leaves read it: their own folds and cards would throw small hard shadows on themselves in the near one.
float ShadowAt(float3 worldPos, float3 n, float ndl)
{
    if (shadowParams.w <= 0.0)
    {
        return 1.0;
    }
    // the surface is moved along its normal (more where the light grazes it) before it is compared with the map: no acne
    const float3 clip = mul(float4(worldPos + n * (shadowParams.z * (1.5 - ndl)), 1.0), lightViewProj).xyz;
    const float fade = ShadowInside(clip);
    const float lightAmount = fade > 0.0 ? lerp(1.0, ShadowTaps(clip, 0.0, shadowParams.y), fade) : 1.0;
    return 1.0 - shadowParams.w * (1.0 - lightAmount);
}

// The same for the town and the ground: by the near map where it reaches, whose texels are as much smaller as its box is, and over its last tenth
// into the wide one. The bias and the way along the normal are counted in texels, so they shrink with it and a shadow starts at the foot of its thing.
float ShadowOnTown(float3 worldPos, float3 n, float ndl)
{
    if (shadowParams.w <= 0.0)
    {
        return 1.0;
    }
    const float way = shadowParams.z * (1.5 - ndl);
    float3 clip = mul(float4(worldPos + n * (way / shadowNear.w), 1.0), lightViewProj).xyz;
    clip = clip * float3(shadowNear.ww, 1.0) + shadowNear.xyz;
    const float fade = ShadowInside(clip);
    float wide = 1.0;
    [branch]
    if (fade < 1.0)
    {
        wide = ShadowAt(worldPos, n, ndl);
    }
    float close = 1.0;
    [branch]
    if (fade > 0.0)
    {
        close = 1.0 - shadowParams.w * (1.0 - ShadowTaps(clip, 1.0, shadowParams.y / shadowNear.w));
    }
    return lerp(wide, close, fade);
}

// What the people near the eye leave of the light of a lamp at `lamp` on the point p (lighting.hlsli BodyShade): the darkest shadow counts.
float PeopleBefore(float3 p, float3 lamp)
{
    float left = contact.w > 0.0 ? BodyShade(p, lamp, contact.xyz) : 1.0;
    [loop]
    for (int i = 0; i < CONTACT_OTHERS && contactOthers[i].w > 0.0; ++i)
    {
        left = min(left, BodyShade(p, lamp, contactOthers[i].xyz));
    }
    return left;
}

// The sun on a point of the town, `shadow` what the shadow map leaves of it: in a room behind a window of the list what falls in there takes its place (WindowSun).
float SunInRooms(float3 p, float shadow)
{
    const int count = (int)sunWindows.x;
    float2 most = float2(0.0, 0.0);
    [loop]
    for (int i = 0; i < count; ++i)
    {
        float2 here = WindowSun(p, windowAt[i], windowAlong[i]);
        [branch]
        if (here.x > 0.0) // in the patch: what stands between it and the window
        {
            const float3 side = normalize(windowAlong[i].xyz);
            const float3 toward = float3(side.z, 0.0, -side.x) - side * WINDOW_SUN_ASKEW + float3(0.0, WINDOW_SUN_STEEP, 0.0);
            [loop]
            for (int k = 0; k < (int)sunWindows.y; ++k)
            {
                here.x *= BoxShade(p, toward, thingLow[k].xyz, thingHigh[k].xyz);
            }
            here.x *= PeopleBefore(p, p + toward * 5.0);
        }
        most = max(most, here);
    }
    return max(most.y > 0.0 ? 1.0 - shadowParams.w : shadow, 1.0 - shadowParams.w * (1.0 - most.x));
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
// The pool of a lamp reaches lampCount.y of its range ([lighting] lamp_pool): warmth at its foot, not wide soft pools that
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
        LampLight one = LampShade(p, n, v, lampPos[i].xyz + float3(0.0, torch ? TORCH_LIFT : 0.0, 0.0), lampPos[i].w * lampCount.y,
                                        lampTint[i].xyz * (torch ? lampCount.w : 1.0), shine, power);
        // a lamp of the streets has a cap over it, and who stands in its pool throws a shadow away from it
        [branch]
        if (lampTint[i].w > 0.0 && !torch && one.diffuse.x > 0.002)
        {
            const float left = LampCap(-off.y / max(length(off), 1.0e-3)) * PeopleBefore(p, lampPos[i].xyz);
            one.diffuse *= left;
            one.specular *= left;
        }
        sum.diffuse += own ? float3(0.0, 0.0, 0.0) : one.diffuse;
        ownLight += own ? one.diffuse * (torch ? 1.0 : LAMP_RED_ROOM) : float3(0.0, 0.0, 0.0);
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
