// Prompts.h - which key prompt the screen shows now: the key and a verb, the only words of the game.
// Rule:      at most one prompt. For E, in order of importance: while a thing to push is gripped, LET GO and nothing else; a thing of the past within reach that is still shut
//            (OPEN, GRAB, TAKE, GIVE or READ, as its verb says; only in the past, because in the present a handle does
//            nothing, except a mark, which is read in either moment); the lantern set down far away (CALL THE LANTERN, dimmed: a reminder); the lantern
//            within reach (TAKE); a big thing within reach in the past (CARRY: the lantern is set down for it); the
//            lantern in hand on the ground in the past (PUT DOWN, dimmed). While a big thing is carried, only PLACE at a
//            free slot within reach, or READ at a mark. Last, and only when
//            there is nothing for E: TAB SWITCH WORLD, offered to a player who has not switched the moment yet (the
//            first lesson), and after it M MAP, offered to a player who has walked a while and has not opened the map
//            yet. Nothing while the body does not walk or is sinking.
// Plain logic, no Windows, no Direct3D: tested without a window (tests/test_overlay.cpp). The caller reads the state of
// the game into an Input; this file knows nothing of the town.
#pragma once

namespace dl::prompt
{

enum class Kind
{
    Take,
    PutDown,
    Open, ///< a thing that changes, at its handle in A (scene/Things.h)
    Push,   ///< a thing to push, at its handle in A: GRAB it (scene/Shove.h)
    LetGo,  ///< a thing to push gripped: E lets go
    Give,   ///< a paper in the hands, to the person who wants it
    Read,   ///< a mark
    Recall, ///< the lantern, set down far away: back to the hand
    Switch, ///< TAB: the first lesson of the game
    Map,    ///< M: the plan on two sheets of tracing paper
    Carry,  ///< a big thing, in the past: into both hands (scene/Carry.h)
    Place,  ///< the big thing in the hands, onto the free slot within reach
    Count
};

inline constexpr int kKindCount = static_cast<int>(Kind::Count);

inline constexpr float kRecallAlpha = 0.45f; ///< how strong the reminder to call the lantern is drawn
inline constexpr float kPutDownAlpha = 0.6f; ///< how strong the offer to put the lantern down is drawn
inline constexpr float kMapAlpha = 0.55f;    ///< how strong the offer of the map is drawn

struct Text
{
    const char* key;
    const char* verb;
};

/// The key and the verb of each prompt, in English (said in the language of the screen by core/Text.h).
constexpr Text TextOf(Kind k)
{
    switch (k)
    {
    case Kind::Take:
        return {"E", "TAKE"};
    case Kind::PutDown:
        return {"E", "PUT DOWN"};
    case Kind::Open:
        return {"E", "OPEN"};
    case Kind::Push:
        return {"E", "GRAB"};
    case Kind::LetGo:
        return {"E", "LET GO"};
    case Kind::Give:
        return {"E", "GIVE"};
    case Kind::Read:
        return {"E", "READ"};
    case Kind::Recall:
        return {"E", "CALL THE LANTERN"};
    case Kind::Switch:
        return {"TAB", "SWITCH WORLD"};
    case Kind::Map:
        return {"M", "MAP"};
    case Kind::Carry:
        return {"E", "CARRY"};
    case Kind::Place:
        return {"E", "PLACE"};
    case Kind::Count:
        break;
    }
    return {"", ""};
}

/// What the game knows this frame.
struct Input
{
    bool active = false;     ///< the body walks and is not sinking: E means something
    int layer = 0;           ///< the moment on the screen: 0 = A (the past), 1 = B
    Kind thing = Kind::Count; ///< the prompt of a still shut thing (or a mark) within reach; Count for none
    bool lanternFar = false; ///< the lantern is set down, out of reach but not out of call
    bool lanternInReach = false;
    bool lanternCarried = false;
    bool grounded = false;    ///< the body stands on something
    bool offerSwitch = false; ///< the player has not switched the moment yet and has had time to find out how
    bool offerMap = false;    ///< the player has walked a while and has never opened the map
    bool gripping = false;    ///< a thing to push is held (scene/Shove.h)
    bool carrying = false;    ///< a big thing is in the hands
    bool carryInReach = false; ///< a big thing on a slot within reach (the hands empty)
    bool placeInReach = false; ///< carrying, and a free slot within reach
};

struct Shown
{
    Kind kind = Kind::Count; ///< Kind::Count = nothing
    float alpha = 0.0f;
    const char* label = nullptr; ///< what the thing of the prompt is called (ThingDef::label), shown over it; null for none
};

/// The prompt for E, or nothing.
constexpr Shown Choose(const Input& in)
{
    if (!in.active)
    {
        return {};
    }
    if (in.gripping)
    {
        return {Kind::LetGo, 1.0f};
    }
    if (in.carrying)
    {
        if (in.placeInReach && in.layer == 0 && in.grounded)
        {
            return {Kind::Place, 1.0f};
        }
        return in.thing == Kind::Read ? Shown{Kind::Read, 1.0f} : Shown{};
    }
    if (in.thing != Kind::Count && (in.layer == 0 || in.thing == Kind::Read))
    {
        return {in.thing, 1.0f};
    }
    if (in.lanternFar)
    {
        return {Kind::Recall, kRecallAlpha};
    }
    if (!in.lanternCarried && in.lanternInReach)
    {
        return {Kind::Take, 1.0f};
    }
    if (in.carryInReach && in.layer == 0 && in.grounded)
    {
        return {Kind::Carry, 1.0f};
    }
    if (in.lanternCarried && in.layer == 0 && in.grounded)
    {
        return {Kind::PutDown, kPutDownAlpha};
    }
    if (in.offerSwitch)
    {
        return {Kind::Switch, 1.0f};
    }
    if (in.offerMap)
    {
        return {Kind::Map, kMapAlpha};
    }
    return {};
}

} // namespace dl::prompt
