// surge.hlsli - the storm surge that runs over the quay in the opening (docs/DESIGN.md 5.1, beat 5): a bank of water that comes in from
//               the open sea, a steep face with a flat top behind it and two smaller crests on the top.
// The shape:    a step that travels. `behind` = front(t) - z is how far a place lies behind the front (z grows from the sea to the houses);
//               the height is the surge's rise times smoothstep over the face, so one function of the place and the time says where the water
//               stands. The swell of seawaves.hlsli is added on top of it.
// The bounds:   only the water before the quay and on it rises: the bank fades out to the sides, out to sea and at the foot of the terrace,
//               so the far sea (drawn by the sky's pass on the plane of the sea's level) stays as it is and shows no edge.
// The caller:   says the seconds since the surge began (Models::SetSurge, 0: none). Stateless: every frame is the same function of the time.
// Rejected:     the whole sea raised by one number: from above the quay it is a flat plate that comes up out of the ground, and the horizon
//               rises with it.
// Needs:        shaders/lighting.hlsli (CloudNoise) and shaders/seawaves.hlsli (SeaMove) first; scalar arithmetic: tests/test_sea.cpp reads it as C++.
#ifndef DL_SURGE_HLSLI
#define DL_SURGE_HLSLI

// UNITS: metres, seconds. TUNE: all of them
#define SURGE_RISE 2.6f    // the water over the sea's level behind the face: 1.6 m over the quay's floor
#define SURGE_STAYS 0.8f   // the part of the rise that is left once it has run back
#define SURGE_FROM -58.0f  // z of the front at 0 s, outside the mole
#define SURGE_SPEED 9.5f   // the pace of the front: at the quay's edge after 3.4 s
#define SURGE_FACE 3.6f    // the steep face, from its foot to the top
#define SURGE_CREST 1.4f   // the first crest over the top; each one after it has SURGE_NEXT of it
#define SURGE_NEXT 0.7f
#define SURGE_FOAM_NEXT 0.5f // ... and this much of its foam
#define SURGE_APART 15.0f  // from one crest to the next
#define SURGE_CRESTS 3
// How much more light a metre of it takes than one of the still sea: sand and torn weed, which hide the stones.
#define SURGE_MURK 30.0f
#define SURGE_CALM 15.0f   // so far behind the front the water begins to calm, and three times as far it mirrors the town again
#define SURGE_BENT 5.2f    // the farthest the noise of SurgeBehind moves the front
#define SURGE_COVERS 0.8f  // the depth from which on it hides what lies in it
#define SURGE_HULL 1.6f    // from the middle of a boat to where the water that carries it is read
#define SURGE_LEAN 0.4f    // the steepest a boat leans: 22 degrees
#define SURGE_ROLLS 2.1f   // how much more a boat leans than the swell under it, as it rolls on. TUNE: 1 .. 2.5
// The middle of the stage of the festival (tools/map/island/spec.py STAGE c), with which the lanterns on it ride; tests/test_sea.cpp holds it
// against the boats of the town.
#define SURGE_STAGE_X -2.2f
#define SURGE_STAGE_Z -32.5f
// The middle of its outer boat where the storm left her (spec.STAGE_STORM sail), and her share of the swell: the rags of the sail ride with her.
#define SURGE_LOST_X -1.0f
#define SURGE_LOST_Z -38.2f
#define SURGE_LOST_SHARE 0.5f
// KEEP IN SYNC: kRidesFrom and kRideSteps in src/render/StaticBatch.h: the vertex of a boat has in uv.x the x of its middle, this once, and
// this once more for each of the steps in which the swell takes it, from 0 (the stage: people stand on it) to SURGE_STEPS (all of the swell).
#define SURGE_RIDES_FROM -1000.0f
#define SURGE_STEPS 32.0f
#define SURGE_MIDDLE 6.0f  // x of the middle of the quay ...
#define SURGE_WIDE 46.0f   // ... to where the bank is whole on both sides, and it is gone SURGE_FADE farther
#define SURGE_FADE 34.0f
#define SURGE_SEA -66.0f   // z where the bank begins to fade out to sea
#define SURGE_WALL -13.0f  // z of the foot of the terrace, behind the fronts of the quay's houses

// How far the place at rest z lies behind the front at `t` seconds; the front is not straight: a slow noise bends it by
// some metres, a finer one, which changes as it runs, puts tongues on it.
float SurgeBehind(float x, float z, float t)
{
    const float bend = 7.0f * (CloudNoise(0.06f * x + 2.3f, 0.7f) - 0.5f) + 3.4f * (CloudNoise(0.29f * x - 1.7f, 0.5f * t) - 0.5f);
    return SURGE_FROM + SURGE_SPEED * t + bend - z;
}

