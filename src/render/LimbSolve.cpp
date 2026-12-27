// LimbSolve.cpp - the solve of a limb of two bones (render/LimbSolve.h).
#include "render/LimbSolve.h"

#include "render/VectorMath.h"

#include <algorithm>
#include <cmath>

namespace dl
{
namespace
{
// `v` without its part along the unit `u`, made unit; false when nothing is left
bool Perpendicular(const float v[3], const float u[3], float out[3])
{
    const float along = Dot(v, u);
    for (int k = 0; k < 3; ++k)
    {
        out[k] = v[k] - along * u[k];
    }
    const float length = Length(out);
    if (length < 1.0e-5f)
    {
        return false;
    }
    for (int k = 0; k < 3; ++k)
    {
        out[k] /= length;
    }
    return true;
}

// The turn `r` (through the origin) made to turn round the point `p` instead: p' = (p - c) r + c
Affine AboutPoint(const Affine& r, const float p[3])
{
    Affine out = r;
    for (int c = 0; c < 3; ++c)
    {
        out.m[3][c] = p[c] - (p[0] * r.m[0][c] + p[1] * r.m[1][c] + p[2] * r.m[2][c]);
    }
    return out;
}

// The turn of joint j (in its own axes, as the pose holds it) that gives it `global` in model space:
// global = turn * localBind * global(parent)  =>  turn = global * (localBind * global(parent))^-1
void SetGlobal(const SkinModel& model, const std::vector<Affine>& globals, int j, const Affine& global,
               std::vector<Affine>& turns)
{
    const SkinJoint& joint = model.joints[static_cast<std::size_t>(j)];
    const Affine above = joint.parent < 0 ? joint.localBind
                                          : Compose(joint.localBind, globals[static_cast<std::size_t>(joint.parent)]);
    turns[static_cast<std::size_t>(j)] = Compose(global, Inverse(above));
}
} // namespace

void SolveTwoBone(const float a[3], const float b[3], const float c[3], const float target[3], const float pole[3],
                  float knee[3], float ankle[3], const float* bend)
{
    float ab[3];
    float bc[3];
    float at[3];
    Sub(b, a, ab);
    Sub(c, b, bc);
    Sub(target, a, at);
    const float thigh = Length(ab);
    const float shin = Length(bc);
    // the line from the hip toward the target (toward the ankle as it is, for a target on the hip itself)
    float u[3];
    float dist = Length(at);
    if (dist < 1.0e-6f)
    {
        Sub(c, a, at);
        dist = Length(at);
    }
    if (dist < 1.0e-6f || thigh < 1.0e-6f || shin < 1.0e-6f)
    {
        for (int k = 0; k < 3; ++k)
        {
            knee[k] = b[k];
            ankle[k] = c[k];
        }
        return;
    }
    for (int k = 0; k < 3; ++k)
    {
        u[k] = at[k] / dist;
    }
    // the bones reach from |thigh - shin| (folded) to thigh + shin (straight); a target out of reach is taken at the
    // nearest reach on the same line (a hair inside it, so the knee keeps a side to bend to)
    const float reach = std::clamp(dist, std::fabs(thigh - shin) + 1.0e-4f, thigh + shin - 1.0e-4f);
    // the law of cosines in the triangle hip - knee - ankle, with sides thigh, shin and reach: the angle at the hip
    // between the line to the ankle and the thigh is  cos A = (thigh^2 + reach^2 - shin^2) / (2 thigh reach)
    const float cosA = std::clamp((thigh * thigh + reach * reach - shin * shin) / (2.0f * thigh * reach), -1.0f, 1.0f);
    const float sinA = std::sqrt(1.0f - cosA * cosA);
    // the side the knee goes to: the way it faces (bend), else where it was off the line (the clip's bend), else the
    // pole
    float v[3];
    if (!(bend != nullptr && Perpendicular(bend, u, v)) && !Perpendicular(ab, u, v) && !Perpendicular(pole, u, v))
    {
        const float x[3] = {1.0f, 0.0f, 0.0f};
        const float y[3] = {0.0f, 1.0f, 0.0f};
        Perpendicular(std::fabs(u[0]) < 0.9f ? x : y, u, v);
    }
    for (int k = 0; k < 3; ++k)
    {
        knee[k] = a[k] + thigh * (cosA * u[k] + sinA * v[k]);
        ankle[k] = a[k] + reach * u[k];
    }
}

Affine TurnFromTo(const float from[3], const float to[3])
{
    float axis[3];
    Cross(from, to, axis);
    const float sinLength = Length(axis); // |from| |to| sin(angle)
    const float cosLength = Dot(from, to); // |from| |to| cos(angle)
    if (sinLength < 1.0e-8f)
    {
        if (cosLength >= 0.0f)
        {
            return Affine{}; // the same direction
        }
        // opposite: half a turn round any axis across them
        const float x[3] = {1.0f, 0.0f, 0.0f};
        const float y[3] = {0.0f, 1.0f, 0.0f};
        float n[3];
        const float fromLength = std::max(Length(from), 1.0e-8f);
        const float f[3] = {from[0] / fromLength, from[1] / fromLength, from[2] / fromLength};
        Perpendicular(std::fabs(f[0]) < 0.9f ? x : y, f, n);
        return RotationAxis(n, 3.14159265f);
    }
    for (float& k : axis)
    {
        k /= sinLength;
    }
    // RotationAxis turns x toward y round z = x cross y for a positive angle: so round from x to, from goes toward to
    return RotationAxis(axis, std::atan2(sinLength, cosLength));
}

void SetLimb(const SkinModel& model, std::vector<Affine>& globals, std::vector<Affine>& turns, int upper, int lower, int end,
             const float target[3], const float pole[3], const float* bend, const Affine& endTurn)
{
    const auto at = [&globals](int j) { return globals[static_cast<std::size_t>(j)].m[3]; };
    const float root[3] = {at(upper)[0], at(upper)[1], at(upper)[2]};
    float joint[3];
    float tip[3];
    SolveTwoBone(root, at(lower), at(end), target, pole, joint, tip, bend);
    // each bone turns round its own joint so it points at the next one's new place: the upper first
    const auto point = [&](int bone, int next, const float to[3])
    {
        const float pivot[3] = {at(bone)[0], at(bone)[1], at(bone)[2]};
        float now[3];
        float then[3];
        Sub(at(next), pivot, now);
        Sub(to, pivot, then);
        SetGlobal(model, globals, bone,
                  Compose(globals[static_cast<std::size_t>(bone)], AboutPoint(TurnFromTo(now, then), pivot)), turns);
        globals = PoseGlobals(model, turns);
    };
    point(upper, lower, joint);
    point(lower, end, tip);
    Affine last = endTurn;
    for (int i = 0; i < 3; ++i)
    {
        last.m[3][i] = at(end)[i];
    }
    SetGlobal(model, globals, end, last, turns);
    globals = PoseGlobals(model, turns);
}
} // namespace dl
