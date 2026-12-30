// SmokeFigures.h - the smoke of the chimneys on the screen (docs/DESIGN.md 6.5): a skinned model for each row of data/smoke.tsv, posed every frame.
// Threading: the main thread; the calls into Models as app/Cast.h.
#pragma once

#include "scene/Smoke.h"

#include <vector>

namespace dl
{

class Models;

class SmokeFigures
{
public:
    /// Reads the chimneys and makes a figure of each. A fault is logged; there is then no smoke.
    void Init(Models& models);
    /// Moves the wind on by `dt` and poses the smoke of the moments in `states` (scene::StateBit).
    void Place(Models& models, float dt, float heading, unsigned states);

private:
    std::vector<smoke::Chimney> m_chimneys;
    std::vector<int> m_figures; ///< of each chimney; -1: none
    float m_seconds = 0.0f;
};

} // namespace dl
