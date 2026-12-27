// LeftFigures.h - the things left lying, on the screen (docs/DESIGN.md 6.5): a figure for each row of data/left.tsv.
// Threading: the main thread; the calls into Models as app/Cast.h.
#pragma once

#include "render/LeftBody.h"
#include "scene/LeftThings.h"

#include <string>
#include <vector>

namespace dl
{

class Models;

class LeftFigures
{
public:
    /// Reads both tables and makes a figure for each row. A fault is logged; nothing is then left lying.
    void Init(Models& models);
    /// Shows the things of the moments in `states` (scene::StateBit) that are near enough to `eye` to be known for what they are.
    void Place(Models& models, float dt, const Vec3& eye, unsigned states);

    /// Adds the places nobody walks through in the scenery `state` to `out` (scene/Crowd.h).
    void AddFirm(int state, std::vector<Vec3>& out) const;
    /// Where the thing `name` is in the scenery `state`, for its sound (data/sources.tsv); nullptr: it is not there.
    const Vec3* At(const std::string& name, int state) const;

private:
    std::vector<left::Left> m_rows;
    std::vector<int> m_figures; ///< of each row; -1: none
    float m_seconds = 0.0f;
};

} // namespace dl
