// ShadeFigures.cpp - see ShadeFigures.h.
#include "app/ShadeFigures.h"

#include "core/Log.h"
#include "render/Models.h"
#include "scene/SceneData.h"

#include <algorithm>
#include <cmath>
#include <string>

namespace dl
{

namespace
{
constexpr float kSeen = 60.0f; // UNITS: metres: a head is five pixels there. TUNE: with the picture's height
} // namespace

void ShadeFigures::Init(Models& models, const home::Doors& doors)
{
    m_figures.clear();
    std::string rows;
    std::string error;
    std::vector<shades::Body> bodies;
    std::vector<shades::Shade> read;
    if (!tsv::ReadFile("data/shade_parts.tsv", rows, error) || !shades::MakeBodies(rows, bodies, error) || !tsv::ReadFile("data/shades.tsv", rows, error) || !shades::Parse(rows, doors, read, error))
    {
        DL_LOG_ERROR("Shades", "%s; nobody is seen at the windows", error.c_str());
        return;
    }
    std::vector<int> first(bodies.size(), -1);
    for (const shades::Shade& s : read)
    {
        const auto body = std::find_if(bodies.begin(), bodies.end(), [&s](const shades::Body& b) { return b.name == s.figure; });
        if (body == bodies.end())
        {
            DL_LOG_ERROR("Shades", "no figure %s in data/shade_parts.tsv", s.figure.c_str());
            continue;
        }
        int& shared = first[static_cast<std::size_t>(body - bodies.begin())];
        const int index = shared < 0 ? models.AddSkinnedModel(body->model, "Models.Skinned.Shade") : models.CopySkinnedModel(shared);
        shared = shared < 0 ? index : shared;
        if (index >= 0)
        {
            models.SetSkinnedPose(index, {0.0f, 0.0f, 0.0f}, 0.0f, 0u, {});
            m_figures.push_back({s, *shades::PaneOf(doors, s.home, s.pane), index});
        }
    }
}

void ShadeFigures::Place(Models& models, float dt, const Vec3& eye, const home::Homes& homes, day::Moment moment, const day::Day& day)
{
    m_seconds += dt;
    for (std::size_t i = 0; i < m_figures.size(); ++i)
    {
        const Figure& f = m_figures[i];
        const home::Home* home = homes.Find(f.shade.home);
        const bool seen = home != nullptr && home::Homes::Lit(*home, moment, day) && std::hypot(f.pane.at.x - eye.x, f.pane.at.z - eye.z) < kSeen;
        // 4 s apart, so no two windows move as one
        models.SetSkinnedPose(f.index, {f.pane.at.x, f.pane.at.y - 0.5f * f.pane.high, f.pane.at.z}, f.pane.yaw, seen ? 1u << scene::kStateStorm : 0u,
                              seen ? shades::MatricesOf(f.shade, m_seconds + 4.0f * static_cast<float>(i)) : std::vector<Affine>{});
    }
}

} // namespace dl
