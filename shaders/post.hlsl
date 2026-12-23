// post.hlsl - the last passes of the picture (docs/DESIGN.md 6.10): the bloom found in the float picture before the grade,
//            then the grade onto the screen; and the colour and the depth of a multisampled picture brought to one sample.
// Why:     every shader of the scene writes its light as it is (linear, a lamp may be several times 1) into a float
//          picture, and the grade (the exposure, the style's contrast, saturation and vignette, then the
//          soft shoulder) is done once here. What glows can then be told from what is only pale (the bloom
//          reads the light before the shoulder bends it), and the halos, the reflections and the rain are graded with
//          the rest instead of being added to a finished picture.
// Bloom:   PSBloomPrefilter takes what is brighter than the threshold from the picture into half its size, PSBloomDown
//          halves it four times more, PSBloomUp brings each level back up and adds it (times the radius) to the level
//          above; the grade adds the half level, its strength and tint from [bloom] (render/BloomSettings.h). The
//          filters are the "dual" filter of Kawase as Bjorge showed it (SIGGRAPH 2015): few taps of the bilinear
//          sampler, each covering four texels, so a wide blur is cheap; a level a quarter of the size of the one before
//          blurs four times as far for the same cost.
// Slots:   t0 = the picture (render/ModelsPost.cpp), t1 = a level of the bloom (the one read), s0 = linear clamp,
//          b0 = Grade, b1 = Bloom, t2 = the multisampled depth (PSNearestDepth), t3 and b8 = the multisampled colour and the
//          exposure (PSResolveColour). The vertex shader is ripple.hlsl
//          VSMain (one triangle over the screen).
// Moments: alpha says whose grade a pixel takes: 0 A, 1 B (cbuffer Frame gradeMoment). The switch shows both; between 0
//          and 1 (the soft edge of the ripple) the two grades are mixed.
// Colour:  the screen is written through an sRGB view: the colour returned is linear. A small ordered dither in linear
//          light keeps the slow gradients of the sky and the fog from showing bands on the eight-bit screen.
// KEEP IN SYNC: struct GradeConstants in src/render/Grade.h (field for field; 112 bytes), struct BloomConstants in
//               src/render/BloomSettings.h (64 bytes).
#pragma warning(disable : 4000) // as common.hlsli
#include "grade.hlsli"

Texture2D picture : register(t0);
Texture2D bloomLevel : register(t1);
Texture2DMS<float> pictureDepth : register(t2); // no shader of the scene reads t2: binding it disturbs no pass
Texture2DMS<float4> pictureSamples : register(t3); // the picture with its samples (PSResolveColour); unbound after it
SamplerState linearClamp : register(s0);

cbuffer Grade : register(b0)
{
    float4 moment[4]; // [0 .. 1] the grade of A, [2 .. 3] the grade of B, each:
                      //   x exposure, y knee of the shoulder, z contrast, w saturation;
                      //   x vignette, y how far a light over the knee goes to grey, z unused, w the black level
    float4 night[2];  // the blue of the night of A and of B: rgb the blue (linear, luminance 1), w how much of it (0 by day)
    float4 screen;    // x: the dither (linear light), y: the brightness at which half of a grey turns to the night's blue, zw: unused
};

// a slot no pass of the scene uses: the resolve runs in the middle of the scene (before the water) and leaves b0 .. b7 as they are
cbuffer Resolve : register(b8)
{
    float4 resolve; // x: the exposure ([lighting] exposure), yzw: unused
};

cbuffer Bloom : register(b1)
{
    float4 bloomShape; // x: threshold of A, y: of B, z: radius (the weight of a level added above), w: exposure
    float4 bloomAdd;   // x: strength over the sum of the levels' weights (0: off), y: tint, z: knee (the soft start, a part of the threshold)
    float4 bloomHueA;  // rgb: the hue of the light of A, luminance 1
    float4 bloomHueB;  // rgb: the same for B
};

struct VSOut
{
    float4 position : SV_Position;
    float2 uv : TEXCOORD0;
};

