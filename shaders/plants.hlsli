// plants.hlsli - the plants of the island (docs/DESIGN.md 6.13): a prototype drawn many times, each copy moved by its row of the instance stream (render/Plants.h).
// Stream:    slot 0 the corners of the prototype (PlantVertex), slot 1 one row for each plant (PlantInstance); render/ModelsPlants.cpp draws them.
// Object:    `color` the colour of the wood in the moment drawn and in its w the height the crown begins at (metres at size 1), `params.x` the bit of the prop state drawn: a plant that is not in it is folded to a point; `params.y` the radius of the
//            prototype's crown (metres), `params.z` how pale the undersides of its leaves are (0 .. 1), -1 for a climber, `params.w` the prototype's height (metres).
// Flowers:   a card or a part of the core whose `leaf` is 2 or more takes the colour of the flowers in place of the green: masses of colour in the crown, no single petals.
// Storm:     after the storm (StormLook) the wind has torn the cards of a low draw (the part of `leaf` after the point): a card of leaves is gone, one of petals shows the green it stood on, so no
//            core lies bare. What bends and presses a crown is wind.hlsli's; a gust also turns leaves over (LeafTurned): an olive, whose leaves are pale underneath, flashes
//            silver as the gust goes through it. A card turns when the gust is strong enough for it and back as it falls, so nothing flickers.
// Light:     the steps of the town (scenelight.hlsli, lighting.hlsli), in one short function for the wood, the core and the cards. The normals of a card are those of the mass
//            it covers, so the light falls on the crown as on a few round masses; the alpha of the leaf picture only cuts the card's outline.
// Low sun:   seen against the light a crown would be one dark block. Two lights keep it in two bands: the sky is brightest over the horizon toward the sun and lights
//            that side of every crown, in the sun or not; and the outline lets light through, since the way to the sun through a round mass of radius R is
//            2 R (-n.l) long: short where the mass turns away from the sun, long in its middle (LeafBack). Rejected: the same extra light on the whole crown, which lifts
//            the dark inside with it.
// Shadow:    a card stands off the mass it belongs to, so its own neighbours would shade it in specks. The point that is looked up in the shadow map is moved PLANT_CLEAR
//            metres out of the crown and toward the light: past the leaves round it, not past the next mass, the next tree or a wall.
// Near:      between PLANT_WHOLE and PLANT_NEAR from the eye (FOLLOW_WHOLE and FOLLOW_NEAR behind the walking traveller) a plant fades, so a crown the camera backs into never fills the picture: the core first, then on the cards the cut of the
//            alpha rises and the leaves shrink away; the wood and the core have no alpha, so PSPlantNear gives their share of the pixel's samples, with a pattern over the pixels between
//            the few steps that four samples have. It is a shader of its own: with alpha-to-coverage on, the depth test comes after the shading. The shadow does not fade.
//            The core goes farther off than the leaves, by the way they stand before it, or it would show bare. The boughs in the crown go with the leaves: with
//            the core they went while the leaves stood, and the trunk ended in the air. The trunk
//            under it stands while the walker only passes a tree. Once the eye is in the crown (PlantOpen) all its wood and its core go together: wood without leaves
//            before the camera would read as a stump.
// Wind:      the corner is moved by wind.hlsli before it is drawn, in the picture and in the shadow map alike, by the time and the wind of the frame.
// Needs:     scenelight.hlsli, atmosphere.hlsli, surface.hlsli (StyleAt) and wind.hlsli first, cbuffer Object, sceneSampler (s1). KEEP IN SYNC: the two structs of src/render/Plants.h.
#ifndef DL_PLANTS_HLSLI
#define DL_PLANTS_HLSLI

Texture2D leafPicture : register(t21); // rgb: the value of a leaf, near 1; a: leaf over one half (its mips: render/Plants.h LeafMips)

