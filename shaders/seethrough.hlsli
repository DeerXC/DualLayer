// seethrough.hlsli - what stands between the camera and the traveller is seen through (docs/DESIGN.md 3.7).
// Purpose:  a post, a lamp, a beam or a branch has no body the camera's ray stops at (scene/Camera.h), or is too thin to be worth a
//           jump of the camera. It is drawn with a soft hole through which she is seen.
// Used by:  models.hlsl PSTownHole (the squares of the town between the eye and her: render/ModelsTown.cpp DrawTown), plants.hlsli.
// Written in the subset of HLSL that is also C++ (tests/test_look.cpp runs it).
// UNITS:    metres. Space: left-handed, +Y up.
#ifndef DL_SEETHROUGH_HLSLI
#define DL_SEETHROUGH_HLSLI

static const float SEE_LOW = 1.10f;   // the part of her the hole keeps free, over her feet: from the waist, for a table or a low wall may hide her legs ...
static const float SEE_HIGH = 1.55f;  // ... to over the head
static const float SEE_WHOLE = 0.28f; // the hole is whole for a ray that passes her this near ...
static const float SEE_EDGE = 0.36f;  // ... and ends here: a clear outline, as that of a pane, and no mist round her
static const float SEE_BEFORE = 0.35f; // what is nearer to her than this along the ray stays: what she leans on or holds
static const float SEE_CLEAR = 0.90f; // ... and what is this far before her is seen through whole
static const float SEE_CUT_LOW = 0.35f;    // with a wall cut away before her (scene/Boom.h Cut) the ends of what stood before it are on her: free from the knee ...
static const float SEE_CUT_BEFORE = 0.02f; // ... and as near to her as they come; what she leans on is behind the camera then
static const float SEE_CUT_CLEAR = 0.12f;
static const float SEE_LEFT = 0.25f;  // the share of the thing that stays in the hole, so that it does not seem to be gone: one sample of a pixel's four
static const int SEE_SLIM = 8;        // the slim things a picture can leave out at once (render/SlimThings.h kSlimShown)

// How much of the thing at `p` is left out, 0 .. 1, for a camera at `from` and a figure whose feet are at `feet`. The distance is that of
// the ray of sight from her upright axis, so the hole has her shape on the screen.
// `n` is the normal of the face: beside her, a face the ray of sight runs along takes no part in it, so the wall of a lane next to the camera
// stays whole.
// `cut`: 0 .. 1, how far a wall before her is cut away.
float SeeThrough(float3 p, float3 n, float3 from, float3 feet, float cut)
{
    const float3 ray = p - from;
    const float metres = max(length(ray), 1.0e-4f);
    const float3 dir = ray / metres;
    const float3 to = feet - from;
    const float level = max(dir.x * dir.x + dir.z * dir.z, 1.0e-4f);
    const float along = (to.x * dir.x + to.z * dir.z) / level; // where the ray passes her axis
    const float missX = to.x - dir.x * along;
    const float missZ = to.z - dir.z * along;
    const float height = dir.y * along - to.y; // of that place, over her feet
    const float missY = max(max(height - SEE_HIGH, 2.0f * (lerp(SEE_LOW, SEE_CUT_LOW, cut) - height)), 0.0f); // twice as fast below
    const float miss = sqrt(missX * missX + missY * missY + missZ * missZ);
    const float hole = 1.0f - smoothstep(SEE_WHOLE, SEE_EDGE, miss);
    const float before = smoothstep(lerp(SEE_BEFORE, SEE_CUT_BEFORE, cut), lerp(SEE_CLEAR, SEE_CUT_CLEAR, cut), along - metres);
    const float beside = smoothstep(0.20f, 0.32f, sqrt(missX * missX + missZ * missZ));
    const float alongFace = 1.0f - smoothstep(0.20f, 0.50f, abs(dot(n, dir)));
    return hole * before * (1.0f - beside * alongFace * (1.0f - cut)) * (1.0f - SEE_LEFT);
}

// The same for a slim thing (a post, a beam, a rail: render/SlimThings.h), which goes whole: `a` and `b` the
// ends of its line, `share` what is left out of it, 0 .. 1.
float SeeSlim(float3 p, float3 a, float radius, float3 b, float share)
{
    const float3 ab = b - a;
    const float3 ap = p - a;
    const float3 off = ap - ab * saturate(dot(ap, ab) / max(dot(ab, ab), 1.0e-6f));
    return dot(off, off) < (radius + 0.01f) * (radius + 0.01f) ? share * (1.0f - SEE_LEFT) : 0.0f;
}

// The same for the ring the camera looks out through and what stands in it (the lantern of the lighthouse: Models::SeeRing): all of it goes
// that stands before the upright plane through her, for with her in the lamp room the far side of the ring is her view. `way`: the level
// direction from the camera to her (x, z) and up to how many metres along it from the camera `from` the ring goes. WHY a plane: a distance cut the panes beside her along an arc.
float SeeRing(float3 p, float3 from, float4 ring, float4 up, float4 way)
{
    const float x = p.x - ring.x;
    const float z = p.z - ring.y;
    return sqrt(x * x + z * z) < ring.z + ring.w && p.y > up.x && p.y < up.y && (p.x - from.x) * way.x + (p.z - from.z) * way.y < way.z ? up.z : 0.0f;
}

// How many of a pixel's `samples` a thing is drawn in of which `share` is left. WHY whole samples and no noise: every pixel then has the same
// ones, and the thing is an even veil, as glass is; a share worked out by a pattern of pixels is a cloud of dots.
int SeeSamples(float share, int samples)
{
    return (int)(saturate(share) * (float)samples + 0.5f);
}

#endif
