// quayjoints.hlsli - the joints between the slabs of the quay (docs/DESIGN.md 7.13): courses of large slabs along the quay's face, a joint a darker
//                    line of one flat colour. ground.hlsli GroundAlbedo draws them on the kind "quay" and nowhere else.
// No moire:          a pixel shows the share of its footprint that lies in a joint (JointShare), worked out exactly and not sampled: a joint thinner
//                    than a pixel is a fainter line, and where a pixel holds many slabs all of them have the same mean tone.
//                    Rejected: a texture of the paving with its mip chain, which is one more file and one more sampler for lines two divisions give.
// Plain HLSL that is also C++ through tests/hlsl_shim.h (tests/test_style.cpp, TestQuayJoints): scalars only.
#ifndef DL_QUAYJOINTS_HLSLI
#define DL_QUAYJOINTS_HLSLI

// The line of the quay's face, z at x. KEEP IN SYNC: QUAY_FACE in tools/map/island/land.py (tests/test_style.cpp reads it there).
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

#endif