#define TORN_LEAVES 0.10 // the part of the leaves the storm has taken
#define TORN_PETALS 0.55
#define TURNED 0.6       // the part of the cards a gust of the storm turns over
#define PALE_VALUE 1.7   // an underside to the leaf's own colour: this much lighter ...
#define PALE_GREY 0.6    // ... and this much greyer
#define TALL 4.0         // a crown this many times as high as its radius is a spindle (the cypress)
#define TIED_SWING 0.35  // a climber swings by this part of what a crown in the open does: a wall is behind it
#define PLANT_NEAR 0.8    // UNITS: metres from the eye: nearer than this nothing of a plant is drawn ...
#define PLANT_WHOLE 1.8   // ... and from here all of it
#define WOOD_NEAR 0.3     // the same two for wood the eye passes: it goes only just before the eye goes through it
#define WOOD_WHOLE 0.7
#define OPEN_EDGE 0.4     // UNITS: metres: the wood and the core go over this way into the crown
#define BOUGH_FROM 1.0    // UNITS: metres over the underside of the crown: from here a bough goes with the leaves, below it more and more as the trunk does
#define BOUGH_CORE 100.0  // a height no bough has: the core
#define CORE_NEAR 2.0     // the same two for the core
#define CORE_WHOLE 2.5
#define FOLLOW_NEAR 1.4   // the same four while the camera follows the traveller from 3 m behind (config [camera] view_distance): the leaves beside the path would cover
#define FOLLOW_WHOLE 2.6  // half of the picture. A set view keeps its leaves as it was composed
#define FOLLOW_CORE_NEAR 2.8
#define FOLLOW_CORE_WHOLE 3.4 // KEEP IN SYNC: render/Plants.h kPlantWhole
#define LEGS_DOWN 0.8     // UNITS: metres: the second hole stands this much under the first
#define PLANT_CLEAR 0.55 // UNITS: metres
#define TRUNK_STIFF 0.6   // the bare trunk is thick and stands still up to this part of the height of the crown's underside. At 0 the trunk of a street tree bent like rubber
#define CORE_DRAWN 0.18  // a gust of the storm presses the leaves together, and the core draws back under them by this part of the crown's radius, or its ball lies bare (at 0.10 it does). At 0.28 the balls part, and between them a black hole opens
#define CORE_VALUE 0.85  // the core is seen between the leaves: a step under them, never a hole
#define LEAF_THROUGH 0.16 // the part of the sun that comes through the leaves, whichever way they face: a crown has no black side
#define LEAF_SKY 1.0      // leaves that look up catch this much more of the sky: a crown in the shade keeps a lit top

#define LEAF_LOW float3(0.74, 0.70, 0.52) // LINEAR: the leaves of the lower mass of a crown, a part of its green: darker and warmer, so a crown stands on a dark foot before pale stone ...
#define LEAF_LOW_FROM 0.52 // ... whole where a leaf sees this much of the sky ...
#define LEAF_LOW_TO 0.80   // ... and gone where it sees this much
#define LEAF_FAR 0.70     // the side of a crown away from the sun has this part of the sky's light: the sky there is the darker half
#define LEAF_SIDE 0.42    // the sky over the horizon toward the sun: this part of its colour falls on the side of a crown that faces it ...
#define LEAF_SIDE_CUT 0.52 // ... from this cosine to that sky
#define LEAF_SIDE_HIGH 1.2 // the same two on a tall narrow crown (TALL) under a high sun, which only grazes its sides; the other crowns take their light on top
#define LEAF_SIDE_CUT_HIGH 0.22
#define LEAF_THIN 0.38    // a mass lets light through where its way to the sun is under this part of its width
#define LEAF_BACK 1.10    // the part of the sun that comes through there, seen straight against the light ...
#define LEAF_BACK_SKY 0.55 // ... and of the sky over the horizon
#define LEAF_WET 0.6      // the part of the sheen of the rain on a leaf that looks up
#define LEAF_STAIN 0.90   // light that goes through or grazes leaves takes this much more of their own hue

struct VSPlantIn
{
    float3 position : POSITION;
    float3 normal : NORMAL;
    float2 picture : TEXCOORD0;
    float2 skyLeaf : TEXCOORD1; // x: the share of the sky it sees, y: 0 wood, from 1 leaves, from 2 petals
    float3 middle : TEXCOORD2;  // of its card; the corner itself where it is of none
    float3 face : TEXCOORD3;    // the normal of its card's plane, unit; 0 where it is of none
    float4 place : PLACE;       // of the plant: its foot, its turn about Y
    float4 greenA : GREEN0;     // the colour of its leaves before the storm, its size
    float4 greenB : GREEN1;     // after the storm, the prop states it is in
    float3 petalA : PETAL0;     // the colour of its flowers before the storm
    float3 petalB : PETAL1;     // after it
};

struct VSPlantOut
{
    float4 position : SV_Position;
    float3 worldPosition : TEXCOORD0;
    float3 worldNormal : TEXCOORD1;
    float3 tone : TEXCOORD2;
    float2 skyLeaf : TEXCOORD3;
    float2 picture : TEXCOORD4;
    nointerpolation float open : TEXCOORD5; // 1: the eye is in the crown of this plant
    float bough : TEXCOORD6; // of the wood: its height over the underside of the crown, for a plant of size 1 (the trunk: below 0). BOUGH_CORE: the core
};

