// character_pass.hlsli - the skinned characters (render/SkinModel.h, render/ModelsSkinned.cpp): the joint palette, the
// skinned vertex, the MToon light of a figure (docs/DESIGN.md 6.7) and the outline the game draws round it. Included
// by models.hlsl after the materials: it reads cbuffer Material (BaseColour, faceSphere), the frame, the shadow, the
// lamps and the fog as every model does. The formulas are in character.hlsli (tested as C++ by tests/test_mtoon.cpp).
// Slots:  b5 Joints (VS, and PS for the share seen) with the run of cloth, t15 the cloth's places and normals (VS), b7 Toon (VS and PS: one material's MToon values, render/CharacterLook.h ToonConstants),
//         t8 .. t12 its textures (t12 in the VS too) and t14 the mask (the tights' on the body, the drawn shade on the face), sampled with the colours' sampler s3. A
//         missing texture is a white texel; the constants then say "none" (a matcap colour of 0, a normal scale of 0,
//         no tights).
// Passes: the picture draws a part with VSSkinned and PSCharacter (an MToon material) or PSTextured (a plain one);
//         then, for the parts the game outlines, VSOutline and PSOutline with the front faces culled (an inverted
//         hull). The shadow pass draws VSSkinned alone, or with PSCutoutShadow for a cutout material, and no outline.
// KEEP IN SYNC: cbuffer Toon with struct ToonConstants in src/render/CharacterLook.h (192 bytes); VSSkinnedIn with
//         struct SkinnedVertex in src/render/SkinModel.h and the skinned input layout in src/render/ModelsShaders.cpp.
#include "character.hlsli"
#include "wet.hlsli"

// The joint palette: the skinning matrix of every joint of the model being drawn (render/SkinModel.h SkinMatrices),
// 256 at most (kMaxJoints). row_major float3x4: three registers a joint, each a row of the matrix written for column
// vectors (p' = M p); the fourth row of an affine matrix is always (0, 0, 0, 1), so it is not sent. 256 x 48 bytes =
// 12 KB, well inside the 64 KB of a constant buffer.
// After it the run of vertices a cloth moves (the skirt, render/Skirt.h): x its first vertex, y how many (0: none); z: how wet the
// figure is (asfloat, 0 .. 1: render/Wet.h); w: 1 where the drops themselves are drawn.
cbuffer Joints : register(b5)
{
    row_major float3x4 jointPalette[256];
    uint4 clothRun;
    float4 clothSpan; // x, y: the rest heights of the cloth's hem and top; z: the share of the figure's pixels that is drawn; w: 1 in
                      // the picture, 0 in the shadow pass, whose eye is the light's
    float4 knees;     // x, y: how far the left and the right knee are bent (0 .. 1: render/LegBend.h); z: their height at rest
    float4 onBoat;    // x, y: the middle of the boat the figure is on; z: 1 when it is on one (Models::SetSkinnedRide)
};

// The pixels of a figure that stands between the camera and the traveller are left out in a pattern (Models::SetSkinnedSeen) where a pixel has one
// sample; with more the sample mask leaves them out (render/ModelsSkinned.cpp) and clothSpan.z is 1. Each place of a square of 4 x 4 has its own
// threshold (models.hlsl kSeenOrder). No blending, so nothing is sorted.
void LeaveHoles(float2 pixel)
{
    const uint2 at = uint2(pixel) & 3;
    clip(clothSpan.z - (kSeenOrder[at.y * 4 + at.x] + 0.5) / 16.0);
}

cbuffer Toon : register(b7)
{
    float4 toonShade;    // rgb: the shade colour (times its texture); a: the shading shift
    float4 toonStep;     // x: the shading toony; y: the GI equalization; z: the normal map's scale (0: none);
                         // w: what the wet leaves of the colour (render/Wet.h WetFinish)
    float4 toonEmissive; // rgb: the emissive colour (times its texture), lit as a highlight;
                         // a: the most toony of the sun's ramp under the tights (TightsToony)
    float4 toonMatcap;   // rgb: the matcap colour (0: none);
                         // a: the rim's lighting mix (0: as it is, 1: times the light)
    float4 toonRim;      // rgb: the parametric rim colour; a: its Fresnel power
    float4 toonOutline;  // x: the rim lift; y: the outline's metres per metre of depth (0: none); z: the line's shade; w: the most light (FigureExposure)
    float4 toonTights;      // rgb: the tights' colour; a: 1 where the material has their mask (t14), 0 none
    float4 toonTightsShape; // x: their opacity facing the eye; y: at the edge; z: the stretch; w: the shade's share
    float4 toonTightsFibre; // x: the sheen; y: its power; z: the weave; w: threads to a unit of the texture
    float4 toonFigure; // x: the rim's strength; y: its width; z: the skin's warm edge (0: no skin); w: 1 the hair's band
    float4 toonMoment; // the light of the moment on a figure: x: the most of the sun and the sky; y: of the lamps; z: the hue kept;
                       // w: the gloss of the film of water when wet
    float4 toonTint;   // rgb: the hue the sun and the sky take on a figure, of luminance 1; w: the power of that gloss
    float4 toonTightsAbsorb; // rgb: how fast the tights take each channel of the skin's light (TightsThrough);
                             // a: the hue kept of it
};

Texture2D toonShadeTexture : register(t8);     // sRGB: times toonShade
Texture2D toonNormalTexture : register(t9);    // linear: the normal in tangent space, +Y the texture's up
Texture2D toonEmissiveTexture : register(t10); // sRGB: times toonEmissive (VRoid paints the hair's highlight here)
Texture2D toonMatcapTexture : register(t11);   // sRGB: a lit sphere, looked up by MatcapUv
Texture2D toonOutlineTexture : register(t12);  // linear: its G times the outline's width
                                               // (VRoid's outline width texture)
Texture2D toonTightsTexture : register(t14);   // linear: the tights' mask (R where they are, G thinned by stretch);
                                               // on the face its drawn shade (R: FaceTurn at which it falls)