// The grade of the moment whose two registers start at `first` (grade.hlsli, shared with the live photos), after the blue of its night
// (lighting.hlsli NightBlue; a live photo is of the noon or the evening, which have none).
float3 GradeOf(float3 c, int first, float2 ndc)
{
    const float exposure = moment[first].x;
    const float4 blue = night[first / 2];
    return GradeMoment(NightBlue(c * exposure, blue.rgb, screen.y, blue.w) / exposure, moment[first], moment[first + 1], ndc);
}

// ---- the bloom

float BloomLuminance(float3 c)
{
    return dot(c, float3(0.2126, 0.7152, 0.0722));
}

// The part of a light over the threshold, with a soft start: below threshold - width nothing, a quadratic curve up to threshold + width,
// then all of what is over the threshold (the soft knee of the bloom of many engines: no hard edge where a gradient crosses the threshold).
// Brightness is the luminance, not the brightest channel: the peach sky of A is high in red alone and must not glow all over, while a lamp
// and the sun's own disc are bright in every channel.
// The threshold is the moment's (the alpha of the picture: 0 A, 1 B).
float3 OverThreshold(float3 c, float moment)
{
    const float bright = BloomLuminance(c);
    const float threshold = lerp(bloomShape.x, bloomShape.y, saturate(moment));
    const float width = threshold * bloomAdd.z;
    float soft = clamp(bright - threshold + width, 0.0, 2.0 * width);
    soft = soft * soft / (4.0 * width + 1.0e-5);
    const float over = max(soft, bright - threshold);
    return c * (max(over, 0.0) / max(bright, 1.0e-5));
}

// The picture into half its size, only what glows. Four bilinear taps (each four texels) round the middle, averaged with weights
// 1 / (1 + luminance) (Karis): a lamp one texel wide would otherwise flicker as the camera moves, coming and going between taps.
float4 PSBloomPrefilter(VSOut input) : SV_Target
{
    uint width;
    uint height;
    picture.GetDimensions(width, height);
    const float2 texel = 1.0 / float2(width, height);
    const float2 offsets[4] = {float2(-1.0, -1.0), float2(1.0, -1.0), float2(-1.0, 1.0), float2(1.0, 1.0)};
    float3 sum = float3(0.0, 0.0, 0.0);
    float weights = 0.0;
    [unroll]
    for (int i = 0; i < 4; ++i)
    {
        const float4 tap = picture.SampleLevel(linearClamp, input.uv + offsets[i] * texel, 0.0);
        const float3 c = OverThreshold(tap.rgb * bloomShape.w, tap.a);
        const float w = KarisWeight(c);
        sum += c * w;
        weights += w;
    }
    return float4(sum / weights, 1.0);
}

// A level into half its size: the middle four times and the four diagonals one texel out (dual filter, down).
float4 PSBloomDown(VSOut input) : SV_Target
{
    uint width;
    uint height;
    bloomLevel.GetDimensions(width, height);
    const float2 d = 1.0 / float2(width, height);
    float3 sum = bloomLevel.SampleLevel(linearClamp, input.uv, 0.0).rgb * 4.0;
    sum += bloomLevel.SampleLevel(linearClamp, input.uv + float2(-d.x, -d.y), 0.0).rgb;
    sum += bloomLevel.SampleLevel(linearClamp, input.uv + float2(d.x, -d.y), 0.0).rgb;
    sum += bloomLevel.SampleLevel(linearClamp, input.uv + float2(-d.x, d.y), 0.0).rgb;
    sum += bloomLevel.SampleLevel(linearClamp, input.uv + float2(d.x, d.y), 0.0).rgb;
    return float4(sum / 8.0, 1.0);
}

