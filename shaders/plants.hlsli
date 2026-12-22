// plants.hlsli - the plants of the island (docs/DESIGN.md 6.13): a prototype drawn many times, each copy moved by its row of the instance stream (render/Plants.h).
// Stream:    slot 0 the corners of the prototype (PlantVertex), slot 1 one row for each plant (PlantInstance); render/ModelsPlants.cpp draws them.
// Object:    `color` the colour of the wood in the moment drawn, `params.x` the bit of the prop state drawn: a plant that is not in it is folded to a point.
// Light:     the steps of the town (scenelight.hlsli, lighting.hlsli), in one short function for the wood, the core and the cards. The normals of a card are those of the mass
//            it covers, so the light falls on the crown as on a few round masses; the alpha of the leaf picture only cuts the card's outline.
// Shadow:    a card stands off the mass it belongs to, so its own neighbours would shade it in specks. The point that is looked up in the shadow map is moved PLANT_CLEAR
//            metres out of the crown and toward the light: past the leaves round it, not past the next mass, the next tree or a wall.
// Needs:     scenelight.hlsli and atmosphere.hlsli first, cbuffer Object, sceneSampler (s1). KEEP IN SYNC: the two structs of src/render/Plants.h.
#ifndef DL_PLANTS_HLSLI
#define DL_PLANTS_HLSLI

Texture2D leafPicture : register(t21); // rgb: the value of a leaf, near 1; a: leaf over one half (its mips: render/Plants.h LeafMips)

#define PLANT_CLEAR 0.55 // UNITS: metres
#define CORE_VALUE 0.85  // the core is seen between the leaves: a step under them, never a hole
#define LEAF_THROUGH 0.16 // the part of the sun that comes through the leaves, whichever way they face: a crown has no black side
#define LEAF_SKY 1.0      // leaves that look up catch this much more of the sky: a crown in the shade keeps a lit top

struct VSPlantIn
{
    float3 position : POSITION;
    float3 normal : NORMAL;
    float2 picture : TEXCOORD0;
    float2 skyLeaf : TEXCOORD1; // x: the share of the sky it sees, y: 1 crown, 0 wood
    float4 place : PLACE;       // of the plant: its foot, its turn about Y
    float4 greenA : GREEN0;     // the colour of its leaves in A, its size
    float4 greenB : GREEN1;     // in B, the prop states it is in
};

struct VSPlantOut
{
    float4 position : SV_Position;
    float3 worldPosition : TEXCOORD0;
    float3 worldNormal : TEXCOORD1;
    float3 tone : TEXCOORD2;
    float2 skyLeaf : TEXCOORD3;
    float2 picture : TEXCOORD4;
};

// A vector of the prototype turned about Y as the plant stands.
float3 PlantTurn(float3 p, float yaw)
{
    const float c = cos(yaw);
    const float s = sin(yaw);
    return float3(p.x * c + p.z * s, p.y, -p.x * s + p.z * c);
}

VSPlantOut VSPlant(VSPlantIn input)
{
    VSPlantOut output;
    const bool shown = ((uint)(input.greenB.w + 0.5) & (uint)(params.x + 0.5)) != 0;
    const float size = shown ? input.greenA.w : 0.0;
    output.worldPosition = input.place.xyz + PlantTurn(input.position * size, input.place.w);
    output.worldNormal = PlantTurn(input.normal, input.place.w);
    output.position = mul(float4(output.worldPosition, 1.0), viewProjection);
    const float3 green = gradeMoment.x > 0.5 ? input.greenB.rgb : input.greenA.rgb;
    const bool core = input.picture.x < 0.0;
    output.tone = lerp(color.rgb, green * (core ? CORE_VALUE : 1.0), input.skyLeaf.y);
    output.skyLeaf = input.skyLeaf;
    output.picture = input.picture;
    return output;
}

// The light of a plant at a pixel, through the air. `ndlWidth`: the change of the cosine to the sun over a pixel (taken before any branch).
float3 PlantShade(VSPlantOut input, float3 albedo, float ndlWidth)
{
    const float3 p = input.worldPosition;
    const float3 n = normalize(input.worldNormal);
    const float3 l = normalize(toLight);
    const float3 v = normalize(eye - p);
    StyleParams style = Style();
    style.toonEdge = ndlWidth * (styleMisc.w > 0.0 ? styleMisc.w : 1.5);
    const float open = OcclusionSteps(input.skyLeaf.x, styleArt.y, styleArt.z, styleArt.w); // the shade in flat steps, as on a wall
    albedo = RainDarken(albedo, RainWetness(n.y, styleMore.z));
    const float3 skyLight = lerp(skyDown, skyUp, n.y * 0.5 + 0.5) * ambient * open * (1.0 + LEAF_SKY * input.skyLeaf.y * smoothstep(0.18, 0.30, n.y));
    float sun = 1.0;
    if (gradeParams.z < 0.5 || gradeParams.z > 1.5) // (the debug view 1 has no shadows)
    {
        const float3 clear = p + (n + l) * (PLANT_CLEAR * input.skyLeaf.y);
        sun = ShadowAt(clear, n, saturate(dot(n, l))) * CloudShade(p, l, time, style.cloud);
    }
    sun *= lerp(1.0, open, styleArt.x);
    const LampSum lamps = LampsAt(p, n, v, 0.0, 8.0);
    const float3 through = albedo * lightColor * (LEAF_THROUGH * sun * input.skyLeaf.y);
    const float3 shaded = through + StyleShade(albedo, n, l, v, skyLight, lightColor, sun, 0.0, 0.0, lamps.diffuse * open, float3(0.0, 0.0, 0.0), styleToon.w, style);
    return ThroughAir(shaded, p, 0.0, input.position.xy, style);
}

// The wood and the core.
float4 PSPlant(VSPlantOut input) : SV_Target
{
    const float ndlWidth = fwidth(saturate(dot(normalize(input.worldNormal), normalize(toLight))));
    return float4(PlantShade(input, input.tone, ndlWidth), gradeMoment.x);
}

// The cards: the share of the pixel's samples the leaf covers goes out in alpha (alpha-to-coverage, as CoverageOf in models.hlsl). Both sides of a card take the light
// of the front: its normal is the mass's, and the mass has one outside.
float4 PSLeaf(VSPlantOut input) : SV_Target
{
    const float4 leaf = leafPicture.Sample(sceneSampler, input.picture);
    const float ndlWidth = fwidth(saturate(dot(normalize(input.worldNormal), normalize(toLight))));
    // a card seen edge on is a blade of stretched leaves: the cut rises there and its leaves shrink to nothing (the card's true normal, from its own plane)
    const float3 plane = normalize(cross(ddx(input.worldPosition), ddy(input.worldPosition)));
    const float cut = lerp(1.05, 0.5, smoothstep(0.08, 0.30, abs(dot(plane, normalize(input.worldPosition - eye)))));
    const float covered = saturate((leaf.a - cut) / max(fwidth(leaf.a), 1.0e-4) + 0.5);
    clip(covered - 0.01); // a pixel with no leaf in it is not lit
    return float4(PlantShade(input, input.tone * leaf.rgb, ndlWidth), covered);
}

// The cards in the shadow map: the shape of the leaves.
void PSLeafShadow(VSPlantOut input)
{
    clip(leafPicture.Sample(sceneSampler, input.picture).a - 0.5);
}

#endif
