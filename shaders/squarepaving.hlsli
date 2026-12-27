// squarepaving.hlsli - the paving of the church square (docs/DESIGN.md 7.13): rings of wedge-shaped slabs round a wind rose laid in the middle, a dark band
//                      of small stones round them, and a way of light slabs between two kerbs, from the road to the door. ground.hlsli GroundAlbedo draws it on the kind
//                      "paving" inside the band and nowhere else.
// No moire:            joints.hlsli JointShare: a pixel shows the share of its footprint that lies in a joint, worked out and not
//                      sampled. The tone of a single slab and the points of the rose fade to their mean once a pixel holds a slab.
//                      Rejected: straight courses as on the quay, because two places of one pattern read as one place; a texture, one more file and
//                      one more sampler for a pattern that is a radius and an angle.
// Plain HLSL that is also C++ through tests/hlsl_shim.h (tests/test_style.cpp, TestSquarePaving): scalars only.
#ifndef DL_SQUAREPAVING_HLSLI
#define DL_SQUAREPAVING_HLSLI

#include "joints.hlsli" // JointShare

// KEEP IN SYNC: PAVED church in tools/map/island/land.py, CHURCH_Z in tools/map/island/spec.py (tests/test_style.cpp reads them there). The way lies on
// the line of the road and the door (churchroad and church_in of tools/map/island/ways.py), due east and west of the middle.
#define SQUARE_X -33.0f     // UNITS: metres: the middle of the square ...
#define SQUARE_Z 4.0f       // UNITS: metres
#define SQUARE_REACH 7.5f   // UNITS: metres: ... and how far its paving goes
#define SQUARE_HEIGHT 24.6f // UNITS: metres: its level

#define SQUARE_ROSE 2.05f     // UNITS: metres: the points of the wind rose reach the first ring
#define SQUARE_RINGS 6.05f    // UNITS: metres: the rings of slabs end, the band begins
#define SQUARE_BAND 7.15f     // UNITS: metres: the band ends
#define SQUARE_COURSE 1.0f    // UNITS: metres: the depth of a ring: four of them between the rose and the band
#define SQUARE_SLAB 1.35f     // UNITS: metres: about the length of a slab along its ring; a ring holds a whole number of them
#define SQUARE_SETT 0.55f     // UNITS: metres: the same of a stone of the band
#define SQUARE_JOINT_TONE 0.66f // the colour of a joint, a part of the slab's
#define SQUARE_BAND_TONE 0.58f  // the colour of the band
#define SQUARE_ROSE_DARK 0.60f  // the dark half of a point of the rose
#define SQUARE_ROSE_LIGHT 1.16f // its light half
#define SQUARE_RISE 0.02f      // UNITS: metres: this far over or under it the ground is a bank or a step, without the pattern
#define SQUARE_TONES 0.08f     // how far the tone of a slab goes from the plain one, each way, in four steps
#define SQUARE_SUNK 0.12f      // this part of the slabs has sunk and holds the dirt: ...
#define SQUARE_SUNK_TONE 0.80f // ... its tone
#define SQUARE_PLAIN 0.94f     // the slabs beside the way, a part of the paving's colour, so that the way is seen
#define SQUARE_WAY 0.95f       // UNITS: metres: half the width of the way to the door ...
#define SQUARE_WAY_SLAB 0.9f  // UNITS: metres: ... the depth of its slabs, each from kerb to kerb ...
#define SQUARE_WAY_LIGHT 1.16f // ... a clear step lighter than the rings
#define SQUARE_KERB 0.30f      // UNITS: metres: the width of the row of small stones on each side of it ...
#define SQUARE_KERB_TONE 0.60f // ... and its tone, about the band's
#define SQUARE_PALE 0.62f      // 0 .. 1: how much of the hue of the ways' sandy stone the square's limestone has lost. TUNE: 0 is mud in the evening's shade, 1 concrete at noon
#define SQUARE_LIFT 1.07f      // how much lighter it is than that stone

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

// The share of a pixel `pixel` metres wide that lies on the limestone of the square: its rings and its band, at its level.
float SquareStone(float x, float y, float z, float pixel)
{
    const float ox = x - SQUARE_X;
    const float oz = z - SQUARE_Z;
    const float r = sqrt(ox * ox + oz * oz);
    const float level = 1.0f - smoothstep(0.5f * SQUARE_RISE, 2.0f * SQUARE_RISE, abs(y - SQUARE_HEIGHT));
    return level * saturate((SQUARE_BAND - r) / max(pixel, 1.0e-3f) + 0.5f);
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
    const float level = 1.0f - smoothstep(0.5f * SQUARE_RISE, 2.0f * SQUARE_RISE, abs(y - SQUARE_HEIGHT));

    float tone;
    if (r < SQUARE_ROSE)
    {
        tone = RoseTone(turn, r, max(radial, around));
        joint = JointShare(SQUARE_ROSE - r - PAVING_JOINT, 100.0f, radial); // the line round the rose, once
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
        tone = SQUARE_PLAIN * own * lerp(1.0f, SQUARE_BAND_TONE, edge);
        // the way to the door goes over the rings and the band: slabs from kerb to kerb, a row of the band's stones on each side
        const float across = abs(oz);
        const float narrow = max(north, 1.0e-3f);
        const float slabs = saturate((SQUARE_WAY - across) / narrow + 0.5f);
        const float whole = saturate((SQUARE_WAY + SQUARE_KERB - across) / narrow + 0.5f);
        const float spacing = lerp(SQUARE_SETT, SQUARE_WAY_SLAB, slabs);
        const float distant = smoothstep(0.3f, 1.0f, east / spacing);
        const float lines = JointShare(ox, SQUARE_WAY_SLAB, east);
        const float sides = JointShare(across - SQUARE_WAY, 100.0f, north);
        const float stones = JointShare(ox, SQUARE_SETT, east);
        const float light = SQUARE_WAY_LIGHT * lerp(lerp(1.0f, SlabTone(floor(ox / SQUARE_WAY_SLAB) + 20.0f, 3.0f), 0.4f), 1.0f, distant);
        const float dark = SQUARE_KERB_TONE * lerp(SlabTone(floor(ox / SQUARE_SETT) + 40.0f, oz > 0.0f ? 1.0f : 2.0f), 1.0f, distant);
        tone = lerp(tone, lerp(dark, light, slabs), whole);
        joint = lerp(joint, lerp(stones + sides - stones * sides, lines, slabs), whole);
        tone = lerp(1.0f, tone, inside);
        joint *= inside;
    }
    joint *= level;
    return float2(lerp(1.0f, tone * lerp(1.0f, SQUARE_JOINT_TONE, joint), level), joint);
}

#endif
