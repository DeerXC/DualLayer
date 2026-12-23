// photo.hlsl - the grade of a live photo (docs/DESIGN.md 12.1): the float picture of a photo (512 x 512, drawn as
//             the scene is, with the lighting of the photo's moment) graded once into the photo that the album, the
//             hand and the viewfinder show (src/render/PhotoTargets.cpp).
// Steps:    the grade of the photo's moment, the one post.hlsl grades the screen with (grade.hlsli GradeMoment: the
//           exposure, the style's contrast and saturation, the grey of a light over the knee, the soft shoulder), then
//           the look of an instant photo (photo.hlsli), then the screen's ordered dither before the eight-bit photo.
//           The screen's vignette and bloom are left out: the photo has a vignette of its own, and a bloom at
//           512 x 512 would cost a chain of its own for little.
// Slots:    t0 = the picture, b0 = Photo. The vertex shader is ripple.hlsl VSMain (one triangle over the target).
// Colour:   the photo is written through an sRGB view: the colour returned is linear.
// KEEP IN SYNC: struct PhotoConstants in src/render/PhotoLook.h (field for field; 48 bytes).
#pragma warning(disable : 4000) // as common.hlsli
#include "grade.hlsli"
#include "photo.hlsli"

Texture2D picture : register(t0);

cbuffer Photo : register(b0)
{
    float4 grade[2]; // the grade of the photo's moment: [0] x exposure, y knee, z contrast, w saturation;
                     // [1] x vignette (0 for a photo), y how far a light over the knee goes to grey, z the dither, w the black level
    float4 look;     // x lift, y saturation, z warmth, w vignette (PhotoLook)
};

struct VSOut
{
    float4 position : SV_Position;
    float2 uv : TEXCOORD0;
};

float4 PSPhoto(VSOut input) : SV_Target
{
    const float3 c = picture.Load(int3(int2(input.position.xy), 0)).rgb;
    const float2 ndc = input.uv * float2(2.0, -2.0) + float2(-1.0, 1.0);
    const float3 graded = GradeMoment(c, grade[0], grade[1], ndc);
    PhotoLook l;
    l.lift = look.x;
    l.saturation = look.y;
    l.warmth = look.z;
    l.vignette = look.w;
    const float3 printed = InstantPhoto(saturate(graded), input.uv.x, input.uv.y, l);
    return float4(saturate(printed + OrderedDither(input.position.xy, grade[1].z)), 1.0);
}
