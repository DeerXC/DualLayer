// WashingFigures.h - the washing on the screen (docs/DESIGN.md 6.5): a skinned model for each cloth of data/washing.tsv, posed every frame.
// Threading: the main thread; the calls into Models as app/Cast.h.
#pragma once

#include "render/WashingBody.h"
#include "scene/Washing.h"

#include <vector>

namespace dl
{

class Models;

class WashingFigures
{
public:
    /// Reads the lines and makes a figure of each cloth. A fault is logged; the lines are then empty.
    void Init(Models& models);
    /// Moves the wind on by `dt` and poses the cloths of the moments in `states` (scene::StateBit) that are near enough to `eye` to be seen moving.
    void Place(Models& models, float dt, const Vec3& eye, unsigned states);

private:
    struct Figure
    {
        int index = -1;
        std::size_t line = 0;
        std::size_t cloth = 0;
        SkinModel model;
    };
    std::vector<washing::Line> m_lines;
    std::vector<Figure> m_figures;
    float m_seconds = 0.0f;
};

} // namespace dl
