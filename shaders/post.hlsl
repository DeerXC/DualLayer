// post.hlsl - the last pass of the picture (docs/DESIGN.md 6.10): the float picture before the grade, onto the screen.
// Why:     every shader of the scene writes its light as it is (linear, a lamp may be several times 1) into a float
//          picture, and the grade (the exposure, the style's split tone, contrast, saturation and vignette, then the
//          soft shoulder) is done once here. What glows can then be told from what is only pale (the bloom to come
//          reads the light before the shoulder bends it), and the halos, the reflections and the rain are graded with
//          the rest instead of being added to a finished picture.
// Slots:   t0 = the picture (render/ModelsPost.cpp), b0 = Grade. The vertex shader is ripple.hlsl VSMain (one triangle
//          over the screen).
// Moments: alpha says whose grade a pixel takes: 0 A, 1 B (cbuffer Frame gradeMoment). The circle of the lantern draws
//          A inside B, and the switch shows both; between 0 and 1 (the soft edge of the ripple) the two grades are mixed.
// Colour:  the screen is written through an sRGB view: the colour returned is linear. A small ordered dither in linear
//          light keeps the slow gradients of the sky and the fog from showing bands on the eight-bit screen.
// KEEP IN SYNC: struct GradeConstants in src/render/Grade.h (field for field; 144 bytes).
#include "lighting.hlsli"

Texture2D picture : register(t0);

cbuffer Grade : register(b0)
{
    float4 moment[8]; // [0 .. 3] the grade of A, [4 .. 7] the grade of B, each:
                      //   x exposure, y knee of the shoulder, z contrast, w saturation;
                      //   x vignette, y how far a light over the knee goes to grey, zw unused;
                      //   rgb the grade of the darks, a how much; rgb the grade of the lights, a how much
    float4 screen;    // x: the dither (linear light), yzw: unused
};

struct VSOut
{
    float4 position : SV_Position;
    float2 uv : TEXCOORD0;
};

// The grade of the moment whose four registers start at `first`: the same steps as the style asks of every colour (lighting.hlsli
// StyleGrade, SoftShoulder); the parts of StyleParams that only the light of a surface reads stay 0.
float3 GradeOf(float3 c, int first, float2 ndc)
{
    StyleParams s = (StyleParams)0;
    s.contrast = moment[first].z;
    s.saturation = moment[first].w;
    s.vignette = moment[first + 1].x;
    s.highlight = moment[first + 1].y;
    s.low = moment[first + 2].rgb;
    s.lowAmount = moment[first + 2].a;
    s.high = moment[first + 3].rgb;
    s.highAmount = moment[first + 3].a;
    return SoftShoulder(StyleGrade(c * moment[first].x, s, ndc.x, ndc.y), moment[first].y);
}

float4 PSGrade(VSOut input) : SV_Target
{
    const float4 c = picture.Load(int3(int2(input.position.xy), 0));
    const float2 ndc = input.uv * float2(2.0, -2.0) + float2(-1.0, 1.0);
    const float b = saturate(c.a);
    float3 graded;
    if (b <= 0.001)
    {
        graded = GradeOf(c.rgb, 0, ndc);
    }
    else if (b >= 0.999)
    {
        graded = GradeOf(c.rgb, 4, ndc);
    }
    else
    {
        graded = lerp(GradeOf(c.rgb, 0, ndc), GradeOf(c.rgb, 4, ndc), b);
    }
    const float dither = (frac(dot(floor(input.position.xy), float2(0.5, 0.25))) - 0.375) * screen.x;
    return float4(saturate(graded + dither), 1.0);
}
