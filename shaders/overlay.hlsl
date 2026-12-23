// overlay.hlsl - flat, see-through shapes, text and pictures over the finished picture (render/Overlay.cpp).
// Input:   the position is already in clip space (Overlay::Draw converts the pixels), the colour is linear with alpha.
// Colour:  the picture times the colour. Shapes and text have a white texel for a picture, so one shader draws all. The
//          picture is read through an sRGB view (linear light here) and the back buffer is written through one, so a
//          picture with a white colour reaches the screen with the bytes of its file; the blend state mixes by alpha.
// KEEP IN SYNC: struct OverlayVertex in src/render/OverlayBatch.h (2 + 4 + 2 floats = 32 bytes) and the input layout in
//          Overlay.cpp.
#include "common.hlsli"

Texture2D<float4> picture : register(t0);
SamplerState pictureSampler : register(s0); // between the pixels and between the mips, held at the edges

struct VSIn
{
    float2 position : POSITION;
    float4 color : COLOR;
    float2 uv : TEXCOORD;
};

struct VSOut
{
    float4 position : SV_Position;
    float4 color : COLOR;
    float2 uv : TEXCOORD;
};

VSOut VSMain(VSIn input)
{
    VSOut output;
    output.position = float4(input.position, 0.0, 1.0);
    output.color = input.color;
    output.uv = input.uv;
    return output;
}

float4 PSMain(VSOut input) : SV_Target
{
    return picture.Sample(pictureSampler, input.uv) * input.color;
}
