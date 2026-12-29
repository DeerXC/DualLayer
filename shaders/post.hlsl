// post.hlsl - the last passes of the picture (docs/DESIGN.md 6.2): the bloom found in the float picture before the grade,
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
//          sampler, each covering four texels, so a wide blur is cheap; a level half as wide and half as high as the one before
//          blurs twice as far for a quarter of the cost.
// Focus:   in a close view what lies behind the one in focus is blurred (render/DepthOfField.h): PSFocusTake brings the picture to half
//          its size, PSFocusBlur gathers a disc there, PSFocusLay lays it over the sharp picture. Before the bloom, so that a lamp
//          out of focus glows as the disc it has become.
// Slots:   t0 = the picture (render/ModelsPost.cpp), t1 = a level of the bloom (the one read), s0 = linear clamp,
//          b0 = Grade, b1 = Bloom, t2 = the multisampled depth (PSNearestDepth), t3 and b8 = the multisampled colour and the
//          exposure (PSResolveColour), t4 and b10 = the depth at one sample and Focus (the depth of field). The vertex shader is ripple.hlsl
//          VSMain (one triangle over the screen).
// Grades:  alpha says whose grade a pixel takes: 0 the picture on the screen, 1 the one behind the ripple (cbuffer Frame
//          gradeMoment). With no ripple the two are the same. The ripple shows both; between 0
//          and 1 (the soft edge of the ripple) the two grades are mixed.
// Colour:  the screen is written through an sRGB view: the colour returned is linear. A small ordered dither in linear
//          light keeps the slow gradients of the sky and the fog from showing bands on the eight-bit screen.
// KEEP IN SYNC: struct GradeConstants in src/render/Grade.h (field for field; 80 bytes), struct BloomConstants in
//               src/render/BloomSettings.h (64 bytes), struct FocusConstants in src/render/DepthOfField.h (32 bytes).
#pragma warning(disable : 4000) // as common.hlsli
#include "grade.hlsli"

Texture2D picture : register(t0);
Texture2D bloomLevel : register(t1);
Texture2DMS<float> pictureDepth : register(t2); // no shader of the scene reads t2: binding it disturbs no pass
Texture2DMS<float4> pictureSamples : register(t3); // the picture with its samples (PSResolveColour); unbound after it
Texture2D<float> depthOne : register(t4); // the picture's depth at one sample, as the halos read it
SamplerState linearClamp : register(s0);

cbuffer Grade : register(b0)
{
    float4 moment[4]; // [0 .. 1] the grade of alpha 0, [2 .. 3] of alpha 1, each:
                      //   x exposure, y knee of the shoulder, z contrast, w saturation;
                      //   x vignette, y how far a light over the knee goes to grey, z unused, w the black level
    float4 screen;    // x: the dither (linear light), y: 1 when the picture is smaller than the screen and is enlarged, zw: unused
};

// a slot no pass of the scene uses: the resolve runs in the middle of the scene (before the water) and leaves b0 .. b7 as they are
cbuffer Resolve : register(b8)
{
    float4 resolve; // x: the exposure ([lighting] exposure), yzw: unused
};

cbuffer Bloom : register(b1)
{
    float4 bloomShape; // x: threshold of the picture of alpha 0, y: of alpha 1, z: radius (the weight of a level added above), w: exposure
    float4 bloomAdd;   // x: strength over the sum of the levels' weights (0: off), y: tint, z: knee (the soft start, a part of the threshold)
    float4 bloomHueA;  // rgb: the hue of the light of alpha 0, luminance 1
    float4 bloomHueB;  // rgb: the same for alpha 1
};

cbuffer Focus : register(b10)
{
    float4 lens;       // x: the depth where the blur begins (metres), y: the share (0 .. 1), z: the largest radius of the picture's height,
                       // w: the picture's height over its width
    float4 focusDepth; // x, y: from the depth buffer to metres, y / (d - x); z: the picture's height in pixels, w: unused
};

struct VSOut
{
    float4 position : SV_Position;
    float2 uv : TEXCOORD0;
};

// The grade of the moment whose two registers start at `first` (grade.hlsli, shared with the live photos).
float3 GradeOf(float3 c, int first, float2 ndc)
{
    return GradeMoment(c, moment[first], moment[first + 1], ndc);
}

// ---- the depth of field

