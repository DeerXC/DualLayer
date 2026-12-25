// overlay.hlsl - flat, see-through shapes, text and pictures over the finished picture (render/Overlay.cpp).
// Input:   the position is already in clip space (Overlay::Draw converts the pixels), the colour is linear with alpha.
// Colour:  PSMain, the pictures: the picture times the colour. The picture is read through an sRGB view (linear light here) and the
//          back buffer is written through one, so a picture with a white colour reaches the screen with the bytes of its file; the
//          blend state mixes by alpha.
// Text:    PSText, the shapes and the letters: the colour with the coverage of the letter in its alpha. The texture is the atlas of
//          tools/font/atlas.py, distances from the outline. A shape reads one full texel of it; so does everything while there is no
//          atlas and a white texel is bound. The coverage is a share of the pixel's light, and the blend is in linear light, so it
//          goes into the alpha as it is.
// KEEP IN SYNC: struct OverlayVertex in src/render/OverlayBatch.h (2 + 4 + 2 + 1 floats = 36 bytes) and the input layout in
//          Overlay.cpp.
#include "common.hlsli"

Texture2D<float4> picture : register(t0);
SamplerState pictureSampler : register(s0); // between the pixels and between the mips, held at the edges

static const float FIELD_TEXELS = 16.0; // texels from the value 0 to the value 1. KEEP IN SYNC: 2 * MARGIN of tools/font/atlas.py

struct VSIn
{
    float2 position : POSITION;
    float4 color : COLOR;
    float2 uv : TEXCOORD;
    float halo : HALO;
};

struct VSOut
{
    float4 position : SV_Position;
    float4 color : COLOR;
    float2 uv : TEXCOORD;
    float halo : HALO;
};

VSOut VSMain(VSIn input)
{
    VSOut output;
    output.position = float4(input.position, 0.0, 1.0);
    output.color = input.color;
    output.uv = input.uv;
    output.halo = input.halo;
    return output;
}

float4 PSMain(VSOut input) : SV_Target
{
    return picture.Sample(pictureSampler, input.uv) * input.color;
}

float4 PSText(VSOut input) : SV_Target
{
    float2 size;
    picture.GetDimensions(size.x, size.y);
    // atlas texels to a screen pixel: below 1 where a letter is drawn larger than its cell; 0 on a shape, whose place does not change
    const float texels = max(fwidth(input.uv.y) * size.y, 1e-4);
    // one mip level alone, the nearest: 48, 24 and 12 pixels are levels of their own, and a mix of two blurs the strokes
    const float inside = picture.SampleLevel(pictureSampler, input.uv, max(round(log2(texels)), 0.0)).r;
    // the edge is one screen pixel wide: from half a pixel outside the outline to half a pixel inside
    const float letter = saturate(0.5 + (inside - 0.5) * FIELD_TEXELS / texels);
    const float halo = smoothstep(0.0, 0.5, inside);
    return float4(input.color.rgb, input.color.a * lerp(letter, halo, input.halo));
}
