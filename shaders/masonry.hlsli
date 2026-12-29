// masonry.hlsli - the face of a dry-stone wall (docs/DESIGN.md 7.13): stones of two sizes laid in courses. models.hlsl PSMain draws it on what is
//                 made of the role "masonry" (knobs.x 3, scene/SceneData.h kMatMasonry).
// Method:         the wall is cut into rows of two courses, each row into bays of uneven length. A short bay is one tall stone by chance; any other is two
//                 courses, and a course of a long bay is two stones side by side. Every cut is a cut of a length in two parts that are both long enough, so
//                 there is no sliver and no stone with three corners.
// Along the wall: the place along a wall is measured on the one of four level axes (45 degrees apart) that lies nearest to it, so the stones run on round a
//                 gentle bend and only at a corner of the wall do they begin anew, as a mason's do.
//                 Rejected: cells in space that the wall cuts (a Voronoi diagram of the plan), because a cell cut near its corner is a splinter.
// Relief:         the edges of a stone are painted: a lighter brow, a darker foot. For the lamps alone they lean out too (Paint.up, Paint.side; Surface.relief).
//                 Rejected for the sun: it has three tones with hard borders, and on a wall near a border every edge jumped to the next tone, a shining frame.
//                 The joint is a deeper, warmer colour of the wall, faint here and there, and no black line.
// No moire:       a joint is never drawn thinner than a pixel, only fainter, and where a pixel holds a stone the wall is its mean tone (MASONRY_TONE_MEAN).
// Plain HLSL that is also C++ through tests/hlsl_shim.h (tests/test_style.cpp, TestMasonry): scalars only.
// Needs:          shaders/lighting.hlsli (Hash21Exact, CloudNoise) and shaders/paintwork.hlsli (Paint) first.
#ifndef DL_MASONRY_HLSLI
#define DL_MASONRY_HLSLI

#define MASONRY_ROW 0.48f          // UNITS: metres: the mean height of a row, two courses
#define MASONRY_UNEVEN 0.20f       // how far the line between two rows is moved up or down by chance, a part of a row from the lowest to the highest
#define MASONRY_WAVE 0.12f         // how far a row rises and sinks along the wall, a part of a row
#define MASONRY_WAVE_LONG 3.1f     // UNITS: metres: the length of that wave
#define MASONRY_BAY 0.95f          // UNITS: metres: the mean length of a bay
#define MASONRY_LOOSE 0.50f        // how far the cut between two bays is moved by chance, a part of a bay (under 1: no bay is shorter than 1 - this)
#define MASONRY_TALL 0.42f         // the share of the short bays that are one tall stone ...
#define MASONRY_SHORT 0.90f        // UNITS: metres: ... a bay under this length being short
#define MASONRY_SPLIT 0.62f        // UNITS: metres: a course of a bay longer than this is two stones
#define MASONRY_ROUND 0.045f       // UNITS: metres: the radius of the corners of a stone, and how wide its edge leans
#define MASONRY_EDGE_TONE 0.08f    // how much lighter the brow of a stone is painted, and how much darker its foot
#define MASONRY_LEAN 0.42f         // how far an edge leans, a part of the length of the normal
#define MASONRY_FLAT 0.05f         // how far the face of a stone leans by chance
#define MASONRY_HAND 0.018f        // UNITS: metres: how far a line drawn by hand strays
#define MASONRY_JOINT 0.017f       // UNITS: metres: the width of a joint
#define MASONRY_JOINT_TONE 0.62f   // the colour of a joint, a part of the stone's ...
#define MASONRY_JOINT_WARM 0.07f   // ... and how much warmer it is
#define MASONRY_TONE_LOW 0.89f     // the darkest stone, a part of the wall's colour ...
#define MASONRY_TONE_HIGH 1.09f    // ... and the lightest
#define MASONRY_WARM 0.045f        // how much warmer or cooler a stone is than the wall
#define MASONRY_PATCH 0.09f        // how much lighter or darker a wall is over metres, from the darkest patch to the lightest
#define MASONRY_TONE_MEAN 0.96f    // the mean of the wall with its joints (TestMasonry)

// The level axis (x, z) along which the stones of a wall with the normal (nx, nz) are laid: of the four, the nearest to the wall.
float2 MasonryAxis(float nx, float nz)
{
    const float half2 = 0.70710678f;
    float2 axis = float2(1.0f, 0.0f);
    float best = abs(nz); // |the wall's direction (-nz, nx) . (1, 0)|
    if (abs(nx) > best)
    {
        best = abs(nx);
        axis = float2(0.0f, 1.0f);
    }
    if (abs(nx - nz) * half2 > best)
    {
        best = abs(nx - nz) * half2;
        axis = float2(half2, half2);
    }
    if (abs(nx + nz) * half2 > best)
    {
        axis = float2(half2, -half2);
    }
    return axis;
}

// The cut before bay number `bay` of row `row`, in bays.
float MasonryCut(float bay, float row)
{
    return bay + MASONRY_LOOSE * (Hash21Exact(bay + 13.0f, 3.0f * row + 1.0f) - 0.5f);
}

// The line under row number `row`, in rows.
float MasonryLine(float row)
{
    return row + MASONRY_UNEVEN * (Hash21Exact(row, 7.0f) - 0.5f);
}

// The stone at `along` metres on the axis of the wall and the height y: the distances in metres to its two ends (left, right) and to its bed and its top, and
// its own chance, 0 .. 1.
struct Stone
{
    float left;
    float right;
    float bed;
    float top;
    float chance;
};

