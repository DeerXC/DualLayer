// VectorMath.h - the few operations on three floats (a place, a way) that the poses of the figures are worked out with. A place of a pose is a row
//                of an Affine (render/SkinModel.h), so these take plain arrays and no vector type.
// Used by: LimbSolve, FootIk, HandRoom, ArmSway. The maths of the town has its own on Vec3 (scene/TriMath.h).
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
} // namespace dl
