// masonry.hlsli - the face of a dry-stone wall (docs/DESIGN.md 7.13): stones in rough courses, each stone a flat tone of its own, the joint
//                 between them dark. models.hlsl PSMain draws it on what is made of the role "masonry" (knobs.x 3, scene/SceneData.h kMatMasonry).
// Method:         the stones are cells in space and not a picture laid on the wall. The height gives the course; within a course the plan (x, z) is
//                 cut into the cells of points moved about by chance (a Voronoi diagram), another cut for each course, so no joint runs through
//                 two courses. A wall shows where it cuts these cells, so the stones run on round a bend and over the top without a seam.
//                 Rejected: a texture along the wall, because the town file has no place on the wall for a polygon, and at each metre
//                 of a bending wall the picture would break.
// Joints:         the border between two cells is an upright plane. Where a wall cuts it at a slant, the distance to it is divided by the sine of the angle
//                 between them, so a joint has one width on every wall, and on a level top only the borders of the cells show, not the courses.
// No moire:       a joint is never drawn thinner than a pixel, only fainter, and where a pixel holds a stone the wall is its mean tone (MASONRY_TONE_MEAN).
// Plain HLSL that is also C++ through tests/hlsl_shim.h (tests/test_style.cpp, TestMasonry): scalars only.
// Needs:          shaders/lighting.hlsli (Hash21Exact, CloudNoise) first.
#ifndef DL_MASONRY_HLSLI
#define DL_MASONRY_HLSLI

#define MASONRY_COURSE 0.19f       // UNITS: metres: the mean height of a course
#define MASONRY_UNEVEN 0.36f       // how far the line between two courses is moved up or down by chance, a part of a course from the lowest to the highest
#define MASONRY_WAVE 0.30f         // how far a course rises and sinks along the wall, a part of a course
#define MASONRY_WAVE_LONG 2.3f     // UNITS: metres: the length of that wave
#define MASONRY_LONG 0.36f         // UNITS: metres: the mean length of a stone
#define MASONRY_LOOSE 0.80f        // how far a stone's point may lie from the middle of its square of the plan, a part of the square (1: anywhere in it)
#define MASONRY_JOINT 0.020f       // UNITS: metres: the width of a joint
#define MASONRY_JOINT_TONE 0.58f   // the colour of a joint, a part of the stone's
#define MASONRY_TONE_LOW 0.80f     // the darkest stone, a part of the wall's colour ...
#define MASONRY_TONE_HIGH 1.16f    // ... and the lightest
#define MASONRY_TONE_MEAN 0.91f    // the mean of the wall with its joints (TestMasonry)

// The line under course number `c`, in courses.
float MasonryLine(float c)
{
    return c + MASONRY_UNEVEN * (Hash21Exact(c, 7.0f) - 0.5f);
}

// A distance to a plane as it is measured along a surface: `cosine` between the plane's normal and the surface's.
float MasonryAlong(float distance, float cosine)
{
    return distance / sqrt(max(1.0f - cosine * cosine, 1.0e-4f));
}

// The stone at the point (x, y, z) of a surface with the unit normal (nx, ny, nz): x how far the point lies from the middle of the nearest joint, in
// metres along the surface; y the stone's own chance, 0 .. 1.
float2 MasonryStone(float x, float y, float z, float nx, float ny, float nz)
{
    const float level = y / MASONRY_COURSE + MASONRY_WAVE * CloudNoise(x / MASONRY_WAVE_LONG, z / MASONRY_WAVE_LONG);
    float course = floor(level);
    if (level < MasonryLine(course))
    {
        course -= 1.0f;
    }
    else if (level >= MasonryLine(course + 1.0f))
    {
        course += 1.0f;
    }
    const float bed = MasonryAlong(min(level - MasonryLine(course), MasonryLine(course + 1.0f) - level) * MASONRY_COURSE, ny);
    // the plan in squares of the length of a stone, moved for each course; the two points nearest to (u, w)
    const float u = x / MASONRY_LONG + 0.37f * course;
    const float w = z / MASONRY_LONG + 0.61f * course;
    const float iu = floor(u);
    const float iw = floor(w);
    float near2 = 1.0e6f; // the square of the distance to the nearest point, and that point
    float nearU = 0.0f;
    float nearW = 0.0f;
    float next2 = 1.0e6f; // the same of the second
    float nextU = 0.0f;
    float nextW = 0.0f;
    float tone = 0.0f;
    for (uint k = 0; k < 9; ++k)
    {
        const float cu = iu + (float)(k % 3) - 1.0f;
        const float cw = iw + (float)(k / 3) - 1.0f;
        const float chance = Hash21Exact(cu + 57.0f * course, cw);
        const float pu = cu + 0.5f + MASONRY_LOOSE * (chance - 0.5f);
        const float pw = cw + 0.5f + MASONRY_LOOSE * (frac(chance * 91.7f) - 0.5f);
        const float d2 = (pu - u) * (pu - u) + (pw - w) * (pw - w);
        if (d2 < near2)
        {
            next2 = near2;
            nextU = nearU;
            nextW = nearW;
            near2 = d2;
            nearU = pu;
            nearW = pw;
            tone = frac(chance * 37.3f);
        }
        else if (d2 < next2)
        {
            next2 = d2;
            nextU = pu;
            nextW = pw;
        }
    }
    // the line halfway between two points lies (next2 - near2) / (2 * their distance) from here
    const float apart = max(sqrt((nextU - nearU) * (nextU - nearU) + (nextW - nearW) * (nextW - nearW)), 1.0e-3f);
    const float cosine = ((nextU - nearU) * nx + (nextW - nearW) * nz) / apart;
    const float head = MasonryAlong((next2 - near2) / (2.0f * apart) * MASONRY_LONG, cosine);
    return float2(min(bed, head), tone);
}

// What the wall's colour is multiplied by at a point (MasonryStone), for a pixel `pixel` metres wide on the wall.
float MasonryTone(float x, float y, float z, float nx, float ny, float nz, float pixel)
{
    const float2 at = MasonryStone(x, y, z, nx, ny, nz);
    const float off = at.x;
    // the share of the pixel in the joint: a line of MASONRY_JOINT seen through a pixel is at most as strong as the part of the pixel it fills
    const float wide = max(MASONRY_JOINT, pixel);
    const float joint = saturate((0.5f * wide - off) / max(pixel, 0.25f * MASONRY_JOINT) + 0.5f) * (MASONRY_JOINT / wide);
    const float stone = lerp(MASONRY_TONE_LOW, MASONRY_TONE_HIGH, at.y);
    // from a pixel of a third of a course on, the stones melt into the wall's mean tone
    const float far = smoothstep(0.35f, 1.0f, pixel / MASONRY_COURSE);
    return lerp(stone * lerp(1.0f, MASONRY_JOINT_TONE, joint), MASONRY_TONE_MEAN, far);
}

#endif
