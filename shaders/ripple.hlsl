// ripple.hlsl - puts the pictures of two sceneries together: one outside a circle, one inside it; or outside and inside the
//          square of a print (render/LayerRipple.h).
// Slots:   t0 = the picture OUTSIDE the circle, t1 = the picture INSIDE it, s0 = linear sampler, b0 = Ripple.
// Colour:  the pictures are float pictures before the grade (linear, alpha the moment whose grade a pixel takes), and so is
//          the picture this writes; the last pass grades it (shaders/post.hlsl). No gamma curve here (docs/CONVENTIONS.md).
// Geometry: one triangle that covers the whole screen, made from SV_VertexID (no vertex buffer, no input layout).
// KEEP IN SYNC: struct RippleConstants in src/render/ModelsInternal.h (field for field; 64 bytes).

Texture2D outerImage : register(t0);
Texture2D innerImage : register(t1);
SamplerState linearClamp : register(s0);

#define PRINT_LIGHT 0.8f // the paper's light before the grade. TUNE by eye: white, and not glowing

cbuffer Ripple : register(b0)
{
    float2 center;    // the middle of the circle, 0 .. 1 over the screen (0, 0 = top left)
    float radius;     // in units of the screen HEIGHT (so that the circle is round on a wide screen)
    float ringWidth;  // the same units: how wide the bright ring is
    float aspect;     // screen width / screen height
    float distortion; // how far the picture is bent at the ring, in the units of uv; of a print the paper below its picture
    float2 mask;      // the mask (MaskPS): x +1 keeps the outside of the circle, -1 the inside; y the margin kept
                      // past the edge, in screen heights (the soft edge, the bend at the ring and a texel)
    float3 glowColor; // linear colour that is added at the ring
    float print;      // 1 .. 2: a square print with a white edge `ringWidth` wide, seen by the part over 1; 0: the circle
    float4 light;     // of the print: x the flash of the shutter, y how far its picture has come up, z how fast the rest rushes past, w how dazzled
                      // the eye is (LayerRipple::Light)
};

// How far `d` (screen heights from the centre) lies out: the circle's measure, or the square's, whose lines of one distance are squares.
float Out(float2 d)
{
    return print > 0.5 ? max(abs(d.x), abs(d.y)) : length(d);
}

// The light that falls out of the print toward `d`, past its paper by `beyond` (screen heights): the colours of the picture's edge on that side,
// drawn out from the middle in shafts, as the light of a window in wet air. So the sky of the photo throws blue light up and its sun warm light down.
float3 Shafts(float2 d, float beyond)
{
    const float2 way = d / max(Out(d), 1.0e-4) * radius; // the point of the picture's edge on the line to here
    float3 sum = 0.0;
    for (int i = 0; i < 5; ++i)
    {
        const float2 at = way * (0.94 - 0.13 * i);
        sum += min(innerImage.SampleLevel(linearClamp, center + float2(at.x / aspect, at.y), 0.0).rgb, 2.0) * 0.2;
    }
    const float turn = atan2(d.y, d.x);
    const float stripes = 0.80 + 0.14 * sin(turn * 5.0 + 1.3) * sin(turn * 3.0 + 0.4) + 0.06 * sin(turn * 13.0 + 2.1); // broad and few. TUNE
    const float value = dot(sum, float3(0.2126, 0.7152, 0.0722));
    const float3 air = lerp(sum, (0.5 * value + 0.35) * float3(0.98, 1.0, 0.94), 0.75); // the wet air scatters all of it: one pale light, and a breath of the photo's colour
    return air * (stripes * (0.75 * exp(-max(beyond, 0.0) * 7.0) + 0.25 * exp(-max(beyond, 0.0) * 1.8)));
}

struct VSOut
{
    float4 position : SV_Position;
    float2 uv : TEXCOORD0;
};

VSOut VSMain(uint id : SV_VertexID)
{
    // ids 0, 1, 2 give the uv (0, 0), (2, 0), (0, 2): one triangle that is twice as big as the screen
    VSOut output;
    output.uv = float2((id << 1) & 2, id & 2);
    output.position = float4(output.uv * float2(2.0, -2.0) + float2(-1.0, 1.0), 0.0, 1.0);
    return output;
}

