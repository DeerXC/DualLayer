// seaglow.hlsli - the glowing sea of the clear night (docs/DESIGN.md 6.6): the water glows only where it is stirred, and the glow fades
//                 within about a second. The light is an energy on the water (render/SeaEnergy.h): each frame the step of
//                 shaders/seaenergy.hlsl keeps the part SeaEnergyKeep of the last frame's, lets it drift (SeaDrift) and spread
//                 (SeaSpreadPart), and adds the stamps of the frame (SeaStamps: the waves breaking on the coast; SeaStir: the
//                 traveller's feet). The crests that spill off the coast (SeaRollers) and on the open sea (SeaCaps) need no history: their
//                 energy is a function of the time since the crest passed, out to the horizon. The sea's pixel (water.hlsli SeaGlowAt) turns the energy into
//                 light (SeaGlowLight): a ramp from a deep blue through cyan to the white-cyan core of the set (only at a high energy), a fine
//                 grain of sparkles that flicker (SeaGrain: it shapes the light, never puts it where there is no energy), a soft glow
//                 seen under the surface, and the flash where a crest of the swell meets a post or a hull (SeaHit). The quays and
//                 hulls near lit water take a little of it (SeaSpill); the bloom (6.3) gives the halo.
// Needs:          shaders/lighting.hlsli and shaders/seawaves.hlsli first (Hash21, CloudNoise, the waves); scalar arithmetic:
//                 tests/test_sea.cpp reads it as C++.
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
#define SEA_LAP_RATE 3.4f      // energy a second where the water laps the foot of a wall or a beach between the breakers ...
#define SEA_LAP_NEAR 0.15f     // UNITS: metres from the coast: ... whole up to here ...
#define SEA_LAP_FAR 0.45f      // ... and none from here: a line at the waterline, and no lit water in front of it
#define SEA_LAP_PIECE 2.6f     // UNITS: metres: the line swells and thins along the coast in pieces this long ...
#define SEA_LAP_DRIFT 0.25f    // UNITS: metres a second: ... which wander along it
#define SEA_LAP_EBB 0.35f      // the part of its light left at the ebb of a wave
#define SEA_LAP_THIN 0.04f     // ... and in its thinnest piece, where the line is all but broken
#define SEA_TRAIL_RISE 0.3f     // UNITS: seconds: the light behind a crest comes up over about this as its band of foam arrives
#define SEA_ROLL_LIGHT 2.2f     // the energy of the crests that spill as they run in to the coast, at the coast ...
#define SEA_ROLL_REACH 8.0f     // UNITS: metres from the coast: ... falling by e over this ...
#define SEA_ROLL_FROM 14.0f     // UNITS: metres: ... and ending from here ...
#define SEA_ROLL_TO 24.0f       // ... to here (the baked distance ends at 25.5 m)
#define SEA_ROLL_PIECE 12.0f    // UNITS: metres: the stretches of such a crest that spill, their ends thinning out
#define SEA_ROLL_CUT 0.4f       // the noise over which a crest spills, seen from above (0 .. 1: higher, fewer and shorter stretches) ...
#define SEA_ROLL_CUT_LOW 0.46f  // ... and for a low eye: about two thirds of the light
#define SEA_ROLL_LOW_BANDS 0.3f // how far a low eye sees those crests as bands (1: whole) and not as their mean light, which the patches cut
#define SEA_ROLL_BEND 2.2f      // UNITS: radians of phase: how far a slow noise bends the crests, so they are no copies of the coast's line ...
#define SEA_ROLL_BEND_SIZE 18.0f // UNITS: metres: ... over patches this large
#define SEA_CAP_LIGHT 1.1f      // the energy of a crest of the swell that spills on the open sea: faint
#define SEA_CAP_LENGTH 30.0f    // UNITS: metres: the size of the noise along a crest: it spills in long arcs that thin out at their ends
#define SEA_CAP_SECONDS 5.0f    // UNITS: seconds: ... and in time: an arc grows, wanders along its crest and dies over about this
#define SEA_CAP_GUST 50.0f      // UNITS: metres: the gusts of the wind in which the crests spill, with dark sea between
#define SEA_CAP_GUST_SPEED 1.5f // UNITS: metres a second: how fast the gusts move over the sea
#define SEA_CAP_BEND 3.0f       // UNITS: radians of phase: how far a slow noise bends the crests: straight ones lay in rows seen from above ...
#define SEA_CAP_BEND_SIZE 45.0f // UNITS: metres: ... over patches this large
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

