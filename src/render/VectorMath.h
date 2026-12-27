// VectorMath.h - the few operations on three floats (a place, a way) that the poses, the cloth, the hair and the shadow boxes are worked out with.
// Two forms: plain arrays, as a place of a pose is a row of an Affine (render/SkinModel.h), and V3 where a formula adds and scales many ways, so
//            that it reads as it is written on paper. What needs an Affine (Place, Turned) is in render/SkinModel.h.
// Used by:   LimbSolve, FootIk, HandRoom, ArmSway, SlimThings (arrays); Skirt, Sleeve, SpringBones, ShadowMath (V3). The maths of the town has its own on
//            Vec3 (scene/TriMath.h).
#pragma once

#include <cmath>

namespace dl
{
inline float Dot(const float a[3], const float b[3])
{
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

inline float Length(const float a[3])
{
    return std::sqrt(Dot(a, a));
}

inline void Sub(const float a[3], const float b[3], float out[3])
{
    for (int k = 0; k < 3; ++k)
    {
        out[k] = a[k] - b[k];
    }
}

inline float Distance(const float a[3], const float b[3])
{
    float d[3];
    Sub(a, b, d);
    return Length(d);
}

inline void Cross(const float a[3], const float b[3], float out[3])
{
    out[0] = a[1] * b[2] - a[2] * b[1];
    out[1] = a[2] * b[0] - a[0] * b[2];
    out[2] = a[0] * b[1] - a[1] * b[0];
}

struct V3
{
    float x = 0.0f;
    float y = 0.0f;
    float z = 0.0f;
};

inline V3 Of(const float p[3])
{
    return {p[0], p[1], p[2]};
}

inline V3 operator+(V3 a, V3 b)
{
    return {a.x + b.x, a.y + b.y, a.z + b.z};
}

inline V3 operator-(V3 a, V3 b)
{
    return {a.x - b.x, a.y - b.y, a.z - b.z};
}

inline V3 operator*(V3 a, float s)
{
    return {a.x * s, a.y * s, a.z * s};
}

inline float Dot(V3 a, V3 b)
{
    return a.x * b.x + a.y * b.y + a.z * b.z;
}

inline V3 Cross(V3 a, V3 b)
{
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}

inline float Length(V3 a)
{
    return std::sqrt(Dot(a, a));
}

/// `a` of length 1; `otherwise` when it is too short to have a direction.
inline V3 Unit(V3 a, V3 otherwise = {0.0f, 1.0f, 0.0f})
{
    const float l = Length(a);
    return l > 1.0e-7f ? a * (1.0f / l) : otherwise;
}
} // namespace dl
