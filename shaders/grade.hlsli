// grade.hlsli - the grade of a moment, shared by the screen (post.hlsl PSGrade) and the live photos (photo.hlsl), so a
//             photo of the evening is graded exactly as the evening on the screen, and a change of the curve reaches
//             both (docs/DESIGN.md 6.10, 12.1).
// Steps:    the exposure, the style's contrast, saturation, vignette and black level and the grey of a light over the knee
//           (lighting.hlsli StyleGrade), then the soft shoulder (SoftShoulder); last, before the eight-bit target, a
//           small ordered dither in linear light, so slow gradients show no bands.
// Registers: a moment's grade is two float4 (render/Grade.h, render/PhotoLook.h): first x exposure, y knee of the
//           shoulder, z contrast, w saturation; second x vignette, y how far a light over the knee goes to grey, w the black level.
#include "lighting.hlsli"

// The colour `c` (linear, as the scene wrote it) graded as the moment of `first` and `second`, at `ndc` on the target
// (-1 .. 1, for the vignette). The parts of StyleParams that only the light of a surface reads stay 0.
float3 GradeMoment(float3 c, float4 first, float4 second, float2 ndc)
{
    StyleParams s = (StyleParams)0;
    s.contrast = first.z;
    s.saturation = first.w;
    s.vignette = second.x;
    s.highlight = second.y;
    s.black = second.w;
    return SoftShoulder(StyleGrade(c * first.x, s, ndc.x, ndc.y), first.y);
}

// The ordered dither of the pixel at `pixel` (SV_Position.xy), `strength` in linear light: four values in a pattern
// 2 pixels wide and 4 high, centred on 0.
float OrderedDither(float2 pixel, float strength)
{
    return (frac(dot(floor(pixel), float2(0.5, 0.25))) - 0.375) * strength;
}
