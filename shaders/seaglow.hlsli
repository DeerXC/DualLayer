// seaglow.hlsli - the glowing sea of the clear night (docs/DESIGN.md 6.6): the water glows only where it is stirred, and the glow fades
//                 within about a second. The light is an energy on the water (render/SeaEnergy.h): each frame the step of
//                 shaders/seaenergy.hlsl keeps the part SeaEnergyKeep of the last frame's, lets it drift (SeaDrift) and spread
//                 (SeaSpreadPart), and adds the stamps of the frame (SeaStamps: the waves breaking on the coast; SeaStir: the
//                 traveller's feet). The rare crests breaking on the open sea need no history: their energy is a function of the time
//                 since the crest passed (SeaCaps), out to the horizon. The sea's pixel (water.hlsli SeaGlowAt) turns the energy into
//                 light (SeaGlowLight): a ramp from a deep blue through cyan to the white-cyan core of the set (only at a high energy), a fine
//                 grain of sparkles that flicker (SeaGrain: it shapes the light, never puts it where there is no energy), a soft glow
//                 seen under the surface, and the flash where a crest of the swell meets a post or a hull (SeaHit). The quays and
//                 hulls near lit water take a little of it (SeaSpill); the bloom (6.3) gives the halo.
// Needs:          shaders/lighting.hlsli and shaders/seawaves.hlsli first (Hash21, CloudNoise, the waves); scalar arithmetic:
//                 tests/test_style.cpp reads it as C++.
#ifndef DL_SEAGLOW_HLSLI
#define DL_SEAGLOW_HLSLI

#define SEA_DRIFT 0.15f      // UNITS: metres a second: how fast the lit water drifts along the swell's way (the energy, render/SeaEnergy.h)
#define SEA_SPREAD 4.0f      // UNITS: 1 / seconds: how fast the energy spreads to the neighbouring texels (a soft edge round a stamp)

// The drift of the lit water, metres a second over x and z, along the swell's bearing `heading` (radians from north toward east).
float2 SeaDrift(float heading)
{
    return float2(sin(heading) * SEA_DRIFT, cos(heading) * SEA_DRIFT);
}

// The part of the mean of its neighbours a texel of the energy takes in a frame of `dt` seconds (0 .. 1).
float SeaSpreadPart(float dt)
{
    return saturate(SEA_SPREAD * dt);
}

// ---- the stamps: where the water is stirred this frame (energy a second, added by the step of seaenergy.hlsl)
#define SEA_LUCK 1.8f          // the spread of a stamp's brightness: exp(SEA_LUCK (sum of four noises - 2)), a log-normal law
#define SEA_LUCK_SIZE 3.0f     // UNITS: metres: the pieces of a crest that share one brightness
#define SEA_PATCH_SIZE 28.0f   // UNITS: metres: the patches of the bloom of the plankton (more light in some, less in others)
#define SEA_PATCH_LOW 0.3f     // the part of the light left in the thinnest patch
#define SEA_SET_SECONDS 10.0f  // UNITS: seconds: the waves of the coast come in sets: a big wave, then smaller ones, over this
#define SEA_SET_SIZE 20.0f     // UNITS: metres: the stretches of the coast that share the moment of a set
#define SEA_SET_LOW 0.3f       // the height of the smallest wave of a set, a part of the biggest's
#define SEA_SET_BREAKS 0.45f   // a wave lower than this part of the biggest runs up the coast whole and stirs no light
#define SEA_BREAK_AT 1.8f      // UNITS: metres from the coast: where the biggest wave breaks (a smaller one nearer the coast) ...
#define SEA_BREAK_SIZE 6.0f    // UNITS: metres: ... moved in and out by a noise of pieces this long along the coast
#define SEA_BREAK_EDGE 0.4f    // UNITS: metres: the soft edge of the line where a wave breaks
#define SEA_PLUNGE 2.0f        // the extra light where the wave plunges, at the line where it breaks ...
#define SEA_PLUNGE_WIDTH 0.8f  // UNITS: metres: ... falling over this toward the coast, where the broken wave runs up as a bore
#define SEA_BREAK_RATE 11.0f   // energy a second in the middle of a breaking crest of the biggest wave
#define SEA_BREAK_PIECE 3.0f   // UNITS: metres: a crest breaks in pieces about this long along the coast, with gaps between ...
#define SEA_BREAK_GAPS 0.55f   // ... where a noise of the crest is under this (a wave laps the wall in pulses, not as one band)
#define SEA_WASH 3.0f          // the extra light where the broken wave slaps the wall or runs up the beach ...
#define SEA_WASH_WIDTH 0.4f    // UNITS: metres from the coast: ... falling over this
#define SEA_CAP_LENGTH 4.0f    // UNITS: metres: the piece of a swell's crest that may break on the open sea
#define SEA_CAP_SHARE 0.9f     // the part of those pieces that break in a moment of SEA_CAP_SECONDS where the wind gusts most ...
#define SEA_CAP_GUST 50.0f     // UNITS: metres: ... in gusts this large, so the breaking crests gather in groups with dark sea between
#define SEA_CAP_GUST_SPEED 1.5f // UNITS: metres a second: how fast the gusts move across the crests
#define SEA_CAP_SECONDS 1.0f   // UNITS: seconds: how long a piece breaks
#define SEA_CAP_LIGHT 0.8f     // the energy of the middle of a breaking piece as its crest has just passed: faint ...
#define SEA_CAP_RISE 0.12f     // UNITS: seconds: ... reached over about this as the band of foam arrives
#define SEA_STIR_RADIUS 0.5f   // UNITS: metres: the size of the light round the traveller's feet in the water