// How far crest i stands from the place `behind` metres behind the front (0 on the crest, less before it).
float SurgeFromCrest(float behind, int i)
{
    return behind - SURGE_FACE - SURGE_APART * (float)i;
}

// The metres the surge adds to the sea at the place at rest (x, z), `t` seconds after it began (0 or less: none).
float SurgeHeight(float x, float z, float t)
{
    if (t <= 0.0f)
    {
        return 0.0f;
    }
    const float behind = SurgeBehind(x, z, t);
    if (behind <= 0.0f)
    {
        return 0.0f;
    }
    float high = SURGE_RISE * lerp(1.0f, SURGE_STAYS, smoothstep(6.0f, 11.0f, t)) * smoothstep(0.0f, SURGE_FACE, behind);
    float crest = SURGE_CREST;
    for (int i = 0; i < SURGE_CRESTS; ++i)
    {
        const float d = SurgeFromCrest(behind, i) / 2.6f;
        high += crest * exp(-d * d);
        crest *= SURGE_NEXT;
    }
    const float sides = 1.0f - smoothstep(SURGE_WIDE, SURGE_WIDE + SURGE_FADE, abs(x - SURGE_MIDDLE));
    const float sea = smoothstep(SURGE_SEA - SURGE_FADE, SURGE_SEA, z);
    const float wall = 1.0f - smoothstep(SURGE_WALL, SURGE_WALL + 5.0f, z);
    return high * sides * sea * wall * smoothstep(0.0f, 1.2f, t);
}

// The slope of the bank over x and z, by differences: metres a metre.
float2 SurgeSlope(float x, float z, float t)
{
    const float e = 0.25f;
    const float here = SurgeHeight(x, z, t);
    return float2((SurgeHeight(x + e, z, t) - here) / e, (SurgeHeight(x, z + e, t) - here) / e);
}

// The metres of the still sea that `depth` metres of water count for where the surge stands `high` over it
// (reflect.hlsli SeaUp). WHY: the clear water of the harbour showed the stones under the surge, and the pale coping, a
// metre wide, stood in it as a band with hard edges.
float SurgeMurk(float depth, float high)
{
    return depth * (1.0f + SURGE_MURK * saturate(high));
}

// How much of the town's image the surge leaves at (x, z), 1 all of it: its face is broken water, and so is the water it has just run over, which
// lies level but has not calmed yet. Without the second the boats stood in it as clear shapes, a mirror half a second behind a wave.
// `slope` is SurgeSlope there.
float SurgeMirror(float x, float z, float t, float2 slope)
{
    const float face = 0.7f * saturate(2.0f * length(slope));
    // where the front is long past, and before there is one, the noise that bends it is not asked: it moves it by SURGE_BENT at most
    if (t <= 0.0f || SURGE_FROM + SURGE_SPEED * t - SURGE_BENT - z > 3.0f * SURGE_CALM)
    {
        return 1.0f - face;
    }
    const float churned = saturate(SurgeHeight(x, z, t)) * (1.0f - smoothstep(SURGE_CALM, 3.0f * SURGE_CALM, SurgeBehind(x, z, t)));
    return 1.0f - max(face, 0.9f * churned);
}

// Whether the surge hides what stands at p from every eye over the water, `level` the height of the still sea: it lies deeper under the surge
// than the swell can lower it (SURGE_COVERS), and through so much of that water (SurgeMurk) nothing of it is left in eight bits. The sea is
// drawn over it later, so its light need not be worked out: in the picture of the flooded quay that is most of the ground.
bool SurgeHides(float3 p, float level, float t)
{
    const float high = SurgeHeight(p.x, p.z, t);
    return high > SURGE_COVERS && p.y < level + high - SURGE_COVERS;
}

// How the surge carries a boat whose middle floats at (x, z): x the metres it is lifted, y and z the slopes it leans by
// over x and z (the tangent of the lean, SURGE_LEAN at most). The mean and the differences of the water a hull's half
// away on four sides: at its middle alone the steep face threw a boat up in one frame. One answer a boat, so none is
// bent; it is never moved along, so none comes onto the quay.
float3 SurgeRide(float x, float z, float t)
{
    const float east = SurgeHeight(x + SURGE_HULL, z, t);
    const float west = SurgeHeight(x - SURGE_HULL, z, t);
    const float north = SurgeHeight(x, z + SURGE_HULL, t);
    const float south = SurgeHeight(x, z - SURGE_HULL, t);
    const float2 slope = float2((east - west) / (2.0f * SURGE_HULL), (north - south) / (2.0f * SURGE_HULL));
    const float held = min(1.0f, SURGE_LEAN / max(length(slope), 1.0e-4f));
    return float3(0.25f * (east + west + north + south), held * slope.x, held * slope.y);
}