// A vector of the prototype turned about Y as the plant stands.
float3 PlantTurn(float3 p, float yaw)
{
    const float c = cos(yaw);
    const float s = sin(yaw);
    return float3(p.x * c + p.z * s, p.y, -p.x * s + p.z * c);
}

// How far the eye is into the crown of the plant at `foot`: 0 outside, 1 from OPEN_EDGE inside its side and its underside on.
float PlantOpen(float3 foot, float size)
{
    const float side = params.y * size - distance(eye.xz, foot.xz);
    const float under = eye.y - (foot.y + color.w * size);
    return saturate(min(side, under) / OPEN_EDGE);
}

// How far a card is turned over: each of a part TURNED of the cards, by its draw, at its own strength of the gust.
float LeafTurned(float draw, float wind)
{
    const float at = draw / (0.9 * TURNED); // (the draws go to 0.9, art/plants/look.py)
    return at < 1.0 ? smoothstep(0.5 * at, 0.5 * at + 0.5, WindStorm(wind)) : 0.0;
}

VSPlantOut VSPlant(VSPlantIn input)
{
    VSPlantOut output;
    const bool shown = ((uint)(input.greenB.w + 0.5) & (uint)(params.x + 0.5)) != 0;
    const bool night = StormLook();
    const bool petal = input.skyLeaf.y >= 2.0;
    const bool card = input.picture.x >= 0.0;
    const bool torn = night && card && frac(input.skyLeaf.y) < 0.9 * (petal ? TORN_PETALS : TORN_LEAVES);
    const float size = shown && !(torn && !petal) ? input.greenA.w : 0.0;
    const float crown = min(input.skyLeaf.y, 1.0);
    output.worldNormal = PlantTurn(input.normal, input.place.w); // (as it stands in still air: the light of a crown does not flicker with its sway)
    const float3 rest = PlantTurn(input.position * size, input.place.w); // from the foot, in still air
    const float heading = waterGlow.z;
    const float wind = WindAt(input.place.x, input.place.z, time, heading, gradeMoment.y);
    const float phase = WindPhase(input.place.x, input.place.z);
    const float3 middle = PlantTurn(input.middle * size, input.place.w);
    const float there = crown > 0.0 ? WindAt(input.place.x + middle.x, input.place.z + middle.z, time, heading, gradeMoment.y) : wind; // at the bough
    const float whole = card ? WindWhole(there) : 0.0;
    const float stiff = TRUNK_STIFF * max(color.w, 0.0) * input.greenA.w;
    const float2 curve = WindCurve(wind, time, phase, params.w * input.greenA.w, stiff);
    float3 p = params.z < 0.0 ? rest + WindSwing(rest + float3(0.0, 1.5, 0.0), heading, wind, time, phase) * (TIED_SWING * crown)
                              : WindTrunk(WindPress(rest, heading, there), heading, curve, stiff)
                                + (WindSwing(rest, heading, wind, time, phase) + WindBranch(rest, heading, there, time, phase)) * crown;
    if (card)
    {
        p += output.worldNormal * WindFlutter(rest, wind, time, phase, distance(eye, input.place.xyz + rest));
        if (whole > 0.0 && params.z >= 0.0)
        {
            const float3 blown = WindCard(middle, rest - middle, PlantTurn(input.face, input.place.w), input.place.xyz + middle - eye, heading, wind, there, curve, stiff, time, phase);
            p = lerp(p, blown, whole);
        }
    }
    else if (params.z >= 0.0)
    {
        p -= output.worldNormal * (CORE_DRAWN * params.y * size * crown * WindStorm(there)); // (wood has crown 0)
    }
    output.worldPosition = input.place.xyz + p;
    output.position = mul(float4(output.worldPosition, 1.0), viewProjection);
    float3 green = night ? input.greenB.rgb : input.greenA.rgb;
    if (card)
    {
        const float3 pale = lerp(green, dot(green, float3(0.2126, 0.7152, 0.0722)).xxx, PALE_GREY) * PALE_VALUE;
        green = lerp(green, pale, max(params.z, 0.0) * LeafTurned(0.9 - frac(input.skyLeaf.y), wind));
    }
    const float3 flower = night ? (card && !torn ? input.petalB : green) : input.petalA;
    output.tone = lerp(color.rgb, (petal ? flower : green) * (card ? 1.0 : CORE_VALUE), crown);
    output.skyLeaf = float2(input.skyLeaf.x, crown);
    output.picture = input.picture;
    output.open = PlantOpen(input.place.xyz, input.greenA.w);
    output.bough = crown > 0.0 ? BOUGH_CORE : input.position.y - color.w;
    return output;
}

