// TownRules.cpp - the rules of the town (app/TownRules.h): E on a thing; the key prompt;
// the fit of the body; the numbers of the follow camera.
#include "app/TownRules.h"

#include "core/Log.h"
#include "render/Projection.h"

namespace dl
{

prompt::Kind PromptOfLine(tie::Act act)
{
    switch (act)
    {
    case tie::Act::Untie:
        return prompt::Kind::Untie;
    case tie::Act::Tie:
        return prompt::Kind::Tie;
    case tie::Act::TakeUp:
        return prompt::Kind::Take;
    case tie::Act::PutDown:
        return prompt::Kind::PutDown;
    case tie::Act::Change:
        return prompt::Kind::Change;
    case tie::Act::Hang:
        return prompt::Kind::Hang;
    case tie::Act::None:
        break;
    }
    return prompt::Kind::Count;
}

namespace
{

/// The prompt that says what E does to a thing of the town.
prompt::Kind PromptOfVerb(town::Verb verb)
{
    switch (verb)
    {
    case town::Verb::Open:
        return prompt::Kind::Open;
    case town::Verb::Push:
        return prompt::Kind::Push;
    case town::Verb::Take:
        return prompt::Kind::Take;
    case town::Verb::Give:
        return prompt::Kind::Give;
    case town::Verb::Read:
        return prompt::Kind::Read;
    }
    return prompt::Kind::Count;
}

} // namespace

follow::Settings FollowSettingsFrom(const Config& config)
{
    // read as written, then held to the ranges by follow::Held, where a test reaches them
    follow::Settings s;
    const auto read = [&config](const char* key, float fallback) { return config.GetFloat("camera", key, fallback); };
    s.nearDistance = read("near_distance", s.nearDistance);
    s.farDistance = read("far_distance", s.farDistance);
    s.fullDistance = read("full_distance", s.fullDistance);
    s.distance = read("view_distance", s.distance);
    s.wheelStep = read("wheel_step", s.wheelStep);
    s.zoomEase = read("zoom_ease", s.zoomEase);
    s.nearFovDeg = read("near_fov_deg", s.nearFovDeg);
    s.fovDeg = read("fov_deg", s.fovDeg);
    s.pivotDrop = read("pivot_drop", s.pivotDrop);
    s.headBelow = read("head_below", s.headBelow);
    s.nearHeadBelow = read("near_head_below", s.nearHeadBelow);
    s.pulledFovDeg = read("pulled_fov_deg", s.pulledFovDeg);
    s.pulledRise = read("pulled_rise", s.pulledRise);
    s.pullEase = read("pull_ease", s.pullEase);
    s.pitchMin = read("pitch_min", s.pitchMin);
    s.pitchMax = read("pitch_max", s.pitchMax);
    return follow::Held(s, kMinFovYDegrees, kMaxFovYDegrees);
}

bool FitsInTown(const Player& player, const town::Moments& moments, const town::TownData& town, int state)
{
    const float r = player.GetSettings().radius;
    for (int i = 0; i < 3; ++i)
    {
        Vec3 c = player.Ball(i);
        if (moments.PushOut(c, r - 0.03f, state) > 0.005f)
        {
            return false;
        }
    }
    return !town.Submerged(player.Feet());
}

std::string HandleUse(const town::TownData& town, town::Things& things, town::Traces& traces, town::Moments& moments,
               const Player& player, int solidState, std::string& words, float& wordsLeft)
{
    const int which = things.Reachable(player.Feet(), solidState);
    if (which < 0)
    {
        return {};
    }
    using TR = town::Things::Result;
    const Vec3 balls[3] = {player.Ball(0), player.Ball(1), player.Ball(2)};
    const town::ThingDef& def = town.things[static_cast<std::size_t>(which)];
    const char* name = def.name.c_str();
    const TR result = things.Use(player.Feet(), balls, 3, player.GetSettings().radius, solidState, moments, traces);
    if (!things.Text().empty())
    {
        words = things.Text();
        wordsLeft = WordsSeconds(words);
    }
    switch (result)
    {
    case TR::Opened:
        DL_LOG_INFO("Stage", "%s: done", name);
        break;
    case TR::Taken:
        DL_LOG_INFO("Stage", "%s: taken (%s)", name, things.Held().c_str());
        break;
    case TR::Given:
        DL_LOG_INFO("Stage", "%s: given, and it is done", name);
        break;
    case TR::NeedsItem:
        DL_LOG_INFO("Stage", "%s: refused (he wants something else; nothing is lost)", name);
        break;
    case TR::HandsFull:
        DL_LOG_INFO("Stage", "%s: the hands are full", name);
        break;
    case TR::Read:
        DL_LOG_INFO("Stage", "%s: read", name);
        break;
    case TR::OnlyInPast:
        DL_LOG_INFO("Stage", "%s: nothing done after the storm began changes it", name);
        break;
    case TR::Refused:
        DL_LOG_INFO("Stage", "%s not opened: it would close on the body", name);
        break;
    case TR::AlreadyOpen:
    case TR::Grip: // a thing to push is gripped by Shoving, before E gets here
    case TR::Nothing:
        break;
    }
    return result == TR::Read ? def.name : std::string();
}

prompt::Shown ChoosePrompt(const town::TownData& town, const town::Things& things, const Player& player, int state,
                           bool active, bool offerMap, bool gripping, bool moveTold)
{
    prompt::Input in;
    in.active = active;
    in.state = state;
    in.gripping = gripping;
    in.moveTold = moveTold;
    const int handle = things.Reachable(player.Feet(), state);
    // a thing to push is gripped again on its goal too: it can be pulled off it
    if (handle >= 0 && (!things.Open(static_cast<std::size_t>(handle)) || things.IsPush(static_cast<std::size_t>(handle))))
    {
        in.thing = PromptOfVerb(town.things[static_cast<std::size_t>(handle)].verb);
    }
    in.offerMap = offerMap;
    prompt::Shown shown = prompt::Choose(in);
    if (in.thing != prompt::Kind::Count && shown.kind == in.thing)
    {
        const std::string& label = town.things[static_cast<std::size_t>(handle)].label;
        shown.label = label == "?" ? "" : label.c_str(); // the thing is named over its key; one that has no name yet has the key alone
    }
    return shown;
}

} // namespace dl