// What uv.x of the vertex of a boat holds: x of the boat's middle, and the share of the swell that the vertex takes (0 .. 1).
float2 RideShare(float ride)
{
    const float steps = floor(ride / SURGE_RIDES_FROM + 0.5f); // 1 and more: the x of a boat is under 500 m
    return float2(ride - SURGE_RIDES_FROM * steps, (steps - 1.0f) / SURGE_STEPS);
}

// How the everyday swell (seawaves.hlsli SeaMove, `sea` its height, length and bearing) carries a boat whose middle floats at (x, z), as
// SurgeRide: a boat at its moorings heaves and rolls with the water beside it, a little more than the water leans. How much of it a boat or
// the end of a rope takes is in its vertices (RideShare).
float3 SwellRide(float x, float z, float t, float3 sea)
{
    const float east = SeaMove(x + SURGE_HULL, z, t, sea.x, sea.y, sea.z, 0.0f).y;
    const float west = SeaMove(x - SURGE_HULL, z, t, sea.x, sea.y, sea.z, 0.0f).y;
    const float north = SeaMove(x, z + SURGE_HULL, t, sea.x, sea.y, sea.z, 0.0f).y;
    const float south = SeaMove(x, z - SURGE_HULL, t, sea.x, sea.y, sea.z, 0.0f).y;
    const float lean = SURGE_ROLLS / (2.0f * SURGE_HULL);
    return float3(0.25f * (east + west + north + south), lean * (east - west), lean * (north - south));
}

// The foam of the surge, how much of it covers the water (0 .. 1, never whole: the shape of the wave stays seen through it): on the lip
// of each crest, spilling down the upper part of its face, and behind it strips that lie along the way the water runs and tear apart.
// The face below the lip stays dark water. WHY: foam over the whole face is a white sheet, and its height is lost.
float SurgeFoam(float x, float z, float t)
{
    const float behind = SurgeBehind(x, z, t);
    if (t <= 0.0f || SurgeHeight(x, z, t) < 0.4f)
    {
        return 0.0f;
    }
    const float run = z - 0.6f * SURGE_SPEED * t; // the strips are carried in, slower than the front
    const float bent = x + 1.6f * CloudNoise(0.31f * x + 4.0f, 0.23f * run); // ... and bent, or they show the squares of the noise
    const float torn = 0.55f * CloudNoise(0.8f * bent, 0.3f * run) + 0.3f * CloudNoise(1.9f * bent + 5.1f, 0.9f * run - 3.7f) +
                       0.15f * CloudNoise(5.3f * bent - 2.2f, 3.1f * run + 6.4f);
    float lip = 0.0f;
    float share = 1.0f;
    for (int i = 0; i < SURGE_CRESTS; ++i)
    {
        const float d = SurgeFromCrest(behind, i);
        lip = max(lip, share * smoothstep(-0.55f * SURGE_FACE, -0.1f * SURGE_FACE, d) * (1.0f - smoothstep(0.0f, 5.5f, d)));
        share *= SURGE_FOAM_NEXT;
    }
    const float thread = 1.0f - smoothstep(0.0f, 0.5f, abs(behind - 0.35f)); // a broken line where the foot meets the dry stone
    const float cover = smoothstep(0.0f, 0.22f, max(lip, 0.75f * thread) - lerp(1.05f, 0.3f, torn));
    // threads that hang from the lip down the first face: the lower, the less of the noise is over the cut, so each one narrows to a point and
    // has a length of its own. WHY: of one width from the foot to the lip they stood on the face as a row of bars
    const float up = saturate(behind / SURGE_FACE); // 0 at the foot of the face, 1 at its top
    const float cut = lerp(0.95f, 0.52f, up);
    const float strands = 0.6f * CloudNoise(2.7f * bent, 0.5f * run) + 0.4f * CloudNoise(8.3f * bent + 3.1f, 0.9f * run); // broad ones and fine ones
    const float hang = smoothstep(0.3f, 0.7f, up) * (1.0f - smoothstep(0.9f * SURGE_FACE, 1.3f * SURGE_FACE, behind));
    const float threads = 0.26f * hang * smoothstep(cut, cut + 0.16f, strands);
    return max(threads, cover * lerp(0.35f, 0.75f, CloudNoise(3.7f * bent + 1.1f, 2.6f * run)));
}

#endif
