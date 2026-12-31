// hanging.hlsli - what hangs in the open and moves in the wind (docs/DESIGN.md 6.13, The wind): the flags of the fair, the hems of awnings and stalls, the edge of the stage's sail,
//                lanterns and signs. They are polygons of the static town: the vertex shader moves them, in the picture and in the shadow map alike.
// Vertex:      one that hangs says so in the place of its occlusion map (`hang`, render/StaticBatch.h kHangsFrom): x its kind and how far under the line that holds it it
//              lies, y the way the thing faces and a number of its own. The line itself is 0 under itself, so it never moves.
// Wind:        the gust of the plants (wind.hlsli WindAt) at the place, so the grass and the flag over it answer the same one. No state is kept: a function of place and time.
// Cloth:       turns about its line down the wind, at most HANG_MOST, and a wave runs down it. What has a counter behind it (HANG_BACKED) lifts to its free side alone.
// Washing:     light cloth in the lee of a wall. The push of the air grows with the square of the wind (as for the plants), so it stirs at noon and flies in the storm.
// Load:        the hook of a crane, a slow pendulum of iron that hardly minds a breeze.
// Pennant:     held by an upright: it turns about it down the wind, whichever way it was drawn, and falls the deeper the weaker the wind is.
// Lantern:     a pendulum of a few degrees about the point it hangs from, sheared and not turned: at 6 degrees the difference is under a millimetre a hand.
// Rejected:    joints for each cloth, as the washing has (scene/Washing.h): some hundreds of flags would each be a figure of its own; a noise of their own, by which each thing
//              moved at another time than the grass beside it.
// Needs:       wind.hlsli first. No register, no buffer: also C++ (tests/test_hanging.cpp). KEEP IN SYNC: render/StaticBatch.h (kHangsFrom ..), the kinds of tools/map/island/mesh.py.
#ifndef DL_HANGING_HLSLI
#define DL_HANGING_HLSLI

#define HANG_FROM 1000.0f      // hang.x: this much for each kind, and the metres under the line
#define HANG_CLOTH 1.0f        // the kinds: a cloth free on both sides ...
#define HANG_BACKED 2.0f       // ... one with something behind it ...
#define HANG_LANTERN 3.0f      // ... a thing on a cord ...
#define HANG_BOARD 4.0f        // ... a board under a bar ...
#define HANG_PENNANT 5.0f      // ... a pennant on its mast
#define HANG_SAIL 6.0f         // ... a sail between its yard and its tied corners
#define HANG_WASHING 7.0f     // ... washing on its line before a wall: as what is backed, but its wind is the square of the open wind
#define HANG_LOAD 8.0f        // ... the hook of a crane on its long rope
#define HANG_KINDS 8.0f        // added to the kind once: it hangs on the boats of the stage and rides with them; twice: on the outer one as the storm left her (surge.hlsli)
#define HANG_LEAN 1.15f        // UNITS: radians: the lean of a cloth in a wind of 1. TUNE: 1 .. 1.6
#define HANG_WAVE 0.42f        // UNITS: radians: the swing of the wave in a wind of 1
#define HANG_MOST 1.25f        // UNITS: radians: no cloth stands higher than this
#define HANG_ALONG 0.35f       // the least part of the wind that a cloth takes when it blows along its line
#define HANG_DRAG 0.16f        // the hem is dragged along the line by this part of its length in a wind of 1
#define HANG_PRESSED 0.05f     // UNITS: radians: a cloth with something behind it is pressed back no farther
#define HANG_BEAT 6.2f         // UNITS: radians a second: the wave of a cloth
#define HANG_RUNS 3.0f         // UNITS: radians a metre: the wave of a cloth runs down the wind, so a long hem does not flap as one board ...
#define HANG_BOWED 1.3f        // ... with a front that is not square to it
#define HANG_SWING 0.17f       // UNITS: radians: a lantern swings by so much in a wind of 1 ...
#define HANG_TILT 0.12f        // UNITS: radians: ... about a lean of so much
#define HANG_PENDULUM 4.1f     // UNITS: radians a second: a cord of 0.6 m
#define HANG_LOAD_BEAT 2.0f    // UNITS: radians a second: a rope of 2.4 m, sqrt(g / length)
#define HANG_LOAD_SWING 0.07f  // UNITS: radians: iron hardly minds a breeze: it swings by so much in a wind of 1, and not at all at noon
#define HANG_BOARD_SWING 0.24f // UNITS: radians: a board under its bar
#define HANG_BELLY 0.95f       // UNITS: radians: a sail that is full, in a wind from HANG_FILLS on; it is slack under HANG_SLACK
#define HANG_SLACK 0.06f
#define HANG_FILLS 0.48f
#define HANG_SWAY 0.09f        // UNITS: radians: ... and swings on by so much while it is slack
#define HANG_FALL 1.1f         // UNITS: radians: a pennant in no wind falls so far under the level; in a wind of HANG_FULL it stands out
#define HANG_FULL 0.45f