// The face's expressions this frame (render/CharacterFace.h SumMoves): one float4 a vertex of the model, xyz where its
// expressions move it at rest, in model space (w unused); all 0 with no expression. Read by the vertex shaders.
Buffer<float4> faceMoves : register(t13);
// The cloth this frame (render/Skirt.h Skirt::Drawn): two float4 a vertex of the run, its place (w 1: moved by the
// cloth, 0: skinned as it is, the waist band) and its normal, both in model space.
Buffer<float4> clothDrawn : register(t15);

// What the surge makes of a figure on a boat: it is turned and lifted as the vertices of the boat are (models.hlsl RideSurge). The swell of
// every day is not in it for the stage and the boats of its public (surge.hlsli SwellRide), the only ones that carry people.
void RideWithBoat(inout float3 position, inout float3 normal)
{
    if (onBoat.z > 0.5)
    {
        RideSurge(float2(onBoat.x + SURGE_RIDES_FROM, onBoat.y), position, normal);
    }
}

static const float UNDER_CLOTH = 0.045; // UNITS: metres (VSSkinned)

struct VSSkinnedIn
{
    float3 position : POSITION;
    float3 normal : NORMAL;
    float4 tangent : TANGENT;     // xyz: the direction of growing u;
                                  // w: the side of the texture's up (the cooker's tangents)
    float2 uv : TEXCOORD0;
    uint4 joints : BLENDINDICES;  // R8G8B8A8_UINT: the four joints
    float4 weights : BLENDWEIGHT; // R8G8B8A8_UNORM: their weights, summing to 1
    float3 hull : HULL;           // the way the outline is pushed at rest (render/OutlineHull.h)
    uint vertex : SV_VertexID;    // the vertex's number in the model (the draws use no base vertex), for faceMoves
};

// What a skinned vertex hands on: VSOut, field for field and in its order (so the pixel shaders of the materials,
// which read VSOut, read it too: a pixel shader may read fewer of the values at the end), then the tangent.
struct CharacterOut
{
    float4 position : SV_Position;
    float3 worldPosition : TEXCOORD0;
    float3 worldNormal : TEXCOORD1;
    float4 tone : TEXCOORD2;
    float4 knobs : TEXCOORD3;
    float2 uv : TEXCOORD4;
    float2 colourUv : TEXCOORD5;
    float4 worldTangent : TEXCOORD6; // xyz: the direction of growing u in the world; w: the side of the texture's up
    float3 rest : TEXCOORD7; // the place at rest, in the model's space: the drops of the rain keep to it (wet.hlsli)
};

// The body under the skirt gives way to it: its depth, and nothing else of it, lies UNDER_CLOTH further from the eye, so
// where a deeply bent hip comes through the cloth's coarse triangles the cloth is still what is seen. It comes in over the
// first centimetres above the hem (`up`: the vertex's height at rest), so the leg below keeps its own depth. The body is
// the material with the tights' mask. In the shadow pass nothing gives way: it binds no cbuffer Toon, and it has no eye.
float4 GivesWay(float4 position, float3 worldPosition, float up)
{
    if (toonTights.a > 0.5 && clothRun.y > 0 && clothSpan.w > 0.5)
    {
        const float under = smoothstep(clothSpan.x, clothSpan.x + 0.05, up) * step(up, clothSpan.y);
        const float3 away = normalize(worldPosition - eye) * (UNDER_CLOTH * under);
        const float4 behind = mul(float4(worldPosition + away, 1.0), viewProjection);
        position.z = behind.z / behind.w * position.w;
    }
    return position;
}

// A skinned vertex: first the expressions move it where the face is at rest (a morph: rest + the sum of the weights
// times the moves), then the four skinning matrices blended by the weights move it from there to where the pose has
// taken it, in the model's space; from there on it is a textured vertex (the world matrix, the material). The normal
// stays as modelled: VRoid's expressions move no normals.
CharacterOut VSSkinned(VSSkinnedIn input)
{
    const float3x4 skin = jointPalette[input.joints.x] * input.weights.x +
                          jointPalette[input.joints.y] * input.weights.y +
                          jointPalette[input.joints.z] * input.weights.z +
                          jointPalette[input.joints.w] * input.weights.w;
    VSTexturedIn textured;
    textured.position = mul(skin, float4(input.position + faceMoves[input.vertex].xyz, 1.0));
    // the turn of the blend (its 3 x 3) turns the normal; a blend of two turns is a little shorter than 1, so it is
    // made unit again
    textured.normal = normalize(mul((float3x3)skin, input.normal));
    // a vertex of the cloth takes the cloth's place and normal instead (the subtraction wraps below the run, so one
    // compare tells both ends)
    const uint clothVertex = input.vertex - clothRun.x;
    if (clothVertex < clothRun.y)
    {
        const float4 place = clothDrawn[2 * clothVertex];
        if (place.w > 0.5)
        {
            textured.position = place.xyz;
            textured.normal = clothDrawn[2 * clothVertex + 1].xyz;
        }
    }
    textured.uv = input.uv;
    VSOut o = VSTextured(textured);
    if (onBoat.z > 0.5)
    {
        RideWithBoat(o.worldPosition, o.worldNormal);
        o.position = mul(float4(o.worldPosition, 1.0), viewProjection);
    }
    CharacterOut output;
    output.position = o.position;
    output.worldPosition = o.worldPosition;
    output.worldNormal = o.worldNormal;
    output.tone = float4(o.tone.rgb, 1.0); // a figure is not the city's: the flag carries the share of its opacity instead
    output.knobs = o.knobs;
    output.uv = o.uv;
    output.colourUv = o.colourUv;
    // the tangent lies in the surface, so it turns as a direction does: by the blend, then by the world matrix (a
    // figure's world is a turn and a place, which the normal's matrix would only repeat)
    // (on the cloth the normal is not the blend's: the tangent is made square to it again, as the cooker made it)
    output.rest = input.position;
    float3 tangent = mul((float3x3)skin, input.tangent.xyz);
    tangent -= textured.normal * dot(textured.normal, tangent);
    output.worldTangent = float4(normalize(mul(tangent, (float3x3)world)), input.tangent.w);
    output.position = GivesWay(output.position, output.worldPosition, input.position.y);
    return output;
}

