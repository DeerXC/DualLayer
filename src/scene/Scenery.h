// Scenery.h - what one picture of the island shows: a prop state and a set of light (docs/DESIGN.md 12.1, 6.4).
// Why two numbers: the props and the light change apart. The storm of the opening and the calm of the ending show the same
//            props, the first in the light of the storm night, the second in that of the clear night.
// Who reads: render/Models.h GoTo (the picture); scene/Moments.h and scene/Things.h take its `state` (the solids, the things).
// Names:     the sceneries by name are for the developer views (--shots, --perf: src/app/CommandLine.h) and the tests.
// Plain data: tested without a window (tests/test_ripple.cpp).
#pragma once

#include "render/LightingSet.h"
#include "scene/Day.h"
#include "scene/SceneData.h"

#include <string>

namespace dl::scene
{

struct Scenery
{
    int state = kStateEvening; ///< the prop state: kStateEvening .. kStateFestival (scene/SceneData.h)
    int light = kLightEvening; ///< the set of light: kLightNoon .. kLightClear (render/LightingSet.h)
    bool operator==(const Scenery&) const = default;
};

/// The festival night, before the storm: the opening from 19:30 to 20:30. It is no moment of a Day.
inline constexpr Scenery kFestivalNight{kStateFestival, kLightClear};

/// The scenery of a moment of the game.
constexpr Scenery SceneryOf(day::Moment moment)
{
    switch (moment)
    {
    case day::Moment::Noon:
        return {kStateNoon, kLightNoon};
    case day::Moment::Evening:
        return {kStateEvening, kLightEvening};
    case day::Moment::Night:
        break;
    }
    return {kStateStorm, kLightNight};
}

/// The calm of the ending: the props after the storm in the light of the clear night.
inline constexpr Scenery kCalm{kStateStorm, kLightClear};

/// The scenery called "noon", "evening", "night", "clear" (the festival night) or "calm" into `out`; false for another
/// name.
inline bool SceneryByName(const std::string& name, Scenery& out)
{
    const struct
    {
        const char* name;
        Scenery scenery;
    } all[] = {{"noon", SceneryOf(day::Moment::Noon)},
               {"evening", SceneryOf(day::Moment::Evening)},
               {"night", SceneryOf(day::Moment::Night)},
               {"clear", kFestivalNight},
               {"calm", kCalm}};
    for (const auto& row : all)
    {
        if (name == row.name)
        {
            out = row.scenery;
            return true;
        }
    }
    return false;
}

} // namespace dl::scene
