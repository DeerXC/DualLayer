// Prompts.h - which key prompt the screen shows now: the key and a verb, the only words of the game.
// Rule:      at most one prompt. For E, in order of importance: while a thing to push is gripped, LET GO and nothing else; a thing
//            within reach that is still shut (OPEN, GRAB, TAKE, GIVE or READ, as its verb says; only before the storm, because
//            in the storm night a handle does nothing, except a mark, which is read in any state). Last, and only when there is
//            nothing for E:
//            M MAP, offered to a player who has walked a while and has not opened the map yet. Nothing while the body
//            does not walk or is sinking. The camera's three (Raise, Shutter, Return) are chosen by scene/ScenePlay.h, each until
//            it is done once (docs/DESIGN.md 10.6); one for E goes before them.
// Plain logic, no Windows, no Direct3D: tested without a window (tests/test_overlay.cpp). The caller reads the state of
// the game into an Input; this file knows nothing of the town.
#pragma once

#include "scene/SceneData.h"

#include <string>

namespace dl::prompt
{

enum class Kind
{
    Take,
    Open, ///< a thing that changes, at its handle before the storm (scene/Things.h)
    Push,   ///< a thing to push, at its handle before the storm: GRAB it (scene/Shove.h)
    LetGo,  ///< a thing to push gripped: E lets go
    Give,   ///< a paper in the hands, to the person who wants it
    Read,   ///< a mark
    Map,    ///< M: the plan of the island
    Raise,   ///< the camera to the eye
    Shutter, ///< a photo lines up with the world: into it
    Return,  ///< back to the night
    Untie,   ///< a line where it is tied (scene/Ties.h)
    Tie,     ///< the line in her hands, to the place in reach
    PutDown, ///< the thing in her hands, to the place in reach
    Change,  ///< a thing for the other one that waits beside it
    ShowPhoto, ///< the one chosen of the raised photos, to the other one of the talk
    Photos,  ///< the photos in her hand, to show one in a talk (render/PhotoFan.h)
    Notebook, ///< the notebook, told once after the names were copied (DESIGN 10.6)
    Talk,    ///< a person who has something to say (scene/TalkPlay.h)
    Walk,    ///< the keys that move her, told once as the opening frees her (DESIGN 5.1)
    Count
};

inline constexpr int kKindCount = static_cast<int>(Kind::Count);

inline constexpr float kMapAlpha = 0.55f; ///< how strong the offer of the map is drawn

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
    case Kind::Map:
        return {"M", "MAP"};
    case Kind::Raise:
        return {"HOLD RIGHT BUTTON", "CAMERA"};
    case Kind::Shutter:
        return {"LEFT BUTTON", "SHUTTER"};
    case Kind::Return:
        return {"HOLD TAB", "BACK TO THE NIGHT"};
    case Kind::Untie:
        return {"E", "UNTIE"};
    case Kind::Tie:
        return {"E", "TIE"};
    case Kind::PutDown:
        return {"E", "PUT DOWN"};
    case Kind::Change:
        return {"E", "CHANGE"};
    case Kind::ShowPhoto:
        return {"E", "SHOW A PHOTO"};
    case Kind::Photos:
        return {"Q", "SHOW A PHOTO"};
    case Kind::Notebook:
        return {"Q", "NOTEBOOK"};
    case Kind::Talk:
        return {"E", "TALK"};
    case Kind::Walk:
        return {"W A S D", "WALK"};
    case Kind::Count:
        break;
    }
    return {"", ""};
}

/// The prompt of E whose verb is `verb`; `other` for no such verb.
inline Kind KindOf(const std::string& verb, Kind other)
{
    for (int k = 0; k < kKindCount; ++k)
    {
        if (verb == TextOf(static_cast<Kind>(k)).verb)
        {
            return static_cast<Kind>(k);
        }
    }
    return other;
}

/// What the game knows this frame.
struct Input
{
    bool active = false;     ///< the body walks and is not sinking: E means something
    int state = scene::kStateEvening; ///< the prop state on the screen: a thing is used before the storm only, a mark is read in any
    Kind thing = Kind::Count; ///< the prompt of a still shut thing (or a mark) within reach; Count for none
    bool offerMap = false;    ///< the player has walked a while and has never opened the map
    bool gripping = false;    ///< a thing to push is held (scene/Shove.h)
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
    if (in.thing != Kind::Count && (scene::IsIntact(in.state) || in.thing == Kind::Read))
    {
        return {in.thing, 1.0f};
    }
    if (in.offerMap)
    {
        return {Kind::Map, kMapAlpha};
    }
    return {};
}

} // namespace dl::prompt
