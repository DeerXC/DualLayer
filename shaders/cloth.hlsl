// cloth.hlsl - the skirt as XPBD cloth on the GPU (docs/DESIGN.md 6.7): the same substeps as src/render/Cloth.cpp, in
// the same order, so both give the same cloth (the CPU is the reference; render/ModelsCloth.cpp dispatches this).
//
// One thread group of 512 threads does a whole frame: every substep and then the drawn vertices. A thread owns one
// particle (the skirt has 381; Models refuses a cloth of more than 512 and the CPU solves it instead). The particles
// live in groupshared memory for the frame, so a substep reads and writes no buffer.
// The colours (render/Cloth.h ColourLinks): no two links of one colour share a particle, so each thread solves one
// link of a colour at once without a race, and GroupMemoryBarrierWithGroupSync between two colours makes every thread
// see the moves of the colour before (Gauss-Seidel, colour by colour). A long-range attachment moves only its own
// particle (its anchor is pinned), so the attachments need no colours.
// One group, not one thread a particle across many groups: groupshared memory and its barrier reach only inside a
// group, and a dispatch a colour (some 18 a substep, 8 substeps) would cost more in dispatches than the cloth's work.
//
// Slots (compute): b0 ClothFrame; t0 the links, t1 the particles, t2 the body this frame, t3 .. t5 the drawn vertices'
// particles and triangles; u0 the state (places and velocities, kept between frames), u1 the drawn output, read by the
// vertex shader as t15 (shaders/character_pass.hlsli clothDrawn).
// KEEP IN SYNC: cbuffer ClothFrame with struct ClothConstants in src/render/ModelsCloth.cpp.

#pragma warning(disable : 4000) // as common.hlsli
#define CLOTH_THREADS 512
#define CLOTH_MAX_COLOURS 32 // per kind; the starts of a kind are CLOTH_MAX_COLOURS + 1 numbers
#define CLOTH_MAX_CAPSULES 8
#define CLOTH_BACKSTOP_REACH 0.02 // KEEP IN SYNC: kBackstopReach in src/render/Cloth.h

cbuffer ClothFrame : register(b0)
{
    uint4 counts;   // x particles, y drawn vertices, z capsules, w 1 when the cloth starts on the body (fresh)
    uint4 kinds;    // x stretch colours, y bend colours, z the first attachment, w the attachments
    uint4 steps;    // x substeps this frame, y fold colours
    float4 timing;  // x h (seconds of a substep), y seconds carried from the last frame, z dt, w inertia
    float4 gravity; // xyz model space; w damping (1 / s)
    float4 solve;   // x stretch compliance, y bend compliance, z max distance, w thickness
    float4 rub;     // x friction on a capsule
    float4 move[4]; // the rows of the body's move in the world since the last frame (row vectors: p' = p M)
    float4 capsules[CLOTH_MAX_CAPSULES * 4]; // each: last from (xyz, radius), last to, from, to
    uint4 colours[(3 * (CLOTH_MAX_COLOURS + 1) + 3) / 4]; // where each colour starts: stretch, bend, then fold
};

StructuredBuffer<uint4> clothLinks : register(t0);     // a, b, the rest length (asuint), 0: stretch, bend, attach;
                                                        // then the folds a, b, c, d
StructuredBuffer<float2> clothParticles : register(t1); // the inverse mass, the share of max distance
StructuredBuffer<float4> clothBody : register(t2);      // the last frame's targets, this frame's, the skinned normals;
                                                        // per particle the body vertex under it (w the gap at rest)
                                                        // and its normal (w 1 when there is one); then the
                                                        // last frame's of both
StructuredBuffer<uint> clothParticleOf : register(t3);  // per drawn vertex
StructuredBuffer<uint> clothCornerStart : register(t4); // per drawn vertex: where its triangles start, then the end
StructuredBuffer<uint4> clothCorners : register(t5);    // the triangles of each drawn vertex (its three drawn vertices)
RWStructuredBuffer<float4> clothState : register(u0);   // the places, then the velocities
RWBuffer<float4> clothDrawnOut : register(u1);          // per drawn vertex: place (w 1 moved), normal

groupshared float3 g_x[CLOTH_THREADS];
groupshared float g_w[CLOTH_THREADS];
groupshared uint g_broken; // 1 when a particle's place or velocity is not a number after the step

