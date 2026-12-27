// ShadeFigures.h - the shadows at the windows of the saved homes, on the screen (docs/DESIGN.md 3.11): a figure for each row of data/shades.tsv.
// Threading: the main thread; the calls into Models as app/Cast.h.
#pragma once

#include "render/ShadeBody.h"
#include "scene/Shades.h"

#include <vector>

namespace dl
{

class Models;

class ShadeFigures
{
public:
    /// Makes the figures of the rows at the panes of `doors`. A fault is logged; the windows then show nobody.
    void Init(Models& models, const home::Doors& doors);
    /// Shows those whose home is lit at `moment` (home::Homes::Lit) and near enough to `eye` to be read.
    void Place(Models& models, float dt, const Vec3& eye, const home::Homes& homes, day::Moment moment, const day::Day& day);

private:
    struct Figure
    {
        shades::Shade shade;
        home::Pane pane;
        int index = -1;
    };
    std::vector<Figure> m_figures;
    float m_seconds = 0.0f;
};

} // namespace dl
