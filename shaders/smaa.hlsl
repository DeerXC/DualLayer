// smaa.hlsl - SMAA 1x over the finished picture (docs/DESIGN.md 12.1): the three passes of the reference SMAA
//            (third_party/smaa/SMAA.hlsl, Jimenez et al. 2012) set up for this game, drawn by render/Smaa.cpp.
// Why:     MSAA gives samples to the edges of triangles, and AAStep widens the cuts whose input changes smoothly;
//          a cut whose input itself jumps from one pixel to the next (the rim of a cloud against its body, lit against
//          shade) is still a stair of whole pixels. SMAA finds those stairs in the picture itself and blends each
//          pixel with the neighbour across the edge by the share of the pixel the true edge would cover.
// Passes:  1. VSEdges / PSEdges: luma edges of the gamma picture into an R8G8 target (r: an edge on the left of the
//             pixel, g: on its top); a pixel without one is discarded and keeps the cleared 0.
//          2. VSWeights / PSWeights: for each edge pixel the search along the edge to both ends (the search table) and
//             the shape of the ends; the area table gives the four blend weights (RGBA8).
//          3. VSBlend / PSBlend: each pixel mixed with its neighbours by those weights, into the screen.
// Setup:   SMAA_CUSTOM_SL with the HLSL 4.1 calls written out here: the reference's HLSL 4 block declares its two
//          samplers without a register, so the compiler would give each pass whichever slot it liked. Here linear is
//          s0 and point is s1. SMAA_PRESET_HIGH: threshold 0.1, 16 search steps, diagonals and corners.
// Slots:   b0 = SmaaFrame; t0 = the picture as gamma bytes (the edges), t1 = the edges, t2 = the area table,
//          t3 = the search table, t4 = the picture as linear colour (the blend), t5 = the weights.
// Colour:  the edges are found on the gamma bytes (as the reference asks: luma differences match what the eye sees);
//          the blend reads the picture through an sRGB view and writes through the screen's sRGB view, so the mix is
//          done in linear light.

cbuffer SmaaFrame : register(b0)
{
    float4 smaaMetrics; // 1 / width, 1 / height, width, height of the picture (pixels)
};

SamplerState LinearSampler : register(s0);
SamplerState PointSampler : register(s1);

#define SMAA_RT_METRICS smaaMetrics
#define SMAA_PRESET_HIGH
#define SMAA_CUSTOM_SL 1
#define SMAATexture2D(tex) Texture2D tex
#define SMAATexturePass2D(tex) tex
#define SMAASampleLevelZero(tex, coord) tex.SampleLevel(LinearSampler, coord, 0)
#define SMAASampleLevelZeroPoint(tex, coord) tex.SampleLevel(PointSampler, coord, 0)
#define SMAASampleLevelZeroOffset(tex, coord, offset) tex.SampleLevel(LinearSampler, coord, 0, offset)
#define SMAASample(tex, coord) tex.Sample(LinearSampler, coord)
#define SMAASamplePoint(tex, coord) tex.Sample(PointSampler, coord)
#define SMAASampleOffset(tex, coord, offset) tex.Sample(LinearSampler, coord, offset)
#define SMAA_FLATTEN [flatten]
#define SMAA_BRANCH [branch]
#define SMAAGather(tex, coord) tex.Gather(LinearSampler, coord, 0)

#include "../third_party/smaa/SMAA.hlsl"

Texture2D pictureGamma : register(t0);
Texture2D edgesTex : register(t1);
Texture2D areaTex : register(t2);
Texture2D searchTex : register(t3);
Texture2D pictureLinear : register(t4);
Texture2D blendTex : register(t5);

// One triangle over the screen from the vertex id (as ripple.hlsl VSMain): ids 0, 1, 2 give the uv (0, 0), (2, 0),
// (0, 2); the uv is 0 at the top left of the picture.
float4 FullScreen(uint id, out float2 uv)
{
    uv = float2((id << 1) & 2, id & 2);
    return float4(uv * float2(2.0, -2.0) + float2(-1.0, 1.0), 0.0, 1.0);
}

// ---- 1. the edges

struct EdgesOut
{
    float4 position : SV_Position;
    float2 uv : TEXCOORD0;
    float4 offset[3] : TEXCOORD1;
};

EdgesOut VSEdges(uint id : SV_VertexID)
{
    EdgesOut output;
    output.position = FullScreen(id, output.uv);
    SMAAEdgeDetectionVS(output.uv, output.offset);
    return output;
}

float4 PSEdges(EdgesOut input) : SV_Target
{
    return float4(SMAALumaEdgeDetectionPS(input.uv, input.offset, pictureGamma), 0.0, 0.0);
}

// ---- 2. the blend weights

struct WeightsOut
{
    float4 position : SV_Position;
    float2 uv : TEXCOORD0;
    float2 pixel : TEXCOORD1;
    float4 offset[3] : TEXCOORD2;
};

WeightsOut VSWeights(uint id : SV_VertexID)
{
    WeightsOut output;
    output.position = FullScreen(id, output.uv);
    SMAABlendingWeightCalculationVS(output.uv, output.pixel, output.offset);
    return output;
}

float4 PSWeights(WeightsOut input) : SV_Target
{
    // SMAA 1x: one sample a pixel, so the subsample indices are 0
    return SMAABlendingWeightCalculationPS(input.uv, input.pixel, input.offset, edgesTex, areaTex, searchTex, 0.0);
}

// ---- 3. the neighbourhood blending

struct BlendOut
{
    float4 position : SV_Position;
    float2 uv : TEXCOORD0;
    float4 offset : TEXCOORD1;
};

BlendOut VSBlend(uint id : SV_VertexID)
{
    BlendOut output;
    output.position = FullScreen(id, output.uv);
    SMAANeighborhoodBlendingVS(output.uv, output.offset);
    return output;
}

float4 PSBlend(BlendOut input) : SV_Target
{
    return SMAANeighborhoodBlendingPS(input.uv, input.offset, pictureLinear, blendTex);
}