// The brightness of a stamp at (x, z) on crest `index`: the exponential of a sum of four value noises (close to a normal law, as a sum
// of a few independent parts is), so the law is log-normal: most stamps are about 1, a few are several times brighter, none is 0. The
// noise is read elsewhere for each crest and changes along a crest over SEA_LUCK_SIZE, so the pieces of one crest differ.
float SeaLuck(float x, float z, float index)
{
    const float u = x / SEA_LUCK_SIZE + index * 7.31f;
    const float v = z / SEA_LUCK_SIZE + index * 3.17f;
    const float sum = CloudNoise(u, v) + CloudNoise(u * 1.7f + 13.1f, v * 1.7f - 5.3f) + CloudNoise(u * 0.6f - 9.7f, v * 0.6f + 21.9f) +
                      CloudNoise(u * 2.3f + 41.3f, v * 2.3f + 2.9f);
    return exp(SEA_LUCK * (sum - 2.0f));
}

// The bloom of the plankton at (x, z), SEA_PATCH_LOW .. 1: large slow patches, so the light gathers in some stretches of the sea.
float SeaPatch(float x, float z)
{
    return lerp(SEA_PATCH_LOW, 1.0f, smoothstep(0.3f, 0.7f, CloudNoise(x / SEA_PATCH_SIZE + 3.7f, z / SEA_PATCH_SIZE - 8.1f)));
}