// `x` (a whole number) through a permutation of 0 .. 288: whole numbers under 2^24 all the way, so a float holds each step exactly.
float SeaPermute(float x)
{
    const float a = x - 289.0f * floor((x + 0.5f) / 289.0f);
    const float b = (34.0f * a + 1.0f) * a;
    return b - 289.0f * floor((b + 0.5f) / 289.0f);
}

// Smooth value noise, 0 .. 1, as CloudNoise, for what is seen as one line over many of its cells. Two cells must work out the corner
// they share to the same value. CloudNoise hashes it with a sine times 43758, and far from the origin the last bit of its argument,
// which the shader compiler rounds differently for x and for x + 1, changes the whole hash: a band was cut along the cell's side.
float SeaNoise(float x, float z)
{
    const float ix = floor(x);
    const float iz = floor(z);
    const float ux = smoothstep(0.0f, 1.0f, x - ix);
    const float uz = smoothstep(0.0f, 1.0f, z - iz);
    const float west = SeaPermute(ix);
    const float east = SeaPermute(ix + 1.0f);
    const float south = lerp(SeaPermute(west + iz), SeaPermute(east + iz), ux);
    const float north = lerp(SeaPermute(west + iz + 1.0f), SeaPermute(east + iz + 1.0f), ux);
    return lerp(south, north, uz) / 288.0f;
}

