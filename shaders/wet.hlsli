// wet.hlsli - the rain on a figure (docs/DESIGN.md 6.7): the height of the beads that stand on clothes, hair, leather and skin,
// 0 (dry) .. 1 (the middle of a bead). A pure formula over lighting.hlsli's Hash21, compiled as C++ by tests/test_mtoon.cpp;
// character_pass.hlsli turns the height into a bent normal and lights it.
// They keep to the figure and never to the world, by the place a point had at rest, so a step does not slide the cloth from under them.
#ifndef DL_WET_HLSLI
#define DL_WET_HLSLI

#define WET_BEAD_CELL 0.019f   // UNITS: metres: one bead at most in a cube of this side
#define WET_BEAD_SHARE 0.80f   // 0 .. 1: of the cubes that hold one: about eight on a hand of cloth. TUNE: 0.4 .. 0.9
#define WET_BEAD_TIGHTS 0.30f // .. on the tights, whose untreated thread draws most drops in
#define WET_BEAD_HAIR 0.25f   // .. and of those in the hair, where many pale dots on dark locks would be dust
#define WET_BEAD_SMALL 0.0022f // UNITS: metres: the radius of the smallest ..
#define WET_BEAD_LARGE 0.0042f // .. and of the largest; the cell is wide enough for it in any place

// The beads: the surface at `rest` (the model's space, at rest) cuts through small balls strewn in space, so they lie on any part
// whatever its texture, and a ball cut off its middle is a smaller bead. `share`: of the cubes that hold one, at most WET_BEAD_SHARE.
float WetBead(float3 rest, float share)
{
    const float3 cell = float3(floor(rest.x / WET_BEAD_CELL), floor(rest.y / WET_BEAD_CELL), floor(rest.z / WET_BEAD_CELL));
    const float a = Hash21(cell.x + 19.0f * cell.z, cell.y);
    if (a > share)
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

// 0 .. 1: patches about `across` metres wide and `down` metres high on the figure at rest, from two sides, so none is drawn out round a leg.
float WetPatch(float3 rest, float across, float down)
{
    return 0.5f * (CloudNoiseExact(rest.x / across, rest.y / down) + CloudNoiseExact(rest.z / across + 17.0f, rest.y / down + 5.0f));
}

// How wet the tights are at `rest` when the figure is `wet`: in patches with soft borders, the ankle first (it is splashed
// from the ground) and dry last (the water drains to it). Wet through they are even: 1 everywhere, and 0 everywhere when dry.
float TightsWetAt(float3 rest, float wet)
{
    const float late = 0.6f * WetPatch(rest, 0.05f, 0.09f) + 0.4f * saturate((rest.y - 0.1f) / 0.7f);
    return saturate(1.8f * wet - 0.8f * late);
}

// What the water does to them where they are `w` wet. x: their colour, times. It comes first and goes last: water in the gaps
// of the thread. y: the strength of the sheen, a little duller while only damp, twice when a film lies over the threads;
// z: how much thinner it is then (its power, times: 3 makes it 0.58 as wide).
float3 TightsWet(float w)
{
    const float damp = smoothstep(0.0f, 0.5f, w);
    const float film = smoothstep(0.45f, 1.0f, w);
    return float3(lerp(1.0f, 0.6f, damp), lerp(lerp(1.0f, 0.85f, damp), 2.1f, film), lerp(1.0f, 3.0f, film));
}

#endif
