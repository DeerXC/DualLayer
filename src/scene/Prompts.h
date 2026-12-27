// Prompts.h - which key prompt the screen shows now: the key and a verb, the only words of the game.
// Rule:      at most one prompt. For E, in order of importance: while a thing to push is gripped, LET GO and nothing else; a thing
//            within reach that is still shut (OPEN, GRAB, TAKE, GIVE or READ, as its verb says; only before the storm, because
//            in the storm night a handle does nothing, except a mark, which is read in any state). Last, and only when there is
//            nothing for E:
//            M MAP, offered to a player who has walked a while and has not opened the map yet. Nothing while the body
//            does not walk or is sinking. The camera's three (Raise, Shutter, Return) are chosen by scene/ScenePlay.h, each until
//            it is done once (docs/DESIGN.md 10.6); one for E goes before them.
// Screen:    Choose is the thing in reach alone. OnScreen sets it among all that asks for a key: the scene that plays, a talk, a person,
//            a line in her hands, a link (scene/Links.h), and what is only told; one order, read from the top.
// Plain logic, no Windows, no Direct3D: tested without a window (tests/test_overlay.cpp). The caller reads the state of
// the game into an Input and an Asked; this file knows nothing of the town.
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
    Move,   ///< the keys that move it, told until the first one has moved
    LetGo,  ///< a thing to push gripped: E lets go
    Give,   ///< a paper in the hands, to the person who wants it
    Read,   ///< a mark
    Map,    ///< M: the plan of the island
    Raise,   ///< the camera to the eye
    LineUp,  ///< the mouse, while a photo shows and does not lie on the world yet
    Shutter, ///< a photo lines up with the world: into it
    Return,  ///< back to the night
    Untie,   ///< a line where it is tied (scene/Ties.h)
    Tie,     ///< the line in her hands, to the place in reach
    PutDown, ///< the thing in her hands, to the place in reach
    Change,  ///< a thing for the other one that waits beside it
    Hang,    ///< a lantern, from the open to under the eaves
    PickPhoto, ///< the one of the place where Sora is (scene/Where.h)
    ShowPhoto, ///< the one chosen of the raised photos, to the other one of the talk
    Photos,  ///< the photos in her hand, to show one in a talk (render/PhotoFan.h)
    Notebook, ///< the notebook, told once after the names were copied (DESIGN 10.6)
    Talk,    ///< a person who has something to say (scene/TalkPlay.h)
    Knock,   ///< the door of a house of the list (scene/Homes.h)
    Wind,    ///< the clockwork of the lighthouse, held (scene/Clockwork.h)
    Walk,    ///< the keys that move her, told once as the opening frees her (DESIGN 5.1)
    GoUp,    ///< a way that is not walked, to its upper end (scene/Links.h)
    GoDown,  ///< the same, to its lower end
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
    case Kind::Move:
        return {"W A S D", "MOVE"};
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
    case Kind::LineUp:
        return {"MOUSE", "LINE IT UP"};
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
    case Kind::Hang:
        return {"E", "HANG UP"};
    case Kind::PickPhoto:
        return {"E", "THIS PLACE"};
    case Kind::ShowPhoto:
        return {"E", "SHOW A PHOTO"};
    case Kind::Photos:
        return {"Q", "SHOW A PHOTO"};
    case Kind::Notebook:
        return {"Q", "NOTEBOOK"};
    case Kind::Talk:
        return {"E", "TALK"};
    case Kind::Knock:
        return {"E", "KNOCK"};
    case Kind::Wind:
        return {"HOLD E", "WIND UP"};
    case Kind::Walk:
        return {"W A S D", "WALK"};
    case Kind::GoUp:
        return {"E", "GO UP"};
    case Kind::GoDown:
        return {"E", "GO DOWN"};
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
    bool moveTold = true;     ///< she has moved one before: E, which lets go, is what is left to tell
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
        return {in.moveTold ? Kind::LetGo : Kind::Move, 1.0f};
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

/// What else of the game asks for a key this frame, beside the thing in reach.
struct Asked
{
    bool talking = false;      ///< a talk runs: E goes on with it, and its line is all there is to read
    bool lineRead = false;     ///< in it: the line has been there as long as it takes to read
    bool photosTold = false;   ///< in it: the key of the photos needs no telling now
    bool words = false;        ///< a line of a scene or a thought is on the screen
    bool beat = false;         ///< the scene that plays asks for a key
    Kind beatKey = Kind::Count; ///< the key it asks for; Count while it cannot be pressed
    bool studio = false;       ///< she stands at the door of the ending
    bool person = false;       ///< one to talk with is in reach
    bool door = false;         ///< a door to knock at is, and nothing else that E would do
    bool lineHasKey = false;   ///< a line, a keg or a lamp has E (scene/Ties.h), so the thing in reach has not
    Kind line = Kind::Count;   ///< what E does with it; Count: her hands are full, or she has just let go of it
    Kind way = Kind::Count;    ///< a link she stands at and is turned to (scene/Links.h): before a thing, which can be reached from more places
    Kind lesson = Kind::Count; ///< what the first photo teaches next (DESIGN 10.6)
    bool walk = false;         ///< the opening has freed her: the keys that move her are to be told
    bool notebook = false;     ///< the notebook is to be told
};

/// The one prompt the screen shows; `thing`: that of the thing in reach (Choose). From the top the first that asks has it: what plays,
/// then what E would do here, then what is only told, which never takes the place of a key that does something.
constexpr Shown OnScreen(const Shown& thing, const Asked& now)
{
    const auto full = [](Kind kind) { return kind != Kind::Count ? Shown{kind, 1.0f} : Shown{}; };
    if (now.talking)
    {
        return now.photosTold || !now.lineRead ? Shown{} : full(Kind::Photos);
    }
    if (now.words && !now.beat)
    {
        return full(now.lesson); // the words first: a label would stand on the subtitle; but how the camera is used is what the words are about
    }
    const Shown here = now.studio                      ? full(Kind::Knock)
                       : now.beatKey != Kind::Count ? full(now.beatKey)
                       : now.person                    ? full(Kind::Talk)
                       : now.lineHasKey                ? full(now.line)
                       : now.way != Kind::Count && thing.kind != Kind::LetGo ? full(now.way)
                       : now.door && thing.kind == Kind::Count ? full(Kind::Knock)
                                                       : thing;
    if (here.kind != Kind::Count && here.kind != Kind::Map)
    {
        return here;
    }
    if (now.lesson != Kind::Count)
    {
        return full(now.lesson);
    }
    if (now.walk && here.kind == Kind::Count)
    {
        return full(Kind::Walk);
    }
    return now.notebook ? full(Kind::Notebook) : here;
}

} // namespace dl::prompt
