// TownRules.cpp - the rules of the town (app/TownRules.h): E on a thing; the key prompt;
// the fit of the body; the numbers of the follow camera.
#include "app/TownRules.h"

#include "core/Log.h"
#include "render/Projection.h"

#include <algorithm>

namespace dl
{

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
    follow::Settings s;
    s.nearDistance = std::clamp(config.GetFloat("camera", "near_distance", s.nearDistance), 1.0f, 4.0f);
    s.farDistance = std::clamp(config.GetFloat("camera", "far_distance", s.farDistance), s.nearDistance, 8.0f);
    s.fullDistance = std::clamp(config.GetFloat("camera", "full_distance", s.fullDistance), s.nearDistance, s.farDistance);
    s.distance = std::clamp(config.GetFloat("camera", "view_distance", s.distance), s.nearDistance, s.farDistance);
    s.wheelStep = std::clamp(config.GetFloat("camera", "wheel_step", s.wheelStep), 0.05f, 1.0f);
    s.zoomEase = std::clamp(config.GetFloat("camera", "zoom_ease", s.zoomEase), 1.0f, 60.0f);
    s.nearFovDeg = std::clamp(config.GetFloat("camera", "near_fov_deg", s.nearFovDeg), kMinFovYDegrees, kMaxFovYDegrees);
    s.fovDeg = std::clamp(config.GetFloat("camera", "fov_deg", s.fovDeg), kMinFovYDegrees, kMaxFovYDegrees);
    s.pivotDrop = std::clamp(config.GetFloat("camera", "pivot_drop", s.pivotDrop), 0.0f, 0.6f);
    s.headBelow = std::clamp(config.GetFloat("camera", "head_below", s.headBelow), -0.2f, 0.2f);
    s.nearHeadBelow = std::clamp(config.GetFloat("camera", "near_head_below", s.nearHeadBelow), -0.3f, 0.2f);
    s.pulledFovDeg =
        std::clamp(config.GetFloat("camera", "pulled_fov_deg", s.pulledFovDeg), kMinFovYDegrees, kMaxFovYDegrees);
    s.pulledRise = std::clamp(config.GetFloat("camera", "pulled_rise", s.pulledRise), 0.0f, 1.2f);
    s.pullEase = std::clamp(config.GetFloat("camera", "pull_ease", s.pullEase), 0.5f, 30.0f);
    s.pitchMin = std::clamp(config.GetFloat("camera", "pitch_min", s.pitchMin), -1.5f, 0.0f);
    s.pitchMax = std::clamp(config.GetFloat("camera", "pitch_max", s.pitchMax), 0.0f, 1.5f);
    return s;
}

bool FitsInTown(const Player& player, const town::Moments& moments, const town::TownData& town, int layer)
{
    const float r = player.GetSettings().radius;
    for (int i = 0; i < 3; ++i)
    {
        Vec3 c = player.Ball(i);
        if (moments.PushOut(c, r - 0.03f, layer) > 0.005f)
        {
            return false;
        }
    }
    return !town.Submerged(player.Feet());
}

void HandleUse(const town::TownData& town, town::Things& things, town::Traces& traces, town::Moments& moments,
               const Player& player, int solidLayer, town::Notebook& notebook, std::string& words, float& wordsLeft)
{
    const int which = things.Reachable(player.Feet(), solidLayer);
    if (which < 0)
    {
        return;
    }
    using TR = town::Things::Result;
    const Vec3 balls[3] = {player.Ball(0), player.Ball(1), player.Ball(2)};
    const town::ThingDef& def = town.things[static_cast<std::size_t>(which)];
    const char* name = def.name.c_str();
    const TR result = things.Use(player.Feet(), balls, 3, player.GetSettings().radius, solidLayer, moments, traces);
    if (!things.Text().empty())
    {
        words = things.Text();
        wordsLeft = kWordsSeconds;
    }
    switch (result)
    {
    case TR::Opened:
        DL_LOG_INFO("Stage", "%s: done in the past", name);
        break;
    case TR::Taken:
        DL_LOG_INFO("Stage", "%s: taken (%s)", name, things.Held().c_str());
        break;
    case TR::Given:
        DL_LOG_INFO("Stage", "%s: given, and it is done in the past", name);
        break;
    case TR::NeedsItem:
        DL_LOG_INFO("Stage", "%s: refused (he wants something else; nothing is lost)", name);
        break;
    case TR::HandsFull:
        DL_LOG_INFO("Stage", "%s: the hands are full", name);
        break;
    case TR::Read:
        DL_LOG_INFO("Stage", "%s: read", name);
        if (notebook.Add(def.item, words))
        {
            DL_LOG_INFO("Stage", "the notebook has a new line under %s", def.item.c_str());
        }
        break;
    case TR::OnlyInPast:
        DL_LOG_INFO("Stage", "%s: nothing done in the present changes it", name);
        break;
    case TR::Refused:
        DL_LOG_INFO("Stage", "%s not opened: it would close on the body", name);
        break;
    case TR::AlreadyOpen:
    case TR::Grip: // a thing to push is gripped by Shoving, before E gets here
    case TR::Nothing:
        break;
    }
}

prompt::Shown ChoosePrompt(const town::TownData& town, const town::Things& things, const Player& player, int layer,
                           bool active, bool offerMap, bool gripping)
{
    prompt::Input in;
    in.active = active;
    in.layer = layer;
    in.gripping = gripping;
    const int handle = things.Reachable(player.Feet(), layer);
    // a thing to push is gripped again on its goal too: it can be pulled off it
    if (handle >= 0 && (!things.Open(static_cast<std::size_t>(handle)) || things.IsPush(static_cast<std::size_t>(handle))))
    {
        in.thing = PromptOfVerb(town.things[static_cast<std::size_t>(handle)].verb);
    }
    in.offerMap = offerMap;
    prompt::Shown shown = prompt::Choose(in);
    if (in.thing != prompt::Kind::Count && shown.kind == in.thing)
    {
        shown.label = town.things[static_cast<std::size_t>(handle)].label.c_str(); // the thing is named over its key
    }
    return shown;
}

} // namespace dl