// The outline (6.7): the vertex pushed out by OutlineWidth, a constant width in pixels at any distance
// (toonOutline.y), times the G of VRoid's outline width texture; drawn with the front faces culled, only the back of
// this larger copy shows, as a line round the figure where the figure does not cover it.
CharacterOut VSOutline(VSSkinnedIn input)
{
    CharacterOut output = VSSkinned(input);
    const float mask = toonOutlineTexture.SampleLevel(colourSampler, input.uv, 0).g;
    // the w of a point in the clip space of a perspective is its depth along the view
    const float width = OutlineWidth(output.position.w, toonOutline.y, mask);
    // every vertex at one place goes one way, or the hull tears open along the rim of a lock; the cloth has its normals of this moment
    float3 way = output.worldNormal;
    if (input.vertex - clothRun.x >= clothRun.y)
    {
        const float3x4 skin = jointPalette[input.joints.x] * input.weights.x + jointPalette[input.joints.y] * input.weights.y +
                              jointPalette[input.joints.z] * input.weights.z + jointPalette[input.joints.w] * input.weights.w;
        way = mul(mul((float3x3)skin, input.hull), (float3x3)world);
        float3 at = output.worldPosition;
        RideWithBoat(at, way);
    }
    output.worldPosition += normalize(way) * width;
    // the line of the body gives way as the body does, or it is drawn over the skirt
    output.position = GivesWay(mul(float4(output.worldPosition, 1.0), viewProjection), output.worldPosition, input.position.y);
    return output;
}

// The brows seen through the fringe: pulled toward the eye by more than the hair stands off the brow,
// so they pass the depth test against it, and less than the head is deep, so they never show from behind. Their opacity
// rides in the tone's alpha: faint, and gone as the face turns to its side, where they would lie over the cheek's edge.
CharacterOut VSThroughHair(VSSkinnedIn input)
{
    const float pull = 0.06;  // UNITS: metres
    const float faint = 0.4;  // of their own opacity
    CharacterOut output = VSSkinned(input);
    const float3 v = normalize(eye - output.worldPosition);
    output.tone.a = faint * smoothstep(0.3, 0.7, dot(normalize(output.worldNormal), v));
    output.worldPosition += v * pull;
    output.position = mul(float4(output.worldPosition, 1.0), viewProjection);
    return output;
}

// The normal a character is lit with: the face's sphere for the face (Shading::Face, render/SkinModel.h SkinFace: a
// modelled face has creases whose own normals would throw the line between light and shade into blotches), else its
// own, bent by the normal map when it has one, and turned round on a back face (a two-sided material). The tangent
// frame: the tangent made square to the normal again (the interpolation between the corners bends them apart), the
// bitangent cross(n, t) * w toward the texture's up, as the cooker chose w; the map's x goes along t, y along b, z
// along n. On a back face the bent normal is turned round whole: a bump of the front is a dent seen from behind, and
// is lit as one; turning only n would make the frame its mirror image and light the back of a bump as a bump.
float3 CharacterNormal(CharacterOut input, bool front)
{
    if (faceSphere.w > 0.5)
    {
        return normalize(input.worldPosition - faceSphere.xyz);
    }
    float3 n = normalize(input.worldNormal);
    if (toonStep.z > 0.0)
    {
        const float3 t = normalize(input.worldTangent.xyz - n * dot(n, input.worldTangent.xyz));
        const float3 b = cross(n, t) * input.worldTangent.w;
        float3 m = toonNormalTexture.Sample(colourSampler, input.colourUv).xyz * 2.0 - 1.0;
        m.xy *= toonStep.z;
        n = normalize(t * m.x + b * m.y + n * m.z);
    }
    return front ? n : -n;
}

// The light that reaches a point of a figure, each part with only toonMoment.z of its hue (LightHue: 6.7, a figure is
// partly tinted by the moment).
struct CharacterLighting
{
    float shading;   // 0 .. 1: the lit colour's share (MToonShading), times what the shadow and the clouds
                     // leave of the sun
    float sun;       // what the shadow and the clouds leave of the sun (the debug view 3)
    float3 light;    // the colour of the sun or the moon
    float3 sky;      // the sky's light (MToon's GI), made even in every direction by the GI equalization
    float3 lamps;    // the lamps' light where their ramp says lit (it lights the lit colour)
    float3 lampsOnShade; // the rest of their light (it lights the shade colour)
    float lampsKept;     // what a figure takes of the lamps' light (FigureExposure; the red lamp's own strength) ..
    float lampsHue;      // .. and of its hue: for a light of theirs added up elsewhere (TightsLampSheen)
};

// The neck (the blue of the body's mask, tools/skin/faceshade.py `neck`) is lit as a sheet that looks where the
// head does, in the light that falls before her: its own round, the head's shadow from the town's map and the drawn shadow
// under the chin met there in three colours. What is left is the drawn one, the same shape in every light.
static const float NECK_AHEAD = 0.14; // metres before the neck: clear of the chin
float NeckAt(float2 uv)
{
    return toonTights.a > 0.5 ? toonTightsTexture.Sample(colourSampler, uv).b : 0.0;
}

