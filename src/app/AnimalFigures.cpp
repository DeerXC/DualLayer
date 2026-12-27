// AnimalFigures.cpp - see AnimalFigures.h.
#include "app/AnimalFigures.h"

#include "core/Log.h"
#include "render/Models.h"
#include "scene/SceneData.h"
#include "scene/Scenery.h"

#include <algorithm>
#include <cmath>
#include <utility>

namespace dl
{

namespace
{
constexpr float kSeenCat = 35.0f;  // UNITS: metres: a cat is a few pixels there, and its draws are saved. TUNE: with the picture's height
constexpr float kSeenGull = 90.0f; // UNITS: metres: a gull with its wings out is seen against the sky
} // namespace

void AnimalFigures::Init(Models& models)
{
    m_figures.clear();
    m_bodies.clear();
    std::string error;
    if (!m_animals.Load("data/animals.tsv", error))
    {
        DL_LOG_ERROR("Animals", "%s; the town has no animals", error.c_str());
        return;
    }
    std::vector<int> first;
    for (const animals::Animal& a : m_animals.All())
    {
        Figure figure;
        auto body = std::find_if(m_bodies.begin(), m_bodies.end(), [&a](const animals::BodyModel& b) { return b.name == a.spot.body; });
        if (body == m_bodies.end())
        {
            animals::BodyModel read;
            if (!animals::ReadBody(a.spot.body, read, error))
            {
                DL_LOG_ERROR("Animals", "%s", error.c_str());
                m_figures.push_back(figure);
                continue;
            }
            body = m_bodies.insert(m_bodies.end(), std::move(read));
            first.push_back(-1);
        }
        figure.body = static_cast<std::size_t>(body - m_bodies.begin());
        figure.state = 1u << scene::SceneryOf(a.spot.moment).state;
        int& shared = first[figure.body];
        figure.index = shared < 0 ? models.AddSkinnedModel(body->model, "Models.Skinned.Animal") : models.CopySkinnedModel(shared);
        shared = shared < 0 ? figure.index : shared;
        if (figure.index >= 0)
        {
            models.SetSkinnedPose(figure.index, {0.0f, 0.0f, 0.0f}, 0.0f, 0u, {});
        }
        m_figures.push_back(figure);
    }
}

void AnimalFigures::Place(Models& models, float dt, const Vec3& her, const Vec3& eye, unsigned states)
{
    if (m_figures.empty())
    {
        return;
    }
    m_animals.Update(dt, her);
    for (std::size_t i = 0; i < m_figures.size(); ++i)
    {
        const Figure& f = m_figures[i];
        if (f.index < 0)
        {
            continue;
        }
        const animals::Animal& a = m_animals.All()[i];
        if ((f.state & states) == 0)
        {
            models.SetSkinnedPose(f.index, {0.0f, 0.0f, 0.0f}, 0.0f, 0u, {});
            continue;
        }
        const animals::Pose pose = a.Now();
        const float off = std::hypot(pose.feet.x - eye.x, pose.feet.y - eye.y, pose.feet.z - eye.z);
        const bool seen = off < (a.spot.does == animals::Does::Sit ? kSeenCat : kSeenGull);
        models.SetSkinnedPose(f.index, {pose.feet.x, pose.feet.y, pose.feet.z}, pose.yaw, seen ? f.state : 0u, animals::MatricesOf(m_bodies[f.body].model, pose));
    }
}

} // namespace dl
