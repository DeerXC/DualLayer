// ground.hlsli - the colour of the terrain from the map of the kinds of ground (docs/DESIGN.md 7.13): cbuffer Ground (b6) and the
//                map (t7) that render/ModelsMeshes.cpp SetGround writes (render/GroundMap.h), read four texels at a time (GroundAround)
//                and moved by a brush of noise (GroundAlbedo). Part of shaders/models.hlsl, which includes it; PSMain calls
//                GroundAlbedo for the terrain (knobs.x -1, scene/SceneData.h kMatGround).
// KEEP IN SYNC:  cbuffer Ground with struct GroundConstants in src/render/ModelsInternal.h (field for field, 400 bytes).
// Needs:         groundmarks.hlsli, shaders/lighting.hlsli (CloudNoise) and shaders/frame.hlsli (StormLook) first.
#ifndef DL_GROUND_HLSLI
#define DL_GROUND_HLSLI

#include "squarepaving.hlsli" // the rings of slabs of the church square (SquarePaving)

cbuffer Ground : register(b6)
{
    float4 groundColour[22]; // [moment * 11 + kind]: rgb the linear colour (the 9 kinds, then the grass high and the scrub); w unused
    float4 groundPlace;      // x0, z0 of the map, 1 / texel, texel (metres)
    float4 groundSize;       // nx, nz (texels), the width of the blend across an edge, the size of the lumps of the brush's noise (metres)
    float4 groundSlow;       // the height where the grass greys from, to, the size of a patch of scrub (metres), its share
};
Texture2D<uint2> groundMap : register(t7); // a texel: x its kind, y how far the brush may move an edge there (centimetres), and GROUND_WORN more in the worn middle of a way

#define GROUND_KINDS 9
#define GROUND_WORN 128 // KEEP IN SYNC: tools/map/island/land.py GROUND worn flag
#define GROUND_GRASS 0
#define GRASS_GUST 0.32 // the grass is this much lighter in the middle of a gust than in a lull. TUNE: 0.25 .. 0.45
#define GRASS_GUST_FAR 1.0 // ... and over GRASS_FAR_FROM .. GRASS_FAR_TO metres from the eye this much: there no blade is seen to bend, and the light alone tells
#define GRASS_FAR_FROM 8.0
#define GRASS_FAR_TO 22.0
#define GRASS_CALM 0.17 // the mean of the streaks: the light of a meadow stays what it is without wind
#define GROUND_ROCK 1
#define GROUND_SAND 3
#define GROUND_EARTH 4
#define GROUND_PAVING 5
#define GROUND_QUAY 7
#define GROUND_LANE 8
#define GROUND_GRASS_HIGH 9
#define GROUND_SCRUB 10

// The texel (i, j) of the map (row 0 the south row), clamped to the map.
uint2 GroundTexel(int2 ij)
{
    return groundMap.Load(int3(clamp(ij, int2(0, 0), int2(groundSize.xy) - 1), 0));
}