// Whether the vertex hangs.
bool Hangs(float2 hang)
{
    return hang.x > 0.5f * HANG_FROM;
}

// What it rides on: 0 nothing, 1 the boats of the stage, 2 the outer one as the storm left her.
float HangsAboard(float2 hang)
{
    return max(floor((floor(hang.x / HANG_FROM) - 1.0f) / HANG_KINDS), 0.0f);
}

// How full a sail stands in the wind: 0 it hangs slack in folds, 1 it is a belly.
float HangFull(float wind)
{
    return smoothstep(HANG_SLACK, HANG_FILLS, wind);
}

// The normal of a vertex at (x, z) that hangs. A cloth keeps that of still air, as a crown does: a small lean takes it over the step of the sun's light, and an awning would go
// white with each gust. A sail is seen to fill by its folds, which are pulled smooth.
float3 HangNormal(float3 n, float2 hang, float x, float z, float t, float heading, float strength)
{
    float kind = floor(hang.x / HANG_FROM);
    const float under = hang.x - HANG_FROM * kind;
    kind -= HANG_KINDS * HangsAboard(hang);
    if (kind < HANG_SAIL - 0.5f || kind > HANG_SAIL + 0.5f)
    {
        return n;
    }
    const float2 face = float2(sin(hang.y), cos(hang.y));
    const float side = n.x * face.x + n.z * face.y < 0.0f ? -1.0f : 1.0f;
    const float pulled = 0.9f * HangFull(WindAt(x, z, t, heading, strength)) * smoothstep(0.0f, 0.5f, under);
    return normalize(lerp(n, float3(side * face.x, n.y, side * face.y), pulled));
}

