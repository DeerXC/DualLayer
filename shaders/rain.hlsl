// rain.hlsl - the rings and the rills of the rain of B (docs/DESIGN.md 6.11): one full-screen pass over the depth buffer of a finished picture of
//             B, after the drops (shaders/rain_drops.hlsl). It lays small rings on every surface that looks up, near the camera, and thin rills on
//             every slope (a street, a stair, a hillside): the water that runs downhill. (The sea has its own rings in the drops pass: the water
//             is not in the depth.)
// Slots:      t1 = the depth buffer of the picture (a typeless depth texture with a shader view: render/Device.cpp, render/Models.cpp),
//             b3 = RainRings; b0 Frame and t0, s0 the shadow map are as the scene left them (frame.hlsli): where the moon does not reach, under
//             a roof, there are no rings and no rills, as there are no drops.
// Colour:     the picture is not read. The ink is added with the blend state ONE, INV_SRC_ALPHA (render/ModelsRain.cpp, m_rainBlend):
//             result = source.rgb + picture * (1 - source.a), so the source is the colour of the rain times its coverage and the alpha
//             is the coverage. The back buffer is written through an sRGB view, so the blend is done in linear light.
// Geometry:   one triangle that covers the whole screen, made from SV_VertexID: the vertex shader of ripple.hlsl is used (no vertex
//             buffer, no input layout), this file has the pixel shader only.
// The maths:  rain.hlsli (tested without a GPU in tests/test_style.cpp, TestRain). Here: reading the depth, the normal of the surface (from the
//             depth, in the view space of the camera, and then in the world), the rings, the rills and the blend.
// Rills:      the water runs along the horizontal part of the normal of a face, downhill, at 0.8 m/s, in segments of 0.7 m in lanes of 0.3 m; there
//             are none on level ground (under about 3 degrees) or on a wall (from 40 degrees), and the world position anchors them, so they do not
//             move with the camera. Their strength is `rills` of [rain] (ringLook.z); the lane, the length and the speed are numbers of this file.
// KEEP IN SYNC: struct RainRingConstants in src/render/RainSettings.h (field for field; 176 bytes).
#include "common.hlsli"
#include "frame.hlsli"
#include "lines.hlsli"
#include "rain.hlsli"

cbuffer RainRings : register(b3)
{
    float4 ringView;    // x: tan of half the field of view across, y: up, z: near plane, w: far plane (metres)
    float4 ringClock;   // x: seconds, y: the master amount, z: the share of cells that have a ring, w: the size of a pixel at 1 m
    float4 ringShape;   // x: how far the rings and the rills reach (m), y: the cell of the pattern (m), z: the radius of a ring (m), w: its rate (cycles a second)
    float4 ringLook;    // x: the strength of a ring, y: the shelter (0 .. 1), z: the strength of a rill, w: reserved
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

static const float kRillSpeed = 0.8;   // UNITS: m/s along the flow
static const float kRillCell = 0.30;   // UNITS: m: the lanes across the flow
static const float kRillPeriod = 1.9;  // UNITS: m: one segment in each period along the flow
static const float kRillLength = 0.7;  // UNITS: m: a segment
static const float kRillDensity = 0.45; // the share of the segments that are present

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
    const float3 worldNormal = RainNormalToWorld(normal, ringRight.xyz, ringUp.xyz, ringForward.xyz);
    const float ground = RainGround(worldNormal.y);
    // a slope that looks up and is neither level nor a wall carries a rill
    const float rillOn = RainRillSlope(RainSlope(worldNormal.x, worldNormal.z)) * smoothstep(0.5, 0.7, worldNormal.y);
    if (metres >= ringShape.x || (ground <= 0.01 && rillOn <= 0.01))
    {
        discard;
    }
    const float3 rayDir = ringRight.xyz * sx + ringUp.xyz * sy + ringForward.xyz; // along this pixel, with a depth of view of 1
    const float3 world = ringEye.xyz + rayDir * metres;
    const float dry = RainDry(world.x, world.y, world.z, ringLantern.x, ringLantern.y, ringLantern.z, ringLantern.w, 0.6);
    float ring = 0.0;
    if (ground > 0.01)
    {
        ring = RainRing(world.x, world.z, ringClock.x, ringClock.z, ringShape.y, ringShape.z, RainRingWidth(metres, ringClock.w), ringShape.w) *
               ground;
    }
    float rill = 0.0;
    if (rillOn > 0.01 && ringLook.z > 0.0)
    {
        rill = RainRill(world.x, world.z, RainFlowX(worldNormal.x, worldNormal.z), RainFlowZ(worldNormal.x, worldNormal.z), ringClock.x,
                        kRillSpeed, kRillCell, kRillPeriod, kRillLength, RainRillWidth(metres, ringClock.w), kRillDensity) *
               rillOn;
    }
    const float coverage = RainOver(ring * ringLook.x, rill * ringLook.z) * RainRingReach(metres, ringShape.x) * dry * ringClock.y;
    if (coverage <= 0.002)
    {
        discard; // nothing to add: the picture stays as it is
    }
    // the moon is compared a little above the surface (the surface is in the shadow map itself): under a roof there are no rings and no rills
    const float sheltered = coverage * RainShelter(MoonReach(world + float3(0.0, 0.3, 0.0)), ringLook.y);
    return float4(ringTint.rgb * sheltered, sheltered);
}
