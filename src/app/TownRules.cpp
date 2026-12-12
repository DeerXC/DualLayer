// TownRules.cpp - the rules of the town (app/TownRules.h): E on a thing, a big thing or the lantern; the key prompt;
// the fit of the body; the numbers of the follow camera.
#include "app/TownRules.h"

#include "core/Log.h"
#include "render/Projection.h"
#include "scene/Words.h"

#include <algorithm>

namespace dl
{

namespace
{

/// E with a big thing (docs/DESIGN.md 3.10): with one in the hands, it is put on the free slot within reach; with empty
/// hands and a big thing within reach in A, the lantern is set down first (a big thing takes both hands) and the thing is
/// taken. True when E was spent here. After a put or a take the things that come after a big thing (the diary of P3)
/// are told whether it stands in B.
bool HandleCarry(town::Carry& carry, town::Things& things, town::Lantern& lantern, town::Moments& moments,
                 town::Moments& plain, const Player& player, const Camera& camera, int solidLayer, std::string& words,
                 float& wordsLeft)
{
    const auto tell = [&]() {
        carry.Tell(things);
        things.ApplyTo(moments);
        things.ApplyTo(plain);
    };
    using CR = town::Carry::Result;
    const Vec3 feet = player.Feet();
    if (carry.Carrying())
    {
        const Vec3 balls[3] = {player.Ball(0), player.Ball(1), player.Ball(2)};
        const CR r = carry.Put(feet, player.Grounded(), solidLayer, balls, 3, player.GetSettings().radius, moments);
        if (r == CR::Put)
        {
            carry.ApplyTo(plain);
            tell();
            DL_LOG_INFO("Stage", "a big thing put on a slot");
        }
        else if (r == CR::Refused)
        {
            DL_LOG_INFO("Stage", "a big thing not put down: it would be where the body is");
        }
        else
        {
            words = dl::words::kNoPlace;
            wordsLeft = kWordsSeconds;
        }
        return true; // with the hands full, E does nothing else
    }
    if (carry.TakeInReach(feet) < 0 || solidLayer != 0 || !player.Grounded())
    {
        return false;
    }
    if (lantern.Carried())
    {
        const town::Lantern::Result put =
            lantern.Use(feet, player.Grounded(), camera.Forward(), solidLayer, player.GetSettings().radius, moments);
        if (put != town::Lantern::Result::Put)
        {
            DL_LOG_INFO("Stage", "a big thing not taken: no floor to set the lantern on");
            return true;
        }
    }
    if (carry.Take(feet, player.Grounded(), solidLayer, moments) == CR::Taken)
    {
        carry.ApplyTo(plain);
        tell();
        DL_LOG_INFO("Stage", "a big thing taken into both hands; the lantern is set down");
    }
    return true;
}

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
    s.distance = std::clamp(config.GetFloat("camera", "orbit_distance", s.distance), 2.0f, 6.0f);
    s.fovDeg = std::clamp(config.GetFloat("camera", "fov_deg", s.fovDeg), kMinFovYDegrees, kMaxFovYDegrees);
    s.pivotDrop = std::clamp(config.GetFloat("camera", "pivot_drop", s.pivotDrop), 0.0f, 0.6f);
    s.headBelow = std::clamp(config.GetFloat("camera", "head_below", s.headBelow), -0.2f, 0.2f);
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
    return !town.Submerged(player.Feet(), layer, moments.GetCircle());
}

void HandleUse(const town::TownData& town, town::Things& things, town::Traces& traces, town::Lantern& lantern,
               town::Moments& moments, town::Moments& plain, const Player& player, const Camera& camera, int solidLayer,
               town::Notebook& notebook, std::string& words, float& wordsLeft, bool recall, town::Carry& carry)
{
    bool used = false;
    const int which = things.Reachable(player.Feet(), solidLayer, moments.GetCircle());
    // with a big thing in the hands only a mark is read; everything else is the big thing's
    const bool reading = which >= 0 && town.things[static_cast<std::size_t>(which)].verb == town::Verb::Read;
    if (carry.Carrying() && !reading)
    {
        HandleCarry(carry, things, lantern, moments, plain, player, camera, solidLayer, words, wordsLeft);
        return;
    }
    if (which >= 0)
    {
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
            things.ApplyTo(plain);
            used = true;
            DL_LOG_INFO("Stage", "%s: done in the past", name);
            break;
        case TR::Taken:
            things.ApplyTo(plain);
            used = true;
            DL_LOG_INFO("Stage", "%s: taken (%s)", name, things.Held().c_str());
            break;
        case TR::Given:
            things.ApplyTo(plain);
            used = true;
            DL_LOG_INFO("Stage", "%s: given, and it is done in the past", name);
            break;
        case TR::NeedsItem:
            used = true;
            DL_LOG_INFO("Stage", "%s: refused (he wants something else; nothing is lost)", name);
            break;
        case TR::HandsFull:
            used = true;
            DL_LOG_INFO("Stage", "%s: the hands are full", name);
            break;
        case TR::Read:
            used = true;
            DL_LOG_INFO("Stage", "%s: read", name);
            if (notebook.Add(def.item, words))
            {
                DL_LOG_INFO("Stage", "the notebook has a new line under %s", def.item.c_str());
            }
            break;
        case TR::OnlyInPast:
            used = true;
            DL_LOG_INFO("Stage", "%s: nothing done in the present changes it", name);
            break;
        case TR::Refused:
            used = true;
            DL_LOG_INFO("Stage", "%s not opened: it would close on the body", name);
            break;
        case TR::AlreadyOpen:
        case TR::Grip: // a thing to push is gripped by Shoving, before E gets here
        case TR::Nothing:
            break;
        }
    }
    if (used)
    {
        return;
    }
    // a big thing in reach (unless the lantern lies in reach: then E takes the lantern up first)
    if (!(!lantern.Carried() && lantern.InReach(player.Feet())) &&
        HandleCarry(carry, things, lantern, moments, plain, player, camera, solidLayer, words, wordsLeft))
    {
        return;
    }
    // the lantern: E sets it down ahead in A, or takes it up within reach (refused when that would leave the body in
    // something or without its floor)
    if (recall && lantern.Far(player.Feet()))
    {
        const auto r =
            lantern.Recall(player.Feet(), player.Grounded(), solidLayer, player.GetSettings().radius, moments);
        DL_LOG_INFO("Stage", "%s",
                    r == town::Lantern::Result::Taken ? "the lantern called back"
                                                      : "the lantern not called back: the body stands on its circle");
        return;
    }
    using LR = town::Lantern::Result;
    switch (lantern.Use(player.Feet(), player.Grounded(), camera.Forward(), solidLayer, player.GetSettings().radius,
                        moments))
    {
    case LR::Put:
        DL_LOG_INFO("Stage", "lantern set down at %.1f %.1f %.1f: a circle of the past",
                    static_cast<double>(lantern.At().x), static_cast<double>(lantern.At().y),
                    static_cast<double>(lantern.At().z));
        break;
    case LR::Taken:
        DL_LOG_INFO("Stage", "lantern taken up");
        break;
    case LR::OnlyInPast:
        DL_LOG_INFO("Stage", "the lantern is set down in the past only");
        break;
    case LR::NoFloor:
        DL_LOG_INFO("Stage", "no floor of the past to set the lantern on");
        break;
    case LR::RefusedTake:
        DL_LOG_INFO("Stage", "lantern not taken: the body stands on what it keeps");
        break;
    case LR::Nothing:
        break;
    }
}

