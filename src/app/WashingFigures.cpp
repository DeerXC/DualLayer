// WashingFigures.cpp - see WashingFigures.h.
#include "app/WashingFigures.h"

#include "core/Log.h"
#include "render/Models.h"
#include "scene/SceneData.h"
#include "scene/Scenery.h"

#include <cmath>
#include <string>
#include <utility>

namespace dl
{

namespace
{
constexpr float kSeen = 70.0f; // UNITS: metres: a cloth is a few pixels there. TUNE: with the picture's height
} // namespace

void WashingFigures::Init(Models& models)
{
    m_figures.clear();
    std::string rows;
    std::string error;
    if (!tsv::ReadFile("data/washing.tsv", rows, error) || !washing::Parse(rows, m_lines, error))
    {
        DL_LOG_ERROR("Washing", "data/washing.tsv: %s; nothing hangs on the lines", error.c_str());
        return;
    }
    for (std::size_t l = 0; l < m_lines.size(); ++l)
    {
        for (std::size_t c = 0; c < m_lines[l].cloths.size(); ++c)
        {
            Figure figure;
            figure.line = l;
            figure.cloth = c;
            if (!washing::MakeCloth(m_lines[l], c, figure.model))
            {
                DL_LOG_ERROR("Washing", "no cloth of the kind %s", m_lines[l].cloths[c].kind.c_str());
                continue;
            }
            figure.index = models.AddSkinnedModel(figure.model, "Models.Skinned.Washing");
            if (figure.index >= 0)
            {
                models.SetSkinnedPose(figure.index, {0.0f, 0.0f, 0.0f}, 0.0f, 0u, {});
                m_figures.push_back(std::move(figure));
            }
        }
    }
}

void WashingFigures::Place(Models& models, float dt, const Vec3& eye, unsigned states)
{
    m_seconds += dt;
    for (const Figure& f : m_figures)
    {
        const washing::Line& line = m_lines[f.line];
        const Vec3 feet = washing::FeetOf(line, f.cloth);
        const bool seen = std::hypot(feet.x - eye.x, feet.y - eye.y, feet.z - eye.z) < kSeen;
        unsigned mine = 0;
        float wind = 0.0f;
        for (const day::Moment moment : {day::Moment::Night, day::Moment::Noon, day::Moment::Evening})
        {
            const unsigned bit = 1u << scene::SceneryOf(moment).state;
            if (seen && line.moments[static_cast<std::size_t>(moment)] && (bit & states) != 0)
            {
                mine |= bit;
                wind = washing::WindOf(moment); // during a ripple the cloth has one pose for both moments
            }
        }
        models.SetSkinnedPose(f.index, {feet.x, feet.y, feet.z}, line.Yaw(), mine, mine != 0 ? washing::MatricesOf(f.model, line, f.cloth, m_seconds, wind) : std::vector<Affine>{});
    }
}

} // namespace dl