/// Whether all three are numbers: the exponent bits all set is an infinity or a NaN (read as bits, which no compiler
/// option folds away as it may isfinite).
bool Finite(float3 a)
{
    const uint3 bits = asuint(a) & 0x7F800000u;
    return all(bits != 0x7F800000u);
}

uint ColourStart(uint i)
{
    return colours[i / 4][i % 4];
}

/// One XPBD distance constraint, |x_a - x_b| = rest (or <= rest when `atMost`), one pass with lambda 0 (Cloth.cpp
/// SolveLink).
void SolveLink(uint4 link, float alphaTilde, bool atMost)
{
    const float3 a = g_x[link.x];
    const float3 b = g_x[link.y];
    const float3 d = a - b;
    const float len = length(d);
    const float wa = g_w[link.x];
    const float wb = g_w[link.y];
    if (len < 1.0e-9 || wa + wb <= 0.0)
    {
        return;
    }
    const float c = len - asfloat(link.z);
    if (atMost && c <= 0.0)
    {
        return;
    }
    const float dlambda = -c / (wa + wb + alphaTilde);
    const float3 n = d * (1.0 / len);
    // a pinned end (inverse mass 0) is never written: the attachments run without colours, many of them on one
    // anchor at once, which is safe only because nothing writes an anchor
    if (wa > 0.0)
    {
        g_x[link.x] = a + n * (wa * dlambda);
    }
    if (wb > 0.0)
    {
        g_x[link.y] = b - n * (wb * dlambda);
    }
}

/// One XPBD fold, ((b - a) x (c - a)) . (d - a) >= 0 (Cloth.cpp SolveFold).
void SolveFold(uint4 fold)
{
    const uint p[4] = {fold.x, fold.y, fold.z, fold.w};
    const float3 a = g_x[fold.x];
    const float3 e1 = g_x[fold.y] - a;
    const float3 e2 = g_x[fold.z] - a;
    const float3 e3 = g_x[fold.w] - a;
    const float volume = dot(cross(e1, e2), e3);
    if (volume >= 0.0)
    {
        return;
    }
    float3 g[4];
    g[3] = cross(e1, e2);
    g[2] = cross(e3, e1);
    g[1] = cross(e2, e3);
    g[0] = -(g[1] + g[2] + g[3]);
    float sum = 0.0;
    for (uint k = 0; k < 4; ++k)
    {
        sum += g_w[p[k]] * dot(g[k], g[k]);
    }
    if (sum < 1.0e-20)
    {
        return;
    }
    const float dlambda = -volume / sum;
    for (uint m = 0; m < 4; ++m)
    {
        g_x[p[m]] = g_x[p[m]] + g[m] * (g_w[p[m]] * dlambda);
    }
}

float3 MovePoint(float3 p)
{
    return p.x * move[0].xyz + p.y * move[1].xyz + p.z * move[2].xyz + move[3].xyz;
}

float3 MoveDirection(float3 d)
{
    return d.x * move[0].xyz + d.y * move[1].xyz + d.z * move[2].xyz;
}

float3 Unit(float3 a)
{
    const float l = length(a);
    return l > 1.0e-12 ? a * (1.0 / l) : float3(0.0, 0.0, 0.0);
}

/// The turn that takes unit `from` to unit `to`, applied to `v` (Rodrigues; Cloth.cpp TurnLike, its cases).
float3 TurnLike(float3 from, float3 to, float3 v)
{
    if (dot(from, from) < 0.25 || dot(to, to) < 0.25)
    {
        return v;
    }
    const float c = dot(from, to);
    if (c >= -0.99)
    {
        const float3 k = cross(from, to);
        return v * c + cross(k, v) + k * (dot(k, v) / (1.0 + c));
    }
    float3 axis = cross(from, to);
    if (length(axis) < 1.0e-4)
    {
        axis = v - from * dot(v, from);
    }
    if (length(axis) < 1.0e-4)
    {
        axis = cross(from, abs(from.x) < 0.9 ? float3(1.0, 0.0, 0.0) : float3(0.0, 1.0, 0.0));
    }
    const float3 u = Unit(axis);
    const float s = sqrt(max(0.0, 1.0 - c * c));
    return v * c + cross(u, v) * s + u * (dot(u, v) * (1.0 - c));
}

