// ground.hlsli - the colour of the terrain from the map of the kinds of ground (docs/DESIGN.md 7.13): cbuffer Ground (b6) and the
//                map (t7) that render/ModelsMeshes.cpp SetGround writes (render/GroundMap.h), read four texels at a time (GroundAround)
//                and moved by a brush of noise (GroundAlbedo), with a slow drift of value, a shade at the foot of rock and walls and a
//                dark edge to an earth way; and the rock's own look (RockAlbedo, knobs.x -2, kMatRock). Part of shaders/models.hlsl, which includes it; PSMain calls
//                GroundAlbedo for the terrain (knobs.x -1, scene/SceneData.h kMatGround).
// KEEP IN SYNC:  cbuffer Ground with struct GroundConstants in src/render/ModelsInternal.h (field for field, 368 bytes).
// Needs:         shaders/lighting.hlsli (CloudNoise) and shaders/frame.hlsli (gradeMoment) first.
#ifndef DL_GROUND_HLSLI
#define DL_GROUND_HLSLI

cbuffer Ground : register(b6)
{
    float4 groundColour[20]; // [moment * 10 + kind]: rgb the linear colour (the 8 kinds, then the grass high and the scrub); w unused
    float4 groundPlace;      // x0, z0 of the map, 1 / texel, texel (metres)
    float4 groundSize;       // nx, nz (texels), the width of the blend across an edge, the size of the lumps of the brush's noise (metres)
    float4 groundSlow;       // the height where the grass greys from, to, the size of a patch of scrub (metres), its share
};
Texture2D<uint2> groundMap : register(t7); // a texel: x its kind, y how far the brush may move an edge there (centimetres)

#define GROUND_KINDS 8
#define GROUND_GRASS 0
#define GROUND_GRASS_HIGH 8
#define GROUND_SCRUB 9
#define GROUND_ROCK 1
#define GROUND_WALL 2
#define GROUND_EARTH 4

// The texel (i, j) of the map (row 0 the south row), clamped to the map.
uint2 GroundTexel(int2 ij)
{
    return groundMap.Load(int3(clamp(ij, int2(0, 0), int2(groundSize.xy) - 1), 0));
}