// The light a crown takes from the side of a low sun, before its colour: the sky over the horizon there on the side that faces it, and what comes through the thin outline,
// the more the straighter the eye looks at the sun. The sun's own part is asked of the shadow map past the whole crown (`params.y`: its radius), or the crown would
// stand in its own shadow. `side`: the cosine to the sun, `width`: its change over a pixel.
float3 LeafBack(float3 p, float3 n, float3 l, float3 v, float side, float width)
{
    const float3 glow = normalize(float3(l.x, 0.35, l.z)); // the middle of the bright part of the sky
    const float high = smoothstep(0.5, 0.9, l.y);
    const float facing = lerp(LEAF_SIDE, LEAF_SIDE_HIGH * (params.z >= 0.0 && params.w > TALL * params.y ? 1.0 : 0.0), high) * AAStep(lerp(LEAF_SIDE_CUT, LEAF_SIDE_CUT_HIGH, high), dot(n, glow), width);
    const float against = saturate(0.5 - 0.5 * dot(v, glow));
    const float through = AAStep(-LEAF_THIN, side, width) * against * against * (1.0 - high); // (no light comes from behind under a high sun)
    const float sun = through > 0.0 ? MoonReach(p + l * (2.0 * params.y)) * CloudShade(p, l, time, styleLight.x) : 0.0;
    return fogColor * (facing + LEAF_BACK_SKY * through) + lightColor * (LEAF_BACK * through * sun);
}

// The light of a plant at a pixel, through the air. `ndlWidth`: the change of the cosine to the sun over a pixel (taken before any branch).
float3 PlantShade(VSPlantOut input, float3 albedo, float ndlWidth)
{
    const float3 p = input.worldPosition;
    const float3 n = normalize(input.worldNormal);
    const float3 l = normalize(toLight);
    const float3 v = normalize(eye - p);
    const StyleParams style = StyleAt(ndlWidth);
    const float open = OcclusionSteps(input.skyLeaf.x, styleArt.y, styleArt.z, styleArt.w); // the shade in flat steps, as on a wall
    const float wetness = RainWetness(n.y, styleMore.z);
    albedo = RainDarken(albedo, wetness);
    albedo *= lerp(float3(1.0, 1.0, 1.0), LEAF_LOW, input.skyLeaf.y * (1.0 - smoothstep(LEAF_LOW_FROM, LEAF_LOW_TO, input.skyLeaf.x)));
    float3 skyLight = lerp(skyDown, skyUp, n.y * 0.5 + 0.5) * ambient * open * (1.0 + LEAF_SKY * input.skyLeaf.y * smoothstep(0.18, 0.30, n.y));
    float sun = 1.0;
    if (gradeParams.z < 0.5 || gradeParams.z > 1.5) // (the debug view 1 has no shadows)
    {
        const float3 clear = p + (n + l) * (PLANT_CLEAR * input.skyLeaf.y);
        sun = ShadowAt(clear, n, saturate(dot(n, l))) * CloudShade(p, l, time, style.cloud);
    }
    sun *= lerp(1.0, open, styleArt.x);
    const LampSum lamps = LampsAt(p, n, v, albedo, 0.0, 8.0);
    float3 through = lightColor * (LEAF_THROUGH * sun);
    if (input.skyLeaf.y > 0.5)
    {
        const float3 hue = albedo / max(max(albedo.r, albedo.g), max(albedo.b, 1.0e-4));
        through += LeafBack(p, n, l, v, dot(n, l), style.toonEdge) * lerp(float3(1.0, 1.0, 1.0), hue, LEAF_STAIN) * open;
        skyLight *= lerp(LEAF_FAR, 1.0, AAStep(-0.05, dot(n, normalize(float3(l.x, 0.0, l.z))), style.toonEdge));
    }
    through *= albedo * input.skyLeaf.y;
    through += RainReflect(skyZenith.rgb * open, wetness) * (LEAF_WET * input.skyLeaf.y);
    const float3 shaded = through + StyleShade(albedo, n, l, v, skyLight, lightColor, sun, 0.0, 0.0, lamps.diffuse * open, float3(0.0, 0.0, 0.0), styleToon.w, style);
    return ThroughAir(shaded, p, 0.0, input.position.xy, style);
}

