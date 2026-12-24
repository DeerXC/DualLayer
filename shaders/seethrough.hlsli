// seethrough.hlsli - what stands between the camera and the traveller is seen through (docs/DESIGN.md 3.7).
// Purpose:  a post, a lamp, a beam or a branch has no body the camera's ray stops at (scene/Camera.h), or is too thin to be worth a
//           jump of the camera. It is drawn with a soft hole through which she is seen.
// Used by:  models.hlsl PSTownNear (the squares of the town between the eye and her: render/ModelsScene.cpp DrawBatch), plants.hlsli.
// Written in the subset of HLSL that is also C++ (tests/test_look.cpp runs it).
// UNITS:    metres. Space: left-handed, +Y up.
#ifndef DL_SEETHROUGH_HLSLI
#define DL_SEETHROUGH_HLSLI

static const float SEE_LOW = 0.35f;   // the part of her the hole keeps free, over her feet: from the shins ...
static const float SEE_HIGH = 1.55f;  // ... to over the head
static const float SEE_WHOLE = 0.28f; // the hole is whole for a ray that passes her this near ...
static const float SEE_EDGE = 0.60f;  // ... and ends here
static const float SEE_BEFORE = 0.35f; // what is nearer to her than this along the ray stays: what she leans on or holds
static const float SEE_CLEAR = 0.90f; // ... and what is this far before her is seen through whole
static const float SEE_LEFT = 0.12f;  // the share of the thing that stays in the hole, so that it does not seem to be gone

// How much of the thing at `p` is left out, 0 .. 1, for a camera at `from` and a figure whose feet are at `feet`. The distance is that of
// the ray of sight from her upright axis, so the hole has her shape on the screen at every distance of the thing.
float SeeThrough(float3 p, float3 from, float3 feet)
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
    const float missY = max(max(height - SEE_HIGH, SEE_LOW - height), 0.0f);
    const float miss = sqrt(missX * missX + missY * missY + missZ * missZ);
    const float hole = 1.0f - smoothstep(SEE_WHOLE, SEE_EDGE, miss);
    const float before = smoothstep(SEE_BEFORE, SEE_CLEAR, along - metres);
    return hole * before * (1.0f - SEE_LEFT);
}

#endif