// The circle a point of this depth spreads to, 0 .. 1 of the largest one: the thin lens (KEEP IN SYNC: CircleAt in render/DepthOfField.h).
float CircleAt(float d)
{
    const float z = focusDepth.y / min(d - focusDepth.x, -1.0e-6);
    return lens.y * saturate(1.0 - lens.x / max(z, 1.0e-3));
}

// The picture and its circles into half the size: the colour times the circle, and the circle. A sharp pixel weighs nothing, so the
// one in focus never bleeds into the town behind.
float4 PSFocusTake(VSOut input) : SV_Target
{
    const int2 corner = int2(input.position.xy) * 2;
    uint width;
    uint height;
    picture.GetDimensions(width, height);
    const int2 last = int2(width, height) - 1;
    float4 sum = float4(0.0, 0.0, 0.0, 0.0);
    [unroll]
    for (int i = 0; i < 4; ++i)
    {
        const int3 at = int3(min(corner + int2(i & 1, i >> 1), last), 0);
        sum += float4(picture.Load(at).rgb, 1.0) * CircleAt(depthOne.Load(at));
    }
    return sum * 0.25;
}

// A disc of kTaps points on a spiral of the golden angle (even over the disc without rows). A point counts when its own circle
// reaches this pixel, so a wall in the middle distance stays clearer than the far shore beside it; and what is farther than this
// pixel counts with this pixel's circle, or the shore's wide one would run over a post in front of it.
float4 PSFocusBlur(VSOut input) : SV_Target
{
    static const int kTaps = 32;
    const float2 radius = lens.z * float2(lens.w, 1.0); // of the whole picture, in uv
    const float4 middle = bloomLevel.SampleLevel(linearClamp, input.uv, 0.0);
    float4 sum = middle;
    [unroll]
    for (int i = 0; i < kTaps; ++i)
    {
        const float r = sqrt((i + 0.5) / kTaps);
        float s;
        float c;
        sincos(i * 2.39996323, s, c);
        const float4 tap = bloomLevel.SampleLevel(linearClamp, input.uv + float2(c, s) * r * radius, 0.0);
        sum += tap * saturate((min(tap.a, middle.a) - r) * 6.0 + 1.0);
    }
    return float4(sum.rgb / max(sum.a, 1.0e-4), sum.a > 1.0e-3 ? 1.0 : 0.0);
}

// The blurred picture over the sharp one (the blend state mixes by the alpha): whole where the circle is two pixels wide or more.
float4 PSFocusLay(VSOut input) : SV_Target
{
    const float circle = CircleAt(depthOne.Load(int3(int2(input.position.xy), 0)));
    const float4 soft = bloomLevel.SampleLevel(linearClamp, input.uv, 0.0);
    // WHY divided: the filter mixes the half-size pixels that gathered something with those that hold (0, 0, 0, 0), so the colour comes
    // multiplied by the alpha, and the blend state multiplies it again: a dark line stood at the left edge of a sharp figure
    return float4(soft.rgb / max(soft.a, 1.0e-3), soft.a * saturate(circle * lens.z * focusDepth.z * 0.5));
}

// ---- the bloom

float BloomLuminance(float3 c)
{
    return dot(c, float3(0.2126, 0.7152, 0.0722));
}

// The part of a light over the threshold, with a soft start: below threshold - width nothing, a quadratic curve up to threshold + width,
// then all of what is over the threshold (the soft knee of the bloom of many engines: no hard edge where a gradient crosses the threshold).
// Brightness is the luminance, not the brightest channel: the peach sky of the evening is high in red alone and must not glow all over, while a lamp
// and the sun's own disc are bright in every channel.
// The threshold is the moment's (the alpha of the picture: 0 the one on the screen, 1 the one behind the ripple).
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
    float4 c = screen.y > 0.0 ? picture.SampleLevel(linearClamp, input.uv, 0.0) : picture.Load(int3(int2(input.position.xy), 0));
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
// so a halo ends at it and the water's reflection does not reach behind it. The first sample is left out: it is the one a veil is drawn in
// (models.hlsl SamplesLeft, render/ModelsSkinned.cpp), and what is seen through counts here as not there, or the lamp behind it lost its glow.
float PSNearestDepth(VSOut input) : SV_Target
{
    uint width;
    uint height;
    uint samples;
    pictureDepth.GetDimensions(width, height, samples);
    const int2 pixel = int2(input.position.xy);
    float nearest = 1.0;
    for (uint i = samples > 1 ? 1 : 0; i < samples; ++i)
    {
        nearest = min(nearest, pictureDepth.Load(pixel, i));
    }
    return nearest;
}
