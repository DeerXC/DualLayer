// seaenergy.hlsl - one step of the energy of the glowing sea (docs/DESIGN.md 6.6, render/SeaEnergy.h): drawn once a frame over the
//                  whole energy texture (render/ModelsSeaGlow.cpp), it reads the last frame's texture and writes the other one.
// A texel:         the energy that was on its piece of water a frame ago (read through the shift of the window and back along the
//                  drift), spread a little to the neighbours, times the part that is left after the frame (SeaEnergyKeep), plus the
//                  stamps of the frame (seaglow.hlsli SeaStamps: the waves breaking on the coast, rare crests breaking on the open sea)
//                  and the traveller's feet in the water (SeaStir).
// Slots:           t0 the last energy, t1 the distance of the sea from the coast (render/ShoreMap.h), s0 linear and clamped, b0
//                  cbuffer Step. The vertex shader is ripple.hlsl VSMain (one triangle over the target).
// KEEP IN SYNC:    struct SeaStepConstants in src/render/ModelsInternal.h (field for field; 96 bytes).
#include "common.hlsli"
#include "lighting.hlsli"
#include "seawaves.hlsli"
#include "seaglow.hlsli"

cbuffer Step : register(b0)
{
    float4 window; // x, y: the south-west corner of this frame's window (world x and z, metres), z: a texel's side (metres), w: 1 / the
                   // window's side
    float4 last;   // x, y: the corner of the last frame's window, z: the part of the energy left after this frame, w: the frame's seconds
    float4 swell;  // x: the swell's height, y: its length (metres), z: its bearing (radians), w: the time (seconds; seawaves.hlsli)
    float4 shore;  // the map of the distance from the coast: x, y its south-west corner (world x and z), z, w 1 / its width and depth
    float4 coast;  // x: the metres of a whole byte of that map (0: the town has none: the whole sea is open sea), yzw unused
    float4 stir;   // x, y: the traveller's feet (world x and z), z: the energy added there this frame (0: not in the water), w unused
};

Texture2D<float> lastEnergy : register(t0);
Texture2D<float> shoreDistance : register(t1);
SamplerState linearClamp : register(s0);

struct VSOut
{
    float4 position : SV_Position;
    float2 uv : TEXCOORD0;
};

// The last frame's energy at `place` (metres), 0 off the last window: its texels are read filtered, so a place between them takes
// their mean.
float LastEnergyAt(float2 place)
{
    const float2 uv = (place - last.xy) * window.w;
    if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0)
    {
        return 0.0; // water that came into the window this frame has no history
    }
    return lastEnergy.SampleLevel(linearClamp, uv, 0.0);
}

float PSStep(VSOut input) : SV_Target
{
    // the middle of this texel on the water (SV_Position is a texel's middle: its row and column plus a half)
    const float2 place = window.xy + input.position.xy * window.z;
    // where its water was a frame ago: back along the drift of the swell
    const float2 from = place - SeaDrift(swell.z) * last.w;
    // spread: the mean of the four neighbours a texel away, mixed in by the part of a frame (SeaSpreadPart)
    const float centre = LastEnergyAt(from);
    const float around = 0.25 * (LastEnergyAt(from + float2(window.z, 0.0)) + LastEnergyAt(from - float2(window.z, 0.0)) +
                                 LastEnergyAt(from + float2(0.0, window.z)) + LastEnergyAt(from - float2(0.0, window.z)));
    const float kept = lerp(centre, around, SeaSpreadPart(last.w)) * last.z;
    // the stamps of this frame at the texel's water, with its distance from the coast from the map (filtered; off the map its
    // last texels hold, which are open sea)
    float metres = SEA_COAST_REACH * 2.0; // no map: no coast
    if (coast.x > 0.0)
    {
        metres = shoreDistance.SampleLevel(linearClamp, (place - shore.xy) * shore.zw, 0.0) * coast.x;
    }
    const float stamps = SeaStamps(place.x, place.y, metres, swell.w, swell.x, swell.y, swell.z) * last.w;
    return kept + stamps + SeaStir(place.x - stir.x, place.y - stir.y, stir.z);
}
