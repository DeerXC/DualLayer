// squarepaving.hlsli - the paving of the church square (docs/DESIGN.md 7.13): rings of wedge-shaped slabs round a wind rose laid in the middle, a dark band
//                      of small stones round them, and a path worn smooth from the ways to the door. ground.hlsli GroundAlbedo draws it on the kind
//                      "paving" inside the band and nowhere else.
// No moire:            as on the quay (quayjoints.hlsli JointShare): a pixel shows the share of its footprint that lies in a joint, worked out and not
//                      sampled. The tone of a single slab and the points of the rose fade to their mean once a pixel holds a slab.
//                      Rejected: the courses of the quay here too, because two places of one pattern read as one place; a texture, one more file and
//                      one more sampler for a pattern that is a radius and an angle.
// Plain HLSL that is also C++ through tests/hlsl_shim.h (tests/test_style.cpp, TestSquarePaving): scalars only.
#ifndef DL_SQUAREPAVING_HLSLI
#define DL_SQUAREPAVING_HLSLI

#include "quayjoints.hlsli" // JointShare

// KEEP IN SYNC: PAVED church in tools/map/island/land.py, CHURCH_Z in tools/map/island/spec.py (tests/test_style.cpp reads them there). The worn path runs on
// the ways churchroad, church_in and cemetery of tools/map/island/ways.py.
#define SQUARE_X -33.0f     // UNITS: metres: the middle of the square ...
#define SQUARE_Z 4.0f       // UNITS: metres
#define SQUARE_REACH 7.5f   // UNITS: metres: ... and how far its paving goes
#define SQUARE_HEIGHT 24.6f // UNITS: metres: its level
#define SQUARE_DOOR_X -39.5f // UNITS: metres: the church's door, straight west of the middle
#define SQUARE_ROAD_X -25.5f // UNITS: metres: where the road comes in, straight east of it
#define SQUARE_NORTH_Z 11.5f // UNITS: metres: where the way of the north side comes in

#define SQUARE_ROSE 2.05f     // UNITS: metres: the points of the wind rose reach the first ring
#define SQUARE_RINGS 6.05f    // UNITS: metres: the rings of slabs end, the band begins
#define SQUARE_BAND 7.15f     // UNITS: metres: the band ends
#define SQUARE_COURSE 1.0f    // UNITS: metres: the depth of a ring: four of them between the rose and the band
#define SQUARE_SLAB 1.35f     // UNITS: metres: about the length of a slab along its ring; a ring holds a whole number of them
#define SQUARE_SETT 0.55f     // UNITS: metres: the same of a stone of the band
#define SQUARE_JOINT_TONE 0.66f // the colour of a joint, a part of the slab's
#define SQUARE_BAND_TONE 0.58f  // the colour of the band
#define SQUARE_ROSE_DARK 0.72f  // the dark half of a point of the rose
#define SQUARE_ROSE_LIGHT 1.12f // its light half
#define SQUARE_TONES 0.08f     // how far the tone of a slab goes from the plain one, each way, in four steps
#define SQUARE_SUNK 0.12f      // this part of the slabs has sunk and holds the dirt: ...
#define SQUARE_SUNK_TONE 0.80f // ... its tone
#define SQUARE_PLAIN 0.94f     // the slabs beside the worn path, a part of the paving's colour, so that the path is seen
#define SQUARE_WORN_WIDE 0.85f  // UNITS: metres: half the width of the worn path ...
#define SQUARE_WORN_EDGE 0.9f   // UNITS: metres: ... and how far it fades into the paving beside it
#define SQUARE_WORN_LIGHT 1.17f // where feet have polished the stone it is lighter ...
#define SQUARE_WORN_JOINT 0.25f // ... and this much of a joint is left

// How far a place lies from the straight path between two others, in metres.
float PathDistance(float x, float z, float ax, float az, float bx, float bz)
{
    const float dx = bx - ax;
    const float dz = bz - az;
    const float t = saturate(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz));
    const float ox = x - ax - t * dx;
    const float oz = z - az - t * dz;
    return sqrt(ox * ox + oz * oz);
}

// How much the paving is worn at a place, 0 .. 1: most on the way from the road to the door and from the north side to the middle.
float SquareWear(float x, float z)
{
    const float door = PathDistance(x, z, SQUARE_DOOR_X, SQUARE_Z, SQUARE_ROAD_X, SQUARE_Z);
    const float north = PathDistance(x, z, SQUARE_X, SQUARE_NORTH_Z, SQUARE_X - 1.5f, SQUARE_Z); // it turns toward the door before the middle
    return 1.0f - smoothstep(SQUARE_WORN_WIDE - 0.5f * SQUARE_WORN_EDGE, SQUARE_WORN_WIDE + 0.5f * SQUARE_WORN_EDGE, min(door, north));
}