// The four texels round the point p (x, z), each with its bilinear weight: the brush there in metres (their weighted mean),
// and the two kinds that weigh most, with their weights. The kinds are weighed one by one instead of filtering the texture:
// the mean of kind 2 and kind 4 would be kind 3, which is not there.
void GroundAround(float2 p, out float brush, out uint first, out float firstWeight, out uint second, out float secondWeight)
{
    const float2 t = (p - groundPlace.xy) * groundPlace.z - 0.5; // in texels, 0 at the centre of the first
    const int2 i = (int2)floor(t);
    const float2 f = t - floor(t);
    const uint2 texel[4] = {GroundTexel(i), GroundTexel(i + int2(1, 0)), GroundTexel(i + int2(0, 1)), GroundTexel(i + int2(1, 1))};
    const float w[4] = {(1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y};
    float weight[GROUND_KINDS] = {0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0};
    brush = 0.0;
    [unroll] for (int k = 0; k < 4; ++k)
    {
        weight[texel[k].x] += w[k];
        brush += w[k] * 0.01 * (float)texel[k].y;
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

// The colour of a kind at a point in `moment` (0 A, 1 B). Only the grass changes, and slowly: warm low and greyer high (by
// the height), with patches of scrub of about 10 m; nothing changes from cell to cell.
float3 GroundKindColour(uint kind, float3 position, uint moment)
{
    const uint base = moment * 10;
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

// The slow drift of the ground's value: two sizes of smooth noise (about 14 m and 5 m), so a field of one kind is not one flat
// colour from end to end. Value only, and slow: nothing changes from cell to cell (7.13).
float GroundDrift(float3 position)
{
    const float2 a = position.xz / 14.0;
    const float2 b = position.xz / 5.0;
    const float n = 0.6 * CloudNoise(a.x + 3.1, a.y + 7.7) + 0.4 * CloudNoise(b.x + 31.0, b.y + 13.0);
    return lerp(0.70, 1.16, smoothstep(0.25, 0.75, n));
}

// How much rock or wall stands near the point p (x, z): 0 none .. 1 all round, from eight texels of the map at 0.5 m and
// 1.0 m. The ground is darker there: the shade and the dirt at the foot of what stands on it.
float GroundContact(float2 p)
{
    static const float2 kRing[8] = {float2(1.0, 0.0), float2(-1.0, 0.0), float2(0.0, 1.0),  float2(0.0, -1.0),
                                    float2(0.7, 0.7), float2(-0.7, 0.7), float2(0.7, -0.7), float2(-0.7, -0.7)};
    float near = 0.0;
    [unroll] for (int k = 0; k < 8; ++k)
    {
        const float reach = (k < 4) ? 0.6 : 1.4;
        const float2 t = (p + kRing[k] * reach - groundPlace.xy) * groundPlace.z;
        const uint kind = GroundTexel((int2)floor(t)).x;
        near += (kind == GROUND_ROCK || kind == GROUND_WALL) ? 0.125 : 0.0;
    }
    return near;
}

// The colour of the ground at a point (DESIGN 7.13, edges like a brush): the point is moved by smooth noise in world space,
// as far as the brush there, and the map is read where it lands; the edge is where the two heaviest kinds weigh the same,
// a crisp blend `groundSize.z` wide (or a pixel, `pixel` metres, when that is wider: no stair-step of pixels).
float3 GroundAlbedo(float3 position, float pixel)
{
    const uint moment = gradeMoment.x > 0.5 ? 1 : 0;
    float brush;
    uint first, second;
    float firstWeight, secondWeight;
    GroundAround(position.xz, brush, first, firstWeight, second, secondWeight);
    // two sizes of lumps, the second a third of the first and half as strong: -1 .. 1 on each axis
    const float2 n = position.xz / groundSize.w;
    const float2 wobble = float2(CloudNoise(n.x, n.y) + 0.5 * CloudNoise(n.x * 3.0 + 5.2, n.y * 3.0 + 1.3),
                                 CloudNoise(n.x + 41.7, n.y + 12.9) + 0.5 * CloudNoise(n.x * 3.0 + 23.1, n.y * 3.0 + 7.7)) /
                              1.5 * 2.0 - 1.0;
    float unused;
    GroundAround(position.xz + wobble * brush, unused, first, firstWeight, second, secondWeight);
    // across a straight edge the difference of the two weights grows by 2 over one texel, so half of it times the texel is
    // the distance to the edge in metres (0 on it)
    const float distance = 0.5 * (firstWeight - secondWeight) * groundPlace.w;
    const float t = saturate(0.5 + distance / max(groundSize.z, pixel));
    float3 colour = lerp(GroundKindColour(second, position, moment), GroundKindColour(first, position, moment), t);
    colour *= GroundDrift(position);
    const bool standing = first == GROUND_ROCK || first == GROUND_WALL;
    const float shade = moment == 0 ? 0.62 : 0.42; // (less in B: its light is already low)
    colour *= 1.0 - shade * (standing ? 0.0 : GroundContact(position.xz));
    // a way of earth is worn pale along its middle and dark along its edge, where feet do not go and the damp stays
    const bool path = (first == GROUND_EARTH) != (second == GROUND_EARTH) && secondWeight > 0.0;
    colour *= 1.0 - (path ? 0.36 * saturate(1.0 - distance / 0.5) : 0.0);
    return colour;
}

// The rock's own look over its colour (the beds' tone, parts/beds.py): streaks down its faces where the rain runs (noise long
// in height, short along the face), the damp dark of the foot within reach of the sea's spray, and the grass that laps over
// what looks up (a ledge, the top of a bed).
float3 RockAlbedo(float3 albedo, float3 position, float3 n)
{
    const float along = position.x * 0.8 + position.z * 0.6;
    const float streak = CloudNoise(along * 1.6, position.y * 0.16) * 0.6 + CloudNoise(along * 4.1 + 9.0, position.y * 0.33 + 4.0) * 0.4;
    const float face = saturate(1.3 - n.y * 1.3);
    albedo *= lerp(1.0, lerp(0.52, 1.14, smoothstep(0.3, 0.7, streak)), face);
    albedo *= lerp(0.5, 1.0, smoothstep(0.3, 5.0, position.y));
    const uint moment = gradeMoment.x > 0.5 ? 1 : 0;
    const float lap = smoothstep(0.5, 0.75, n.y) * smoothstep(0.15, 0.4, CloudNoise(position.x * 0.9 + 5.0, position.z * 0.9 + 2.0));
    return lerp(albedo, groundColour[moment * 10 + GROUND_GRASS].rgb * GroundDrift(position), lap * 0.85);
}


#endif
