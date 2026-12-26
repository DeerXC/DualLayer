// AnimalFigures.h - the cats and gulls on the screen (docs/DESIGN.md 6.5): a skinned model for each row of data/animals.tsv, posed every frame.
// Threading: the main thread; the calls into Models as app/Cast.h.
#pragma once

#include "render/AnimalBody.h"
#include "scene/Animals.h"

#include <string>
#include <vector>

namespace dl
{

class Models;

class AnimalFigures
{
public:
    /// Reads the bodies and the rows and gives every row a figure. A fault is logged; the town then has no animals.
    void Init(Models& models);
    /// Moves all of them on by `dt` and poses those of the moments in `states` (scene::StateBit) that are near enough to `eye` to be seen.
    void Place(Models& models, float dt, const Vec3& her, const Vec3& eye, unsigned states);

private:
    struct Figure
    {
        int index = -1;       ///< of Models
        std::size_t body = 0; ///< of m_bodies
        unsigned state = 0;   ///< the bit of its moment
    };
    animals::Animals m_animals;
    std::vector<animals::BodyModel> m_bodies;
    std::vector<Figure> m_figures; ///< one a row, in the order of m_animals
};

} // namespace dl