// The lamps on a figure: each through the same ramp as the sun (MToonShading, its cosine moved by the shading shift),
// so a lamp at night also gives two tones, and faded on the side away from it as MToon fades an added light
// (LampBackFade); each as far-reaching as the town's lamp (LampAttenuation), without the painted rings and the warmth
// of a pool, which would lay hard bands across the clothes. MToon also halves an added light; that is left out, as the
// lamps' strength is set for the town and a figure under one should be as bright as the ground beside it.
static const float RED_KEPT = 0.90;     // TUNE: 0.7 .. 1: of the red lamp's hue; at 0.8 a white blouse was a greenish grey
static const float RED_STRENGTH = 0.32; // TUNE: 0.2 .. 1: of its light, which is set for the dark paints of the room
static const float RED_SHADE = 0.30;    // TUNE: 0.1 .. 1: of that on the side away from it; 1 lit both sides alike, and a figure was one glowing orange
static const float RED_SHADE_FACE = 0.55; // ... and on a face, where the small shade of the nose read as a wound
static const float LAMPS_LEAST = 0.378; // of 180 degrees: a lamp ahead is drawn as if it stood this far round (FACE_LEAST)
// `red`: how far the figure stands in the room of a red lamp (lighting.hlsli InRedRoom); 0 everywhere else. `fixedLamps`: the
// luminance of what reaches it from the lamps that stand, without the torch.
void CharacterLampsAt(float3 p, float3 n, float asFace, float2 falls, out float3 lit, out float3 onShade, out float red, out float fixedLamps)
{
    red = 0.0;
    fixedLamps = 0.0;
    lit = float3(0.0, 0.0, 0.0);
    onShade = float3(0.0, 0.0, 0.0);
    float3 together = float3(0.0, 0.0, 0.0);  // on a face: all that is received ..
    float3 from = float3(0.0, 0.0, 0.0);      // .. and the way it comes from, each lamp by its strength
    const int count = LitLampCount();
    [loop]
    for (int i = 0; i < count; ++i)
    {
        const float3 d = lampPos[i].xyz - p;
        const float range = lampPos[i].w * lampCount.y;
        const float dist = length(d);
        if (dist >= range)
        {
            continue;
        }
        if (LampIsRed(lampTint[i].xyz))
        {
            red = max(red, InRedRoom(dist, lampPos[i].w));
        }
        const float ndl = dot(n, d / max(dist, 1.0e-4));
        // a face, and the neck with it (`asFace`), keeps half of a lamp behind it: warm at its edges alone, its middle was grey among warm arms
        const float fade = lerp(LampBackFade(ndl), 1.0, 0.5 * asFace);
        const float3 received = lampTint[i].xyz * (LampAttenuation(dist, range) * fade);
        const float shading = MToonShading(ndl, toonShade.w, toonStep.x);
        fixedLamps += (i == 0 && lampCount.w > 1.0) ? 0.0 : dot(received, float3(0.2126, 0.7152, 0.0722)); // not the torch
        lit += received * shading;
        onShade += received * (1.0 - shading);
        together += received;
        from += d / max(dist, 1.0e-4) * dot(received, float3(0.2126, 0.7152, 0.0722));
    }
    if (asFace > 0.0)
    {
        // the lamps as one light through the drawn shade: each with its own edge on the round of the head, one of them split
        // the face down the nose. The more they come from all sides, the less shade there is
        const float aside = dot(from, faceSide.xyz);
        const float turn = max(FaceTurnShown(dot(from, faceAhead.xyz), aside), LAMPS_LEAST);
        const float drawn = MToonShading(FaceCosine(aside >= 0.0 ? falls.x : falls.y, turn), toonShade.w, toonStep.x);
        const float oneSided = length(from) / max(dot(together, float3(0.2126, 0.7152, 0.0722)), 1.0e-4);
        const float shading = lerp(1.0, drawn, smoothstep(0.3, 0.7, oneSided));
        lit = lerp(lit, together * shading, asFace);
        onShade = lerp(onShade, together * (1.0 - shading), asFace);
    }
}

// The turns of a light at which a point of the face falls into the shade (tools/skin/faceshade.py): for one on the head's +x
// side and, read mirrored, for one on the other. The neck falls into it as the middle of the face does.
float2 FaceFalls(float2 uv)
{
    if (faceAhead.w < 0.5)
    {
        return float2(0.5, 0.5);
    }
    return float2(toonTightsTexture.Sample(colourSampler, uv).r, toonTightsTexture.Sample(colourSampler, float2(1.0 - uv.x, uv.y)).r);
}

// The cosine of a figure's surface to the light: the normal's, but on the face its drawn shade's (FaceCosine). The picture is
// drawn for a light on the head's +x side, where VRoid lays u from the middle down; from the other side it is read mirrored.
static const float FACE_LEAST = 0.378; // of 180 degrees
float FigureCosine(float3 n, float2 uv)
{
    const float3 l = normalize(toLight);
    if (faceAhead.w < 0.5)
    {
        return dot(n, l);
    }
    const float aside = dot(l, faceSide.xyz);
    const float falls = toonTightsTexture.Sample(colourSampler, float2(aside >= 0.0 ? uv.x : 1.0 - uv.x, uv.y)).r;
    // a sun before her took every form out of the face: a little aside, it is drawn as if it stood at FACE_LEAST
    const float least = FACE_LEAST * saturate(abs(aside) * 5.0);
    return FaceCosine(falls, max(FaceTurnShown(dot(l, faceAhead.xyz), aside), least));
}

// What the light from all round, the sky's and the lamps', leaves of itself on the face (6.7): the shade drawn for a light at FORM_AT, faint, on the
// side away from the sun. In the shade nothing else gave the face a form, and she mostly stands with it there. With the sun
// behind her both sides have half of it, so the shape is there and no change of side is a jump.
static const float FORM_AT = 0.445; // of 180 degrees
static const float3 FORM_SHADE = float3(0.76, 0.62, 0.66);
float3 FaceForm(float2 uv)
{
    if (faceAhead.w < 0.5)
    {
        return float3(1.0, 1.0, 1.0);
    }
    const float right = saturate(0.5 + 5.0 * dot(normalize(toLight), faceSide.xyz)); // the share of a light from this side
    const float a = toonTightsTexture.Sample(colourSampler, uv).r;
    const float b = toonTightsTexture.Sample(colourSampler, float2(1.0 - uv.x, uv.y)).r;
    const float lit = lerp(MToonShading(FaceCosine(b, FORM_AT), toonShade.w, toonStep.x),
                           MToonShading(FaceCosine(a, FORM_AT), toonShade.w, toonStep.x), right);
    return lerp(FORM_SHADE, float3(1.0, 1.0, 1.0), lit);
}