// The waves of the coast breaking at (x, z), `metres` from the coast, at the time t, energy a second. A crest of the waves of the coast
// (seawaves.hlsli SeaCoastPhase, the waves drawn) breaks once it is nearer the coast than its line of breaking: a big wave of the set
// breaks farther out and brighter, a smaller one nearer the coast, the smallest not at all, and the line moves in and out along the
// coast. A crest breaks in pieces with gaps between, each crest elsewhere, so a quay's foot is lit in pulses; the light is strongest
// where the wave plunges and where it slaps the wall or the beach. The broken crest runs on
// to the coast (the bore) and lights the water it passes; the energy stays behind it and fades, so a lit band follows each breaker.
float SeaBreakers(float x, float z, float metres, float t)
{
    if (metres > SEA_BREAK_AT * 2.0f + SEA_BREAK_EDGE)
    {
        return 0.0f; // past the farthest line of breaking: the waves there are whole
    }
    // the set: the stretch's own moment (a noise of the place), a big wave in the middle of the set, small ones at its ends
    const float moment = t / SEA_SET_SECONDS + 2.0f * CloudNoise(x / SEA_SET_SIZE + 11.0f, z / SEA_SET_SIZE - 4.0f);
    const float set = 0.5f + 0.5f * sin(6.2831853f * moment);
    const float size = lerp(SEA_SET_LOW, 1.0f, set * set);
    const float breaks = smoothstep(SEA_SET_BREAKS - 0.1f, SEA_SET_BREAKS + 0.1f, size);
    const float breakAt = SEA_BREAK_AT * size * (0.5f + CloudNoise(x / SEA_BREAK_SIZE + 3.0f, z / SEA_BREAK_SIZE + 7.0f));
    const float broken = 1.0f - smoothstep(breakAt - SEA_BREAK_EDGE, breakAt + SEA_BREAK_EDGE, metres);
    if (broken <= 0.0f)
    {
        return 0.0f;
    }
    const float turned = 3.1415927f - SeaCoastPhase(metres, t); // the band on the face toward the coast, as SeaCrests draws it
    const float band = SeaCrestBand(turned);
    const float index = SeaCrestIndex(turned);
    // the pieces of this crest that break: a noise of the place read elsewhere for each crest
    const float piece = smoothstep(SEA_BREAK_GAPS - 0.08f, SEA_BREAK_GAPS + 0.08f,
                                   CloudNoise(x / SEA_BREAK_PIECE + index * 5.13f, z / SEA_BREAK_PIECE - index * 2.31f));
    const float plunge = 1.0f + SEA_PLUNGE * exp(-max(breakAt - metres, 0.0f) / SEA_PLUNGE_WIDTH) + SEA_WASH * exp(-metres / SEA_WASH_WIDTH);
    return SEA_BREAK_RATE * size * breaks * piece * band * broken * plunge * SeaLuck(x, z, index);
}

// Every stamp at (x, z) of the water at rest, `metres` from the coast, at the time t: energy a second, in the patches of the plankton.
// The open sea's crests need no history and are drawn by the water itself (SeaCaps).
float SeaStamps(float x, float z, float metres, float t)
{
    return SeaBreakers(x, z, metres, t) * SeaPatch(x, z);
}

// A rare crest of the swell breaking on the open sea at (x, z), `metres` from the coast, at the time t: the swell of `height`, `length`
// and `heading` (seawaves.hlsli SeaWaveOf), the light fading by e over `fade` seconds, `footprint` metres a pixel; an energy, as the
// texture's. Stateless, the same near and far, so it reaches the horizon with no edge: the energy a stamp would leave is written as a
// function of `since`, the seconds since the band of foam of the last crest reached this water (the swell's phase falls steadily with
// the time). It rises over SEA_CAP_RISE as the crest breaks and fades by e over `fade` behind it, so a lit trail follows each breaking
// piece. The crest is cut into pieces SEA_CAP_LENGTH long along its front; each piece of each crest breaks in moments of
// SEA_CAP_SECONDS (beginning at a time of its own) by a draw of up to SEA_CAP_SHARE, the most in the gusts of the wind that move over
// the sea (SEA_CAP_GUST), rising and falling over the moment; the luckiest reach the white-cyan core. Faint, in the
// patches of the plankton, and none where the waves of the coast take over.
float SeaCaps(float x, float z, float metres, float t, float height, float length, float heading, float fade, float footprint)
{
    const float open = 1.0f - SeaCoastShare(metres);
    if (open <= 0.0f)
    {
        return 0.0f;
    }
    const float4 w = SeaWaveOf(0, height, length, heading);
    const float omega = sqrt(SEA_GRAVITY * w.z);
    const float phase = SeaPhase(w, x, z, t);
    const float front = 1.5707963f + SEA_CREST_PAST + SEA_CREST_HALF; // where the band of foam begins, past the crest
    const float since = frac((front - phase) / 6.2831853f) * 6.2831853f / omega;
    const float index = SeaCrestIndex(phase + omega * since);
    const float along = (w.y * x - w.x * z) / SEA_CAP_LENGTH; // along the front, in pieces
    const float piece = floor(along);
    const float moment = (t - since) / SEA_CAP_SECONDS + Hash21(piece, index + 0.5f); // when the band reached this water
    const float draw = Hash21(piece + floor(moment) * 17.0f, index * 3.1f + 1.7f);
    // the gust over the piece of this crest as its moment began: read along the front at the piece's middle and across it at the crest's
    // number (a wavelength apart) and at the gusts' own drift, so one share holds for the piece and the moment and none is cut or flips
    const float began = (floor(moment) - Hash21(piece, index + 0.5f)) * SEA_CAP_SECONDS;
    const float across = index * 6.2831853f / w.z - began * SEA_CAP_GUST_SPEED;
    const float gust = smoothstep(0.58f, 0.8f, CloudNoise((piece + 0.5f) * SEA_CAP_LENGTH / SEA_CAP_GUST + 17.0f, across / SEA_CAP_GUST));
    if (draw < 1.0f - SEA_CAP_SHARE * gust)
    {
        return 0.0f;
    }
    const float middle = sin(3.1415927f * (along - piece)) * sin(3.1415927f * frac(moment)); // 0 at the ends of the piece and moment
    // a log-normal brightness of the piece, its long tail cut at twice the median (few open-sea flashes reach the core): four draws
    const float sum = Hash21(piece + 5.1f, index * 2.3f) + Hash21(piece * 1.3f + 7.0f, index) + Hash21(piece - 3.0f, index * 1.7f) +
                      Hash21(index, piece * 0.7f);
    const float luck = min(exp(SEA_LUCK * (sum - 2.0f)), 2.0f);
    // the rise, no sharper than two pixels where the band runs over the water at omega / k metres a second
    const float rise = max(SEA_CAP_RISE, 2.0f * footprint * w.z / omega);
    const float light = (1.0f - exp(-since / rise)) * exp(-since / max(fade, 0.01f));
    return SEA_CAP_LIGHT * light * middle * middle * luck * open * SeaPatch(x, z);
}

