// Where.h - "where is Sora?" (docs/DESIGN.md 5.2): once the three threads are done and enough of what tells of the studio is known, Nagi asks
// herself in the night, the ten photos of the tin box come up in her hand, and the player picks the one of the place.
// Words:  the question and what she thinks of each photo are entries of data/talk.tsv for the person nagi (where.ask, where.N1 ..). The right
//         photo teaches kPlace (learn:), and the aim after it (data/aims.tsv) names the door.
// Wrong:  the photo is answered with its own reason, and the question comes again. Put away, it waits until something is found or the
//         night is entered anew.
// Free:   the studio's door opens by the three threads alone: whoever walks there without the question has answered it.
// Plain C++, no Windows: tested without a window (tests/test_talk.cpp).
#pragma once

#include "core/Config.h"
#include "scene/Day.h"
#include "scene/Sight.h"

#include <algorithm>
#include <cstddef>

namespace dl::where
{

inline constexpr char kAsk[] = "where.ask";    ///< the entry of the question
inline constexpr char kPlace[] = "sora_place"; ///< the known fact that ends it
/// What tells of the studio: the empty hook, the drawing in Sora's room, what the father says.
inline constexpr const char* kClues[] = {"spare_key", "chalk_drawings", "teru_studio"};

/// How many of kClues must be known before she asks: [finale] clues, 0 .. 3.
inline int ReadClues(const Config& c)
{
    return std::clamp(static_cast<int>(c.GetFloat("finale", "clues", 2.0f)), 0, 3);
}

inline bool MayAsk(const day::Day& day, day::Moment moment, int clues)
{
    const auto known = std::count_if(std::begin(kClues), std::end(kClues), [&day](const char* fact) { return day.Knows(fact); });
    return moment == day::Moment::Night && sight::FinaleOpen(day) && !day.Has("sora") && !day.Knows(kPlace) && known >= clues;
}

/// Where the question stands.
enum class Step
{
    Open,     ///< not asked, or to be asked again
    Asked,    ///< its line is on the screen; the photos come up once it is read
    InHand,   ///< the photos are up
    Answered, ///< a photo was picked, and she says what she thinks of it
    Left      ///< put away
};

} // namespace dl::where