Stone MasonryStone(float along, float y)
{
    const float level = y / MASONRY_ROW + MASONRY_WAVE * CloudNoise(along / MASONRY_WAVE_LONG, 0.5f);
    float row = floor(level);
    if (level < MasonryLine(row))
    {
        row -= 1.0f;
    }
    else if (level >= MasonryLine(row + 1.0f))
    {
        row += 1.0f;
    }
    const float place = along / MASONRY_BAY + 0.618f * row;
    float bay = floor(place);
    if (place < MasonryCut(bay, row))
    {
        bay -= 1.0f;
    }
    else if (place >= MasonryCut(bay + 1.0f, row))
    {
        bay += 1.0f;
    }
    Stone s;
    s.bed = (level - MasonryLine(row)) * MASONRY_ROW;
    s.top = (MasonryLine(row + 1.0f) - level) * MASONRY_ROW;
    s.left = (place - MasonryCut(bay, row)) * MASONRY_BAY;
    s.right = (MasonryCut(bay + 1.0f, row) - place) * MASONRY_BAY;
    const float length = s.left + s.right;
    const float height = s.bed + s.top;
    float key = 0.0f;
    const float chance = Hash21Exact(bay + 5.0f, row + 41.0f);
    if (length >= MASONRY_SHORT || chance > MASONRY_TALL)
    {
        const float middle = height * (0.40f + 0.20f * frac(chance * 17.3f)); // the bed between the two courses
        key = s.bed < middle ? 1.0f : 2.0f;
        if (s.bed < middle)
        {
            s.top = middle - s.bed;
        }
        else
        {
            s.bed = s.bed - middle;
        }
        if (length > MASONRY_SPLIT)
        {
            // the lower cut lies left of the middle and the upper one right of it, or the other way about: no joint runs through both
            const float share = 0.09f + 0.10f * Hash21Exact(bay + 71.0f * key, row);
            const float cut = length * (0.5f + ((key > 1.5f) == (frac(chance * 5.7f) > 0.5f) ? share : -share));
            if (s.left < cut)
            {
                s.right = cut - s.left;
            }
            else
            {
                s.left = s.left - cut;
                key += 2.0f;
            }
        }
    }
    s.chance = Hash21Exact(bay + 19.0f * key, row + 11.0f);
    return s;
}

// How far an edge `d` metres away leans the surface, 1 at the edge.
float MasonryEdge(float d)
{
    return 1.0f - smoothstep(0.0f, MASONRY_ROUND, d);
}

// The paint of the wall at the point (x, y, z) of a surface with the unit normal (nx, ny, nz), for a pixel `pixel` metres wide on it. `side` is along MasonryAxis.
Paint MasonryAt(float x, float y, float z, float nx, float ny, float nz, float pixel)
{
    const float2 axis = MasonryAxis(nx, nz);
    const float run = x * axis.x + z * axis.y;
    const float hand = MASONRY_HAND * 2.0f;
    const Stone s = MasonryStone(run + hand * (CloudNoise(run * 3.1f, y * 4.3f) - 0.5f), y + hand * (CloudNoise(run * 2.7f + 9.0f, y * 3.7f) - 0.5f));
    // the distance to the nearest joint, the corners rounded
    const float end = min(s.left, s.right);
    const float bed = min(s.bed, s.top);
    const float ex = max(MASONRY_ROUND - end, 0.0f);
    const float ey = max(MASONRY_ROUND - bed, 0.0f);
    const float off = ex > 0.0f || ey > 0.0f ? MASONRY_ROUND - sqrt(ex * ex + ey * ey) : min(end, bed);
    // the share of the pixel in the joint: a line of MASONRY_JOINT seen through a pixel is at most as strong as the part of the pixel it fills
    const float wide = max(MASONRY_JOINT, pixel);
    const float lost = lerp(0.45f, 1.0f, smoothstep(0.30f, 0.55f, CloudNoise(run * 1.3f + 4.0f, y * 1.9f)));
    const float level = smoothstep(0.55f, 0.75f, abs(ny)); // the top of a wall is one with the stones under it: no joints
    const float joint = saturate((0.5f * wide - off) / max(pixel, 0.25f * MASONRY_JOINT) + 0.5f) * (MASONRY_JOINT / wide) * lost * (1.0f - level);
    const float wash = MASONRY_PATCH * (CloudNoise(run / 2.3f, y / 1.7f) - 0.5f);
    const float stone = lerp(MASONRY_TONE_LOW, MASONRY_TONE_HIGH, lerp(s.chance, 0.5f, level)) + wash +
                        MASONRY_EDGE_TONE * (MasonryEdge(s.top) - MasonryEdge(s.bed)) * (1.0f - level);
    // from a pixel of a sixth of a row on, the stones melt into the wall's mean tone
    const float close = 1.0f - smoothstep(0.17f, 0.50f, pixel / MASONRY_ROW);
    const float relief = (1.0f - smoothstep(0.25f, 0.8f, pixel / MASONRY_ROUND)) * (1.0f - level);
    Paint paint;
    paint.tone = lerp(MASONRY_TONE_MEAN, stone * lerp(1.0f, MASONRY_JOINT_TONE, joint), close);
    paint.warm = close * (MASONRY_WARM * (2.0f * frac(s.chance * 37.3f) - 1.0f) * (1.0f - level) + MASONRY_JOINT_WARM * joint);
    paint.shine = 0.0f;
    paint.power = 1.0f;
    paint.up = relief * (MASONRY_LEAN * (MasonryEdge(s.top) - MasonryEdge(s.bed)) + MASONRY_FLAT * (2.0f * frac(s.chance * 91.7f) - 1.0f));
    paint.side = relief * (MASONRY_LEAN * (MasonryEdge(s.right) - MasonryEdge(s.left)) + MASONRY_FLAT * (2.0f * frac(s.chance * 53.9f) - 1.0f));
    return paint;
}

#endif
