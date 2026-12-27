// hlsl_shim.h - the vector types and the functions of HLSL that shaders/lighting.hlsli uses, written in C++, so that
// the test (tests/test_lighting.cpp) can include that file and run its functions. Only what the tested .hlsli files need
// (lighting, rain, sky, reflect and character): two, three and four floats, the arithmetic of a shader, saturate, step,
// smoothstep, lerp, frac, dot, cross, length, normalize, pow, max, min, abs, floor, sin, cos, sqrt, atan, atan2, asin, acos, clamp, exp, exp2, log and log2.
// Use: include every standard and project header FIRST, then this file, then
// shaders/lighting.hlsli, then hlsl_shim_end.h. The names that the C++ library has too (pow, abs, max, min, floor, sin,
// sqrt and atan: MSVC and GCC declare some of them in the global namespace) are not defined here as functions but as macros
// for the length of the include of the .hlsli, so that they cannot clash with anything.
#pragma once

#include <cmath>

using uint = unsigned int;

struct float3
{
    float x = 0.0f, y = 0.0f, z = 0.0f;
    float3() = default;
    float3(float a, float b, float c) : x(a), y(b), z(c)
    {
    }
};

struct float4
{
    float x = 0.0f, y = 0.0f, z = 0.0f, w = 0.0f;
    float4() = default;
    float4(float a, float b, float c, float d) : x(a), y(b), z(c), w(d)
    {
    }
};

struct float2
{
    float x = 0.0f, y = 0.0f;
    float2() = default;
    float2(float a, float b) : x(a), y(b)
    {
    }
};

inline float3 operator+(const float3& a, const float3& b)
{
    return {a.x + b.x, a.y + b.y, a.z + b.z};
}
inline float3 operator-(const float3& a, const float3& b)
{
    return {a.x - b.x, a.y - b.y, a.z - b.z};
}
inline float3 operator*(const float3& a, float s)
{
    return {a.x * s, a.y * s, a.z * s};
}
inline float3 operator*(float s, const float3& a)
{
    return {a.x * s, a.y * s, a.z * s};
}
inline float3 operator*(const float3& a, const float3& b)
{
    return {a.x * b.x, a.y * b.y, a.z * b.z};
}
inline float3 operator/(const float3& a, float s)
{
    return {a.x / s, a.y / s, a.z / s};
}

inline float2 operator+(const float2& a, const float2& b)
{
    return {a.x + b.x, a.y + b.y};
}
inline float2 operator*(const float2& a, float s)
{
    return {a.x * s, a.y * s};
}

inline float saturate(float v)
{
    return v < 0.0f ? 0.0f : (v > 1.0f ? 1.0f : v);
}
inline float step(float edge, float v)
{
    return v >= edge ? 1.0f : 0.0f;
}
inline float dot(const float3& a, const float3& b)
{
    return a.x * b.x + a.y * b.y + a.z * b.z;
}
inline float3 cross(const float3& a, const float3& b)
{
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
inline float length(const float3& a)
{
    return std::sqrt(dot(a, a));
}
inline float length(const float2& a)
{
    return std::sqrt(a.x * a.x + a.y * a.y);
}
inline float3 normalize(const float3& a)
{
    return a / length(a);
}
inline float hlsl_pow(float a, float b)
{
    return std::pow(a, b);
}
inline float hlsl_abs(float v)
{
    return v < 0.0f ? -v : v;
}
inline float hlsl_max(float a, float b)
{
    return a > b ? a : b;
}
inline float hlsl_min(float a, float b)
{
    return a < b ? a : b;
}

inline float hlsl_floor(float v)
{
    return std::floor(v);
}
inline float hlsl_sin(float v)
{
    return std::sin(v);
}
inline float hlsl_cos(float v)
{
    return std::cos(v);
}
inline float hlsl_sqrt(float v)
{
    return std::sqrt(v);
}
inline float hlsl_exp(float v)
{
    return std::exp(v);
}

inline float hlsl_exp2(float v)
{
    return std::exp2(v);
}
inline float hlsl_log(float v)
{
    return std::log(v);
}
inline float hlsl_log2(float v)
{
    return std::log2(v);
}

inline float hlsl_atan2(float y, float x)
{
    return std::atan2(y, x);
}
inline float hlsl_asin(float v)
{
    return std::asin(v);
}
inline float hlsl_acos(float v)
{
    return std::acos(v);
}
inline float clamp(float v, float low, float high)
{
    return v < low ? low : (v > high ? high : v);
}
inline float hlsl_atan(float v)
{
    return std::atan(v);
}
inline float frac(float v)
{
    return v - std::floor(v);
}
inline float lerp(float a, float b, float t)
{
    return a + (b - a) * t;
}
inline float3 lerp(const float3& a, const float3& b, float t)
{
    return a + (b - a) * t;
}
inline float smoothstep(float e0, float e1, float x)
{
    const float t = saturate((x - e0) / (e1 - e0));
    return t * t * (3.0f - 2.0f * t);
}
inline float3 smoothstep(float e0, float e1, const float3& v)
{
    return {smoothstep(e0, e1, v.x), smoothstep(e0, e1, v.y), smoothstep(e0, e1, v.z)};
}

#define precise // the C++ compiler keeps a sum as it is written
#define pow(a, b) hlsl_pow((a), (b))
#define floor(a) hlsl_floor((a))
#define sin(a) hlsl_sin((a))
#define cos(a) hlsl_cos((a))
#define sqrt(a) hlsl_sqrt((a))
#define atan(a) hlsl_atan((a))
#define atan2(a, b) hlsl_atan2((a), (b))
#define asin(a) hlsl_asin((a))
#define acos(a) hlsl_acos((a))
#define exp(a) hlsl_exp((a))
#define exp2(a) hlsl_exp2((a))
#define log(a) hlsl_log((a))
#define log2(a) hlsl_log2((a))
#define abs(a) hlsl_abs((a))
#define max(a, b) hlsl_max((a), (b))
#define min(a, b) hlsl_min((a), (b))