// The four texels round the point p (x, z), each with its bilinear weight: the brush there in metres (their weighted mean), the share of the worn middle of a way,
// and the two kinds that weigh most, with their weights. The kinds are weighed one by one instead of filtering the texture:
// the mean of kind 2 and kind 4 would be kind 3, which is not there.
void GroundAround(float2 p, out float brush, out float worn, out uint first, out float firstWeight, out uint second, out float secondWeight)
{
    const float2 t = (p - groundPlace.xy) * groundPlace.z - 0.5; // in texels, 0 at the centre of the first
    const int2 i = (int2)floor(t);
    const float2 f = t - floor(t);
    const uint2 texel[4] = {GroundTexel(i), GroundTexel(i + int2(1, 0)), GroundTexel(i + int2(0, 1)), GroundTexel(i + int2(1, 1))};
    const float w[4] = {(1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y};
    float weight[GROUND_KINDS] = {0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0};
    brush = 0.0;
    worn = 0.0;
    [unroll] for (int k = 0; k < 4; ++k)
    {
        weight[texel[k].x] += w[k];
        brush += w[k] * 0.01 * (float)(texel[k].y % GROUND_WORN);
        worn += texel[k].y >= GROUND_WORN ? w[k] : 0.0;
    }
    first = 0;
    firstWeight = -1.0;
    second = 0;
    secondWeight = -1.0;
    [unroll] for (uint n = 0; n < GROUND_KINDS; ++n)
    {
        if (weight[n] > firstWeight)
        {
            second = first;
            secondWeight = firstWeight;
            first = n;
            firstWeight = weight[n];
        }
        else if (weight[n] > secondWeight)
        {
            second = n;
            secondWeight = weight[n];
        }
    }
}

// The colour of a kind at a point in `moment` (0 before the storm, 1 after it: StormLook). Only the grass changes, and slowly: warm low and greyer high (by
// the height), with patches of scrub of about 10 m; nothing changes from cell to cell.
float3 GroundKindColour(uint kind, float3 position, uint moment)
{
    const uint base = moment * 11;
    float3 colour = groundColour[base + kind].rgb;
    if (kind == GROUND_GRASS)
    {
        colour = lerp(colour, groundColour[base + GROUND_GRASS_HIGH].rgb, smoothstep(groundSlow.x, groundSlow.y, position.y));
        const float2 s = position.xz / groundSlow.z;
        const float patch = 0.65 * CloudNoise(s.x, s.y) + 0.35 * CloudNoise(s.x * 2.0 + 17.0, s.y * 2.0 + 31.0);
        colour = lerp(colour, groundColour[base + GROUND_SCRUB].rgb, smoothstep(0.3, 0.7, patch) * groundSlow.w);
    }
    return colour;
}

// The two kinds at a point and how far it lies inside the first, in metres (0 on the edge between them), with the edge drawn like a brush (DESIGN 7.13): the point
// is moved by smooth noise in world space, as far as the brush there, and the map is read where it lands; the edge is where the two heaviest kinds weigh the same.
// `worn`: the share of the worn middle of a way at the point.
float GroundKinds(float3 position, out float worn, out uint first, out uint second)
{
    float brush;
    float firstWeight, secondWeight;
    GroundAround(position.xz, brush, worn, first, firstWeight, second, secondWeight);
    // two sizes of lumps, the second a third of the first and half as strong: -1 .. 1 on each axis
    const float2 n = position.xz / groundSize.w;
    const float2 wobble = float2(CloudNoise(n.x, n.y) + 0.5 * CloudNoise(n.x * 3.0 + 5.2, n.y * 3.0 + 1.3),
                                 CloudNoise(n.x + 41.7, n.y + 12.9) + 0.5 * CloudNoise(n.x * 3.0 + 23.1, n.y * 3.0 + 7.7)) /
                              1.5 * 2.0 - 1.0;
    float unused;
    GroundAround(position.xz + wobble * brush, unused, worn, first, firstWeight, second, secondWeight);
    // across a straight edge the difference of the two weights grows by 2 over one texel, so half of it times the texel is
    // the distance to the edge in metres (0 on it)
    return 0.5 * (firstWeight - secondWeight) * groundPlace.w;
}

// How far a point lies inside the grass, in metres; under 0 it lies out on earth or sand beside it, and far under 0 anywhere else.
float GroundGrass(float3 position)
{
    float worn;
    uint first, second;
    const float inside = GroundKinds(position, worn, first, second);
    const bool soft = second == GROUND_GRASS && (first == GROUND_EARTH || first == GROUND_SAND);
    return first == GROUND_GRASS ? inside : (soft ? -inside : -1000.0);
}

// How much lighter or darker the grass at a point is for the gust on it, about 1: blades that are pressed over show their flat side to the sky. The ground takes it as the
// blades do (grass.hlsli), as far off it is the grass.
float GrassGust(float3 position)
{
    const float gust = WindStreaks(position.x, position.z, time, waterGlow.z);
    const float share = lerp(GRASS_GUST, GRASS_GUST_FAR, smoothstep(GRASS_FAR_FROM, GRASS_FAR_TO, distance(position, eye.xyz)));
    return 1.0 + share * (gust - GRASS_CALM) * smoothstep(0.1, 0.3, gradeMoment.y);
}

// The colour of the ground at a point: a crisp blend of its two kinds `groundSize.z` wide (or a pixel, when that is wider: no stair-step of pixels).
// `footprint`: the change of the place (x, z) over a pixel. On the church square its rings of slabs are drawn; joint: the share of the pixel in
// their joints; rock: the share of the kind rock; paved: that of the paving, whose stones are worn smooth.
float3 GroundAlbedo(float3 position, float2 footprint, out float joint, out float rock, out float paved)
{
    const uint moment = StormLook() ? 1 : 0;
    float worn;
    uint first, second;
    const float inside = GroundKinds(position, worn, first, second);
    const float t = saturate(0.5 + inside / max(groundSize.z, length(footprint)));
    float3 colour = lerp(GroundKindColour(second, position, moment), GroundKindColour(first, position, moment), t);
    const float grass = first == GROUND_GRASS ? t : (second == GROUND_GRASS ? 1.0 - t : 0.0);
    [branch] if (grass > 0.0)
    {
        colour *= lerp(1.0, GrassGust(position), grass);
    }
    const bool bare = first == GROUND_EARTH || first == GROUND_SAND || first == GROUND_LANE;
    [branch] if (bare)
    {
        const GroundMark mark = EarthMarks(position.x, position.z, second == GROUND_GRASS ? inside : 1.0, max(footprint.x, footprint.y));
        const float3 marked = lerp(colour, dot(colour, float3(0.2126, 0.7152, 0.0722)), mark.grey) * mark.tone;
        colour = lerp(colour, marked, t);
    }
    else
    {
        colour *= 1.0 + 0.5 * GroundTones(position.x, position.z, max(footprint.x, footprint.y));
    }
    colour *= 1.0 + EARTH_WORN_TONE * GroundWorn(position.x, position.z, worn, max(footprint.x, footprint.y));
    rock = first == GROUND_ROCK ? t : (second == GROUND_ROCK ? 1.0 - t : 0.0);
    paved = first == GROUND_PAVING ? t : (second == GROUND_PAVING ? 1.0 - t : 0.0);
    joint = 0.0;
    float tone = 1.0;
    const float2 square = abs(position.xz - float2(SQUARE_X, SQUARE_Z));
    [branch] if (max(square.x, square.y) < SQUARE_REACH)
    {
        const float2 rings = SquarePaving(position.x, position.y, position.z, footprint.x, footprint.y);
        tone = lerp(1.0, rings.x, paved);
        const float stone = paved * SquareStone(position.x, position.y, position.z, max(footprint.x, footprint.y));
        const float grey = dot(colour, float3(0.2126, 0.7152, 0.0722));
        colour = lerp(colour, SQUARE_LIFT * lerp(colour, grey, SQUARE_PALE), stone);
        joint = paved * rings.y;
    }
    return colour * tone;
}

#endif