[numthreads(CLOTH_THREADS, 1, 1)]
void CSCloth(uint t : SV_GroupIndex)
{
    const uint n = counts.x;
    const bool mine = t < n;
    const float h = timing.x;
    float3 x = float3(0.0, 0.0, 0.0);
    float3 v = float3(0.0, 0.0, 0.0);
    float w = 0.0;
    float reach = 0.0;
    if (mine)
    {
        const float2 particle = clothParticles[t];
        w = particle.x;
        reach = particle.y * solve.z;
        if (counts.w != 0)
        {
            x = clothBody[n + t].xyz; // fresh: on the body as it is now, still
        }
        else
        {
            x = clothState[t].xyz;
            v = clothState[n + t].xyz;
            if (w > 0.0) // the share of the body's move in the world the free particles take
            {
                x = lerp(x, MovePoint(x), timing.w);
                v = lerp(v, MoveDirection(v), timing.w);
            }
        }
        g_w[t] = w;
    }
    if (t == 0)
    {
        g_broken = 0;
    }
    GroupMemoryBarrierWithGroupSync();
    const float keep = max(0.0, 1.0 - gravity.w * h);
    const float alphaStretch = solve.x / (h * h);
    const float alphaBend = solve.y / (h * h);
    for (uint k = 1; k <= steps.x; ++k)
    {
        const float along = timing.z > 0.0 ? saturate((float(k) * h - timing.y) / timing.z) : 1.0;
        const float alongBefore = timing.z > 0.0 ? saturate((float(k - 1) * h - timing.y) / timing.z) : 1.0;
        float3 target = float3(0.0, 0.0, 0.0);
        const float3 before = x;
        // predict: the free particles by their velocity and gravity, the pinned ones onto the body at this time
        if (mine)
        {
            target = lerp(clothBody[t].xyz, clothBody[n + t].xyz, along);
            if (w > 0.0)
            {
                v = (v + gravity.xyz * h) * keep;
                x = x + v * h;
            }
            else
            {
                x = target;
            }
            g_x[t] = x;
        }
        GroupMemoryBarrierWithGroupSync();
        // the links, colour by colour: a colour's links share no particle, so its threads do not race
        for (uint s = 0; s < kinds.x; ++s)
        {
            for (uint j = ColourStart(s) + t; j < ColourStart(s + 1); j += CLOTH_THREADS)
            {
                SolveLink(clothLinks[j], alphaStretch, false);
            }
            GroupMemoryBarrierWithGroupSync();
        }
        for (uint b = 0; b < kinds.y; ++b)
        {
            const uint at = CLOTH_MAX_COLOURS + 1 + b;
            for (uint j = ColourStart(at) + t; j < ColourStart(at + 1); j += CLOTH_THREADS)
            {
                SolveLink(clothLinks[j], alphaBend, false);
            }
            GroupMemoryBarrierWithGroupSync();
        }
        for (uint f = 0; f < steps.y; ++f)
        {
            const uint at = 2 * (CLOTH_MAX_COLOURS + 1) + f;
            for (uint j = ColourStart(at) + t; j < ColourStart(at + 1); j += CLOTH_THREADS)
            {
                SolveFold(clothLinks[j]);
            }
            GroupMemoryBarrierWithGroupSync();
        }
        // the attachments, all at once: each moves only its own particle (one attachment each); the anchors are
        // pinned and only read
        for (uint j = kinds.z + t; j < kinds.z + kinds.w; j += CLOTH_THREADS)
        {
            SolveLink(clothLinks[j], 0.0, true);
        }
        GroupMemoryBarrierWithGroupSync();
        if (mine && w > 0.0)
        {
            x = g_x[t];
            // the backstop: over the plane of the body vertex under the particle (Cloth.h)
            const float4 under = clothBody[2 * n + counts.y + t];
            const float4 upNow = clothBody[3 * n + counts.y + t];
            if (upNow.w > 0.5)
            {
                // blended from the last frame's plane to this one's, as the targets are
                const float3 q = lerp(clothBody[4 * n + counts.y + t].xyz, under.xyz, along);
                const float3 up = Unit(lerp(clothBody[5 * n + counts.y + t].xyz, upNow.xyz, along));
                const float over = dot(up, x - q);
                const float keepOver = min(solve.w, under.w);
                if (over < keepOver && over > keepOver - CLOTH_BACKSTOP_REACH)
                {
                    x += up * (keepOver - over);
                }
            }
            // the capsules: out to the radius plus the thickness, with friction (Cloth.cpp)
            for (uint c = 0; c < counts.z; ++c)
            {
                const float4 lastFrom = capsules[4 * c];
                const float3 a = lerp(lastFrom.xyz, capsules[4 * c + 2].xyz, along);
                const float3 e = lerp(capsules[4 * c + 1].xyz, capsules[4 * c + 3].xyz, along);
                const float3 ab = e - a;
                const float u = clamp(dot(x - a, ab) / max(dot(ab, ab), 1.0e-12), 0.0, 1.0);
                const float3 nearest = a + ab * u;
                float3 away = x - nearest;
                const float d = length(away);
                const float keepOut = lastFrom.w + solve.w;
                if (d < keepOut) // Cloth.cpp PushOutOfCapsule
                {
                    if (d <= 1.0e-6)
                    {
                        const float3 toSide = target - nearest;
                        away = toSide - ab * (dot(toSide, ab) / max(dot(ab, ab), 1.0e-12));
                        if (length(away) <= 1.0e-6)
                        {
                            const float3 other = abs(ab.x) < 0.9 * length(ab) ? float3(1.0, 0.0, 0.0) : float3(0.0, 1.0, 0.0);
                            away = cross(ab, other);
                        }
                        if (length(away) <= 1.0e-6)
                        {
                            away = float3(1.0, 0.0, 0.0); // a capsule of no length: a ball
                        }
                    }
                    const float3 normal = normalize(away);
                    const float3 pushed = nearest + normal * keepOut;
                    const float depth = length(pushed - x);
                    const float3 lastA = lerp(lastFrom.xyz, capsules[4 * c + 2].xyz, alongBefore);
                    const float3 lastE = lerp(capsules[4 * c + 1].xyz, capsules[4 * c + 3].xyz, alongBefore);
                    const float3 slip = pushed - before - lerp(a - lastA, e - lastE, u);
                    const float3 slide = slip - normal * dot(slip, normal);
                    const float slid = length(slide);
                    x = pushed - slide * (slid > 1.0e-9 ? min(1.0, rub.x * depth / slid) : 0.0);
                }
            }
            // the tether, last: no further from the skinned place than its share of max_distance
            const float3 off = x - target;
            const float far = length(off);
            if (far > reach && far > 1.0e-9)
            {
                x = target + off * (reach / far);
            }
            g_x[t] = x;
            v = (x - before) * (1.0 / h);
        }
        else if (mine)
        {
            x = g_x[t];
        }
    }
    if (mine && !(Finite(x) && Finite(v)))
    {
        InterlockedOr(g_broken, 1u);
    }
    GroupMemoryBarrierWithGroupSync();
    if (mine)
    {
        if (w <= 0.0 || g_broken != 0) // a step that went wrong (Cloth.cpp, the same): the whole cloth on the body
        {
            x = clothBody[n + t].xyz; // the waist band where the bones put it now
        }
        if (g_broken != 0)
        {
            v = float3(0.0, 0.0, 0.0);
        }
        clothState[t] = float4(x, 0.0);
        clothState[n + t] = float4(v, 0.0);
        g_x[t] = x;
    }
    GroupMemoryBarrierWithGroupSync();
    // the drawn vertices: the skinned normal turned as the cloth turned the surface (Cloth.cpp MakeDrawn), the sums
    // over each vertex's triangles in the order of the triangles, as the CPU adds them
    for (uint i = t; i < counts.y; i += CLOTH_THREADS)
    {
        float3 onCloth = float3(0.0, 0.0, 0.0);
        float3 onBody = float3(0.0, 0.0, 0.0);
        for (uint e = clothCornerStart[i]; e < clothCornerStart[i + 1]; ++e)
        {
            const uint4 tri = clothCorners[e];
            const uint p0 = clothParticleOf[tri.x];
            const uint p1 = clothParticleOf[tri.y];
            const uint p2 = clothParticleOf[tri.z];
            onCloth += cross(g_x[p1] - g_x[p0], g_x[p2] - g_x[p0]);
            const float3 b0 = clothBody[n + p0].xyz;
            onBody += cross(clothBody[n + p1].xyz - b0, clothBody[n + p2].xyz - b0);
        }
        const uint p = clothParticleOf[i];
        const float3 normal = Unit(TurnLike(Unit(onBody), Unit(onCloth), clothBody[2 * n + i].xyz));
        clothDrawnOut[2 * i] = float4(g_x[p], g_w[p] > 0.0 ? 1.0 : 0.0);
        clothDrawnOut[2 * i + 1] = float4(normal, 0.0);
    }
}
