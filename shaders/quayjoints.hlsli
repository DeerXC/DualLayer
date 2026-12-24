// quayjoints.hlsli - the joints between the slabs of the quay (docs/DESIGN.md 7.13): courses of large slabs along the quay's face, a joint a darker
//                    line of one flat colour. ground.hlsli GroundAlbedo draws them on the kind "quay" and nowhere else.
// No moire:          a pixel shows the share of its footprint that lies in a joint (JointShare), worked out exactly and not sampled: a joint thinner
//                    than a pixel is a fainter line, and where a pixel holds many slabs all of them have the same mean tone.
//                    Rejected: a texture of the paving with its mip chain, which is one more file and one more sampler for lines two divisions give.
// Plain HLSL that is also C++ through tests/hlsl_shim.h (tests/test_sea.cpp, TestQuayJoints): scalars only.
#ifndef DL_QUAYJOINTS_HLSLI
#define DL_QUAYJOINTS_HLSLI

// The line of the quay's face, z at x. KEEP IN SYNC: QUAY_FACE in tools/map/island/land.py (tests/test_sea.cpp reads it there).
#define QUAY_FACE_Z -26.0f    // UNITS: metres
#define QUAY_FACE_BOW 0.0035f // UNITS: 1 / metres
#define QUAY_FACE_AT 11.0f    // UNITS: metres
#define QUAY_HEIGHT 1.0f      // UNITS: metres: the level of the paving. KEEP IN SYNC: QUAY_Z in tools/map/island/spec.py
#define QUAY_RISE 0.02f       // UNITS: metres: this far over or under it the ground is a bank or a stair, without joints

#define QUAY_COPING -0.06f    // UNITS: metres: from the face back to the coping's back edge (parts/harbour.py quay_stone), where the first course begins
#define QUAY_SLAB_LONG 1.8f   // UNITS: metres: a slab along the quay ...
#define QUAY_SLAB_DEEP 1.13f  // UNITS: metres: ... and across it, the depth of a course: six of them reach the fronts of the houses
#define QUAY_SLAB_STEP 0.38f  // how far each course is moved against the one before, a part of a slab: no two lines meet over three courses
#define QUAY_JOINT 0.03f      // UNITS: metres: the width of a joint
#define QUAY_JOINT_TONE 0.62f // the colour of a joint, a part of the slab's
#define QUAY_JOINT_WATER 1.0f // how much of the way to a full film of water a joint is in the rain (surface.hlsli SurfaceShade)

// How far a point lies behind the back of the coping, in metres.
float QuayAcross(float x, float z)
{
    const float off = x - QUAY_FACE_AT;
    return z - (QUAY_FACE_Z - QUAY_FACE_BOW * off * off) - QUAY_COPING;
}

// The x of the point of the face straight before a point `across` metres behind it: it moves by the slope of the face there, so that the short
// joints stand square to the courses where the quay bends.
float QuayAlong(float x, float across)
{
    return x - 2.0f * QUAY_FACE_BOW * (x - QUAY_FACE_AT) * across;
}

// How much of the paving lies at the height `y`: all of it on the level, none where the bank behind the quay or the foot of a stair rises from it.
float QuayLevel(float y)
{
    return 1.0f - smoothstep(0.5f * QUAY_RISE, QUAY_RISE, abs(y - QUAY_HEIGHT));
}

// How many metres of joint lie between 0 and `t` on a line with a joint at the start of every `period` metres.
float JointLength(float t, float period)
{
    const float whole = floor(t / period);
    return whole * QUAY_JOINT + min(t - whole * period, QUAY_JOINT);
}

// The share of the `width` metres round `t` that lies in a joint, 0 .. 1. Its mean over the line is that of the joints at every width.
float JointShare(float t, float period, float width)
{
    const float w = max(width, 1.0e-3f);
    return saturate((JointLength(t + 0.5f * w, period) - JointLength(t - 0.5f * w, period)) / w);
}

// The share of a pixel in the joints of the quay, `alongPixel` and `acrossPixel` metres of the ground wide.
float QuayJoints(float along, float across, float alongPixel, float acrossPixel)
{
    const float courses = JointShare(across, QUAY_SLAB_DEEP, acrossPixel);
    const float shift = floor(across / QUAY_SLAB_DEEP) * QUAY_SLAB_STEP * QUAY_SLAB_LONG;
    // the short joints of one course: a pixel that reaches over more than one takes their mean, since it sees each at another place
    const float mean = QUAY_JOINT / QUAY_SLAB_LONG;
    const float ends = lerp(JointShare(along + shift, QUAY_SLAB_LONG, alongPixel), mean, smoothstep(0.25f, 1.0f, acrossPixel / QUAY_SLAB_DEEP));
    return courses + ends - courses * ends;
}

#define QUAY_TONES 0.13f      // the lightest and the darkest of the three tones of the slabs, so far from 1 (in linear light, of which the eye sees about
                              // half; 0.055 was not seen at all)
#define QUAY_EDGE_TONE 1.15f  // the course at the water's edge, washed and walked pale
#define QUAY_FOOT_TONE 0.78f  // the course at the feet of the houses (the sixth)
#define QUAY_MENDED 0.20f     // the share of the blocks of 3 x 2 slabs that were laid again in a darker stone ...
#define QUAY_MENDED_TONE 0.70f // ... and its tone

// The tone of the slab at a place of the paving, a part of the quay's colour: each slab one flat tone of three, and over them larger shapes, a pale
// course at the edge, a darker one at the houses and here and there a mended patch. One tone all over left the lower third of a picture of the quay
// empty. A slab changes under the middle of its joint. Where a pixel comes near the size of a slab all of them go to their mean, about 1.
float QuayTone(float along, float across, float pixel)
{
    const float course = floor((across - 0.5f * QUAY_JOINT) / QUAY_SLAB_DEEP);
    const float slab = floor((along + course * QUAY_SLAB_STEP * QUAY_SLAB_LONG - 0.5f * QUAY_JOINT) / QUAY_SLAB_LONG);
    const float own = 1.0f + QUAY_TONES * (floor(3.0f * Hash21(slab + 0.5f, course + 0.5f)) - 1.0f);
    const float mended = Hash21(floor(slab / 3.0f) + 40.5f, floor(course / 2.0f) + 7.5f) < QUAY_MENDED ? QUAY_MENDED_TONE : 1.0f;
    const float band = course < 0.5f ? QUAY_EDGE_TONE : (course > 4.5f ? QUAY_FOOT_TONE : 1.0f);
    return lerp(own * mended * band, 1.0f, smoothstep(0.2f, 0.8f, pixel / QUAY_SLAB_DEEP));
}

#endif