// `ndl`: FigureCosine. `toony`: the sun's ramp's (toonStep.x, softened under the tights by PSCharacter); the lamps keep the material's own.
CharacterLighting CharacterLightingAt(float3 p, float3 n, float ndl, float asFace, float2 falls, StyleParams style, float toony, float3 base)
{
    CharacterLighting light;
    const float3 l = normalize(toLight);
    light.sun = 1.0;
    if ((int)(gradeParams.z + 0.5) != 1) // the debug view 1 has no shadow
    {
        light.sun = ShadowAt(p, n, saturate(dot(n, l))) * CloudShade(p, l, time, style.cloud);
    }
    float3 lampsLit;
    float3 lampsOnShade;
    float red;
    float fixedLamps;
    CharacterLampsAt(p, n, asFace, falls, lampsLit, lampsOnShade, red, fixedLamps);
    const float hueKept = lerp(toonMoment.z, RED_KEPT, red); // under a red lamp a skin that keeps its own colour looks lit from elsewhere
    const float3 luma = float3(0.2126, 0.7152, 0.0722);
    // the red lamp has a strength of its own; every other light of a lamp is held under the moment's
    const float lampsKept = lerp(FigureExposure(dot(lampsLit + lampsOnShade, luma), toonMoment.y), RED_STRENGTH, red);
    light.lampsKept = lampsKept;
    light.lampsHue = hueKept;
    light.lamps = LightHue(lampsLit, hueKept) * lampsKept;
    light.lampsOnShade = LightHue(lampsOnShade, lerp(hueKept, 1.0, red)) * // the whole of its red there: a shade that keeps its own colour was grey-green
                         (lampsKept * lerp(1.0, lerp(RED_SHADE, RED_SHADE_FACE, asFace), red));
    // MToon: the ramp between shade and light; a shadow turns a point to its shade colour, as MToon's attenuation does
    light.shading = MToonShading(ndl, toonShade.w, toony) * light.sun;
    // among lamps the eye takes their light for the ruling one: the hue of the night goes, or a figure in the candle-lit
    // church was cut out in lavender. Her own torch does not count, or she would carry a warm room with her
    const float among = smoothstep(0.0, 0.5 * toonMoment.y, fixedLamps);
    const float hue = toonMoment.z * (1.0 - 0.7 * among);
    const float3 tint = lerp(toonTint.rgb, float3(1.0, 1.0, 1.0), lerp(1.0, among, TintTaken(base)));
    light.light = LightHue(lightColor, hue) * tint;
    const float3 facing = lerp(skyDown, skyUp, n.y * 0.5 + 0.5); // what the sky gives a surface facing this way
    const float3 even = (skyDown + skyUp) * 0.5;                 // the same in every direction
    light.sky = LightHue(lerp(facing, even, toonStep.y) * ambient, hue) * tint;
    const float kept = FigureExposure(dot(lightColor + even * ambient, luma), toonMoment.x);
    light.light *= kept * (1.0 - red); // a closed room: neither the moon nor the sky is in it
    light.sky *= kept * (1.0 - red);
    return light;
}

// MToon's colour without its extras: the shade and the lit colour mixed by the ramp, in the light of the sun or the
// moon and of the lamps, and the lit colour in the light of the sky.
float3 CharacterDiffuse(CharacterLighting light, float3 base, float3 shade)
{
    return lerp(shade, base, light.shading) * light.light + base * (light.sky + light.lamps) +
           shade * light.lampsOnShade;
}

// The tights' mask, from a copy four times finer than the picture asks for: ten texels beside the seam of a leg VRoid lays
// bare skin of another part, and from the third small copy on it ran in as a dashed line of skin down the shin. The mask is
// smooth, so the finer copy does not shimmer.
float2 TightsMask(float2 uv)
{
    return toonTightsTexture.SampleBias(colourSampler, uv, -2.0).rg;
}

// The light of the lamps on the tights' sheen, the torch among them: each lamp has its own line down the leg, where it
// stands, in its colour, by its strength and its distance. Taken as one light from the middle of them, two lamps on
// either side of her gave a line that belonged to neither.
float3 TightsLampSheen(float3 p, float3 n, float3 along, float3 v, float power, CharacterLighting light)
{
    float3 sum = float3(0.0, 0.0, 0.0);
    const int count = LitLampCount();
    [loop]
    for (int i = 0; i < count; ++i)
    {
        const float3 d = lampPos[i].xyz - p;
        const float range = lampPos[i].w * lampCount.y;
        const float dist = length(d);
        if (dist >= range)
        {
            continue;
        }
        const float3 way = d / max(dist, 1.0e-4);
        sum += lampTint[i].xyz * (LampAttenuation(dist, range) * LampBackFade(dot(n, way)) *
                                  TightsGloss(n, along, way, v, power));
    }
    return LightHue(sum, light.lampsHue) * light.lampsKept;
}