// The wood and the core.
float4 PSPlant(VSPlantOut input) : SV_Target
{
    const float ndlWidth = fwidth(dot(normalize(input.worldNormal), normalize(toLight)));
    return float4(PlantShade(input, input.tone, ndlWidth), gradeMoment.x);
}

// How much of a plant between the eye and the traveller is left (seethrough.hlsli); in a view that does not follow them all of it. The hole of the
// town begins at the waist, for a table may hide her legs; leaves may not, so a second one stands under it, down to the shins.
float PlantLeft(float3 p)
{
    if (seaEnergy.w <= 0.0)
    {
        return 1.0;
    }
    const float3 toEye = normalize(eye - p);
    return 1.0 - max(SeeThrough(p, toEye, eye, contact.xyz, 0.0), SeeThrough(p, toEye, eye, contact.xyz - float3(0.0, LEGS_DOWN, 0.0), 0.0));
}

// Whether the camera follows the traveller (Models::SeesThrough): 1, or 0 in a set view.
float Follows()
{
    return seaEnergy.w > 0.0 ? 1.0 : 0.0;
}

// How much of a plant is drawn at a pixel: 0 at the eye, 1 from PLANT_WHOLE on (FOLLOW_WHOLE while the camera follows her).
float PlantNear(float3 p)
{
    const float follows = Follows();
    return smoothstep(lerp(PLANT_NEAR, FOLLOW_NEAR, follows), lerp(PLANT_WHOLE, FOLLOW_WHOLE, follows), distance(p, eye)) * PlantLeft(p);
}

// The wood and the core of the plants beside the eye, or between it and the traveller.
float4 PSPlantNear(VSPlantOut input, out uint samples : SV_Coverage) : SV_Target
{
    const float ndlWidth = fwidth(dot(normalize(input.worldNormal), normalize(toLight)));
    const float metres = distance(input.worldPosition, eye);
    const float trunk = smoothstep(WOOD_NEAR, WOOD_WHOLE, metres);
    const float core = smoothstep(lerp(CORE_NEAR, FOLLOW_CORE_NEAR, Follows()), lerp(CORE_WHOLE, FOLLOW_CORE_WHOLE, Follows()), metres);
    const float whole = input.bough >= 0.5 * BOUGH_CORE ? core : lerp(trunk, min(trunk, PlantNear(input.worldPosition)), smoothstep(0.0, BOUGH_FROM, input.bough));
    samples = SamplesLeft(whole * (1.0 - input.open) * PlantLeft(input.worldPosition), input.position.xy);
    return float4(PlantShade(input, input.tone, ndlWidth), gradeMoment.x);
}

// The cards: the share of the pixel's samples the leaf covers goes out in alpha (alpha-to-coverage, as CoverageOf in models.hlsl). Both sides of a card take the light
// of the front: its normal is the mass's, and the mass has one outside.
float4 PSLeaf(VSPlantOut input) : SV_Target
{
    const float4 leaf = leafPicture.Sample(sceneSampler, input.picture);
    const float ndlWidth = fwidth(dot(normalize(input.worldNormal), normalize(toLight)));
    // a card seen edge on is a blade of stretched leaves: the cut rises there and its leaves shrink to nothing (the card's true normal, from its own plane)
    const float3 plane = normalize(cross(ddx(input.worldPosition), ddy(input.worldPosition)));
    // beside the eye the cut goes past 1, and what is left there, the steep edges of the leaves as dotted lines, goes with `left`
    const float near = PlantNear(input.worldPosition);
    const float left = smoothstep(0.52, 0.64, near);
    const float cut = lerp(1.05, 0.5, smoothstep(0.12, 0.36, abs(dot(plane, normalize(input.worldPosition - eye))))) + 1.1 * (1.0 - near);
    const float covered = saturate((leaf.a - cut) / max(fwidth(leaf.a), 1.0e-4) + 0.5) * left;
    clip(covered - 0.01); // a pixel with no leaf in it is not lit
    return float4(PlantShade(input, input.tone * leaf.rgb, ndlWidth), covered);
}

// The cards in the shadow map: the shape of the leaves.
void PSLeafShadow(VSPlantOut input)
{
    clip(leafPicture.Sample(sceneSampler, input.picture).a - 0.5);
}

#endif