// The mask, before each picture of a switch (render/ModelsRipple.cpp): the triangle of VSMain lies on the near plane
// (depth 0), and it is kept only where this picture will not be seen. The scene's depth test (LESS) then turns away
// every pixel there before it is shaded: each moment is shaded only on its own side of the circle.
void MaskPS(VSOut input)
{
    const float2 offset = input.uv - center;
    const float dist = Out(float2(offset.x * aspect, offset.y));
    if (mask.x * (dist - radius) + mask.y > 0.0)
    {
        discard; // this picture is seen here (or near enough to be read by the ring): its depth stays clear
    }
}

float4 PSMain(VSOut input) : SV_Target
{
    // the distance from the centre, measured in screen-height units
    const float2 offset = input.uv - center;
    const float2 d = float2(offset.x * aspect, offset.y);
    if (print > 0.5)
    {
        const float apart = Out(d);
        const float texel = fwidth(apart);
        float4 inner = innerImage.Sample(linearClamp, input.uv);
        inner.a = saturate(inner.a);
        // 1. the flash of the shutter, and the night stands still; 2. the print opens, its picture comes up on the paper and its light falls on
        // the night round it; 3. it comes nearer and the night rushes past; 4. the light of the day is too much for an eye that comes out of the night
        const float flash = light.x;
        const float developed = light.y;
        const float rush = light.z;
        const float dazzle = light.w;
        float4 outer = 0.0;
        // each pixel begins a part of a step farther out (interleaved gradient noise), or the sixteen pictures were seen as sixteen
        const float start = frac(52.9829189 * frac(dot(input.position.xy, float2(0.06711056, 0.00583715))));
        for (int i = 0; i < 16; ++i) // outward: toward the middle the night is not drawn (MaskPS)
        {
            outer += outerImage.SampleLevel(linearClamp, input.uv + offset * (rush * 0.010 * (i + start)), 0.0) / 16.0;
        }
        outer.a = saturate(outer.a); // (over 1 and under 0 stands the gloss of the town: lighting.hlsli GlossAlpha)
        const float3 paper = float3(0.92, 0.89, 0.82) * PRINT_LIGHT;
        const float value = dot(inner.rgb, float3(0.2126, 0.7152, 0.0722));
        const float3 pale = lerp(paper * 1.1, value * float3(1.05, 0.95, 0.78), 0.75 * smoothstep(0.0, 0.5, developed)); // blank first: through a picture half there the two towns were seen at once
        const float3 shown = lerp(pale, inner.rgb, developed) * (1.0 + 1.2 * dazzle);
        const float beyond = max(abs(d.x) - ringWidth, max(-d.y - ringWidth, d.y - distortion)) - radius; // past the paper, whose foot is wider
        // the paper throws a little shade below it: its foot lies over a rail of its own colour
        const float3 behind = outer.rgb * (1.0 - 0.45 * smoothstep(0.7 * radius, radius, d.y) * exp(-max(beyond, 0.0) * 40.0)) + Shafts(d, beyond) * (0.42 * developed);
        const float4 edged = lerp(float4(paper, 1.0), float4(behind, outer.a), smoothstep(-texel, texel, beyond));
        const float4 held = lerp(float4(shown, inner.a), edged, smoothstep(radius - texel, radius + texel, apart));
        float4 whole = lerp(outer, held, saturate(print - 1.0));
        whole.rgb = lerp(whole.rgb, paper * 1.6, flash * 0.85);
        return whole;
    }
    const float dist = max(length(d), 1.0e-5);
    const float2 dir = d / dist;

    // a ring around the edge of the circle: 1 on the edge, 0 at ringWidth away, with a soft shape
    float ring = saturate(1.0 - abs(dist - radius) / max(ringWidth, 1.0e-4));
    ring = ring * ring * (3.0 - 2.0 * ring);

    // the picture is pushed a little along the ring: it looks like the ring is a lens
    const float2 shift = float2(dir.x / aspect, dir.y) * ring * distortion;
    const float2 uv = input.uv - shift;
    float4 outerColor = outerImage.Sample(linearClamp, uv);
    float4 innerColor = innerImage.Sample(linearClamp, uv);
    outerColor.a = saturate(outerColor.a); // (over 1 and under 0 stands the gloss of the town: lighting.hlsli GlossAlpha)
    innerColor.a = saturate(innerColor.a);

    // 1 inside the circle, 0 outside, with a soft edge that is a part of the ring
    const float edge = max(ringWidth * 0.2, 1.0e-4);
    const float inside = 1.0 - smoothstep(radius - edge, radius + edge, dist);

    // alpha is the moment whose grade each picture takes (shaders/post.hlsl): it is mixed like the colour at the soft edge
    float4 color = lerp(outerColor, innerColor, inside);
    color.rgb += glowColor * ring * ring;
    return color;
}