// The bloom of the plankton at (x, z), SEA_PATCH_LOW .. 1: large slow patches, so the light gathers in some stretches of the sea.
float SeaPatch(float x, float z)
{
    return lerp(SEA_PATCH_LOW, 1.0f, smoothstep(0.3f, 0.7f, SeaNoise(x / SEA_PATCH_SIZE + 6.7f, z / SEA_PATCH_SIZE + 5.9f)));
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

// The water at the foot of the coast, `metres` from it, at the time t, energy a second. A wall has no still water at its foot: each wave of the
// coast lifts and drops it, breaking or not, so between the breakers a thin line stays lit there. It is brighter as a wave comes in, and
// swells and thins in pieces that wander along the coast. Lit by the breakers alone the foot of the quay went dark between two sets.
float SeaLap(float x, float z, float metres, float t)
{
    if (metres >= SEA_LAP_FAR)
    {
        return 0.0f;
    }
    const float drift = t * SEA_LAP_DRIFT;
    // two sizes of pieces, so that no even row of gaps is seen from above
    const float noise = 0.6f * CloudNoise((x + drift) / SEA_LAP_PIECE - 3.7f, (z - drift) / SEA_LAP_PIECE + 8.3f) +
                        0.4f * CloudNoise((x - drift) / (3.7f * SEA_LAP_PIECE) + 5.1f, (z + drift) / (3.7f * SEA_LAP_PIECE) - 2.9f);
    const float piece = smoothstep(0.37f, 0.55f, noise);
    const float lift = 0.5f + 0.5f * sin(SeaCoastPhase(metres, t));
    return SEA_LAP_RATE * (1.0f - smoothstep(SEA_LAP_NEAR, SEA_LAP_FAR, metres)) * lerp(SEA_LAP_THIN, 1.0f, piece) *
           lerp(SEA_LAP_EBB, 1.0f, lift);
}

// Every stamp at (x, z) of the water at rest, `metres` from the coast, at the time t: energy a second, in the patches of the plankton.
// The open sea's crests need no history and are drawn by the water itself (SeaCaps).
float SeaStamps(float x, float z, float metres, float t)
{
    return SeaBreakers(x, z, metres, t) * SeaPatch(x, z) + SeaLap(x, z, metres, t);
}

// The seconds since the band of foam of the last crest reached the water of the phase `phase` (seawaves.hlsli: the phase of a place
// falls by `omega` radians a second).
float SeaSince(float phase, float omega)
{
    const float front = 1.5707963f + SEA_CREST_PAST + SEA_CREST_HALF; // where the band begins, past the crest
    return frac((front - phase) / 6.2831853f) * 6.2831853f / omega;
}

// The light `since` seconds after a crest spilled here: it comes up over SEA_TRAIL_RISE and fades by e over `fade`, as the energy of a
// stamp does, so a lit band lies behind the crest, `omega` / k metres a second times `fade` wide. A pixel that cannot draw the waves
// (`shown` 0 .. 1, seawaves.hlsli SeaShown) takes the mean of the light over a period instead of a flicker.
float SeaTrail(float since, float omega, float fade, float shown)
{
    const float left = max(fade, 0.01f);
    return lerp(left * left / (left + SEA_TRAIL_RISE) * omega / 6.2831853f, (1.0f - exp(-since / SEA_TRAIL_RISE)) * exp(-since / left), shown);
}

// The crests that spill as they run in to the coast, at the place at rest (x, z), `metres` from the coast, at the time t: an energy
// (`fade`: the set's sea_glow_fade; `along`: the longest side of a pixel on the water, metres). They are the waves of the coast
// (SeaCoastPhase) out past those that break (SeaBreakers), so the bands lie along the beach, the quay and the mole, strong near it and
// thinning out to sea. Stateless: the light behind a crest is written from the time since it passed (SeaTrail). Each crest spills in
// stretches of its own (a noise of the place, read elsewhere for each crest), more in the patches of the plankton. For a low eye
// (`high`: SeaFromAbove) about a third of those stretches stay dark: seen along the water the bands lie close over each other, and in the
// basin all of them were a page of even lines. What is left of the bands is weak for it too (SEA_ROLL_LOW_BANDS): seen from a pier the
// crests run away from the eye along its sides, and whole bands of them were beams of light on the water, where short dashes are asked (6.6).
float SeaRollers(float x, float z, float metres, float t, float fade, float along, float high)
{
    if (metres <= 0.0f || metres >= SEA_ROLL_TO)
    {
        return 0.0f;
    }
    const float omega = sqrt(SEA_GRAVITY * 6.2831853f / SEA_COAST_LENGTH);
    const float bend = SEA_ROLL_BEND * (2.0f * SeaNoise(x / SEA_ROLL_BEND_SIZE - 7.0f, z / SEA_ROLL_BEND_SIZE + 2.0f) - 1.0f);
    const float phase = 3.1415927f - SeaCoastPhase(metres, t) + bend; // turned, so that it falls with the time as the swell's does
    const float since = SeaSince(phase, omega);
    const float index = SeaCrestIndex(phase + omega * since);
    const float cut = lerp(SEA_ROLL_CUT_LOW, SEA_ROLL_CUT, high);
    const float piece = smoothstep(cut, cut + 0.35f, SeaNoise(x / SEA_ROLL_PIECE + index * 5.13f, z / SEA_ROLL_PIECE - index * 2.31f));
    const float reach = exp(-metres / SEA_ROLL_REACH) * (1.0f - smoothstep(SEA_ROLL_FROM, SEA_ROLL_TO, metres));
    return SEA_ROLL_LIGHT * reach * piece * SeaPatch(x, z) *
           SeaTrail(since, omega, fade, SeaShown(SEA_COAST_LENGTH, along) * lerp(SEA_ROLL_LOW_BANDS, 1.0f, high));
}

// The crests of the swell (of `height`, `length`, `heading`: seawaves.hlsli SeaWaveOf) that spill on the open sea at (x, z), `metres` from
// the coast, at the time t; an energy, stateless as SeaRollers, the same near and far, so it reaches the horizon with no edge. An arc
// is a stretch of one crest where a noise over the way along it and the time of the crest is high: smooth in both, so an arc thins out
// at its ends and has no cell of its own. Drawn in pieces of one length on straight crests, the light was a grid of even dots from
// the gallery. The gusts of the wind moving over the sea lower the noise's cut: the arcs lie in groups with dark sea between.
float SeaCaps(float x, float z, float metres, float t, float height, float length, float heading, float fade, float along)
{
    const float open = 1.0f - SeaCoastShare(metres);
    if (open <= 0.0f)
    {
        return 0.0f;
    }
    const float gust = smoothstep(0.5f, 0.8f, SeaNoise((x - t * SEA_CAP_GUST_SPEED) / SEA_CAP_GUST + 17.0f, z / SEA_CAP_GUST));
    if (gust <= 0.0f)
    {
        return 0.0f;
    }
    const float4 w = SeaWaveOf(0, height, length, heading);
    const float omega = sqrt(SEA_GRAVITY * w.z);
    const float bend = SEA_CAP_BEND * (2.0f * SeaNoise(x / SEA_CAP_BEND_SIZE + 9.0f, z / SEA_CAP_BEND_SIZE - 3.0f) - 1.0f);
    const float phase = SeaPhase(w, x, z, t) + bend;
    const float since = SeaSince(phase, omega);
    const float index = SeaCrestIndex(phase + omega * since);
    const float cut = lerp(0.85f, 0.45f, gust);
    const float arc = smoothstep(cut, cut + 0.25f, SeaNoise((w.y * x - w.x * z) / SEA_CAP_LENGTH + index * 7.31f,
                                                           (t - since) / SEA_CAP_SECONDS + index * 3.17f));
    return SEA_CAP_LIGHT * arc * open * SeaPatch(x, z) * SeaTrail(since, omega, fade, SeaShown(length, along));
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
#define SEA_GLOW_HIGH 4.0f      // ... for an eye high over the sea this many times farther (SeaFromAbove)
#define SEA_GRAIN_SHARE 0.135f  // the mean of a soft spot over its cell: the sparkles are scaled by its inverse, so the grain's mean is 1
#define SEA_GRAIN_LOW 0.92f     // the part of a faint glow's light between the sparkles (the rest is gathered into them) ...
#define SEA_GRAIN_HIGH 0.96f    // ... and of a core's: a faint glow is a scatter of sparkles, a core almost even light
#define SEA_FLICKER 7.0f        // UNITS: flashes a second: how often a cell's sparkle moves and draws a new brightness
#define SEA_UNDER 0.10f         // the soft glow under the surface, a part of the energy read there
#define SEA_UNDER_DEPTH 0.35f   // UNITS: metres under the surface: the first read; the second twice as deep, fainter
#define SEA_DASH_CELL 0.15f     // UNITS: metres: how deep the patches of flat water that hold the glow are, away from the eye: the larger ones ...
#define SEA_DASH_FINE 0.10f     // UNITS: metres: ... and the smaller ones that fray them
#define SEA_DASH_LONG 3.2f      // how many times as long they are across the view
#define SEA_DASH_TURN 0.5235988f // UNITS: radians: from one layer of patches to the next (30 degrees): none lies more than 15 off the view
#define SEA_DASH_PIXELS 1.8f    // the pixels a patch's cell is high on the screen at least: farther the cells grow by octaves
#define SEA_DASH_CUT 0.675f     // the noise over which there is a patch: a tenth of the water (with a quarter the patches ran together)
#define SEA_DASH_EDGE 0.05f     // the soft edge of a patch, in the noise's value
#define SEA_DASH_DRIFT 0.12f    // UNITS: metres a second: the two sizes run apart, so the patches grow, part and close
#define SEA_DASH_GROUP 5.0f     // UNITS: metres: dark water of this size parts the patches into groups ...
#define SEA_DASH_DARK 1.0f      // ... where a slow noise is under its middle, by this much of what it lacks
#define SEA_STROKE_GAP 0.05f    // the part of the energy left between the patches of the glow for a low eye ...
#define SEA_STROKE_GATHER 4.2f  // ... and what the energy in a patch is multiplied by (SeaStrokeShare)
#define SEA_HIT 2.6f            // the energy of the flash where a crest of the swell meets a post or a hull ...
#define SEA_HIT_REACH 0.6f      // UNITS: metres of water over what stands in it: ... as far as the water is this shallow there
#define SEA_SPILL 1.8f          // the light the lit water throws on a wall or a hull just over it, a part of its own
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
// farther: the far glow is fainter and goes into the haze of the night with the rest of the sea, so near and far differ. `high`: SeaFromAbove.
float SeaGlowAway(float away, float high)
{
    return 1.0f / (1.0f + max(away - SEA_GLOW_NEAR, 0.0f) / (SEA_GLOW_FAR * lerp(1.0f, SEA_GLOW_HIGH, high)));
}

// How far an eye `above` metres over the water looks down on the sea, 0 (from the quay) .. 1 (from the heights of the town). A low eye
// sees the facets of the ripples edge on, and between them no light: the dashes (SeaDashes). A high eye looks into
// the water, past the gaps: the bands are whole, and it sees less of the haze that lies on the sea.
float SeaFromAbove(float above)
{
    return smoothstep(8.0f, 35.0f, above);
}

// The noise the patches are cut from, about 0, at `u` metres along their length and `w` across it: two sizes that run apart.
float SeaDashNoise(float u, float w, float t, float size)
{
    const float drift = t * SEA_DASH_DRIFT;
    return 0.65f * CloudNoise((u + drift) / (SEA_DASH_LONG * SEA_DASH_CELL * size) + 3.7f, w / (SEA_DASH_CELL * size) - 9.1f) +
           0.35f * CloudNoise((u - drift) / (SEA_DASH_LONG * SEA_DASH_FINE * size) - 8.3f, w / (SEA_DASH_FINE * size) + 2.9f) - 0.5f;
}

// Whether the water at the place at rest (x, z) lies in a patch that holds the glow at the time t, 0 .. 1; `foot` the pixel's
// SeaFootprint. Level water seen from h metres over it at a distance d is squeezed by h / d, which makes level dashes of the patches at
// every bearing; they are longer across the view only so that those near the eye, where the squeeze is weak, are no round blobs. There
// is a layer of them for every 30 degrees, fixed to the water, and the two nearest the way the eye looks are mixed: two layers alone, over
// x and over z, lay up to 45 degrees off, and the near dashes sloped. Where a cell would be under SEA_DASH_PIXELS high the cells are
// twice as large, and so on, the two nearest sizes mixed. A mix has less spread than its parts, which is given back, or fewer patches
// would be cut halfway. The noise of the groups only takes patches away: where it added some they ran together into sheets.
float SeaDashes(float x, float z, float t, float4 foot)
{
    const float turn = atan2(foot.x, foot.y) / SEA_DASH_TURN; // 0 looking along z
    const float layer = floor(turn);
    const float over = smoothstep(0.3f, 0.7f, turn - layer);
    const float level = max(log2(max(foot.w, 1.0e-5f) * SEA_DASH_PIXELS / SEA_DASH_CELL), 0.0f);
    const float low = exp2(floor(level));
    const float part = level - floor(level);
    float n = 0.0f;
    float square = 0.0f;
    for (int i = 0; i < 4; ++i)
    {
        const bool next = (i & 1) == 1;
        const bool large = i > 1;
        const float share = (next ? over : 1.0f - over) * (large ? part : 1.0f - part);
        if (share > 0.0f)
        {
            const float angle = (next ? layer + 1.0f : layer) * SEA_DASH_TURN;
            const float sine = sin(angle);
            const float cosine = cos(angle);
            n += share * SeaDashNoise(x * cosine - z * sine, x * sine + z * cosine, t, large ? 2.0f * low : low);
            square += share * share;
        }
    }
    const float group = CloudNoise(x / SEA_DASH_GROUP + 11.3f, z / SEA_DASH_GROUP - 4.1f) - 0.5f;
    n = 0.5f + n / sqrt(square) + SEA_DASH_DARK * min(group, 0.0f);
    return smoothstep(SEA_DASH_CUT - SEA_DASH_EDGE, SEA_DASH_CUT + SEA_DASH_EDGE, n);
}

// What the patches make of the energy `metres` from the coast: `stroke` 0 .. 1 (SeaDashes), `high` SeaFromAbove. A low eye sees
// the light in the flat pieces between the ripples only, and there the light of the gaps round them as well (SEA_STROKE_GATHER; with a
// tenth of the water in the patches their mean stays under 1, so no light is made): a few bright dashes on dark water. The line at the
// foot of the coast (SeaLap) is broken water with no ripples to part it: it stays whole.
float SeaStrokeShare(float stroke, float metres, float high)
{
    const float parted = lerp(SEA_STROKE_GAP, SEA_STROKE_GATHER, stroke);
    const float open = smoothstep(0.5f * SEA_LAP_FAR, 1.5f * SEA_LAP_FAR, metres) * (1.0f - high);
    return lerp(1.0f, parted, open);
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
