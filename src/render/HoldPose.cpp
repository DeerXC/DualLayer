// HoldPose.cpp - the arms round what she carries (render/HoldPose.h).
#include "render/HoldPose.h"

#include <algorithm>
#include <string>

namespace dl
{

void HoldPose::Set(const SkinModel& model, const SkinClip* keg, const SkinClip* ropeLeft, const SkinClip* ropeRight,
                   const SkinClip* lamp)
{
    const auto first = [&model](const SkinClip* clip) { return clip != nullptr ? SampleClipAt(*clip, 0.0f, model.joints.size()) : ClipPose{}; };
    m_keg = first(keg);
    m_lamp = first(lamp);
    m_ropes[0] = first(ropeLeft);
    m_ropes[1] = first(ropeRight);
    for (int side = 0; side < 2; ++side)
    {
        m_parts[side][0] = m_parts[side][1] = Part{};
        const std::string of = side == 0 ? "left" : "right";
        const auto take = [&](int part, const char* name) {
            for (std::size_t j = 0; j < model.joints.size(); ++j)
            {
                if (model.joints[j].name.starts_with(of + name)) // a finger has three
                {
                    m_parts[side][part].joints.push_back(static_cast<int>(j));
                }
            }
        };
        for (const char* name : {"Shoulder", "UpperArm", "LowerArm", "Hand"})
        {
            take(0, name);
        }
        for (const char* name : {"Thumb", "Index", "Middle", "Ring", "Little"})
        {
            take(1, name);
        }
    }
}

void HoldPose::Apply(ClipPose& pose, Holds holds, const LineHands& line, float dt)
{
    for (int k = 0; k < 4; ++k)
    {
        const int side = k / 2;
        Part& part = m_parts[side][k % 2];
        const bool rope = holds == Holds::Rope && (line.up[side] || (k % 2 == 1 && line.fist[side]));
        const ClipPose* wanted = holds == Holds::Keg                 ? &m_keg
                                 : holds == Holds::Lamp && side == 1 ? &m_lamp
                                 : rope                              ? &m_ropes[side]
                                                                     : nullptr;
        if (wanted != nullptr && wanted->turns.empty())
        {
            wanted = nullptr; // no such clip
        }
        if (part.share <= 0.0f)
        {
            part.shown = wanted;
        }
        const float step = dt / kSeconds;
        part.share = std::clamp(part.share + (wanted != nullptr && part.shown == wanted ? step : -step), 0.0f, 1.0f);
        if (part.shown == nullptr || part.share <= 0.0f)
        {
            continue;
        }
        const float t = part.share * part.share * (3.0f - 2.0f * part.share);
        for (const int j : part.joints)
        {
            const std::size_t i = static_cast<std::size_t>(j);
            pose.turns[i] = Slerp(pose.turns[i], part.shown->turns[i], t);
        }
    }
}

} // namespace dl
