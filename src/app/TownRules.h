// TownRules.h - the rules of the town that need nothing of the session but its objects: what E does (a thing of the
// past, a big thing or the lantern), the one key prompt, whether the body fits in a moment, and the numbers of the
// follow camera from the config. Free functions over the objects of scene/; app/TownSession calls them.
#pragma once

#include "core/Config.h"
#include "scene/Camera.h"
#include "scene/Carry.h"
#include "scene/FollowCamera.h"
#include "scene/Lantern.h"
#include "scene/Moments.h"
#include "scene/Notebook.h"
#include "scene/Player.h"
#include "scene/Prompts.h"
#include "scene/Things.h"
#include "scene/Town.h"

#include <string>

namespace dl
{

constexpr float kWordsSeconds = 7.0f; // UNITS: seconds a line read or heard stays on the screen (the last second fades)

/// The follow camera's numbers from [camera] (docs/DESIGN.md 3.7), each kept in a range that still frames the figure.
follow::Settings FollowSettingsFrom(const Config& config);

/// True when the body fits in `layer` of the town (with the circle of the lantern): none of its three balls overlaps a
/// surface (a hair less than its radius, so that standing on a floor fits) and its feet are not under the water of that
/// layer.
bool FitsInTown(const Player& player, const town::Moments& moments, const town::TownData& town, int layer);

/// What E does when it is pressed on the ground: a thing of the past within reach first (it opens, is taken or given in A
/// only, the causal rule; its trace comes up in B; a mark is read in either moment), otherwise the lantern (called back
/// from afar, set down ahead in A, or taken up). Every outcome goes to the log; a refusal never changes the state. The line
/// of the thing goes to `words`, and what a mark says is written in the notebook under its question. `recall`: E calls
/// the lantern back from afar (`[lantern] recall`; off by default, so that a lantern left behind is walked back to).
void HandleUse(const town::TownData& town, town::Things& things, town::Traces& traces, town::Lantern& lantern,
               town::Moments& moments, town::Moments& plain, const Player& player, const Camera& camera, int solidLayer,
               town::Notebook& notebook, std::string& words, float& wordsLeft, bool recall, town::Carry& carry);

/// The prompt of the town: the state of the game read into scene/Prompts.h. `active`: the body walks and is not
/// sinking. `layer`: the moment on the screen (0 = A). `offerSwitch`: the player has not used TAB yet. `offerMap`: nor
/// opened the map. `recall`: the reminder to call a far lantern back is offered (`[lantern] recall`).
prompt::Shown ChoosePrompt(const town::TownData& town, const town::Things& things, const town::Lantern& lantern,
                           const Player& player, const town::Moments& moments, int layer, bool active,
                           bool offerSwitch, bool offerMap, bool recall, const town::Carry& carry, bool gripping);

} // namespace dl