// A level up into twice its size, as a tent: four taps one texel out along the axes, four on the diagonals half a texel out with twice
// the weight (dual filter, up). Added to the level above (the blend adds) times the radius.
float4 PSBloomUp(VSOut input) : SV_Target
{
    uint width;
    uint height;
    bloomLevel.GetDimensions(width, height);
    const float2 d = 1.0 / float2(width, height);
    float3 sum = bloomLevel.SampleLevel(linearClamp, input.uv + float2(-d.x, 0.0), 0.0).rgb;
    sum += bloomLevel.SampleLevel(linearClamp, input.uv + float2(d.x, 0.0), 0.0).rgb;
    sum += bloomLevel.SampleLevel(linearClamp, input.uv + float2(0.0, -d.y), 0.0).rgb;
    sum += bloomLevel.SampleLevel(linearClamp, input.uv + float2(0.0, d.y), 0.0).rgb;
    sum += bloomLevel.SampleLevel(linearClamp, input.uv + 0.5 * float2(-d.x, -d.y), 0.0).rgb * 2.0;
    sum += bloomLevel.SampleLevel(linearClamp, input.uv + 0.5 * float2(d.x, -d.y), 0.0).rgb * 2.0;
    sum += bloomLevel.SampleLevel(linearClamp, input.uv + 0.5 * float2(-d.x, d.y), 0.0).rgb * 2.0;
    sum += bloomLevel.SampleLevel(linearClamp, input.uv + 0.5 * float2(d.x, d.y), 0.0).rgb * 2.0;
    return float4(sum / 12.0 * bloomShape.z, 1.0);
}

// ---- the grade

float4 PSGrade(VSOut input) : SV_Target
{
    float4 c = picture.Load(int3(int2(input.position.xy), 0));
    const float2 ndc = input.uv * float2(2.0, -2.0) + float2(-1.0, 1.0);
    const float b = saturate(c.a);
    // the bloom, pulled toward the hue of the moment's light, added before the grade (it was found after the exposure: back to the light
    // of the picture)
    if (bloomAdd.x > 0.0)
    {
        const float3 glow = bloomLevel.SampleLevel(linearClamp, input.uv, 0.0).rgb * bloomAdd.x;
        const float3 hue = lerp(bloomHueA.rgb, bloomHueB.rgb, b);
        c.rgb += lerp(glow, BloomLuminance(glow) * hue, bloomAdd.y) / max(bloomShape.w, 1.0e-4);
    }
    float3 graded;
    if (b <= 0.001)
    {
        graded = GradeOf(c.rgb, 0, ndc);
    }
    else if (b >= 0.999)
    {
        graded = GradeOf(c.rgb, 2, ndc);
    }
    else
    {
        graded = lerp(GradeOf(c.rgb, 0, ndc), GradeOf(c.rgb, 2, ndc), b);
    }
    return float4(saturate(graded + OrderedDither(input.position.xy, screen.x)), 1.0);
}

// ---- the picture at one sample (render/Models.cpp ResolveColour)

// The samples of a pixel averaged with the weights of KarisWeight, the luminance taken after the exposure: a tone-mapped resolve
// (Karis 2014). The hardware's resolve is the plain mean, and at the edge of a lamp or of a bright sky against a dark roof the
// bright samples carry the pixel, so after the grade the edge is as hard as with one sample. The alpha (the moment) is averaged
// with the same weights.
float4 PSResolveColour(VSOut input) : SV_Target
{
    uint width;
    uint height;
    uint samples;
    pictureSamples.GetDimensions(width, height, samples);
    const int2 pixel = int2(input.position.xy);
    float4 sum = float4(0.0, 0.0, 0.0, 0.0);
    float weights = 0.0;
    for (uint i = 0; i < samples; ++i)
    {
        const float4 c = pictureSamples.Load(pixel, i);
        const float w = KarisWeight(c.rgb * resolve.x);
        sum += c * w;
        weights += w;
    }
    return sum / weights;
}

// ---- the depth at one sample (render/ModelsWater.cpp CopyForReflection)

// The nearest of a pixel's samples (0 the near plane, 1 the far: the smallest). A depth cannot be averaged as a colour is: at an
// edge the mean of a wall and the sky behind it is a surface that is not there. The nearest keeps the edge on the thing in front,
// so a halo or the rain's rings end at it and the water's reflection does not reach behind it.
float PSNearestDepth(VSOut input) : SV_Target
{
    uint width;
    uint height;
    uint samples;
    pictureDepth.GetDimensions(width, height, samples);
    const int2 pixel = int2(input.position.xy);
    float nearest = 1.0;
    for (uint i = 0; i < samples; ++i)
    {
        nearest = min(nearest, pictureDepth.Load(pixel, i));
    }
    return nearest;
}
