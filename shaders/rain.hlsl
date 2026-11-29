// rain.hlsl - the rings of the rain of B (docs/DESIGN.md 6.11): one full-screen pass over the depth buffer of a finished picture of B,
//             after the drops (shaders/rain_drops.hlsl), that lays small rings on every surface that looks up, near the camera: where the
//             drops that the drops pass draws would fall on the ground, the town and the quay. (The sea has its own rings in the drops
//             pass: the water is not in the depth.)
// Slots:      t1 = the depth buffer of the picture (a typeless depth texture with a shader view: render/Device.cpp, render/Models.cpp),
//             b3 = RainRings; b0 Frame and t0, s0 the shadow map are as the scene left them (frame.hlsli): where the moon does not reach, under
//             a roof, there are no rings, as there are no drops.
// Colour:     the picture is not read. The ink is added with the blend state ONE, INV_SRC_ALPHA (render/Models.cpp, m_rainBlend):
//             result = source.rgb + picture * (1 - source.a), so the source is the colour of the rain times its coverage and the alpha
//             is the coverage. The back buffer is written through an sRGB view, so the blend is done in linear light.
// Geometry:   one triangle that covers the whole screen, made from SV_VertexID: the vertex shader of ripple.hlsl is used (no vertex
//             buffer, no input layout), this file has the pixel shader only.
// The maths:  rain.hlsli (tested without a GPU in tests/test_style.cpp, TestRain). Here: reading the depth, the normal of the surface,
//             the rings and the blend.
// KEEP IN SYNC: struct RainRingConstants in src/render/RainSettings.h (field for field; 176 bytes).
#include "common.hlsli"
#include "frame.hlsli"
#include "lines.hlsli"
#include "rain.hlsli"

cbuffer RainRings : register(b3)
{
    float4 ringView;    // x: tan of half the field of view across, y: up, z: near plane, w: far plane (metres)
    float4 ringClock;   // x: seconds, y: the master amount, z: the share of cells that have a ring, w: the size of a pixel at 1 m
    float4 ringShape;   // x: how far the rings reach (m), y: the cell of the pattern (m), z: the radius of a ring (m), w: its rate (cycles a second)
    float4 ringLook;    // x: the strength of a ring, y: the shelter (0 .. 1)
    float4 ringTint;    // rgb: the colour of the rain (linear)
    float4 ringEye;     // xyz: the camera in the world
    float4 ringRight;   // xyz: the right of the camera (world, unit)
    float4 ringUp;      // xyz: the up of the camera
    float4 ringForward; // xyz: the forward of the camera
    float4 ringGround;  // xyz: the world up in the view space of the camera
    float4 ringLantern; // xyz: the centre of the dry circle, w: its radius (0: none)
};

Texture2D<float> depthTexture : register(t1);

struct VSOut
{
    float4 position : SV_Position;
    float2 uv : TEXCOORD0;
};

float4 PSMain(VSOut input) : SV_Target
{
    uint widthPixels;
    uint heightPixels;
    depthTexture.GetDimensions(widthPixels, heightPixels);
    const float2 pixel = input.position.xy; // the middle of the pixel
    const float depth = depthTexture.Load(int3(int2(pixel), 0));
    const float metres = 1.0 / InverseViewDepth(depth, ringView.z, ringView.w); // the depth of view of what is there (the far plane for the sky)
    const float sx = (pixel.x / float(widthPixels) * 2.0 - 1.0) * ringView.x;
    const float sy = (1.0 - pixel.y / float(heightPixels) * 2.0) * ringView.y;
    const float3 view = float3(sx * metres, sy * metres, metres); // the point in the view space of the camera
    // the normal of the surface, turned to the eye (these two derivatives must be taken before anything returns)
    float3 normal = normalize(cross(ddx(view), ddy(view)));
    if (dot(normal, view) > 0.0)
    {
        normal = -normal;
    }
    const float ground = RainGround(dot(normal, ringGround.xyz));
    if (ground <= 0.01 || metres >= ringShape.x)
    {
        discard;
    }
    const float3 rayDir = ringRight.xyz * sx + ringUp.xyz * sy + ringForward.xyz; // along this pixel, with a depth of view of 1
    const float3 world = ringEye.xyz + rayDir * metres;
    const float dry = RainDry(world.x, world.y, world.z, ringLantern.x, ringLantern.y, ringLantern.z, ringLantern.w, 0.6);
    const float width = RainRingWidth(metres, ringClock.w);
    const float coverage = RainRing(world.x, world.z, ringClock.x, ringClock.z, ringShape.y, ringShape.z, width, ringShape.w) * ground *
                           RainRingReach(metres, ringShape.x) * dry * ringLook.x * ringClock.y;
    if (coverage <= 0.002)
    {
        discard; // nothing to add: the picture stays as it is
    }
    // the moon is compared a little above the surface (the surface is in the shadow map itself): under a roof there are no rings
    const float sheltered = coverage * RainShelter(MoonReach(world + float3(0.0, 0.3, 0.0)), ringLook.y);
    return float4(ringTint.rgb * sheltered, sheltered);
}
