// TownRules.h - the rules of the town that need nothing of the session but its objects: what E does (a thing in
// reach), the one key prompt, whether the body fits in a moment, and the numbers of the
// follow camera from the config. Free functions over the objects of scene/; app/TownSession calls them.
#pragma once

#include "core/Config.h"
#include "core/Text.h"
#include "scene/BeatPlay.h"
#include "scene/FollowCamera.h"
#include "scene/Moments.h"
#include "scene/Player.h"
#include "scene/Prompts.h"
#include "scene/Things.h"
#include "scene/Ties.h"
#include "scene/Town.h"

#include <algorithm>
#include <string>

namespace dl
{

constexpr float kLeadSeconds = 6.0f;  // UNITS: seconds she says where to go on, after a save is opened
constexpr float kWordsSeconds = 7.0f; // UNITS: seconds a line read or heard stays on the screen at least (the last second fades): WordsSeconds

/// How long the line of a thing stays, UNITS: seconds: as long as a spoken one of its length, and the second in which it fades.
inline float WordsSeconds(const std::string& line)
{
    return std::max(kWordsSeconds, beats::BeatPlay::LineSeconds(text::Say(line.c_str())) + 1.0f);
}

/// Whether she has walked away from `from`, where a line was read: whoever walks on has read it.
inline bool WalkedOff(Vec3 from, Vec3 feet)
{
    constexpr float kFar = 2.5f; // UNITS: metres. TUNE: 2 .. 5: a step or two back while reading keeps the line, the way out of a room does not
    const Vec3 way{feet.x - from.x, feet.y - from.y, feet.z - from.z};
    return way.x * way.x + way.y * way.y + way.z * way.z > kFar * kFar;
}

/// The follow camera's numbers from [camera] (docs/DESIGN.md 3.7), each kept in a range that still frames the figure.
follow::Settings FollowSettingsFrom(const Config& config);

/// True when the body fits in the town's prop state `state`: none of its three balls overlaps a surface of it (a hair
/// less than its radius, so that standing on a floor fits) and its feet are not under the island's one water.
bool FitsInTown(const Player& player, const town::Moments& moments, const town::TownData& town, int state);

/// What E does when it is pressed on the ground: a thing of the town within reach (it opens, is taken or given before
/// the storm only, the causal rule; its trace comes up after it; a mark is read in every state). Every outcome goes to the log; a
/// refusal never changes the state. The line of the thing goes to `words`. Gives back the name of a mark that was read, else empty.
std::string HandleUse(const town::TownData& town, town::Things& things, town::Traces& traces, town::Moments& moments,
               const Player& player, int solidState, std::string& words, float& wordsLeft);

/// The prompt that says what E does with a line, a keg or a lamp; Count for nothing.
prompt::Kind PromptOfLine(tie::Act act);

/// The prompt of the town: the state of the game read into scene/Prompts.h. `active`: the body walks and is not
/// sinking. `state`: the prop state on the screen. `offerMap`: the player has not opened the map yet.
prompt::Shown ChoosePrompt(const town::TownData& town, const town::Things& things, const Player& player, int state,
                           bool active, bool offerMap, bool gripping, bool moveTold);

} // namespace dl
