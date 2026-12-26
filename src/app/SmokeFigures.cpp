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
    const SkinModel model = smoke::MakeSmoke();
    for (std::size_t i = 0; i < m_chimneys.size(); ++i)
    {
        const int index = m_figures.empty() || m_figures[0] < 0 ? models.AddSkinnedModel(model, "Models.Skinned.Smoke") : models.CopySkinnedModel(m_figures[0]);
        if (index >= 0)
        {
            models.SetSkinnedPose(index, {0.0f, 0.0f, 0.0f}, 0.0f, 0u, {});
        }
        m_figures.push_back(index);
    }
}

void SmokeFigures::Place(Models& models, float dt, unsigned states)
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
            models.SetSkinnedPose(m_figures[i], {c.at.x, c.at.y, c.at.z}, 0.0f, mine, mine != 0 ? smoke::MatricesOf(m_seconds + 3.0f * static_cast<float>(i), c.size) : std::vector<Affine>{});
        }
    }
}

} // namespace dl