prompt::Shown ChoosePrompt(const town::TownData& town, const town::Things& things, const town::Lantern& lantern,
                           const Player& player, const town::Moments& moments, int layer, bool active,
                           bool offerSwitch, bool offerMap, bool recall, const town::Carry& carry, bool gripping)
{
    prompt::Input in;
    in.active = active;
    in.layer = layer;
    in.gripping = gripping;
    const int handle = things.Reachable(player.Feet(), layer, moments.GetCircle());
    // a thing to push is gripped again on its goal too: it can be pulled off it
    if (handle >= 0 && (!things.Open(static_cast<std::size_t>(handle)) || things.IsPush(static_cast<std::size_t>(handle))))
    {
        in.thing = PromptOfVerb(town.things[static_cast<std::size_t>(handle)].verb);
    }
    in.lanternFar = recall && lantern.Far(player.Feet());
    in.lanternInReach = lantern.InReach(player.Feet());
    in.lanternCarried = lantern.Carried();
    in.grounded = player.Grounded();
    in.offerSwitch = offerSwitch;
    in.offerMap = offerMap;
    in.carrying = carry.Carrying();
    in.carryInReach = !in.carrying && carry.TakeInReach(player.Feet()) >= 0;
    in.placeInReach = carry.SlotInReach(player.Feet()) >= 0;
    prompt::Shown shown = prompt::Choose(in);
    if (in.thing != prompt::Kind::Count && shown.kind == in.thing)
    {
        shown.label = town.things[static_cast<std::size_t>(handle)].label.c_str(); // the thing is named over its key
    }
    return shown;
}

} // namespace dl
