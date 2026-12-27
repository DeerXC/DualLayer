// LeftFigures.cpp - see LeftFigures.h.
#include "app/LeftFigures.h"

#include "core/Log.h"
#include "render/Models.h"
#include "scene/SceneData.h"
#include "scene/Scenery.h"

#include <algorithm>
#include <cmath>
#include <string>

namespace dl
{

namespace
{
constexpr float kSeen = 40.0f; // UNITS: metres: a sandal is two pixels there. TUNE: with the picture's height
} // namespace

void LeftFigures::Init(Models& models)
{
    m_figures.clear();
    std::string rows;
    std::string error;
    std::vector<left::Body> bodies;
    if (!tsv::ReadFile("data/left_things.tsv", rows, error) || !left::MakeBodies(rows, bodies, error) || !tsv::ReadFile("data/left.tsv", rows, error) || !left::Parse(rows, m_rows, error))
    {
        DL_LOG_ERROR("Left", "%s; nothing is left lying", error.c_str());
        m_rows.clear();
        return;
    }
    std::vector<int> first(bodies.size(), -1);
    for (const left::Left& row : m_rows)
    {
        const auto body = std::find_if(bodies.begin(), bodies.end(), [&row](const left::Body& b) { return b.name == row.thing; });
        int index = -1;
        if (body == bodies.end())
        {
            DL_LOG_ERROR("Left", "no thing %s in data/left_things.tsv", row.thing.c_str());
        }
        else
        {
            int& shared = first[static_cast<std::size_t>(body - bodies.begin())];
            index = shared < 0 ? models.AddSkinnedModel(body->model, "Models.Skinned.Left") : models.CopySkinnedModel(shared);
            shared = shared < 0 ? index : shared;
        }
        if (index >= 0)
        {
            models.SetSkinnedPose(index, {0.0f, 0.0f, 0.0f}, 0.0f, 0u, {});
        }
        m_figures.push_back(index);
    }
}

void LeftFigures::AddFirm(int state, std::vector<Vec3>& out) const
{
    for (const day::Moment moment : {day::Moment::Night, day::Moment::Noon, day::Moment::Evening})
    {
        if (scene::SceneryOf(moment).state == state)
        {
            left::AddFirm(m_rows, moment, out);
        }
    }
}

const Vec3* LeftFigures::At(const std::string& name, int state) const
{
    for (const day::Moment moment : {day::Moment::Night, day::Moment::Noon, day::Moment::Evening})
    {
        const left::Left* thing = scene::SceneryOf(moment).state == state ? left::Find(m_rows, name, moment) : nullptr;
        if (thing != nullptr)
        {
            return &thing->at;
        }
    }
    return nullptr;
}

void LeftFigures::Place(Models& models, float dt, const Vec3& eye, unsigned states)
{
    m_seconds += dt;
    for (std::size_t i = 0; i < m_figures.size(); ++i)
    {
        const left::Left& row = m_rows[i];
        const bool close = std::hypot(row.at.x - eye.x, row.at.y - eye.y, row.at.z - eye.z) < kSeen;
        unsigned mine = 0;
        float wind = 0.0f;
        for (const day::Moment moment : {day::Moment::Night, day::Moment::Noon, day::Moment::Evening})
        {
            const unsigned bit = 1u << scene::SceneryOf(moment).state;
            if (close && row.moments[static_cast<std::size_t>(moment)] && (bit & states) != 0)
            {
                mine |= bit;
                wind = washing::WindOf(moment);
            }
        }
        if (m_figures[i] >= 0)
        {
            models.SetSkinnedPose(m_figures[i], {row.at.x, row.at.y, row.at.z}, 0.0f, mine, mine != 0 ? left::MatricesOf(row, m_seconds, wind) : std::vector<Affine>{});
        }
    }
}

} // namespace dl
