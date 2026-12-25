// wet.hlsli - the rain on a figure (docs/DESIGN.md 6.7): the height of the beads that stand on clothes, hair, leather and skin, and of the thin runs
// down the tights, 0 (dry) .. 1 (the middle of a bead). Pure formulas over lighting.hlsli's Hash21, compiled as C++ by tests/test_mtoon.cpp;
// character_pass.hlsli turns the height into a bent normal and lights it.
// Both keep to the figure and never to the world: the beads to the place a point had at rest, the runs to the body's texture, so a
// step does not slide the cloth from under its drops.
#ifndef DL_WET_HLSLI
#define DL_WET_HLSLI

#define WET_BEAD_CELL 0.012f   // UNITS: metres: one bead at most in a cube of this side
#define WET_BEAD_SHARE 0.40f   // 0 .. 1: of the cubes that hold one. TUNE: 0.2 .. 0.6
#define WET_BEAD_SMALL 0.0010f // UNITS: metres: the radius of the smallest ..
#define WET_BEAD_LARGE 0.0026f // .. and of the largest; the cell is wide enough for it in any place
#define WET_RUN_LANE 0.035f    // UNITS: of the body's texture (about 6 cm of a leg): the lane of one run
#define WET_RUN_SHARE 0.55f    // 0 .. 1: of the lanes that have one: two to four on a thigh
#define WET_RUN_WIDE 0.0010f   // UNITS: of the body's texture: half the width of its head
#define WET_RUN_SPEED 0.012f   // UNITS: of the body's texture a second (about 2 cm)
#define WET_RUN_PIECES 5.0f    // runs one under another in one unit of the texture

// The beads: the surface at `rest` (the model's space, at rest) cuts through small balls strewn in space, so they lie on any part
// whatever its texture, and a ball cut off its middle is a smaller bead.
float WetBead(float3 rest)
{
    const float3 cell = float3(floor(rest.x / WET_BEAD_CELL), floor(rest.y / WET_BEAD_CELL), floor(rest.z / WET_BEAD_CELL));
    const float a = Hash21(cell.x + 19.0f * cell.z, cell.y);
    if (a > WET_BEAD_SHARE)
    {
        return 0.0f;
    }
    const float b = Hash21(cell.x + 19.0f * cell.z + 7.3f, cell.y + 3.1f);
    const float c = Hash21(cell.x + 19.0f * cell.z - 5.9f, cell.y + 11.7f);
    const float radius = lerp(WET_BEAD_SMALL, WET_BEAD_LARGE, c * c);
    const float3 middle = (cell + float3(0.5f, 0.5f, 0.5f) + (float3(a / WET_BEAD_SHARE, b, c) - float3(0.5f, 0.5f, 0.5f)) * 0.55f) * WET_BEAD_CELL;
    const float3 off = (rest - middle) / radius;
    return saturate(1.0f - dot(off, off));
}

// The runs down a leg: thin lines along the texture's v (VRoid lays the legs upright in it), a little bent, each with a round head that
// goes slowly down and a tail that thins out behind it.
float WetRun(float2 uv, float seconds)
{
    const float lane = floor(uv.x / WET_RUN_LANE);
    const float own = Hash21(lane, 4.7f);
    const float along = uv.y * WET_RUN_PIECES + own * 9.0f - seconds * WET_RUN_SPEED * WET_RUN_PIECES;
    const float piece = floor(along);
    if (Hash21(lane + 31.0f, piece) > WET_RUN_SHARE)
    {
        return 0.0f;
    }
    const float f = along - piece;                                                  // 0 the tail's end .. 1 the next run's
    const float tail = smoothstep(0.05f, 0.60f, f) * (1.0f - smoothstep(0.60f, 0.62f, f));
    const float middle = (lane + 0.5f + 0.18f * sin(uv.y * 34.0f + own * 6.28f)) * WET_RUN_LANE;
    const float off = (uv.x - middle) / (WET_RUN_WIDE * max(tail, 0.05f));
    return tail * saturate(1.0f - off * off);
}

#endif
