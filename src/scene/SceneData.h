// SceneData.h - what the renderer draws one by one: a shape, where it stands, how it looks and in which prop states
// it exists. Why here: the objects of the town loop (the things that change, the sea, the halos) are made
// by the scene code and drawn by render/Models.cpp; both only need this record. Plain data: no Windows, no Direct3D.
// Space:     left-handed, +Y up (docs/CONVENTIONS.md).
// UNITS: metres, radians.
// Rules:     A shape is 1 metre big before the scale (a sphere: across). The world matrix of an object is
//            Scale * RotationX(tilt) * RotationY(yaw) * Translation (row vectors, read left to right).
#pragma once

#include <cmath>

namespace dl::scene
{

enum class ShapeKind
{
    Cube,
    Sphere,
    Cylinder,
    Torus,
    SeaGrid, ///< the sea's grid round the eye (render/MeshData.h MakeSeaGrid), whose vertices the waves move
    Count
};

// ---- the prop states (docs/DESIGN.md 12.1): one world in four states, each with its own props. A state is a bit of a
// mask on every object and in the town file (tools/map/dlt.py). What a picture shows is a state with a set of light
// (scene/Scenery.h).
inline constexpr int kStateEvening = 0;  ///< the evening moment
inline constexpr int kStateStorm = 1;    ///< the night after the storm: the night explored, the opening's storm, the ending
inline constexpr int kStateNoon = 2;     ///< the noon moment
inline constexpr int kStateFestival = 3; ///< the festival night: only the opening's 19:30 to 20:30
inline constexpr int kStateCount = 4;

constexpr unsigned StateBit(int state)
{
    return 1u << state;
}

inline constexpr unsigned kEvening = StateBit(kStateEvening);
inline constexpr unsigned kStorm = StateBit(kStateStorm);
inline constexpr unsigned kNoon = StateBit(kStateNoon);
inline constexpr unsigned kFestival = StateBit(kStateFestival);
inline constexpr unsigned kAllStates = kEvening | kStorm | kNoon | kFestival;
inline constexpr unsigned kIntact = kNoon | kEvening | kFestival; ///< the town before the storm

// ---- the two nights (docs/DESIGN.md 8.8): what the storm left depends on the aerial. A polygon of the town that is in
// one of them only has the bit of that night in its mask in the place of kStorm (town file version 31). No picture and no
// body is ever in these numbers: the state stays kStateStorm, and which night it is comes from Things::Mended.
inline constexpr int kNightMended = 4; ///< the aerial was mended: the harbour heard the warning
inline constexpr int kNightBroken = 5; ///< it was not

// ---- the sail of the festival's stage (docs/DESIGN.md 8.9): what depends on how it stands has the number of a look in the two bits
// over the nights, beside the states before the storm that it is in; 0, everything else, is there however the sail stands.
enum class Sail
{
    Half = 1, ///< half hoisted, no lamp behind it: the stage is made ready (the evening, and the festival night until the song)
    Up = 2,   ///< hoisted, its lamps lit by Models::SetSailLight, the public in its boats: the festival night alone
    Down = 3  ///< lowered on its yard: noon, the evening on which nobody sings, the festival night once the surge has it
};
inline constexpr int kSailShift = 6; ///< KEEP IN SYNC: SAIL_HALF in tools/map/dlt.py

/// How the sail stands in a picture of `state` when the owner says `sail`: down at noon; never up in the evening.
constexpr Sail SailIn(int state, Sail sail)
{
    return state == kStateNoon ? Sail::Down : state == kStateEvening && sail == Sail::Up ? Sail::Half : sail;
}

/// The bits of a picture or a body of `state`: its state, which night it is, how the sail stands (IsShown reads them).
constexpr unsigned StateBits(int state, bool mended, Sail sail = Sail::Half)
{
    return StateBit(state) | (state == kStateStorm ? StateBit(mended ? kNightMended : kNightBroken) : 0u) |
           static_cast<unsigned>(SailIn(state, sail)) << kSailShift;
}

/// The look of the sail a mask asks for, or 0.
constexpr unsigned SailOf(unsigned states)
{
    return (states >> kSailShift) & 3u;
}

/// Whether what has the mask `states` is in the picture `bits` (StateBits). Every bit set: always.
constexpr bool IsShown(unsigned states, unsigned bits)
{
    return states == ~0u || ((states & bits & (StateBit(kSailShift) - 1u)) != 0u && (SailOf(states) == 0u || SailOf(states) == SailOf(bits)));
}

/// Whether the mask is one that the night or the sail decides on: its polygons change while the state stays.
constexpr bool IsSwitched(unsigned states)
{
    return states > kAllStates;
}

/// The masks a polygon of the town may have: some of the four states, or one night of the two in the place of kStorm; or states before the
/// storm with a look of the sail.
constexpr bool IsPolygonMask(unsigned states)
{
    if (SailOf(states) != 0u)
    {
        const unsigned before = states & (StateBit(kSailShift) - 1u);
        return before != 0u && (before & ~kIntact) == 0u && states < 256u;
    }
    const unsigned night = states & ~kIntact;
    return states != 0u && (night == 0u || night == kStorm || night == StateBit(kNightMended) || night == StateBit(kNightBroken));
}

/// Whether `state` is one of the four and in the mask `states`.
constexpr bool HasState(unsigned states, int state)
{
    return state >= 0 && state < kStateCount && (states & StateBit(state)) != 0u;
}

/// Whether `state` is one before the storm: the town stands, and a hand can change it (scene/Things.h).
constexpr bool IsIntact(int state)
{
    return HasState(kIntact, state);
}

// The torus lies flat in the XZ plane round the Y axis (render/MeshData.h). At scale 1:
inline constexpr float kTorusMajor = 0.8f; // UNITS: metres, from the centre of the ring to the middle of the tube
inline constexpr float kTorusMinor = 0.3f; // UNITS: metres, the radius of the tube

// Materials: `checker` also says how a surface is drawn (shaders/models.hlsl). -1 the ground (kMatGround), 0 a plain
// surface (its paint in the fraction, PaintCode), 1 the glass of a window (kMatGlass), 2 the glass of a lamp (kMatLamp), 3 dry stone (kMatMasonry), 4 the sea, 7 a halo, 8 one that covers, 9 clear panes. KEEP IN SYNC: the shader compares with these numbers.
inline constexpr float kMatGround = -1.0f; ///< the ground: its colour from the map of its kinds (render/GroundMap.h), not its own
inline constexpr float kMatGlass =
    1.0f; ///< a window's glass (DESIGN 6.11, 6.12): lit warm or mirroring the sky; its shine strength holds its draw (WindowDraw)
inline constexpr float kMatLamp =
    2.0f; ///< the glass of a lamp: in the place of the shininess, when it goes out (scene/Lamps.h TimeLights)
inline constexpr float kMatMasonry = 3.0f; ///< a dry-stone wall (docs/DESIGN.md 7.13): its courses are drawn by the shader (shaders/masonry.hlsli)
inline constexpr float kMatSea =
    4.0f; ///< the sea (docs/DESIGN.md 6.6): drawn after everything solid, over a copy of the picture; its `glow` is how opaque it is
inline constexpr float kMatHalo =
    7.0f; ///< a soft glow round a lamp: a sphere added to the picture, its `glow` the strength (docs/DESIGN.md 6.3)
inline constexpr float kMatHaloOver = 8.0f; ///< a halo that also covers what is behind it: the lighthouse, whose glow stands on the sky
inline constexpr float kMatPane =
    9.0f; ///< the panes of the lighthouse's lantern (DESIGN 7.13): a ring of clear glass, blended over what is behind it; its shine strength is how high its doors are, its glow over 1 how full of the lamp's light it is

/// What a surface of the town is made of (docs/DESIGN.md 6.2): the shader paints each kind in its own way (shaders/paintwork.hlsli). KEEP IN SYNC:
/// the order of its table PAINT_KINDS, PAINT_ROOF, PAINT_ROCK and PAINT_SCULPTED.
enum class Paint
{
    None,
    Plaster,
    Stone,
    Wood,
    Roof,
    Enamel, ///< paint on wood: shutters, frames, doors, trims
    Iron,
    Rock,     ///< the natural rock: drawn by shaders/rockface.hlsli
    Sculpted, ///< rock with maps of its own (town::kRockNormal, kRockPaint): drawn by shaders/rockface.hlsli SculptedPaint
    Limewash, ///< the plaster of a room: calmer than that of a house, and no weather
    Floor,    ///< stone that looks up, worn smooth by feet: one flat colour
    Boards,   ///< the wood of a room, oiled
    Brass,    ///< brass and copper: metal that is kept clean
    Colour,   ///< what only has a colour: cloth, books, fruit, the plain trim of a house; the marks of enamel, without its gloss
    Varnish,  ///< wood and paint of a boat: no marks, for they stand still in the world and the boat does not
};

/// The material code of a painted surface: a plain one (0) with the number of its kind as a fraction, 1/40 to 14/40, so that every test for
/// another material still passes it by and the vertex needs no field more. KEEP IN SYNC: PAINT_CODES.
inline constexpr float kPaintCodes = 40.0f;
inline constexpr float kPaintIndoors = 0.25f; ///< added to the number of the kind in a room, which sees no sky to mirror. KEEP IN SYNC: PaintIndoors
constexpr float PaintCode(Paint kind, bool indoors = false)
{
    return (static_cast<float>(kind) + (indoors ? kPaintIndoors : 0.0f)) / kPaintCodes;
}

/// The code of a point of the glass of a window with a curtain, at the height `rise` in its window (0 the sill, 1 the head): it lies in 1.1 .. 1.4, over
/// kMatGlass, which is a glass without one, so the vertex needs no field more. KEEP IN SYNC: GLASS_SILL and GLASS_RISE of shaders/lighting.hlsli.
inline constexpr float kGlassSill = 0.1f;
inline constexpr float kGlassRise = 0.3f;
constexpr float GlassCode(float rise)
{
    return kMatGlass + kGlassSill + kGlassRise * rise;
}
constexpr bool IsGlassCode(float code)
{
    return code > kMatGlass - 0.5f && code < kMatGlass + 0.5f;
}

constexpr bool IsSea(float checker)
{
    return checker > kMatSea - 0.5f && checker < kMatSea + 0.5f;
}

/// The draw of window number `window` (0 .. 1), the windows counted in the order of the town file: the fractional part of
/// (window + 1) times the golden ratio. Neighbours in that order (the windows of one front, which the map tool writes side
/// by side) are spread over 0 .. 1 as evenly as a sequence can be, so a share of them lights about that share of every row
/// of windows; a hash of the place would light some fronts twice over and leave others dark. A set of light lights the
/// windows whose draw is under its share (render/LightingSet.h `windows`), so a larger share keeps the windows of a smaller
/// one lit. The same file gives the same draws in every run.
inline float WindowDraw(int window)
{
    const double golden = 0.6180339887498949;
    const double x = static_cast<double>(window + 1) * golden;
    return static_cast<float>(x - std::floor(x));
}

/// The place in that sequence of the first window of the town. A front that gains or loses glass moves every window after it to another draw, and with it which windows
/// of the clear night are lit (looked at and chosen, DESIGN 6.11); this number takes up the change. 9: the six windows the harbour office lost with its back wall in the bank and the three that looked at the wall next door.
constexpr int kFirstWindow = 9;

/// A halo is drawn after the water, added to what is behind it (kMatHaloOver also covers it), not lit, and casts no shadow; so are clear panes (kMatPane).
constexpr bool IsHalo(float checker)
{
    return checker > 6.5f;
}

struct SceneObject
{
    ShapeKind shape;
    float position[3]; // UNITS: metres, the centre of the object
    float scale[3];    // UNITS: metres: a shape is 1 metre big (a sphere: across), this stretches it
    float tilt;        // radians, round X, before the turn
    float colorSrgb[3];
    float checker; // the material code: -1 the ground, 0 plain, 1 glass, 4 the sea, 7 a halo, 8 one that covers
    float shineStrength;
    float shininess;
    unsigned states = kAllStates; // the prop states that have this object (not written = all four)
    float glow = 0.0f; // light of its own: 0 = none, 1 = its colour at full strength (a lamp, a hint, an orb)
    float yaw = 0.0f;  // radians, a fixed turn round Y after the tilt (a house turned to its street); 0 = axis-aligned
    int piece = -1;    // a mesh of data/close.dlc by its place in it, drawn in place of `shape` (docs/DESIGN.md 6.14); -1: none
};

} // namespace dl::scene
