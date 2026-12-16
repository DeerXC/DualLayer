// photo.hlsli - the look of an instant photo (docs/DESIGN.md 12.1, 3.13): what shaders/photo.hlsl does to a live photo
//             after the grade of its moment. Four steps in linear light, each one number of [photo] in the config
//             (src/render/PhotoLook.h):
//               saturation  the colour pulled toward its own grey: the dyes of the film are weaker than the screen's
//               warmth      a split tone: the light parts toward amber and the dark parts toward cyan, by the colour's
//                           brightness; a mid grey keeps its hue
//               vignette    the corners lose this part of their light, the square of the distance from the centre
//               lift        the print's black: the film never prints a full black, so 0 becomes `lift` and 1 stays 1
//             The lift comes last, so a dark corner is as milky as a dark centre.
// Plain HLSL: also compiled as C++ through tests/hlsl_shim.h (tests/test_photo.cpp), so only what the shim knows is
// used (float3 and its operators, dot, lerp, smoothstep, saturate of a float).

struct PhotoLook
{
    float lift;       // 0 .. 0.2: the black of the print, in linear light
    float saturation; // 0 .. 1: 1 the colour as graded, 0 grey
    float warmth;     // 0 .. 0.3: how far the light goes toward amber and the dark toward cyan
    float vignette;   // 0 .. 1: the part of the light a corner loses
};

// The look of the photo for the colour `c` (linear, 0 .. 1, already graded as its moment) at the place (u, v) of the
// photo (0 .. 1 from its top left corner).
float3 InstantPhoto(float3 c, float u, float v, PhotoLook look)
{
    const float3 grey = float3(0.2126f, 0.7152f, 0.0722f);
    const float y = dot(c, grey);
    float3 p = lerp(float3(y, y, y), c, look.saturation);
    // the split tone: the two tints meet at a mid grey (smoothstep 0.5), where the product is (1, 1, 1)
    const float light = smoothstep(0.0f, 1.0f, y);
    const float3 warm = float3(1.0f + look.warmth, 1.0f, 1.0f - look.warmth);
    const float3 cool = float3(1.0f - look.warmth, 1.0f, 1.0f + look.warmth);
    p = p * lerp(cool, warm, light);
    // the vignette: du^2 + dv^2 is 0.5 at a corner, so twice it is 1 there and 0 at the centre
    const float du = u - 0.5f;
    const float dv = v - 0.5f;
    p = p * (1.0f - look.vignette * 2.0f * (du * du + dv * dv));
    p = float3(look.lift, look.lift, look.lift) + p * (1.0f - look.lift);
    return float3(saturate(p.x), saturate(p.y), saturate(p.z));
}