// The traveller in the water: `energy` (render/SeaEnergy.h SeaStirEnergy) at the feet, falling off as a bell over SEA_STIR_RADIUS;
// (dx, dz) metres from the feet.
float SeaStir(float dx, float dz, float energy)
{
    return energy * exp(-(dx * dx + dz * dz) / (SEA_STIR_RADIUS * SEA_STIR_RADIUS));
}

// ---- the light of the energy (the sea's pixel, water.hlsli SeaGlowAt)
#define SEA_GLOW_FROM 0.04f     // the energy under which the water is dark: the light is the energy over it
#define SEA_GLOW_CYAN 0.25f     // the energy at which the deep blue has turned cyan ...
#define SEA_GLOW_CORE 0.6f      // ... from which the cyan turns toward the set's white-cyan core ...
#define SEA_GLOW_WHITE 1.4f     // ... reached here
#define SEA_GLOW_MOST 0.8f      // the light a glow comes near and never passes, a part of the core's: the strongest breaker keeps its colours
                                // and its shape on the screen, where light without a limit burns out to one white sheet
#define SEA_GRAIN_CELL 0.12f    // UNITS: metres: the grid of the sparkles of the grain near the eye, one in each cell at a place of its
                                // own (a second grid of cells 1.45 times larger, turned, lies over it, so no row of sparkles is seen)
#define SEA_GRAIN_SPOT 0.035f   // UNITS: metres: the largest radius of a sparkle (each is 0.5 .. 1 of it)
#define SEA_GRAIN_PIXELS 3.0f   // the least pixels across a sparkle of the grain: farther, the grain's cells grow ...
#define SEA_GRAIN_FADE 0.35f    // ... and its contrast falls by this power of two an octave
#define SEA_GLOW_NEAR 20.0f     // UNITS: metres from the eye: the glow is whole up to here ...
#define SEA_GLOW_FAR 50.0f      // UNITS: metres: ... and half of it this much farther (SeaGlowAway)
#define SEA_GRAIN_SHARE 0.135f  // the mean of a soft spot over its cell: the sparkles are scaled by its inverse, so the grain's mean is 1
#define SEA_GRAIN_LOW 0.85f     // the part of a faint glow's light between the sparkles (the rest is gathered into them) ...
#define SEA_GRAIN_HIGH 0.93f    // ... and of a core's: a faint glow is a scatter of sparkles, a core almost even light
#define SEA_FLICKER 7.0f        // UNITS: flashes a second: how often a cell's sparkle moves and draws a new brightness
#define SEA_UNDER 0.22f         // the soft glow under the surface, a part of the energy read there
#define SEA_UNDER_DEPTH 0.35f   // UNITS: metres under the surface: the first read; the second twice as deep, fainter
#define SEA_HIT 2.0f            // the energy of the flash where a crest of the swell meets a post or a hull ...
#define SEA_HIT_REACH 0.4f      // UNITS: metres of water over what stands in it: ... as far as the water is this shallow there
#define SEA_SPILL 2.4f          // the light the lit water throws on a wall or a hull just over it, a part of its own
#define SEA_SPILL_RISE 0.18f    // UNITS: metres over the water over which that light falls by e (a twentieth of it half a metre up)
#define SEA_SPILL_HIT 0.25f    // the part of the flash of a crest meeting a post or a hull that its face takes (a hull is lit at its foot only)
#define SEA_SPILL_REACH 0.3f    // UNITS: metres: how far in front of a face the water is read (the wash at a wall is within 0.4 m)

