// GameStart.h - the ways a session of the town can begin (docs/DESIGN.md 4). A choice of the menu ends the session that
// showed it, and src/main.cpp makes a new one for the choice (TownSession::Next).
// WHY a new session and no reset: a session has well over a hundred members, and one that a reset forgets is a fault that shows only in
//          the second game of a run. A new one starts from the constructor, as the first did. The GPU objects stay.
#pragma once

namespace dl
{

enum class GameStart
{
    None,        ///< no game of the story: a developer view, or nothing comes after this session
    Title,       ///< the title menu over a view of the island
    Opening,     ///< a new game, from the opening's first beat (DESIGN 5.1)
    Gallery,     ///< a new game from beat 8, the lighthouse gallery at 23:30: past the opening
    Continue,    ///< the save goes on; without one as Gallery (--story)
    FirstThread, ///< a chapter: a save written by hand, read as a save is
    FreePart,
    Finale,      ///< a chapter that begins on the west quay, where the photo of the studio's door was taken
};

/// The save a chapter goes on from; null for a start that is no chapter.
constexpr const char* ChapterFile(GameStart start)
{
    return start == GameStart::FirstThread ? "data/chapters/first_thread.txt"
           : start == GameStart::FreePart  ? "data/chapters/free_part.txt"
           : start == GameStart::Finale    ? "data/chapters/finale.txt"
                                           : nullptr;
}

} // namespace dl
