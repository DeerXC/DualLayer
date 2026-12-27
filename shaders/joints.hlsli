// joints.hlsli - the joints of a paving that the shader draws, as the share of a pixel that lies in them (squarepaving.hlsli, docs/DESIGN.md 7.13).
// No moire:      the share is worked out exactly and not sampled: a joint thinner than a pixel is a fainter line, and where a pixel holds many slabs all of
//                them have the same mean tone.
//                Rejected: a texture of the paving with its mip chain, which is one more file and one more sampler for lines two divisions give.
// Plain HLSL that is also C++ through tests/hlsl_shim.h (tests/test_sea.cpp, TestJoints): scalars only.
#ifndef DL_JOINTS_HLSLI
#define DL_JOINTS_HLSLI

#define PAVING_JOINT 0.03f      // UNITS: metres: the width of a joint
#define PAVING_JOINT_WATER 1.0f // how much of the way to a full film of water a joint is in the rain (surface.hlsli SurfaceShade)

// How many metres of joint lie between 0 and `t` on a line with a joint at the start of every `period` metres.
float JointLength(float t, float period)
{
    const float whole = floor(t / period);
    return whole * PAVING_JOINT + min(t - whole * period, PAVING_JOINT);
}

// The share of the `width` metres round `t` that lies in a joint, 0 .. 1. Its mean over the line is that of the joints at every width.
float JointShare(float t, float period, float width)
{
    const float w = max(width, 1.0e-3f);
    return saturate((JointLength(t + 0.5f * w, period) - JointLength(t - 0.5f * w, period)) / w);
}

#endif