// The wind rose: how light the stone is at the angle `turn` (radians from the east) and the distance `r` of the middle, `pixel` metres of the ground wide.
// Eight points, four long and four short between them, each a light half and a dark half; 1 is the plain slab.
float RoseTone(float turn, float r, float pixel)
{
    const float eighth = 0.78539816f; // UNITS: radians
    const float k = floor(turn / eighth + 0.5f);
    const float off = turn - k * eighth;                    // from the axis of the nearest point
    const bool longer = abs(k - 2.0f * floor(0.5f * k + 0.25f)) < 0.5f; // every second one
    const float reach = longer ? SQUARE_ROSE - 0.1f : 0.62f * SQUARE_ROSE;
    const float along = r * cos(off);
    const float across = abs(r * sin(off));
    const float girth = 0.24f * (longer ? 1.0f : 0.8f) * SQUARE_ROSE; // half its width where it is widest, at a quarter of its reach
    const float wide = min(along * girth / (0.25f * reach), (reach - along) * girth / (0.75f * reach));
    const float w = max(pixel, 1.0e-3f);
    const float inside = saturate((wide - across) / w + 0.5f);
    const float side = saturate(r * sin(off) / w + 0.5f);
    const float mean = 0.5f * (SQUARE_ROSE_DARK + SQUARE_ROSE_LIGHT);
    const float tone = lerp(lerp(SQUARE_ROSE_DARK, SQUARE_ROSE_LIGHT, side), mean, smoothstep(0.2f, 0.8f, w));
    return lerp(1.0f, tone, inside);
}

// How light one slab is among its neighbours: the steps of the golden section, so no two that touch are alike; one in eight has sunk. `slab` its number on its ring, `ring` the ring's.
float SlabTone(float slab, float ring)
{
    const float draw = frac(slab * 0.618034f + ring * 0.381966f + 0.2f);
    if (draw > 1.0f - SQUARE_SUNK)
    {
        return SQUARE_SUNK_TONE;
    }
    return 1.0f + SQUARE_TONES * (2.0f * floor(draw * 4.0f / (1.0f - SQUARE_SUNK)) / 3.0f - 1.0f); // four flat tones
}

// The paving of the church square at a place, x: its colour, a part of the plain paving's; y: the share of the pixel in a joint, where the rain stands.
// `east`, `north`: how many metres of each axis a pixel takes.
float2 SquarePaving(float x, float y, float z, float east, float north)
{
    float joint = 0.0f;
    const float ox = x - SQUARE_X;
    const float oz = z - SQUARE_Z;
    const float r = sqrt(ox * ox + oz * oz);
    if (r > SQUARE_BAND + 1.0f)
    {
        return float2(1.0f, 0.0f);
    }
    const float away = max(r, 0.05f);
    const float radial = (abs(ox) * east + abs(oz) * north) / away; // the pixel's reach outward and round
    const float around = (abs(oz) * east + abs(ox) * north) / away;
    const float turn = atan2(oz, ox);
    const float wear = SquareWear(x, z);
    const float level = 1.0f - smoothstep(0.5f * QUAY_RISE, 2.0f * QUAY_RISE, abs(y - SQUARE_HEIGHT));

    float tone;
    if (r < SQUARE_ROSE)
    {
        tone = RoseTone(turn, r, max(radial, around));
        joint = JointShare(SQUARE_ROSE - r - QUAY_JOINT, 100.0f, radial); // the line round the rose, once
    }
    else
    {
        const bool band = r > SQUARE_RINGS;
        const float deep = band ? 0.5f * (SQUARE_BAND - SQUARE_RINGS) : SQUARE_COURSE;
        const float start = band ? SQUARE_RINGS : SQUARE_ROSE;
        const float ring = floor((r - start) / deep);
        const float middle = start + (ring + 0.5f) * deep;
        const float count = floor(6.2831853f * middle / (band ? SQUARE_SETT : SQUARE_SLAB) + 0.5f);
        const float slab = 6.2831853f / count; // UNITS: radians
        const float at = turn + 3.1415927f + (ring * 0.38f + 1.0f) * slab;
        const float number = floor(at / slab);
        // the joints between the slabs of a ring, in metres along it, and those between the rings
        const float ends = JointShare(at * r, slab * r, around);
        const float rings = JointShare(r - start, deep, radial);
        joint = rings + ends - rings * ends;
        const float plain = smoothstep(0.3f, 1.0f, max(radial, around) / (band ? SQUARE_SETT : SQUARE_SLAB)); // a far pixel holds many slabs
        const float own = lerp(SlabTone(number - count * floor(number / count), ring), lerp(1.0f, SQUARE_SUNK_TONE, SQUARE_SUNK), plain);
        const float edge = saturate((r - SQUARE_RINGS) / max(radial, 1.0e-3f) + 0.5f) * saturate((SQUARE_BAND - r) / max(radial, 1.0e-3f) + 0.5f);
        const float inside = saturate((SQUARE_BAND - r) / max(radial, 1.0e-3f) + 0.5f);
        tone = lerp(1.0f, lerp(SQUARE_PLAIN * own, 1.0f, 0.75f * wear), inside) * lerp(1.0f, SQUARE_BAND_TONE, edge * (1.0f - 0.5f * wear));
        joint *= inside;
    }
    tone *= lerp(1.0f, SQUARE_WORN_LIGHT, wear);
    joint *= level * lerp(1.0f, SQUARE_WORN_JOINT, wear);
    return float2(lerp(1.0f, tone * lerp(1.0f, SQUARE_JOINT_TONE, joint), level), joint);
}

#endif