// The deep blue of the edge of a glow and the cyan of its body, linear, at the brightness of the set's core (its largest part).
static const float3 kSeaGlowBlue = float3(0.008f, 0.068f, 0.53f);
static const float3 kSeaGlowCyan = float3(0.02f, 0.50f, 1.0f);

// The light of `energy`, a part of the core's: the energy over SEA_GLOW_FROM while it is small, bent toward SEA_GLOW_MOST as it grows.
float SeaGlowLimit(float energy)
{
    const float over = max(energy - SEA_GLOW_FROM, 0.0f);
    return over / (1.0f + over / SEA_GLOW_MOST);
}

// The light of `energy` for the set's white-cyan core `core` (linear, times the glow's strength): none up to SEA_GLOW_FROM, then the
// energy over it in a colour that runs from the deep blue through cyan to the core, which only a high energy reaches.
float3 SeaGlowColour(float energy, float3 core)
{
    const float level = max(core.x, max(core.y, core.z));
    float3 colour = lerp(kSeaGlowBlue * level, kSeaGlowCyan * level, smoothstep(SEA_GLOW_FROM, SEA_GLOW_CYAN, energy));
    colour = lerp(colour, core, smoothstep(SEA_GLOW_CORE, SEA_GLOW_WHITE, energy));
    return colour * SeaGlowLimit(energy);
}

// The sparkles of one grid of cells `cell` metres at (u, v) at the time t, their mean about 1: each cell holds a soft sparkle at a place
// (inside the cell by more than its radius), of a size and a brightness of its own, drawn again SEA_FLICKER times a second at moments
// of its own. `seed` sets the grid apart.
float SeaSparkles(float u, float v, float t, float cell, float seed)
{
    const float cx = floor(u / cell) + seed;
    const float cz = floor(v / cell);
    const float flash = floor(t * SEA_FLICKER + Hash21(cx + 3.1f, cz + 5.7f)); // the cell's flashes begin at moments of its own
    const float sx = (floor(u / cell) + 0.3f + 0.4f * Hash21(cx + flash * 0.37f, cz - 1.3f)) * cell;
    const float sz = (cz + 0.3f + 0.4f * Hash21(cx - 2.9f, cz + flash * 0.53f)) * cell;
    const float radius = SEA_GRAIN_SPOT * (cell / SEA_GRAIN_CELL) * (0.5f + 0.5f * Hash21(cx * 0.7f - flash, cz + 9.1f));
    const float r = sqrt((u - sx) * (u - sx) + (v - sz) * (v - sz));
    const float spot = 1.0f - smoothstep(radius * 0.4f, radius, r);
    const float bright = 2.0f * Hash21(cx * 1.7f + flash, cz * 0.9f - flash); // mean 1
    return spot * bright / (SEA_GRAIN_SHARE * 0.58f); // 0.58: the mean area of a spot of 0.5 .. 1 of the radius, over a whole one's
}

// One octave of the grain at (x, z) at the time t, its mean 1: two grids of sparkles of cells `cell` metres, the second 1.45 times
// larger and turned, so no row of sparkles is seen.
float SeaGrainOctave(float x, float z, float t, float cell)
{
    return 0.5f * (SeaSparkles(x, z, t, cell, 0.0f) + SeaSparkles(0.8f * x + 0.6f * z, 0.8f * z - 0.6f * x, t, cell * 1.45f, 517.0f));
}