// The tights over the skin (6.7), where this material's mask says: the skin as lit (`skin`) and the tights lit as a
// figure is, their colour and its shade through the same ramp, mixed by their opacity (by view, thinned by the
// stretch, moved by the weave close up); their sheen on top along the threads, one line for each light: the sun or the
// moon and every lamp, all of them together held under what one light at the moment's most gives. The threads run along the leg, the
// texture's up (VRoid lays the legs upright in the body texture), taken from the surface's own tangent frame.
float3 CharacterTights(CharacterOut input, float3 n, float3 v, CharacterLighting light, float3 skin, float wet)
{
    const float2 mask = TightsMask(input.colourUv).rg;
    // the rain (wet.hlsli): x darker with the skin seen through them, as close as when dry (6.7); y, z their band stronger and
    // thinner, broken where the film is
    float3 water = float3(1.0, 1.0, 1.0);
    [branch]
    if (wet > 0.0)
    {
        water = TightsWet(TightsWetAt(input.rest, wet));
        water.y *= lerp(1.0, 0.65 + 0.7 * WetPatch(input.rest, 0.008, 0.012), saturate(0.5 * (water.z - 1.0)));
    }
    const float dark = water.x;
    // where the cloth is drawn tight now: the painted places, moved by the knee of this leg (left: +x at rest)
    const float drawn = TightsDrawn(mask.g, input.rest.y - knees.z, input.rest.x > 0.0 ? knees.x : knees.y);
    const float2 threadsAcross = ddx(input.colourUv * toonTightsFibre.w); // threads moved over one pixel across
    const float2 threadsDown = ddy(input.colourUv * toonTightsFibre.w);   // and one pixel down
    const float weave = TightsWeave(input.colourUv, toonTightsFibre.w, toonTightsFibre.z, TightsFootprint(threadsAcross, threadsDown));
    const float3 dye = TightsDye(toonTights.rgb, drawn) * weave;
    const float strength = toonTightsFibre.x * TightsTaut(drawn) * water.y;
    const float power = toonTightsFibre.y * TightsNarrow(drawn) * water.z;
    // black cloth shows little of a lamp's hue: with all of it the front of the leg was brown
    const float3 tights = LightHue(CharacterDiffuse(light, dye, dye * toonTightsShape.w), 0.35);
    const float3 g = normalize(input.worldNormal);
    const float3 t = normalize(input.worldTangent.xyz - g * dot(g, input.worldTangent.xyz));
    const float3 along = cross(g, t) * input.worldTangent.w;
    const float facing = saturate(dot(n, v)); // before the waves below: they move the sheen, and would blotch the skin's light
    // knit cloth is never a turned cylinder: its slight waves move the line, and it breaks up as the leg turns
    n = normalize(n + cross(along, g) * (0.22 * (WetPatch(input.rest, 0.025, 0.06) - 0.5)));
    float3 lines = (light.light * light.shading + 0.5 * light.sky) * TightsGloss(n, along, normalize(toLight), v, power) +
                         TightsLampSheen(input.worldPosition, n, along, v, power, light);
    // and so does its sheen, dry and wet: with all of the hue it read as bronze
    lines = LightHue(lines, 0.3);
    const float3 sheen = SheenTogether(lines * strength, strength * max(toonMoment.x, toonMoment.y));
    const float opacity = TightsCover(
        TightsOpacity(facing, drawn, toonTightsShape.x, toonTightsShape.z, toonTightsShape.y),
        weave, toonTightsFibre.z);
    // the skin's light through the layer, each channel by its own depth, and the thread for what does not come through; the
    // sheen lies on the thread, so it is as strong as the cover. A bent knee draws the cloth and shows more (`drawn`)
    const float closed = saturate(opacity);
    const float3 through = TightsThrough(closed, toonTightsAbsorb.rgb);
    // the grade deepens a dark colour, so with all of its hue the leg was bronze in the evening and by the lamps
    const float3 under = LightHue(skin, toonTightsAbsorb.a);
    const float3 clothed = (under * through + tights * (1.0 - through)) * dark + sheen * closed;
    return lerp(skin, clothed, saturate(mask.r));
}

// The normal of a surface with drops on it: `height` (0 .. 1) of them, DROP_HIGH metres at 1. The slope is read from how the height and
// the place change to the next pixel, so it needs no texture and no direction of one.
static const float DROP_HIGH = 0.0011; // UNITS: metres
float3 DropNormal(float3 p, float3 n, float height)
{
    const float3 across = ddx(p);
    const float3 down = ddy(p);
    const float3 a = cross(down, n);
    const float3 b = cross(n, across);
    const float area = dot(across, a);
    const float3 slope = sign(area) * DROP_HIGH * (ddx(height) * a + ddy(height) * b);
    return normalize(max(abs(area), 1.0e-12) * n - slope);
}

// The water on a figure (6.7, `wet` over 0): the gloss of the film on the surface (`gloss`, `power`: its finish) and the sharp points of
// light in the drops, `drops` their height, each light by itself as on the tights, both held under one light's most.
static const float DROP_GLOSS = 0.8;
static const float DROP_POWER = 28.0;
static const float DROP_DARK = 0.08; // of the surface under a drop: its light side stands against this one
float3 WetLight(float3 p, float3 n, float3 v, float gloss, float power, float drops, CharacterLighting light)
{
    const float3 bent = DropNormal(p, n, drops);
    const float there = smoothstep(0.0, 0.25, drops);
    const float3 h = normalize(normalize(toLight) + v);
    const float3 main = light.light * light.shading + 0.5 * light.sky;
    float3 film = main * pow(saturate(dot(n, h)), power);
    float3 points = main * pow(saturate(dot(bent, h)), DROP_POWER);
    float3 lampFilm = float3(0.0, 0.0, 0.0);
    float3 lampPoints = float3(0.0, 0.0, 0.0);
    const int count = LitLampCount();
    [loop]
    for (int i = 0; i < count; ++i)
    {
        const float3 d = lampPos[i].xyz - p;
        const float range = lampPos[i].w * lampCount.y;
        const float dist = length(d);
        if (dist >= range)
        {
            continue;
        }
        const float3 way = d / max(dist, 1.0e-4);
        const float3 between = normalize(way + v);
        const float3 received = lampTint[i].xyz * (LampAttenuation(dist, range) * LampBackFade(dot(n, way)));
        lampFilm += received * pow(saturate(dot(n, between)), power);
        lampPoints += received * pow(saturate(dot(bent, between)), DROP_POWER);
    }
    film += LightHue(lampFilm, light.lampsHue) * light.lampsKept;
    points += LightHue(lampPoints, light.lampsHue) * light.lampsKept;
    // the sky seen low over a wet surface, as over a wet stone: it draws the upper side of a shoe under a sky without a moon
    film += light.sky * (saturate(reflect(-v, n).y) * (0.04 + 0.96 * pow(1.0 - saturate(dot(n, v)), 5.0)));
    // .. and in each drop, on the side that looks up: under a sky without a moon and away from the lamps it is what shows a drop
    points += light.sky * (saturate(reflect(-v, bent).y) * (0.10 + 0.90 * pow(1.0 - saturate(dot(bent, v)), 5.0)));
    const float most = max(toonMoment.x, toonMoment.y);
    return SheenTogether(film * gloss, gloss * most) + SheenTogether(points * (DROP_GLOSS * there), DROP_GLOSS * most);
}

