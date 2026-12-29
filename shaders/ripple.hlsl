// ripple.hlsl - puts the pictures of two sceneries together: one outside a circle, one inside it; or outside and inside the
//          square of a print (render/LayerRipple.h).
// Slots:   t0 = the picture OUTSIDE the circle, t1 = the picture INSIDE it, s0 = linear sampler, b0 = Ripple.
// Colour:  the pictures are float pictures before the grade (linear, alpha the moment whose grade a pixel takes), and so is
//          the picture this writes; the last pass grades it (shaders/post.hlsl). No gamma curve here (docs/CONVENTIONS.md).
// Geometry: one triangle that covers the whole screen, made from SV_VertexID (no vertex buffer, no input layout).
// KEEP IN SYNC: struct RippleConstants in src/render/ModelsInternal.h (field for field; 48 bytes).

Texture2D outerImage : register(t0);
Texture2D innerImage : register(t1);
SamplerState linearClamp : register(s0);

#define PRINT_STANDS 0.50f // KEEP IN SYNC: LayerRipple::kStands and kFills in src/render/LayerRipple.h
#define PRINT_FILLS 0.78f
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
    float print;      // over 1: a square print with a white edge `ringWidth` wide, 1 and the part of its time that has passed; 0: the circle
};

// How far `d` (screen heights from the centre) lies out: the circle's measure, or the square's, whose lines of one distance are squares.
float Out(float2 d)
{
    return print > 0.5 ? max(abs(d.x), abs(d.y)) : length(d);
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
        const float4 inner = innerImage.Sample(linearClamp, input.uv);
        const float part = print - 1.0; // of the time of the step
        // 1. the flash of the shutter; 2. the picture comes up on the paper, and its light falls on the night round it; 3. it comes
        // nearer and the night rushes past; 4. the light of the day is too much for an eye that comes out of the night
        const float flash = 1.0 - smoothstep(0.0, 0.09, part);
        const float developed = smoothstep(0.06, 0.40, part);
        const float rush = smoothstep(PRINT_STANDS, PRINT_FILLS, part);
        const float dazzle = rush * (1.0 - smoothstep(PRINT_FILLS, 1.0, part));
        float4 outer = 0.0;
        for (int i = 0; i < 6; ++i) // outward: toward the middle the night is not drawn (MaskPS)
        {
            outer += outerImage.Sample(linearClamp, input.uv + offset * (rush * 0.05 * i)) / 6.0;
        }
        const float3 paper = float3(0.92, 0.89, 0.82) * PRINT_LIGHT;
        const float light = dot(inner.rgb, float3(0.2126, 0.7152, 0.0722));
        const float3 pale = lerp(paper * 0.75, light * float3(1.05, 0.95, 0.78), 0.35 + 0.4 * developed);
        const float3 shown = lerp(pale, inner.rgb, developed) * (1.0 + 1.6 * dazzle);
        const float beyond = max(abs(d.x) - ringWidth, max(-d.y - ringWidth, d.y - distortion)) - radius; // past the paper, whose foot is wider
        const float spill = exp(-max(beyond, 0.0) * 5.0) * developed;
        const float3 behind = outer.rgb * lerp(1.0, 0.5, smoothstep(0.0, 0.25, part)) + glowColor * float3(1.0, 0.72, 0.40) * (0.30 * spill);
        const float4 edged = lerp(float4(paper, 1.0), float4(behind, outer.a), smoothstep(-texel, texel, beyond));
        float4 whole = lerp(float4(shown, inner.a), edged, smoothstep(radius - texel, radius + texel, apart));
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
    const float4 outerColor = outerImage.Sample(linearClamp, uv);
    const float4 innerColor = innerImage.Sample(linearClamp, uv);

    // 1 inside the circle, 0 outside, with a soft edge that is a part of the ring
    const float edge = max(ringWidth * 0.2, 1.0e-4);
    const float inside = 1.0 - smoothstep(radius - edge, radius + edge, dist);

    // alpha is the moment whose grade each picture takes (shaders/post.hlsl): it is mixed like the colour at the soft edge
    float4 color = lerp(outerColor, innerColor, inside);
    color.rgb += glowColor * ring * ring;
    return color;
}