// The octave of the grain where a pixel is `footprint` metres: 0 near; farther, one more for each doubling of the footprint past the
// one where the smallest sparkle (SEA_GRAIN_SPOT across) would be under SEA_GRAIN_PIXELS pixels across.
float SeaGrainLevel(float footprint)
{
    return max(log2(max(footprint, 1.0e-5f) * SEA_GRAIN_PIXELS / SEA_GRAIN_SPOT), 0.0f);
}

// The grain of the light at the place at rest (x, z) at the time t, its mean 1. Near, sparkles of SEA_GRAIN_CELL; farther the cells
// double with each octave (SeaGrainLevel, the two nearest mixed so no step is seen), so a sparkle stays a few pixels across and the far
// glow keeps a grain instead of turning into a flat fill; and the grain's contrast falls by SEA_GRAIN_FADE an octave, as a far patch
// is many sparkles seen together. It multiplies the energy (SeaGlowLight), so it never lights water without energy.
float SeaGrain(float x, float z, float t, float footprint)
{
    const float level = SeaGrainLevel(footprint);
    const float low = floor(level);
    const float part = level - low;
    float grain = SeaGrainOctave(x, z, t, SEA_GRAIN_CELL * exp2(low));
    if (part > 0.0f)
    {
        grain = lerp(grain, SeaGrainOctave(x, z, t, SEA_GRAIN_CELL * exp2(low + 1.0f)), part);
    }
    return lerp(1.0f, grain, exp2(-level * SEA_GRAIN_FADE));
}

// How much of the glow is seen `away` metres from the eye: all of it up to SEA_GLOW_NEAR, then less, half of it SEA_GLOW_FAR
// farther: the far glow is fainter and goes into the haze of the night with the rest of the sea, so near and far differ.
float SeaGlowAway(float away)
{
    return 1.0f / (1.0f + max(away - SEA_GLOW_NEAR, 0.0f) / SEA_GLOW_FAR);
}

// The flash where a crest of the swell meets something standing in the water: `shallow` metres of water over it under this pixel (the
// depth behind the water), `since` seconds since the last crest passed here, `luck` the crest's brightness (SeaLuck), `fade` the set's
// sea_glow_fade. An energy, as the stamps'.
float SeaHit(float shallow, float since, float luck, float fade)
{
    const float contact = 1.0f - smoothstep(0.0f, SEA_HIT_REACH, shallow);
    return SEA_HIT * contact * exp(-since / max(fade, 0.01f)) * luck;
}

// The light of the glowing sea at a pixel: `energy` there (the texture, with the flashes of SeaHit), `grain` (SeaGrain), `under` the
// energy read under the surface along the view, for the set's core `core`. A faint glow keeps SEA_GRAIN_LOW of its light even and
// gathers the rest into the sparkles, a core SEA_GRAIN_HIGH: the sparkles thin out toward the core. Nothing without energy.
float3 SeaGlowLight(float energy, float grain, float under, float3 core)
{
    const float level = max(core.x, max(core.y, core.z));
    const float even = lerp(SEA_GRAIN_LOW, SEA_GRAIN_HIGH, smoothstep(SEA_GLOW_FROM, SEA_GLOW_CORE, energy));
    return SeaGlowColour(energy * lerp(grain, 1.0f, even), core) + lerp(kSeaGlowBlue, kSeaGlowCyan, 0.25f) * (level * SEA_UNDER * max(under - SEA_GLOW_FROM, 0.0f));
}

// The part of the light of the water that reaches a face `above` metres over the water (a little under it too: the wet foot), whose
// normal's upward part is `up`: the energy there times SEA_SPILL, falling by e over SEA_SPILL_RISE, less on a face that looks up (the
// light comes from below and from the side).
float SeaSpill(float energy, float above, float up)
{
    if (above < -0.3f)
    {
        return 0.0f;
    }
    return SEA_SPILL * SeaGlowLimit(energy) * exp(-max(above, 0.0f) / SEA_SPILL_RISE) * (1.0f - 0.8f * saturate(up));
}

#endif