// The alpha a figure's pixel leaves: the share of its samples a cut-out edge covers, a blended part's opacity, or the
// moment of the last grade for an opaque one (the other two leave the picture's moment as it is).
float CharacterAlpha(float alpha, float covered, float faint)
{
    if (materialAlpha.y > 0.5)
    {
        return covered;
    }
    return materialAlpha.z > 0.5 ? alpha * faint : gradeMoment.x;
}

// The light on the hair. The band the model's picture has (`painted`) lies in one place, so it keeps a part of itself and the rest is
// the strands' own (HairStrand), each light in its way; the hair differs with the hour and the weather and not only in brightness:
// the sun and the moon a short band in their colour, where they stand; the lamps the painted one, toward the eye; the sky, all there
// is under clouds and in the shade, a wide weak cool one. Against a low sun the thin edge on its side lets some of it through, warm.
// Wet hair hangs in locks: the lights' band is shorter, stronger and split lock by lock, the sky's nearly gone.
// The back of the head has no band of its own: the locks lie flat there and it read as a stripe.
static const float HAIR_PAINTED = 0.20; // 0 .. 1: what is left of the painted band
static const float HAIR_KEY = 0.09;     // times the sun's or the moon's light: its band
static const float HAIR_SKY = 0.07;     // times the sky's light: its band
static const float HAIR_WET_KEY = 1.7;  // times: the lights' band on wet hair
static const float HAIR_WET_SKY = 0.4;  // times: the sky's on wet hair
static const float3 HAIR_COOL = float3(0.86, 0.98, 1.22);     // the hue a blue-black strand gives back, of luminance 1
static const float3 HAIR_THROUGH = float3(0.16, 0.085, 0.05); // of the light that comes through the edge toward the eye
float3 HairLight(CharacterLighting light, float3 painted, float3 rest, float3 n, float3 v, float wet)
{
    const float3 l = normalize(toLight);
    const float lock = WetPatch(rest, 0.010, 0.22) - 0.5; // -0.5 .. 0.5: which way this lock leans
    const float before = smoothstep(-0.05, 0.02, rest.z); // 0 on the back of the head
    const float split = lerp(1.0, smoothstep(-0.12, 0.10, lock), wet);
    const float3 key = light.light * light.shading;
    // a soft edge: a hard one on the fringe looked like a patch of dye
    const float strand = smoothstep(0.3, 0.85, HairStrand(n, l, v, 0.55 * lock, lerp(30.0, 44.0, wet))) *
                         HairBand(n, l + v, 0.35, lerp(0.35, 0.15, wet));
    const float dome = HairStrand(n, float3(0.0, 1.0, 0.0), v, 0.2 * lock, 5.0);
    const float ring = HairBand(n, v, 0.45, 0.20) * split;
    const float3 own = LightHue(key, 0.3) * HAIR_COOL * (HAIR_KEY * strand * before * split * lerp(1.0, HAIR_WET_KEY, wet));
    float3 band = light.sky * HAIR_COOL * (HAIR_SKY * dome * before * lerp(1.0, HAIR_WET_SKY, wet));
    band += painted * ring * (HAIR_PAINTED * (key + light.sky) + light.lamps);
    const float thin = 1.0 - saturate(dot(n, v));
    const float against = saturate(-dot(v, l));
    const float side = smoothstep(0.0, 0.6, dot(n, l));
    // the light's own band is not lifted in the dark: twice as strong it turned the evening's hair brown
    return own + band * HairBandLift(key + light.lamps + light.sky) +
           HAIR_THROUGH * light.light * (light.sun * side * thin * thin * against * against * against);
}

