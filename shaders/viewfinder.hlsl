// viewfinder.hlsl - the camera held to the eye (docs/DESIGN.md 3.1), one triangle blended over the finished picture:
//                   the dark round the finder, its frame lines, the grain, and the photo of a near spot laid over the
//                   world (src/render/ViewfinderPass.cpp).
// Blend:   the colour returned is premultiplied by its alpha (ONE, INV_SRC_ALPHA). WHY: three layers are put together
//          here (the photo, the grain, then the lines and the dark), and premultiplied layers add up by one formula, Over.
// Slots:   t0 = the photo (sRGB), s0 = linear, clamped, b0 = Finder. The vertex shader is ripple.hlsl VSMain.
// Colour:  linear; the back buffer is written through an sRGB view.
// KEEP IN SYNC: struct ViewfinderConstants in src/render/ViewfinderPass.h (field for field; 32 bytes).
#include "common.hlsli"

Texture2D photo : register(t0);
SamplerState linearClamp : register(s0);

cbuffer Finder : register(b0)
{
    float raised;  // 0 at the hip .. 1 at the eye
    float opacity; // of the photo, 0 .. 1
    float warm;    // 0 .. 1: the photo and the world line up
    float aspect;  // width / height of the screen
    float share;   // the side of the square finder, a part of the screen's height
    float height;  // UNITS: pixels, of the screen
    float seconds; // the clock of the grain
    float unused;
};

struct VSOut
{
    float4 position : SV_Position;
    float2 uv : TEXCOORD0;
};

// Layer `top` over `under`, both premultiplied.
float4 Over(float4 top, float4 under)
{
    return top + under * (1.0 - top.a);
}

// A number of 0 .. 1 for a pixel and a moment, with no pattern the eye finds.
float Hash(float3 p)
{
    p = frac(p * 0.1031);
    p += dot(p, p.zyx + 31.32);
    return frac((p.x + p.y) * p.z);
}

float4 PSFinder(VSOut input) : SV_Target
{
    // the place in the finder: 0 .. 1 over the square, the same scale both ways
    const float2 inside = (input.uv - 0.5) * float2(aspect, 1.0) / share + 0.5;
    const float2 off = abs(inside - 0.5);
    const float edge = (max(off.x, off.y) - 0.5) * share * height; // UNITS: pixels, negative inside the square

    const float photoAlpha = edge < 0.0 ? opacity * raised : 0.0;
    float4 c = float4(photo.SampleLevel(linearClamp, inside, 0.0).rgb * photoAlpha, photoAlpha);

    // the grain: black or white at a few per cent, a new one 12 times a second (60 would melt into a grey)
    const float grain = Hash(float3(floor(input.position.xy * 0.5), floor(seconds * 12.0))) - 0.5;
    // the white a quarter of the black: blended in linear light, white shows far more on the dark of the night
    const float grainAlpha = edge < 0.0 ? abs(grain) * (grain > 0.0 ? 0.025 : 0.10) * raised : 0.0;
    c = Over(float4((grain > 0.0 ? 1.0 : 0.0) * grainAlpha.xxx, grainAlpha), c);

    // the dark round the finder
    const float darkAlpha = 0.82 * raised * saturate(edge + 0.5);
    c = Over(float4(0.0, 0.0, 0.0, darkAlpha), c);

    // the frame line, two pixels of a screen of 1080 and wider with the match, its corners only until then
    const float width = height / 1080.0 * lerp(2.0, 4.0, warm);
    const float corner = saturate((min(off.x, off.y) - 0.40) * 1000.0); // 1 in the last tenth of each side
    const float lineAlpha = saturate(width * 0.5 + 0.5 - abs(edge)) * raised * lerp(corner, 1.0, warm);
    const float3 lineColour = lerp(float3(0.80, 0.80, 0.78), float3(1.0, 0.56, 0.16), warm);
    return Over(float4(lineColour * lineAlpha, lineAlpha), c);
}
