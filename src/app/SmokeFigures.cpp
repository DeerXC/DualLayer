// SmokeFigures.cpp - see SmokeFigures.h.
#include "app/SmokeFigures.h"

#include "core/Log.h"
#include "render/Models.h"
#include "render/SmokeBody.h"
#include "scene/SceneData.h"
#include "scene/Scenery.h"

#include <string>

namespace dl
{

void SmokeFigures::Init(Models& models)
{
    m_figures.clear();
    std::string rows;
    std::string error;
    if (!tsv::ReadFile("data/smoke.tsv", rows, error) || !smoke::Parse(rows, m_chimneys, error))
    {
        DL_LOG_ERROR("Smoke", "data/smoke.tsv: %s; no chimney smokes", error.c_str());
        return;
    }
    int first[2] = {-1, -1}; // of the smoke and of the steam: the others are copies
    for (std::size_t i = 0; i < m_chimneys.size(); ++i)
    {
        int& like = first[m_chimneys[i].steam ? 1 : 0];
        const int index = like < 0 ? models.AddSkinnedModel(smoke::MakeSmoke(m_chimneys[i].steam), "Models.Skinned.Smoke") : models.CopySkinnedModel(like);
        like = like < 0 ? index : like;
        if (index >= 0)
        {
            models.SetSkinnedPose(index, {0.0f, 0.0f, 0.0f}, 0.0f, 0u, {});
        }
        m_figures.push_back(index);
    }
}

void SmokeFigures::Place(Models& models, float dt, float heading, unsigned states)
{
    m_seconds += dt;
    for (std::size_t i = 0; i < m_figures.size(); ++i)
    {
        const smoke::Chimney& c = m_chimneys[i];
        unsigned mine = 0;
        for (const day::Moment moment : {day::Moment::Night, day::Moment::Noon, day::Moment::Evening})
        {
            mine |= c.moments[static_cast<std::size_t>(moment)] ? (1u << scene::SceneryOf(moment).state) & states : 0u;
        }
        if (m_figures[i] >= 0)
        {
            // 3 s apart, so two chimneys never puff together
            models.SetSkinnedPose(m_figures[i], {c.at.x, c.at.y, c.at.z}, heading, mine, mine != 0 ? smoke::MatricesOf(m_seconds + 3.0f * static_cast<float>(i), c.size, c.steam) : std::vector<Affine>{});
        }
    }
}

} // namespace dl