// How far a vertex at (x, z) that hangs is moved at the time t: metres over x, y, z.
float3 HangMove(float2 hang, float x, float z, float t, float heading, float strength)
{
    float kind = floor(hang.x / HANG_FROM);
    const float under = hang.x - HANG_FROM * kind; // UNITS: metres below the line
    kind -= HANG_KINDS * HangsAboard(hang);
    const float2 blows = float2(sin(heading), cos(heading));
    if (kind > HANG_LOAD - 0.5f)
    {
        // two slow beats that are no multiple of each other: it swings on for a while and dies down, along the wind more than across it.
        // It takes the strength of the wind and no single gust, which would jerk it as if it had no weight
        const float far = under * strength * strength * strength * strength * HANG_LOAD_SWING;
        const float along = far * (0.6f + 0.7f * sin(HANG_LOAD_BEAT * t) + 0.3f * sin(0.83f * HANG_LOAD_BEAT * t + 1.0f));
        const float across = far * 0.5f * sin(0.96f * HANG_LOAD_BEAT * t + 2.0f);
        return float3(along * blows.x + across * blows.y, 0.0f, along * blows.y - across * blows.x);
    }
    const float blown = WindAt(x, z, t, heading, strength);
    const bool washing = kind > HANG_WASHING - 0.5f;
    const float wind = washing ? blown * blown : blown;
    kind = washing ? HANG_BACKED : kind;
    const float phase = 1.7f * hang.y; // whole turns are the number of its own: no two flags swing together
    const float2 face = float2(sin(hang.y), cos(hang.y)); // the way it faces, over x and z
    if (kind > HANG_LANTERN - 0.5f && kind < HANG_LANTERN + 0.5f)
    {
        const float along = wind * (HANG_TILT + HANG_SWING * sin(HANG_PENDULUM * t + phase));
        const float across = 0.6f * wind * HANG_SWING * sin(0.93f * HANG_PENDULUM * t + 2.3f * phase);
        return float3(under * (along * blows.x + across * blows.y), 0.0f, under * (along * blows.y - across * blows.x));
    }
    if (kind > HANG_SAIL - 0.5f)
    {
        // it fills to the side its belly is cut to and falls slack again; while it fills it shakes, the shake runs along the yard and is gone where it stands full
        const float full = HangFull(wind);
        const float beat = HANG_BEAT * t - HANG_RUNS * (x * face.y - z * face.x);
        const float shake = HANG_WAVE * wind * (1.0f - 0.5f * full) * (sin(beat - 2.0f * under) + 0.4f * sin(1.63f * beat - 3.0f * under))
                          + HANG_SWAY * (1.0f - full) * smoothstep(0.0f, HANG_SLACK, wind) * sin(0.31f * beat);
        const float turn = HANG_BELLY * full + shake;
        const float slide = 0.14f * under * full * sin(0.5f * beat); // along the yard
        return float3(under * sin(turn) * face.x + slide * face.y, under * (1.0f - cos(turn)), under * sin(turn) * face.y - slide * face.x);
    }
    const float push = face.x * blows.x + face.y * blows.y; // 1: it blows on the back and lifts the hem to the way it faces
    if (kind > HANG_PENNANT - 0.5f)
    {
        // its place on the mast is the drawn one less `under` along the way it was drawn; from there it goes `under` down the wind
        const float full = saturate(wind / HANG_FULL);
        const float fall = HANG_FALL * (1.0f - full) * (1.0f - full);
        const float beat = HANG_BEAT * t + phase - 4.0f * under; // the wave runs out along it, in a time of its own, and the end of a long one whips
        const float swing = (0.10f * min(under, 1.0f) + 0.12f * max(under - 1.5f, 0.0f)) * (sin(beat) + 0.35f * sin(1.7f * beat)) * full * (1.0f + 0.7f * WindStorm(wind));
        return float3(under * (cos(fall) * blows.x - face.x) + swing * blows.y, -under * sin(fall), under * (cos(fall) * blows.y - face.y) - swing * blows.x);
    }
    if (kind > HANG_BOARD - 0.5f)
    {
        const float turn = wind * HANG_BOARD_SWING * (0.5f * push + sin(0.85f * HANG_PENDULUM * t + phase));
        return float3(under * sin(turn) * face.x, under * (1.0f - cos(turn)), under * sin(turn) * face.y);
    }
    const float held = push < 0.0f ? min(push, -HANG_ALONG) : max(push, HANG_ALONG);
    // the lean is the cloth's, the wave runs down it to its hem and along it down the wind
    float lean = HANG_LEAN * wind * held;
    const float beat = HANG_BEAT * t + phase - HANG_RUNS * (x * blows.x + z * blows.y) + HANG_BOWED * (x * blows.y - z * blows.x);
    float wave = HANG_WAVE * wind * (sin(beat - 3.0f * under) + 0.4f * sin(1.63f * beat + 0.5f * phase - 5.0f * under));
    if (kind > HANG_BACKED - 0.5f)
    {
        lean = max(lean, 0.0f);
        wave = max(wave, -lean - HANG_PRESSED);
    }
    const float turn = clamp(lean + wave, -HANG_MOST, HANG_MOST);
    const float aside = under * sin(turn);
    const float drag = under * HANG_DRAG * wind * (face.y * blows.x - face.x * blows.y); // along the line, down the wind
    return float3(aside * face.x + drag * face.y, under * (1.0f - cos(turn)), aside * face.y - drag * face.x);
}

#endif
