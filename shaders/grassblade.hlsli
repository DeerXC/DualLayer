// grassblade.hlsli - the shape of a blade of grass (docs/DESIGN.md 6.13): how wide and how high it is at a distance, how it is bent, and where each of its corners lies.
//                   A blade is no mesh: the vertex shader (grass.hlsli) makes its corners from the row of its tuft (render/Grass.h) and the number of the corner.
// Corners:     seven, in three pairs and a point: 0 1 at the root, 2 3 and 4 5 up the blade, 6 the tip (GrassAlong, GrassAcross). Far off only 0, 1 and 6 are drawn, one triangle.
// Bend:        a blade is the arc of a circle that leaves the root upright (WindArc, wind.hlsli), so it keeps its length however far it is bent and its root never moves. The
//              ways it is bent - its own lean, the wind, the traveller's legs - are angles over x and z that are added. Rejected: Bezier curves, whose length has to be mended
//              after every bend.
// Distance:    far off fewer tufts are drawn (GrassShare), each blade wider by as much, so as much of the ground is covered as near the eye (Cook, Halstead, Planck and Ryu 2007,
//              "Stochastic simplification of aggregate detail"). A tuft that goes sinks into the ground over the last part of its share (GrassAlive): none pops.
// Quality:     one number 0 .. 1 for a slow GPU (config grass_quality): that part of the tufts is drawn, wider by as much, and all distances shrink with it (GrassReach), so at
//              a half the grass ends at 24 m. Half the tufts keep the look, as the blades that are left cover for the others.
// Needs:       wind.hlsli first. No register, no buffer: also C++ (tests/test_grass.cpp). KEEP IN SYNC: src/render/Grass.h (kGrass...).
#ifndef DL_GRASSBLADE_HLSLI
#define DL_GRASSBLADE_HLSLI

#define GRASS_CORNERS 7u
#define GRASS_WIDTH 0.044f     // UNITS: metres: of a blade at its root
#define GRASS_PIXELS 1.7f      // ... never under this many pixels: a thinner blade breaks into dots
#define GRASS_WIDEN 2.5f       // the most a far blade is widened
#define GRASS_THIN_FROM 9.0f   // UNITS: metres from the eye: every tuft is drawn up to here ...
#define GRASS_THIN_TO 24.0f    // ... and GRASS_LEAST of them from here ...
#define GRASS_LEAST 0.35f
#define GRASS_SINK 0.25f       // a tuft sinks over this part of the share: at a walk over two seconds and more, at a run over one
#define GRASS_END_FROM 18.0f   // UNITS: metres: ... all of them sink ...
#define GRASS_END 32.0f        // ... and are gone here: the ground alone, which has their colour
#define GRASS_EYE_FROM 1.0f    // UNITS: metres from the eye: a blade in front of the eye sinks ...
#define GRASS_EYE 0.5f
#define GRASS_BEND_MOST 1.35f  // UNITS: radians: a blade is not bent further
#define GRASS_WIND 0.85f       // UNITS: radians: what the storm adds to a blade; it grows between the wind and its square, as grass gives way more easily than a trunk
#define GRASS_PUSH 1.15f       // UNITS: radians: how far the traveller's legs press a blade down at the middle ...
#define GRASS_PUSH_REACH 0.55f // UNITS: metres: ... and how far out
#define GRASS_PUSH_HIGH 0.45f  // UNITS: metres: feet higher over the root, or lower, press nothing

// The part of its distances the grass keeps at a quality over 0.
float GrassReach(float quality)
{
    return 0.5f + 0.5f * quality;
}

// The part of the tufts drawn `metres` from the eye.
float GrassShare(float metres, float quality)
{
    return quality * lerp(1.0f, GRASS_LEAST, smoothstep(GRASS_THIN_FROM, GRASS_THIN_TO, metres / GrassReach(quality)));
}

// How high a tuft of the given order (0 .. 1) stands there, 0 .. 1 of its height. 0: it is not drawn.
float GrassAlive(float order, float metres, float quality)
{
    const float share = saturate((GrassShare(metres, quality) * (1.0f + GRASS_SINK) - order) / GRASS_SINK);
    return share * (1.0f - smoothstep(GRASS_END_FROM, GRASS_END, metres / GrassReach(quality))) * smoothstep(GRASS_EYE, GRASS_EYE_FROM, metres);
}

// The width of a blade at its root there. `pixel`: the size of a pixel at one metre.
float GrassWidth(float metres, float pixel, float quality)
{
    return max(GRASS_WIDTH * min(1.0f / GrassShare(metres, quality), GRASS_WIDEN), GRASS_PIXELS * pixel * metres);
}

// How far up the blade a corner lies (0 the root, 1 the tip), and how far to the side, in half widths. An ear of seed is a thin stalk with a wide head near its top.
float GrassAlong(uint corner, bool ear)
{
    return corner < 2u ? 0.0f : (corner > 5u ? 1.0f : (corner < 4u ? (ear ? 0.62f : 0.36f) : (ear ? 0.82f : 0.70f)));
}

float GrassAcross(uint corner, bool ear)
{
    const float wide = corner < 2u ? (ear ? 0.35f : 1.0f) : (corner > 5u ? 0.0f : (corner < 4u ? (ear ? 0.30f : 0.88f) : (ear ? 0.62f : 0.55f)));
    return corner % 2u == 0u ? -wide : wide;
}

// The angle the wind bends a blade by, down the wind, with a small tremble of its own (`phase`), less with the distance.
float GrassWind(float wind, float t, float phase, float metres)
{
    const float steady = GRASS_WIND * wind * (0.25f + 0.75f * wind);
    const float near = 1.0f - smoothstep(WIND_NEAR, WIND_FAR, metres);
    return steady * (0.86f + 0.14f * sin(3.1f * t + phase)) + 0.06f * wind * near * sin(9.0f * t + 2.3f * phase);
}

// The angle the traveller's legs bend a blade by, away from them: `r` metres from the feet in the plan, `above` the feet over the root.
float GrassPush(float r, float above)
{
    const float near = saturate(1.0f - r / GRASS_PUSH_REACH);
    return GRASS_PUSH * near * near * (3.0f - 2.0f * near) * saturate(2.0f - 2.0f * abs(above) / GRASS_PUSH_HIGH);
}

// A corner of a blade from its root: `along` of its `height` up, `aside` metres to the side (over x and z), the blade bent by the angles `bendX` and `bendZ`.
float3 GrassCorner(float along, float2 aside, float height, float bendX, float bendZ)
{
    const float bend = sqrt(bendX * bendX + bendZ * bendZ);
    const float held = min(1.0f, GRASS_BEND_MOST / max(bend, 1.0e-4f)) / max(height, 1.0e-4f); // the curvature is the angle over the length
    return WindArc(float3(aside.x, along * height, aside.y), 0.0f, float2(bendZ * held, bendX * held));
}

#endif