float4 PSCharacter(CharacterOut input, bool front : SV_IsFrontFace) : SV_Target
{
    LeaveHoles(input.position.xy);
    float4 base = BaseColour(input.colourUv);
    const float covered = CoverageOf(base.a); // before any branch: fwidth needs the pixels round it
    const float restPixel = max(length(ddx(input.rest)), length(ddy(input.rest))); // metres of the figure under one pixel
    const float3 n = CharacterNormal(input, front);
    // the rain (render/Wet.h): what looks up is darkened more by it; the face stays dry, a wet one is a crying one
    const float wet = faceSphere.w > 0.5 ? 0.0 : asfloat(clothRun.z);
    // (the darkening comes first and goes last: the cloth drinks before a film stands on it)
    const float soaked = lerp(1.0, toonStep.w, smoothstep(0.0, 0.7, wet) * lerp(0.75, 1.0, saturate(n.y)));
    base.rgb *= soaked;
    const float3 v = normalize(eye - input.worldPosition);
    const StyleParams style = Style();
    // under the tights the sun's ramp is softer (TightsToony): the cut of the skin drew a line down each leg
    float toony = toonStep.x;
    float cover = 0.0;
    if (toonTights.a > 0.5)
    {
        cover = TightsMask(input.colourUv).r;
        toony = TightsToony(toonStep.x, toonEmissive.a, cover);
    }
    const float neck = NeckAt(input.colourUv);
    const float3 litAt = input.worldPosition + faceAhead.xyz * (NECK_AHEAD * neck);
    const float3 litN = normalize(lerp(n, faceAhead.xyz, neck));
    const float3 l = normalize(toLight);
    // as the middle of the face: lit until the light has gone a quarter round the head
    const float ndl = lerp(FigureCosine(n, input.colourUv), FaceCosine(0.5, FaceTurnShown(dot(l, faceAhead.xyz), dot(l, faceSide.xyz))), neck);
    CharacterLighting light = CharacterLightingAt(litAt, litN, ndl, max(faceSphere.w, neck), FaceFalls(input.colourUv), style, toony, base.rgb);
    const float3 form = FaceForm(input.colourUv);
    light.sky *= form;
    light.lampsOnShade *= form;
    light.lamps *= form; // in the evening and at night most of what falls on her face is theirs
    const int view = (int)(gradeParams.z + 0.5);
    if (view == 3)
    {
        return float4(light.sun, light.sun, light.sun, gradeMoment.x);
    }
    const float3 shade = toonShade.rgb * toonShadeTexture.Sample(colourSampler, input.colourUv).rgb * soaked;
    float3 shaded = CharacterDiffuse(light, base.rgb, shade);
    // VRoid paints the hair's highlight as emission, which MToon adds unlit, so it would glow at night. In the game it
    // is a highlight (6.7), lit by what falls there; the hair's own (HairLight) by each light in its way
    const float3 emissive = toonEmissive.rgb * toonEmissiveTexture.Sample(colourSampler, input.colourUv).rgb;
    if (toonFigure.w > 0.5)
    {
        shaded += HairLight(light, emissive, input.rest, n, v, wet);
    }
    else
    {
        shaded += emissive * (light.light * light.shading + light.lamps + light.sky);
    }
    shaded += base.rgb * float3(1.0, 0.25, 0.15) * light.light *
              (toonFigure.z * light.sun * SkinEdge(ndl, toonShade.w, toony, 0.25));
    // MToon's rim: the matcap and the parametric rim, times as much of the light falling there as the mix says
    const float3 falling = light.light * light.shading + light.sky + light.lamps;
    const float3 rim = toonMatcap.rgb * toonMatcapTexture.Sample(colourSampler, MatcapUv(n, v)).rgb +
                       MToonRim(saturate(dot(n, v)), toonRim.rgb, toonRim.a, toonOutline.x);
    shaded += rim * lerp(float3(1.0, 1.0, 1.0), falling, toonMatcap.a);
    if (toonTights.a > 0.5)
    {
        shaded = CharacterTights(input, n, v, light, shaded, wet);
    }
    // the game's rim, over the tights too: mostly the surface's colour, so navy stays cloth
    // and no skin shines at the edge of the tights
    const float3 surface = lerp(base.rgb, toonTights.rgb, cover);
    // a surface that lies flat to the sky and is seen along it is all rim: without this a level part of the skirt is a grey sheet
    const float edge = (1.0 - 0.9 * smoothstep(0.35, 0.8, n.y)) * (1.0 - neck);
    // the white in it drew a pale line down the side of dark tights, so they keep a fifth of it
    shaded += edge * lerp(surface, float3(1.0, 1.0, 1.0), lerp(0.25, 0.05, cover)) * (light.light * light.sun + 0.5 * light.sky) *
              (toonFigure.x * FigureRim(saturate(dot(n, v)), ndl, toonFigure.y));
    [branch]
    if (wet > 0.0)
    {
        // the drops (on all but the face) are drawn while one covers about a pixel; smaller, they would only flicker
        const float near = 1.0 - smoothstep(0.0015, 0.0032, restPixel);
        const float beads = near * smoothstep(0.1, 0.6, wet) * (clothRun.w > 0 ? 1.0 : 0.0);
        const float drops = WetBead(input.rest, toonFigure.w > 0.5 ? WET_BEAD_HAIR : lerp(WET_BEAD_SHARE, WET_BEAD_TIGHTS, cover)) * beads;
        shaded *= 1.0 - DROP_DARK * smoothstep(0.0, 0.25, drops);
        shaded += WetLight(input.worldPosition, n, v, toonMoment.w * wet * (1.0 - cover), toonTint.w, drops, light);
    }
    if (view == 4) // the lamps alone: the skin and the tights over it in their light, as PSOutline draws the line
    {
        CharacterLighting lamps = light;
        lamps.light = float3(0.0, 0.0, 0.0);
        lamps.sky = float3(0.0, 0.0, 0.0);
        shaded = CharacterDiffuse(lamps, base.rgb, shade);
        if (toonTights.a > 0.5)
        {
            shaded = CharacterTights(input, n, v, lamps, shaded, wet);
        }
    }
    return float4(ThroughAir(shaded, input.worldPosition, 0.0, input.position.xy, style),
                  CharacterAlpha(base.a, covered, input.tone.a));
}

// The outline's colour (6.7): the colour of the figure under it, toonOutline.z as bright, so it follows the light and
// the moment (a dark line in the sun, a darker one at night); a cutout material cuts its line where it cuts itself.
float4 PSOutline(CharacterOut input) : SV_Target
{
    LeaveHoles(input.position.xy);
    const float4 base = BaseColour(input.colourUv);
    const float covered = CoverageOf(base.a); // before any branch: fwidth needs the pixels round it
    const float3 n = normalize(input.worldNormal);
    const StyleParams style = Style();
    const CharacterLighting light = CharacterLightingAt(input.worldPosition, n, FigureCosine(n, input.colourUv), faceSphere.w, FaceFalls(input.colourUv), style, toonStep.x, base.rgb);
    float3 lit = base.rgb;
    float3 shade = toonShade.rgb * toonShadeTexture.Sample(colourSampler, input.colourUv).rgb;
    if (toonTights.a > 0.5) // over the tights the line is the skin seen through them as they are at the edge
    {
        const float r = TightsMask(input.colourUv).r;
        const float edge = toonTightsShape.y;
        lit = lerp(lit, lerp(lit, toonTights.rgb, edge), r);
        shade = lerp(shade, lerp(shade, toonTights.rgb * toonTightsShape.w, edge), r);
    }
    // the debug views show the line as they show the figure: the shadow alone (3), the lamps alone (4)
    const int view = (int)(gradeParams.z + 0.5);
    if (view == 3)
    {
        const float sun = light.sun * toonOutline.z;
        return float4(sun, sun, sun, gradeMoment.x);
    }
    float3 ink = CharacterDiffuse(light, lit, shade);
    if (view == 4)
    {
        ink = lit * light.lamps + shade * light.lampsOnShade;
    }
    return float4(ThroughAir(ink * toonOutline.z, input.worldPosition, 0.0, input.position.xy, style),
                  CharacterAlpha(base.a, covered, input.tone.a));
}
